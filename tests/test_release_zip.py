"""Exercise the release ZIP CLI against a local Git repository."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

BUILDER = Path(__file__).resolve().parents[1] / "tools" / "release" / "build_zip.py"
MARKDOWN = b"""[included][asset] and ![omitted](images/missing.png)

[asset]: <assets/file name.png?download=1#test>

`[code](ignore.png)` and [external](https://example.org/missing.png)
"""
HTML = b"""<img src="../../assets/file%20name.png">
<picture><source srcset="../../assets/file%20name.png 1x, absent.png 2x">
<img srcset="data:image/png;base64,abc 1x, ../../assets/file%20name.png 2x"></picture>
"""


def git(repo, *args):
    return subprocess.check_output(  # noqa: S603
        ["git", "-C", str(repo), *args],  # noqa: S607
        text=True,
    ).strip()


@pytest.fixture
def manifest(tmp_path):
    repo = tmp_path / "source"
    repo.mkdir()
    git(repo, "init", "--quiet", "--template=", "--object-format=sha1")
    (repo / "text.md").write_bytes(MARKDOWN)
    (repo / "image.png").write_bytes(b"\x00fixture\n")
    (repo / "snapshot.html").write_bytes(HTML)
    git(repo, "add", ".")
    git(
        repo,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "commit",
        "--quiet",
        "-m",
        "Fixture",
    )
    revision = git(repo, "rev-parse", "HEAD")
    (repo / "text.md").write_bytes(b"Uncommitted change")
    return {
        "version": "v3.0.0-test",
        "zip_date": "2027-01-02",
        "sources": {"schema": {"url": repo.as_uri(), "revision": revision}},
        "files": [
            {"source": "schema", "path": "text.md", "destination": "guide.md"},
            {
                "source": "schema",
                "path": "snapshot.html",
                "destination": "pages/reference/page.html",
            },
            {
                "source": "schema",
                "path": "image.png",
                "destination": "assets/file name.png",
            },
        ],
    }


def run_builder(tmp_path, manifest, directory="generated"):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return subprocess.run(  # noqa: S603
        [
            sys.executable,
            str(BUILDER),
            "--manifest",
            str(path),
            "--output-dir",
            str(tmp_path / directory),
        ],
        capture_output=True,
        check=False,
        encoding="utf-8",
    )


def test_schema_only_with_different_layout(tmp_path, manifest):
    result = run_builder(tmp_path, manifest)
    assert result.returncode == 0, result.stderr
    directory = tmp_path / "generated"
    zip_path = directory / "health-ri-metadata-v3.0.0-test.zip"
    report = (directory / "health-ri-metadata-v3.0.0-test-verification.txt").read_text(
        encoding="utf-8"
    )
    with ZipFile(zip_path) as archive:
        assert archive.namelist() == [
            "assets/file name.png",
            "guide.md",
            "pages/reference/page.html",
        ]
        assert archive.read("guide.md") == MARKDOWN
        assert archive.read("pages/reference/page.html") == HTML
        assert archive.read("assets/file name.png") == b"\x00fixture\n"
        assert archive.getinfo("guide.md").date_time == (2027, 1, 2, 0, 0, 0)
    assert "All 3 ZIP files" in report
    assert manifest["sources"]["schema"]["revision"] in report
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest() in report
    assert "schema:snapshot.html => pages/reference/page.html" in report
    assert "Missing internal Markdown link and HTML image targets (2)" in report
    assert "guide.md: 'images/missing.png'" in report
    assert "pages/reference/page.html: 'absent.png'" in report

    manifest["files"].reverse()
    result = run_builder(tmp_path, manifest, "second-build")
    assert result.returncode == 0, result.stderr
    assert (
        tmp_path / "second-build" / zip_path.name
    ).read_bytes() == zip_path.read_bytes()


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("path", "absent.txt", "Missing source file schema:absent.txt"),
        ("destination", "pages/reference/page.html", "Duplicate archive destination"),
        ("destination", "../outside.txt", "Unsafe archive path"),
        ("destination", "C:/outside.txt", "Unsafe archive path"),
        ("destination", "CONIN$", "Unsafe archive path"),
        ("destination", "assets/conout$.txt", "Unsafe archive path"),
        ("destination", "assets", "both a file and a directory"),
    ],
)
def test_rejects_invalid_file_mappings(tmp_path, manifest, field, value, error):
    manifest["files"][0][field] = value
    result = run_builder(tmp_path, manifest)
    assert result.returncode == 1
    assert error in result.stderr
    assert not (tmp_path / "generated").exists()
