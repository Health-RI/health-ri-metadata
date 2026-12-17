"""Full, isolated Phase 4 release and behavioral equivalence checks."""
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys

import pytest
import yaml
from pyshacl import validate
from pyshacl.entrypoints import meta_validate
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.compare import graph_diff, isomorphic
from rdflib.namespace import OWL, RDF, SH, XSD as _XSD

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.linkml_migration.package_artifacts import package

CORE = ROOT / "Formalisation(shacl)/Core"
COMBINED = Path("ValidationShape/HRI-Datamodel-shapes.ttl")
PIECES = sorted(p.relative_to(CORE) for p in (CORE / "PiecesShape").glob("*.ttl"))
BUNDLES = sorted(p.relative_to(CORE) for p in (CORE / "FairDataPointShape").glob("*.ttl"))
ARTIFACTS = [*PIECES, *BUNDLES, COMBINED]
BASELINE_HELPERS = runpy.run_path(str(ROOT / "tests/test_shape_composition.py"))
normalize = BASELINE_HELPERS["_remove_ontology_metadata"]
MEMBERS = BASELINE_HELPERS["BUNDLE_PIECES"]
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


def command(args, cwd=ROOT, env=None):
    process = subprocess.run([str(x) for x in args], cwd=cwd, env=env,
                             capture_output=True, text=True)
    assert process.returncode == 0, process.stdout + process.stderr
    return process.stdout


@pytest.fixture(scope="session")
def builds(tmp_path_factory):
    workspace = tmp_path_factory.mktemp("phase4-builds")
    for seed in ("0", "321"):
        command([sys.executable, ROOT / "scripts/linkml_migration/package_artifacts.py",
                 "--root", ROOT, "--output-dir", workspace / seed],
                env={**os.environ, "PYTHONHASHSEED": seed})
    return workspace / "0", workspace / "321"


@pytest.fixture(scope="session")
def shape_pairs(builds):
    return {path: (parse(builds[0] / "Core" / path), parse(CORE / path))
            for path in ARTIFACTS}


def files(path):
    return {p.relative_to(path).as_posix(): p for p in path.rglob("*") if p.is_file()}


def test_cat1_determinism_manifest(builds):
    first, second = map(files, builds)
    assert len(ARTIFACTS) == 27 and len(PIECES) == 19 and len(BUNDLES) == 7
    expected_files = {"Core/" + p.as_posix() for p in ARTIFACTS} | {
        "Core/Properties.yaml", "linkml/consolidated-reference.yaml",
        "linkml/derived-fdp.yaml", "release-manifest.json"}
    assert set(first) == set(second) == expected_files
    assert len(first) == 31
    for name in first:
        assert first[name].read_bytes() == second[name].read_bytes(), name
    raw = first["release-manifest.json"].read_bytes()
    assert raw == (ROOT / "Documents/linkml-migration/phase-4-release-manifest.json").read_bytes()
    manifest = json.loads(raw)
    assert manifest["baseline_anchor_commit"] == "a0643906a3f6f234d0fad6f39b44069b6edce91c"
    assert manifest["manifest_schema_version"] == "1.0.0"
    assert manifest["model_version"] == "2.1.0"
    sources = manifest["authoritative_sources"]
    expected_sources = {p.relative_to(ROOT).as_posix() for p in (ROOT / "schema").glob("*.yaml")} | {
        "profiles/fdp.yaml", "vocabularies/vocabularies.yaml", ".linkmllint.yaml",
        "Formalisation(shacl)/Core/ValueLists/edam-has-topic.tsv",
        "Formalisation(shacl)/Core/ValueLists/schema-measurement-technique.tsv"}
    assert len(sources) == 10 and {r["path"] for r in sources} == expected_sources
    groups = manifest["generated_artifacts"]
    assert {k: len(v) for k, v in groups.items()} == {
        "linkml": 2, "pieces": 19, "fdp_bundles": 7, "validation": 1, "config": 1}
    records = [r for group in groups.values() for r in group]
    assert len(records) == 30 and {r["path"] for r in records} == expected_files - {"release-manifest.json"}
    for record, base in [(r, ROOT) for r in sources] + [(r, builds[0]) for r in records]:
        path = base / record["path"]
        data = path.read_bytes()
        assert record["size_bytes"] == len(data), path
        assert record["sha256"] == hashlib.sha256(data).hexdigest(), path
        if path.suffix == ".ttl":
            assert record["triple_count"] == len(parse(path)), path
            assert record["meta_shacl_conforms"] is True


