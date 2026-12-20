# Contributing to the Health-RI LinkML model

## Source of truth

The editable model sources are the seven authoritative YAML files:

- `schema/health-ri-core.yaml`, `schema/common.yaml`, `schema/catalogue-model.yaml`, `schema/supporting-entities.yaml`, and `schema/tabular-model.yaml`: Reference model semantics (classes, properties, ranges, cardinality, definitions, and documentation metadata).
- `profiles/fdp.yaml`: FDP cardinality/range overrides, technical SHACL and DASH realization, class registry, and bundle packaging.
- `vocabularies/vocabularies.yaml`: class/property-scoped vocabulary policies, enforcement, and guidance.

The associated editable inputs are the root `.linkmllint.yaml` policy and the two versioned TSV value lists under `Formalisation(shacl)/Core/ValueLists/`. Keep vocabulary checksum/row metadata consistent with the TSV files and their validation contracts.

The original v2.1.0 Excel workbooks and one-time migration tools are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8), not required by the current workflow. The Core SHACL pieces, FDP bundles, combined graph, `Properties.yaml`, `dist/linkml/` exports and the [Reference Excel workbook](../../dist/excel/Health-RI_Reference.xlsx) are generated artifacts; never edit these manually.

## Local workflow

The active LinkML pipeline is maintained entirely in this repository; it does not depend on the separate `metadata-automation` repository or its Excel/SeMPyRO environment.

From the repository root, use Python 3.12 and an isolated environment with the qualified dependencies from `pyproject.toml`:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install .
```

1. Edit the appropriate authoritative source(s). Use the [which file should I edit?](../../schema/README.md#which-file-should-i-edit) table to choose the right file. Keep Reference semantics separate from FDP overrides and vocabulary policy.
2. Regenerate and verify the complete distribution:

```bash
python scripts/linkml_migration/sync_artifacts.py --root . --write
linkml validate schema/health-ri-core.yaml
linkml validate dist/linkml/consolidated-reference.yaml
linkml validate dist/linkml/derived-fdp.yaml
linkml lint --config .linkmllint.yaml --format json schema/health-ri-core.yaml
linkml lint --config .linkmllint.yaml --format json dist/linkml/consolidated-reference.yaml
linkml lint --config .linkmllint.yaml --format json dist/linkml/derived-fdp.yaml
python scripts/linkml_migration/sync_artifacts.py --root . --check
pytest -v tests
```

The check compares 31 generated artifacts byte-for-byte, rejects unexpected Turtle files, and checks manifest provenance and digests while tolerating toolchain version metadata differences. Use `--check --strict-manifest-bytes` when reproducing the exact qualified release environment. If the check reports drift, investigate and regenerate from the sources; do not repair generated files by hand.

Regenerate the [Reference diagrams](../../dist/diagrams/) after synchronizing the model, following the [qualified renderer setup](../../scripts/linkml_migration/diagram_tools/README.md). Run its `--write` and `--check` commands and review the SVGs and the separate diagram manifest. Do not edit the diagrams by hand. CI runs both renderer hash-seed checks in a Debian-based container on the Ubuntu runner.

3. Review and commit the source changes and the corresponding generated artifacts together. In the PR, review the resolved SchemaView exports (`dist/linkml/consolidated-reference.yaml` and `dist/linkml/derived-fdp.yaml`) alongside the raw modular YAML diff. Inspect the SHACL and packaging differences, explain intended changes to behavior, and update the applicable validation contracts and regression tests when an approved model change alters them.

CI runs the validation, lint, synchronization, and unified tests on pushes and pull requests.

The Excel workbook is regenerated and checked by the same pipeline. It displays the Reference model, including vocabulary guidance, but not FDP-specific constraints; make proposals in a copy if helpful and carry accepted changes into the YAML sources.

For a documentation release, coordinate the update in the separate `metadata-documentation` repository using the generated `dist/linkml/consolidated-reference.yaml` and `vocabularies/vocabularies.yaml`, with their source commit and checksums recorded in its `src/linkml/SOURCE.json`. Do not use the derived FDP schema for the Reference property tables.

## Proposing changes without editing YAML

A spreadsheet may be used for collecting or discussing proposals from non-technical contributors, but it is not an authoritative input or a supported generation bridge. A maintainer translates approved proposals into reviewed YAML changes in Git, regenerates the outputs, and verifies the PR.

## Selectable and automatic regeneration on the fork

See the [Actions workflow guide](../../.github/workflows/README.md#linkml-regeneration-and-documentation-synchronization-fork-qualification)
for the proposed fork-only automation, setup and safety checks. Automatic
regeneration commits generated changes to an authorized PR head. After a
merged PR passes CI, documentation synchronization prepares a separate PR
pinned to the resulting Reference revision. Existing read-only checks remain
authoritative.

For a local, non-writing preview of selected publications (output directory
must be outside the repository):

```bash
python -m scripts.linkml_migration.regenerate --root . \
  --output-dir /tmp/healthri-preview --preview --select shacl excel
```

Include `uml` and provide the qualified `--plantuml-jar`, `--mmdc` and
`--puppeteer-config` paths from the renderer setup to preview diagrams.
Commit-mode local regeneration uses `--write` with all renderer paths: the
full package and diagrams are built and compared first, and a partial selection
is rejected if any unselected publication would drift. The scratch output
directory contains the generated changes. Continue to run the local quality
gate before committing.
