#!/usr/bin/env python3
"""Build and verify a release ZIP from selected, pinned Git blobs."""

import argparse
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from mimetypes import guess_type
from pathlib import Path, PurePosixPath
from typing import Never
from unicodedata import normalize
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

ZIP_MIN_YEAR = 1980
ZIP_MAX_YEAR = 2107


class ReleaseError(RuntimeError):
    """A manifest, source, or ZIP could not be verified."""


@dataclass(frozen=True)
class Source:
    url: str
    revision: str


@dataclass(frozen=True)
class File:
    source: str
    path: str
    destination: str


@dataclass(frozen=True)
class Manifest:
    version: str
    zip_date: date
    sources: dict[str, Source]
    files: list[File]


def fail(message: str) -> Never:
    raise ReleaseError(message)


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            fail(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def require_fields(value: object, fields: set[str], context: str) -> None:
    if not isinstance(value, dict) or set(value) != fields:
        fail(
            f"{context} must be an object with these fields: {', '.join(sorted(fields))}"
        )


def validate_path(value: object, *, archive: bool) -> None:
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


def load_manifest(path: Path) -> Manifest:
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    require_fields(data, {"version", "zip_date", "sources", "files"}, "Manifest")
    version = data["version"]
    if not isinstance(version, str) or not re.fullmatch(
        r"v[0-9][A-Za-z0-9.+-]*", version
    ):
        fail(
            "Manifest version must start with v and a digit and use only letters, digits, dots, + or -."
        )
    try:
        zip_date = date.fromisoformat(data["zip_date"])
    except (TypeError, ValueError):
        fail("Manifest zip_date must be a date in YYYY-MM-DD format.")
    if (
        zip_date.isoformat() != data["zip_date"]
        or not ZIP_MIN_YEAR <= zip_date.year <= ZIP_MAX_YEAR
    ):
        fail(
            f"Manifest zip_date must be in YYYY-MM-DD format with a year from {ZIP_MIN_YEAR} to {ZIP_MAX_YEAR}."
        )

    sources = {}
    if not isinstance(data["sources"], dict) or not data["sources"]:
        fail("Manifest sources must be a nonempty object.")
    for name, source in data["sources"].items():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            fail(f"Invalid source name: {name!r}")
        require_fields(source, {"url", "revision"}, f"Source {name!r}")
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
        sources[name] = Source(url, revision)

    if not isinstance(data["files"], list) or not data["files"]:
        fail("Manifest files must be a nonempty array.")
    files = {}
    for index, row in enumerate(data["files"], start=1):
        require_fields(row, {"source", "path", "destination"}, f"File {index}")
        source, path, destination = row["source"], row["path"], row["destination"]
        if not isinstance(source, str) or source not in sources:
            fail(f"File {index} refers to an unknown source: {source!r}")
        validate_path(path, archive=False)
        validate_path(destination, archive=True)
        if destination in files:
            fail(f"Duplicate archive destination: {destination!r}")
        files[destination] = File(source, path, destination)
    validate_archive_layout(files)
    return Manifest(version, zip_date, sources, [files[name] for name in sorted(files)])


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
    result = subprocess.run(  # noqa: S603
        ["git", "-C", str(repo), "--no-replace-objects", *args],  # noqa: S607
        capture_output=True,
        check=False,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    if result.returncode:
        fail(
            f"Git {args[0]} failed: {result.stderr.decode('utf-8', 'replace').strip()}"
        )
    return result.stdout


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


def git_blob(repository: Path, revision: str, item: File) -> bytes:
    record = git(repository, "ls-tree", "-z", revision, "--", f":(literal){item.path}")
    if not record:
        fail(f"Missing source file {item.source}:{item.path} at {revision}.")
    metadata, path = record.removesuffix(b"\0").split(b"\t", 1)
    mode, entry_type, object_id = metadata.split()
    if (
        path != item.path.encode("utf-8")
        or mode not in {b"100644", b"100755"}
        or entry_type != b"blob"
    ):
        fail(
            f"Source path is not a regular Git file: {item.source}:{item.path} at {revision}."
        )
    return git(repository, "cat-file", "blob", object_id.decode("ascii"))


def collect_files(manifest: Manifest) -> tuple[dict[str, str], dict[str, bytes]]:
    commits = {}
    contents = {}
    with tempfile.TemporaryDirectory(prefix="health-ri-release-sources-") as source_dir:
        repositories = {}
        for index, name in enumerate(sorted({item.source for item in manifest.files})):
            repository = Path(source_dir) / str(index)
            repositories[name] = repository
            commits[name] = fetch_source(repository, name, manifest.sources[name])
        for item in manifest.files:
            contents[item.destination] = git_blob(
                repositories[item.source], commits[item.source], item
            )
    return commits, contents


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
    for item in manifest.files:
        data = contents[item.destination]
        lines.append(
            f"  {hashlib.sha256(data).hexdigest()}  {len(data):>9} B  {item.source}:{item.path} => {item.destination}"
        )
    missing = missing_targets(contents)
    lines.extend(
        ["", f"Missing internal Markdown link and HTML image targets ({len(missing)}):"]
    )
    lines.extend(f"  {name}: {url!r} -> {target!r}" for name, url, target in missing)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def build_zip(manifest_path: Path, output_dir: Path) -> tuple[Path, Path]:
    manifest = load_manifest(manifest_path)
    commits, contents = collect_files(manifest)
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
        write_report(staged_report, staged_zip, manifest, commits, contents)

        lock = output_dir / f".{stem}.lock"
        try:
            lock.mkdir()
        except FileExistsError as exc:
            message = f"Output lock exists at {lock}. If a build was interrupted, remove it once no build is running."
            raise ReleaseError(message) from exc
        try:
            previous_report = Path(staging) / "previous-report"
            if report.exists():
                shutil.copyfile(report, previous_report)
            staged_report.replace(report)
            try:
                staged_zip.replace(archive)
            except OSError:
                if previous_report.exists():
                    previous_report.replace(report)
                else:
                    report.unlink()
                raise
        finally:
            lock.rmdir()
    return archive, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", type=Path, required=True, help="Path to the release manifest JSON"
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
    except (ReleaseError, OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.stderr.write(f"Release ZIP build failed: {exc}\n")
        return 1
    sys.stdout.write(f"Verified ZIP: {archive}\nVerification report: {report}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
