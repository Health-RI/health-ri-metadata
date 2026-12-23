"""Generate Reference SHACL directly from the canonical LinkML and vocabulary inputs.

The existing FDP profile, derived schema, publication configuration and artifacts
are neither inputs nor outputs. Vocabulary registry modes are preserved as-is;
guidance-only vocabularies and TSVs do not become new validation constraints.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import tempfile

from linkml_runtime.dumpers import yaml_dumper
from linkml_runtime.utils.schemaview import SchemaView
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.collection import Collection
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, RDFS, SH

if __package__:
    from .compose_profile import (DATATYPES, annotation, cardinality,
                                  expand, flattened, pair_slots, read_yaml, require,
                                  validate_document, verify_prefixes, verify_tsv)
    from .generate_shacl import (base_graph, identify_and_skolemize, list_cells,
                                 reconcile_semantics, replace, split_piece, strip_generator_extras)
    from .package_artifacts import file_record, graph_union, write_union
else:
    from compose_profile import (DATATYPES, annotation, cardinality,
                                 expand, flattened, pair_slots, read_yaml, require,
                                 validate_document, verify_prefixes, verify_tsv)
    from generate_shacl import (base_graph, identify_and_skolemize, list_cells,
                                reconcile_semantics, replace, split_piece, strip_generator_extras)
    from package_artifacts import file_record, graph_union, write_union

REFERENCE = Path("schema/health-ri-core.yaml")
VOCABULARIES = Path("vocabularies/vocabularies.yaml")
VOCABULARY_CONTRACT = Path("Documents/linkml-migration/schemas/vocabularies.schema.json")
DESTINATION = Path("Formalisation(shacl)/Reference")
NAMESPACE = "http://data.health-ri.nl/core/reference/"
PIECES_DIR = Path("PiecesShape")
COMBINED = Path("ValidationShape/HRI-Reference-Datamodel-shapes.ttl")
MANIFEST = Path("reference-shacl-manifest.json")
SCHEMA_DIR = VOCABULARY_CONTRACT.parent
REFERENCE_SOURCES = (
    REFERENCE, Path("schema/common.yaml"), Path("schema/catalogue-model.yaml"),
    Path("schema/supporting-entities.yaml"), Path("schema/tabular-model.yaml"), VOCABULARIES,
)


def vocabulary_entries(root: Path, slots: dict, schema_dir: Path = SCHEMA_DIR) -> dict:
    """Validate shared vocabulary inputs without loading any FDP profile."""
    registry = read_yaml(root / VOCABULARIES)
    contract = validate_document(registry, root / schema_dir / VOCABULARY_CONTRACT.name)
    require(registry["scope"] == "full", "Expected full Reference vocabulary registry")
    entries = flattened(registry["entries"])
    expected = {(c, p) for c, definition in
                contract["properties"]["entries"]["properties"].items()
                for p in definition["properties"] if (c, p) in slots}
    require(set(entries) == expected and len(entries) == 49, "Reference vocabulary pair mismatch")
    for key, entry in entries.items():
        mode = entry["mode"]
        if mode in ("enforced_sh_in", "enforced_uri_pattern"):
            require(slots[key].range == "uri", f"{key}: vocabulary constraint requires an IRI range")
        elif mode == "value_list_tsv":
            verify_tsv(root, entry["tsv"])
    return entries


def native_identity(view: SchemaView) -> dict:
    """The native naming convention is shared with the existing adapter.

    This registry is computed from the canonical schema, not profiles/fdp.yaml.
    Only the native shape identifiers are used, before assigning Reference IRIs.
    """
    return {"target_namespace": str(view.namespaces()[view.schema.default_prefix]),
            "classes": {c: {"node_shape_name": c + "Shape"} for c in view.all_classes()}}


def reference_identity(graph: Graph, nodes: dict, props: dict) -> tuple[dict, dict]:
    """Rename every native shape ID; leave all RDF class and property URIs intact."""
    reference_nodes = {c: URIRef(NAMESPACE + c + "Shape") for c in nodes}
    reference_props = {key: URIRef(str(reference_nodes[key[0]]) + "#" + key[1]) for key in props}
    rename = {**{node: reference_nodes[c] for c, node in nodes.items()},
              **{prop: reference_props[key] for key, prop in props.items()}}
    for s, p, o in list(graph):
        if s in rename or o in rename:
            graph.remove((s, p, o))
            graph.add((rename.get(s, s), p, rename.get(o, o)))
    return reference_nodes, reference_props


def range_realization(view: SchemaView, slots: dict) -> tuple[dict, dict]:
    """Use only canonical effective ranges, never a profile override."""
    rules, modeled = {}, {}
    classes = view.all_classes()
    for key, slot in slots.items():
        name = slot.range
        conceptual = expand(annotation(slot, "conceptual_range_curie"))
        if name in classes:
            require(conceptual == expand(classes[name].class_uri), f"{key}: class range mismatch")
            kind = "sh:BlankNodeOrIRI"
            modeled[key] = conceptual
        elif name == "uri":
            kind = "sh:IRI"
        elif name == "rdf_literal" or name in DATATYPES:
            kind = "sh:Literal"
            require(conceptual == expand(DATATYPES.get(name, "rdfs:Literal")),
                    f"{key}: datatype range mismatch")
        else:
            raise ValueError(f"{key}: unsupported Reference range {name}")
        # The common reconciliation utility accepts the existing realization
        # fields, here derived solely from A. No nested shape validation.
        rules[key] = {"sh:nodeKind": kind, "sh:datatype": DATATYPES.get(name), "sh:node": None}
    return rules, modeled


def apply_vocabulary(graph: Graph, props: dict, entries: dict) -> None:
    """Carry through only the registry's existing validation modes.

    Do not copy editor/default fields or turn guidance into closed lists.
    The existing Distribution status list is deliberately not reconciled here:
    changing its policy is outside the approved independent generation work.
    """
    for key, entry in entries.items():
        prop = props[key]
        if entry["mode"] == "enforced_uri_pattern":
            replace(graph, prop, SH.pattern, Literal(entry["pattern"]))
        elif entry["mode"] == "enforced_sh_in":
            require(not list(graph.objects(prop, SH["in"])), f"{key}: unexpected native sh:in")
            digest = hashlib.sha256(str(prop).encode()).hexdigest()
            head = BNode(f"list_{digest}")
            Collection(graph, head, [URIRef(v) for v in entry["values"]])
            graph.add((prop, SH["in"], head))


def verify_reference(graph: Graph, view: SchemaView, nodes: dict, props: dict,
                     slots: dict, rules: dict, modeled: dict, entries: dict) -> None:
    """Fail closed on unexpected predicates, missing pairs or wrong realization."""
    require(set(graph.subjects(RDF.type, SH.NodeShape)) == set(nodes.values()) and
            set(graph.objects(None, SH.property)) == set(props.values()),
            "Reference shape coverage mismatch")
    allowed_nodes = {RDF.type, RDFS.label, SH.targetClass, SH.property}
    allowed_props = {SH.path, SH.name, SH.description, SH.minCount, SH.maxCount,
                     SH.nodeKind, SH.datatype, SH["class"], SH["in"], SH.pattern}
    cells = set()
    for c, node in nodes.items():
        require(set(graph.objects(node, SH.targetClass)) == {expand(view.get_class(c).class_uri)}
                and set(graph.objects(node, SH.property)) == {v for k, v in props.items() if k[0] == c},
                f"{c}: Reference target or property attachment mismatch")
    for key, prop in props.items():
        slot = slots[key]
        card = cardinality(slot)
        rule = rules[key]
        expected = {
            SH.path: expand(key[1]), SH.name: Literal(slot.title, lang="en"),
            SH.description: Literal(slot.description.strip(), lang="en"),
            SH.minCount: Literal(card["minimum_cardinality"]) if card["minimum_cardinality"] else None,
            SH.maxCount: Literal(card["maximum_cardinality"]) if card["maximum_cardinality"] else None,
            SH.nodeKind: expand(rule["sh:nodeKind"]),
            SH.datatype: expand(rule["sh:datatype"]) if rule["sh:datatype"] else None,
            SH["class"]: modeled.get(key),
        }
        entry = entries.get(key, {})
        expected[SH.pattern] = Literal(entry["pattern"]) if entry.get("mode") == "enforced_uri_pattern" else None
        for predicate, value in expected.items():
            require(set(graph.objects(prop, predicate)) == ({value} if value is not None else set()),
                    f"{key}: unexpected {predicate}")
        heads = list(graph.objects(prop, SH["in"]))
        if entry.get("mode") == "enforced_sh_in":
            require(len(heads) == 1, f"{key}: missing or duplicate sh:in")
            linked = list_cells(graph, heads[0])
            require(not linked & cells, f"{key}: shared list cells")
            cells.update(linked)
            require(list(Collection(graph, heads[0])) == [URIRef(v) for v in entry["values"]],
                    f"{key}: vocabulary list mismatch")
        else:
            require(not heads, f"{key}: unexpected closed vocabulary")
    node_set, prop_set = set(nodes.values()), set(props.values())
    for s, p, _ in graph:
        allowed = (allowed_nodes if s in node_set else allowed_props if s in prop_set
                   else {RDF.first, RDF.rest} if s in cells else set())
        require(isinstance(p, URIRef) and p in allowed, f"Unexpected Reference subject or predicate: {s} {p}")


def generate_reference(root: Path, output_dir: Path, schema_dir: Path = SCHEMA_DIR) -> list[Path]:
    """Compose the canonical schema in scratch and publish 19 pieces and one union.

    Output must be absent or empty, just like the existing FDP package builder.
    Every graph is validated and serialized before anything is published.
    """
    root, output_dir = Path(root).resolve(), Path(output_dir).resolve()
    require(not output_dir.exists() or (output_dir.is_dir() and not any(output_dir.iterdir())),
            f"Output directory must be absent or empty: {output_dir}")
    view = SchemaView(str(root / REFERENCE))
    verify_prefixes(view)
    view.merge_imports()
    verify_prefixes(view)
    view.schema.source_file = None
    slots = pair_slots(view)
    require(len(view.all_classes()) == 19 and len(slots) == 165 and
            not view.class_induced_slots("Resource"),
            "Expected 19 Reference classes, 165 pairs and empty Resource")
    entries = vocabulary_entries(root, slots, schema_dir)
    rules, modeled = range_realization(view, slots)

    with tempfile.TemporaryDirectory() as directory:
        stage = Path(directory)
        schema = stage / "consolidated-reference.yaml"
        schema.write_text(yaml_dumper.dumps(view.schema), encoding="utf-8")
        graph = base_graph(schema)
        nodes, props = identify_and_skolemize(graph, view, native_identity(view), slots)
        strip_generator_extras(graph, nodes, props)
        nodes, props = reference_identity(graph, nodes, props)
        reconcile_semantics(graph, view, nodes, props, slots, rules)
        for key, target in modeled.items():
            replace(graph, props[key], SH["class"], target)
        apply_vocabulary(graph, props, entries)
        verify_reference(graph, view, nodes, props, slots, rules, modeled, entries)

        prepared, pieces = [], []
        for c, node in sorted(nodes.items()):
            relative = PIECES_DIR / f"hriref-{c.lower()}.ttl"
            pieces.append(write_union(split_piece(graph, node), stage / relative))
            prepared.append(relative)
        union = graph_union(pieces)
        require(isomorphic(graph, union), "Reference pieces do not reproduce the full graph")
        write_union(union, stage / COMBINED)
        prepared.append(COMBINED)
        for relative in prepared:
            path = output_dir / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((stage / relative).read_bytes())
    print(f"Generated {len(nodes)} Reference pieces / {len(props)} property shapes / 1 combined graph")
    return [output_dir / p for p in prepared]


def package_reference(root: Path, output_dir: Path, schema_dir: Path = SCHEMA_DIR) -> Path:
    """Build the Reference distribution and its independent provenance manifest."""
    root, output_dir = Path(root).resolve(), Path(output_dir).resolve()
    require(not output_dir.exists() or (output_dir.is_dir() and not any(output_dir.iterdir())),
            f"Output directory must be absent or empty: {output_dir}")
    paths = generate_reference(root, output_dir / "Reference", schema_dir)
    registry = read_yaml(root / VOCABULARIES)
    sources = {*REFERENCE_SOURCES, *(Path(e["tsv"]["path"]) for e in flattened(registry["entries"]).values()
                                    if e["mode"] == "value_list_tsv")}
    records = {p: file_record(p, output_dir, Graph().parse(p, format="turtle")) for p in paths}
    combined = output_dir / "Reference" / COMBINED
    manifest = {
        "manifest_schema_version": "1.0.0",
        "model_version": SchemaView(str(root / REFERENCE)).schema.version,
        "baseline_anchor_commit": registry["baseline_commit"],
        "toolchain": {"python": platform.python_version(),
                      **{name: version(name) for name in
                         ("linkml", "linkml-runtime", "rdflib", "pyshacl", "PyYAML", "jsonschema")}},
        "authoritative_sources": [file_record(root / p, root) for p in sorted(sources)],
        "generated_artifacts": {
            "pieces": [records[p] for p in sorted(paths) if p != combined],
            "validation": [records[combined]],
        },
    }
    path = output_dir / MANIFEST
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--schema-dir", type=Path, default=SCHEMA_DIR)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="Absent or empty directory for the Reference distribution")
    args = parser.parse_args()
    try:
        generate_reference(args.root, args.output_dir, args.schema_dir)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Reference generation failed: {exc}\n")


if __name__ == "__main__":
    main()
