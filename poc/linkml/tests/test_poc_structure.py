"""Category A: structural, deterministic, metadata and RDF equivalence proofs."""
import json

import pytest
from linkml_runtime.utils.schemaview import SchemaView
from pyshacl.entrypoints import meta_validate
from rdflib import BNode, Literal, Namespace, URIRef
from rdflib.compare import graph_diff, isomorphic, to_isomorphic
from rdflib.namespace import OWL, RDF, RDFS, SH

from poc.linkml.tests._support import (
    DASH, GENERATED, HRI_SHAPES, POC, SELECTION, frozen_piece, frozen_workbook,
    generated_piece, linkml_cli, list_nodes, property_shape, published_prefixes,
    union, workbook_cells,
)

XSD = Namespace("http://www.w3.org/2001/XMLSchema#")
SCHEMA_PATHS = (POC / "schema/health-ri-core.yaml",
                GENERATED / "consolidated-reference.yaml", GENERATED / "derived-fdp.yaml")
ANNOTATION_COLUMNS = {
    "property_curie": "C", "usage_note": "E", "requirement_level": "F",
    "conceptual_range": "G", "source_cardinality": "H", "modelling_history": "I",
    "constraint_source": "J", "ckan_field": "K",
}


def slots(view, name):
    return {str(slot.annotations["property_curie"].value): slot
            for slot in view.class_induced_slots(name)}


def bounds(slot):
    return (slot.required, slot.recommended, slot.multivalued,
            slot.minimum_cardinality, slot.maximum_cardinality)


def test_regeneration_byte_identical(regenerated):
    expected = {p.relative_to(GENERATED) for p in GENERATED.rglob("*") if p.is_file()}
    actual = {p.relative_to(regenerated) for p in regenerated.rglob("*") if p.is_file()}
    assert len(expected) == 6 and actual == expected
    for name in sorted(expected):
        assert (regenerated / name).read_bytes() == (GENERATED / name).read_bytes(), name


@pytest.mark.parametrize("schema", SCHEMA_PATHS, ids=["root", "reference", "fdp"])
@pytest.mark.parametrize("operation", ["validate", "lint"])
def test_schema_cli(schema, operation):
    args = [operation]
    if operation == "lint":
        args += ["--config", POC / ".linkmllint.yaml", "--format", "json"]
    result = linkml_cli(*args, schema)
    assert result.returncode == 0, result.stdout + result.stderr
    if operation == "lint":
        assert json.loads(result.stdout) == []
    else:
        assert result.stdout.strip() == "No issues found"


@pytest.mark.parametrize("schema", SCHEMA_PATHS[1:], ids=["reference", "fdp"])
def test_published_prefixes(schema):
    view = SchemaView(str(schema))
    expected = published_prefixes()
    assert len(expected) == 25 and expected["schema"] == "https://schema.org/"
    for key, iri in expected.items():
        assert view.schema.prefixes[key].prefix_reference == iri
        assert str(view.namespaces()[key]) == iri


def test_cardinality_and_range_isolation():
    ref, fdp = (SchemaView(str(p)) for p in SCHEMA_PATHS[1:])
    assert set(ref.all_classes()) == set(fdp.all_classes()) == set(SELECTION)
    assert bounds(slots(ref, "Catalog")["dcat:dataset"]) == (True, False, True, 1, None)
    assert bounds(slots(fdp, "Catalog")["dcat:dataset"]) == (False, True, True, None, None)
    assert bounds(slots(ref, "Distribution")["dct:title"]) == (False, True, True, None, None)
    assert bounds(slots(fdp, "Distribution")["dct:title"]) == (True, False, True, 1, None)
    assert bounds(slots(ref, "Dataset")["dct:title"]) == bounds(
        slots(fdp, "Dataset")["dct:title"]) == (True, False, True, 1, None)
    for class_name, curie in (("Catalog", "dcat:dataset"), ("Dataset", "dcat:hasVersion")):
        before, after = slots(ref, class_name)[curie], slots(fdp, class_name)[curie]
        assert before.range == "Dataset" and before.inlined and before.inlined_as_list
        assert after.range == "uri" and not after.inlined and not after.inlined_as_list
    assert slots(ref, "Dataset")["dcat:contactPoint"].range == "Kind"
    assert slots(fdp, "Dataset")["dcat:contactPoint"].range == "Kind"
    assert not fdp.schema.slots
    assert all(not c.slots and not c.slot_usage for c in fdp.schema.classes.values())


