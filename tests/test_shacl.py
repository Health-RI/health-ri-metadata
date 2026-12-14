from collections import Counter
from pathlib import Path
from typing import NamedTuple

import pytest
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, FOAF, PROV, RDF, SH
from rdflib.term import Node

CORE_SHAPES = Path(__file__).resolve().parents[1] / "Formalisation(shacl)" / "Core"
HRI_SHAPES = Namespace("http://data.health-ri.nl/core/p2/")
EXAMPLE = Namespace("http://www.example.com/")
INTERNAL = Namespace("internalURI:")
VCARD = Namespace("http://www.w3.org/2006/vcard/ns#")
ADMS = Namespace("http://www.w3.org/ns/adms#")
CSVW = Namespace("http://www.w3.org/ns/csvw#")
SPDX = Namespace("http://spdx.org/rdf/terms#")
DQV = Namespace("http://www.w3.org/ns/dqv#")
DCATAP = Namespace("http://data.europa.eu/r5r/")
HEALTH_DCATAP = Namespace("http://healthdataportal.eu/ns/health#")
HEALTH_RI = Namespace("https://w3id.org/health-ri/metadata-vocabulary#")
EDAM = Namespace("http://edamontology.org/")
SCHEMA = Namespace("https://schema.org/")
XSD = Namespace("http://www.w3.org/2001/XMLSchema#")

CORE_TARGET_CLASSES = {
    ADMS.Identifier,
    CSVW.Column,
    CSVW.Table,
    CSVW.TableGroup,
    DCAT.Catalog,
    DCAT.DataService,
    DCAT.Dataset,
    URIRef(f"{DCAT}DatasetSeries"),
    DCAT.Distribution,
    DCAT.Relationship,
    DCAT.Resource,
    DCTERMS.PeriodOfTime,
    DCTERMS.ProvenanceStatement,
    DQV.QualityCertificate,
    FOAF.Agent,
    PROV.Activity,
    PROV.Attribution,
    SPDX.Checksum,
    VCARD.Kind,
}


class Violation(NamedTuple):
    focus: Node
    path: Node
    component: Node
    source_shape: Node
    value: Node | None = None
    details: tuple["Violation", ...] = ()


def _root_results(report: Graph) -> set[Node]:
    (report_node,) = report.subjects(RDF.type, SH.ValidationReport)
    return set(report.objects(report_node, SH.result))


def _violation(report: Graph, result: Node) -> Violation:
    assert report.value(result, SH.resultSeverity, any=False) == SH.Violation
    return Violation(
        report.value(result, SH.focusNode, any=False),
        report.value(result, SH.resultPath, any=False),
        report.value(result, SH.sourceConstraintComponent, any=False),
        report.value(result, SH.sourceShape, any=False),
        report.value(result, SH.value, any=False),
        tuple(
            sorted(
                (
                    _violation(report, detail)
                    for detail in report.objects(result, SH.detail)
                ),
                key=repr,
            )
        ),
    )


def _assert_conforms(data: Graph, shapes: Graph) -> None:
    conforms, report, result_text = validate(data, shacl_graph=shapes)
    assert conforms, result_text
    assert not _root_results(report), result_text


def _assert_violations(data: Graph, shapes: Graph, expected: list[Violation]) -> None:
    conforms, report, result_text = validate(data, shacl_graph=shapes)
    assert not conforms, result_text
    actual = Counter(_violation(report, result) for result in _root_results(report))
    assert actual == Counter(expected), result_text


@pytest.fixture(scope="module")
def dataset_bundle() -> Graph:
    shapes = Graph().parse(
        CORE_SHAPES / "FairDataPointShape" / "Dataset.ttl", format="turtle"
    )
    assert (HRI_SHAPES.DatasetShape, SH.targetClass, DCAT.Dataset) in shapes
    return shapes


@pytest.fixture(scope="module")
def combined_shapes() -> Graph:
    return Graph().parse(
        CORE_SHAPES / "ValidationShape" / "HRI-Datamodel-shapes.ttl", format="turtle"
    )


@pytest.mark.parametrize(
    ("bundle", "target_class", "focus_nodes"),
    [
        pytest.param(
            "Dataset",
            DCAT.Dataset,
            (EXAMPLE.test_dataset, EXAMPLE.test_dataset2),
            id="dataset",
        ),
        pytest.param(
            "Distribution",
            DCAT.Distribution,
            (INTERNAL.distribution1, INTERNAL.distribution2),
            id="distribution",
        ),
        pytest.param(
            "DataService",
            DCAT.DataService,
            (INTERNAL.accessService1, INTERNAL.accessService2),
            id="data-service",
        ),
    ],
)
def test_fdp_bundle_accepts_known_good(known_good, bundle, target_class, focus_nodes):
    shapes = Graph().parse(
        CORE_SHAPES / "FairDataPointShape" / f"{bundle}.ttl", format="turtle"
    )
    assert (HRI_SHAPES[f"{bundle}Shape"], SH.targetClass, target_class) in shapes
    assert all((focus, RDF.type, target_class) in known_good for focus in focus_nodes)
    _assert_conforms(known_good, shapes)


