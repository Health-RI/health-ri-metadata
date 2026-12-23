"""Select, preview, or synchronize the existing LinkML publication pipelines.

All generation happens in scratch. Partial writes are allowed only if every
unselected publication already matches the same source revision.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from . import generate_diagrams as diagrams
from .package_artifacts import package
from . import generate_reference_shacl as reference
from .sync_artifacts import (artifact_paths, manifest_drift, reference_artifact_paths,
                             stale_reference_turtle, stale_turtle)

PIPELINES = ("shacl", "excel", "uml", "html", "reference-shacl")
DIAGRAMS = Path("dist/diagrams")


def group(path: Path) -> str:
    if path.parts[0] == "Core":
        return "shacl"
    if path.parts[0] == "excel":
        return "excel"
    return "shared"


def same(path: Path, data: bytes) -> bool:
    return path.is_file() and not path.is_symlink() and path.read_bytes() == data


def safe_target(root: Path, relative: Path) -> Path:
    target = root / relative
    if not relative.parts or relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Unsafe target: {relative}")
    for parent in (target, *target.parents):
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError(f"Symlinked publication path: {parent}")
    return target


def copy_publications(root: Path, files: dict[Path, bytes]) -> None:
    targets = {safe_target(root, rel): data for rel, data in files.items()}
    for target, data in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def choose_changes(root: Path, publications: dict[Path, tuple[str, bytes]],
                   selected: set[str], *, preview: bool) -> dict[Path, bytes]:
    """Do not publish partial outputs against an inconsistent manifest."""
    if not selected or not selected <= set(PIPELINES):
        raise ValueError("Select one or more local pipelines: " + ", ".join(PIPELINES))
    if preview:
        return {p: data for p, (kind, data) in publications.items() if kind in selected}
    missing = set()
    changed = {}
    for rel, (kind, data) in publications.items():
        dest = safe_target(root, rel)
        if rel in (Path("dist/linkml/release-manifest.json"),
                   Path("dist/linkml") / reference.MANIFEST) and dest.is_file():
            # A patch-level toolchain change alone is not model drift.
            if not manifest_drift(data, dest.read_bytes()):
                continue
        if same(dest, data):
            continue
        if kind not in selected and kind != "shared":
            missing.add(kind)
        else:
            changed[rel] = data
    if missing:
        raise ValueError("Unselected publications would drift; additionally select: "
                         + ", ".join(sorted(missing)))
    return changed


def regenerate(root: Path, output: Path, selected: set[str], *, preview: bool,
               jar: Path | None = None, mmdc: Path | None = None,
               puppeteer: Path | None = None) -> list[Path]:
    root, output = root.resolve(), output.resolve()
    if not selected or not selected <= set(PIPELINES):
        raise ValueError("Select one or more local pipelines: " + ", ".join(PIPELINES))
    if output == root or root in output.parents or output in root.parents:
        raise ValueError("Output directory must be outside the metadata working tree")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Output directory must be absent or empty")
    render = bool({"uml", "html"} & selected) or not preview
    if render and not all((jar, mmdc, puppeteer)):
        raise ValueError("Qualified diagram tools are required for UML/HTML preview or any write")
    with tempfile.TemporaryDirectory(prefix="healthri-regenerate-") as directory:
        tmp = Path(directory)
        publications = {}
        schemas = [root / "schema/health-ri-core.yaml"]
        stale = []
        # Existing previews retain their legacy build path. A Reference-only
        # preview never loads the FDP profile or builds derived-fdp.yaml.
        if not preview or selected - {"reference-shacl"}:
            build = tmp / "package"
            package(root, build)
            schemas.extend((build / "linkml/consolidated-reference.yaml",
                            build / "linkml/derived-fdp.yaml"))
            paths = artifact_paths(build)
            stale.extend(stale_turtle(root, set(paths.values())))
            publications.update({rel: (group(source), (build / source).read_bytes())
                                 for source, rel in paths.items()})
        if not preview or "reference-shacl" in selected:
            build = tmp / "reference"
            reference.package_reference(root, build)
            paths = reference_artifact_paths(build)
            stale.extend(stale_reference_turtle(root, set(paths.values())))
            publications.update({rel: ("reference-shacl", (build / source).read_bytes())
                                 for source, rel in paths.items()})
        # Preview builds also pass schema validation and the published lint policy.
        for schema in schemas:
            subprocess.run(["linkml", "validate", str(schema)], check=True)
            lint = subprocess.check_output(["linkml", "lint", "--config",
                                            str(root / ".linkmllint.yaml"), "--format", "json", str(schema)])
            if json.loads(lint) != []:
                raise ValueError(f"LinkML lint findings on {schema}: {lint.decode()}")
        if stale and not preview:
            raise ValueError(f"Unexpected Turtle files; remove explicitly: {stale}")
        if render:
            # The existing diagram generator checks synchronization, so give it
            # a scratch working tree with the complete newly built package.
            stage = tmp / "model"
            shutil.copytree(root, stage, ignore=shutil.ignore_patterns(
                ".git", ".pytest_cache", "__pycache__", ".venv", "node_modules"))
            copy_publications(stage, {rel: data for rel, (_, data) in publications.items()})
            rendered = tmp / "diagrams"
            manifest = diagrams.build(stage, rendered, jar=jar.resolve(),
                                      mmdc=mmdc.absolute(), puppeteer=puppeteer.resolve())
            expected = {Path(r["path"]) for r in manifest["generated_artifacts"]} | {Path("manifest.json")}
            actual = {p.relative_to(root / DIAGRAMS) for p in (root / DIAGRAMS).rglob("*")
                      if p.is_file() and (p.suffix == ".svg" or p.name == "manifest.json")}
            if actual - expected and not preview:
                raise ValueError(f"Unexpected diagrams; remove explicitly: {sorted(actual - expected)}")
            publications.update({DIAGRAMS / p: ("uml", (rendered / p).read_bytes())
                                 for p in expected})
            if "html" in selected or not preview:
                # The HTML build uses the same scratch Reference export and diagram bundle.
                copy_publications(stage, {rel: data for rel, (kind, data) in publications.items()
                                          if kind == "uml"})
                site = tmp / "site"
                subprocess.run([sys.executable, str(stage / "docs/src/python/build_documentation.py"),
                                "--root", str(stage), "--output-dir", str(site), "--preview"],
                               check=True)
                properties = tmp / "properties"
                subprocess.run([sys.executable, str(stage / "docs/src/python/LinkML_To_Html.py"),
                                "--output-dir", str(properties)], check=True)
                publications.update({Path("docs/src/property") / p.name: ("html", p.read_bytes())
                                     for p in properties.glob("*.html")})
        changes = choose_changes(root, publications, selected, preview=preview)
        # Expose only selected preview files or a complete safe write set.
        output.mkdir(parents=True, exist_ok=True)
        copy_publications(output, changes)
        if preview and "html" in selected:
            shutil.copytree(site, output / "site")
        if not preview:
            copy_publications(root, changes)
        print(f"{'Previewed' if preview else 'Synchronized'} {len(changes)} files: "
              + ", ".join(sorted(selected)))
        return sorted(changes)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--select", choices=PIPELINES, nargs="+", required=True)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--preview", action="store_true")
    modes.add_argument("--write", action="store_true")
    parser.add_argument("--plantuml-jar", type=Path)
    parser.add_argument("--mmdc", type=Path)
    parser.add_argument("--puppeteer-config", type=Path)
    args = parser.parse_args(argv)
    try:
        regenerate(args.root, args.output_dir, set(args.select), preview=args.preview,
                   jar=args.plantuml_jar, mmdc=args.mmdc, puppeteer=args.puppeteer_config)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Regeneration blocked: {exc}\n")


if __name__ == "__main__":
    main()
