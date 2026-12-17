"""Category B: compare both graphs for every independently expected RDF case."""
from dataclasses import dataclass
from typing import Callable

import pytest
from pyshacl import validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS as DCT, RDF, SH

from poc.linkml.tests._support import (
    ACCESS, ACCESS_TERMS, ADMS, EX, GENERATED, HRI, STATUS, STATUS_TERMS, THEME,
    VCARD, linkml_cli, property_shape, union, write_yaml,
)

DCAT = Namespace("http://www.w3.org/ns/dcat#")
XSD = Namespace("http://www.w3.org/2001/XMLSchema#")

TARGETS = {"Catalog": DCAT.Catalog, "Dataset": DCAT.Dataset,
           "Distribution": DCAT.Distribution, "Kind": VCARD.Kind}
EMAIL = URIRef("mailto:user@example.org")
STAMP = Literal("2024-12-31T23:59:59Z", datatype=XSD.dateTime, normalize=False)
Violated = tuple[URIRef, URIRef]


def minimal(class_name):
    graph = Graph()
    focus = EX[class_name]
    graph.add((focus, RDF.type, TARGETS[class_name]))
    if class_name == "Dataset":
        contact = BNode()
        graph.add((focus, DCT.title, Literal("Title")))
        graph.add((focus, DCT.accessRights, ACCESS.PUBLIC))
        graph.add((focus, DCAT.theme, THEME.HEAL))
        graph.add((focus, DCAT.contactPoint, contact))
        graph.add((contact, VCARD.hasEmail, EMAIL))
    elif class_name == "Distribution":
        graph.add((focus, DCT.title, Literal("Title")))
    elif class_name == "Kind":
        graph.add((focus, VCARD.hasEmail, EMAIL))
    return graph, focus


def set_values(path, *values):
    def edit(graph, focus):
        graph.remove((focus, path, None))
        for value in values:
            graph.add((focus, path, value))
    return edit


def full(class_name):
    def edit(graph, focus):
        if class_name == "Catalog":
            graph.add((focus, DCAT.dataset, EX.externalDataset))
        elif class_name == "Dataset":
            graph.add((focus, DCAT.hasVersion, EX.externalVersion))
            graph.add((focus, DCT.modified, STAMP))
            graph.add((focus, HRI.healthConditionOfInterest, URIRef("http://snomed.info/id/123456")))
            graph.add((focus, DCT.title, Literal("Titel", lang="nl")))
            contact = graph.value(focus, DCAT.contactPoint)
            graph.add((contact, VCARD.fn, Literal("Helpdesk", datatype=XSD.string)))
            graph.add((contact, VCARD.hasURL, EX.contactPage))
        elif class_name == "Distribution":
            graph.add((focus, ADMS.status, STATUS.COMPLETED))
        elif class_name == "Kind":
            graph.add((focus, VCARD.fn, Literal("Helpdesk", datatype=XSD.string)))
            graph.add((focus, VCARD.hasURL, EX.contactPage))
    return edit


def iri_contact(graph, focus):
    old = graph.value(focus, DCAT.contactPoint)
    graph.remove((focus, DCAT.contactPoint, old))
    for _, path, value in list(graph.triples((old, None, None))):
        graph.remove((old, path, value))
        graph.add((EX.contact, path, value))
    graph.add((focus, DCAT.contactPoint, EX.contact))


def nested_values(path, *values):
    def edit(graph, focus):
        contact = graph.value(focus, DCAT.contactPoint)
        set_values(path, *values)(graph, contact)
    return edit


def unchanged(graph, focus):
    pass


@dataclass(frozen=True)
class Case:
    id: str
    class_name: str
    description: str
    edit: Callable
    expected: frozenset[Violated] = frozenset()
    reference: bool | None = None  # Only the specified semantic differences are LinkML instance cases.


def case(id_, class_name, description, edit=unchanged, violations=(), reference=None):
    return Case(id_, class_name, description, edit, frozenset(violations), reference)


def violation(component, path):
    return (component, path)


MIN = SH.MinCountConstraintComponent
NODE = SH.NodeConstraintComponent
KIND = SH.NodeKindConstraintComponent
DTYPE = SH.DatatypeConstraintComponent
UNIQUE = SH.UniqueLangConstraintComponent
IN = SH.InConstraintComponent
PATTERN = SH.PatternConstraintComponent

