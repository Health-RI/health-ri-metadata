"""Build the current Bikeshed website and immutable archives into a scratch directory."""
from __future__ import annotations

import argparse
from collections import Counter
import re
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

from LinkML_To_Html import render_tables, synchronize
from sync_diagrams import check, project


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.references = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        if tag == "a" and values.get("name"):
            self.ids.add(values["name"])
        for attr in ("href", "src"):
            if values.get(attr):
                self.references.append(values[attr])


def verify_site(site):
    """Check local links and anchors; external PIDs are intentionally not followed."""
    documents = {}
    for path in site.rglob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        documents[path] = page
    # Known missing workbook in the immutable v2.0.3 source archive.
    archived_exception = ("releases/v2.0.3/index.html", "Documents/Metadata_CoreGenericHealth_v2.xlsx")
    for path, page in documents.items():
        for value in page.references:
            url = urlsplit(value)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if target.is_dir():
                target /= "index.html"
            if site not in target.parents or not target.is_file():
                if (path.relative_to(site).as_posix(), value) == archived_exception:
                    print(f"Preserved historical missing link: {value}")
                    continue
                raise ValueError(f"{path.relative_to(site)}: broken local link {value}")
            if url.fragment and target in documents and unquote(url.fragment) not in documents[target].ids:
                raise ValueError(f"{path.relative_to(site)}: missing local anchor {value}")
    return len(documents)


def verify_includes(docs, tables):
    """Check all reachable class and property includes, not only existing files."""
    counts = Counter()

    def visit(path, ancestors):
        if path in ancestors or not path.is_file() or docs not in path.resolve().parents:
            raise ValueError(f"Invalid or missing Bikeshed include: {path}")
        for rel in re.findall(r"^path: (src/[^\s]+)\s*$", path.read_text(encoding="utf-8"), re.M):
            counts[rel] += 1
            if not rel.endswith(".html"):
                visit(docs / rel, ancestors | {path})

    visit(docs / "index.bs", set())
    expected = {f"src/property/{name}" for name in tables}
    expected |= {p.relative_to(docs).as_posix() for p in (docs / "src/class").glob("class-*.md")}
    actual = {name for name in counts if name.startswith(("src/property/", "src/class/"))}
    if expected != actual or any(counts[name] != 1 for name in expected):
        raise ValueError("Missing or duplicate class/property include; review Bikeshed sections")


def verify_history(docs):
    provenance = json.loads((docs / "IMPORT.json").read_bytes())
    for name, digest in provenance["historical_release_files"].items():
        if hashlib.sha256((docs / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Historical release changed: {name}")



def build(root, output, *, check_fragments=True):
    root, output = root.resolve(), output.resolve()
    if output == root or root in output.parents or output in root.parents:
        raise ValueError("Site output must be outside the metadata working tree")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Site output must be absent or empty")
    docs = root / "docs"
    tables = render_tables(root / "dist/linkml/consolidated-reference.yaml",
                           root / "vocabularies/vocabularies.yaml", docs / "src/python/links.json",
                           root / "dist/linkml/release-manifest.json", model_root=root)
    # No new classes or table inventory may silently bypass narrative review.
    committed = {p.name for p in (docs / "src/property").glob("*.html")}
    if committed != set(tables):
        raise ValueError("Class/table inventory changed; update narrative and Bikeshed includes explicitly")
    verify_includes(docs, tables)
    verify_history(docs)
    if check_fragments:
        synchronize(tables, docs / "src/property", True)
    check(root)
    subprocess.run([sys.executable, str(docs / "src/python/check_version_consistency.py")],
                   cwd=docs, check=True)
    with tempfile.TemporaryDirectory(prefix="healthri-site-") as temp:
        temp = Path(temp)
        staging = temp / "docs"
        shutil.copytree(docs, staging, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        synchronize(tables, staging / "src/property", False)
        project(root, staging)
        subprocess.run(["bikeshed", "--dry-run", "spec", "index.bs"], cwd=staging, check=True)
        subprocess.run(["bikeshed", "spec", "index.bs"], cwd=staging, check=True)
        site = temp / "site"
        site.mkdir()
        shutil.copyfile(staging / "index.html", site / "index.html")
        shutil.copytree(staging / "src/images", site / "src/images")
        shutil.copytree(staging / "releases", site / "releases")
        count = verify_site(site)
        shutil.copytree(site, output, dirs_exist_ok=True)
    print(f"Built {count} HTML documents with verified local links into {output}")
    return tables


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Verify committed fragments (default)")
    parser.add_argument("--preview", action="store_true", help="Build new fragments in scratch only")
    args = parser.parse_args()
    try:
        if args.check and args.preview:
            raise ValueError("Choose --check or --preview")
        build(args.root, args.output_dir, check_fragments=not args.preview)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Documentation build blocked: {exc}\n")


if __name__ == "__main__":
    main()
