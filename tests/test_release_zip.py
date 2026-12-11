"""Exercise the release ZIP CLI against local Git repositories."""

import hashlib
import runpy
import signal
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


def commit_source(repo):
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
    return git(repo, "rev-parse", "HEAD")


def create_source(repo, contents):
    repo.mkdir()
    git(repo, "init", "--quiet", "--template=", "--object-format=sha1")
    for path, data in contents.items():
        file = repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    return {"url": repo.as_uri(), "revision": commit_source(repo)}


@pytest.fixture
def source(tmp_path):
    repo = tmp_path / "source"
    snapshot = create_source(
        repo,
        {
            "text.md": MARKDOWN,
            "assets/previews/file name.png": b"\x00fixture\n",
            "assets/cover.png": b"\x00cover\n",
            "snapshot.html": HTML,
        },
    )
    (repo / "text.md").write_bytes(b"Uncommitted change")
    (repo / "assets" / "uncommitted.png").write_bytes(b"\x00uncommitted\n")
    return snapshot


def write_manifest(tmp_path, sources):
    path = tmp_path / "manifest.toml"
    manifest = ['version = "v3.0.0-test"\nzip_date = 2027-01-02\n']
    for name, (source, includes) in sources.items():
        entries = "\n".join(f"    {selection}," for selection in includes)
        manifest.append(f"""[sources.{name}]
url = "{source['url']}"
revision = "{source['revision']}"
include = [
{entries}
]
""")
    path.write_text("\n".join(manifest), encoding="utf-8")
    return path


def run_builder(tmp_path, sources, directory="generated"):
    path = write_manifest(tmp_path, sources)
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
    result = run_builder(tmp_path, {"schema": (source, INCLUDES)})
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

    result = run_builder(
        tmp_path, {"schema": (source, reversed(INCLUDES))}, "second-build"
    )
    assert result.returncode == 0, result.stderr
    assert (
        tmp_path / "second-build" / zip_path.name
    ).read_bytes() == zip_path.read_bytes()


def test_two_sources_use_pinned_commits_after_branches_advance(tmp_path):
    schema_repo = tmp_path / "schema"
    docs_repo = tmp_path / "documentation"
    readme = b"Schema release notes\n"
    html = b'<img src="diagram.png" alt="Schema diagram">'
    diagram = b"\x00published diagram\n"
    schema = create_source(schema_repo, {"README.md": readme})
    docs = create_source(
        docs_repo,
        {"published/index.html": html, "published/diagram.png": diagram},
    )

    (schema_repo / "README.md").write_bytes(b"Newer schema notes\n")
    (docs_repo / "published" / "diagram.png").write_bytes(b"Newer diagram\n")
    (docs_repo / "published" / "draft.html").write_bytes(b"Newer draft\n")
    later_schema = commit_source(schema_repo)
    later_docs = commit_source(docs_repo)

    result = run_builder(
        tmp_path,
        {
            "schema": (schema, ('"README.md"',)),
            "documentation": (
                docs,
                ('{ path = "published/", destination = "Documentation" }',),
            ),
        },
    )
    assert result.returncode == 0, result.stderr
    directory = tmp_path / "generated"
    with ZipFile(directory / "health-ri-metadata-v3.0.0-test.zip") as archive:
        assert archive.namelist() == [
            "Documentation/diagram.png",
            "Documentation/index.html",
            "README.md",
        ]
        assert archive.read("README.md") == readme
        assert archive.read("Documentation/index.html") == html
        assert archive.read("Documentation/diagram.png") == diagram
    report = (directory / "health-ri-metadata-v3.0.0-test-verification.txt").read_text(
        encoding="utf-8"
    )
    assert f"schema: {schema['url']} @ {schema['revision']}" in report
    assert f"documentation: {docs['url']} @ {docs['revision']}" in report
    assert later_schema not in report
    assert later_docs not in report
    assert "Missing internal Markdown link and HTML image targets (0)" in report