@pytest.mark.parametrize("path", ARTIFACTS, ids=str)
def test_cat1_artifact_equivalence_and_meta(path, shape_pairs):
    generated, frozen = shape_pairs[path]
    expected, actual = fresh(frozen), fresh(generated)
    normalize(expected)
    normalize(actual)
    assert isomorphic(expected, actual)
    common, missing, extra = graph_diff(expected, actual)
    assert len(common) == len(expected) == len(actual)
    assert not missing and not extra
    assert not list(generated.subjects(RDF.type, OWL.Ontology))
    declarations = union(shape_pairs[p][0] for p in PIECES) if path in PIECES else generated
    assert set(generated.objects(None, SH.node)) <= set(declarations.subjects(RDF.type, SH.NodeShape))
    conforms, _, report = meta_validate(fresh(generated), inference="none", allow_warnings=False)
    assert conforms, report
    print("ARTIFACT", json.dumps([str(path), len(frozen), len(expected), len(generated),
                                  len(missing), len(extra)]))


@pytest.mark.parametrize("name", ["combined", *MEMBERS])
def test_cat1_strict_composition(name, shape_pairs):
    if name == "combined":
        paths, target = PIECES, COMBINED
    else:
        paths = [Path("PiecesShape") / p for p in MEMBERS[name]]
        target = Path("FairDataPointShape") / f"{name}.ttl"
    assert isomorphic(union(shape_pairs[p][0] for p in paths), shape_pairs[target][0])


def test_cat1_predicate_totals(shape_pairs):
    pieces = union(shape_pairs[p][0] for p in PIECES)
    assert Counter(p for _, p, _ in pieces) == {iri(k): v for k, v in COUNTS.items()}
    for paths, total in [(PIECES, 1414), (BUNDLES, 1803), ([COMBINED], 1414)]:
        assert sum(len(shape_pairs[p][0]) for p in paths) == total
    assert sum(len(frozen) - len(generated) for generated, frozen in shape_pairs.values()) == 335


def test_cat1_properties(builds):
    actual = yaml.safe_load((builds[0] / "Core/Properties.yaml").read_text())
    expected = yaml.safe_load((CORE / "Properties.yaml").read_text())
    assert len(actual) == 9 and actual == expected


@pytest.mark.parametrize("filename", ["consolidated-reference.yaml", "derived-fdp.yaml"])
@pytest.mark.parametrize("operation", ["validate", "lint"])
def test_cat1_distribution_linkml(builds, filename, operation):
    cli = Path(sys.executable).with_name("linkml")
    schema = builds[0] / "linkml" / filename
    args = [cli, operation, schema] if operation == "validate" else [
        cli, "lint", "--config", ROOT / ".linkmllint.yaml", "--format", "json", schema]
    out = command(args)
    if operation == "lint":
        assert json.loads(out) == []
    else:
        assert "No issues found" in out


def test_cat2_staged_baseline(builds, tmp_path):
    staged = tmp_path / "staged_repo"
    staged.mkdir()
    shutil.copy2(ROOT / "pyproject.toml", staged)
    shutil.copytree(ROOT / "tests", staged / "tests", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "Formalisation(shacl)", staged / "Formalisation(shacl)")
    core = staged / "Formalisation(shacl)/Core"
    for path in [*ARTIFACTS, Path("Properties.yaml")]:
        generated = builds[0] / "Core" / path
        shutil.copy2(generated, core / path)
        assert (core / path).read_bytes() == generated.read_bytes()
    assert not list(parse(core / COMBINED).subjects(RDF.type, OWL.Ontology))
    assert parse(CORE / COMBINED).value(predicate=RDF.type, object=OWL.Ontology) is not None
    out = command([sys.executable, "-m", "pytest", "-v", "tests"], cwd=staged)
    print("STAGED", out.splitlines()[-1])
    assert re.search(r"\b98 passed\b", out)
    assert not re.search(r"\b\d+ (?:failed|skipped|errors?|xfailed|xpassed)\b", out)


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

