from itertools import combinations
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from scripts.linkml_migration.regenerate import PIPELINES, choose_changes, copy_publications, regenerate


PUBLICATIONS = {
    Path("Core/piece.ttl"): ("shacl", b"shacl"),
    Path("Reference/piece.ttl"): ("reference-shacl", b"reference-shacl"),
    Path("dist/excel/ref.xlsx"): ("excel", b"excel"),
    Path("dist/diagrams/full.svg"): ("uml", b"uml"),
    Path("docs/src/property/example.html"): ("html", b"html"),
    Path("dist/linkml/reference.yaml"): ("shared", b"reference"),
}
SELECTIONS = [set(c) for n in range(1, len(PIPELINES) + 1)
              for c in combinations(PIPELINES, n)]


@pytest.mark.parametrize("selected", SELECTIONS)
def test_all_local_preview_subsets(tmp_path, selected):
    result = choose_changes(tmp_path, PUBLICATIONS, selected, preview=True)
    assert result == {p: bytes_ for p, (kind, bytes_) in PUBLICATIONS.items()
                      if kind in selected}
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("selected", SELECTIONS)
def test_partial_write_rejects_stale_unselected(tmp_path, selected):
    if selected == set(PIPELINES):
        assert len(choose_changes(tmp_path, PUBLICATIONS, selected, preview=False)) == len(PUBLICATIONS)
    else:
        with pytest.raises(ValueError, match="Unselected publications would drift"):
            choose_changes(tmp_path, PUBLICATIONS, selected, preview=False)
        assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("selected", SELECTIONS)
def test_partial_write_when_other_outputs_current(tmp_path, selected):
    copy_publications(tmp_path, {p: data for p, (kind, data) in PUBLICATIONS.items()
                                if kind not in selected})
    changes = choose_changes(tmp_path, PUBLICATIONS, selected, preview=False)
    assert set(changes) == {p for p, (kind, _) in PUBLICATIONS.items() if kind in selected}
    copy_publications(tmp_path, changes)
    assert not choose_changes(tmp_path, PUBLICATIONS, selected, preview=False)


def test_refuse_empty_and_unsafe_output(tmp_path):
    with pytest.raises(ValueError, match="Select"):
        regenerate(tmp_path, tmp_path / "out", set(), preview=True)
    with pytest.raises(ValueError, match="outside"):
        regenerate(tmp_path, tmp_path / "out", {"excel"}, preview=True)


def test_symlink_rejected_before_publication(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    root = tmp_path / "root"
    root.mkdir()
    (root / "dist").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="Symlinked"):
        copy_publications(root, {Path("okay"): b"ok", Path("dist/file"): b"bad"})
    assert not (root / "okay").exists()
    assert not list(outside.iterdir())


def test_reference_manifest_is_pipeline_scoped(tmp_path):
    import json
    manifest = Path("dist/linkml/reference-shacl-manifest.json")
    original = {"manifest_schema_version": "1.0.0", "model_version": "2.1.0",
                "baseline_anchor_commit": "a" * 40, "authoritative_sources": [],
                "generated_artifacts": {}, "toolchain": {"python": "3.12.16"}}
    actual = tmp_path / manifest
    actual.parent.mkdir(parents=True)
    actual.write_text(json.dumps(original))
    updated = {**original, "toolchain": {"python": "3.12.17"}}
    publications = {manifest: ("reference-shacl", json.dumps(updated).encode())}
    assert not choose_changes(tmp_path, publications, {"shacl"}, preview=False)
    updated["authoritative_sources"] = [{"path": "schema/common.yaml", "sha256": "changed"}]
    publications[manifest] = ("reference-shacl", json.dumps(updated).encode())
    with pytest.raises(ValueError, match="additionally select: reference-shacl"):
        choose_changes(tmp_path, publications, {"shacl"}, preview=False)
    assert choose_changes(tmp_path, publications, {"reference-shacl"}, preview=False) == {
        manifest: publications[manifest][1]}
