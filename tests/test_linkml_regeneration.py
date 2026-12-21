from itertools import combinations
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from scripts.linkml_migration.regenerate import choose_changes, copy_publications, regenerate


PUBLICATIONS = {
    Path("Core/piece.ttl"): ("shacl", b"shacl"),
    Path("dist/excel/ref.xlsx"): ("excel", b"excel"),
    Path("dist/diagrams/full.svg"): ("uml", b"uml"),
    Path("docs/src/property/example.html"): ("html", b"html"),
    Path("dist/linkml/reference.yaml"): ("shared", b"reference"),
}
SELECTIONS = [set(c) for n in range(1, 5)
              for c in combinations(("shacl", "excel", "uml", "html"), n)]


@pytest.mark.parametrize("selected", SELECTIONS)
def test_all_local_preview_subsets(tmp_path, selected):
    result = choose_changes(tmp_path, PUBLICATIONS, selected, preview=True)
    assert result == {p: bytes_ for p, (kind, bytes_) in PUBLICATIONS.items()
                      if kind in selected}
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("selected", SELECTIONS)
def test_partial_write_rejects_stale_unselected(tmp_path, selected):
    if selected == {"shacl", "excel", "uml", "html"}:
        assert len(choose_changes(tmp_path, PUBLICATIONS, selected, preview=False)) == 5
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
