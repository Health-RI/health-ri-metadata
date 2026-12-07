from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph
from rdflib.namespace import DCAT, DCTERMS, PROV, RDF, SH

CORE_SHAPES = Path("Formalisation(shacl)/Core")


@pytest.mark.parametrize(
    ("shacl", "example"),
    [
        ("Catalog", "example-catalog"),
        ("Dataset", "example-dataset"),
        ("Distribution", "example-distribution"),
        ("DataService", "example-dataservice"),
    ],
)
def test_core_shapes_examples(shacl, example):
    shacl_graph = get_shacl_path(shacl)
    example_graph = get_example_path(example)

    conform, _, result_text = validate(
        data_graph=example_graph,
        shacl_graph=shacl_graph,
        allow_warnings=False,
        meta_shacl=True,
    )
    assert conform, result_text


@pytest.mark.parametrize(
    ("shacl", "example"),
    [
        ("Dataset", "example-dataset-bad"),
        ("Dataset", "dataset-nomodified"),
        ("Dataset", "dataset-nopublisher"),
        ("Dataset", "dataset-nolicense"),
        ("Dataset", "dataset-nodescription"),
    ],
)
def test_core_shapes_negative(shacl, example):
    shacl_graph = get_shacl_path(shacl)
    example_graph = get_testcase_path(example)

    conform, _, result_text = validate(
        data_graph=example_graph,
        shacl_graph=shacl_graph,
        allow_warnings=False,
        meta_shacl=True,
    )
    assert not conform, result_text


@pytest.mark.parametrize(
    ("shacl", "example"),
    [
        ("Dataset", "dataset-iso8601"),
    ],
)
def test_core_shapes_good(shacl, example):
    shacl_graph = get_shacl_path(shacl)
    example_graph = get_testcase_path(example)

    conform, _, result_text = validate(
        data_graph=example_graph,
        shacl_graph=shacl_graph,
        allow_warnings=False,
        meta_shacl=True,
    )
    assert not conform, result_text


@pytest.fixture(
    scope="module",
    params=[
        pytest.param(
            sorted((CORE_SHAPES / "PiecesShape").glob("hrishapes-*.ttl")),
            id="individual-shapes",
        ),
        pytest.param(
            [CORE_SHAPES / "FairDataPointShape/Dataset.ttl"],
            id="fdp-dataset-bundle",
        ),
        pytest.param(
            [CORE_SHAPES / "ValidationShape/HRI-Datamodel-shapes.ttl"],
            id="combined-validation",
        ),
    ],
)
def dataset_shapes(request):
    shapes = Graph()
    for path in request.param:
        shapes.parse(path, format="turtle")
    return shapes


@pytest.mark.parametrize(
    ("activity", "result_component"),
    [
        pytest.param("[ a prov:Activity ] .", None, id="inline-activity"),
        pytest.param(
            "<https://example.org/activity> . <https://example.org/activity> a prov:Activity .",
            None,
            id="named-activity",
        ),
        pytest.param("<https://example.org/activity> .", None, id="external-iri"),
        pytest.param(
            '"activity" .',
            SH.NodeKindConstraintComponent,
            id="literal-value",
        ),
        pytest.param(
            '[ a prov:Activity ; dct:type "activity type" ] .',
            SH.NodeConstraintComponent,
            id="invalid-activity-type",
        ),
    ],
)
def test_dataset_was_generated_by(dataset_shapes, activity, result_component):
    data = Graph().parse(get_example_path("example-dataset"), format="turtle")
    dataset = next(data.subjects(RDF.type, DCAT.Dataset))
    prefixes = f"@prefix prov: <{PROV}> .\n@prefix dct: <{DCTERMS}> .\n"
    data.parse(
        data=f"{prefixes}{dataset.n3()} prov:wasGeneratedBy {activity}",
        format="turtle",
    )

    conforms, report, result_text = validate(data, shacl_graph=dataset_shapes)

    assert conforms == (result_component is None), result_text
    if result_component is not None:
        assert any(
            (result, SH.resultPath, PROV.wasGeneratedBy) in report
            for result in report.subjects(SH.sourceConstraintComponent, result_component)
        ), result_text


def get_example_path(example):
    return rf"Formalisation(shacl)/Core/Example-Data/{example}.ttl"


def get_testcase_path(testcase):
    return rf"tests/testdata/{testcase}.ttl"


def get_shacl_path(shacl):
    return rf"Formalisation(shacl)/Core/FairDataPointShape/{shacl}.ttl"
