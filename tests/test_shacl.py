import pytest
from pyshacl import validate
from rdflib import Graph, Literal
from rdflib.namespace import DCAT, DCTERMS, RDF, SH, XSD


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


@pytest.fixture
def timestamp_dataset():
    data = Graph().parse(get_testcase_path("dataset-iso8601"), format="turtle")
    datasets = list(data.subjects(RDF.type, DCAT.Dataset))
    assert len(datasets) == 1
    dataset = datasets[0]
    assert (dataset, DCTERMS.issued, None) not in data
    assert (dataset, DCTERMS.modified, None) not in data
    return data, dataset


@pytest.mark.parametrize("path", [DCTERMS.issued, DCTERMS.modified], ids=["issued", "modified"])
@pytest.mark.parametrize(
    "lexical",
    [
        pytest.param("2024-08-21T07:34:08Z", id="utc"),
        pytest.param("1992-03-04T00:00:00.923Z", id="utc-fractional-seconds"),
        pytest.param("2024-07-11T11:48:00.923Z", id="utc-fractional-seconds-example"),
        pytest.param("2024-07-11T11:48:00+02:00", id="positive-offset"),
        pytest.param("2018-04-01T15:20:15-07:00", id="negative-offset"),
    ],
)
def test_dataset_valid_timestamp(timestamp_dataset, path, lexical):
    data, dataset = timestamp_dataset
    # Preserve the input lexical form rather than testing RDFLib's normalized value.
    value = Literal(lexical, datatype=XSD.dateTime, normalize=False)
    assert str(value) == lexical
    data.add((dataset, path, value))

    conform, _, result_text = validate(
        data_graph=data,
        shacl_graph=get_shacl_path("Dataset"),
        allow_warnings=False,
        meta_shacl=True,
    )
    assert conform, result_text


@pytest.mark.parametrize("path", [DCTERMS.issued, DCTERMS.modified], ids=["issued", "modified"])
@pytest.mark.parametrize(
    ("lexical", "datatype", "expected_components"),
    [
        pytest.param(
            "2024-05-27", XSD.date,
            {SH.DatatypeConstraintComponent, SH.PatternConstraintComponent}, id="date-only",
        ),
        pytest.param(
            "20090519", XSD.date,
            {SH.DatatypeConstraintComponent, SH.PatternConstraintComponent}, id="compact-date",
        ),
        pytest.param(
            "2009-05-19 14:39:22-06:00", XSD.dateTime,
            {SH.PatternConstraintComponent}, id="space-separator",
        ),
        pytest.param(
            "20090621T0545Z", XSD.dateTime,
            {SH.PatternConstraintComponent}, id="compact-datetime",
        ),
        pytest.param(
            "2009-05-19 14:39:22+0600", XSD.dateTime,
            {SH.PatternConstraintComponent}, id="space-and-compact-offset",
        ),
        pytest.param(
            "2010-02-18T16.23334444", XSD.dateTime,
            {SH.PatternConstraintComponent}, id="fractional-hour",
        ),
        pytest.param(
            "2024-07-11T11:48:00", XSD.dateTime,
            {SH.PatternConstraintComponent}, id="missing-timezone",
        ),
        pytest.param(
            "2024-07-11T11:48Z", XSD.dateTime,
            {SH.PatternConstraintComponent}, id="missing-seconds",
        ),
        pytest.param(
            "2024-08-21T07:34:08Z", XSD.string,
            {SH.DatatypeConstraintComponent}, id="wrong-datatype",
        ),
    ],
)
def test_dataset_invalid_timestamp(timestamp_dataset, path, lexical, datatype, expected_components):
    data, dataset = timestamp_dataset
    # Normalization can silently turn a disallowed lexical form into an accepted one.
    value = Literal(lexical, datatype=datatype, normalize=False)
    assert str(value) == lexical
    data.add((dataset, path, value))

    conform, report, result_text = validate(
        data_graph=data,
        shacl_graph=get_shacl_path("Dataset"),
        allow_warnings=False,
        meta_shacl=True,
    )
    assert not conform, result_text

    components = set()
    for result in report.subjects(RDF.type, SH.ValidationResult):
        assert (result, SH.focusNode, dataset) in report, result_text
        assert (result, SH.resultPath, path) in report, result_text
        assert (result, SH.value, value) in report, result_text
        assert (result, SH.resultSeverity, SH.Violation) in report, result_text
        components.add(report.value(result, SH.sourceConstraintComponent, any=False))

    assert expected_components <= components, result_text
    # Malformed dateTime literals may also be reported as datatype violations.
    assert components <= expected_components | {SH.DatatypeConstraintComponent}, result_text


def get_example_path(example):
    return rf"Formalisation(shacl)/Core/Example-Data/{example}.ttl"


def get_testcase_path(testcase):
    return rf"tests/testdata/{testcase}.ttl"


def get_shacl_path(shacl):
    return rf"Formalisation(shacl)/Core/FairDataPointShape/{shacl}.ttl"
