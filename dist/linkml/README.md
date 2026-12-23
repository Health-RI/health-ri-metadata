# LinkML distribution

| Generated file | Intended use |
|---|---|
| [consolidated-reference.yaml](consolidated-reference.yaml) | Standalone Reference model with imports resolved; canonical input for documentation and Reference model consumers |
| [derived-fdp.yaml](derived-fdp.yaml) | Standalone model with FDP overrides applied; input for FDP SHACL generation |
| [release-manifest.json](release-manifest.json) | Model version, baseline anchor, toolchain versions, source and artifact paths, byte sizes and SHA-256 checksums; RDF triple counts and meta-SHACL results for generated Turtle files |
| [reference-shacl-manifest.json](reference-shacl-manifest.json) | Independent Reference SHACL provenance: canonical schema and vocabulary source digests, toolchain, and records for the 20 Reference Turtle files; no FDP profile or derived FDP input |

Use the Reference export for documentation, never the derived FDP export. The first three files are generated in the existing 32-output package, together with 28 Core artifacts and the Reference Excel workbook. The Reference generator resolves the canonical schema directly and publishes a separate 21-output package under [Reference](../../Formalisation%28shacl%29/Reference/) and `dist/linkml/reference-shacl-manifest.json`. Do not edit generated files manually. This README is explanatory documentation, not a generated artifact or manifest entry.

From the repository root, regenerate with `python scripts/linkml_migration/sync_artifacts.py --root . --write` and check for drift with `python scripts/linkml_migration/sync_artifacts.py --root . --check`. For an independent check or synchronization, add `--reference-only` or `--legacy-only` to the chosen command. See the [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md).
