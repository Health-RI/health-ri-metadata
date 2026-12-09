#!/usr/bin/env python3
"""Build and verify a release ZIP from selected, pinned Git blobs."""

import argparse
import hashlib
import os
import posixpath
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from mimetypes import guess_type
from pathlib import Path, PurePosixPath
from threading import current_thread, main_thread
from types import FrameType
from typing import Never
from unicodedata import normalize
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

ZIP_MIN_YEAR = 1980
ZIP_MAX_YEAR = 2107
GIT_TIMEOUT_SECONDS = 120
LFS_POINTER_MAX_BYTES = 1024
LFS_POINTER_HEADERS = {
    b"version https://git-lfs.github.com/spec/v1",
    b"version https://hawser.github.com/spec/v1",
    b"version http://git-media.io/v/2",
}
# Git hooks and wrappers can export settings for the caller's repository.
GIT_LOCAL_OVERRIDES = {
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GLOB_PATHSPECS",
    "GIT_GRAFT_FILE",
    "GIT_ICASE_PATHSPECS",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_LITERAL_PATHSPECS",
    "GIT_NAMESPACE",
    "GIT_NOGLOB_PATHSPECS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_QUARANTINE_PATH",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
}


class ReleaseError(RuntimeError):
    """A manifest, source, or ZIP could not be verified."""


@dataclass(frozen=True)
class Selection:
    path: str
    destination: str
    folder_only: bool


@dataclass(frozen=True)
class Source:
    url: str
    revision: str
    includes: list[Selection]


@dataclass(frozen=True)
class File:
    source: str
    path: str
    destination: str
    object_id: str


@dataclass(frozen=True)
class Manifest:
    version: str
    zip_date: date
    archive_root: str
    sources: dict[str, Source]


def fail(message: str) -> Never:
    raise ReleaseError(message)


def require_fields(value: object, fields: set[str], context: str) -> None:
    if not isinstance(value, dict) or set(value) != fields:
        fail(
            f"{context} must be a table with these fields: {', '.join(sorted(fields))}"
        )


def validate_path(value: object, *, archive: bool) -> str:
    label = "archive" if archive else "source"
    if (
        not isinstance(value, str)
        or any(part in {"", ".", ".."} for part in value.split("/"))
        or re.search(r"[\\\x00-\x1f\x7f]", value)
    ):
        fail(f"Unsafe {label} path: {value!r}")
    if archive:
        for part in value.split("/"):
            stem = part.split(".", 1)[0].rstrip().upper()
            if (
                re.search(r'[<>:"|?*]', part)
                or part.endswith((".", " "))
                or re.fullmatch(
                    r"CON|CONIN\$|CONOUT\$|PRN|AUX|NUL|(?:COM|LPT)[1-9¹²³]", stem
                )
            ):
                fail(f"Unsafe archive path: {value!r}")
    return value


def load_includes(values: object, source_name: str) -> list[Selection]:
    if not isinstance(values, list) or not values:
        fail(f"Source {source_name!r} must have a nonempty include list.")
    includes = []
    for index, value in enumerate(values, start=1):
        if isinstance(value, str):
            path = value
            destination = value.removesuffix("/")
        else:
            require_fields(
                value,
                {"path", "destination"},
                f"Source {source_name!r} include entry {index}",
            )
            path, destination = value["path"], value["destination"]
        folder_only = isinstance(path, str) and path.endswith("/")
        if folder_only:
            path = path.removesuffix("/")
        includes.append(
            Selection(
                validate_path(path, archive=False),
                validate_path(destination, archive=True),
                folder_only,
            )
        )
    return includes


