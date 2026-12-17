"""Generate and adapt Health-RI SHACL pieces from a validated derived FDP schema."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from linkml.generators.shaclgen import ShaclGenerator
from linkml_runtime.utils.schemaview import SchemaView
from pyshacl.entrypoints import meta_validate
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF, RDFS, SH, XSD
from rdflib.compare import isomorphic

if __package__:
    from .compose_profile import (PUBLISHED_PREFIXES, cardinality, expand, flattened,
                                  load_config, require, validate_semantics, verify_prefixes)
else:
    from compose_profile import (PUBLISHED_PREFIXES, cardinality, expand, flattened,
                                 load_config, require, validate_semantics, verify_prefixes)

DASH_VIEWER = expand("dash:viewer")
DASH_EDITOR = expand("dash:editor")
NODE_PREDICATES = {RDF.type, RDFS.label, SH.targetClass, SH.property}
PROPERTY_PREDICATES = {
    DASH_VIEWER, DASH_EDITOR, SH.datatype, SH.defaultValue, SH.description, SH["in"],
    SH.maxCount, SH.minCount, SH.name, SH.node, SH.nodeKind, SH.path, SH.pattern,
    SH.uniqueLang,
}
SHAPE_PREDICATES = NODE_PREDICATES | PROPERTY_PREDICATES


def shape_iri(profile: dict, class_name: str) -> URIRef:
    return URIRef(profile["target_namespace"] + profile["classes"][class_name]["node_shape_name"])


def property_iri(profile: dict, key: tuple[str, str]) -> URIRef:
    return URIRef(str(shape_iri(profile, key[0])) + "#" + key[1])


def base_graph(schema_path: Path) -> Graph:
    """Step 1: use the empirically qualified generator, without annotations."""
    turtle = ShaclGenerator(
        str(schema_path), closed=False, use_class_uri_names=False, suffix="Shape",
        default_language="en", include_annotations=False, emit_rules=False,
    ).serialize()
    graph = Graph().parse(data=turtle, format="turtle")
    require(all(isinstance(p, URIRef) for _, p, _ in graph), "Non-IRI predicate in generator output")
    return graph


def identify_and_skolemize(graph: Graph, view: SchemaView, profile: dict,
                           slots: dict) -> tuple[dict, dict]:
    """Steps 1–2: assert native class targets and match paths, not bnode IDs."""
    nodes = {c: shape_iri(profile, c) for c in profile["classes"]}
    require(set(graph.subjects(RDF.type, SH.NodeShape)) == set(nodes.values()),
            "Unexpected native NodeShape coverage")
    props = {key: property_iri(profile, key) for key in slots}
    rename = {}
    for c, node in nodes.items():
        require(set(graph.objects(node, SH.targetClass)) == {expand(view.get_class(c).class_uri)},
                f"{c}: unexpected sh:targetClass")
        expected = {expand(p): (c, p) for cc, p in slots if cc == c}
        seen = set()
        for old in graph.objects(node, SH.property):
            paths = list(graph.objects(old, SH.path))
            require(isinstance(old, BNode) and old not in rename and len(paths) == 1
                    and paths[0] in expected and paths[0] not in seen,
                    f"{c}: unexpected or duplicate native PropertyShape/path {paths}")
            seen.add(paths[0])
            rename[old] = props[expected[paths[0]]]
        require(seen == set(expected), f"{c}: missing native PropertyShapes")
    for s, p, o in list(graph):
        if s in rename or o in rename:
            graph.remove((s, p, o))
            graph.add((rename.get(s, s), p, rename.get(o, o)))
    return nodes, props


def list_cells(graph: Graph, head) -> set:
    """Walk a well-formed RDF list without following rdf:first objects."""
    cells = set()
    while head != RDF.nil:
        require(isinstance(head, BNode) and head not in cells,
                f"Invalid or circular RDF list: {head}")
        cells.add(head)
        first, rest = list(graph.objects(head, RDF.first)), list(graph.objects(head, RDF.rest))
        require(len(first) == len(rest) == 1, f"Malformed list cell: {head}")
        head = rest[0]
    return cells


def strip_generator_extras(graph: Graph, nodes: dict, props: dict) -> None:
    """Step 3: remove only known extras; preserve any still-referenced list."""
    candidates = set()
    for s, _, head in list(graph.triples((None, SH.ignoredProperties, None))):
        candidates.update(list_cells(graph, head))
        graph.remove((s, SH.ignoredProperties, head))
    # A candidate is retained if referenced by anything outside the removed
    # list chain, or downstream of a retained candidate. Never delete sh:in.
    retained = {o for s, p, o in graph if o in candidates and
                (s not in candidates or p != RDF.rest)}
    for head in list(retained):
        retained.update(list_cells(graph, head))
    for cell in candidates - retained:
        require(set(graph.predicates(cell)) == {RDF.first, RDF.rest},
                f"Unexpected metadata on ignoredProperties list cell: {cell}")
        graph.remove((cell, None, None))
    for node in nodes.values():
        for predicate in (SH.closed, RDFS.comment):
            graph.remove((node, predicate, None))
    for prop in props.values():
        for predicate in (SH.order, SH["class"]):
            graph.remove((prop, predicate, None))
        graph.remove((prop, RDF.type, SH.PropertyShape))


def replace(graph: Graph, subject, predicate, value) -> None:
    graph.remove((subject, predicate, None))
    if value is not None:
        graph.add((subject, predicate, value))


def reconcile_semantics(graph: Graph, view: SchemaView, nodes: dict, props: dict,
                        slots: dict, rules: dict) -> None:
    """Steps 4–5: exact language tags, effective counts, technical range."""
    for c, node in nodes.items():
        replace(graph, node, RDFS.label, Literal(view.get_class(c).title, lang="en"))
    for key, prop in props.items():
        slot, rule = slots[key], rules[key]
        replace(graph, prop, SH.name, Literal(slot.title, lang="en"))
        replace(graph, prop, SH.description, Literal(slot.description.strip(), lang="en"))
        card = cardinality(slot)
        for predicate, value in ((SH.minCount, card["minimum_cardinality"]),
                                 (SH.maxCount, card["maximum_cardinality"])):
            replace(graph, prop, predicate, Literal(value) if value else None)
        for predicate, field in ((SH.datatype, "sh:datatype"), (SH.node, "sh:node"),
                                 (SH.nodeKind, "sh:nodeKind")):
            replace(graph, prop, predicate, expand(rule[field]) if rule[field] is not None else None)


def apply_realization(graph: Graph, props: dict, rules: dict, entries: dict) -> None:
    """Step 6: emit allowlisted profile and vocabulary terms with exact types."""
    for key, prop in props.items():
        rule, entry = rules[key], entries.get(key, {})
        replace(graph, prop, DASH_VIEWER, expand(rule["dash:viewer"]))
        replace(graph, prop, DASH_EDITOR, expand(rule["dash:editor"]))
        replace(graph, prop, SH.uniqueLang,
                Literal(True, datatype=XSD.boolean) if rule.get("sh:uniqueLang") else None)
        replace(graph, prop, SH.defaultValue, URIRef(rule["sh:defaultValue"])
                if "sh:defaultValue" in rule else None)
        pattern = entry["pattern"] if entry.get("mode") == "enforced_uri_pattern" else rule.get("sh:pattern")
        replace(graph, prop, SH.pattern, Literal(pattern) if pattern is not None else None)
        require(not list(graph.objects(prop, SH["in"])), f"{key}: unexpected native sh:in")
        if entry.get("mode") == "enforced_sh_in":
            require(rule["dash:editor"] == entry["editor_override"] == "dash:EnumSelectEditor"
                    and rule["sh:nodeKind"] == "sh:IRI", f"{key}: invalid enum realization")
            # Stable, property-specific identifiers avoid collision across lists.
            digest = hashlib.sha256(str(prop).encode()).hexdigest()
            cells = [BNode(f"list_{digest}_{i}") for i in range(len(entry["values"]))]
            graph.add((prop, SH["in"], cells[0]))
            for i, value in enumerate(entry["values"]):
                graph.add((cells[i], RDF.first, URIRef(value)))
                graph.add((cells[i], RDF.rest, cells[i + 1] if i + 1 < len(cells) else RDF.nil))


def verify_invariants(graph: Graph, nodes: dict, props: dict, entries: dict) -> None:
    """Step 7: strict graph-wide subject/predicate/term and list invariants."""
    require(len(SHAPE_PREDICATES) == 18, "Internal predicate allowlist mismatch")
    node_set, prop_set = set(nodes.values()), set(props.values())
    require(set(graph.subjects(RDF.type, SH.NodeShape)) == node_set and
            set(graph.objects(None, SH.property)) == prop_set, "Unexpected shape coverage")
    for c, node in nodes.items():
        require(set(graph.objects(node, RDF.type)) == {SH.NodeShape} and
                len(list(graph.objects(node, RDFS.label))) == 1 and
                len(list(graph.objects(node, SH.targetClass))) == 1,
                f"{c}: incorrect NodeShape type/label/target")
        require(set(graph.objects(node, SH.property)) == {v for k, v in props.items() if k[0] == c},
                f"{c}: incorrect property attachment")
    cells = set()
    for key, prop in props.items():
        require(set(graph.objects(prop, SH.path)) == {expand(key[1])} and
                all(len(list(graph.objects(prop, p))) == 1 for p in
                    (SH.name, SH.description, DASH_VIEWER, DASH_EDITOR)),
                f"{key}: incomplete or incorrect PropertyShape")
        heads = list(graph.objects(prop, SH["in"]))
        entry = entries.get(key, {})
        if entry.get("mode") == "enforced_sh_in":
            require(len(heads) == 1, f"{key}: missing or duplicate sh:in")
            linked = list_cells(graph, heads[0])
            require(not linked & cells, f"{key}: shared RDF list cells")
            cells.update(linked)
            require(list(Collection(graph, heads[0])) == [URIRef(v) for v in entry["values"]],
                    f"{key}: enum value/order mismatch")
        else:
            require(not heads, f"{key}: unexpected sh:in")
        require(set(graph.objects(prop, SH.node)) <= node_set, f"{key}: unresolved nested shape")
        for predicate in (SH.minCount, SH.maxCount):
            vals = list(graph.objects(prop, predicate))
            require(not vals or vals == [Literal(1)], f"{key}: invalid count")
    iris = {RDF.type, SH.targetClass, SH.property, SH.path, SH.datatype, SH.node,
            SH.nodeKind, SH.defaultValue, DASH_VIEWER, DASH_EDITOR}
    for s, p, o in graph:
        require(isinstance(p, URIRef), f"Non-IRI predicate {p}")
        allowed = NODE_PREDICATES if s in node_set else PROPERTY_PREDICATES if s in prop_set else (
            {RDF.first, RDF.rest} if s in cells else set())
        require(p in allowed, f"Unexpected subject or predicate: {s} {p}")
        if p in iris:
            require(isinstance(o, URIRef), f"{s} {p}: expected IRI")
        elif p in {RDFS.label, SH.name, SH.description}:
            require(isinstance(o, Literal) and o.language == "en", f"{s} {p}: expected @en")
        elif p == SH.pattern:
            require(isinstance(o, Literal) and o.language is None and o.datatype is None,
                    f"{s}: pattern must be plain literal")
        elif p == SH.uniqueLang:
            require(o == Literal(True, datatype=XSD.boolean), f"{s}: invalid uniqueLang")
        elif p == RDF.first:
            require(isinstance(o, URIRef), f"{s}: non-IRI sh:in term")
        elif p == RDF.rest:
            require(o in cells or o == RDF.nil, f"{s}: invalid list rest")


def split_piece(graph: Graph, node: URIRef) -> Graph:
    """Include the node, its own properties and their RDF collections only."""
    piece = Graph(bind_namespaces="none")
    for prefix, iri in PUBLISHED_PREFIXES.items():
        piece.bind(prefix, iri, override=True, replace=True)
    subjects = {node, *graph.objects(node, SH.property)}
    for prop in list(subjects):
        for head in graph.objects(prop, SH["in"]):
            subjects.update(list_cells(graph, head))
    for subject in sorted(subjects, key=str):
        for triple in sorted(graph.triples((subject, None, None)), key=lambda t: tuple(map(str, t))):
            piece.add(triple)
    return piece


def generate(schema_path: Path, root: Path, profile_path: Path, vocabulary_path: Path,
             schema_dir: Path, output_dir: Path) -> list[Path]:
    """Validate all pieces including serialization round trip before writing."""
    profile, vocab, vocab_schema = load_config(root, profile_path, vocabulary_path, schema_dir)
    view = SchemaView(str(schema_path))
    require(not view.schema.imports and not view.schema.slots, "Expected standalone derived FDP")
    verify_prefixes(view)
    slots = validate_semantics(view, profile, vocab, vocab_schema, derived=True)
    rules, entries = flattened(profile["properties"]), flattened(vocab["entries"])
    graph = base_graph(schema_path)
    nodes, props = identify_and_skolemize(graph, view, profile, slots)
    strip_generator_extras(graph, nodes, props)
    reconcile_semantics(graph, view, nodes, props, slots, rules)
    apply_realization(graph, props, rules, entries)
    verify_invariants(graph, nodes, props, entries)
    prepared = {}
    for c, node in sorted(nodes.items()):
        piece = split_piece(graph, node)
        turtle = piece.serialize(format="turtle")
        parsed = Graph().parse(data=turtle, format="turtle")
        require(isomorphic(piece, parsed), f"{c}: Turtle serialization changed graph")
        conforms, _, report = meta_validate(parsed, inference="none", allow_warnings=False)
        require(conforms, f"{c}: meta-SHACL failed: {report}")
        filename = profile["classes"][c]["piece_filename"]
        prepared[filename] = turtle
        print(f"{filename}: {len(parsed)} triples; {report.strip()}")
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, turtle in prepared.items():
        (output_dir / name).write_text(turtle, encoding="utf-8")
    print(f"Generated {len(prepared)} pieces / {len(props)} property shapes / {len(graph)} triples")
    return [output_dir / name for name in prepared]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--derived", type=Path, required=True, help="Standalone derived-fdp.yaml")
    parser.add_argument("--profile", type=Path, default=Path("profiles/fdp.yaml"))
    parser.add_argument("--vocabularies", type=Path, default=Path("vocabularies/vocabularies.yaml"))
    parser.add_argument("--schema-dir", type=Path, default=Path("Documents/linkml-migration/schemas"))
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        generate(args.derived, args.root, args.profile, args.vocabularies,
                 args.schema_dir, args.output_dir)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Generation failed: {exc}\n")


if __name__ == "__main__":
    main()
