# LinkML pipeline

These scripts are used for regeneration and verification. They read the authoritative [Reference model](../../schema/), [FDP profile](../../profiles/) and [vocabulary policy](../../vocabularies/), with the associated contracts and value lists.

| Script | Purpose |
|---|---|
| [compose_profile.py](compose_profile.py) | Validates the profile and vocabulary contracts, resolves the Reference schema and composes isolated Reference and FDP exports |
| [generate_shacl.py](generate_shacl.py) | Uses the derived FDP model and Health-RI SHACL adapter to generate the existing named FDP class/property shapes |
| [generate_reference_shacl.py](generate_reference_shacl.py) | Resolves the canonical Reference modules directly, uses the shared native generator/adapter utilities and existing vocabulary enforcement, and generates 19 Reference pieces and one combined graph independently of the FDP profile |
| [generate_excel.py](generate_excel.py) | Renders the human-readable Reference workbook from SchemaView and vocabulary guidance |
| [package_artifacts.py](package_artifacts.py) | Builds the unchanged 32-output FDP/LinkML/Excel package, including pieces, bundles, combined graph, configuration, LinkML exports, Excel workbook and release manifest, into an absent or empty output directory |
| [sync_artifacts.py](sync_artifacts.py) | Synchronizes or checks both packages (53 outputs including two manifests); `--reference-only` and `--legacy-only` select either package independently |
| [regenerate.py](regenerate.py) | Unified selectable preview or guarded write for all five publication pipelines |

The LinkML/SHACL/Excel tools run directly from this repository's qualified Python environment; the separate `metadata-automation` package and its legacy Excel/SeMPyRO environment are not required.

Run the following from the repository root using the qualified environment:

```bash
python scripts/linkml_migration/sync_artifacts.py --root . --write
python scripts/linkml_migration/sync_artifacts.py --root . --check
```

The composition, SHACL, Excel, packaging and synchronization scripts accept `--root` and an optional `--schema-dir`. The latter defaults to `Documents/linkml-migration/schemas`; relative contract paths are resolved against `--root`, not the caller's working directory. For example, from a different working directory:

```bash
python /path/to/health-ri-metadata/scripts/linkml_migration/sync_artifacts.py \
  --root /path/to/health-ri-metadata --check
```

The [diagram generator](generate_diagrams.py) renders both PlantUML and Mermaid from the synchronized Reference export. See [renderer setup and commands](diagram_tools/README.md) for its separate `--write` and `--check` workflow.

See the [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for installation, validation, lint and testing.

The one-time v2.1.0 migration tools are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/scripts/linkml_migration). They are not used in the current pipeline.

Use the [five-pipeline regeneration workflow](../../.github/workflows/README.md)
or the [local selectable commands](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md#selectable-and-automatic-regeneration-on-the-fork)
to regenerate FDP SHACL (`shacl`), Reference SHACL (`reference-shacl`), Excel, UML
and HTML individually or together. The HTML pipeline uses the existing scratch
Reference build and generates a full Bikeshed site preview. See the [documentation guide](../../docs/src/README.md).

For Reference SHACL alone, independent of FDP configuration, run:

```bash
python scripts/linkml_migration/generate_reference_shacl.py --root . --output-dir "$(mktemp -d)"
python scripts/linkml_migration/sync_artifacts.py --root . --check --reference-only
```

The standalone generator writes the 20 Turtle files to the specified output
directory. To generate or synchronize the 20 shapes plus the independent provenance
manifest at their repository paths, use `sync_artifacts.py --write --reference-only`;
for a scratch preview including the manifest, use `regenerate.py` with
`--preview --select reference-shacl`.
