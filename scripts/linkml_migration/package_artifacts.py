"""Build the full v2.1.0 parallel LinkML/SHACL release into an empty output directory.

Only the validated SSOT and versioned TSVs are build inputs; frozen SHACL and
Properties.yaml are comparison targets, never generation inputs.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform

from pyshacl.entrypoints import meta_validate
from rdflib import Graph, Literal, URIRef
from rdflib.compare import isomorphic, to_canonical_graph
from rdflib.namespace import OWL, RDF, RDFS, SH
import yaml

if __package__:
    from .compose_profile import (PUBLISHED_PREFIXES, compose, expand, flattened,
                                  load_config, require)
    from .generate_shacl import generate, shape_iri, property_iri
    from .generate_excel import EXCEL_FILENAME, generate_excel
else:
    from compose_profile import (PUBLISHED_PREFIXES, compose, expand, flattened,
                                 load_config, require)
    from generate_shacl import generate, shape_iri, property_iri
    from generate_excel import EXCEL_FILENAME, generate_excel

PROFILE = Path("profiles/fdp.yaml")
VOCAB = Path("vocabularies/vocabularies.yaml")
SCHEMA_DIR = Path("Documents/linkml-migration/schemas")
BASELINE = "a0643906a3f6f234d0fad6f39b44069b6edce91c"
MODEL_VERSION = "2.1.0"
SOURCE_PATHS = (
    Path("schema/health-ri-core.yaml"), Path("schema/common.yaml"),
    Path("schema/catalogue-model.yaml"), Path("schema/supporting-entities.yaml"),
    Path("schema/tabular-model.yaml"), PROFILE, VOCAB, Path(".linkmllint.yaml"),
)
PREDICATE_COUNTS = {
    "rdf:type": 19, "rdfs:label": 19, "sh:targetClass": 19,
    "sh:property": 165, "sh:path": 165, "sh:name": 165, "sh:description": 165,
    "sh:minCount": 48, "sh:maxCount": 72, "sh:nodeKind": 139, "sh:datatype": 20,
    "sh:node": 27, "sh:pattern": 15, "sh:defaultValue": 3, "sh:uniqueLang": 17,
    "sh:in": 2, "dash:viewer": 165, "dash:editor": 165,
}


def graph_union(graphs) -> Graph:
    """RDF union with consistent namespace bindings, preserving list structure."""
    result = Graph(bind_namespaces="none")
    for prefix, iri in PUBLISHED_PREFIXES.items():
        result.bind(prefix, iri, override=True, replace=True)
    for graph in graphs:
        result += graph
    return result


def assert_resolved(graph: Graph, label: str, *, declarations: Graph | None = None) -> None:
    """Pieces resolve in their union; standalone bundles resolve internally."""
    context = graph if declarations is None else declarations
    declared = set(context.subjects(RDF.type, SH.NodeShape))
    unresolved = set(graph.objects(None, SH.node)) - declared
    require(not unresolved, f"{label}: undeclared sh:node targets: {sorted(map(str, unresolved))}")


def assert_meta_shacl(graph: Graph, label: str) -> None:
    # pySHACL receives a fresh copy; the graph being serialized/hashed is untouched.
    conforms, _, report = meta_validate(graph_union([graph]), inference="none", allow_warnings=False)
    require(conforms, f"{label}: meta-SHACL failed: {report}")


def assert_full_pieces(graph: Graph, profile: dict) -> None:
    counts = Counter(p for _, p, _ in graph)
    expected = {expand(p): n for p, n in PREDICATE_COUNTS.items()}
    # RDF collection bookkeeping (3 + 9 enum terms) is not a shape predicate.
    expected.update({RDF.first: 12, RDF.rest: 12})
    require(counts == expected, f"Full piece predicate counts differ: {counts}")
    require(not list(graph.subjects(RDF.type, OWL.Ontology)) and
            all(isinstance(p, URIRef) for _, p, _ in graph) and
            all(isinstance(p, URIRef) for p in graph.objects(None, SH.property)),
            "Unexpected ontology header, literal predicate or unnamed PropertyShape")
    resource = shape_iri(profile, "Resource")
    require(set(graph.predicate_objects(resource)) == {
        (RDF.type, SH.NodeShape), (RDFS.label, Literal("Resource", lang="en")),
        (SH.targetClass, expand("dcat:Resource")),
    }, "Resource must be the exact zero-property NodeShape")
    r03 = property_iri(profile, ("Dataset", "prov:wasGeneratedBy"))
    require(set(graph.objects(r03, SH.node)) == {shape_iri(profile, "Activity")} and
            set(graph.objects(r03, SH.nodeKind)) == {SH.BlankNodeOrIRI} and
            all(not list(graph.objects(s, SH.nodeKind))
                for s in graph.subjects(SH.node, None) if s != r03),
            "R03 nested shape/nodeKind realization differs")
    assert_resolved(graph, "19-piece union")


def write_union(graph: Graph, path: Path) -> Graph:
    """Canonical blank-node IDs, published prefixes and a strict round-trip check."""
    canonical = graph_union([to_canonical_graph(graph)])
    turtle = canonical.serialize(format="turtle")
    parsed = Graph().parse(data=turtle, format="turtle")
    require(isomorphic(graph, parsed), f"{path.name}: serialization changed RDF graph")
    assert_resolved(parsed, path.name)
    assert_meta_shacl(parsed, path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(turtle, encoding="utf-8")
    print(f"{path.name}: {len(parsed)} triples; resolved sh:node; meta-SHACL conforms")
    return parsed


def properties_document(packaging: dict) -> dict:
    """Render the frozen publication interface solely from the profile."""
    names = {c: bundle["publication_name"] for c, bundle in packaging["bundles"].items()}
    return {
        "schemas": {names[c]: bundle["pieces"] for c, bundle in packaging["bundles"].items()},
        "parentChild": {names[c]: [names[child] for child in children]
                        for c, children in packaging["parent_child"].items()},
        "resources": {name: {"parentResource": names[record["parent_class"]],
                             "parentRelationIri": str(expand(record["property_curie"])),
                             "schema": names[record["schema_class"]]}
                      for name, record in packaging["resources"].items()},
        "schemasToPublish": [names[c] for c in packaging["schemas_to_publish"]],
        "schemaVersion": packaging["schema_version"],
        "inputDir": packaging["input_dir"],
        "piecesDir": packaging["pieces_dir"],
        "fairDataPointDir": packaging["fair_data_point_dir"],
        "validationDir": packaging["validation_dir"],
    }


def file_record(path: Path, base: Path, graph: Graph | None = None) -> dict:
    data = path.read_bytes()
    record = {"path": path.relative_to(base).as_posix(), "size_bytes": len(data),
              "sha256": hashlib.sha256(data).hexdigest()}
    if graph is not None:
        record.update(triple_count=len(graph), meta_shacl_conforms=True)
    return record


def package(root: Path, output_dir: Path, schema_dir: Path = SCHEMA_DIR) -> Path:
    """Compose, generate, validate and package the full model; return manifest path."""
    root, output_dir = Path(root).resolve(), Path(output_dir).resolve()
    schema_dir = Path(schema_dir)
    if not schema_dir.is_absolute():
        schema_dir = root / schema_dir
    require(not output_dir.exists() or (output_dir.is_dir() and not any(output_dir.iterdir())),
            f"Output directory must be absent or empty: {output_dir}")
    profile, vocab, vocab_schema = load_config(root, PROFILE, VOCAB, schema_dir)
    require(profile["scope"] == vocab["scope"] == "full", "Parallel packaging requires scope: full")
    packaging = profile["packaging"]
    require(packaging["schema_version"] == MODEL_VERSION and vocab["baseline_commit"] == BASELINE,
            "Unexpected model version or frozen baseline anchor")
    source_paths = [*SOURCE_PATHS, *(Path(e["tsv"]["path"]) for e in flattened(vocab["entries"]).values()
                                     if e["mode"] == "value_list_tsv")]
    require(len(set(source_paths)) == 10, "Expected seven SSOT files, lint policy and two TSVs")
    source_records = [file_record(root / p, root) for p in sorted(source_paths)]

    # 1. Composed, standalone distribution LinkML.
    reference, derived = compose(root, PROFILE, VOCAB, schema_dir, output_dir / "linkml")
    # 2. All 19 pieces. Parse once per piece to scope blank nodes independently.
    core = output_dir / "Core"
    paths = generate(derived, root, PROFILE, VOCAB, schema_dir, core / packaging["pieces_dir"])
    pieces = {p.name: Graph().parse(p, format="turtle") for p in paths}
    require(set(pieces) == {c["piece_filename"] for c in profile["classes"].values()},
            "Generated piece filenames differ from class registry")
    combined = graph_union(pieces.values())
    assert_full_pieces(combined, profile)
    for name, graph in pieces.items():
        assert_resolved(graph, name, declarations=combined)
        assert_meta_shacl(graph, name)
    # 3. Exact ordered bundle membership, union with graph semantics.
    bundles = {}
    for c, bundle in packaging["bundles"].items():
        name = profile["classes"][c]["fdp_bundle_filename"]
        path = core / packaging["fair_data_point_dir"] / name
        bundles[path] = write_union(graph_union(pieces[p] for p in bundle["pieces"]), path)
    # 4. Combined validation graph is strictly the entire 19-piece union.
    validation = core / packaging["validation_dir"] / "HRI-Datamodel-shapes.ttl"
    validated_combined = write_union(combined, validation)
    require(isomorphic(graph_union(pieces.values()), validated_combined),
            "Combined graph differs from full piece union")

    # 5. Properties.yaml: publication labels and list ordering are significant.
    properties = core / "Properties.yaml"
    properties.write_text(yaml.safe_dump(properties_document(packaging), sort_keys=False,
                                        allow_unicode=True, explicit_start=True), encoding="utf-8")

    # 6. Human-readable Reference workbook, using the freshly composed schema.
    excel = generate_excel(reference, root, profile, vocab, vocab_schema,
                           output_dir / "excel" / EXCEL_FILENAME)

    # 7. Manifest: no timestamp, absolute paths or self-referential digest.
    manifest = {
        "manifest_schema_version": "1.0.0", "model_version": MODEL_VERSION,
        "baseline_anchor_commit": BASELINE,
        "toolchain": {"python": platform.python_version(),
                      **{name: version(name) for name in
                         ("linkml", "linkml-runtime", "rdflib", "pyshacl", "PyYAML", "jsonschema", "openpyxl")}},
        "authoritative_sources": source_records,
        "generated_artifacts": {
            "linkml": [file_record(p, output_dir) for p in sorted((reference, derived))],
            "pieces": [file_record(p, output_dir, pieces[p.name]) for p in sorted(paths)],
            "fdp_bundles": [file_record(p, output_dir, bundles[p]) for p in sorted(bundles)],
            "validation": [file_record(validation, output_dir, validated_combined)],
            "config": [file_record(properties, output_dir)],
            "excel": [file_record(excel, output_dir)],
        },
    }
    manifest_path = output_dir / "release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Packaged {len(pieces)} pieces / {len(bundles)} bundles / 1 combined graph; "
          f"{len(combined)} union triples; wrote {manifest_path}")
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--schema-dir", type=Path, default=SCHEMA_DIR)
    args = parser.parse_args()
    try:
        package(args.root, args.output_dir, args.schema_dir)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Packaging failed: {exc}\n")


if __name__ == "__main__":
    main()
