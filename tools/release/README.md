# Build the curated release ZIP

Install Git and [Hatch](https://hatch.pypa.io/latest/install/) and have a Python version supported by [pyproject.toml](../../pyproject.toml) available. Hatch installs the Markdown parser used for link checks. Git needs read access to the repositories listed in the manifest.

Run this command from the schema repository root to reproduce and verify the v2.1.0 package in a separate directory.

```sh
hatch run python tools/release/build_zip.py --manifest tools/release/manifests/v2.1.0.toml --output-dir ../release-verification/v2.1.0
```

The output directory contains `health-ri-metadata-v2.1.0.zip` and `health-ri-metadata-v2.1.0-verification.txt`. The report records the resolved source commits, the mapping and SHA-256 for each member, the ZIP's SHA-256, and any missing internal targets. The builder reads Git blobs in temporary repositories and verifies each ZIP member against those blobs. A successful rerun replaces the generated files for that version in the chosen directory.

Use the ZIP and report together after the command succeeds. Use a separate output directory for a rebuild while someone is using the previous outputs. If the process is forcibly terminated during output replacement, rerun it in a fresh output directory to produce a verified pair.

## What the `revision` field means

In each source section, `url` identifies the Git repository and `revision` pins the exact commit to package. Use the full lowercase 40-character commit SHA. When a branch moves forward, a rebuild still reads the files from the pinned commit. The schema and documentation sections each have their own `revision`.

To find a commit's full SHA, open the desired commit on GitHub and copy its commit ID. From a local clone, you can get the SHA for the commit you have checked out with `git rev-parse HEAD`. Set `revision` to the approved commit for each source when preparing a new release.

## Prepare a manifest for another release

1. Copy [the v2.1.0 manifest](manifests/v2.1.0.toml) to a new file under `manifests/`. Set `version` to the release identifier, such as `v2.2.0`, and `zip_date` to an unquoted date in `YYYY-MM-DD` format. Set `archive_root` to the common folder in the ZIP, or omit it to place destinations at the ZIP root.
2. Set `url` to the Git HTTPS URL and [`revision`](#what-the-revision-field-means) to the approved commit SHA in each source section. For a schema-only release, remove the `[sources.documentation]` section.
3. Edit each source's `include` list using paths relative to that repository's root. Use forward slashes. A file path includes that file. A folder path includes every committed file underneath it and preserves the subfolders. A trailing `/` requires the source path to be a folder.
4. If the release includes documentation, choose the documentation commit that contains its published snapshot. Check the contents under `releases/<version>/` before selecting the whole folder. Map the snapshot and its images together so the HTML's relative image links still resolve in the ZIP. Select the citation and license from the same commit.
5. Run the same command with the new manifest and output directory. Review the expanded file inventory and the link findings before using the ZIP as a release asset.

A plain entry such as `"README.md"` keeps the source path inside the archive root. To rename a file or move a folder, use an entry such as `{ path = "releases/v2.1.0/", destination = "Documentation" }`. This puts the snapshot's `index.html` at `health-ri-metadata-v2.1.0/Documentation/index.html` and keeps its images under `Documentation/src/images/`.

The builder checks that each file or folder exists at its pinned commit. Overlapping selections of the same source file and ZIP destination produce one member. If different source files map to the same destination, the build reports both paths and stops.

The builder fetches the complete snapshot at each pinned commit into a temporary Git repository. The download and temporary disk usage depend on all files at those commits. Each Git command has a two-minute timeout. A selected Git LFS pointer causes the build to stop with the affected path.

The link check covers local Markdown links and images and HTML image references, including `srcset`. Relative URLs are resolved from the referencing member, and paths starting with `/` are resolved from the ZIP root. Link fragments and external URLs are outside this check. Missing targets are reported as findings and the selected files are packaged as listed.

## Run the builder tests

From the repository root, run `hatch run pytest tests/test_release_zip.py`. The tests use temporary local Git repositories and exercise the same command that builds release packages.

## Historical findings for v2.1.0

The published file selection leaves out the repository README logo, the SHACL pipeline templates, and `tests/test_shacl.py`. These omissions account for four missing references in the verification report because two packaged READMEs link to the test file. [Published v2.1.0 ZIP](https://github.com/Health-RI/health-ri-metadata/releases/download/v2.1.0/health-ri-metadata-v2.1.0.zip)
