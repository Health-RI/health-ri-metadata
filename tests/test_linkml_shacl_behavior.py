"""Permanent Core SHACL invariants and the 161 Phase 4B regression cases."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml
from pyshacl import validate
from pyshacl.entrypoints import meta_validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, SH, XSD as _XSD

ROOT = Path(__file__).resolve().parents[1]

CORE = ROOT / "Formalisation(shacl)/Core"
COMBINED = Path("ValidationShape/HRI-Datamodel-shapes.ttl")
PIECES = sorted(p.relative_to(CORE) for p in (CORE / "PiecesShape").glob("*.ttl"))
BUNDLES = sorted(p.relative_to(CORE) for p in (CORE / "FairDataPointShape").glob("*.ttl"))
ARTIFACTS = [*PIECES, *BUNDLES, COMBINED]
MEMBERS = ("Resource", "Dataset", "Catalog", "Distribution", "DatasetSeries", "DataService", "TableGroup")
PREFIXES = yaml.safe_load((ROOT / "schema/common.yaml").read_text())["prefixes"]
EX = Namespace("http://example.org/phase4/")
FOCUS = EX.focus
COUNTS = {
    "rdf:type": 19, "rdfs:label": 19, "sh:targetClass": 19,
    "sh:property": 165, "sh:path": 165, "sh:name": 165, "sh:description": 165,
    "sh:minCount": 48, "sh:maxCount": 72, "sh:nodeKind": 139, "sh:datatype": 20,
    "sh:node": 27, "sh:pattern": 15, "sh:defaultValue": 3, "sh:uniqueLang": 17,
    "sh:in": 2, "dash:viewer": 165, "dash:editor": 165,
    "rdf:first": 12, "rdf:rest": 12,
}


def iri(curie):
    prefix, local = curie.split(":", 1)
    return URIRef(str(SH) + local if prefix == "sh" else PREFIXES[prefix] + local)


def parse(path):
    return Graph().parse(path, format="turtle")


def fresh(graph):
    copy = Graph()
    copy += graph
    return copy


def union(graphs):
    result = Graph()
    for graph in graphs:
        result += graph
    return result


@pytest.fixture(scope="session")
def shapes():
    assert len(PIECES) == 19 and len(BUNDLES) == 7 and len(ARTIFACTS) == 27
    return {path: parse(CORE / path) for path in ARTIFACTS}


@pytest.mark.parametrize("path", ARTIFACTS, ids=str)
def test_artifact_invariants(path, shapes):
    graph = shapes[path]
    assert not list(graph.subjects(RDF.type, OWL.Ontology))
    declarations = union(shapes[p] for p in PIECES) if path in PIECES else graph
    assert set(graph.objects(None, SH.node)) <= set(declarations.subjects(RDF.type, SH.NodeShape))
    conforms, _, report = meta_validate(fresh(graph), inference="none", allow_warnings=False)
    assert conforms, report


def test_predicate_totals(shapes):
    pieces = union(shapes[p] for p in PIECES)
    assert Counter(p for _, p, _ in pieces) == {iri(k): v for k, v in COUNTS.items()}
    for paths, total in [(PIECES, 1414), (BUNDLES, 1803), ([COMBINED], 1414)]:
        assert sum(len(shapes[path]) for path in paths) == total


# Explicit minimal RDF instances. Values are independently selected from the
# frozen shape constraints, not generated from the SSOT or SHACL adapter.
CLASS_IRIS = dict(Agent="foaf:Agent", Kind="vcard:Kind", Identifier="adms:Identifier",
                  PeriodOfTime="dct:PeriodOfTime", ProvenanceStatement="dct:ProvenanceStatement",
                  Attribution="prov:Attribution", Relationship="dcat:Relationship",
                  QualityCertificate="dqv:QualityCertificate", Activity="prov:Activity",
                  Checksum="spdx:Checksum", TableGroup="csvw:TableGroup", Table="csvw:Table",
                  Column="csvw:Column", **{c: "dcat:" + c for c in
                      ("Resource", "Catalog", "Dataset", "Distribution", "DatasetSeries", "DataService")})
PUBLIC = URIRef("http://publications.europa.eu/resource/authority/access-right/PUBLIC")
HEAL = URIRef("http://publications.europa.eu/resource/authority/data-theme/HEAL")
TECH = URIRef("http://publications.europa.eu/resource/authority/data-theme/TECH")
MAIL = URIRef("mailto:org@example.org")
LEGISLATION = URIRef("http://data.europa.eu/eli/reg/2025/327/oj")
DATE = Literal("2026-01-02T03:04:05Z", datatype=_XSD.dateTime)
NO_ZONE = Literal("2026-01-02T03:04:05", datatype=_XSD.dateTime)
TITLE = Literal("Title", lang="en")
TEXT = Literal("Description", lang="en")
OTHER = EX.other


@dataclass(frozen=True)
class Nested:
    cls: str


CATALOG = {"dcat:contactPoint": Nested("Kind"), "dct:description": TEXT,
           "dct:publisher": Nested("Agent"), "dct:title": TITLE}
MINIMAL = {
    "Resource": {}, "Activity": {}, "PeriodOfTime": {}, "Attribution": {}, "QualityCertificate": {},
    "Agent": {"dct:identifier": Literal("agent"), "foaf:homepage": EX.home, "foaf:mbox": MAIL,
              "foaf:name": Literal("Organisation", lang="en")},
    "Kind": {"vcard:hasEmail": MAIL},
    "Identifier": {"skos:notation": Literal("id")},
    "ProvenanceStatement": {"rdfs:label": TITLE},
    "Relationship": {"dcat:hadRole": EX.role, "dct:relation": EX.relation},
    "Checksum": {"spdx:algorithm": EX.algorithm, "spdx:checksumValue": Literal("ABCD", datatype=_XSD.hexBinary)},
    "Column": {"csvw:datatype": Literal("string"), "csvw:name": Literal("column"),
               "csvw:title": TITLE, "dct:description": TEXT},
    "Table": {"csvw:column": Nested("Column"), "dct:title": TITLE},
    "TableGroup": {"csvw:table": Nested("Table"), "dct:title": TITLE},
    "Catalog": CATALOG,
    "Dataset": {**CATALOG, "dct:accessRights": PUBLIC, "dcatap:applicableLegislation": LEGISLATION,
                "dct:creator": Nested("Agent"), "dct:identifier": Literal("dataset"),
                "dcat:keyword": Literal("health"), "dcat:theme": HEAL},
    "Distribution": {"dcat:accessURL": EX.download, "dct:license": EX.license, "dct:title": TITLE},
    "DatasetSeries": {"dct:title": TITLE, "dct:description": TEXT},
    "DataService": {**CATALOG, "dct:accessRights": PUBLIC, "dct:identifier": Literal("service"),
                    "dct:license": EX.license, "dcat:theme": HEAL,
                    "dcat:endpointDescription": EX.description, "dcat:endpointURL": EX.endpoint},
}


def add_instance(graph, cls, focus):
    graph.add((focus, RDF.type, iri(CLASS_IRIS[cls])))
    for path, value in MINIMAL[cls].items():
        if isinstance(value, Nested):
            child = BNode()
            add_instance(graph, value.cls, child)
            value = child
        graph.add((focus, iri(path), value))


def set_values(graph, focus, path, *values):
    predicate = iri(path)
    graph.remove((focus, predicate, None))
    for value in values:
        if isinstance(value, Nested):
            child = BNode()
            add_instance(graph, value.cls, child)
            value = child
        graph.add((focus, predicate, value))


def edit(path, *values):
    return lambda g, s: set_values(g, s, path, *values)


def chain_edit(chain, path, *values):
    def mutate(graph, focus):
        for step in chain:
            focus = graph.value(focus, iri(step), any=False)
            assert focus is not None
        set_values(graph, focus, path, *values)
    return mutate


def nested_edit(path, cls, child, child_path=None, values=()):
    def mutate(graph, focus):
        set_values(graph, focus, path, child)
        add_instance(graph, cls, child)
        if child_path:
            set_values(graph, child, child_path, *values)
    return mutate


def extras(graph, focus):
    graph.add((focus, EX.extraPredicate, Literal("allowed")))


def violation(component, path):
    return SH[component + "ConstraintComponent"], iri(path)


@dataclass(frozen=True)
class Case:
    name: str
    cls: str | None
    edits: tuple = ()
    expected: tuple = ()
    target: Path = COMBINED
    fixture: str | None = None
    conforms: bool = True


CASES = []


def case(name, cls, *edits, fails=(), target=COMBINED, fixture=None, conforms=None):
    CASES.append(Case(name, cls, edits, tuple(violation(*v) for v in fails),
                      target, fixture, not fails if conforms is None else conforms))


def property_case(cls, path, label, values, component=None, *, target=COMBINED):
    case(f"{cls}-{path}-{label}", cls, edit(path, *values),
         fails=((component, path),) if component else (), target=target)


case("knownGood", None, fixture="knownGood.ttl")
case("knownBad", None, fixture="knownBad.ttl", conforms=False)
for cls in MEMBERS:
    target = Path("FairDataPointShape") / f"{cls}.ttl"
    case(f"bundle-{cls}-minimal", cls, target=target)
    if cls in {"Resource", "TableGroup"}:
        case(f"bundle-{cls}-open", cls, extras, target=target)
for cls in CLASS_IRIS:
    case(f"{cls}-minimal", cls)
case("Resource-open", "Resource", extras)
case("Agent-duplicate-lang-name", "Agent", edit("foaf:name", TITLE, Literal("Other", lang="en")),
     fails=(("UniqueLang", "foaf:name"),))
property_case("Agent", "foaf:homepage", "literal", [Literal("homepage")], "NodeKind")
property_case("Identifier", "skos:notation", "missing", [], "MinCount")
property_case("Identifier", "skos:notation", "two", [Literal("one"), Literal("two")], "MaxCount")
property_case("ProvenanceStatement", "rdfs:label", "missing", [], "MinCount")
property_case("ProvenanceStatement", "rdfs:label", "duplicate-lang",
              [TITLE, Literal("Other", lang="en")], "UniqueLang")
case("Attribution-nested-valid", "Attribution", edit("prov:agent", Nested("Agent")),
     edit("dcat:hadRole", EX.role))
case("Attribution-invalid-agent", "Attribution",
     nested_edit("prov:agent", "Agent", BNode(), "foaf:homepage", (Literal("bad"),)),
     fails=(("Node", "prov:agent"), ("NodeKind", "foaf:homepage")))
property_case("Attribution", "dcat:hadRole", "literal", [Literal("role")], "NodeKind")
for path in ("dcat:hadRole", "dct:relation"):
    property_case("Relationship", path, "missing", [], "MinCount")
    property_case("Relationship", path, "literal", [Literal("bad")], "NodeKind")
case("QualityCertificate-valid", "QualityCertificate", edit("oa:hasTarget", EX.target),
     edit("oa:hasBody", EX.body))
for path in ("oa:hasTarget", "oa:hasBody"):
    property_case("QualityCertificate", path, "literal", [Literal("bad")], "NodeKind")
for path in ("spdx:algorithm", "spdx:checksumValue"):
    property_case("Checksum", path, "missing", [], "MinCount")
property_case("Checksum", "spdx:checksumValue", "wrong-datatype", [Literal("ABCD")], "Datatype")
for path, values, component in (
    ("csvw:name", (), "MinCount"),
    ("csvw:title", (TITLE, Literal("Other", lang="en")), "UniqueLang"),
    ("dct:description", (TEXT, Literal("Other", lang="en")), "UniqueLang"),
    ("csvw:propertyUrl", (Literal("bad"),), "NodeKind"),
):
    case(f"TableGroup-invalid-Column-{path}", "TableGroup",
         chain_edit(("csvw:table", "csvw:column"), path, *values),
         fails=(("Node", "csvw:table"), ("Node", "csvw:column"), (component, path)))
case("TableGroup-invalid-Table-title", "TableGroup",
     chain_edit(("csvw:table",), "dct:title", TITLE, Literal("Other", lang="en")),
     fails=(("Node", "csvw:table"), ("UniqueLang", "dct:title")))
property_case("Activity", "dct:type", "IRI", [EX.activityType])
property_case("Activity", "dct:type", "literal", [Literal("bad")], "NodeKind")
for label, child in (("blank", BNode()), ("named", EX.activity)):
    case(f"R03-{label}", "Dataset", nested_edit("prov:wasGeneratedBy", "Activity", child))
case("R03-external", "Dataset", edit("prov:wasGeneratedBy", EX.externalActivity))
case("R03-literal", "Dataset", edit("prov:wasGeneratedBy", Literal("bad")),
     fails=(("NodeKind", "prov:wasGeneratedBy"),))
case("R03-invalid-nested", "Dataset",
     nested_edit("prov:wasGeneratedBy", "Activity", BNode(), "dct:type", (Literal("bad"),)),
     fails=(("Node", "prov:wasGeneratedBy"), ("NodeKind", "dct:type")))
for path in ("dct:title", "dct:description"):
    property_case("DatasetSeries", path, "missing", [], "MinCount")
property_case("DatasetSeries", "dct:description", "duplicate-lang",
              [TEXT, Literal("Other", lang="en")], "UniqueLang")
case("DatasetSeries-invalid-publisher", "DatasetSeries",
     nested_edit("dct:publisher", "Agent", BNode(), "foaf:homepage", (Literal("bad"),)),
     fails=(("Node", "dct:publisher"), ("NodeKind", "foaf:homepage")))
CUSTOM_ACCESS = EX.customAccessRight
for cls, component in (("DataService", None), ("Dataset", "In")):
    property_case(cls, "dct:accessRights", "R02-custom-combined", [CUSTOM_ACCESS], component)
    property_case(cls, "dct:accessRights", "R02-custom-bundle", [CUSTOM_ACCESS], component,
                  target=Path("FairDataPointShape") / f"{cls}.ttl")
for path in ("dcat:endpointURL", "dcat:endpointDescription"):
    property_case("DataService", path, "missing", [], "MinCount")
property_case("DataService", "dcat:servesDataset", "literal", [Literal("bad")], "NodeKind")
for cls, path, value in (("Dataset", "dcat:theme", TECH), ("DataService", "dcat:theme", TECH),
                         ("Dataset", "dcatap:applicableLegislation", EX.otherLegislation)):
    property_case(cls, path, "non-default", [value])
    property_case(cls, path, "missing-default", [], "MinCount")
for cls, path in (("Dataset", "healthdcatap:numberOfRecords"),
                  ("Dataset", "healthdcatap:numberOfUniqueIndividuals"),
                  ("Dataset", "healthdcatap:minTypicalAge"), ("Dataset", "healthdcatap:maxTypicalAge"),
                  ("Distribution", "dcat:byteSize")):
    property_case(cls, path, "nonnegative", [Literal(7, datatype=_XSD.nonNegativeInteger)])
    property_case(cls, path, "negative", [Literal(-1, datatype=_XSD.integer)], "Datatype")
    property_case(cls, path, "string", [Literal("7")], "Datatype")
for cls in ("Dataset", "Distribution"):
    property_case(cls, "dcat:temporalResolution", "duration", [Literal("P1Y", datatype=_XSD.duration)])
    property_case(cls, "dcat:temporalResolution", "wrong-datatype", [Literal("P1Y")], "Datatype")
case("Distribution-valid-checksum", "Distribution", edit("spdx:checksum", Nested("Checksum")))
case("Distribution-invalid-checksum", "Distribution",
     nested_edit("spdx:checksum", "Checksum", BNode(), "spdx:checksumValue", (Literal("bad"),)),
     fails=(("Node", "spdx:checksum"), ("Datatype", "spdx:checksumValue")))
property_case("Kind", "vcard:fn", "string", [Literal("Helpdesk", datatype=_XSD.string)])
property_case("Kind", "vcard:fn", "langString", [Literal("Helpdesk", lang="en")], "Datatype")

# Explicit coverage for all 15 pattern-bearing pairs, not just distinct patterns.
PATTERNS = {
    **{(cls, path): (DATE, NO_ZONE) for cls, paths in {
        "Catalog": ("dct:issued", "dct:modified"), "DataService": ("dct:modified",),
        "DatasetSeries": ("dct:issued", "dct:modified"), "Dataset": ("dct:issued", "dct:modified"),
        "Distribution": ("dct:issued", "dct:modified"),
        "PeriodOfTime": ("dcat:startDate", "dcat:endDate"),
    }.items() for path in paths},
    ("Agent", "foaf:mbox"): (MAIL, URIRef("mailto:invalid")),
    ("Kind", "vcard:hasEmail"): (MAIL, URIRef("mailto:invalid")),
    ("Dataset", "hri:anatomicalLocationCovered"): (URIRef("http://snomed.info/id/39607008"), EX.bad),
    ("Dataset", "hri:healthConditionOfInterest"): (URIRef("http://snomed.info/id/22298006"), EX.bad),
}
for (cls, path), (valid, invalid) in PATTERNS.items():
    property_case(cls, path, "regex-valid", [valid])
    property_case(cls, path, "regex-invalid", [invalid], "Pattern")
    if valid == DATE:
        property_case(cls, path, "datetime-wrong-datatype", [Literal(str(DATE))], "Datatype")
case("PeriodOfTime-both-timezone", "PeriodOfTime", edit("dcat:startDate", DATE), edit("dcat:endDate", DATE))
for label, value in (
    ("ICD10", "http://id.who.int/icd/release/10/2019/A00"),
    ("ICD11", "http://id.who.int/icd/entity/123456"),
    ("ORPHA", "http://www.orpha.net/ORDO/Orphanet_123"),
):
    property_case("Dataset", "hri:healthConditionOfInterest", label, [URIRef(value)])

# Fixed enum values from the approved Phase 4B baseline.
COMMITTED_COMBINED = parse(CORE / COMBINED)
ENUMS = (
    ('Dataset', 'dct:accessRights', (
        'http://publications.europa.eu/resource/authority/access-right/PUBLIC',
        'http://publications.europa.eu/resource/authority/access-right/RESTRICTED',
        'http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC',
    )),
    ('Distribution', 'adms:status', (
        'http://publications.europa.eu/resource/authority/distribution-status/COMPLETED',
        'http://publications.europa.eu/resource/authority/distribution-status/DEVELOP',
        'http://publications.europa.eu/resource/authority/distribution-status/WITHDRAWN',
        'http://publications.europa.eu/resource/authority/distribution-status/PLANNED',
        'http://publications.europa.eu/resource/authority/distribution-status/ARCHIVE',
        'http://publications.europa.eu/resource/authority/distribution-status/ONGOING',
        'http://publications.europa.eu/resource/authority/distribution-status/REQUIRED',
        'http://publications.europa.eu/resource/authority/distribution-status/OP_DATPRO',
        'http://publications.europa.eu/resource/authority/distribution-status/DEPRECATED',
    )),
 )
for cls, path, values in ENUMS:
    node = URIRef(PREFIXES["hrishapes"] + cls + "Shape#" + path)
    terms = list(Collection(COMMITTED_COMBINED, COMMITTED_COMBINED.value(node, SH["in"])))
    assert terms == list(map(URIRef, values))
    for i, term in enumerate(map(URIRef, values), 1):
        property_case(cls, path, f"enum-{i}-{str(term).rsplit('/', 1)[-1]}", [term])
    property_case(cls, path, "enum-unlisted", [EX.unlisted], "In")


def matched_violations(report, *, root_only=False):
    results = (report.objects(None, SH.result) if root_only else
               report.subjects(RDF.type, SH.ValidationResult))
    return Counter((report.value(r, SH.sourceConstraintComponent), report.value(r, SH.resultPath))
                   for r in results)


def test_behavior_coverage():
    actual = {(str(s).split("/")[-1].split("Shape#")[0], COMMITTED_COMBINED.value(s, SH.path))
              for s in COMMITTED_COMBINED.subjects(SH.pattern, None)}
    assert actual == {(cls, iri(path)) for cls, path in PATTERNS}
    assert len(actual) == 15
    assert {COMMITTED_COMBINED.value(s, SH.targetClass)
            for s in COMMITTED_COMBINED.subjects(RDF.type, SH.NodeShape)} == {iri(v) for v in CLASS_IRIS.values()}
    assert len(CLASS_IRIS) == 19
    assert len(CASES) == 161
    assert {record.name for record in CASES if not record.conforms} == set(EXPECTED_VIOLATIONS)
    assert {record.cls for record in CASES if record.cls} == set(CLASS_IRIS)
    assert len({record.name for record in CASES}) == len(CASES)
    assert set(COMMITTED_COMBINED.objects(None, SH.datatype)) == {
        _XSD.string, _XSD.dateTime, _XSD.nonNegativeInteger, _XSD.duration, _XSD.hexBinary}


# Exact constraint/path multiplicities observed on the frozen baseline in
# Phase 4B (including detail results). Positive cases must report no violations.
EXPECTED_VIOLATIONS = {
    'knownBad': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:minTypicalAge', 1),
        ('sh:DatatypeConstraintComponent', 'spdx:checksumValue', 6),
        ('sh:MinCountConstraintComponent', 'dct:creator', 1),
        ('sh:MinCountConstraintComponent', 'dct:title', 1),
        ('sh:NodeConstraintComponent', 'spdx:checksum', 3),
        ('sh:NodeConstraintComponent', 'dcat:contactPoint', 3),
        ('sh:NodeKindConstraintComponent', 'dcatap:availability', 1),
        ('sh:NodeKindConstraintComponent', 'edam:has_topic', 1),
        ('sh:NodeKindConstraintComponent', 'schema:measurementTechnique', 1),
        ('sh:NodeKindConstraintComponent', 'hri:anatomicalLocationCovered', 1),
        ('sh:PatternConstraintComponent', 'vcard:hasEmail', 4),
        ('sh:PatternConstraintComponent', 'hri:anatomicalLocationCovered', 1),
        ('sh:PatternConstraintComponent', 'hri:healthConditionOfInterest', 1),
    ),
    'Agent-duplicate-lang-name': (
        ('sh:UniqueLangConstraintComponent', 'foaf:name', 1),
    ),
    'Agent-foaf:homepage-literal': (
        ('sh:NodeKindConstraintComponent', 'foaf:homepage', 1),
    ),
    'Identifier-skos:notation-missing': (
        ('sh:MinCountConstraintComponent', 'skos:notation', 1),
    ),
    'Identifier-skos:notation-two': (
        ('sh:MaxCountConstraintComponent', 'skos:notation', 1),
    ),
    'ProvenanceStatement-rdfs:label-missing': (
        ('sh:MinCountConstraintComponent', 'rdfs:label', 1),
    ),
    'ProvenanceStatement-rdfs:label-duplicate-lang': (
        ('sh:UniqueLangConstraintComponent', 'rdfs:label', 1),
    ),
    'Attribution-invalid-agent': (
        ('sh:NodeConstraintComponent', 'prov:agent', 1),
        ('sh:NodeKindConstraintComponent', 'foaf:homepage', 2),
    ),
    'Attribution-dcat:hadRole-literal': (
        ('sh:NodeKindConstraintComponent', 'dcat:hadRole', 1),
    ),
    'Relationship-dcat:hadRole-missing': (
        ('sh:MinCountConstraintComponent', 'dcat:hadRole', 1),
    ),
    'Relationship-dcat:hadRole-literal': (
        ('sh:NodeKindConstraintComponent', 'dcat:hadRole', 1),
    ),
    'Relationship-dct:relation-missing': (
        ('sh:MinCountConstraintComponent', 'dct:relation', 1),
    ),
    'Relationship-dct:relation-literal': (
        ('sh:NodeKindConstraintComponent', 'dct:relation', 1),
    ),
    'QualityCertificate-oa:hasTarget-literal': (
        ('sh:NodeKindConstraintComponent', 'oa:hasTarget', 1),
    ),
    'QualityCertificate-oa:hasBody-literal': (
        ('sh:NodeKindConstraintComponent', 'oa:hasBody', 1),
    ),
    'Checksum-spdx:algorithm-missing': (
        ('sh:MinCountConstraintComponent', 'spdx:algorithm', 1),
    ),
    'Checksum-spdx:checksumValue-missing': (
        ('sh:MinCountConstraintComponent', 'spdx:checksumValue', 1),
    ),
    'Checksum-spdx:checksumValue-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'spdx:checksumValue', 1),
    ),
    'TableGroup-invalid-Column-csvw:name': (
        ('sh:MinCountConstraintComponent', 'csvw:name', 3),
        ('sh:NodeConstraintComponent', 'csvw:column', 2),
        ('sh:NodeConstraintComponent', 'csvw:table', 1),
    ),
    'TableGroup-invalid-Column-csvw:title': (
        ('sh:NodeConstraintComponent', 'csvw:column', 2),
        ('sh:NodeConstraintComponent', 'csvw:table', 1),
        ('sh:UniqueLangConstraintComponent', 'csvw:title', 3),
    ),
    'TableGroup-invalid-Column-dct:description': (
        ('sh:NodeConstraintComponent', 'csvw:column', 2),
        ('sh:NodeConstraintComponent', 'csvw:table', 1),
        ('sh:UniqueLangConstraintComponent', 'dct:description', 3),
    ),
    'TableGroup-invalid-Column-csvw:propertyUrl': (
        ('sh:NodeConstraintComponent', 'csvw:column', 2),
        ('sh:NodeConstraintComponent', 'csvw:table', 1),
        ('sh:NodeKindConstraintComponent', 'csvw:propertyUrl', 3),
    ),
    'TableGroup-invalid-Table-title': (
        ('sh:NodeConstraintComponent', 'csvw:table', 1),
        ('sh:UniqueLangConstraintComponent', 'dct:title', 2),
    ),
    'Activity-dct:type-literal': (
        ('sh:NodeKindConstraintComponent', 'dct:type', 1),
    ),
    'R03-literal': (
        ('sh:NodeKindConstraintComponent', 'prov:wasGeneratedBy', 1),
    ),
    'R03-invalid-nested': (
        ('sh:NodeConstraintComponent', 'prov:wasGeneratedBy', 1),
        ('sh:NodeKindConstraintComponent', 'dct:type', 2),
    ),
    'DatasetSeries-dct:title-missing': (
        ('sh:MinCountConstraintComponent', 'dct:title', 1),
    ),
    'DatasetSeries-dct:description-missing': (
        ('sh:MinCountConstraintComponent', 'dct:description', 1),
    ),
    'DatasetSeries-dct:description-duplicate-lang': (
        ('sh:UniqueLangConstraintComponent', 'dct:description', 1),
    ),
    'DatasetSeries-invalid-publisher': (
        ('sh:NodeConstraintComponent', 'dct:publisher', 1),
        ('sh:NodeKindConstraintComponent', 'foaf:homepage', 2),
    ),
    'Dataset-dct:accessRights-R02-custom-combined': (
        ('sh:InConstraintComponent', 'dct:accessRights', 1),
    ),
    'Dataset-dct:accessRights-R02-custom-bundle': (
        ('sh:InConstraintComponent', 'dct:accessRights', 1),
    ),
    'DataService-dcat:endpointURL-missing': (
        ('sh:MinCountConstraintComponent', 'dcat:endpointURL', 1),
    ),
    'DataService-dcat:endpointDescription-missing': (
        ('sh:MinCountConstraintComponent', 'dcat:endpointDescription', 1),
    ),
    'DataService-dcat:servesDataset-literal': (
        ('sh:NodeKindConstraintComponent', 'dcat:servesDataset', 1),
    ),
    'Dataset-dcat:theme-missing-default': (
        ('sh:MinCountConstraintComponent', 'dcat:theme', 1),
    ),
    'DataService-dcat:theme-missing-default': (
        ('sh:MinCountConstraintComponent', 'dcat:theme', 1),
    ),
    'Dataset-dcatap:applicableLegislation-missing-default': (
        ('sh:MinCountConstraintComponent', 'dcatap:applicableLegislation', 1),
    ),
    'Dataset-healthdcatap:numberOfRecords-negative': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:numberOfRecords', 1),
    ),
    'Dataset-healthdcatap:numberOfRecords-string': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:numberOfRecords', 1),
    ),
    'Dataset-healthdcatap:numberOfUniqueIndividuals-negative': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:numberOfUniqueIndividuals', 1),
    ),
    'Dataset-healthdcatap:numberOfUniqueIndividuals-string': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:numberOfUniqueIndividuals', 1),
    ),
    'Dataset-healthdcatap:minTypicalAge-negative': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:minTypicalAge', 1),
    ),
    'Dataset-healthdcatap:minTypicalAge-string': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:minTypicalAge', 1),
    ),
    'Dataset-healthdcatap:maxTypicalAge-negative': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:maxTypicalAge', 1),
    ),
    'Dataset-healthdcatap:maxTypicalAge-string': (
        ('sh:DatatypeConstraintComponent', 'healthdcatap:maxTypicalAge', 1),
    ),
    'Distribution-dcat:byteSize-negative': (
        ('sh:DatatypeConstraintComponent', 'dcat:byteSize', 1),
    ),
    'Distribution-dcat:byteSize-string': (
        ('sh:DatatypeConstraintComponent', 'dcat:byteSize', 1),
    ),
    'Dataset-dcat:temporalResolution-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dcat:temporalResolution', 1),
    ),
    'Distribution-dcat:temporalResolution-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dcat:temporalResolution', 1),
    ),
    'Distribution-invalid-checksum': (
        ('sh:DatatypeConstraintComponent', 'spdx:checksumValue', 2),
        ('sh:NodeConstraintComponent', 'spdx:checksum', 1),
    ),
    'Kind-vcard:fn-langString': (
        ('sh:DatatypeConstraintComponent', 'vcard:fn', 1),
    ),
    'Catalog-dct:issued-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:issued', 1),
    ),
    'Catalog-dct:issued-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:issued', 1),
    ),
    'Catalog-dct:modified-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:modified', 1),
    ),
    'Catalog-dct:modified-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:modified', 1),
    ),
    'DataService-dct:modified-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:modified', 1),
    ),
    'DataService-dct:modified-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:modified', 1),
    ),
    'DatasetSeries-dct:issued-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:issued', 1),
    ),
    'DatasetSeries-dct:issued-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:issued', 1),
    ),
    'DatasetSeries-dct:modified-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:modified', 1),
    ),
    'DatasetSeries-dct:modified-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:modified', 1),
    ),
    'Dataset-dct:issued-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:issued', 1),
    ),
    'Dataset-dct:issued-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:issued', 1),
    ),
    'Dataset-dct:modified-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:modified', 1),
    ),
    'Dataset-dct:modified-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:modified', 1),
    ),
    'Distribution-dct:issued-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:issued', 1),
    ),
    'Distribution-dct:issued-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:issued', 1),
    ),
    'Distribution-dct:modified-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dct:modified', 1),
    ),
    'Distribution-dct:modified-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dct:modified', 1),
    ),
    'PeriodOfTime-dcat:startDate-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dcat:startDate', 1),
    ),
    'PeriodOfTime-dcat:startDate-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dcat:startDate', 1),
    ),
    'PeriodOfTime-dcat:endDate-regex-invalid': (
        ('sh:PatternConstraintComponent', 'dcat:endDate', 1),
    ),
    'PeriodOfTime-dcat:endDate-datetime-wrong-datatype': (
        ('sh:DatatypeConstraintComponent', 'dcat:endDate', 1),
    ),
    'Agent-foaf:mbox-regex-invalid': (
        ('sh:PatternConstraintComponent', 'foaf:mbox', 1),
    ),
    'Kind-vcard:hasEmail-regex-invalid': (
        ('sh:PatternConstraintComponent', 'vcard:hasEmail', 1),
    ),
    'Dataset-hri:anatomicalLocationCovered-regex-invalid': (
        ('sh:PatternConstraintComponent', 'hri:anatomicalLocationCovered', 1),
    ),
    'Dataset-hri:healthConditionOfInterest-regex-invalid': (
        ('sh:PatternConstraintComponent', 'hri:healthConditionOfInterest', 1),
    ),
    'Dataset-dct:accessRights-enum-unlisted': (
        ('sh:InConstraintComponent', 'dct:accessRights', 1),
    ),
    'Distribution-adms:status-enum-unlisted': (
        ('sh:InConstraintComponent', 'adms:status', 1),
    ),
}


@pytest.mark.parametrize("record", CASES, ids=lambda c: c.name)
def test_behavior(record, shapes):
    if record.fixture:
        data = parse(ROOT / "tests/testdata" / record.fixture)
    else:
        data = Graph()
        add_instance(data, record.cls, FOCUS)
        for modify in record.edits:
            modify(data, FOCUS)
    conforms, report, message = validate(fresh(data), shacl_graph=fresh(shapes[record.target]), inference="none")
    expected = Counter({(iri(component), iri(path) if path else None): count
                        for component, path, count in EXPECTED_VIOLATIONS.get(record.name, ())})
    assert conforms == record.conforms, message
    assert matched_violations(report) == expected, message
    assert set(record.expected) <= set(expected)
