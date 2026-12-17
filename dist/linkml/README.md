# LinkML distribution

| Generated file | Intended use |
|---|---|
| [consolidated-reference.yaml](consolidated-reference.yaml) | Standalone Reference model with imports resolved; canonical input for documentation and Reference model consumers |
| [derived-fdp.yaml](derived-fdp.yaml) | Standalone model with FDP overrides applied; input for SHACL generation |
| [release-manifest.json](release-manifest.json) | Model version, baseline anchor, toolchain versions, source and artifact paths, byte sizes and SHA-256 checksums; RDF triple counts and meta-SHACL results for generated Turtle files |

Use the Reference export for documentation, never the derived FDP export. The three files are generated together with 28 Core artifacts and must not be edited manually. This README is explanatory documentation, not a generated artifact or manifest entry.

From the repository root, regenerate with `python scripts/linkml_migration/sync_artifacts.py --root . --write` and check for drift with `python scripts/linkml_migration/sync_artifacts.py --root . --check`. See the [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md).
