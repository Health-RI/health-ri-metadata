"""Offline Reference diagram import, provenance, coverage and drift guards."""
from pathlib import Path
import json
import shutil
import sys

import pytest

DOCS = Path(__file__).resolve().parents[3]
ROOT = DOCS.parent
sys.path.insert(0, str(DOCS / "src/python"))
import sync_diagrams as diagrams


@pytest.fixture
def staged(tmp_path):
    root = tmp_path / "metadata"
    for name in ("schema", "profiles", "vocabularies", "dist/linkml", "dist/diagrams",
                 "Formalisation(shacl)/Core/ValueLists", "docs/src/class", "docs/src/chapter"):
        shutil.copytree(ROOT / name, root / name)
    shutil.copyfile(ROOT / ".linkmllint.yaml", root / ".linkmllint.yaml")
    return root


def bundle(root):
    return root / diagrams.BUNDLE


def test_all_diagram_links_and_manifest():
    assert diagrams.check(ROOT) == len(diagrams.expected_paths(diagrams.reference(ROOT)[2]))


def test_projection_matches_exact_bytes(staged, tmp_path):
    original = bundle(staged)
    target = tmp_path / "site"
    result = diagrams.project(staged, target)
    expected = {p.relative_to(original): p.read_bytes() for p in original.rglob("*")
                if p.suffix == ".svg" or p.name == "manifest.json"}
    assert expected == {p.relative_to(result): p.read_bytes() for p in result.rglob("*") if p.is_file()}
    assert len(expected) == 43
    assert diagrams.check(staged) == 42


@pytest.mark.parametrize("change", ["missing", "extra", "modified", "manifest", "source", "reference",
                                    "link", "wrong-version", "inline", "target"])
def test_negative_guards(staged, change):
    directory = bundle(staged)
    svg = directory / "plantuml/overview.svg"
    intro = staged / "docs" / diagrams.INTRO
    if change == "missing":
        svg.unlink()
    elif change == "extra":
        (directory / "unexpected.svg").write_text("<svg/>")
    elif change == "modified":
        svg.write_bytes(svg.read_bytes() + b"\n")
    elif change == "manifest":
        p = directory / "manifest.json"
        record = json.loads(p.read_text())
        record["generated_artifacts"][0]["sha256"] = "0" * 64
        p.write_text(json.dumps(record))
    elif change == "source":
        p = staged / "vocabularies/vocabularies.yaml"
        p.write_bytes(p.read_bytes() + b"\n")
    elif change == "reference":
        p = staged / diagrams.REFERENCE
        p.write_bytes(p.read_bytes() + b"\n")
    elif change == "link":
        intro.write_text(intro.read_text().replace("plantuml/overview.svg", "plantuml/no.svg"))
    elif change == "wrong-version":
        intro.write_text(intro.read_text().replace("/v2.1.0/plantuml/overview", "/v0.0.0/plantuml/overview"))
    elif change == "inline":
        intro.write_text(intro.read_text()+'\n<img src="src/images/HRI_metadata_V2.1.png">')
    elif change == "target":
        intro.write_text(intro.read_text().replace('target="_blank"', 'target="_self"', 1))
    with pytest.raises(ValueError):
        diagrams.check(staged)


def test_failed_projection_leaves_destination_untouched(staged, tmp_path):
    p = bundle(staged) / "manifest.json"
    manifest = json.loads(p.read_text())
    manifest["reference"]["sha256"] = "0" * 64
    p.write_text(json.dumps(manifest))
    output = tmp_path / "site"
    with pytest.raises(ValueError, match="Reference checksum"):
        diagrams.project(staged, output)
    assert not output.exists()


def test_wrong_release_version_rejected():
    with pytest.raises(ValueError, match="version mismatch"):
        diagrams.check(ROOT, expected_version="0.0.0")
