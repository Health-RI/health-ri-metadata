# Schema documents

Contains documentation on modelling decisions and active LinkML contributor resources.

- [Modelling rationale](modelling-rationale/README.md): release-specific PDFs and publishing instructions.
- [LinkML contributor resources](linkml-migration/): contributor guide and active configuration contracts.

## Model and FDP specifications

The original Reference workbook, FDP-specific workbook and controlled-vocabulary instructions are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/Documents). They are not required for the current model or generation pipeline.

**Single source of truth:** edit the Reference model in [schema/](../schema/), FDP adaptations and packaging in [profiles/fdp.yaml](../profiles/fdp.yaml), and vocabulary policy in [vocabularies/vocabularies.yaml](../vocabularies/vocabularies.yaml). The [distribution LinkML schemas and provenance manifests](../dist/linkml/) and both SHACL distributions are generated, not manually maintained. See the [LinkML contributor workflow](linkml-migration/CONTRIBUTING-LINKML.md).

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

The existing class shapes, FDP bundles and combined graph under `Formalisation(shacl)/Core/` preserve the historical FDP-oriented behavior. The separate Reference distribution under `Formalisation(shacl)/Reference/` is generated from the canonical Reference LinkML model and existing vocabulary policy without applying `profiles/fdp.yaml`. Its combined graph enforces the Reference cardinalities above.

See the [SHACL overview](../Formalisation%28shacl%29/README.md#which-shapes-should-i-use) for selecting a validation distribution and the [core overview](../Formalisation%28shacl%29/Core/README.md) for FDP packaging.
