# Documentation maintainer guide

The model and documentation now share one repository and review process.

| Edit | Source |
|---|---|
| Class/property semantics | [schema/](../../schema/) |
| Vocabulary policy and guidance | [vocabularies.yaml](../../vocabularies/vocabularies.yaml) |
| FDP-only constraints | [fdp.yaml](../../profiles/fdp.yaml); never use for documentation |
| Presentation links | [python/links.json](python/links.json) |
| Narrative and class descriptions | [chapter/](chapter/), [class/](class/) |
| Styles and specification metadata | [table/](table/), [index.bs](../index.bs) |

Generated [property tables](property/) read the local
[consolidated Reference schema](../../dist/linkml/consolidated-reference.yaml)
via SchemaView, checking the [release manifest](../../dist/linkml/release-manifest.json)
and source checksums. No copied YAML, Excel workbook, or separate repository pin
is needed. [Diagrams](../../dist/diagrams/) are generated once and projected into
the site's versioned public image paths; do not edit or copy them into the source.

## Generate property tables and preview a site

Run from the metadata repository root, using Python 3.12:

```bash
python -m pip install . -r docs/src/python/requirements.txt
python docs/src/python/LinkML_To_Html.py --check
python docs/src/python/sync_diagrams.py --check
python docs/src/python/check_version_consistency.py
python -m pytest -o addopts="" -v docs/src/python/tests
python docs/src/python/build_documentation.py --check --output-dir /tmp/healthri-site
```

Open the output's `index.html`. The output is outside the working tree and
contains historical releases and all referenced current images. The builder runs
Bikeshed dry-run and full build, checking local links/anchors. For a changed
model, regenerate all affected model and documentation outputs together via
[the five-pipeline workflow](../../.github/workflows/README.md), or invoke
[regenerate.py](../../scripts/linkml_migration/regenerate.py) with
`--select shacl reference-shacl excel uml html --write` and the qualified renderer options.
Review the diff, not the generated site tree. Narrative-only edits need a
successful site build, with no unrelated output changes.

The existing [release guide](../releases/README.md) explains publication.
The publication artifact is read-only; deployment, PID redirection and archival
require separate approval. See [Bikeshed](https://speced.github.io/bikeshed/)
for authoring conventions.
