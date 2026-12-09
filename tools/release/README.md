# Build the curated release ZIP

Install Git and [Hatch](https://hatch.pypa.io/latest/install/) and have a Python version supported by [pyproject.toml](../../pyproject.toml) available. Hatch installs the Markdown parser used for link checks. Git needs read access to the repositories listed in the manifest.

Run this command from the schema repository root to reproduce and verify the v2.1.0 package in a separate directory.

```sh
hatch run python tools/release/build_zip.py --manifest tools/release/manifests/v2.1.0.json --output-dir ../release-verification/v2.1.0
```

The output directory contains `health-ri-metadata-v2.1.0.zip` and `health-ri-metadata-v2.1.0-verification.txt`. The report records the resolved source commits, the mapping and SHA-256 for each member, the ZIP's SHA-256, and any missing internal targets. The builder reads Git blobs in temporary repositories and verifies each ZIP member against those blobs. A successful rerun replaces the generated files for that version in the chosen directory.

## Prepare a manifest for another release

1. Copy [the v2.1.0 manifest](manifests/v2.1.0.json) to a new file under `manifests/`. Set `version` to the release identifier, such as `v2.2.0`, and `zip_date` to the date to record in each ZIP member header, in `YYYY-MM-DD` format.
2. Set each entry under `sources` to the Git HTTPS URL and full lowercase commit SHA for the approved snapshot. For a schema-only release, remove the documentation source and its file mappings.
3. If the release includes documentation, choose the documentation repository commit that contains the published snapshot. Confirm the HTML and assets at that commit, normally under `releases/<version>/`. Map them together so links between the HTML and its images still resolve in the ZIP. Select any accompanying citation and license files from that same commit.
4. Update `files`. Each entry's `source` names a key under `sources`, `path` is relative to that repository's root, and `destination` is the full file path inside the ZIP. For example, the v2.1.0 HTML comes from `releases/v2.1.0/index.html` in the documentation repository and is packaged as `health-ri-metadata-v2.1.0/Documentation/index.html`. Use forward slashes and list each file explicitly.
5. Run the same command with the new manifest and output directory. Review the report before using the ZIP as a release asset.

The link check covers local Markdown links and images and HTML image references, including `srcset`. Relative URLs are resolved from the referencing member, and paths starting with `/` are resolved from the ZIP root. Link fragments and external URLs are outside this check. Missing targets are reported as findings and the selected files are packaged as listed.

## Historical findings for v2.1.0

The published file selection leaves out the repository README logo, the SHACL pipeline templates, and `tests/test_shacl.py`. These omissions account for four missing references in the verification report because two packaged READMEs link to the test file. [Published v2.1.0 ZIP](https://github.com/Health-RI/health-ri-metadata/releases/download/v2.1.0/health-ri-metadata-v2.1.0.zip)