@pytest.mark.parametrize(
    "with_dataset", [False, True], ids=["empty-catalog", "linked-dataset"]
)
def test_fdp_catalog_accepts_optional_dataset(known_good, with_dataset):
    shapes = Graph().parse(
        CORE_SHAPES / "FairDataPointShape" / "Catalog.ttl", format="turtle"
    )
    catalog = EXAMPLE.test_catalog
    assert (HRI_SHAPES.CatalogShape, SH.targetClass, DCAT.Catalog) in shapes
    assert (catalog, RDF.type, DCAT.Catalog) in known_good
    assert (catalog, DCAT.dataset, None) not in known_good
    if with_dataset:
        assert (EXAMPLE.test_dataset2, RDF.type, DCAT.Dataset) in known_good
        known_good.add((catalog, DCAT.dataset, EXAMPLE.test_dataset2))
    _assert_conforms(known_good, shapes)


def test_fdp_distribution_accepts_sparse_record(known_good):
    shapes = Graph().parse(
        CORE_SHAPES / "FairDataPointShape" / "Distribution.ttl", format="turtle"
    )
    distribution = INTERNAL.distribution2
    data = Graph()
    data += known_good.triples((distribution, None, None))
    assert (HRI_SHAPES.DistributionShape, SH.targetClass, DCAT.Distribution) in shapes
    assert (distribution, RDF.type, DCAT.Distribution) in data
    _assert_conforms(data, shapes)


def test_combined_shapes_accept_known_good(known_good, combined_shapes):
    assert set(combined_shapes.objects(None, SH.targetClass)) == CORE_TARGET_CLASSES
    missing_classes = {
        target
        for target in CORE_TARGET_CLASSES
        if (None, RDF.type, target) not in known_good
    }
    assert (
        not missing_classes
    ), f"Known good data lacks instances of {sorted(missing_classes)}"
    _assert_conforms(known_good, combined_shapes)


def test_combined_shapes_report_known_bad(known_bad, combined_shapes):
    dataset = EXAMPLE.test_dataset
    distribution = INTERNAL.distribution0
    contact = INTERNAL.contactPoint0
    email = known_bad.value(contact, VCARD.hasEmail, any=False)
    email_violation = Violation(
        contact,
        VCARD.hasEmail,
        SH.PatternConstraintComponent,
        HRI_SHAPES["KindShape#vcard:hasEmail"],
        email,
    )

    expected = [
        Violation(
            dataset,
            DCTERMS.creator,
            SH.MinCountConstraintComponent,
            HRI_SHAPES["DatasetShape#dct:creator"],
        ),
        Violation(
            dataset,
            HEALTH_DCATAP.minTypicalAge,
            SH.DatatypeConstraintComponent,
            HRI_SHAPES["DatasetShape#healthdcatap:minTypicalAge"],
            Literal("3 months"),
        ),
        Violation(
            dataset,
            EDAM.has_topic,
            SH.NodeKindConstraintComponent,
            HRI_SHAPES["DatasetShape#edam:has_topic"],
            Literal("Genomics"),
        ),
        Violation(
            dataset,
            SCHEMA.measurementTechnique,
            SH.NodeKindConstraintComponent,
            HRI_SHAPES["DatasetShape#schema:measurementTechnique"],
            Literal("NGS"),
        ),
        Violation(
            dataset,
            HEALTH_RI.anatomicalLocationCovered,
            SH.NodeKindConstraintComponent,
            HRI_SHAPES["DatasetShape#hri:anatomicalLocationCovered"],
            Literal("left lung"),
        ),
        Violation(
            dataset,
            HEALTH_RI.anatomicalLocationCovered,
            SH.PatternConstraintComponent,
            HRI_SHAPES["DatasetShape#hri:anatomicalLocationCovered"],
            Literal("left lung"),
        ),
        Violation(
            dataset,
            HEALTH_RI.healthConditionOfInterest,
            SH.PatternConstraintComponent,
            HRI_SHAPES["DatasetShape#hri:healthConditionOfInterest"],
            URIRef("https://www.wikidata.org/wiki/Q128581"),
        ),
        Violation(
            distribution,
            DCATAP.availability,
            SH.NodeKindConstraintComponent,
            HRI_SHAPES["DistributionShape#dcatap:availability"],
            Literal("2031-12-31T00:00:00Z", datatype=XSD.dateTime),
        ),
        Violation(
            INTERNAL.tableGroup0,
            DCTERMS.title,
            SH.MinCountConstraintComponent,
            HRI_SHAPES["TableGroupShape#dct:title"],
        ),
        email_violation,
    ]

    # The same contact is targeted directly and checked by three parent shapes.
    for focus, shape in (
        (dataset, HRI_SHAPES["DatasetShape#dcat:contactPoint"]),
        (
            EXAMPLE.test_dataset_series,
            HRI_SHAPES["DatasetSeriesShape#dcat:contactPoint"],
        ),
        (INTERNAL.accessService0, HRI_SHAPES["DataServiceShape#dcat:contactPoint"]),
    ):
        expected.append(
            Violation(
                focus,
                DCAT.contactPoint,
                SH.NodeConstraintComponent,
                shape,
                contact,
                (email_violation,),
            )
        )

    # Identify blank checksum nodes through their owning distributions.
    for owner, lexical in (
        (distribution, "6d67f73778176fef8d2cfc697e03d59e"),
        (INTERNAL.analytics0, "68c4283db8074b12df1660b31c0220a9"),
        (INTERNAL.sample0, "5e8ff9bf55ba3508199d22e984129be6"),
    ):
        (checksum,) = known_bad.objects(owner, SPDX.checksum)
        checksum_violation = Violation(
            checksum,
            SPDX.checksumValue,
            SH.DatatypeConstraintComponent,
            HRI_SHAPES["ChecksumShape#spdx:checksumValue"],
            Literal(lexical),
        )
        expected.extend(
            (
                checksum_violation,
                Violation(
                    owner,
                    SPDX.checksum,
                    SH.NodeConstraintComponent,
                    HRI_SHAPES["DistributionShape#spdx:checksum"],
                    checksum,
                    (checksum_violation,),
                ),
            )
        )
    _assert_violations(known_bad, combined_shapes, expected)


