# Contributing to the Health-RI LinkML model

## Source of truth

The editable model sources are the seven authoritative YAML files:

- `schema/health-ri-core.yaml`, `schema/common.yaml`, `schema/catalogue-model.yaml`, `schema/supporting-entities.yaml`, and `schema/tabular-model.yaml`: Reference model semantics (classes, properties, ranges, cardinality, definitions, and documentation metadata).
- `profiles/fdp.yaml`: FDP cardinality/range overrides, technical SHACL and DASH realization, class registry, and bundle packaging.
- `vocabularies/vocabularies.yaml`: class/property-scoped vocabulary policies, enforcement, and guidance.

The associated editable inputs are the root `.linkmllint.yaml` policy and the two versioned TSV value lists under `Formalisation(shacl)/Core/ValueLists/`. Keep vocabulary checksum/row metadata consistent with the TSV files and their validation contracts.

The original v2.1.0 Excel workbooks and one-time migration tools are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8), not required by the current workflow. Both SHACL distributions, FDP bundles and `Properties.yaml`, `dist/linkml/` exports and manifests, and the [Reference Excel workbook](../../dist/excel/Health-RI_Reference.xlsx) are generated artifacts; never edit these manually.

## Responsibilities and outputs

The **Data Team (DT)** maintains the official Reference schema, semantic requirements, implementation-independent validation and Reference documentation. The **Implementation Team (IT)** maintains FDP-specific adaptations, technical validation, UI settings and publication configuration in `profiles/fdp.yaml`. Shared vocabulary policy must remain separate from FDP-only implementation choices. Both SHACL pipelines remain in this repository.

| Pipeline | Governing model | Output |
|---|---|---|
| Excel (`excel`) | Reference | [dist/excel/Health-RI_Reference.xlsx](../../dist/excel/Health-RI_Reference.xlsx) |
| UML (`uml`) | Reference | [dist/diagrams/](../../dist/diagrams/) |
| Documentation (`html`) | Reference | [docs/src/property/](../../docs/src/property/) and a scratch website preview |
| Reference SHACL (`reference-shacl`) | Canonical Reference modules + existing vocabulary policy | [19 class shapes and combined graph](../../Formalisation%28shacl%29/Reference/) + [Reference manifest](../../dist/linkml/reference-shacl-manifest.json) |
| FDP SHACL (`shacl`, unchanged selector) | Derived FDP model + FDP profile + existing vocabulary policy | [Core/](../../Formalisation%28shacl%29/Core/), including existing pieces, bundles, validation graph and `Properties.yaml` |

Use the [SHACL overview](../../Formalisation%28shacl%29/README.md#which-shapes-should-i-use) to choose between the two independent validation graphs. Reference SHACL neither reads `profiles/fdp.yaml` nor uses `derived-fdp.yaml`. The consolidated Reference export remains the input to the existing documentation workflow; the Reference SHACL generator resolves the canonical modules directly.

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

The default check compares 51 generated artifacts byte-for-byte (31 existing and 20 Reference), rejects unexpected Turtle files, and checks both provenance manifests while tolerating toolchain version metadata differences. The existing 32-output package is unchanged; the independent Reference package has 21 outputs including its own manifest. For an independent package check or synchronization, add `--reference-only` to `--check` or `--write`; use `--legacy-only` for the existing FDP/LinkML/Excel package. Use `--check --strict-manifest-bytes` when reproducing the exact qualified release environment. If the check reports drift, investigate and regenerate from the sources; do not repair generated files by hand.

Regenerate the [Reference diagrams](../../dist/diagrams/) after synchronizing the model, following the [qualified renderer setup](../../scripts/linkml_migration/diagram_tools/README.md). Run its `--write` and `--check` commands and review the SVGs and the separate diagram manifest. Do not edit the diagrams by hand. CI runs both renderer hash-seed checks in a Debian-based container on the Ubuntu runner.

3. Review and commit the source changes and the corresponding generated artifacts together. In the PR, review the resolved SchemaView exports (`dist/linkml/consolidated-reference.yaml` and `dist/linkml/derived-fdp.yaml`) alongside the raw modular YAML diff. Inspect both SHACL distributions, their manifests and FDP packaging differences, explain intended changes to behavior, and update the applicable validation contracts and regression tests when an approved model change alters them.

CI runs the validation, lint, synchronization, and unified tests on pushes and pull requests.

The Excel workbook is regenerated and checked by the same pipeline. It displays the Reference model, including vocabulary guidance, but not FDP-specific constraints; make proposals in a copy if helpful and carry accepted changes into the YAML sources.

For a documentation release, regenerate the local Reference HTML in the same repository using the [documentation guide](../../docs/src/README.md). Never use the derived FDP export for property tables.

## Proposing changes without editing YAML

A spreadsheet may be used for collecting or discussing proposals from non-technical contributors, but it is not an authoritative input or a supported generation bridge. A maintainer translates approved proposals into reviewed YAML changes in Git, regenerates the outputs, and verifies the PR.

## Selectable and automatic regeneration on the fork

See the [Actions workflow guide](../../.github/workflows/README.md) for read-only previews, approved same-repository writeback, setup and safety checks. All five pipelines can be regenerated in the same PR; no separate documentation repository synchronization is needed. The guarded writeback remains disabled until explicitly authorized.

For local, non-writing previews, select any nonempty combination of the five selectors.
The output directory must be absent or empty and outside the repository. For example,
from the repository root with the qualified Python environment active:

```bash
# Independent Reference SHACL preview (includes its manifest; no FDP input).
python -m scripts.linkml_migration.regenerate --root . \
  --output-dir "$(mktemp -d)" --preview --select reference-shacl
# Existing FDP SHACL and Excel previews (separate or combined).
python -m scripts.linkml_migration.regenerate --root . \
  --output-dir "$(mktemp -d)" --preview --select shacl excel
```

Use `--select shacl` for FDP SHACL alone or `--select excel` for Excel alone.
For UML and HTML previews, follow the [qualified renderer setup](../../scripts/linkml_migration/diagram_tools/README.md)
and install the documentation requirements (`python -m pip install . -r docs/src/python/requirements.txt`).
Use the configured `TOOLS` and `PLANTUML_JAR` paths:

```bash
# All five together; omit selectors to preview any subset (e.g. uml or html alone).
python -m scripts.linkml_migration.regenerate --root . \
  --output-dir "$(mktemp -d)" --preview --select excel uml html reference-shacl shacl \
  --plantuml-jar "$PLANTUML_JAR" --mmdc "$TOOLS/node_modules/.bin/mmdc" \
  --puppeteer-config "$TOOLS/puppeteer.json"
```

Commit-mode local regeneration uses `--write` instead of `--preview`, with all
renderer paths. Both SHACL packages, the existing LinkML/Excel outputs, diagrams
and HTML are built and compared first. A partial selection is rejected if any
unselected publication would drift; shared LinkML outputs and the existing shared
manifest are synchronized as needed. The scratch output directory contains the
generated changes. Continue to run the local quality gate before committing.
For independent Reference-only checking or synchronization without this complete-tree
write preflight, use `python scripts/linkml_migration/sync_artifacts.py --root . --reference-only --check`
or replace `--check` with `--write`.
