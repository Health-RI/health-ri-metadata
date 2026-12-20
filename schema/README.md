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

## Which file should I edit?

For routine model changes, edit the module that defines the class or property. `health-ri-core.yaml` is the authoritative entry point: it sets the schema identity, version, prefixes, defaults and imports, but defines no classes or properties. LinkML resolves the imported modules automatically, so ordinary class and property changes do not require editing the entry point.

| Intended change | Where to edit |
|---|---|
| Add a property to Dataset or change a Dataset definition | [catalogue-model.yaml](catalogue-model.yaml) |
| Change an Agent property | [supporting-entities.yaml](supporting-entities.yaml) |
| Change a Column cardinality | [tabular-model.yaml](tabular-model.yaml) |
| Define a reusable slot or custom datatype | [common.yaml](common.yaml) |
| Change a shared property's definition, range or cardinality for one class only | The class's own module (`slot_usage` for a shared slot) |
| Change an FDP-only constraint, editor or packaging rule | [profiles/fdp.yaml](../profiles/fdp.yaml) |
| Change a controlled-vocabulary policy | [vocabularies/vocabularies.yaml](../vocabularies/vocabularies.yaml) |
| Introduce a new schema module | The new module and the appropriate imports, including [health-ri-core.yaml](health-ri-core.yaml) if it is a top-level module |
| Add or change a namespace prefix | Keep the prefix declarations consistent across all five schema modules |
| Prepare a new model version | Update version declarations consistently across all applicable authoritative files, including [health-ri-core.yaml](health-ri-core.yaml) |

After editing the appropriate sources, regenerate the artifacts and run validation, lint and tests as described in the [contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md). If a change affects the FDP profile or vocabulary configuration, update the applicable entries there as well. Never edit generated exports, SHACL files or diagrams by hand.