@pytest.mark.parametrize("class_name", SELECTION)
def test_all_reference_metadata(class_name):
    ref, fdp = (SchemaView(str(p)) for p in SCHEMA_PATHS[1:])
    original, derived = slots(ref, class_name), slots(fdp, class_name)
    assert set(original) == set(derived) == set(SELECTION[class_name][1])
    sheet_name = "Catalogue" if class_name == "Catalog" else class_name
    cells = workbook_cells(frozen_workbook()[sheet_name])
    for key, slot in original.items():
        annotation = {k: str(v.value) for k, v in slot.annotations._items()}
        row = next(cell[1:] for cell, value in cells.items() if cell.startswith("C") and value == key)
        assert annotation["source_sheet"] == sheet_name
        assert annotation["source_row"] == row
        assert slot.title == cells["A" + row]
        assert slot.description == cells["B" + row].strip()
        for tag, column in ANNOTATION_COLUMNS.items():
            value = cells.get(column + row)
            assert annotation.get(tag) == (str(value) if value is not None else None), (key, tag)
        assert annotation["conceptual_range_curie"] == cells["G" + row].removesuffix(" (IRI)")
        assert derived[key].annotations == slot.annotations


@pytest.mark.parametrize("class_name", SELECTION)
def test_frozen_isomorphism(class_name, regenerated):
    actual = generated_piece(class_name, regenerated / "PiecesShape")
    baseline = frozen_piece(class_name)
    expected_count = SELECTION[class_name][2]
    assert len(actual) == len(baseline) == expected_count
    assert isomorphic(baseline, actual)
    common, missing, extra = graph_diff(to_isomorphic(baseline), to_isomorphic(actual))
    assert len(common) == expected_count and len(missing) == len(extra) == 0


@pytest.mark.parametrize("class_name", [*SELECTION, "union"])
def test_meta_shacl(class_name, regenerated):
    pieces = regenerated / "PiecesShape"
    graph = (union(generated_piece(c, pieces) for c in SELECTION) if class_name == "union"
             else generated_piece(class_name, pieces))
    conforms, _, report = meta_validate(graph, inference="none", allow_warnings=False)
    assert conforms, report


def test_predicate_allowlist_and_rdf_types(gen_shapes, base_shapes):
    graph = gen_shapes
    nodes = {HRI_SHAPES[f"{c}Shape"] for c in SELECTION}
    props = {property_shape(c, p) for c, (_, pairs, _) in SELECTION.items() for p in pairs}
    node_predicates = {RDF.type, RDFS.label, SH.property, SH.targetClass}
    prop_predicates = {DASH.viewer, DASH.editor, SH.datatype, SH.defaultValue, SH.description,
                       SH["in"], SH.maxCount, SH.minCount, SH.name, SH.node, SH.nodeKind,
                       SH.path, SH.pattern, SH.uniqueLang}
    assert len(node_predicates | prop_predicates) == 18
    assert set(graph.subjects(RDF.type, SH.NodeShape)) == nodes
    assert set(graph.objects(None, SH.property)) == props
    assert len(graph) == len(base_shapes) == 149
    assert isomorphic(graph, base_shapes)
    assert not list(graph.subjects(RDF.type, OWL.Ontology))
    assert not list(graph.subjects(RDF.type, SH.PropertyShape))
    lists = set()
    for head in graph.objects(None, SH["in"]):
        lists |= list_nodes(graph, head)
    assert len(lists) == 12
    assert all(isinstance(cell, BNode) for cell in lists)
    for s, p, o in graph:
        assert isinstance(p, URIRef)
        allowed = node_predicates if s in nodes else prop_predicates if s in props else (
            {RDF.first, RDF.rest} if s in lists else set())
        assert p in allowed, (s, p)
        if p in {RDF.type, SH.property, SH.targetClass, DASH.viewer, DASH.editor, SH.path,
                 SH.datatype, SH.node, SH.nodeKind, SH.defaultValue, RDF.first}:
            assert isinstance(o, URIRef)
        elif p in {RDFS.label, SH.name, SH.description}:
            assert isinstance(o, Literal) and o.language == "en"
        elif p in {SH.minCount, SH.maxCount}:
            assert isinstance(o, Literal) and o.datatype == XSD.integer and o.toPython() == 1
        elif p == SH.uniqueLang:
            assert o == Literal(True, datatype=XSD.boolean)
        elif p == SH.pattern:
            assert isinstance(o, Literal) and o.datatype is None and o.language is None
        elif p == RDF.rest:
            assert o in lists or o == RDF.nil
    assert len(list(graph.triples((None, SH.defaultValue, None)))) == 1
    assert len(list(graph.triples((None, SH.uniqueLang, None)))) == 2
