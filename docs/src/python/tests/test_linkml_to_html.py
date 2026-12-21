"""Reference-only generation, frozen presentation parity and read-only drift checks."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from linkml_runtime.utils.schemaview import SchemaView
import pytest
import yaml


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "src/python/LinkML_To_Html.py"
SPEC = importlib.util.spec_from_file_location("reference_generator", SCRIPT)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


def run(*args, cwd=ROOT, seed=0):
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *map(str, args)],
        cwd=cwd, env={**os.environ, "PYTHONHASHSEED": str(seed)},
        capture_output=True, text=True, check=False,
    )


def fragments(path):
    return {p.name: p.read_bytes() for p in path.glob("*.html")}


def test_deterministic_regeneration_and_committed_parity(tmp_path):
    reference = fragments(ROOT / "src/property")
    assert len(reference) == 18
    for seed in (0, 321):
        output = tmp_path / str(seed)
        result = run("--output-dir", output, cwd=tmp_path, seed=seed)
        assert result.returncode == 0, result.stderr
        assert fragments(output) == reference
        assert run("--output-dir", output, "--check", cwd=tmp_path).returncode == 0
    assert "properties-resource.html" not in reference
    assert run("--check", cwd=tmp_path).returncode == 0
    assert sum(data.count(b"<tr>") for data in reference.values()) == 165


def test_one_byte_drift_is_detected_without_rewriting(tmp_path):
    original = fragments(ROOT / "src/property")
    for name, data in original.items():
        (tmp_path / name).write_bytes(data)
    path = tmp_path / "properties-catalogue.html"
    changed = original[path.name][:-1] + bytes([original[path.name][-1] ^ 1])
    path.write_bytes(changed)
    before = fragments(tmp_path)
    result = run("--output-dir", tmp_path, "--check")
    assert result.returncode != 0
    assert "Property-table drift: properties-catalogue.html" in result.stderr
    assert fragments(tmp_path) == before


@pytest.mark.parametrize("class_name,slot_name,filename,curie,cardinality,requirement", [
    ("Catalog", "dcat_dataset", "properties-catalogue.html", "dcat:dataset", "1..n", "Mandatory"),
    ("Distribution", "dct_title", "properties-distribution.html", "dct:title", "0..n", "Recommended"),
])
def test_reference_semantics_and_html(class_name, slot_name, filename, curie, cardinality, requirement):
    view = SchemaView(str(generator.SCHEMA))
    slot = view.induced_slot(slot_name, class_name)
    assert generator.annotation(slot, "requirement_level") == requirement
    assert bool(slot.required) == (requirement == "Mandatory")
    assert bool(slot.recommended) == (requirement == "Recommended")
    assert generator.reference_cardinality(slot) == cardinality
    rendered = generator.render_tables(generator.SCHEMA, generator.VOCABULARIES, generator.LINKS)
    rows = re.findall(r"<tr>\s*(.*?)\s*</tr>", rendered[filename].decode(), flags=re.S)
    matches = [re.findall(r"<td>(.*?)</td>", row, flags=re.S)
               for row in rows if f"<td>{curie}</td>" in row]
    assert len(matches) == 1
    assert matches[0][2] == curie and matches[0][4] == cardinality


@pytest.mark.parametrize("name", ["derived-fdp.yaml", "renamed-profile.yaml"])
def test_non_reference_schema_rejected_before_output(tmp_path, name):
    profile = tmp_path / name
    profile.write_text("name: fdp\nid: https://example.org/fdp\nclasses: {}\n")
    output = tmp_path / "output"
    result = run("--schema", profile, "--output-dir", output)
    assert result.returncode != 0
    assert "Reference" in result.stderr
    assert not output.exists()


@pytest.mark.parametrize("mutation", ["cardinality", "range"])
def test_semantic_guard_even_with_updated_fixture_checksum(tmp_path, mutation):
    # A fixture with a newly computed checksum must still fail if a resolved
    # slot has an FDP override instead of the annotated Reference semantics.
    schema = yaml.safe_load(generator.SCHEMA.read_text())
    slot = schema["classes"]["Catalog"]["attributes"]["dcat_dataset"]
    if mutation == "cardinality":
        slot.update(required=False, recommended=True)
        slot.pop("minimum_cardinality", None)
    else:
        slot["range"] = "uri"
    path = tmp_path / "consolidated-reference.yaml"
    path.write_text(yaml.safe_dump(schema, sort_keys=False), encoding="utf-8")
    source = json.loads(generator.SOURCE.read_text())
    record = next(r for r in source["generated_artifacts"]["linkml"] if r["path"] == f"linkml/{path.name}")
    record.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), size_bytes=path.stat().st_size)
    pin = tmp_path / "SOURCE.json"
    pin.write_text(json.dumps(source), encoding="utf-8")
    with pytest.raises(ValueError, match=f"non-Reference {mutation}"):
        generator.render_tables(path, generator.VOCABULARIES, generator.LINKS, pin)


def test_local_release_provenance():
    provenance = generator.verify_inputs(generator.SCHEMA, generator.VOCABULARIES,
                                         generator.SOURCE, generator.MODEL_ROOT)
    assert provenance["model_version"] == "2.1.0"


@pytest.mark.parametrize("kind", ["reference", "vocabulary", "manifest"])
def test_tampered_build_rejected_before_output(tmp_path, kind):
    paths = dict(schema=generator.SCHEMA, vocabularies=generator.VOCABULARIES, manifest=generator.SOURCE)
    key = {"reference": "schema", "vocabulary": "vocabularies", "manifest": "manifest"}[kind]
    path = tmp_path / paths[key].name
    path.write_bytes(paths[key].read_bytes() + (b"tamper" if kind == "manifest" else b"\n"))
    paths[key] = path
    output = tmp_path / "output"
    result = run("--schema", paths["schema"], "--vocabularies", paths["vocabularies"],
                 "--manifest", paths["manifest"], "--output-dir", output)
    assert result.returncode != 0
    assert not output.exists()


def test_actual_derived_fdp_rejected(tmp_path):
    result = run("--schema", generator.SCHEMA.with_name("derived-fdp.yaml"),
                 "--output-dir", tmp_path / "output")
    assert result.returncode != 0
    assert not (tmp_path / "output").exists()
