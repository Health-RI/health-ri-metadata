"""Full-model independent audit, CLI contract and isolated negative controls."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.linkml_migration.audit_completeness import audit_completeness
from scripts.linkml_migration.compose_profile import compose
SCRIPTS = ROOT / "scripts/linkml_migration"
CONTRACTS = ROOT / "Documents/linkml-migration/schemas"
PROFILE = Path("profiles/fdp.yaml")
VOCAB = Path("vocabularies/vocabularies.yaml")
LISTS = Path("Formalisation(shacl)/Core/ValueLists")
LINKML = Path(sys.executable).with_name("linkml")
SSOT = [*sorted(p.relative_to(ROOT) for p in (ROOT / "schema").glob("*.yaml")),
        PROFILE, VOCAB, Path(".linkmllint.yaml")]
EXPORTS = ("consolidated-reference.yaml", "derived-fdp.yaml")


def run(args, *, env=None):
    return subprocess.run([str(a) for a in args], cwd=ROOT, env=env,
                          capture_output=True, text=True, check=False)


def dump(path, obj):
    path.write_text(yaml.safe_dump(obj, sort_keys=False, allow_unicode=True), encoding="utf-8")


@pytest.fixture(scope="session")
def composed(tmp_path_factory):
    output = tmp_path_factory.mktemp("phase3-composed")
    result = audit_completeness(ROOT, output)
    return output, result


def test_independent_completeness(composed):
    _, result = composed
    assert result["discrepancies"] == 0, json.dumps(result, indent=2)
    assert set(result["categories"]) == {
        "prefixes_architecture", "class_registry", "reference_pairs",
        "fdp_realization", "vocabularies", "packaging", "intentional_omissions",
    }
    assert all(not c["discrepancies"] and c["counts"] for c in result["categories"].values())


@pytest.mark.parametrize("filename", ["health-ri-core.yaml", *EXPORTS])
@pytest.mark.parametrize("operation", ["validate", "lint"])
def test_schema_cli(composed, filename, operation):
    path = ROOT / "schema" / filename if filename == "health-ri-core.yaml" else composed[0] / filename
    args = [LINKML, operation]
    if operation == "lint":
        args += ["--config", ROOT / ".linkmllint.yaml", "--format", "json"]
    result = run([*args, path])
    assert result.returncode == 0, result.stdout + result.stderr
    if operation == "lint":
        assert json.loads(result.stdout) == [], result.stdout
    else:
        assert "No issues found" in result.stdout + result.stderr


def test_full_regeneration_determinism(tmp_path):
    assert len(SSOT) == 8
    for seed in ("0", "321"):
        output = tmp_path / seed
        result = run([sys.executable, SCRIPTS / "convert_v210_to_linkml.py",
                      "--root", ROOT, "--output-dir", output],
                     env={**os.environ, "PYTHONHASHSEED": seed})
        assert result.returncode == 0, result.stdout + result.stderr
        assert {p.relative_to(output) for p in output.rglob("*") if p.is_file()} == set(SSOT)
        for rel in SSOT:
            assert (output / rel).read_bytes() == (ROOT / rel).read_bytes(), (seed, rel)


@pytest.fixture
def isolated(tmp_path):
    root, schemas, out = tmp_path / "input", tmp_path / "contracts", tmp_path / "output"
    for rel in map(Path, ("schema", "profiles", "vocabularies", str(LISTS))):
        shutil.copytree(ROOT / rel, root / rel)
    shutil.copytree(CONTRACTS, schemas)
    return root, schemas, out


TSV_KEYS = ("edam:has_topic", "schema:measurementTechnique")


def corrupt_tsv(root, schemas, vocab, key, kind):
    record = vocab["entries"]["Dataset"][key]["tsv"]
    path = root / record["path"]
    data = path.read_bytes()
    if kind == "byte":
        path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
        return
    if kind == "header":
        data = data.replace(b"iri\t", b"URI\t", 1)
    elif kind == "sha256":
        data = bytes([data[0] ^ 1]) + data[1:]
    else:
        data = b"\n".join(data.split(b"\n")[:-2]) + b"\n"
    path.write_bytes(data)
    # The published JSON contract also freezes both digests. Update only those
    # constants in a disposable copy to isolate the deeper TSV structure guard.
    old = deepcopy(record)
    record["git_blob_sha"] = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if kind != "sha256":
        record["sha256"] = hashlib.sha256(data).hexdigest()
    contract_path = schemas / "vocabularies.schema.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))

    def replace_frozen_digest_constants(obj):
        if isinstance(obj, dict):
            if obj.get("const") == old:
                obj["const"] = deepcopy(record)
            for value in obj.values():
                replace_frozen_digest_constants(value)
        elif isinstance(obj, list):
            for value in obj:
                replace_frozen_digest_constants(value)

    replace_frozen_digest_constants(contract)
    contract_path.write_text(json.dumps(contract), encoding="utf-8")


INVALID = [
    ("r03-null", "sh:nodeKind|R03"),
    ("r03-iri", "R03"),
    ("nested-kind", "sh:nodeKind|Only R03"),
    ("nested-kind-swap", "R03"),
    ("nested-kind-count-preserved", "Only R03"),
    ("r02", "vocabularies.schema.json|mode counts"),
    ("instruction-drop", "instruction rows"),
    ("instruction-duplicate", "instruction rows"),
    ("unique-lang", "sh:uniqueLang"),
    ("default-value", "sh:defaultValue"),
    ("bundle-piece", "unknown bundle piece|fdp-profile.schema.json"),
    ("resource-omitted", "fdp-profile.schema.json|19 classes"),
    *[(f"tsv-{index}-{kind}", message) for index in range(2)
      for kind, message in (("byte", "Git blob SHA mismatch"),
                            ("sha256", "SHA-256 mismatch"),
                            ("header", "TSV header mismatch"),
                            ("rows", "TSV row/column mismatch"))],
]


@pytest.mark.parametrize(("invalid", "message"), INVALID, ids=[name for name, _ in INVALID])
def test_full_scope_rejects_without_output(isolated, invalid, message):
    root, schemas, output = isolated
    profile = yaml.safe_load((root / PROFILE).read_text(encoding="utf-8"))
    vocab = yaml.safe_load((root / VOCAB).read_text(encoding="utf-8"))
    props = profile["properties"]
    if invalid == "r03-null":
        props["Dataset"]["prov:wasGeneratedBy"]["sh:nodeKind"] = None
    elif invalid == "r03-iri":
        props["Dataset"]["prov:wasGeneratedBy"]["sh:nodeKind"] = "sh:IRI"
    elif invalid in ("nested-kind", "nested-kind-swap", "nested-kind-count-preserved"):
        props["Dataset"]["dcat:contactPoint"]["sh:nodeKind"] = "sh:BlankNodeOrIRI"
        if invalid == "nested-kind-swap":
            props["Dataset"]["prov:wasGeneratedBy"]["sh:nodeKind"] = None
        elif invalid == "nested-kind-count-preserved":
            props["Dataset"]["dcat:theme"]["sh:nodeKind"] = None
    elif invalid == "r02":
        entry = vocab["entries"]["DataService"]["dct:accessRights"]
        enum = vocab["entries"]["Dataset"]["dct:accessRights"]
        entry.update(mode="enforced_sh_in", values=enum["values"], editor_override="dash:EnumSelectEditor")
        props["DataService"]["dct:accessRights"]["dash:editor"] = "dash:EnumSelectEditor"
    elif invalid.startswith("tsv-"):
        _, index, kind = invalid.split("-")
        corrupt_tsv(root, schemas, vocab, TSV_KEYS[int(index)], kind)
    elif invalid.startswith("instruction-"):
        rows = next(e["instructions"] for pairs in vocab["entries"].values() for e in pairs.values()
                    if e["instructions"])
        if invalid.endswith("drop"):
            rows.pop()
        else:
            rows.append(deepcopy(rows[0]))
    elif invalid == "unique-lang":
        del props["Dataset"]["dct:title"]["sh:uniqueLang"]
    elif invalid == "default-value":
        del props["Dataset"]["dcat:theme"]["sh:defaultValue"]
    elif invalid == "bundle-piece":
        profile["packaging"]["bundles"]["Catalog"]["pieces"].append("hrishapes-unknown.ttl")
    elif invalid == "resource-omitted":
        del profile["classes"]["Resource"]
        del props["Resource"]
    else:
        raise AssertionError(invalid)
    dump(root / PROFILE, profile)
    dump(root / VOCAB, vocab)
    with pytest.raises(ValueError, match=message):
        compose(root, PROFILE, VOCAB, schemas, output)
    assert not output.exists() or not any(p.is_file() for p in output.rglob("*"))


AGENT = {"dct_identifier": ["agent-1"], "foaf_homepage": "https://example.org",
         "foaf_mbox": "mailto:agent@example.org", "foaf_name": ["Agent"]}
KIND = {"vcard_has_email": "mailto:help@example.org"}
CATALOG = {"dcat_contact_point": KIND, "dct_description": ["Catalogue description"],
           "dct_publisher": AGENT, "dct_title": ["Catalogue"]}
DISTRIBUTION = {"dcat_access_url": "https://example.org/download", "dct_license": "https://example.org/licence"}
TABLEGROUP = {"dct_title": ["Table group"], "csvw_table": [
    {"dct_title": ["Table"], "csvw_column": [
        {"dct_description": ["Column description"], "csvw_name": "col",
         "csvw_title": ["Column"], "csvw_datatype": "string"}]}]}
DATASET = {"dct_access_rights": "http://publications.europa.eu/resource/authority/access-right/PUBLIC",
           "dcatap_applicable_legislation": ["http://data.europa.eu/eli/reg/2025/327/oj"],
           "dcat_contact_point": KIND, "dct_creator": [AGENT], "dct_description": ["Dataset description"],
           "dct_identifier": "dataset-1", "dcat_keyword": ["health"], "dct_publisher": AGENT,
           "dcat_theme": ["http://publications.europa.eu/resource/authority/data-theme/HEAL"],
           "dct_title": ["Dataset"], "prov_was_generated_by": [{"dct_type": ["https://example.org/activity-type"]}]}


@pytest.mark.parametrize(("cls", "data", "schema", "expected_missing"), [
    ("Catalog", CATALOG, EXPORTS[0], "dcat_dataset"),
    ("Catalog", CATALOG, EXPORTS[1], None),
    ("Distribution", DISTRIBUTION, EXPORTS[0], None),
    ("Distribution", DISTRIBUTION, EXPORTS[1], "dct_title"),
    ("TableGroup", TABLEGROUP, EXPORTS[0], None),
    ("Dataset", DATASET, EXPORTS[0], None),
], ids=["catalog-reference", "catalog-fdp", "distribution-reference",
        "distribution-fdp", "tablegroup-reference", "dataset-activity-reference"])
def test_full_model_instances(composed, tmp_path, cls, data, schema, expected_missing):
    instance = tmp_path / "instance.yaml"
    dump(instance, data)
    result = run([LINKML, "validate", "-s", composed[0] / schema, "--target-class", cls, instance])
    output = result.stdout + result.stderr
    if expected_missing:
        assert result.returncode != 0, output
        assert expected_missing in output, output
    else:
        assert result.returncode == 0, output
        assert "No issues found" in output
