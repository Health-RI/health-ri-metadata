#!/usr/bin/env python3
"""Verify local Reference diagrams and project public SVG paths into a scratch site."""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from linkml_runtime.utils.schemaview import SchemaView

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = Path("dist/linkml/consolidated-reference.yaml")
PIN = Path("dist/linkml/release-manifest.json")
BUNDLE = Path("dist/diagrams")
IMAGES = Path("src/images/diagrams")
INTRO = Path("src/chapter/4-introduction.md")
RENDERERS = ("plantuml", "mermaid")
VERSION = re.compile(r"\d+\.\d+\.\d+\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(path.read_bytes(), object_pairs_hook=pairs)


def reference(root):
    from LinkML_To_Html import verify_inputs
    path = root / REFERENCE
    pin = verify_inputs(path, root / "vocabularies/vocabularies.yaml", root / PIN, root)
    version = pin["model_version"]
    require(isinstance(version, str) and VERSION.fullmatch(version), "Invalid model version")
    ref_hash = digest(path.read_bytes())
    view = SchemaView(str(path))
    require(str(view.schema.version) == version and not view.schema.imports and view.schema.slots,
            "Expected canonical Reference schema, not derived FDP")
    classes = set(view.all_classes())
    require(classes and all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", n) for n in classes),
            "Invalid class registry")
    return version, ref_hash, classes


def expected_paths(classes):
    views = {"overview.svg", "full.svg"} | {f"classes/{name}.svg" for name in classes}
    return {f"{renderer}/{view}" for renderer in RENDERERS for view in views}


def validate_bundle(directory, version, ref_hash, classes):
    manifest = read_json(directory / "manifest.json")
    require(manifest["manifest_schema_version"] == "1.0.0" and manifest["model_version"] == version,
            "Diagram manifest model version mismatch")
    require(manifest["reference"] == {"path": "dist/linkml/consolidated-reference.yaml", "sha256": ref_hash},
            "Diagram Reference checksum mismatch")
    records = manifest["generated_artifacts"]
    paths = expected_paths(classes)
    require(len(records) == len(paths) and {r["path"] for r in records} == paths,
            "Diagram manifest missing, duplicate or unexpected paths")
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*.svg")}
    require(paths == actual, "Unexpected or missing SVG files")
    for item in records:
        rel = item["path"]
        file = directory / rel
        require(file.is_file() and not file.is_symlink(), f"Missing or symlinked SVG: {rel}")
        data = file.read_bytes()
        require(item["renderer"] == rel.split("/")[0] and item["size_bytes"] == len(data)
                and item["sha256"] == digest(data), f"Diagram artifact drift: {rel}")
    return manifest


def project(root, destination):
    """Only copy after verifying the complete canonical bundle."""
    version, ref_hash, classes = reference(root)
    source = root / BUNDLE
    validate_bundle(source, version, ref_hash, classes)
    target = destination / IMAGES / f"v{version}"
    require(not target.exists(), f"Diagram destination already exists: {target}")
    for rel in sorted(expected_paths(classes)):
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / rel, path)
    shutil.copyfile(source / "manifest.json", target / "manifest.json")
    return target


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "a" and "src/images/diagrams/" in values.get("href", ""):
            self.links.append(values)
        if tag == "img" and ("src/images/diagrams/" in values.get("src", "")
                             or "HRI_metadata_" in values.get("src", "")):
            self.images.append(values)


def verify_links(root, version, classes, *, bundle=None):
    prefix = f"{IMAGES.as_posix()}/v{version}/"
    def normalized(name):
        return re.sub(r"[^a-z0-9]", "", name.lower())
    known = {normalized(n): n for n in classes}
    seen_classes = set()
    seen_links = []
    def verify(path, expected):
        parser = Links()
        parser.feed(path.read_text(encoding="utf-8"))
        require(not parser.images, f"Inline model diagram in {path}")
        actual = [a["href"] for a in parser.links]
        require(len(actual) == len(expected) and set(actual) == expected, f"Missing or unexpected diagram links: {path}")
        for a in parser.links:
            require(a.get("target") == "_blank" and {"noopener", "noreferrer"} <= set(a.get("rel", "").split()),
                    f"Diagram link does not safely open a new tab: {a['href']}")
            require(((bundle / a["href"].removeprefix(prefix)) if bundle else (root / a["href"])).is_file(), f"Broken diagram link: {a['href']}")
        seen_links.extend(actual)
    intro_paths = {prefix + f"{r}/{v}.svg" for r in RENDERERS for v in ("overview", "full")}
    if "Resource" in classes:
        intro_paths |= {prefix + f"{r}/classes/Resource.svg" for r in RENDERERS}
        seen_classes.add("Resource")
    verify(root / INTRO, intro_paths)
    for path in sorted((root / "src/class").glob("class-*.md")):
        name = known.get(normalized(path.stem.removeprefix("class-")))
        require(name is not None and name not in seen_classes, f"Unrecognized/duplicate class section: {path}")
        seen_classes.add(name)
        verify(path, {prefix + f"{r}/classes/{name}.svg" for r in RENDERERS})
    require(seen_classes == classes, "Class diagram links do not cover the Reference model")
    require(set(seen_links) == {prefix + p for p in expected_paths(classes)}, "Diagram link coverage mismatch")
    return len(seen_links)


def check(root, *, expected_version=None, links=True):
    version, ref_hash, classes = reference(root)
    require(expected_version is None or expected_version == version, "Diagram release version mismatch")
    directory = root / BUNDLE
    validate_bundle(directory, version, ref_hash, classes)
    count = verify_links(root / "docs", version, classes, bundle=directory) if links else len(expected_paths(classes))
    print(f"Verified {count} local Reference SVGs, manifest and links.")
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT.parent)
    parser.add_argument("--check", action="store_true", required=True)
    args = parser.parse_args(argv)
    try:
        check(args.root.resolve())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Diagram verification failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