def test_git_uses_temporary_repositories_with_inherited_git_variables(
    tmp_path, source, monkeypatch
):
    caller = tmp_path / "caller"
    create_source(caller, {"README.md": b"Caller repository\n"})
    caller_git = caller / ".git"
    config = (caller_git / "config").read_bytes()
    monkeypatch.setenv("GIT_DIR", str(caller_git))
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")

    result = run_builder(tmp_path, {"schema": (source, ('"text.md"',))})

    assert (caller_git / "config").read_bytes() == config
    assert not (caller_git / "FETCH_HEAD").exists()
    assert result.returncode == 0, result.stderr
    with ZipFile(
        tmp_path / "generated" / "health-ri-metadata-v3.0.0-test.zip"
    ) as archive:
        assert archive.read("text.md") == MARKDOWN


def test_source_git_commands_skip_configured_hooks(tmp_path, source, monkeypatch):
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    hook = hooks / "reference-transaction"
    hook.write_text('#!/bin/sh\n: > "$RELEASE_TEST_HOOK_MARKER"\n', encoding="utf-8")
    hook.chmod(0o755)
    marker = tmp_path / "hook-ran"
    config = tmp_path / "gitconfig"
    git(tmp_path, "config", "--file", str(config), "core.hooksPath", str(hooks))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("RELEASE_TEST_HOOK_MARKER", str(marker))

    result = run_builder(tmp_path, {"schema": (source, ('"text.md"',))})

    assert result.returncode == 0, result.stderr
    assert not marker.exists()


@pytest.mark.parametrize(
    "overrides",
    [
        {"GIT_CONFIG_PARAMETERS": "'protocol.file.allow'='never'"},
        {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "protocol.file.allow",
            "GIT_CONFIG_VALUE_0": "never",
        },
    ],
)
def test_source_fetch_ignores_injected_git_config(
    tmp_path, source, monkeypatch, overrides
):
    for key, value in overrides.items():
        monkeypatch.setenv(key, value)

    result = run_builder(tmp_path, {"schema": (source, ('"text.md"',))})

    assert result.returncode == 0, result.stderr


def test_build_rejects_selected_git_lfs_pointer(tmp_path):
    pointer = (
        b"version https://git-lfs.github.com/spec/v1\noid sha256:"
        + b"a" * 64
        + b"\nsize 12345\n"
    )
    source = create_source(tmp_path / "source", {"asset.png": pointer})

    result = run_builder(tmp_path, {"schema": (source, ('"asset.png"',))})

    assert result.returncode == 1
    assert "schema:asset.png is a Git LFS pointer" in result.stderr
    assert not (tmp_path / "generated").exists()


def test_git_timeout_is_reported_by_cli(tmp_path, source, monkeypatch, capsys):
    builder = runpy.run_path(str(BUILDER))
    output = tmp_path / "generated"
    manifest = write_manifest(tmp_path, {"schema": (source, ('"text.md"',))})
    real_run = subprocess.run

    def time_out_fetch(command, **kwargs):
        if "fetch" in command:
            assert kwargs["timeout"] > 0
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", time_out_fetch)
    monkeypatch.setattr(
        sys,
        "argv",
        [str(BUILDER), "--manifest", str(manifest), "--output-dir", str(output)],
    )
    assert builder["main"]() == 1
    error = capsys.readouterr().err
    assert f"Cannot fetch commit {source['revision']}" in error
    assert "Git fetch timed out" in error
    assert not output.exists()


def test_reports_raw_html_images_in_markdown(tmp_path):
    source = create_source(
        tmp_path / "source",
        {
            "README.md": b"""Inline <img src="missing.png">.

<picture><source srcset="available.png 1x, absent.png 2x"></picture>

```html
<img src="example.png">
```
""",
            "available.png": b"\x00fixture\n",
        },
    )
    result = run_builder(
        tmp_path, {"schema": (source, ('"README.md"', '"available.png"'))}
    )

    assert result.returncode == 0, result.stderr
    report = (
        tmp_path / "generated/health-ri-metadata-v3.0.0-test-verification.txt"
    ).read_text(encoding="utf-8")
    assert "Missing internal Markdown link and HTML image targets (2)" in report
    assert "README.md: 'missing.png'" in report
    assert "README.md: 'absent.png'" in report


