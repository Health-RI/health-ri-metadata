"""Independent Reference generation and behavioral separation from FDP SHACL."""
from collections import Counter
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml
from linkml_runtime.utils.schemaview import SchemaView
from pyshacl import validate
from pyshacl.entrypoints import meta_validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, SH, XSD

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.linkml_migration.generate_reference_shacl import (
    COMBINED, DESTINATION, NAMESPACE, PIECES_DIR, VOCABULARY_CONTRACT, generate_reference,
)

REFERENCE = ROOT / DESTINATION
FDP = ROOT / "Formalisation(shacl)/Core/ValidationShape/HRI-Datamodel-shapes.ttl"
PREFIXES = yaml.safe_load((ROOT / "schema/common.yaml").read_text())["prefixes"]
REGISTRY = yaml.safe_load((ROOT / "vocabularies/vocabularies.yaml").read_text())["entries"]
EX = Namespace("https://example.org/reference/")
PUBLIC = URIRef("http://publications.europa.eu/resource/authority/access-right/PUBLIC")


def iri(curie):
    prefix, local = str(curie).split(":", 1)
    return URIRef(PREFIXES[prefix] + local)


def parse(path):
    return Graph().parse(path, format="turtle")


def snapshot(directory):
    return {p.relative_to(directory): p.read_bytes() for p in directory.rglob("*") if p.is_file()}


@pytest.fixture(scope="module")
def graphs():
    return parse(REFERENCE / COMBINED), parse(FDP)


def test_reference_inventory(graphs):
    reference, fdp = graphs
    view = SchemaView(str(ROOT / "schema/health-ri-core.yaml"))
    classes = view.all_classes()
    nodes = set(reference.subjects(RDF.type, SH.NodeShape))
    props = set(reference.objects(None, SH.property))
    assert nodes == {URIRef(NAMESPACE + name + "Shape") for name in classes}
    assert len(nodes) == 19 and len(props) == 165
    assert (nodes | props).isdisjoint(set(fdp.subjects()))
    assert not list(reference.objects(URIRef(NAMESPACE + "ResourceShape"), SH.property))
    expected_props = set()
    for name, cls in classes.items():
        node = URIRef(NAMESPACE + name + "Shape")
        assert set(reference.objects(node, SH.targetClass)) == {iri(cls.class_uri)}
        slots = view.class_induced_slots(name)
        assert len(set(reference.objects(node, SH.property))) == len(slots)
        for slot in slots:
            path = str(slot.annotations["property_curie"].value)
            prop = URIRef(str(node) + "#" + path)
            expected_props.add(prop)
            assert (node, SH.property, prop) in reference
            assert set(reference.objects(prop, SH.path)) == {iri(path)}
            assert set(reference.objects(prop, SH.minCount)) == ({Literal(1)} if slot.required else set())
            assert set(reference.objects(prop, SH.maxCount)) == (set() if slot.multivalued else {Literal(1)})
            # Independently derive range from the canonical RDF range and LinkML type.
            conceptual = str(slot.annotations["conceptual_range_curie"].value)
            if slot.range in classes:
                assert set(reference.objects(prop, SH["class"])) == {iri(conceptual)}
                assert set(reference.objects(prop, SH.nodeKind)) == {SH.BlankNodeOrIRI}
                assert not list(reference.objects(prop, SH.datatype))
            else:
                assert not list(reference.objects(prop, SH["class"]))
                if slot.range == "uri":
                    assert set(reference.objects(prop, SH.nodeKind)) == {SH.IRI}
                    assert not list(reference.objects(prop, SH.datatype))
                else:
                    assert set(reference.objects(prop, SH.nodeKind)) == {SH.Literal}
                    assert set(reference.objects(prop, SH.datatype)) == (
                        set() if conceptual == "rdfs:Literal" else {iri(conceptual)})
            entry = REGISTRY.get(name, {}).get(path, {})
            heads = list(reference.objects(prop, SH["in"]))
            if entry.get("mode") == "enforced_sh_in":
                assert len(heads) == 1
                assert list(Collection(reference, heads[0])) == list(map(URIRef, entry["values"]))
            else:
                assert not heads
            assert set(reference.objects(prop, SH.pattern)) == (
                {Literal(entry["pattern"])} if entry.get("mode") == "enforced_uri_pattern" else set())
    assert props == expected_props
    counts = Counter(p for _, p, _ in reference)
    assert counts == {
        RDF.type: 19, URIRef(PREFIXES["rdfs"] + "label"): 19,
        SH.targetClass: 19, SH.property: 165, SH.path: 165, SH.name: 165, SH.description: 165,
        SH.minCount: 48, SH.maxCount: 72, SH.nodeKind: 165, SH.datatype: 20,
        SH["class"]: 40, SH.pattern: 2, SH["in"]: 2, RDF.first: 12, RDF.rest: 12,
    }
    assert len(set(reference.objects(None, SH.path))) == 103
    assert not any(str(p).startswith(PREFIXES["dash"]) for _, p, _ in reference)
    for predicate in (SH.closed, SH.node, SH.uniqueLang, SH.defaultValue, SH.ignoredProperties):
        assert not list(reference.objects(None, predicate))