def load_manifest(path: Path) -> Manifest:
    with path.open("rb") as stream:
        data = tomllib.load(stream)
    fields = {"version", "zip_date", "sources"}
    archive_root = ""
    if "archive_root" in data:
        fields.add("archive_root")
        archive_root = validate_path(data["archive_root"], archive=True)
    require_fields(data, fields, "Manifest")
    version = data["version"]
    if not isinstance(version, str) or not re.fullmatch(
        r"v[0-9][A-Za-z0-9.+-]*", version
    ):
        fail(
            "Manifest version must start with v and a digit and use only letters, digits, dots, + or -."
        )
    zip_date = data["zip_date"]
    if type(zip_date) is not date or not ZIP_MIN_YEAR <= zip_date.year <= ZIP_MAX_YEAR:
        fail(
            f"Manifest zip_date must be an unquoted YYYY-MM-DD date with a year from {ZIP_MIN_YEAR} to {ZIP_MAX_YEAR}."
        )

    sources = {}
    if not isinstance(data["sources"], dict) or not data["sources"]:
        fail("Manifest must have at least one source section.")
    for name, source in data["sources"].items():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            fail(f"Invalid source name: {name!r}")
        require_fields(source, {"url", "revision", "include"}, f"Source {name!r}")
        url, revision = source["url"], source["revision"]
        if (
            not isinstance(url, str)
            or not url.startswith(("https://", "file:///"))
            or re.search(r"\s", url)
        ):
            fail(f"Source {name!r} must use an HTTPS or absolute file:// Git URL.")
        address = urlsplit(url)
        if (
            (address.scheme == "https" and not address.hostname)
            or address.username is not None
            or address.query
            or address.fragment
        ):
            fail(
                f"Invalid Git URL for source {name!r}. Use a repository URL without credentials, query, or fragment."
            )
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            fail(
                f"Source {name!r} requires a full, lowercase 40-character Git commit SHA."
            )
        sources[name] = Source(url, revision, load_includes(source["include"], name))
    return Manifest(version, zip_date, archive_root, sources)


def validate_archive_layout(files: dict[str, File]) -> None:
    spellings = {}
    for name in files:
        path = PurePosixPath(name)
        for parent in path.parents:
            if parent.as_posix() in files:
                fail(
                    f"Archive path is both a file and a directory: {parent.as_posix()!r}"
                )
        for part in (path, *path.parents):
            spelling = part.as_posix()
            other = spellings.setdefault(
                normalize("NFC", spelling.casefold()), spelling
            )
            if other != spelling:
                fail(f"Colliding archive paths: {other!r} and {spelling!r}")