def test_dataset_accepts_omitted_modification_date(canonical_dataset, dataset_bundle):
    data, dataset = canonical_dataset
    assert (dataset, DCTERMS.modified, None) not in data
    assert (dataset, DCTERMS.license, None) not in data
    _assert_conforms(data, dataset_bundle)


@pytest.mark.parametrize(
    ("path", "shape"),
    [
        pytest.param(
            DCTERMS.publisher, HRI_SHAPES["DatasetShape#dct:publisher"], id="publisher"
        ),
        pytest.param(
            DCTERMS.description,
            HRI_SHAPES["DatasetShape#dct:description"],
            id="description",
        ),
    ],
)
def test_dataset_rejects_missing_required_property(
    canonical_dataset, dataset_bundle, path, shape
):
    data, dataset = canonical_dataset
    assert (dataset, path, None) in data
    data.remove((dataset, path, None))
    _assert_violations(
        data,
        dataset_bundle,
        [Violation(dataset, path, SH.MinCountConstraintComponent, shape)],
    )


@pytest.fixture
def dataset_with_formatted_contact_name(canonical_dataset):
    data, dataset = canonical_dataset
    (contact,) = data.objects(dataset, DCAT.contactPoint)
    # The canonical contact omits this optional property. Supply a valid value for the replacement test.
    data.set((contact, VCARD.fn, Literal("Foo Bar", datatype=XSD.string)))
    return data, dataset


def test_dataset_accepts_nested_metadata(
    dataset_with_formatted_contact_name, dataset_bundle
):
    data, _ = dataset_with_formatted_contact_name
    _assert_conforms(data, dataset_bundle)


