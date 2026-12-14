from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, PROV, RDF, SH
from rdflib.term import Node

CORE_SHAPES = Path(__file__).resolve().parents[1] / "Formalisation(shacl)" / "Core"
HRI = Namespace("http://data.health-ri.nl/core/p2/")
ACTIVITY = URIRef("https://example.org/activity")
GENERATION_SHAPE = HRI["DatasetShape#prov:wasGeneratedBy"]
ACTIVITY_TYPE_SHAPE = HRI["ActivityShape#dct:type"]


@pytest.fixture(
    scope="module",
    params=[
        pytest.param(sorted((CORE_SHAPES / "PiecesShape").glob("hrishapes-*.ttl")), id="individual-shapes"),
        pytest.param([CORE_SHAPES / "FairDataPointShape" / "Dataset.ttl"], id="fdp-dataset-bundle"),
        pytest.param([CORE_SHAPES / "ValidationShape" / "HRI-Datamodel-shapes.ttl"], id="combined-validation"),
    ],
)
def dataset_shapes(request: pytest.FixtureRequest) -> Graph:
    shapes = Graph()
    for path in request.param:
        shapes.parse(path, format="turtle")
    assert (HRI.DatasetShape, SH.targetClass, DCAT.Dataset) in shapes
    assert (HRI.ActivityShape, SH.targetClass, PROV.Activity) in shapes
    assert (HRI.DatasetShape, SH.property, GENERATION_SHAPE) in shapes
    return shapes


def _root_results(report: Graph) -> set[Node]:
    (validation_report,) = report.subjects(RDF.type, SH.ValidationReport)
    return set(report.objects(validation_report, SH.result))


def _result_signature(report: Graph, result: Node) -> tuple[Node | None, ...]:
    return tuple(
        report.value(result, predicate, any=False)
        for predicate in (
            SH.focusNode,
            SH.resultPath,
            SH.sourceConstraintComponent,
            SH.resultSeverity,
            SH.sourceShape,
            SH.value,
        )
    )


@pytest.mark.parametrize(
    ("activity", "declare_activity"),
    [
        pytest.param(None, False, id="no-activity"),
        pytest.param(BNode(), True, id="inline-activity"),
        pytest.param(ACTIVITY, True, id="named-activity"),
        pytest.param(ACTIVITY, False, id="external-iri"),
    ],
)
def test_dataset_conforms_with_optional_generation_activity(
    canonical_dataset, dataset_shapes, activity, declare_activity
):
    data, dataset = canonical_dataset
    assert (dataset, PROV.wasGeneratedBy, None) not in data
    if activity is not None:
        data.add((dataset, PROV.wasGeneratedBy, activity))
        if declare_activity:
            data.add((activity, RDF.type, PROV.Activity))

    conforms, report, result_text = validate(data, shacl_graph=dataset_shapes)

    assert conforms, result_text
    assert not _root_results(report), result_text


def test_dataset_rejects_literal_generation_activity(canonical_dataset, dataset_shapes):
    data, dataset = canonical_dataset
    activity = Literal("activity")
    data.add((dataset, PROV.wasGeneratedBy, activity))

    conforms, report, result_text = validate(data, shacl_graph=dataset_shapes)

    assert not conforms, result_text
    results = _root_results(report)
    assert len(results) == 1, result_text
    (result,) = results
    assert _result_signature(report, result) == (
        dataset,
        PROV.wasGeneratedBy,
        SH.NodeKindConstraintComponent,
        SH.Violation,
        GENERATION_SHAPE,
        activity,
    ), result_text
    assert (result, SH.detail, None) not in report, result_text


def test_dataset_rejects_invalid_generation_activity_type(canonical_dataset, dataset_shapes):
    data, dataset = canonical_dataset
    activity = BNode()
    invalid_type = Literal("activity type")
    data.add((dataset, PROV.wasGeneratedBy, activity))
    data.add((activity, RDF.type, PROV.Activity))
    data.add((activity, DCTERMS.type, invalid_type))

    conforms, report, result_text = validate(data, shacl_graph=dataset_shapes)

    assert not conforms, result_text
    results = _root_results(report)
    assert len(results) == 2, result_text
    parent_signature = (
        dataset,
        PROV.wasGeneratedBy,
        SH.NodeConstraintComponent,
        SH.Violation,
        GENERATION_SHAPE,
        activity,
    )
    child_signature = (
        activity,
        DCTERMS.type,
        SH.NodeKindConstraintComponent,
        SH.Violation,
        ACTIVITY_TYPE_SHAPE,
        invalid_type,
    )
    parents = {result for result in results if _result_signature(report, result) == parent_signature}
    assert len(parents) == 1, result_text
    (parent,) = parents
    (direct_child,) = results - parents
    assert _result_signature(report, direct_child) == child_signature, result_text
    assert [_result_signature(report, detail) for detail in report.objects(parent, SH.detail)] == [child_signature], (
        result_text
    )
