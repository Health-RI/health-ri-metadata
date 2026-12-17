# Reference LinkML schema

These five files are the authoritative **Reference metadata model** for the Health-RI Core. They describe model semantics, rather than FDP-specific implementation constraints.

| File | Content |
|---|---|
| [health-ri-core.yaml](health-ri-core.yaml) | Entry point importing the three class modules |
| [common.yaml](common.yaml) | Shared prefixes, custom types and reusable slot declarations |
| [catalogue-model.yaml](catalogue-model.yaml) | Resource, Catalog, Dataset, DatasetSeries, Distribution and DataService |
| [supporting-entities.yaml](supporting-entities.yaml) | Ten supporting classes, including Agent, Kind, Identifier, Activity and Checksum |
| [tabular-model.yaml](tabular-model.yaml) | TableGroup, Table and Column |

The root imports the catalogue, supporting-entity and tabular modules. The catalogue module also imports both supporting modules; all three class modules use `common.yaml`, which imports `linkml:types`. The current v2.1.0 model has 19 classes and 165 class–property pairs.

Edit these files for changes to Reference classes, properties, ranges, cardinalities or documentation metadata. FDP-specific realization belongs in [profiles/](../profiles/); vocabulary policy belongs in [vocabularies/](../vocabularies/). The [consolidated Reference schema](../dist/linkml/consolidated-reference.yaml) is a generated export, not an editable source.

See the [contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for regeneration and verification.
