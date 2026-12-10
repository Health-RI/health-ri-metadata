import pytest
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, FOAF, RDF, SH

VCARD = Namespace("http://www.w3.org/2006/vcard/ns#")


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


@pytest.fixture
def nested_dataset():
    data = Graph().parse(get_testcase_path("dataset-nested-validation"), format="turtle")
    datasets = list(data.subjects(RDF.type, DCAT.Dataset))
    assert len(datasets) == 1
    return data, datasets[0]


def test_dataset_nested_validation_baseline(nested_dataset):
    data, _ = nested_dataset
    shapes = Graph().parse(get_shacl_path("Dataset"), format="turtle")
    dataset_shape = URIRef("http://data.health-ri.nl/core/p2/DatasetShape")
    assert (dataset_shape, SH.targetClass, DCAT.Dataset) in shapes

    conform, _, result_text = validate(
        data_graph=data,
        shacl_graph=shapes,
        allow_warnings=False,
        meta_shacl=True,
    )
    assert conform, result_text


@pytest.mark.parametrize(
    ("dataset_path", "nested_path", "replacement", "component"),
    [
        pytest.param(
            DCTERMS.publisher,
            FOAF.name,
            None,
            SH.MinCountConstraintComponent,
            id="publisher-missing-name",
        ),
        pytest.param(
            DCAT.contactPoint,
            VCARD.hasEmail,
            None,
            SH.MinCountConstraintComponent,
            id="contact-point-missing-email",
        ),
        pytest.param(
            DCAT.contactPoint,
            VCARD.fn,
            Literal("Foo Bar", lang="en"),
            SH.DatatypeConstraintComponent,
            id="contact-point-language-tagged-name",
        ),
    ],
)
def test_dataset_invalid_nested_metadata(nested_dataset, dataset_path, nested_path, replacement, component):
    data, dataset = nested_dataset
    nested_node, = data.objects(dataset, dataset_path)
    original, = data.objects(nested_node, nested_path)
    data.remove((nested_node, nested_path, original))
    if replacement is not None:
        data.add((nested_node, nested_path, replacement))

    conform, report, result_text = validate(
        data_graph=data,
        shacl_graph=get_shacl_path("Dataset"),
        allow_warnings=False,
        meta_shacl=True,
    )
    assert not conform, result_text

    report_node, = report.subjects(RDF.type, SH.ValidationReport)
    root_results = set(report.objects(report_node, SH.result))
    outer_results = [
        result
        for result in root_results
        if (result, SH.sourceConstraintComponent, SH.NodeConstraintComponent) in report
    ]
    assert len(outer_results) == 1, result_text
    outer = outer_results[0]
    assert (outer, SH.focusNode, dataset) in report, result_text
    assert (outer, SH.resultPath, dataset_path) in report, result_text
    assert (outer, SH.value, nested_node) in report, result_text
    assert (outer, SH.resultSeverity, SH.Violation) in report, result_text

    details = set(report.objects(outer, SH.detail))
    assert len(details) == 1, result_text

    # A typed nested node can also be validated directly via its own target class.
    nested_results = (root_results - {outer}) | details
    assert set(report.subjects(RDF.type, SH.ValidationResult)) == root_results | details, result_text
    for result in nested_results:
        assert (result, SH.focusNode, nested_node) in report, result_text
        assert (result, SH.resultPath, nested_path) in report, result_text
        assert (result, SH.sourceConstraintComponent, component) in report, result_text
        assert (result, SH.resultSeverity, SH.Violation) in report, result_text
        if replacement is not None:
            assert (result, SH.value, replacement) in report, result_text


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


def get_example_path(example):
    return rf"Formalisation(shacl)/Core/Example-Data/{example}.ttl"


def get_testcase_path(testcase):
    return rf"tests/testdata/{testcase}.ttl"


def get_shacl_path(shacl):
    return rf"Formalisation(shacl)/Core/FairDataPointShape/{shacl}.ttl"
