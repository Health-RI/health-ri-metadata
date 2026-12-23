"""Permanent LinkML validation, artifact synchronization and isolated negative controls."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.linkml_migration.compose_profile import compose
from scripts.linkml_migration.package_artifacts import package
from scripts.linkml_migration.sync_artifacts import artifact_paths, manifest_drift
from rdflib import Graph
SCRIPTS = ROOT / "scripts/linkml_migration"
CONTRACTS = ROOT / "Documents/linkml-migration/schemas"
PROFILE = Path("profiles/fdp.yaml")
VOCAB = Path("vocabularies/vocabularies.yaml")
LISTS = Path("Formalisation(shacl)/Core/ValueLists")
LINKML = Path(sys.executable).with_name("linkml")
DIST = ROOT / "dist/linkml"
CORE = ROOT / "Formalisation(shacl)/Core"
EXPORTS = ("consolidated-reference.yaml", "derived-fdp.yaml")


def run(args, *, env=None, cwd=ROOT):
    return subprocess.run([str(a) for a in args], cwd=cwd, env=env,
                          capture_output=True, text=True, check=False)


def dump(path, obj):
    path.write_text(yaml.safe_dump(obj, sort_keys=False, allow_unicode=True), encoding="utf-8")


@pytest.mark.parametrize("filename", ["health-ri-core.yaml", *EXPORTS])
@pytest.mark.parametrize("operation", ["validate", "lint"])
def test_schema_cli(filename, operation):
    path = ROOT / "schema" / filename if filename == "health-ri-core.yaml" else DIST / filename
    args = [LINKML, operation]
    if operation == "lint":
        args += ["--config", ROOT / ".linkmllint.yaml", "--format", "json"]
    result = run([*args, path])
    assert result.returncode == 0, result.stdout + result.stderr
    if operation == "lint":
        assert json.loads(result.stdout) == [], result.stdout
    else:
        assert "No issues found" in result.stdout + result.stderr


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
def test_full_model_instances(tmp_path, cls, data, schema, expected_missing):
    instance = tmp_path / "instance.yaml"
    dump(instance, data)
    result = run([LINKML, "validate", "-s", DIST / schema, "--target-class", cls, instance])
    output = result.stdout + result.stderr
    if expected_missing:
        assert result.returncode != 0, output
        assert expected_missing in output, output
    else:
        assert result.returncode == 0, output
        assert "No issues found" in output


@pytest.fixture(scope="session")
def builds(tmp_path_factory):
    workspace = tmp_path_factory.mktemp("ssot-builds")
    for seed in ("0", "321"):
        output = workspace / seed
        result = run([sys.executable, SCRIPTS / "package_artifacts.py", "--root", ROOT,
                      "--output-dir", output], env={**os.environ, "PYTHONHASHSEED": seed}, cwd=workspace)
        assert result.returncode == 0, result.stdout + result.stderr
    return workspace / "0", workspace / "321"


def test_artifact_sync_cli():
    result = run([sys.executable, SCRIPTS / "sync_artifacts.py", "--root", ROOT, "--check"])
    assert result.returncode == 0, result.stdout + result.stderr


def test_cross_seed_determinism_and_manifest(builds):
    first, second = builds
    paths = artifact_paths(first)
    assert paths == artifact_paths(second)
    assert len(paths) == 32
    for name in paths:
        assert (first / name).read_bytes() == (second / name).read_bytes(), name
        if name != Path("release-manifest.json"):
            assert (first / name).read_bytes() == (ROOT / paths[name]).read_bytes(), name
    raw = (DIST / "release-manifest.json").read_bytes()
    assert not manifest_drift((first / "release-manifest.json").read_bytes(), raw)
    manifest = json.loads(raw)
    assert manifest["manifest_schema_version"] == "1.0.0"
    assert manifest["model_version"] == "2.1.0"
    assert manifest["baseline_anchor_commit"] == "a0643906a3f6f234d0fad6f39b44069b6edce91c"
    expected_sources = {p.relative_to(ROOT).as_posix() for p in (ROOT / "schema").glob("*.yaml")} | {
        "profiles/fdp.yaml", "vocabularies/vocabularies.yaml", ".linkmllint.yaml",
        str(LISTS / "edam-has-topic.tsv"), str(LISTS / "schema-measurement-technique.tsv")}
    sources = manifest["authoritative_sources"]
    assert len(sources) == 10 and {r["path"] for r in sources} == expected_sources
    groups = manifest["generated_artifacts"]
    assert {k: len(v) for k, v in groups.items()} == {
        "linkml": 2, "pieces": 19, "fdp_bundles": 7, "validation": 1, "config": 1, "excel": 1}
    records = [r for group in groups.values() for r in group]
    assert len(records) == 31
    assert {Path(r["path"]) for r in records} == set(paths) - {Path("release-manifest.json")}
    for record, path in [(r, ROOT / r["path"]) for r in sources] + [
            (r, ROOT / paths[Path(r["path"])]) for r in records]:
        data = path.read_bytes()
        assert record["size_bytes"] == len(data), path
        assert record["sha256"] == hashlib.sha256(data).hexdigest(), path
        if path.suffix == ".ttl":
            assert record["triple_count"] == len(Graph().parse(path, format="turtle")), path
            assert record["meta_shacl_conforms"] is True


def test_manifest_patch_safe():
    raw = (DIST / "release-manifest.json").read_bytes()
    changed = json.loads(raw)
    changed["toolchain"]["python"] = "3.12.999"
    differing = json.dumps(changed).encode()
    assert not manifest_drift(raw, differing)
    assert manifest_drift(raw, differing, strict=True)
    changed["toolchain"]["python"] = ""
    assert manifest_drift(raw, json.dumps(changed).encode())
    changed = json.loads(raw)
    changed["generated_artifacts"]["pieces"][0]["sha256"] = "incorrect"
    assert manifest_drift(raw, json.dumps(changed).encode())
    changed = json.loads(raw)
    changed["generated_artifacts"]["pieces"][0]["meta_shacl_conforms"] = 1
    assert manifest_drift(raw, json.dumps(changed).encode()) == [
        "manifest field differs: generated_artifacts"]


def test_package_nonempty_output(tmp_path):
    output = tmp_path / "output"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_bytes(b"untouched")
    with pytest.raises(ValueError, match="absent or empty"):
        package(ROOT, output)
    assert list(output.iterdir()) == [sentinel]
    assert sentinel.read_bytes() == b"untouched"


def test_package_rejects_inline_poc(tmp_path):
    root, output = tmp_path / "poc-input", tmp_path / "output"
    # Valid minimal scope:poc config: one registered Resource, zero properties,
    # no vocabulary records; the full-model gate must reject it before output.
    profile = yaml.safe_load((ROOT / PROFILE).read_text())
    profile["scope"] = "poc"
    del profile["packaging"]
    profile["classes"] = {"Resource": profile["classes"]["Resource"]}
    profile["properties"] = {"Resource": {}}
    vocab = {"schema_version": "1.0.0", "baseline_commit":
             "a0643906a3f6f234d0fad6f39b44069b6edce91c", "scope": "poc", "entries": {}}
    for path, data in ((PROFILE, profile), (VOCAB, vocab)):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        dump(root / path, data)
    with pytest.raises(ValueError, match="requires scope: full"):
        package(root, output, CONTRACTS)
    assert not output.exists() or not any(p.is_file() for p in output.rglob("*"))

@pytest.mark.parametrize("script", ["compose_profile", "generate_shacl", "package_artifacts", "sync_artifacts", "generate_excel"])
def test_pipeline_cli_help(tmp_path, script):
    result = run([sys.executable, SCRIPTS / f"{script}.py", "--help"], cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--root" in result.stdout and "--schema-dir" in result.stdout


@pytest.mark.parametrize("target", [PROFILE, VOCAB], ids=["profile", "vocabularies"])
def test_malformed_config_cli_without_output(isolated, tmp_path, target):
    root, schemas, output = isolated
    dump(root / target, {"invalid": True})
    result = run([sys.executable, SCRIPTS / "compose_profile.py", "--root", root,
                  "--schema-dir", schemas, "--output-dir", output], cwd=tmp_path)
    assert result.returncode == 1, result.stdout + result.stderr
    contract = "fdp-profile.schema.json" if target == PROFILE else "vocabularies.schema.json"
    assert contract in result.stderr
    assert not output.exists()


def test_compose_generate_from_external_directory(isolated, tmp_path):
    root, schemas, output = isolated
    # Default contract paths must resolve from --root, not from the caller's cwd.
    shutil.copytree(schemas, root / CONTRACTS.relative_to(ROOT))
    result = run([sys.executable, SCRIPTS / "compose_profile.py", "--root", root.name,
                  "--output-dir", output], cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    for name in EXPORTS:
        assert (output / name).read_bytes() == (DIST / name).read_bytes(), name

    # Remove the default contracts so a successful generation proves the explicit
    # root-relative override is used, not silently ignored.
    shutil.rmtree(root / CONTRACTS.relative_to(ROOT))
    shutil.copytree(schemas, root / "contracts")
    pieces = tmp_path / "pieces"
    result = run([sys.executable, SCRIPTS / "generate_shacl.py", "--root", root.name,
                  "--derived", output / "derived-fdp.yaml", "--schema-dir", "contracts",
                  "--output-dir", pieces], cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    expected = {p.name: p.read_bytes() for p in (CORE / "PiecesShape").glob("*.ttl")}
    assert len(expected) == 19
    assert {p.name: p.read_bytes() for p in pieces.glob("*.ttl")} == expected


@pytest.mark.parametrize(("flags", "message"), [
    ([], "required"),
    (["--write", "--check"], "not allowed"),
    (["--write", "--strict-manifest-bytes"], "requires --check"),
])
def test_sync_requires_valid_mode(tmp_path, flags, message):
    result = run([sys.executable, SCRIPTS / "sync_artifacts.py", "--root", tmp_path, *flags], cwd=tmp_path)
    assert result.returncode == 2, result.stdout + result.stderr
    assert message in result.stderr
    assert not list(tmp_path.iterdir())


def test_sync_explicit_contracts_and_byte_drift(isolated, tmp_path):
    root, schemas, _ = isolated
    # Construct a disposable complete input/output tree, with contracts at a
    # non-default location. Never modify the tracked artifacts during the test.
    shutil.copytree(schemas, root / "contracts")
    shutil.copy2(ROOT / ".linkmllint.yaml", root / ".linkmllint.yaml")
    shutil.copytree(ROOT / "dist", root / "dist")
    for directory in ("PiecesShape", "FairDataPointShape", "ValidationShape"):
        shutil.copytree(CORE / directory, root / CORE.relative_to(ROOT) / directory)
    shutil.copy2(CORE / "Properties.yaml", root / CORE.relative_to(ROOT) / "Properties.yaml")
    relative_target = CORE.relative_to(ROOT) / "PiecesShape/hrishapes-dataset.ttl"
    target = root / relative_target
    original = target.read_bytes()
    target.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    changed = target.read_bytes()
    excel_relative = Path("dist/excel/Health-RI_Reference.xlsx")
    excel = root / excel_relative
    excel_original = excel.read_bytes()
    excel_changed = excel_original[:-1] + bytes([excel_original[-1] ^ 1])
    excel.write_bytes(excel_changed)
    command = [sys.executable, SCRIPTS / "sync_artifacts.py", "--root", root.name]

    # A missing explicit schema directory must fail before touching any output.
    result = run([*command, "--write", "--schema-dir", "missing-contracts"], cwd=tmp_path)
    assert result.returncode == 1 and "missing-contracts" in result.stderr
    assert target.read_bytes() == changed

    # A relative override must find the real contracts and report the exact drift.
    result = run([*command, "--check", "--schema-dir", "contracts"], cwd=tmp_path)
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"byte drift: {relative_target}" in result.stderr
    assert f"byte drift: {excel_relative}" in result.stderr
    assert target.read_bytes() == changed
    assert excel.read_bytes() == excel_changed

    # Explicit absolute override must regenerate all files, including the manifest.
    result = run([*command, "--write", "--schema-dir", root / "contracts"], cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "53/53 artifacts byte-for-byte" in result.stdout
    assert target.read_bytes() == original
    assert excel.read_bytes() == excel_original
    assert (ROOT / relative_target).read_bytes() == original
    reference = Path("Formalisation(shacl)/Reference/ValidationShape/HRI-Reference-Datamodel-shapes.ttl")
    assert (root / reference).read_bytes() == (ROOT / reference).read_bytes()
