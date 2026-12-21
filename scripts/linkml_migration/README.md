# LinkML pipeline

These scripts are used for regeneration and verification. They read the authoritative [Reference model](../../schema/), [FDP profile](../../profiles/) and [vocabulary policy](../../vocabularies/), with the associated contracts and value lists.

| Script | Purpose |
|---|---|
| [compose_profile.py](compose_profile.py) | Validates the profile and vocabulary contracts, resolves the Reference schema and composes isolated Reference and FDP exports |
| [generate_shacl.py](generate_shacl.py) | Uses the derived FDP model and Health-RI SHACL adapter to generate named class/property shapes |
| [generate_excel.py](generate_excel.py) | Renders the human-readable Reference workbook from SchemaView and vocabulary guidance |
| [package_artifacts.py](package_artifacts.py) | Builds all 32 artifacts, including pieces, bundles, combined graph, configuration, LinkML exports, Excel workbook and manifest, into an absent or empty output directory |
| [sync_artifacts.py](sync_artifacts.py) | Synchronizes generated files with committed outputs (`--write`) or reports drift without editing them (`--check`) |

The five LinkML/SHACL/Excel tools run directly from this repository's qualified Python environment; the separate `metadata-automation` package and its legacy Excel/SeMPyRO environment are not required.

Run the following from the repository root using the qualified environment:

```bash
python scripts/linkml_migration/sync_artifacts.py --root . --write
python scripts/linkml_migration/sync_artifacts.py --root . --check
```

The five LinkML/SHACL/Excel scripts accept `--root` and an optional `--schema-dir`. The latter defaults to `Documents/linkml-migration/schemas`; relative contract paths are resolved against `--root`, not the caller's working directory. For example, from a different working directory:

```bash
python /path/to/health-ri-metadata/scripts/linkml_migration/sync_artifacts.py \
  --root /path/to/health-ri-metadata --check
```

The [diagram generator](generate_diagrams.py) renders both PlantUML and Mermaid from the synchronized Reference export. See [renderer setup and commands](diagram_tools/README.md) for its separate `--write` and `--check` workflow.

See the [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for installation, validation, lint and testing.

The one-time v2.1.0 migration tools are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/scripts/linkml_migration). They are not used in the current pipeline.

Use the [four-pipeline regeneration workflow](../../.github/workflows/README.md)
to regenerate SHACL, Excel, UML and HTML together. The HTML pipeline uses
the same scratch Reference build and generates a full Bikeshed site preview.
See the [documentation guide](../../docs/src/README.md).