CASES = [
    case("catalog-minimal-no-dataset", "Catalog", "No dcat:dataset (FDP relaxation)", reference=False),
    case("catalog-full", "Catalog", "External dataset IRI", full("Catalog")),
    case("dataset-minimal", "Dataset", "All required properties and nested Kind", reference=True),
    case("dataset-full", "Dataset", "All seven selected properties; full nested Kind", full("Dataset")),
    case("distribution-minimal", "Distribution", "Required title only"),
    case("distribution-full", "Distribution", "Title and status", full("Distribution")),
    case("kind-minimal", "Kind", "Required mailto:user@example.org"),
    case("kind-full", "Kind", "Email, URL and xsd:string formatted name", full("Kind")),
    case("distribution-no-title", "Distribution", "Missing title (FDP strengthening)",
         set_values(DCT.title), [violation(MIN, DCT.title)], reference=True),
    case("dataset-no-title", "Dataset", "Missing title (isolation)",
         set_values(DCT.title), [violation(MIN, DCT.title)], reference=False),
]
for name in ("Dataset", "Distribution"):
    for label, values, expected in (
        ("plain", (Literal("Title"),), ()),
        ("tagged", (Literal("Title", lang="en"),), ()),
        ("distinct-languages", (Literal("Title", lang="en"), Literal("Titel", lang="nl")), ()),
        ("duplicate-language", (Literal("A", lang="en"), Literal("B", lang="en")), ((UNIQUE, DCT.title),)),
    ):
        CASES.append(case(f"{name.lower()}-title-{label}", name,
                          f"Title: {', '.join(v.n3() for v in values)}",
                          set_values(DCT.title, *values), expected))
CASES += [
    case("version-external-iri", "Dataset", "Version IRI without local description",
         set_values(DCAT.hasVersion, EX.undescribed)),
    case("version-literal", "Dataset", "Literal version", set_values(DCAT.hasVersion, Literal("version")),
         [(KIND, DCAT.hasVersion)]),
    case("contact-blank-node", "Dataset", "Valid nested blank-node Kind"),
    case("contact-iri", "Dataset", "Valid nested IRI Kind", iri_contact),
    case("contact-missing-email", "Dataset", "Nested Kind missing email", nested_values(VCARD.hasEmail),
         [(NODE, DCAT.contactPoint), (MIN, VCARD.hasEmail)]),
    case("contact-lang-name", "Dataset", "Nested Kind language-tagged formatted name",
         nested_values(VCARD.fn, Literal("Helpdesk", lang="en")),
         [(NODE, DCAT.contactPoint), (DTYPE, VCARD.fn)]),
    case("contact-integer-name", "Dataset", "Nested Kind integer formatted name",
         nested_values(VCARD.fn, Literal(123)), [(NODE, DCAT.contactPoint), (DTYPE, VCARD.fn)]),
]
for value in ACCESS_TERMS:
    CASES.append(case(f"access-{value.lower()}", "Dataset", f"Access Rights IRI {value}",
                      set_values(DCT.accessRights, ACCESS[value])))
CASES += [
    case("access-unlisted", "Dataset", "Unlisted access-right IRI",
         set_values(DCT.accessRights, ACCESS.UNLISTED), [(IN, DCT.accessRights)]),
    case("access-literal", "Dataset", 'Literal "PUBLIC"',
         set_values(DCT.accessRights, Literal("PUBLIC")), [(IN, DCT.accessRights), (KIND, DCT.accessRights)]),
]
for value in STATUS_TERMS:
    CASES.append(case(f"status-{value.lower()}", "Distribution", f"Distribution Status IRI {value}",
                      set_values(ADMS.status, STATUS[value])))
CASES.append(case("status-unlisted", "Distribution", "Unlisted distribution status IRI",
                  set_values(ADMS.status, STATUS.UNLISTED), [(IN, ADMS.status)]))
for label, iri in (
    ("snomed", "http://snomed.info/id/123456"),
    ("icd10", "http://id.who.int/icd/release/10/2019/A00"),
    ("icd11", "http://id.who.int/icd/entity/257068234"),
    ("icd11-release", "http://id.who.int/icd/release/11/2024-01/mms/123"),
    ("orpha", "http://www.orpha.net/ORDO/Orphanet_558"),
):
    CASES.append(case(f"condition-{label}", "Dataset", iri,
                      set_values(HRI.healthConditionOfInterest, URIRef(iri))))
CASES.append(case("condition-unmatched", "Dataset", "Unrelated terminology IRI",
                  set_values(HRI.healthConditionOfInterest, EX.unmatched), [(PATTERN, HRI.healthConditionOfInterest)]))
for label, lexical in (
    ("utc", "2024-12-31T23:59:59Z"), ("fractional", "1992-03-04T00:00:00.923Z"),
    ("positive-offset", "2024-07-11T11:48:00+02:00"), ("negative-offset", "2018-04-01T15:20:15-07:00"),
):
    CASES.append(case(f"modified-{label}", "Dataset", f'xsd:dateTime {lexical} (normalize=False)',
                      set_values(DCT.modified, Literal(lexical, datatype=XSD.dateTime, normalize=False))))
