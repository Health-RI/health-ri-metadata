# LinkML pipeline and historical migration tools

## Active generation pipeline

These scripts are used for regeneration and verification. They read the authoritative [Reference model](../../schema/), [FDP profile](../../profiles/) and [vocabulary policy](../../vocabularies/), with the associated contracts and value lists.

| Script | Purpose |
|---|---|
| [compose_profile.py](compose_profile.py) | Validates the profile and vocabulary contracts, resolves the Reference schema and composes isolated Reference and FDP exports |
| [generate_shacl.py](generate_shacl.py) | Uses the derived FDP model and Health-RI SHACL adapter to generate named class/property shapes |
| [package_artifacts.py](package_artifacts.py) | Builds all 31 artifacts, including pieces, bundles, combined graph, configuration, LinkML exports and manifest, into an absent or empty output directory |
| [sync_artifacts.py](sync_artifacts.py) | Synchronizes generated files with committed outputs (`--write`) or reports drift without editing them (`--check`) |

Run the following from the repository root using the qualified environment:

```bash
python scripts/linkml_migration/sync_artifacts.py --root . --write
python scripts/linkml_migration/sync_artifacts.py --root . --check
```

See the [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for installation, validation, lint and testing.

## Historical v2.1.0 migration tools

These scripts retain reproducible migration evidence. They are **not** normal authoring or continuous release-generation steps.

| Script | Purpose |
|---|---|
| [audit_baseline.py](audit_baseline.py) | Initial inventory, baseline hashes and discrepancy audit at the frozen pre-cutover revision; requires the original baseline inputs |
| [probe_linkml_toolchain.py](probe_linkml_toolchain.py) | Empirical qualification of the pinned LinkML toolchain using synthetic models |
| [convert_v210_to_linkml.py](convert_v210_to_linkml.py) | One-time conversion of the frozen v2.1.0 workbook and migration evidence into the YAML sources |
| [audit_completeness.py](audit_completeness.py) | Independent completeness verification against the archived v2.1.0 sources |

Run historical reproduction only against the appropriate frozen baseline or into a disposable output directory. In particular, do not rerun the converter over revised authoritative YAML files: it is intended to reproduce the original v2.1.0 conversion, not to apply model updates. See the [migration records](../../Documents/linkml-migration/) for provenance and verification.
