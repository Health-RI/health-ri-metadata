"""Consolidated site and immutable source archive checks."""
import hashlib
import json
from pathlib import Path
import sys
import shutil

import pytest

ROOT = Path(__file__).resolve().parents[4]
DOCS = ROOT / "docs"
sys.path.insert(0, str(DOCS / "src/python"))
from build_documentation import build, verify_site, verify_includes


def test_imported_history_exact():
    provenance = json.loads((DOCS / "IMPORT.json").read_bytes())
    for name, digest in provenance["historical_release_files"].items():
        assert hashlib.sha256((DOCS / name).read_bytes()).hexdigest() == digest


def test_complete_site_preview(tmp_path):
    output = tmp_path / "site"
    tables = build(ROOT, output)
    assert len(tables) == 18
    assert sum(v.count(b"<tr>") for v in tables.values()) == 165
    assert (output / "index.html").is_file()
    assert len(list((output / "src/images/diagrams").rglob("*.svg"))) == 42
    for v in ("v2.0.3", "v2.1.0"):
        source = DOCS / "releases" / v
        assert {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()} == {
            p.relative_to(output / "releases" / v): p.read_bytes()
            for p in (output / "releases" / v).rglob("*") if p.is_file()}
    assert not (output / "src/python").exists()
    assert not (output / "src/linkml").exists()


@pytest.mark.parametrize("href", ["missing.html", "#missing"])
def test_verify_site_rejects_broken_local_links(tmp_path, href):
    (tmp_path / "index.html").write_text(f'<a href="{href}">link</a>')
    with pytest.raises(ValueError, match="broken local link|missing local anchor"):
        verify_site(tmp_path)

@pytest.mark.parametrize("removed", ["src/property/properties-catalogue.html", "src/class/class-catalog.md"])
def test_missing_include_rejected(tmp_path, removed):
    copy = tmp_path / "docs"
    shutil.copytree(DOCS, copy)
    chapter = copy / "src/chapter/6-classes-main.md"
    chapter.write_text(chapter.read_text().replace(f"path: {removed}", ""))
    tables = {p.name for p in (copy / "src/property").glob("*.html")}
    with pytest.raises(ValueError, match="Missing or duplicate"):
        verify_includes(copy, tables)