def test_reference_pieces_and_meta_shacl(graphs):
    reference, _ = graphs
    paths = sorted((REFERENCE / PIECES_DIR).glob("*.ttl"))
    assert len(paths) == 19
    assert len(snapshot(REFERENCE)) == 20
    union = Graph()
    for path in paths:
        piece = parse(path)
        assert len(set(piece.subjects(RDF.type, SH.NodeShape))) == 1
        assert not list(piece.objects(None, SH.node))
        conforms, _, report = meta_validate(piece, inference="none", allow_warnings=False)
        assert conforms, report
        union += parse(path)
    assert isomorphic(reference, union)
    conforms, _, report = meta_validate(parse(REFERENCE / COMBINED), inference="none", allow_warnings=False)
    assert conforms, report


def minimal_catalog():
    return Graph().parse(data="""
        @prefix ex: <https://example.org/reference/> .
        @prefix dcat: <http://www.w3.org/ns/dcat#> .
        @prefix dct: <http://purl.org/dc/terms/> .
        @prefix foaf: <http://xmlns.com/foaf/0.1/> .
        @prefix vcard: <http://www.w3.org/2006/vcard/ns#> .
        ex:catalog a dcat:Catalog ;
            dct:title "Catalogue"@en ; dct:description "Description"@en ;
            dct:publisher ex:agent ; dcat:contactPoint _:contact .
        ex:agent a foaf:Agent ; dct:identifier "agent" ;
            foaf:homepage ex:homepage ; foaf:mbox <mailto:org@example.org> ; foaf:name "Organisation"@en .
        _:contact a vcard:Kind ; vcard:hasEmail <mailto:org@example.org> .
    """, format="turtle")


def add_dataset(graph):
    contact = graph.value(EX.catalog, iri("dcat:contactPoint"))
    for p, o in (
        (RDF.type, iri("dcat:Dataset")), (iri("dct:title"), Literal("Dataset", lang="en")),
        (iri("dct:description"), Literal("Description", lang="en")), (iri("dct:publisher"), EX.agent),
        (iri("dct:creator"), EX.agent), (iri("dcat:contactPoint"), contact),
        (iri("dct:accessRights"), PUBLIC), (iri("dcatap:applicableLegislation"), EX.legislation),
        (iri("dct:identifier"), Literal("Dataset")), (iri("dcat:keyword"), Literal("health")),
        (iri("dcat:theme"), EX.theme),
    ):
        graph.add((EX.dataset, p, o))
    graph.add((EX.catalog, iri("dcat:dataset"), EX.dataset))


