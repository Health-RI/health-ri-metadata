# Distribution artifacts

[linkml/](linkml/) contains the generated LinkML exports, existing release manifest and independent Reference SHACL manifest. They are committed for downstream consumers and reproducible releases.

[diagrams/](diagrams/) contains the generated Reference-model SVGs (PlantUML and Mermaid) and their separate manifest.

[excel/Health-RI_Reference.xlsx](excel/Health-RI_Reference.xlsx) is the generated review-only Reference specification (19 class sheets at v2.1.0, namespaces, class registry and vocabulary guidance). It is not the FDP implementation workbook or a source of truth.

Do not edit generated files by hand. Change the appropriate source in [schema/](../schema/), [profiles/](../profiles/) or [vocabularies/](../vocabularies/) and follow the [contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md).