def test_sigint_during_lock_creation_leaves_no_stale_lock(
    tmp_path, source, monkeypatch
):
    builder = runpy.run_path(str(BUILDER))
    output = tmp_path / "generated"
    manifest = write_manifest(tmp_path, {"schema": (source, ('"text.md"',))})
    real_mkdir = Path.mkdir

    def interrupt_after_mkdir(path, *args, **kwargs):
        real_mkdir(path, *args, **kwargs)
        if path.name.endswith(".lock"):
            signal.raise_signal(signal.SIGINT)

    monkeypatch.setattr(Path, "mkdir", interrupt_after_mkdir)
    original_handler = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        with pytest.raises(KeyboardInterrupt):
            builder["build_zip"](manifest, output)
    finally:
        signal.signal(signal.SIGINT, original_handler)
    assert list(output.iterdir()) == []


def test_contending_build_leaves_the_existing_lock(tmp_path, source):
    output = tmp_path / "generated"
    lock = output / ".health-ri-metadata-v3.0.0-test.lock"
    lock.mkdir(parents=True)

    result = run_builder(tmp_path, {"schema": (source, ('"text.md"',))})

    assert result.returncode == 1
    assert "Output lock exists" in result.stderr
    assert list(output.iterdir()) == [lock]


@pytest.mark.parametrize(
    ("prior_build", "filename", "after_replace", "error", "expected_member"),
    [
        (True, "report", True, KeyboardInterrupt, "text.md"),
        (True, "archive", False, PermissionError, "text.md"),
        (True, "archive", True, KeyboardInterrupt, "snapshot.html"),
        (False, "archive", False, KeyboardInterrupt, None),
    ],
)
def test_failed_publish_preserves_a_matching_zip_and_report(
    tmp_path,
    source,
    monkeypatch,
    *,
    prior_build,
    filename,
    after_replace,
    error,
    expected_member,
):
    output = tmp_path / "generated"
    archive_path = output / "health-ri-metadata-v3.0.0-test.zip"
    report_path = output / "health-ri-metadata-v3.0.0-test-verification.txt"
    if prior_build:
        initial = run_builder(tmp_path, {"schema": (source, ('"text.md"',))})
        assert initial.returncode == 0, initial.stderr

    manifest = write_manifest(tmp_path, {"schema": (source, ('"snapshot.html"',))})
    build_zip = runpy.run_path(str(BUILDER))["build_zip"]
    destination = report_path if filename == "report" else archive_path
    original_replace = Path.replace

    def fail_at_selected_replace(path, target):
        if target != destination or path.name != destination.name:
            return original_replace(path, target)
        if after_replace:
            original_replace(path, target)
        raise error

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail_at_selected_replace)
        with pytest.raises(error):
            build_zip(manifest, output)

    if expected_member is None:
        assert list(output.iterdir()) == []
    else:
        assert set(output.iterdir()) == {archive_path, report_path}
        with ZipFile(archive_path) as archive:
            assert archive.namelist() == [expected_member]
        checksum = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        assert f"ZIP SHA-256: {checksum}" in report_path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("revision", "error"),
    [
        ("HEAD", "requires a full, lowercase 40-character Git commit SHA"),
        ("0" * 40, "Cannot fetch commit"),
    ],
)
def test_rejects_non_commit_or_unavailable_revision(tmp_path, source, revision, error):
    result = run_builder(
        tmp_path, {"schema": ({**source, "revision": revision}, ('"text.md"',))}
    )
    assert result.returncode == 1
    assert error in result.stderr
    assert not (tmp_path / "generated").exists()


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
    result = run_builder(tmp_path, {"schema": (source, (selection, *INCLUDES[1:]))})
    assert result.returncode == 1
    assert error in result.stderr
    assert not (tmp_path / "generated").exists()