def check(data, shapes, expected=()):
    conforms, report, message = validate(data, shacl_graph=shapes, inference="none")
    found = Counter((report.value(r, SH.sourceConstraintComponent), report.value(r, SH.resultPath))
                    for r in report.objects(None, SH.result))
    assert conforms == (not expected), message
    assert found == Counter(expected), message


def test_catalog_requirement_separation(graphs):
    reference, fdp = graphs
    data = minimal_catalog()
    check(data, reference, [(SH.MinCountConstraintComponent, iri("dcat:dataset"))])
    check(data, fdp)
    add_dataset(data)
    check(data, reference)
    check(data, fdp)


def test_distribution_requirement_separation(graphs):
    reference, fdp = graphs
    data = Graph()
    for p, o in ((RDF.type, iri("dcat:Distribution")), (iri("dcat:accessURL"), EX.download),
                 (iri("dct:license"), EX.license)):
        data.add((EX.distribution, p, o))
    check(data, reference)
    check(data, fdp, [(SH.MinCountConstraintComponent, iri("dct:title"))])
    data.add((EX.distribution, iri("dct:title"), Literal("Title", lang="en")))
    check(data, reference)
    check(data, fdp)


def test_range_and_literal_behavior(graphs):
    reference, _ = graphs
    data = minimal_catalog()
    add_dataset(data)
    path = iri("dcat:distribution")
    data.add((EX.dataset, path, EX.link))
    check(data, reference, [(SH.ClassConstraintComponent, path)])
    data.add((EX.link, RDF.type, iri("dcat:Resource")))
    check(data, reference, [(SH.ClassConstraintComponent, path)])
    data.add((EX.link, RDF.type, iri("dcat:Distribution")))
    data.add((EX.link, iri("dcat:accessURL"), EX.download))
    data.add((EX.link, iri("dct:license"), EX.license))
    check(data, reference)
    # Broad literal ranges accept typed and language-tagged literals; no FDP uniqueLang.
    for value in (Literal(3), Literal("Titre", lang="fr"), Literal("Other title", lang="en")):
        data.add((EX.dataset, iri("dct:title"), value))
    data.add((EX.dataset, iri("dct:issued"), Literal("2026-01-02T03:04:05", datatype=XSD.dateTime)))
    check(data, reference)
    data.add((EX.dataset, iri("dct:title"), EX.not_literal))
    check(data, reference, [(SH.NodeKindConstraintComponent, iri("dct:title"))])
    data.remove((EX.dataset, iri("dct:title"), EX.not_literal))
    data.set((EX.dataset, iri("dct:issued"), Literal("not a datetime")))
    check(data, reference, [(SH.DatatypeConstraintComponent, iri("dct:issued"))])


def test_existing_vocabulary_policy_behavior(graphs):
    reference, _ = graphs
    data = minimal_catalog()
    add_dataset(data)
    # The current registry modes are preserved: no new enforcement of TSV lists.
    data.add((EX.dataset, iri("edam:has_topic"), EX.not_in_tsv))
    data.add((EX.dataset, iri("schema:measurementTechnique"), EX.not_in_tsv))
    data.add((EX.dataset, iri("hri:anatomicalLocationCovered"), URIRef("http://snomed.info/id/39607008")))
    check(data, reference)
    data.set((EX.dataset, iri("dct:accessRights"), EX.bad_access))
    check(data, reference, [(SH.InConstraintComponent, iri("dct:accessRights"))])
    data.set((EX.dataset, iri("dct:accessRights"), PUBLIC))
    data.set((EX.dataset, iri("hri:anatomicalLocationCovered"), EX.bad_concept))
    check(data, reference, [(SH.PatternConstraintComponent, iri("hri:anatomicalLocationCovered"))])
    data.remove((EX.dataset, iri("hri:anatomicalLocationCovered"), None))
    data.add((EX.dataset, iri("hri:healthConditionOfInterest"), URIRef("http://snomed.info/id/22298006")))
    check(data, reference)
    data.set((EX.dataset, iri("hri:healthConditionOfInterest"), EX.bad_concept))
    check(data, reference, [(SH.PatternConstraintComponent, iri("hri:healthConditionOfInterest"))])
    data.remove((EX.dataset, iri("hri:healthConditionOfInterest"), None))
    # Preserve the existing nine-value registry decision; do not silently
    # reconcile the four/nine status discrepancy during this pipeline work.
    for p, o in ((RDF.type, iri("dcat:Distribution")), (iri("dcat:accessURL"), EX.download),
                 (iri("dct:license"), EX.license)):
        data.add((EX.distribution, p, o))
    statuses = REGISTRY["Distribution"]["adms:status"]["values"]
    assert len(statuses) == 9
    for status in statuses:
        data.set((EX.distribution, iri("adms:status"), URIRef(status)))
        check(data, reference)
    data.set((EX.distribution, iri("adms:status"), EX.unlisted))
    check(data, reference, [(SH.InConstraintComponent, iri("adms:status"))])