# Exact committed order and membership are verified structurally; independently
# exercise every term from the frozen RDF collection in the behavioral matrix.
FROZEN_COMBINED = parse(CORE / COMBINED)
for cls, path, count in (("Dataset", "dct:accessRights", 3), ("Distribution", "adms:status", 9)):
    node = URIRef(PREFIXES["hrishapes"] + cls + "Shape#" + path)
    terms = list(Collection(FROZEN_COMBINED, FROZEN_COMBINED.value(node, SH["in"])))
    assert len(terms) == count
    for i, term in enumerate(terms, 1):
        property_case(cls, path, f"enum-{i}-{str(term).rsplit('/', 1)[-1]}", [term])
    property_case(cls, path, "enum-unlisted", [EX.unlisted], "In")


def matched_violations(report, *, root_only=False):
    results = (report.objects(None, SH.result) if root_only else
               report.subjects(RDF.type, SH.ValidationResult))
    return Counter((report.value(r, SH.sourceConstraintComponent), report.value(r, SH.resultPath))
                   for r in results)


def test_cat3_coverage():
    actual = {(str(s).split("/")[-1].split("Shape#")[0], FROZEN_COMBINED.value(s, SH.path))
              for s in FROZEN_COMBINED.subjects(SH.pattern, None)}
    assert actual == {(cls, iri(path)) for cls, path in PATTERNS}
    assert len(actual) == 15
    assert {FROZEN_COMBINED.value(s, SH.targetClass)
            for s in FROZEN_COMBINED.subjects(RDF.type, SH.NodeShape)} == {iri(v) for v in CLASS_IRIS.values()}
    assert len(CLASS_IRIS) == 19
    assert {record.cls for record in CASES if record.cls} == set(CLASS_IRIS)
    assert len({record.name for record in CASES}) == len(CASES)
    assert set(FROZEN_COMBINED.objects(None, SH.datatype)) == {
        _XSD.string, _XSD.dateTime, _XSD.nonNegativeInteger, _XSD.duration, _XSD.hexBinary}


def display_pairs(counter):
    return [[str(component), str(path) if path is not None else None, n]
            for (component, path), n in sorted(counter.items(), key=lambda item: tuple(map(str, item[0])))]


@pytest.mark.parametrize("record", CASES, ids=lambda c: c.name)
def test_cat3_behavior(record, shape_pairs):
    if record.fixture:
        data = parse(ROOT / "tests/testdata" / record.fixture)
    else:
        data = Graph()
        add_instance(data, record.cls, FOCUS)
        for modify in record.edits:
            modify(data, FOCUS)
    generated, frozen = shape_pairs[record.target]
    gen_ok, gen_report, gen_text = validate(fresh(data), shacl_graph=fresh(generated), inference="none")
    base_ok, base_report, base_text = validate(fresh(data), shacl_graph=fresh(frozen), inference="none")
    assert gen_ok == base_ok == record.conforms, (gen_text, base_text)
    gen_pairs, base_pairs = matched_violations(gen_report), matched_violations(base_report)
    assert gen_pairs == base_pairs, (gen_pairs, base_pairs)
    assert matched_violations(gen_report, root_only=True) == matched_violations(base_report, root_only=True)
    assert set(record.expected) <= set(gen_pairs), (record.expected, gen_pairs)
    if record.fixture == "knownBad.ttl":
        assert gen_pairs, gen_text
    print("BEHAVIOR", json.dumps({"case": record.name, "target": str(record.target),
          "generated": gen_ok, "frozen": base_ok, "violations": display_pairs(gen_pairs)}))


def test_cat4_nonempty_output(tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_bytes(b"untouched")
    with pytest.raises(ValueError, match="absent or empty"):
        package(ROOT, output)
    assert files(output) == {"keep.txt": sentinel} and sentinel.read_bytes() == b"untouched"


def test_cat4_poc_rejected(tmp_path):
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="requires scope: full"):
        package(ROOT / "poc/linkml", output, ROOT / "Documents/linkml-migration/schemas")
    assert not output.exists() or not files(output)
