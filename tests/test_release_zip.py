"""Exercise the release ZIP CLI against a local Git repository."""

import hashlib
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

BUILDER = Path(__file__).resolve().parents[1] / "tools" / "release" / "build_zip.py"
MARKDOWN = b"""[included][asset] and ![omitted](images/missing.png)

[asset]: <media/previews/file name.png?download=1#test>

`[code](ignore.png)` and [external](https://example.org/missing.png)
"""
HTML = b"""<img src="../../media/previews/file%20name.png">
<picture><source srcset="../../media/previews/file%20name.png 1x, absent.png 2x">
<img srcset="data:image/png;base64,abc 1x, ../../media/previews/file%20name.png 2x"></picture>
"""
INCLUDES = (
    '{ path = "text.md", destination = "guide.md" }',
    '{ path = "snapshot.html", destination = "pages/reference/page.html" }',
    '{ path = "assets/", destination = "media" }',
    '{ path = "assets/previews/file name.png", destination = "media/previews/file name.png" }',
    '{ path = "assets", destination = "media" }',
)


def git(repo, *args):
    return subprocess.check_output(  # noqa: S603
        ["git", "-C", str(repo), *args],  # noqa: S607
        text=True,
    ).strip()


@pytest.fixture
def source(tmp_path):
    repo = tmp_path / "source"
    repo.mkdir()
    git(repo, "init", "--quiet", "--template=", "--object-format=sha1")
    (repo / "text.md").write_bytes(MARKDOWN)
    (repo / "assets" / "previews").mkdir(parents=True)
    (repo / "assets" / "previews" / "file name.png").write_bytes(b"\x00fixture\n")
    (repo / "assets" / "cover.png").write_bytes(b"\x00cover\n")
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
    (repo / "assets" / "uncommitted.png").write_bytes(b"\x00uncommitted\n")
    return {"url": repo.as_uri(), "revision": revision}


def run_builder(tmp_path, source, includes, directory="generated"):
    path = tmp_path / "manifest.toml"
    entries = "\n".join(f"    {selection}," for selection in includes)
    path.write_text(
        f"""version = "v3.0.0-test"
zip_date = 2027-01-02

[sources.schema]
url = "{source['url']}"
revision = "{source['revision']}"
include = [
{entries}
]
""",
        encoding="utf-8",
    )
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


def test_schema_only_with_overlapping_folder_and_file_selections(tmp_path, source):
    result = run_builder(tmp_path, source, INCLUDES)
    assert result.returncode == 0, result.stderr
    directory = tmp_path / "generated"
    zip_path = directory / "health-ri-metadata-v3.0.0-test.zip"
    report = (directory / "health-ri-metadata-v3.0.0-test-verification.txt").read_text(
        encoding="utf-8"
    )
    with ZipFile(zip_path) as archive:
        assert archive.namelist() == [
            "guide.md",
            "media/cover.png",
            "media/previews/file name.png",
            "pages/reference/page.html",
        ]
        assert archive.read("guide.md") == MARKDOWN
        assert archive.read("pages/reference/page.html") == HTML
        assert archive.read("media/cover.png") == b"\x00cover\n"
        assert archive.read("media/previews/file name.png") == b"\x00fixture\n"
        assert archive.getinfo("guide.md").date_time == (2027, 1, 2, 0, 0, 0)
    assert "All 4 ZIP files" in report
    assert source["revision"] in report
    assert hashlib.sha256(zip_path.read_bytes()).hexdigest() in report
    assert "schema:snapshot.html => pages/reference/page.html" in report
    assert "Missing internal Markdown link and HTML image targets (2)" in report
    assert "guide.md: 'images/missing.png'" in report
    assert "pages/reference/page.html: 'absent.png'" in report

    result = run_builder(tmp_path, source, reversed(INCLUDES), "second-build")
    assert result.returncode == 0, result.stderr
    assert (
        tmp_path / "second-build" / zip_path.name
    ).read_bytes() == zip_path.read_bytes()


@pytest.mark.parametrize(
    ("selection", "error"),
    [
        ('"absent.txt"', "Missing source path schema:absent.txt"),
        ('"missing-folder/"', "Missing source path schema:missing-folder"),
        ('"text.md/"', "Source path is not a Git folder: schema:text.md"),
        (
            '{ path = "text.md", destination = "pages/reference/page.html" }',
            "Duplicate archive destination",
        ),
        (
            '{ path = "text.md", destination = "media/cover.png" }',
            "Duplicate archive destination",
        ),
        ('{ path = "text.md", destination = "../outside.txt" }', "Unsafe archive path"),
        ('{ path = "text.md", destination = "C:/outside.txt" }', "Unsafe archive path"),
        ('{ path = "text.md", destination = "CONIN$" }', "Unsafe archive path"),
        (
            '{ path = "text.md", destination = "assets/conout$.txt" }',
            "Unsafe archive path",
        ),
        ('{ path = "text.md", destination = "media" }', "both a file and a directory"),
    ],
)
def test_rejects_invalid_file_mappings(tmp_path, source, selection, error):
    result = run_builder(tmp_path, source, (selection, *INCLUDES[1:]))
    assert result.returncode == 1
    assert error in result.stderr
    assert not (tmp_path / "generated").exists()