def test_independent_regeneration_and_determinism(tmp_path):
    source = tmp_path / "source"
    for rel in (Path("schema"), Path("vocabularies"), Path("Formalisation(shacl)/Core/ValueLists")):
        shutil.copytree(ROOT / rel, source / rel)
    (source / VOCABULARY_CONTRACT).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / VOCABULARY_CONTRACT, source / VOCABULARY_CONTRACT)
    assert not (source / "profiles").exists() and not (source / "dist").exists()

    def run(output, seed):
        result = subprocess.run(
            [sys.executable, "-m", "scripts.linkml_migration.generate_reference_shacl",
             "--root", str(source), "--output-dir", str(output)],
            cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": str(seed)},
            capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return snapshot(output)

    expected = snapshot(REFERENCE)
    assert run(tmp_path / "no-profile", 0) == expected
    # Change an FDP-only lexical constraint; generated FDP/model exports must not be read.
    (source / "profiles").mkdir()
    profile = yaml.safe_load((ROOT / "profiles/fdp.yaml").read_text())
    profile["properties"]["Agent"]["foaf:mbox"]["sh:pattern"] = "^mailto:"
    (source / "profiles/fdp.yaml").write_text(yaml.safe_dump(profile))
    (source / "dist/linkml").mkdir(parents=True)
    for filename in ("derived-fdp.yaml", "consolidated-reference.yaml"):
        (source / "dist/linkml" / filename).write_text("deliberately invalid [")
    assert run(tmp_path / "changed-profile", 321) == expected
    # Drift in a committed artifact is detected by byte-for-byte regeneration.
    output = tmp_path / "changed-profile"
    (output / COMBINED).write_text("# edited manually\n")
    assert snapshot(output) != expected
    with pytest.raises(ValueError, match="absent or empty"):
        generate_reference(source, output)


def test_unified_preview_manifest_and_reference_only_sync(tmp_path):
    """The integrated Reference preview and synchronization never need FDP inputs."""
    import hashlib
    import json
    from scripts.linkml_migration.generate_reference_shacl import MANIFEST
    from scripts.linkml_migration.sync_artifacts import manifest_drift

    source = tmp_path / "source"
    for rel in (Path("schema"), Path("vocabularies"), Path("Formalisation(shacl)/Core/ValueLists")):
        shutil.copytree(ROOT / rel, source / rel)
    (source / VOCABULARY_CONTRACT).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / VOCABULARY_CONTRACT, source / VOCABULARY_CONTRACT)
    shutil.copyfile(ROOT / ".linkmllint.yaml", source / ".linkmllint.yaml")

    def cli(module, *args, seed=0):
        return subprocess.run([sys.executable, "-m", "scripts.linkml_migration." + module,
                               "--root", str(source), *map(str, args)], cwd=ROOT,
                              env={**os.environ, "PYTHONHASHSEED": str(seed),
                                   "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]},
                              capture_output=True, text=True, check=False)

    preview = tmp_path / "preview"
    result = cli("regenerate", "--select", "reference-shacl", "--preview", "--output-dir", preview)
    assert result.returncode == 0, result.stdout + result.stderr
    expected_shapes = snapshot(REFERENCE)
    assert snapshot(preview / DESTINATION) == expected_shapes
    manifest_rel = Path("dist/linkml") / MANIFEST
    files = snapshot(preview)
    assert set(files) == {DESTINATION / p for p in expected_shapes} | {manifest_rel}
    assert not (source / "profiles").exists() and not (source / "dist").exists()

    manifest = json.loads(files[manifest_rel])
    expected_sources = {p.relative_to(source).as_posix() for p in (source / "schema").glob("*.yaml")} | {
        "vocabularies/vocabularies.yaml", "Formalisation(shacl)/Core/ValueLists/edam-has-topic.tsv",
        "Formalisation(shacl)/Core/ValueLists/schema-measurement-technique.tsv"}
    assert {r["path"] for r in manifest["authoritative_sources"]} == expected_sources
    for record in manifest["authoritative_sources"]:
        data = (source / record["path"]).read_bytes()
        assert record["sha256"] == hashlib.sha256(data).hexdigest() and record["size_bytes"] == len(data)
    artifact_records = manifest["generated_artifacts"]
    assert {k: len(v) for k, v in artifact_records.items()} == {"pieces": 19, "validation": 1}
    for record in (r for group in artifact_records.values() for r in group):
        target = preview / DESTINATION / Path(record["path"]).relative_to("Reference")
        assert record["sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()
        assert record["size_bytes"] == target.stat().st_size
        assert record["triple_count"] == len(parse(target))
        assert record["meta_shacl_conforms"] is True
    assert not manifest_drift(files[manifest_rel], (ROOT / manifest_rel).read_bytes())

    # Invalid FDP profile and derived export must not even be opened.
    (source / "profiles").mkdir()
    (source / "profiles/fdp.yaml").write_text("invalid: [")
    (source / "dist/linkml").mkdir(parents=True)
    (source / "dist/linkml/derived-fdp.yaml").write_text("invalid: [")
    repeat = tmp_path / "repeat"
    result = cli("regenerate", "--select", "reference-shacl", "--preview", "--output-dir", repeat, seed=321)
    assert result.returncode == 0, result.stdout + result.stderr
    assert snapshot(repeat) == files

    # Install only the Reference publications, then demonstrate all drift kinds.
    for rel, data in files.items():
        dest = source / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    changed = DESTINATION / COMBINED
    (source / changed).write_bytes(b"# manually edited\n")
    missing = DESTINATION / PIECES_DIR / "hriref-dataset.ttl"
    (source / missing).unlink()
    stale = source / DESTINATION / PIECES_DIR / "unexpected.ttl"
    stale.write_text("# stale")
    (source / manifest_rel).write_text("{}")
    result = cli("sync_artifacts", "--check", "--reference-only")
    assert result.returncode == 1, result.stdout + result.stderr
    for message in (f"byte drift: {changed}", f"missing: {missing}",
                    f"unexpected Turtle file: {stale.relative_to(source)}", f"{manifest_rel}: manifest fields differ"):
        assert message in result.stderr
    result = cli("sync_artifacts", "--write", "--reference-only")
    assert result.returncode == 1 and "Artifact sync blocked" in result.stderr
    assert (source / changed).read_bytes() == b"# manually edited\n"
    stale.unlink()
    result = cli("sync_artifacts", "--write", "--reference-only")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "21/21 artifacts byte-for-byte" in result.stdout
    assert all((source / rel).read_bytes() == content for rel, content in files.items())
    assert (source / "dist/linkml/derived-fdp.yaml").read_text() == "invalid: ["
