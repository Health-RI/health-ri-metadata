"""Synchronize the existing package and independent Reference SHACL publications."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

if __package__:
    from .package_artifacts import EXCEL_FILENAME, SCHEMA_DIR, package
    from . import generate_reference_shacl as reference
else:
    from package_artifacts import EXCEL_FILENAME, SCHEMA_DIR, package
    import generate_reference_shacl as reference

CORE = Path("Formalisation(shacl)/Core")
DIST = Path("dist/linkml")
MANIFEST = Path("release-manifest.json")
MANIFEST_FIELDS = (
    "manifest_schema_version", "model_version", "baseline_anchor_commit",
    "authoritative_sources", "generated_artifacts",
)


def artifact_paths(build: Path) -> dict[Path, Path]:
    """Map all and only the 32 package outputs to repository-relative targets."""
    paths = {}
    for directory, count in (("PiecesShape", 19), ("FairDataPointShape", 7)):
        pieces = sorted((build / "Core" / directory).glob("*.ttl"))
        if len(pieces) != count:
            raise ValueError(f"{directory}: expected {count} generated Turtle files, got {len(pieces)}")
        for piece in pieces:
            paths[piece.relative_to(build)] = CORE / directory / piece.name
    paths.update({
        Path("Core/ValidationShape/HRI-Datamodel-shapes.ttl"):
            CORE / "ValidationShape/HRI-Datamodel-shapes.ttl",
        Path("Core/Properties.yaml"): CORE / "Properties.yaml",
        Path("linkml/consolidated-reference.yaml"): DIST / "consolidated-reference.yaml",
        Path("linkml/derived-fdp.yaml"): DIST / "derived-fdp.yaml",
        Path("excel") / EXCEL_FILENAME: Path("dist/excel") / EXCEL_FILENAME,
        MANIFEST: DIST / MANIFEST,
    })
    actual = {p.relative_to(build) for p in build.rglob("*") if p.is_file()}
    if len(paths) != 32 or set(paths) != actual:
        raise ValueError(f"Unexpected package contents: missing={sorted(set(paths) - actual)}, "
                         f"extra={sorted(actual - set(paths))}")
    return paths


def reference_artifact_paths(build: Path) -> dict[Path, Path]:
    """Map all and only the independent Reference package outputs."""
    pieces = sorted((build / "Reference" / reference.PIECES_DIR).glob("*.ttl"))
    if len(pieces) != 19:
        raise ValueError(f"Expected 19 Reference pieces, got {len(pieces)}")
    paths = {p.relative_to(build): reference.DESTINATION / reference.PIECES_DIR / p.name for p in pieces}
    paths.update({Path("Reference") / reference.COMBINED: reference.DESTINATION / reference.COMBINED,
                  reference.MANIFEST: DIST / reference.MANIFEST})
    actual = {p.relative_to(build) for p in build.rglob("*") if p.is_file()}
    if set(paths) != actual or len(paths) != 21:
        raise ValueError(f"Unexpected Reference package contents: missing={sorted(set(paths) - actual)}, "
                         f"extra={sorted(actual - set(paths))}")
    return paths


def stale_reference_turtle(root: Path, targets: set[Path]) -> list[Path]:
    actual = {p.relative_to(root) for p in (root / reference.DESTINATION).rglob("*.ttl")}
    return sorted(actual - targets)


def stale_turtle(root: Path, targets: set[Path]) -> list[Path]:
    """Do not silently remove unexpected Turtle files; report them before writing."""
    actual = {p.relative_to(root) for directory in ("PiecesShape", "FairDataPointShape")
              for p in (root / CORE / directory).rglob("*.ttl")}
    return sorted(actual - targets)


def manifest_drift(expected: bytes, committed: bytes, *, strict: bool = False) -> list[str]:
    """Allow toolchain version metadata differences only in non-strict mode."""
    if strict:
        return [] if expected == committed else ["manifest bytes differ"]
    try:
        regenerated, current = json.loads(expected), json.loads(committed)
        if not isinstance(current, dict) or set(current) != set(regenerated):
            return ["manifest fields differ"]
        # Compare JSON values without Python's bool/int equality (True == 1).
        problems = [f"manifest field differs: {key}" for key in MANIFEST_FIELDS
                    if json.dumps(current[key], sort_keys=True) != json.dumps(regenerated[key], sort_keys=True)]
        toolchain = current["toolchain"]
        if (not isinstance(toolchain, dict) or set(toolchain) != set(regenerated["toolchain"])
                or not all(isinstance(v, str) and v.strip() for v in toolchain.values())):
            problems.append("invalid manifest toolchain keys or values")
        return problems
    except (ValueError, KeyError, TypeError) as exc:
        return [f"invalid manifest JSON: {exc}"]


def sync(root: Path, *, write: bool = False, strict_manifest_bytes: bool = False,
         schema_dir: Path = SCHEMA_DIR, include_legacy: bool = True,
         include_reference: bool = True) -> None:
    """Finish selected packages and preflight before writing; report all check-mode drift."""
    if write and strict_manifest_bytes:
        raise ValueError("--strict-manifest-bytes is only valid with --check")
    if not (include_legacy or include_reference):
        raise ValueError("Select at least one package")
    root = Path(root).resolve()
    with tempfile.TemporaryDirectory(prefix="healthri-linkml-sync-") as directory:
        builds = []
        problems = []
        if include_legacy:
            build = Path(directory) / "build"
            package(root, build, schema_dir)
            paths = artifact_paths(build)
            builds.append((build, paths))
            problems.extend(f"unexpected Turtle file: {rel}" for rel in stale_turtle(root, set(paths.values())))
        if include_reference:
            build = Path(directory) / "reference"
            reference.package_reference(root, build, schema_dir)
            paths = reference_artifact_paths(build)
            builds.append((build, paths))
            problems.extend(f"unexpected Turtle file: {rel}" for rel in
                            stale_reference_turtle(root, set(paths.values())))
        if write:
            if problems:
                raise ValueError("Artifact sync blocked:\n" + "\n".join(problems))
            # Every selected package is validated before the first copy.
            for build, paths in builds:
                for source, target in paths.items():
                    dest = root / target
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(build / source, dest)
            strict_manifest_bytes = True

        for build, paths in builds:
            for source, target in paths.items():
                dest = root / target
                if not dest.is_file():
                    problems.append(f"missing: {target}")
                    continue
                regenerated, committed = (build / source).read_bytes(), dest.read_bytes()
                if source in (MANIFEST, reference.MANIFEST):
                    problems.extend(f"{target}: {message}" for message in manifest_drift(
                        regenerated, committed, strict=strict_manifest_bytes))
                elif regenerated != committed:
                    problems.append(f"byte drift: {target}")
            if write:
                stale = (stale_turtle(root, set(paths.values())) if MANIFEST in paths
                         else stale_reference_turtle(root, set(paths.values())))
                problems.extend(f"unexpected Turtle file: {rel}" for rel in stale)
        if problems:
            raise ValueError("Artifact drift detected:\n" + "\n".join(problems))
        action = "Wrote and verified" if write else "Verified"
        count = sum(len(paths) for _, paths in builds)
        manifests = len(builds)
        if strict_manifest_bytes:
            print(f"{action} {count}/{count} artifacts byte-for-byte; no stale Turtle files.")
        else:
            print(f"{action} {count-manifests}/{count-manifests} artifact bytes + "
                  f"{manifests} manifest(s); no stale Turtle files.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--schema-dir", type=Path, default=SCHEMA_DIR)
    parser.add_argument("--strict-manifest-bytes", action="store_true")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--legacy-only", action="store_true", help="Existing FDP/LinkML/Excel package only")
    selection.add_argument("--reference-only", action="store_true", help="Independent Reference SHACL package only")
    args = parser.parse_args()
    if args.write and args.strict_manifest_bytes:
        parser.error("--strict-manifest-bytes requires --check")
    try:
        sync(args.root, write=args.write, strict_manifest_bytes=args.strict_manifest_bytes,
             schema_dir=args.schema_dir, include_legacy=not args.reference_only,
             include_reference=not args.legacy_only)
    except (ValueError, OSError) as exc:
        print(f"Artifact synchronization failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