@pytest.mark.parametrize(
    (
        "dataset_path",
        "nested_path",
        "replacement",
        "component",
        "parent_shape",
        "nested_shape",
    ),
    [
        pytest.param(
            DCTERMS.publisher,
            FOAF.name,
            None,
            SH.MinCountConstraintComponent,
            HRI_SHAPES["DatasetShape#dct:publisher"],
            HRI_SHAPES["AgentShape#foaf:name"],
            id="publisher-missing-name",
        ),
        pytest.param(
            DCAT.contactPoint,
            VCARD.hasEmail,
            None,
            SH.MinCountConstraintComponent,
            HRI_SHAPES["DatasetShape#dcat:contactPoint"],
            HRI_SHAPES["KindShape#vcard:hasEmail"],
            id="contact-point-missing-email",
        ),
        pytest.param(
            DCAT.contactPoint,
            VCARD.fn,
            Literal("Foo Bar", lang="en"),
            SH.DatatypeConstraintComponent,
            HRI_SHAPES["DatasetShape#dcat:contactPoint"],
            HRI_SHAPES["KindShape#vcard:fn"],
            id="contact-point-language-tagged-name",
        ),
    ],
)
def test_dataset_rejects_invalid_nested_metadata(
    dataset_with_formatted_contact_name,
    dataset_bundle,
    *,
    dataset_path,
    nested_path,
    replacement,
    component,
    parent_shape,
    nested_shape,
):
    data, dataset = dataset_with_formatted_contact_name
    (nested_node,) = data.objects(dataset, dataset_path)
    assert (nested_node, nested_path, None) in data
    data.remove((nested_node, nested_path, None))
    if replacement is not None:
        data.add((nested_node, nested_path, replacement))

    nested = Violation(nested_node, nested_path, component, nested_shape, replacement)
    parent = Violation(
        dataset,
        dataset_path,
        SH.NodeConstraintComponent,
        parent_shape,
        nested_node,
        (nested,),
    )
    _assert_violations(data, dataset_bundle, [parent, nested])


@pytest.mark.parametrize(
    "path", [DCTERMS.issued, DCTERMS.modified], ids=["issued", "modified"]
)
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
def test_dataset_accepts_valid_timestamp(
    canonical_dataset, dataset_bundle, path, lexical
):
    data, dataset = canonical_dataset
    assert (dataset, path, None) not in data
    value = Literal(lexical, datatype=XSD.dateTime, normalize=False)
    assert str(value) == lexical
    data.add((dataset, path, value))
    _assert_conforms(data, dataset_bundle)


@pytest.mark.parametrize(
    ("path", "shape"),
    [
        pytest.param(
            DCTERMS.issued, HRI_SHAPES["DatasetShape#dct:issued"], id="issued"
        ),
        pytest.param(
            DCTERMS.modified, HRI_SHAPES["DatasetShape#dct:modified"], id="modified"
        ),
    ],
)
@pytest.mark.parametrize(
    ("lexical", "datatype", "expected_components"),
    [
        pytest.param(
            "2024-05-27",
            XSD.date,
            {SH.DatatypeConstraintComponent, SH.PatternConstraintComponent},
            id="date-only",
        ),
        pytest.param(
            "20090519",
            XSD.date,
            {SH.DatatypeConstraintComponent, SH.PatternConstraintComponent},
            id="compact-date",
        ),
        pytest.param(
            "2009-05-19 14:39:22-06:00",
            XSD.dateTime,
            {SH.PatternConstraintComponent},
            id="space-separator",
        ),
        pytest.param(
            "20090621T0545Z",
            XSD.dateTime,
            {SH.PatternConstraintComponent},
            id="compact-datetime",
        ),
        pytest.param(
            "2009-05-19 14:39:22+0600",
            XSD.dateTime,
            {SH.PatternConstraintComponent},
            id="space-and-compact-offset",
        ),
        pytest.param(
            "2010-02-18T16.23334444",
            XSD.dateTime,
            {SH.PatternConstraintComponent},
            id="fractional-hour",
        ),
        pytest.param(
            "2024-07-11T11:48:00",
            XSD.dateTime,
            {SH.PatternConstraintComponent},
            id="missing-timezone",
        ),
        pytest.param(
            "2024-07-11T11:48Z",
            XSD.dateTime,
            {SH.PatternConstraintComponent},
            id="missing-seconds",
        ),
        pytest.param(
            "2024-08-21T07:34:08Z",
            XSD.string,
            {SH.DatatypeConstraintComponent},
            id="wrong-datatype",
        ),
    ],
)
def test_dataset_rejects_invalid_timestamp(
    canonical_dataset,
    dataset_bundle,
    *,
    path,
    shape,
    lexical,
    datatype,
    expected_components,
):
    data, dataset = canonical_dataset
    assert (dataset, path, None) not in data
    # RDFLib normalization can turn a disallowed lexical form into an accepted form.
    value = Literal(lexical, datatype=datatype, normalize=False)
    assert str(value) == lexical
    data.add((dataset, path, value))

    conforms, report, result_text = validate(data, shacl_graph=dataset_bundle)
    assert not conforms, result_text
    actual = Counter(_violation(report, result) for result in _root_results(report))
    required = Counter(
        Violation(dataset, path, component, shape, value)
        for component in expected_components
    )
    # Validators may also report malformed xsd:dateTime lexical forms as datatype violations.
    allowed = required.copy()
    if datatype == XSD.dateTime:
        allowed[
            Violation(dataset, path, SH.DatatypeConstraintComponent, shape, value)
        ] = 1
    assert required <= actual <= allowed, result_text
