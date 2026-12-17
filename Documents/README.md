# Schema documents

Contains documentation on modelling decisions and active LinkML contributor resources.

- [Modelling rationale](modelling-rationale/README.md): release-specific PDFs and publishing instructions.
- [LinkML contributor resources](linkml-migration/): contributor guide and active configuration contracts.

## Model and FDP specifications

The original Reference workbook, FDP-specific workbook and controlled-vocabulary instructions are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/Documents). They are not required for the current model or generation pipeline.

**Single source of truth:** edit the Reference model in [schema/](../schema/), FDP adaptations and packaging in [profiles/fdp.yaml](../profiles/fdp.yaml), and vocabulary policy in [vocabularies/vocabularies.yaml](../vocabularies/vocabularies.yaml). The [distribution LinkML schemas and release manifest](../dist/linkml/) and Core SHACL outputs are generated, not manually maintained. See the [LinkML contributor workflow](linkml-migration/CONTRIBUTING-LINKML.md).

### FDP-specific validation rules

The reference metadata specification and its FDP-oriented implementation have different cardinality requirements for two properties:

| Property | Reference specification | FDP-oriented rule | Rationale |
|---|---|---|---|
| `dcat:dataset` on `dcat:Catalog` | `1..n` (mandatory) | `0..n` | The FDP must allow a catalogue to be created before its datasets are added. Requiring a dataset immediately would create a dependency that prevents the initial creation of the catalogue. |
| `dct:title` on `dcat:Distribution` | `0..n` (recommended) | `1..n` (mandatory) | The FDP requires a title to create and manage a distribution as an independently identifiable resource. |

The FDP profile specifies a cardinality of `0..n` for `dcat:dataset`, and the corresponding SHACL shape does not enforce a minimum count.

Conversely, the FDP-oriented specification makes `dct:title` mandatory for distributions, and the corresponding SHACL shapes enforce this requirement through `sh:minCount 1`.

These adaptations accommodate the FDP reference implementation without changing the requirements of the reference metadata specification.

The FDP profile also contains technical adaptations concerning IRI references, nested SHACL shapes, and DASH viewers and editors. These should be distinguished from the two cardinality changes described above.

The individual class shapes, FDP-specific bundles, and combined validation shapes are all generated from the derived FDP LinkML model and profile, preserving the historical FDP-oriented behavior. Consequently, the combined validation shapes also retain FDP-specific adaptations and should not be treated as an independent SHACL implementation of the reference specification.

See the [core SHACL overview](../Formalisation%28shacl%29/Core/README.md) for the relationships between these SHACL outputs.