def git(repo: Path, *args: str) -> bytes:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in GIT_LOCAL_OVERRIDES
        and not key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))
    }
    env["GIT_TERMINAL_PROMPT"] = "0"
    # Files let timeout cleanup finish even if a Git helper still holds its output handles.
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        try:
            result = subprocess.run(  # noqa: S603
                [  # noqa: S607
                    "git",
                    "-C",
                    str(repo),
                    "--no-replace-objects",
                    "-c",
                    f"core.hooksPath={repo / 'disabled-hooks'}",
                    *args,
                ],
                stdout=stdout,
                stderr=stderr,
                check=False,
                env=env,
                timeout=GIT_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired as exc:
            message = f"Git {args[0]} timed out after {GIT_TIMEOUT_SECONDS} seconds."
            raise ReleaseError(message) from exc
        if result.returncode:
            stderr.seek(0)
            fail(
                f"Git {args[0]} failed: {stderr.read().decode('utf-8', 'replace').strip()}"
            )
        stdout.seek(0)
        return stdout.read()


def fetch_source(repository: Path, name: str, source: Source) -> str:
    repository.mkdir()
    git(repository, "init", "--quiet", "--bare", "--template=", "--object-format=sha1")
    try:
        git(
            repository,
            "fetch",
            "--quiet",
            "--no-tags",
            "--depth=1",
            source.url,
            source.revision,
        )
        resolved = (
            git(repository, "rev-parse", "--verify", "FETCH_HEAD^{commit}")
            .decode()
            .strip()
        )
    except ReleaseError as exc:
        message = f"Cannot fetch commit {source.revision} for source {name!r} from {source.url}. {exc}"
        raise ReleaseError(message) from exc
    if resolved != source.revision:
        fail(
            f"Source {name!r} resolved to {resolved}, expected commit {source.revision}."
        )
    return resolved


def expand_includes(
    repository: Path, name: str, source: Source, revision: str, archive_root: str
) -> Iterator[File]:
    paths = sorted({include.path for include in source.includes})
    pathspecs = [f":(literal){path}" for path in paths]
    listing = git(repository, "ls-tree", "-r", "-t", "-z", revision, "--", *pathspecs)
    entries = {}
    for record in listing.split(b"\0")[:-1]:
        metadata, raw_path = record.split(b"\t", 1)
        mode, kind, object_id = metadata.split()
        entries[raw_path.decode("utf-8")] = (mode, kind, object_id.decode("ascii"))

    for include in source.includes:
        entry = entries.get(include.path)
        if entry is None:
            fail(f"Missing source path {name}:{include.path} at {revision}.")
        if entry[1] == b"tree":
            prefix = include.path + "/"
            files = [
                path
                for path, (_, kind, _) in entries.items()
                if path.startswith(prefix) and kind != b"tree"
            ]
            if not files:
                fail(f"Source folder {name}:{include.path} has no files at {revision}.")
        elif include.folder_only:
            fail(
                f"Source path is not a Git folder: {name}:{include.path} at {revision}."
            )
        else:
            files = [include.path]

        for path in files:
            mode, kind, object_id = entries[path]
            if mode not in {b"100644", b"100755"} or kind != b"blob":
                fail(
                    f"Source path is not a regular Git file: {name}:{path} at {revision}."
                )
            destination = include.destination + path.removeprefix(include.path)
            if archive_root:
                destination = f"{archive_root}/{destination}"
            yield File(name, path, validate_path(destination, archive=True), object_id)


def read_source_file(repository: Path, item: File) -> bytes:
    data = git(repository, "cat-file", "blob", item.object_id)
    if len(data) < LFS_POINTER_MAX_BYTES and data.startswith(b"version "):
        header, *fields = data.splitlines()
        if (
            header in LFS_POINTER_HEADERS
            and any(
                re.fullmatch(rb"oid sha256:[0-9a-f]{64}", field) for field in fields
            )
            and any(re.fullmatch(rb"size [0-9]+", field) for field in fields)
        ):
            fail(
                f"Source file {item.source}:{item.path} is a Git LFS pointer. "
                "Select a committed copy of the file itself."
            )
    return data


def collect_files(
    manifest: Manifest,
) -> tuple[dict[str, str], dict[str, File], dict[str, bytes]]:
    commits = {}
    files = {}
    with tempfile.TemporaryDirectory(prefix="health-ri-release-sources-") as source_dir:
        repositories = {}
        for index, (name, source) in enumerate(sorted(manifest.sources.items())):
            repository = Path(source_dir) / str(index)
            repositories[name] = repository
            revision = fetch_source(repository, name, source)
            commits[name] = revision
            for item in expand_includes(
                repository, name, source, revision, manifest.archive_root
            ):
                previous = files.setdefault(item.destination, item)
                if previous != item:
                    fail(
                        f"Duplicate archive destination {item.destination!r}: "
                        f"{previous.source}:{previous.path} and {item.source}:{item.path}."
                    )
        validate_archive_layout(files)
        contents = {
            destination: read_source_file(repositories[item.source], item)
            for destination, item in sorted(files.items())
        }
    return commits, files, contents


def srcset_urls(value: str):
    # Commas inside a URL, such as a data URI, belong to the URL token.
    while value := value.lstrip(" ,\t\n\r\f"):
        url = value.split(maxsplit=1)[0]
        yield url.rstrip(",")
        value = value[len(url) :]
        if not url.endswith(","):
            _, _, value = value.partition(",")


class References(HTMLParser):
    def __init__(self, *, markdown: bool) -> None:
        super().__init__()
        self.markdown = markdown
        self.urls: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "img":
            self.urls.add(attributes.get("src") or "")
        if tag in {"img", "source"}:
            self.urls.update(srcset_urls(attributes.get("srcset") or ""))
        if tag == "a" and (href := attributes.get("href")):
            if self.markdown or (
                guess_type(re.split(r"[?#]", href, maxsplit=1)[0])[0] or ""
            ).startswith("image/"):
                self.urls.add(href)


def missing_targets(contents: dict[str, bytes]) -> list[tuple[str, str, str]]:
    markdown = MarkdownIt("commonmark").enable("table")
    directories = {
        parent.as_posix() for name in contents for parent in PurePosixPath(name).parents
    }
    missing = []
    for name, data in contents.items():
        extension = PurePosixPath(name).suffix.lower()
        if extension not in {".md", ".markdown", ".html", ".htm"}:
            continue
        is_markdown = extension in {".md", ".markdown"}
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            message = f"Cannot check links in {name}: expected UTF-8 text."
            raise ReleaseError(message) from exc
        references = References(markdown=is_markdown)
        references.feed(markdown.render(text) if is_markdown else text)
        references.close()
        for url in sorted(references.urls):
            try:
                reference = urlsplit(url.strip())
            except ValueError:
                continue
            if reference.scheme or reference.netloc or not reference.path:
                continue
            path = unquote(reference.path)
            target = posixpath.normpath(
                path.lstrip("/")
                if path.startswith("/")
                else posixpath.join(posixpath.dirname(name), path)
            )
            if target not in directories and (
                target not in contents or path.endswith("/")
            ):
                missing.append((name, url, target))
    return missing


def write_zip(path: Path, zip_date: date, contents: dict[str, bytes]) -> None:
    timestamp = (zip_date.year, zip_date.month, zip_date.day, 0, 0, 0)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in sorted(contents.items()):
            info = zipfile.ZipInfo(name, date_time=timestamp)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(
                info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9
            )


def verify_zip(path: Path, contents: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != sorted(contents):
            fail("ZIP inventory or order differs from the manifest.")
        for name, data in contents.items():
            # Reading checks each member's CRC. Compare the full bytes as well.
            if archive.read(name) != data:
                fail(f"ZIP member differs from the committed Git file: {name}")


def write_report(
    path: Path,
    archive: Path,
    manifest: Manifest,
    commits: dict[str, str],
    *,
    files: dict[str, File],
    contents: dict[str, bytes],
) -> None:
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    lines = [
        f"Health-RI Metadata Schema {manifest.version} ZIP verification",
        f"PASS: All {len(contents)} ZIP files match their selected Git blobs byte-for-byte.",
        f"ZIP: {archive.name}",
        f"ZIP SHA-256: {digest}",
        "",
        "Resolved source commits:",
    ]
    for source, commit in commits.items():
        lines.append(f"  {source}: {manifest.sources[source].url} @ {commit}")
    lines.extend(
        ["", "Inventory (member SHA-256, byte count, source => archive path):"]
    )
    for destination, data in contents.items():
        item = files[destination]
        lines.append(
            f"  {hashlib.sha256(data).hexdigest()}  {len(data):>9} B  {item.source}:{item.path} => {item.destination}"
        )
    missing = missing_targets(contents)
    lines.extend(
        ["", f"Missing internal Markdown link and HTML image targets ({len(missing)}):"]
    )
    lines.extend(f"  {name}: {url!r} -> {target!r}" for name, url, target in missing)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


@contextmanager
def publish_lock(lock: Path) -> Iterator[None]:
    # Defer Ctrl+C during the short publication step, including lock acquisition
    # and release. An interrupt must never remove another writer's lock.
    defer_sigint = (
        current_thread() is main_thread()
        and signal.getsignal(signal.SIGINT) is signal.default_int_handler
    )
    acquired = False
    interrupted = False

    def remember_interrupt(_signum: int, _frame: FrameType | None) -> None:
        nonlocal interrupted
        interrupted = True

    try:
        if defer_sigint:
            signal.signal(signal.SIGINT, remember_interrupt)
        try:
            lock.mkdir()
        except FileExistsError as exc:
            message = f"Output lock exists at {lock}. If a build was interrupted, remove it once no build is running."
            raise ReleaseError(message) from exc
        acquired = True
        if interrupted:
            raise KeyboardInterrupt
        yield
    finally:
        try:
            if acquired:
                lock.rmdir()
        finally:
            if defer_sigint:
                signal.signal(signal.SIGINT, signal.default_int_handler)
    if interrupted:
        raise KeyboardInterrupt


def build_zip(manifest_path: Path, output_dir: Path) -> tuple[Path, Path]:
    manifest = load_manifest(manifest_path)
    commits, files, contents = collect_files(manifest)
    stem = f"health-ri-metadata-{manifest.version}"
    archive = output_dir / f"{stem}.zip"
    report = output_dir / f"{stem}-verification.txt"
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{stem}-", dir=output_dir) as staging:
        staged_zip, staged_report = (
            Path(staging) / archive.name,
            Path(staging) / report.name,
        )
        write_zip(staged_zip, manifest.zip_date, contents)
        verify_zip(staged_zip, contents)
        write_report(
            staged_report, staged_zip, manifest, commits, files=files, contents=contents
        )

        with publish_lock(output_dir / f".{stem}.lock"):
            previous_report = Path(staging) / "previous-report"
            if report.exists():
                shutil.copyfile(report, previous_report)
            try:
                staged_report.replace(report)
                staged_zip.replace(archive)
            except (OSError, KeyboardInterrupt):
                # An interrupt can arrive after either replacement has completed.
                if not staged_report.exists() and staged_zip.exists():
                    if previous_report.exists():
                        previous_report.replace(report)
                    else:
                        report.unlink()
                raise
    return archive, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", type=Path, required=True, help="Path to the release manifest TOML"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Directory for the ZIP and verification report",
    )
    args = parser.parse_args()
    try:
        archive, report = build_zip(args.manifest, args.output_dir)
    except KeyboardInterrupt:
        sys.stderr.write("Release ZIP build interrupted.\n")
        return 130
    except (ReleaseError, OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.stderr.write(f"Release ZIP build failed: {exc}\n")
        return 1
    sys.stdout.write(f"Verified ZIP: {archive}\nVerification report: {report}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