CASES += [
    case("modified-no-timezone", "Dataset", "ISO timestamp without required timezone",
         set_values(DCT.modified, Literal("2024-12-31T23:59:59", datatype=XSD.dateTime, normalize=False)),
         [(PATTERN, DCT.modified)]),
    case("modified-date-only", "Dataset", "xsd:date, not dateTime",
         set_values(DCT.modified, Literal("2024-12-31", datatype=XSD.date, normalize=False)),
         [(PATTERN, DCT.modified), (DTYPE, DCT.modified)]),
    case("email-standard", "Kind", "mailto:user@example.org", set_values(VCARD.hasEmail, EMAIL)),
    case("email-no-dot", "Kind", "mailto:user@exampleorg", set_values(VCARD.hasEmail, URIRef("mailto:user@exampleorg")),
         [(PATTERN, VCARD.hasEmail)]),
    case("email-no-mailto", "Kind", "https://example.org/contact", set_values(VCARD.hasEmail, EX.contact),
         [(PATTERN, VCARD.hasEmail)]),
    case("theme-other-iri", "Dataset", "TECH (HEAL default does not constrain values)",
         set_values(DCAT.theme, THEME.TECH)),
    case("theme-missing", "Dataset", "Missing theme is still invalid", set_values(DCAT.theme), [(MIN, DCAT.theme)]),
]
for name in TARGETS:
    CASES.append(case(f"{name.lower()}-unknown-predicate", name, "Extra unknown predicate",
                      set_values(EX.extraPredicate, Literal("allowed"))))


def violations(report):
    """Include nested sh:detail results, not only top-level sh:result."""
    (root,) = report.subjects(RDF.type, SH.ValidationReport)
    results = set(report.objects(root, SH.result))
    pending = list(results)
    while pending:
        for detail in report.objects(pending.pop(), SH.detail):
            if detail not in results:
                results.add(detail)
                pending.append(detail)
    return frozenset((report.value(node, SH.sourceConstraintComponent, any=False),
                      report.value(node, SH.resultPath, any=False)) for node in results)


def reference_data(class_name, include_title=True):
    if class_name == "Catalog" or class_name == "Distribution":
        return {}
    data = {"dct_access_rights": str(ACCESS.PUBLIC), "dcat_theme": [str(THEME.HEAL)],
            "dcat_contact_point": {"vcard_has_email": str(EMAIL)}}
    if include_title:
        data["dct_title"] = ["Title"]
    return data


@pytest.mark.parametrize("record", CASES, ids=lambda record: record.id)
def test_behavior(record, gen_shapes, base_shapes, tmp_path):
    data, focus = minimal(record.class_name)
    record.edit(data, focus)
    outcomes = []
    for shapes in (gen_shapes, base_shapes):
        # pySHACL can add ontology triples to its input shapes even with no inference.
        # Copy both inputs so every case starts from the exact selected graph.
        conforms, report, message = validate(union((data,)), shacl_graph=union((shapes,)),
                                             inference="none")
        actual = violations(report)
        assert conforms == (not record.expected), f"{record.id}: {message}"
        assert actual == record.expected, f"{record.id}: {actual!r}\n{message}"
        outcomes.append((conforms, actual))
    assert outcomes[0] == outcomes[1]
    if record.reference is not None:
        instance = tmp_path / "instance.yaml"
        write_yaml(instance, reference_data(record.class_name, record.id != "dataset-no-title"))
        result = linkml_cli("validate", "-s", GENERATED / "consolidated-reference.yaml",
                            "--target-class", record.class_name, instance)
        assert (result.returncode == 0) == record.reference, result.stdout + result.stderr
        if not record.reference:
            expected_slot = "dcat_dataset" if record.class_name == "Catalog" else "dct_title"
            assert expected_slot in result.stdout + result.stderr, result.stdout + result.stderr


def test_pattern_lexical_escaping(gen_shapes, base_shapes):
    """Turtle \\ is an escaped backslash, not a doubled regex escape."""
    expected = {
        ("Dataset", "dct:modified"): r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$",
        ("Kind", "vcard:hasEmail"): r"^mailto:.+@.+\..+$",
    }
    for key, lexical in expected.items():
        for graph in gen_shapes, base_shapes:
            (pattern,) = graph.objects(property_shape(*key), SH.pattern)
            assert str(pattern) == lexical and "\\\\" not in str(pattern)
