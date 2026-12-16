# Phase 1 Excel-to-LinkML mapping specification

Baseline: upstream Health-RI/health-ri-metadata develop a0643906a3f6f234d0fad6f39b44069b6edce91c; tag v2.1.0 c61ccb2415eeb4b1a803b05c3faacd4e4474e308 is NOT the equivalence target. Step 1A [manifest](phase-1-baseline-manifest.json), [inventory](phase-1-workbook-inventory.json), [audit](phase-1-shacl-discrepancy-audit.md) and [Step 1B qualification](phase-1-toolchain-qualification.md) are normative evidence. Design only; no implementation files in this step.

## 1. Authority, naming and modular layout

Reference workbook is the semantic authority; FDP workbook supplies the 56 cell changes (52 range/node/DASH changes over 13 pairs + four requirement/cardinality changes over two pairs); committed SHACL is the exact FDP realization target, including D01–D09 and five template differences. No copying stale templates over committed shapes. Schema IDs below are proposed stable identifiers for the migration (not newly published resolvable URLs). Every module uses version 2.1.0, default_prefix hrishapes, default_range string, the identical published 25 prefixes plus linkml: https://w3id.org/linkml/. Relative imports omit .yaml; no circular module imports. No implicit Resource inheritance, identifiers, tree_root container or additional properties: the 19 sheet classes are the entire class set.

| File under schema/ | id | name | Imports (ordered) |
| --- | --- | --- | --- |
| health-ri-core.yaml | https://w3id.org/health-ri/linkml/health-ri-core | health-ri-core | ["catalogue-model", "supporting-entities", "tabular-model"] |
| common.yaml | https://w3id.org/health-ri/linkml/common | common | ["linkml:types"] |
| catalogue-model.yaml | https://w3id.org/health-ri/linkml/catalogue-model | catalogue-model | ["common"] |
| supporting-entities.yaml | https://w3id.org/health-ri/linkml/supporting-entities | supporting-entities | ["common"] |
| tabular-model.yaml | https://w3id.org/health-ri/linkml/tabular-model | tabular-model | ["common"] |

Common holds shared slots/types, no classes; cross-module class ranges in class modules resolve in the root closure, not by adding cyclic sibling imports. Validate/lint the five-file model via the root closure and consolidated export; a disconnected leaf is not a standalone complete schema. All class titles below are verified against actual NodeShape labels, not inferred from sheet labels. Class URI uses the external ontology name, while workbook class_URI preserves local names in non-SHACL annotation source_class_uri.

| Canonical LinkML class | Workbook sheet | Module | class_uri | Exact NodeShape label | Pairs |
| --- | --- | --- | --- | --- | --- |
| Resource | Resource | catalogue-model.yaml | dcat:Resource | "Resource"@en | 0 |
| Dataset | Dataset | catalogue-model.yaml | dcat:Dataset | "Dataset"@en | 55 |
| Catalog | Catalogue | catalogue-model.yaml | dcat:Catalog | "Catalog"@en | 19 |
| Agent | Agent | supporting-entities.yaml | foaf:Agent | "Agent"@en | 8 |
| Kind | Kind | supporting-entities.yaml | vcard:Kind | "Kind"@en | 3 |
| Distribution | Distribution | catalogue-model.yaml | dcat:Distribution | "Distribution"@en | 23 |
| DatasetSeries | DatasetSeries | catalogue-model.yaml | dcat:DatasetSeries | "DatasetSeries"@en | 10 |
| DataService | DataService | catalogue-model.yaml | dcat:DataService | "DataService"@en | 22 |
| Identifier | adms_Identifier | supporting-entities.yaml | adms:Identifier | "Identifier"@en | 2 |
| PeriodOfTime | PeriodOfTime | supporting-entities.yaml | dct:PeriodOfTime | "PeriodOfTime"@en | 2 |
| Attribution | Attribution | supporting-entities.yaml | prov:Attribution | "Attribution"@en | 2 |
| Relationship | Relationship | supporting-entities.yaml | dcat:Relationship | "Relationship"@en | 2 |
| QualityCertificate | QualityCertificate | supporting-entities.yaml | dqv:QualityCertificate | "QualityCertificate"@en | 2 |
| Checksum | Checksum | supporting-entities.yaml | spdx:Checksum | "Checksum"@en | 2 |
| TableGroup | TableGroup | tabular-model.yaml | csvw:TableGroup | "TableGroup"@en | 2 |
| Table | Table | tabular-model.yaml | csvw:Table | "Table"@en | 4 |
| Column | Column | tabular-model.yaml | csvw:Column | "Column"@en | 5 |
| Activity | Activity | supporting-entities.yaml | prov:Activity | "Activity"@en | 1 |
| ProvenanceStatement | ProvenanceStatement | supporting-entities.yaml | dct:ProvenanceStatement | "ProvenanceStatement"@en | 1 |

### Published prefixes (25, unchanged)

| Prefix | Namespace |
| --- | --- |
| adms | http://www.w3.org/ns/adms# |
| csvw | http://www.w3.org/ns/csvw# |
| dash | http://datashapes.org/dash# |
| dcat | http://www.w3.org/ns/dcat# |
| dcatap | http://data.europa.eu/r5r/ |
| dct | http://purl.org/dc/terms/ |
| dpv | https://w3id.org/dpv# |
| dqv | http://www.w3.org/ns/dqv# |
| eli | http://data.europa.eu/eli/ontology# |
| foaf | http://xmlns.com/foaf/0.1/ |
| healthdcatap | http://healthdataportal.eu/ns/health# |
| hri | https://w3id.org/health-ri/metadata-vocabulary# |
| owl | http://www.w3.org/2002/07/owl# |
| rdf | http://www.w3.org/1999/02/22-rdf-syntax-ns# |
| rdfs | http://www.w3.org/2000/01/rdf-schema# |
| sh | http://www.w3.org/ns/shacl# |
| skos | http://www.w3.org/2004/02/skos/core# |
| spdx | http://spdx.org/rdf/terms# |
| vcard | http://www.w3.org/2006/vcard/ns# |
| xsd | http://www.w3.org/2001/XMLSchema# |
| edam | http://edamontology.org/ |
| oa | http://www.w3.org/ns/oa# |
| prov | http://www.w3.org/ns/prov# |
| schema | https://schema.org/ |
| hrishapes | http://data.health-ri.nl/core/p2/ |

## 2. Complete workbook column contract

Read property rows only where Property URI exists (inventory property_rows); do not infer rows from dimensions or continuation cells. Text cells are strings, numeric cardinality 1 is the integer form of 1..1, independent flags are booleans. Null/empty cells remain absent; preserve nonblank strings exactly except description normalization and explicit structural parsing below. No formula evaluation. Use exact workbook headers rather than fixed technical offsets; preserve workbook cell provenance as source_sheet/source_row/source_column where relevant.

| Sheet | Column | Exact header | Destination / rule |
| --- | --- | --- | --- |
| prefixes | 1 | prefix | prefixes map key |
| prefixes | 2 | namespace | prefixes map expanded namespace (cell hyperlink separate documentation metadata) |
| classes | 1 | sheet_name | class registry sheet_name; canonical name from class_URI |
| classes | 2 | description | ClassDefinition.description if non-empty; baseline all blank, omit |
| classes | 3 | class_URI | annotations.source_class_uri; canonical local name; shape namespace in profile |
| classes | 4 | SHACL_target_ontology_name | ClassDefinition.class_uri (external targetClass) |
| classes | 5 | SHACL_independent_class | profile classes.independent_fdp_class; blank false, true exactly seven |
| classes | 6 | SeMPyRO_inherits_from | reserved, leave unpopulated |
| classes | 7 | SeMPyRO_import_classes | reserved, leave unpopulated |
| classes | 8 | SeMPyRO_annotations_ontology | reserved, leave unpopulated |
| classes | 9 | SeMPyRO_annotations_IRI | reserved, leave unpopulated |
| classes | 10 | SeMPyRO_add_rdf_model | reserved, leave unpopulated |

| Common column (all 19 sheets) | Exact header | Destination / transformation |
| --- | --- | --- |
| 1 | Property label | SlotDefinition.title, exact English text |
| 2 | Definition | SlotDefinition.description, strip leading/trailing whitespace only (R09) |
| 3 | Property URI | SlotDefinition.slot_uri expanded IRI + annotations.property_curie exact CURIE |
| 4 | Controlled vocabulary (if applicable) | vocabulary registry workbook_text, sources + continuation rows; Reference documentation resolves by class/CURIE |
| 5 | Usage note | annotations.usage_note exact text; not SHACL description |
| 6 | Requirement level | required/recommended; annotations.requirement_level exact text; FDP override |
| 7 | Range | range + annotations.conceptual_range and conceptual_range_curie; FDP range override |
| 8 | Cardinality | required/multivalued, min/max; annotations.source_cardinality exact lexical (convert numeric 1 to string 1); FDP override |
| 9 | History (same as v1, changed from v1, new) | annotations.modelling_history exact nonblank text |
| 10 | Source of constraint (HealthDCAT-AP, DCAT-AP NL) | annotations.constraint_source exact nonblank text |
| 11 | CKAN dataset field | annotations.ckan_field exact nonblank text |

#### Exact per-sheet technical/instance columns (same headers in both workbooks)

**Resource** (0 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value | omit archived instance-input / column instruction |
| 13 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 14 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 15 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 16 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 17 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 18 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 19 | SeMPyRO_rdf_term | reserved, omit blank |
| 20 | SeMPyRO_rdf_type | reserved, omit blank |
| 21 | SeMPyRO_range | reserved, omit blank |

**Dataset** (55 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Values for Dataset A | omit archived instance-input / column instruction |
| 13 | Values for Dataset B | omit archived instance-input / column instruction |
| 14 | Values for Dataset C | omit archived instance-input / column instruction |
| 15 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 16 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 17 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 18 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 19 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 20 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 21 | FDP_resources | profile packaging.resources exact resource name; key class/CURIE |
| 22 | SeMPyRO_rdf_term | reserved, omit blank |
| 23 | SeMPyRO_rdf_type | reserved, omit blank |
| 24 | SeMPyRO_range | reserved, omit blank |
| 25 | (blank) | ignore trailing blank |
| 26 | (blank) | ignore trailing blank |
| 27 | (blank) | ignore trailing blank |
| 28 | (blank) | ignore trailing blank |
| 29 | (blank) | ignore trailing blank |
| 30 | (blank) | ignore trailing blank |
| 31 | (blank) | ignore trailing blank |
| 32 | (blank) | ignore trailing blank |
| 33 | (blank) | ignore trailing blank |
| 34 | (blank) | ignore trailing blank |
| 35 | (blank) | ignore trailing blank |
| 36 | (blank) | ignore trailing blank |
| 37 | (blank) | ignore trailing blank |
| 38 | (blank) | ignore trailing blank |
| 39 | (blank) | ignore trailing blank |
| 40 | (blank) | ignore trailing blank |
| 41 | (blank) | ignore trailing blank |
| 42 | (blank) | ignore trailing blank |
| 43 | (blank) | ignore trailing blank |
| 44 | (blank) | ignore trailing blank |
| 45 | (blank) | ignore trailing blank |
| 46 | (blank) | ignore trailing blank |
| 47 | (blank) | ignore trailing blank |
| 48 | (blank) | ignore trailing blank |
| 49 | (blank) | ignore trailing blank |
| 50 | (blank) | ignore trailing blank |
| 51 | (blank) | ignore trailing blank |
| 52 | (blank) | ignore trailing blank |

**Catalogue** (19 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Values for Catalogue A | omit archived instance-input / column instruction |
| 13 | Values for Catalogue B | omit archived instance-input / column instruction |
| 14 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 15 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 16 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 17 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 18 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 19 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 20 | SeMPyRO_rdf_term | reserved, omit blank |
| 21 | SeMPyRO_rdf_type | reserved, omit blank |
| 22 | SeMPyRO_range | reserved, omit blank |

**Agent** (8 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: Creator (Catalogue A) | omit archived instance-input / column instruction |
| 13 | Value: Publisher (Catalogue A) | omit archived instance-input / column instruction |
| 14 | Value: Creator (Dataset A) | omit archived instance-input / column instruction |
| 15 | Value: Publisher (Dataset A) | omit archived instance-input / column instruction |
| 16 | Value: Creator (Dataset B) | omit archived instance-input / column instruction |
| 17 | Value: Publisher (Dataset B) | omit archived instance-input / column instruction |
| 18 | Value: Creator (Dataset C) | omit archived instance-input / column instruction |
| 19 | Value: Publisher (Dataset C) | omit archived instance-input / column instruction |
| 20 | Value: Creator (_____) | omit archived instance-input / column instruction |
| 21 | Value: Publisher (_____) | omit archived instance-input / column instruction |
| 22 | Add more columns if you need to describe additional instances of foaf:Agent for creators/publishers/qualifiedAttribution of additional classes (additional instances of Dataset, DatasetSeries, DataService or Catalogue). | omit archived instance-input / column instruction |
| 23 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 24 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 25 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 26 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 27 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 28 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 29 | SeMPyRO_rdf_term | reserved, omit blank |
| 30 | SeMPyRO_rdf_type | reserved, omit blank |
| 31 | SeMPyRO_range | reserved, omit blank |

**Kind** (3 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: Contact Point (Catalogue A) | omit archived instance-input / column instruction |
| 13 | Value: Contact Point (Dataset A) | omit archived instance-input / column instruction |
| 14 | Value: Contact Point (Dataset B) | omit archived instance-input / column instruction |
| 15 | Value: Contact Point (Dataset C) | omit archived instance-input / column instruction |
| 16 | Value: Contact Point (____) | omit archived instance-input / column instruction |
| 17 | Add more columns if you need to describe additional instances of vcard:Kind for contact points of additional classes (additional instances of Dataset, DatasetSeries, DataService or Catalogue). | omit archived instance-input / column instruction |
| 18 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 19 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 20 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 21 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 22 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 23 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 24 | SeMPyRO_rdf_term | reserved, omit blank |
| 25 | SeMPyRO_rdf_type | reserved, omit blank |
| 26 | SeMPyRO_range | reserved, omit blank |

**Distribution** (23 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Values for Distribution 1 | omit archived instance-input / column instruction |
| 13 | Values for Distribution 2 | omit archived instance-input / column instruction |
| 14 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 15 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 16 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 17 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 18 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 19 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 20 | FDP_resources | profile packaging.resources exact resource name; key class/CURIE |
| 21 | SeMPyRO_rdf_term | reserved, omit blank |
| 22 | SeMPyRO_rdf_type | reserved, omit blank |
| 23 | SeMPyRO_range | reserved, omit blank |

**DatasetSeries** (10 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Values for Dataset Series | omit archived instance-input / column instruction |
| 13 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 14 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 15 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 16 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 17 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 18 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 19 | SeMPyRO_rdf_term | reserved, omit blank |
| 20 | SeMPyRO_rdf_type | reserved, omit blank |
| 21 | SeMPyRO_range | reserved, omit blank |

**DataService** (22 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Values for Data Service | omit archived instance-input / column instruction |
| 13 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 14 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 15 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 16 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 17 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 18 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 19 | SeMPyRO_rdf_term | reserved, omit blank |
| 20 | SeMPyRO_rdf_type | reserved, omit blank |
| 21 | SeMPyRO_range | reserved, omit blank |

**adms_Identifier** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value for Other Identifier (Dataset A) | omit archived instance-input / column instruction |
| 13 | Value for Other Identifier (Dataset B) | omit archived instance-input / column instruction |
| 14 | Value for Other Identifier (Dataset C) | omit archived instance-input / column instruction |
| 15 | Add more columns if you need to describe additional instances of adms:Identifier for other identifiers of additional classes (additional instances of Dataset or DataService). | omit archived instance-input / column instruction |
| 16 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 17 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 18 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 19 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 20 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 21 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 22 | SeMPyRO_rdf_term | reserved, omit blank |
| 23 | SeMPyRO_rdf_type | reserved, omit blank |
| 24 | SeMPyRO_range | reserved, omit blank |

**PeriodOfTime** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: Retention Period (Dataset A) | omit archived instance-input / column instruction |
| 13 | Value: Temporal Coverage (Dataset A) | omit archived instance-input / column instruction |
| 14 | Value: Retention Period (Dataset B) | omit archived instance-input / column instruction |
| 15 | Value: Temporal Coverage (Dataset B) | omit archived instance-input / column instruction |
| 16 | Value: Retention Period (Dataset C) | omit archived instance-input / column instruction |
| 17 | Value: Temporal Coverage (Dataset C) | omit archived instance-input / column instruction |
| 18 | Add more columns if you need to describe additional instances of dct:PeriodOfTime for other retention periods or temporal coverage of additional classes (additional instances of Catalogue, Dataset, Distribution or Dataset Series). | omit archived instance-input / column instruction |
| 19 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 20 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 21 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 22 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 23 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 24 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 25 | SeMPyRO_rdf_term | reserved, omit blank |
| 26 | SeMPyRO_rdf_type | reserved, omit blank |
| 27 | SeMPyRO_range | reserved, omit blank |

**Attribution** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: qualified attribution (Dataset A) | omit archived instance-input / column instruction |
| 13 | Value: qualified attribution (Dataset B) | omit archived instance-input / column instruction |
| 14 | Value: qualified attribution (Dataset C) | omit archived instance-input / column instruction |
| 15 | Add more columns if you need to describe additional instances of prov:Attribution for qualified Attribution of additional classes (additional instances of Dataset). | omit archived instance-input / column instruction |
| 16 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 17 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 18 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 19 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 20 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 21 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 22 | SeMPyRO_rdf_term | reserved, omit blank |
| 23 | SeMPyRO_rdf_type | reserved, omit blank |
| 24 | SeMPyRO_range | reserved, omit blank |

**Relationship** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: qualified relation (Dataset A) | omit archived instance-input / column instruction |
| 13 | Value: qualified relation (Dataset B) | omit archived instance-input / column instruction |
| 14 | Value: qualified relation (Dataset C) | omit archived instance-input / column instruction |
| 15 | Add more columns if you need to describe additional instances of dcat:Relation for qualified Relation of additional classes (additional instances of Dataset). | omit archived instance-input / column instruction |
| 16 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 17 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 18 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 19 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 20 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 21 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 22 | SeMPyRO_rdf_term | reserved, omit blank |
| 23 | SeMPyRO_rdf_type | reserved, omit blank |
| 24 | SeMPyRO_range | reserved, omit blank |

**QualityCertificate** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: quality annotation (Dataset A) | omit archived instance-input / column instruction |
| 13 | Value: quality annotation (Dataset B) | omit archived instance-input / column instruction |
| 14 | Value: quality annotation (Dataset C) | omit archived instance-input / column instruction |
| 15 | Add more columns if you need to describe additional instances of dqv:QualityCertificate for quality annotation of additional classes (additional instances of Dataset). | omit archived instance-input / column instruction |
| 16 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 17 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 18 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 19 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 20 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 21 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 22 | SeMPyRO_rdf_term | reserved, omit blank |
| 23 | SeMPyRO_rdf_type | reserved, omit blank |
| 24 | SeMPyRO_range | reserved, omit blank |

**Checksum** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: checksum (Distribution 1) | omit archived instance-input / column instruction |
| 13 | Value: checksum (Distribution 2) | omit archived instance-input / column instruction |
| 14 | Add more columns if you need to describe additional instances of spdx:Checksum for checksum of additional classes (additional instances of Distribution). | omit archived instance-input / column instruction |
| 15 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 16 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 17 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 18 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 19 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 20 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 21 | SeMPyRO_rdf_term | reserved, omit blank |
| 22 | SeMPyRO_rdf_type | reserved, omit blank |
| 23 | SeMPyRO_range | reserved, omit blank |

**TableGroup** (2 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: table 1 | omit archived instance-input / column instruction |
| 13 | Value: table 2 | omit archived instance-input / column instruction |
| 14 | Add more columns if you need to describe additional instances of csvw:TableGroup. | omit archived instance-input / column instruction |
| 15 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 16 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 17 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 18 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 19 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 20 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 21 | SeMPyRO_rdf_term | reserved, omit blank |
| 22 | SeMPyRO_rdf_type | reserved, omit blank |
| 23 | SeMPyRO_range | reserved, omit blank |

**Table** (4 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: table 1 | omit archived instance-input / column instruction |
| 13 | Value: table 2 | omit archived instance-input / column instruction |
| 14 | Add more columns if you need to describe additional instances of csvw:Table. | omit archived instance-input / column instruction |
| 15 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 16 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 17 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 18 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 19 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 20 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 21 | SeMPyRO_rdf_term | reserved, omit blank |
| 22 | SeMPyRO_rdf_type | reserved, omit blank |
| 23 | SeMPyRO_range | reserved, omit blank |

**Column** (5 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: column 1 | omit archived instance-input / column instruction |
| 13 | Value: column 2 | omit archived instance-input / column instruction |
| 14 | Add more columns if you need to describe additional instances of csvw:Table. | omit archived instance-input / column instruction |
| 15 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 16 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 17 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 18 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 19 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 20 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 21 | SeMPyRO_rdf_term | reserved, omit blank |
| 22 | SeMPyRO_rdf_type | reserved, omit blank |
| 23 | SeMPyRO_range | reserved, omit blank |

**Activity** (1 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: activity (Dataset A) | omit archived instance-input / column instruction |
| 13 | Value: activity (Dataset B) | omit archived instance-input / column instruction |
| 14 | Value: activity (Dataset C) | omit archived instance-input / column instruction |
| 15 | Add more columns if you need to describe additional instances of prov:Activity. | omit archived instance-input / column instruction |
| 16 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 17 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 18 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 19 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 20 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 21 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 22 | SeMPyRO_rdf_term | reserved, omit blank |
| 23 | SeMPyRO_rdf_type | reserved, omit blank |
| 24 | SeMPyRO_range | reserved, omit blank |

**ProvenanceStatement** (1 pairs)

| Column | Header | Rule |
| --- | --- | --- |
| 12 | Value: provenance (Dataset 1) | omit archived instance-input / column instruction |
| 13 | Value: provenance (Dataset 2) | omit archived instance-input / column instruction |
| 14 | Add more columns if you need to describe additional instances of dct:ProvenanceStatement for provenance of additional classes (additional instances of Dataset). | omit archived instance-input / column instruction |
| 15 | SHACL_sh:node | profile sh:node; FDP committed realization, null means absent |
| 16 | SHACL_dash:viewer | profile dash:viewer exact IRI CURIE |
| 17 | SHACL_dash:editor | profile dash:editor exact committed value (R01/R02 overrides) |
| 18 | SHACL_pattern | profile sh:pattern (13 non-vocabulary); vocab pattern (2 vocabulary); exact RDF lexical value |
| 19 | SHACL_default_value | profile sh:defaultValue absolute IRI; never ifabsent literal |
| 20 | SHACL_sh:uniqueLang | profile sh:uniqueLang boolean true; omit when blank |
| 21 | SeMPyRO_rdf_term | reserved, omit blank |
| 22 | SeMPyRO_rdf_type | reserved, omit blank |
| 23 | SeMPyRO_range | reserved, omit blank |

All 65 instance-input cells and their column instructions are intentionally omitted from the model; Dataset 25–52 are empty and ignored. Info and User Guide: archived drawings/text boxes and embedded JPEG, omit from semantic SSOT, not silently convert to triples. Preserve semantic usage notes and modelling history in annotations; preserve hyperlink display text and targets as per-element annotations.source_links with keyed column names (for vocabulary cells keep sources and instruction links in vocabulary registry). Prefix hyperlinks are documentation-only namespace links, preserve in schema-level annotation prefix_links; no RDF output from any such annotations. Excel-only hyperlink/instance guidance remains archived when attached exclusively to omitted cells. Do not copy blank SeMPyRO fields or unreviewed PR #285/#36 proposals.

Controlled_Vocabularies_Instructions.xlsx / Sheet1 37 data rows; exact keys by column (see vocabulary spec for preserved rows and source links):
| Index | Exact header | Vocabulary instruction field |
| --- | --- | --- |
| 1 | Class | class_label |
| 2 | Property label | property_label |
| 3 | Property | property_curie |
| 4 | Controlled vocabulary | vocabulary |
| 5 | Description of controlled vocabulary | description |
| 6 | Example | example |
| 7 | RDF example | rdf_example |
| 8 | Alternative view for EU authority tables | alternative_view |

G15 and D18 review comments intentionally omitted (not approved requirements); exact text and rationale in exit checklist. All 37 instruction rows and non-comment hyperlinks preserved; resolve aliases Catalog/Dataset Series/Data Service to canonical class keys. Examples are documentation, not data constraints.

## 3. Slot identity, collision handling and pair-specific metadata

Exact primary key is (canonical class name, exact workbook property CURIE), case-sensitive. Expand prefix using the 25-entry registry (split at first colon; concatenate namespace and local); do not derive CURIE from RDFLib namespace guessing or normalize aliases. deterministic internal slot name = lower-case prefix + underscore + local name split at lower/digit-to-upper boundary, non-alphanumeric runs replaced by underscore, lowercase; assert unique across 103 predicates (verified). Shared if predicate occurs in two or more classes: declare one neutral global slot in common with slot_uri and property_curie only; no class-specific cardinalities, range, title/description or metadata at shared definition, and no default inferred meaning. Every using class provides slot_usage with explicit pair-specific title, description, range, required, recommended, multivalued, constraints and annotations (including property_curie); one occurrence uses class-local attributes with same canonical slot name. Do not mix a local and global definition for one predicate. Because slot_usage is treated as an induced slot, materialize merged class-specific copies before applying any FDP override; do not mutate a shared global slot. When a native metamodel field is absent, clear it in effective class-specific slot rather than inherit another class's value. No class property absent in the source may be invented.

All non-SHACL annotations use LinkML annotations mapping (scalar strings or structured values, encode every list/map as JSON text in annotation.value using sorted keys; scalar strings remain strings, exact original strings preserved). Fields: property_curie, source_sheet, source_row, source_cardinality, requirement_level, conceptual_range (exact original Range string), conceptual_range_curie (strip only suffix " (IRI)"), usage_note, modelling_history, constraint_source, ckan_field, source_links. For class annotation source_class_uri, sheet_name; schema prefix_links. Source row is evidence, not primary key. Do not emit annotations as raw RDF. In Track 2, read Reference induced slots and original conceptual_range from annotations, not FDP effective uri. Vocabulary docs join by same pair key; reference workbook column D text preserved in registry, including alternatives. A shared property may have different labels, definitions, range or cardinality in every class; all are explicit per-use.

### Exact 103 predicate-to-slot inventory
| Property CURIE | Internal slot | Use count | Placement |
| --- | --- | --- | --- |
| adms:identifier | adms_identifier | 2 | common + slot_usage |
| adms:sample | adms_sample | 1 | class-local attribute |
| adms:schemaAgency | adms_schema_agency | 1 | class-local attribute |
| adms:status | adms_status | 2 | common + slot_usage |
| adms:versionNotes | adms_version_notes | 1 | class-local attribute |
| csvw:column | csvw_column | 1 | class-local attribute |
| csvw:datatype | csvw_datatype | 1 | class-local attribute |
| csvw:name | csvw_name | 1 | class-local attribute |
| csvw:propertyUrl | csvw_property_url | 1 | class-local attribute |
| csvw:table | csvw_table | 1 | class-local attribute |
| csvw:title | csvw_title | 1 | class-local attribute |
| csvw:url | csvw_url | 1 | class-local attribute |
| dcat:accessService | dcat_access_service | 1 | class-local attribute |
| dcat:accessURL | dcat_access_url | 1 | class-local attribute |
| dcat:byteSize | dcat_byte_size | 1 | class-local attribute |
| dcat:catalog | dcat_catalog | 1 | class-local attribute |
| dcat:compressFormat | dcat_compress_format | 1 | class-local attribute |
| dcat:contactPoint | dcat_contact_point | 4 | common + slot_usage |
| dcat:dataset | dcat_dataset | 1 | class-local attribute |
| dcat:distribution | dcat_distribution | 1 | class-local attribute |
| dcat:downloadURL | dcat_download_url | 1 | class-local attribute |
| dcat:endDate | dcat_end_date | 1 | class-local attribute |
| dcat:endpointDescription | dcat_endpoint_description | 1 | class-local attribute |
| dcat:endpointURL | dcat_endpoint_url | 1 | class-local attribute |
| dcat:hadRole | dcat_had_role | 2 | common + slot_usage |
| dcat:hasVersion | dcat_has_version | 1 | class-local attribute |
| dcat:inSeries | dcat_in_series | 1 | class-local attribute |
| dcat:keyword | dcat_keyword | 3 | common + slot_usage |
| dcat:landingPage | dcat_landing_page | 2 | common + slot_usage |
| dcat:mediaType | dcat_media_type | 1 | class-local attribute |
| dcat:packageFormat | dcat_package_format | 1 | class-local attribute |
| dcat:qualifiedRelation | dcat_qualified_relation | 1 | class-local attribute |
| dcat:servesDataset | dcat_serves_dataset | 1 | class-local attribute |
| dcat:service | dcat_service | 1 | class-local attribute |
| dcat:startDate | dcat_start_date | 1 | class-local attribute |
| dcat:temporalResolution | dcat_temporal_resolution | 2 | common + slot_usage |
| dcat:theme | dcat_theme | 2 | common + slot_usage |
| dcat:themeTaxonomy | dcat_theme_taxonomy | 1 | class-local attribute |
| dcat:version | dcat_version | 1 | class-local attribute |
| dcatap:applicableLegislation | dcatap_applicable_legislation | 5 | common + slot_usage |
| dcatap:availability | dcatap_availability | 1 | class-local attribute |
| dcatap:hvdCategory | dcatap_hvd_category | 1 | class-local attribute |
| dct:accessRights | dct_access_rights | 2 | common + slot_usage |
| dct:accrualPeriodicity | dct_accrual_periodicity | 2 | common + slot_usage |
| dct:alternative | dct_alternative | 1 | class-local attribute |
| dct:conformsTo | dct_conforms_to | 3 | common + slot_usage |
| dct:creator | dct_creator | 3 | common + slot_usage |
| dct:description | dct_description | 6 | common + slot_usage |
| dct:format | dct_format | 2 | common + slot_usage |
| dct:hasPart | dct_has_part | 1 | class-local attribute |
| dct:identifier | dct_identifier | 3 | common + slot_usage |
| dct:isReferencedBy | dct_is_referenced_by | 1 | class-local attribute |
| dct:issued | dct_issued | 4 | common + slot_usage |
| dct:language | dct_language | 4 | common + slot_usage |
| dct:license | dct_license | 3 | common + slot_usage |
| dct:modified | dct_modified | 5 | common + slot_usage |
| dct:provenance | dct_provenance | 1 | class-local attribute |
| dct:publisher | dct_publisher | 4 | common + slot_usage |
| dct:relation | dct_relation | 1 | class-local attribute |
| dct:rights | dct_rights | 3 | common + slot_usage |
| dct:source | dct_source | 1 | class-local attribute |
| dct:spatial | dct_spatial | 4 | common + slot_usage |
| dct:temporal | dct_temporal | 3 | common + slot_usage |
| dct:title | dct_title | 7 | common + slot_usage |
| dct:type | dct_type | 3 | common + slot_usage |
| dpv:hasLegalBasis | dpv_has_legal_basis | 1 | class-local attribute |
| dpv:hasPersonalData | dpv_has_personal_data | 1 | class-local attribute |
| dpv:hasPurpose | dpv_has_purpose | 1 | class-local attribute |
| dqv:hasQualityAnnotation | dqv_has_quality_annotation | 1 | class-local attribute |
| edam:has_topic | edam_has_topic | 1 | class-local attribute |
| foaf:homepage | foaf_homepage | 2 | common + slot_usage |
| foaf:mbox | foaf_mbox | 1 | class-local attribute |
| foaf:name | foaf_name | 1 | class-local attribute |
| foaf:page | foaf_page | 2 | common + slot_usage |
| healthdcatap:analytics | healthdcatap_analytics | 1 | class-local attribute |
| healthdcatap:hasCodeValues | healthdcatap_has_code_values | 1 | class-local attribute |
| healthdcatap:hasCodingSystem | healthdcatap_has_coding_system | 1 | class-local attribute |
| healthdcatap:hasVariables | healthdcatap_has_variables | 1 | class-local attribute |
| healthdcatap:healthTheme | healthdcatap_health_theme | 1 | class-local attribute |
| healthdcatap:maxTypicalAge | healthdcatap_max_typical_age | 1 | class-local attribute |
| healthdcatap:minTypicalAge | healthdcatap_min_typical_age | 1 | class-local attribute |
| healthdcatap:numberOfRecords | healthdcatap_number_of_records | 1 | class-local attribute |
| healthdcatap:numberOfUniqueIndividuals | healthdcatap_number_of_unique_individuals | 1 | class-local attribute |
| healthdcatap:populationCoverage | healthdcatap_population_coverage | 1 | class-local attribute |
| healthdcatap:publishernote | healthdcatap_publishernote | 1 | class-local attribute |
| healthdcatap:publishertype | healthdcatap_publishertype | 1 | class-local attribute |
| healthdcatap:retentionPeriod | healthdcatap_retention_period | 2 | common + slot_usage |
| hri:anatomicalLocationCovered | hri_anatomical_location_covered | 1 | class-local attribute |
| hri:healthConditionOfInterest | hri_health_condition_of_interest | 1 | class-local attribute |
| oa:hasBody | oa_has_body | 1 | class-local attribute |
| oa:hasTarget | oa_has_target | 1 | class-local attribute |
| prov:agent | prov_agent | 1 | class-local attribute |
| prov:qualifiedAttribution | prov_qualified_attribution | 1 | class-local attribute |
| prov:wasGeneratedBy | prov_was_generated_by | 1 | class-local attribute |
| rdfs:label | rdfs_label | 1 | class-local attribute |
| schema:measurementTechnique | schema_measurement_technique | 1 | class-local attribute |
| skos:notation | skos_notation | 1 | class-local attribute |
| spdx:algorithm | spdx_algorithm | 1 | class-local attribute |
| spdx:checksum | spdx_checksum | 1 | class-local attribute |
| spdx:checksumValue | spdx_checksum_value | 1 | class-local attribute |
| vcard:fn | vcard_fn | 1 | class-local attribute |
| vcard:hasEmail | vcard_has_email | 1 | class-local attribute |
| vcard:hasURL | vcard_has_url | 1 | class-local attribute |

## 4. Every distinct observed range (Reference and FDP)

| Range string | Reference count | FDP count | LinkML range | Semantic/SHACL realization |
| --- | --- | --- | --- | --- |
| adms:Identifier | 2 | 2 | Identifier | Modeled class; profile supplies exact nested sh:node and nodeKind |
| csvw:Column | 1 | 1 | Column | Modeled class; profile supplies exact nested sh:node and nodeKind |
| csvw:Table | 1 | 1 | Table | Modeled class; profile supplies exact nested sh:node and nodeKind |
| csvw:TableGroup | 1 | 0 | TableGroup | Modeled class; profile supplies exact nested sh:node and nodeKind |
| csvw:TableGroup (IRI) | 0 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dcat:Catalog | 2 | 0 | Catalog | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dcat:Catalog (IRI) | 0 | 2 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dcat:DataService | 2 | 0 | DataService | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dcat:DataService (IRI) | 0 | 2 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dcat:Dataset | 4 | 0 | Dataset | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dcat:Dataset (IRI) | 0 | 4 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dcat:DatasetSeries | 1 | 0 | DatasetSeries | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dcat:DatasetSeries (IRI) | 0 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dcat:Distribution | 3 | 0 | Distribution | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dcat:Distribution (IRI) | 0 | 3 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dcat:Relationship | 1 | 1 | Relationship | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dct:LicenseDocument (IRI) | 3 | 3 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dct:LinguisticSystem (IRI) | 4 | 4 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dct:Location (IRI) | 4 | 4 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dct:MediaType (IRI) | 3 | 3 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dct:MediaTypeOrExtent (IRI) | 2 | 2 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dct:PeriodOfTime | 5 | 5 | PeriodOfTime | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dct:ProvenanceStatement | 1 | 1 | ProvenanceStatement | Modeled class; profile supplies exact nested sh:node and nodeKind |
| dct:RightsStatement (IRI) | 5 | 5 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dct:Standard (IRI) | 4 | 4 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dpv:LegalBasis (IRI) | 1 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dpv:PersonalData (IRI) | 1 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dpv:Purpose (IRI) | 1 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| dqv:QualityCertificate | 1 | 1 | QualityCertificate | Modeled class; profile supplies exact nested sh:node and nodeKind |
| eli:LegalResource (IRI) | 5 | 5 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| foaf:Agent | 8 | 8 | Agent | Modeled class; profile supplies exact nested sh:node and nodeKind |
| foaf:Document (IRI) | 5 | 5 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| prov:Activity | 1 | 1 | Activity | Modeled class; profile supplies exact nested sh:node and nodeKind |
| prov:Attribution | 1 | 1 | Attribution | Modeled class; profile supplies exact nested sh:node and nodeKind |
| rdfs:Literal | 31 | 31 | rdf_literal | generic literal, strip artificial rdfs:Literal datatype |
| rdfs:Resource (IRI) | 15 | 15 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| skos:Concept (IRI) | 19 | 19 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| skos:ConceptScheme (IRI) | 1 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| spdx:Checksum | 1 | 1 | Checksum | Modeled class; profile supplies exact nested sh:node and nodeKind |
| spdx:ChecksumAlgorithm (IRI) | 1 | 1 | uri | IRI, preserve conceptual external or modeled range annotation; no sh:node |
| vcard:Kind | 4 | 4 | Kind | Modeled class; profile supplies exact nested sh:node and nodeKind |
| xsd:dateTime | 11 | 11 | datetime | retain explicit datatype and Literal nodeKind |
| xsd:duration | 2 | 2 | xml_duration | retain explicit datatype and Literal nodeKind |
| xsd:hexBinary | 1 | 1 | hex_binary | retain explicit datatype and Literal nodeKind |
| xsd:nonNegativeInteger | 5 | 5 | nonnegative_integer | retain explicit datatype and Literal nodeKind |
| xsd:string | 1 | 1 | string | retain explicit datatype and Literal nodeKind |

All modeled classes are registered in §1 (Resource is empty; not every modeled class occurs as a range). Custom types in common: rdf_literal base str URI rdfs:Literal; nonnegative_integer base int URI xsd:nonNegativeInteger; xml_duration base str URI xsd:duration; hex_binary base str URI xsd:hexBinary. Native string and datetime. Do not replace external unmodeled RDF classes with synthetic classes or sh:class. For nested Reference classes use inlined: true; if multivalued, inlined_as_list: true. For IRI range, no inlining. Step 1B proved these flags alone do not control sh:node; profile dictates output. Range count 31 generic literals, 20 explicitly typed. All 13 adaptations listed in profile spec.

| Exact cardinality | Requirement | required | recommended | multivalued | minimum_cardinality | maximum_cardinality | SHACL min/max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 (numeric) | Mandatory | True | False | False | 1 | 1 | 1 / 1 |
| 1..1 | Mandatory | True | False | False | 1 | 1 | 1 / 1 |
| 0..1 | Recommended | False | True | False | omit | 1 | absent / 1 |
| 1..n | Mandatory | True | False | True | 1 | omit | 1 / absent |
| 0..n | Recommended | False | True | True | omit | omit | absent / absent |

Reference/FDP distributions each 22 numeric 1, one 1..1, 49 0..1, 25 1..n, 68 0..n; 48 Mandatory / 117 Recommended. Two opposite overrides cancel counts. Never emit minCount 0 or severity Warning; no other levels observed. Omit unbounded max, explicitly remove stale inherited min/max during relaxation.

## 5. Exact per-pair coverage (165 rows)

| Class | Property CURIE | Reference row | Reference Range | Reference Cardinality / level | FDP Range | FDP Cardinality / level |
| --- | --- | --- | --- | --- | --- | --- |
| Dataset | dct:accessRights | 2 | dct:RightsStatement (IRI) | 1 / Mandatory | dct:RightsStatement (IRI) | 1 / Mandatory |
| Dataset | dct:alternative | 3 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 0..n / Recommended |
| Dataset | healthdcatap:analytics | 4 | dcat:Distribution | 0..n / Recommended | dcat:Distribution (IRI) | 0..n / Recommended |
| Dataset | hri:anatomicalLocationCovered | 5 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | dcatap:applicableLegislation | 6 | eli:LegalResource (IRI) | 1..n / Mandatory | eli:LegalResource (IRI) | 1..n / Mandatory |
| Dataset | healthdcatap:hasCodeValues | 7 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | healthdcatap:hasCodingSystem | 8 | dct:Standard (IRI) | 0..n / Recommended | dct:Standard (IRI) | 0..n / Recommended |
| Dataset | dct:conformsTo | 9 | dct:Standard (IRI) | 0..n / Recommended | dct:Standard (IRI) | 0..n / Recommended |
| Dataset | dcat:contactPoint | 10 | vcard:Kind | 1 / Mandatory | vcard:Kind | 1 / Mandatory |
| Dataset | dct:creator | 11 | foaf:Agent | 1..n / Mandatory | foaf:Agent | 1..n / Mandatory |
| Dataset | dct:description | 12 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Dataset | dcat:distribution | 13 | dcat:Distribution | 0..n / Recommended | dcat:Distribution (IRI) | 0..n / Recommended |
| Dataset | foaf:page | 14 | foaf:Document (IRI) | 0..n / Recommended | foaf:Document (IRI) | 0..n / Recommended |
| Dataset | edam:has_topic | 15 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | dct:accrualPeriodicity | 16 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| Dataset | dct:spatial | 17 | dct:Location (IRI) | 0..n / Recommended | dct:Location (IRI) | 0..n / Recommended |
| Dataset | dcat:hasVersion | 22 | dcat:Dataset | 0..n / Recommended | dcat:Dataset (IRI) | 0..n / Recommended |
| Dataset | hri:healthConditionOfInterest | 23 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | healthdcatap:healthTheme | 24 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | dct:identifier | 25 | rdfs:Literal | 1 / Mandatory | rdfs:Literal | 1 / Mandatory |
| Dataset | dcat:inSeries | 26 | dcat:DatasetSeries | 0..n / Recommended | dcat:DatasetSeries (IRI) | 0..n / Recommended |
| Dataset | dct:isReferencedBy | 27 | rdfs:Resource (IRI) | 0..n / Recommended | rdfs:Resource (IRI) | 0..n / Recommended |
| Dataset | dcat:keyword | 28 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Dataset | dcat:landingPage | 29 | foaf:Document (IRI) | 0..n / Recommended | foaf:Document (IRI) | 0..n / Recommended |
| Dataset | dct:language | 30 | dct:LinguisticSystem (IRI) | 0..n / Recommended | dct:LinguisticSystem (IRI) | 0..n / Recommended |
| Dataset | dpv:hasLegalBasis | 31 | dpv:LegalBasis (IRI) | 0..n / Recommended | dpv:LegalBasis (IRI) | 0..n / Recommended |
| Dataset | healthdcatap:maxTypicalAge | 32 | xsd:nonNegativeInteger | 0..1 / Recommended | xsd:nonNegativeInteger | 0..1 / Recommended |
| Dataset | healthdcatap:minTypicalAge | 33 | xsd:nonNegativeInteger | 0..1 / Recommended | xsd:nonNegativeInteger | 0..1 / Recommended |
| Dataset | schema:measurementTechnique | 34 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | dct:modified | 35 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Dataset | healthdcatap:numberOfRecords | 36 | xsd:nonNegativeInteger | 0..1 / Recommended | xsd:nonNegativeInteger | 0..1 / Recommended |
| Dataset | healthdcatap:numberOfUniqueIndividuals | 37 | xsd:nonNegativeInteger | 0..1 / Recommended | xsd:nonNegativeInteger | 0..1 / Recommended |
| Dataset | adms:identifier | 38 | adms:Identifier | 0..n / Recommended | adms:Identifier | 0..n / Recommended |
| Dataset | dpv:hasPersonalData | 39 | dpv:PersonalData (IRI) | 0..n / Recommended | dpv:PersonalData (IRI) | 0..n / Recommended |
| Dataset | healthdcatap:populationCoverage | 40 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 0..n / Recommended |
| Dataset | dct:provenance | 41 | dct:ProvenanceStatement | 0..n / Recommended | dct:ProvenanceStatement | 0..n / Recommended |
| Dataset | dct:publisher | 42 | foaf:Agent | 1 / Mandatory | foaf:Agent | 1 / Mandatory |
| Dataset | dpv:hasPurpose | 43 | dpv:Purpose (IRI) | 0..n / Recommended | dpv:Purpose (IRI) | 0..n / Recommended |
| Dataset | prov:qualifiedAttribution | 44 | prov:Attribution | 0..n / Recommended | prov:Attribution | 0..n / Recommended |
| Dataset | dcat:qualifiedRelation | 45 | dcat:Relationship | 0..n / Recommended | dcat:Relationship | 0..n / Recommended |
| Dataset | dqv:hasQualityAnnotation | 46 | dqv:QualityCertificate | 0..n / Recommended | dqv:QualityCertificate | 0..n / Recommended |
| Dataset | dct:issued | 47 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Dataset | healthdcatap:retentionPeriod | 48 | dct:PeriodOfTime | 0..1 / Recommended | dct:PeriodOfTime | 0..1 / Recommended |
| Dataset | adms:sample | 49 | dcat:Distribution | 0..n / Recommended | dcat:Distribution (IRI) | 0..n / Recommended |
| Dataset | dct:source | 50 | dcat:Dataset | 0..n / Recommended | dcat:Dataset (IRI) | 0..n / Recommended |
| Dataset | adms:status | 51 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| Dataset | dct:temporal | 52 | dct:PeriodOfTime | 0..n / Recommended | dct:PeriodOfTime | 0..n / Recommended |
| Dataset | dcat:temporalResolution | 53 | xsd:duration | 0..1 / Recommended | xsd:duration | 0..1 / Recommended |
| Dataset | dcat:theme | 54 | skos:Concept (IRI) | 1..n / Mandatory | skos:Concept (IRI) | 1..n / Mandatory |
| Dataset | dct:title | 55 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Dataset | dct:type | 56 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| Dataset | healthdcatap:hasVariables | 57 | csvw:TableGroup | 0..n / Recommended | csvw:TableGroup (IRI) | 0..n / Recommended |
| Dataset | dcat:version | 58 | rdfs:Literal | 0..1 / Recommended | rdfs:Literal | 0..1 / Recommended |
| Dataset | adms:versionNotes | 59 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 0..n / Recommended |
| Dataset | prov:wasGeneratedBy | 60 | prov:Activity | 0..n / Recommended | prov:Activity | 0..n / Recommended |
| Catalog | dcatap:applicableLegislation | 2 | eli:LegalResource (IRI) | 0..n / Recommended | eli:LegalResource (IRI) | 0..n / Recommended |
| Catalog | dcat:catalog | 3 | dcat:Catalog | 0..n / Recommended | dcat:Catalog (IRI) | 0..n / Recommended |
| Catalog | dcat:contactPoint | 4 | vcard:Kind | 1 / Mandatory | vcard:Kind | 1 / Mandatory |
| Catalog | dct:creator | 5 | foaf:Agent | 0..n / Recommended | foaf:Agent | 0..n / Recommended |
| Catalog | dcat:dataset | 6 | dcat:Dataset | 1..n / Mandatory | dcat:Dataset (IRI) | 0..n / Recommended |
| Catalog | dct:description | 7 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Catalog | dct:spatial | 8 | dct:Location (IRI) | 0..n / Recommended | dct:Location (IRI) | 0..n / Recommended |
| Catalog | dct:hasPart | 13 | dcat:Catalog | 0..n / Recommended | dcat:Catalog (IRI) | 0..n / Recommended |
| Catalog | foaf:homepage | 14 | foaf:Document (IRI) | 0..1 / Recommended | foaf:Document (IRI) | 0..1 / Recommended |
| Catalog | dct:language | 15 | dct:LinguisticSystem (IRI) | 0..n / Recommended | dct:LinguisticSystem (IRI) | 0..n / Recommended |
| Catalog | dct:license | 16 | dct:LicenseDocument (IRI) | 0..1 / Recommended | dct:LicenseDocument (IRI) | 0..1 / Recommended |
| Catalog | dct:modified | 17 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Catalog | dct:publisher | 18 | foaf:Agent | 1 / Mandatory | foaf:Agent | 1 / Mandatory |
| Catalog | dct:issued | 19 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Catalog | dct:rights | 20 | dct:RightsStatement (IRI) | 0..1 / Recommended | dct:RightsStatement (IRI) | 0..1 / Recommended |
| Catalog | dcat:service | 21 | dcat:DataService | 0..n / Recommended | dcat:DataService (IRI) | 0..n / Recommended |
| Catalog | dct:temporal | 22 | dct:PeriodOfTime | 0..n / Recommended | dct:PeriodOfTime | 0..n / Recommended |
| Catalog | dcat:themeTaxonomy | 23 | skos:ConceptScheme (IRI) | 0..n / Recommended | skos:ConceptScheme (IRI) | 0..n / Recommended |
| Catalog | dct:title | 24 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Agent | dct:spatial | 2 | dct:Location (IRI) | 0..n / Recommended | dct:Location (IRI) | 0..n / Recommended |
| Agent | foaf:mbox | 3 | rdfs:Resource (IRI) | 1 / Mandatory | rdfs:Resource (IRI) | 1 / Mandatory |
| Agent | dct:identifier | 4 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Agent | foaf:name | 5 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Agent | healthdcatap:publishernote | 6 | rdfs:Literal | 0..1 / Recommended | rdfs:Literal | 0..1 / Recommended |
| Agent | healthdcatap:publishertype | 7 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| Agent | dct:type | 8 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| Agent | foaf:homepage | 9 | rdfs:Resource (IRI) | 1 / Mandatory | rdfs:Resource (IRI) | 1 / Mandatory |
| Kind | vcard:hasURL | 2 | rdfs:Resource (IRI) | 0..n / Recommended | rdfs:Resource (IRI) | 0..n / Recommended |
| Kind | vcard:hasEmail | 3 | rdfs:Resource (IRI) | 1 / Mandatory | rdfs:Resource (IRI) | 1 / Mandatory |
| Kind | vcard:fn | 4 | xsd:string | 0..1 / Recommended | xsd:string | 0..1 / Recommended |
| Distribution | dcat:accessService | 2 | dcat:DataService | 0..1 / Recommended | dcat:DataService (IRI) | 0..1 / Recommended |
| Distribution | dcat:accessURL | 3 | rdfs:Resource (IRI) | 1 / Mandatory | rdfs:Resource (IRI) | 1 / Mandatory |
| Distribution | dcatap:applicableLegislation | 4 | eli:LegalResource (IRI) | 0..n / Recommended | eli:LegalResource (IRI) | 0..n / Recommended |
| Distribution | dcatap:availability | 5 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| Distribution | dcat:byteSize | 6 | xsd:nonNegativeInteger | 0..1 / Recommended | xsd:nonNegativeInteger | 0..1 / Recommended |
| Distribution | spdx:checksum | 7 | spdx:Checksum | 0..1 / Recommended | spdx:Checksum | 0..1 / Recommended |
| Distribution | dcat:compressFormat | 8 | dct:MediaType (IRI) | 0..1 / Recommended | dct:MediaType (IRI) | 0..1 / Recommended |
| Distribution | dct:description | 9 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 0..n / Recommended |
| Distribution | foaf:page | 10 | foaf:Document (IRI) | 0..n / Recommended | foaf:Document (IRI) | 0..n / Recommended |
| Distribution | dcat:downloadURL | 11 | rdfs:Resource (IRI) | 0..1 / Recommended | rdfs:Resource (IRI) | 0..1 / Recommended |
| Distribution | dct:format | 12 | dct:MediaTypeOrExtent (IRI) | 0..1 / Recommended | dct:MediaTypeOrExtent (IRI) | 0..1 / Recommended |
| Distribution | dct:language | 13 | dct:LinguisticSystem (IRI) | 0..n / Recommended | dct:LinguisticSystem (IRI) | 0..n / Recommended |
| Distribution | dct:license | 14 | dct:LicenseDocument (IRI) | 1 / Mandatory | dct:LicenseDocument (IRI) | 1 / Mandatory |
| Distribution | dct:conformsTo | 15 | dct:Standard (IRI) | 0..n / Recommended | dct:Standard (IRI) | 0..n / Recommended |
| Distribution | dcat:mediaType | 16 | dct:MediaType (IRI) | 0..1 / Recommended | dct:MediaType (IRI) | 0..1 / Recommended |
| Distribution | dct:modified | 17 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Distribution | dcat:packageFormat | 18 | dct:MediaType (IRI) | 0..1 / Recommended | dct:MediaType (IRI) | 0..1 / Recommended |
| Distribution | dct:issued | 19 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Distribution | healthdcatap:retentionPeriod | 20 | dct:PeriodOfTime | 0..1 / Recommended | dct:PeriodOfTime | 0..1 / Recommended |
| Distribution | dct:rights | 21 | dct:RightsStatement (IRI) | 0..1 / Recommended | dct:RightsStatement (IRI) | 0..1 / Recommended |
| Distribution | adms:status | 22 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| Distribution | dcat:temporalResolution | 23 | xsd:duration | 0..1 / Recommended | xsd:duration | 0..1 / Recommended |
| Distribution | dct:title | 24 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 1..n / Mandatory |
| DatasetSeries | dcatap:applicableLegislation | 2 | eli:LegalResource (IRI) | 0..n / Recommended | eli:LegalResource (IRI) | 0..n / Recommended |
| DatasetSeries | dcat:contactPoint | 3 | vcard:Kind | 0..n / Recommended | vcard:Kind | 0..n / Recommended |
| DatasetSeries | dct:description | 4 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| DatasetSeries | dct:accrualPeriodicity | 5 | skos:Concept (IRI) | 0..1 / Recommended | skos:Concept (IRI) | 0..1 / Recommended |
| DatasetSeries | dct:spatial | 6 | dct:Location (IRI) | 0..n / Recommended | dct:Location (IRI) | 0..n / Recommended |
| DatasetSeries | dct:modified | 11 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| DatasetSeries | dct:publisher | 12 | foaf:Agent | 0..1 / Recommended | foaf:Agent | 0..1 / Recommended |
| DatasetSeries | dct:issued | 13 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| DatasetSeries | dct:temporal | 14 | dct:PeriodOfTime | 0..n / Recommended | dct:PeriodOfTime | 0..n / Recommended |
| DatasetSeries | dct:title | 15 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| DataService | dct:accessRights | 2 | dct:RightsStatement (IRI) | 1 / Mandatory | dct:RightsStatement (IRI) | 1 / Mandatory |
| DataService | dcatap:applicableLegislation | 3 | eli:LegalResource (IRI) | 0..n / Recommended | eli:LegalResource (IRI) | 0..n / Recommended |
| DataService | dct:conformsTo | 4 | dct:Standard (IRI) | 0..n / Recommended | dct:Standard (IRI) | 0..n / Recommended |
| DataService | dcat:contactPoint | 5 | vcard:Kind | 1 / Mandatory | vcard:Kind | 1 / Mandatory |
| DataService | dct:creator | 6 | foaf:Agent | 0..n / Recommended | foaf:Agent | 0..n / Recommended |
| DataService | dct:rights | 7 | dct:RightsStatement (IRI) | 0..n / Recommended | dct:RightsStatement (IRI) | 0..n / Recommended |
| DataService | dct:description | 8 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| DataService | dcat:endpointDescription | 9 | rdfs:Resource (IRI) | 1 / Mandatory | rdfs:Resource (IRI) | 1 / Mandatory |
| DataService | dcat:endpointURL | 10 | rdfs:Resource (IRI) | 1 / Mandatory | rdfs:Resource (IRI) | 1 / Mandatory |
| DataService | dct:format | 11 | dct:MediaTypeOrExtent (IRI) | 0..n / Recommended | dct:MediaTypeOrExtent (IRI) | 0..n / Recommended |
| DataService | dcatap:hvdCategory | 12 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| DataService | dct:identifier | 13 | rdfs:Literal | 1 / Mandatory | rdfs:Literal | 1 / Mandatory |
| DataService | dcat:keyword | 14 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 0..n / Recommended |
| DataService | dcat:landingPage | 15 | foaf:Document (IRI) | 0..n / Recommended | foaf:Document (IRI) | 0..n / Recommended |
| DataService | dct:language | 16 | dct:LinguisticSystem (IRI) | 0..n / Recommended | dct:LinguisticSystem (IRI) | 0..n / Recommended |
| DataService | dct:license | 17 | dct:LicenseDocument (IRI) | 1 / Mandatory | dct:LicenseDocument (IRI) | 1 / Mandatory |
| DataService | dct:modified | 18 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| DataService | adms:identifier | 19 | adms:Identifier | 0..n / Recommended | adms:Identifier | 0..n / Recommended |
| DataService | dct:publisher | 20 | foaf:Agent | 1 / Mandatory | foaf:Agent | 1 / Mandatory |
| DataService | dcat:servesDataset | 21 | dcat:Dataset | 0..n / Recommended | dcat:Dataset (IRI) | 0..n / Recommended |
| DataService | dcat:theme | 22 | skos:Concept (IRI) | 1..n / Mandatory | skos:Concept (IRI) | 1..n / Mandatory |
| DataService | dct:title | 23 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Identifier | skos:notation | 2 | rdfs:Literal | 1..1 / Mandatory | rdfs:Literal | 1..1 / Mandatory |
| Identifier | adms:schemaAgency | 3 | rdfs:Literal | 0..1 / Recommended | rdfs:Literal | 0..1 / Recommended |
| PeriodOfTime | dcat:endDate | 2 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| PeriodOfTime | dcat:startDate | 3 | xsd:dateTime | 0..1 / Recommended | xsd:dateTime | 0..1 / Recommended |
| Attribution | prov:agent | 2 | foaf:Agent | 0..1 / Recommended | foaf:Agent | 0..1 / Recommended |
| Attribution | dcat:hadRole | 3 | rdfs:Resource (IRI) | 0..1 / Recommended | rdfs:Resource (IRI) | 0..1 / Recommended |
| Relationship | dcat:hadRole | 2 | skos:Concept (IRI) | 1..n / Mandatory | skos:Concept (IRI) | 1..n / Mandatory |
| Relationship | dct:relation | 3 | rdfs:Resource (IRI) | 1..n / Mandatory | rdfs:Resource (IRI) | 1..n / Mandatory |
| QualityCertificate | oa:hasTarget | 2 | rdfs:Resource (IRI) | 0..1 / Recommended | rdfs:Resource (IRI) | 0..1 / Recommended |
| QualityCertificate | oa:hasBody | 3 | rdfs:Resource (IRI) | 0..1 / Recommended | rdfs:Resource (IRI) | 0..1 / Recommended |
| Checksum | spdx:algorithm | 2 | spdx:ChecksumAlgorithm (IRI) | 1 / Mandatory | spdx:ChecksumAlgorithm (IRI) | 1 / Mandatory |
| Checksum | spdx:checksumValue | 3 | xsd:hexBinary | 1 / Mandatory | xsd:hexBinary | 1 / Mandatory |
| TableGroup | csvw:table | 2 | csvw:Table | 1..n / Mandatory | csvw:Table | 1..n / Mandatory |
| TableGroup | dct:title | 3 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Table | csvw:url | 2 | rdfs:Resource (IRI) | 0..1 / Recommended | rdfs:Resource (IRI) | 0..1 / Recommended |
| Table | dct:title | 3 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Table | dcat:keyword | 4 | rdfs:Literal | 0..n / Recommended | rdfs:Literal | 0..n / Recommended |
| Table | csvw:column | 5 | csvw:Column | 1..n / Mandatory | csvw:Column | 1..n / Mandatory |
| Column | csvw:name | 2 | rdfs:Literal | 1 / Mandatory | rdfs:Literal | 1 / Mandatory |
| Column | csvw:title | 3 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Column | dct:description | 4 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |
| Column | csvw:datatype | 5 | rdfs:Literal | 1 / Mandatory | rdfs:Literal | 1 / Mandatory |
| Column | csvw:propertyUrl | 6 | rdfs:Resource (IRI) | 0..1 / Recommended | rdfs:Resource (IRI) | 0..1 / Recommended |
| Activity | dct:type | 2 | skos:Concept (IRI) | 0..n / Recommended | skos:Concept (IRI) | 0..n / Recommended |
| ProvenanceStatement | rdfs:label | 2 | rdfs:Literal | 1..n / Mandatory | rdfs:Literal | 1..n / Mandatory |

## 6. Generator and ordered adapter contract

Use pinned Python 3.12, linkml==1.12.1, linkml-runtime==1.12.1 (bundled metamodel), rdflib~=7.6 (7.6.0), pyshacl~=0.40.2 (0.40.2), pytest~=9.2 (9.2.0); audited auxiliary pins in Step 1B. Hatch scratch qualification 98 passed. The approved no-annotation behavior is enforced explicitly with the supported spelling:

```sh
gen-shacl --non-closed --use-native-names --suffix Shape --default-language en --exclude-annotations --no-emit-rules derived-fdp.yaml
```
The requested spelling --no-include-annotations is not recognized in 1.12.1 (tested, exit 2); --exclude-annotations is the exact equivalent; API ShaclGenerator(closed=False, use_class_uri_names=False, suffix="Shape", default_language="en", include_annotations=False, emit_rules=False). Keep imports included or compose standalone. No message templates, no raw --include-annotations. No --diff-stable in pinned tool; compare RDF graphs, deterministic output ordering.

1. Parse generated Turtle with RDFlib; fail on invalid syntax/non-IRI predicate; establish one NodeShape per canonical class with shape IRI hrishapes:<Class>Shape; rdf:type sh:NodeShape, sh:targetClass from external class_uri. Require actual expected pair/path coverage; match by class and expanded sh:path not bnode label.
2. Skolemize each attached property blank node to namespace + class + "Shape#" + exact property CURIE. Rewrite every subject/object link and verify exactly one attached property shape per pair. Do not emit rdf:type sh:PropertyShape (baseline does not). Reject duplicate paths per class; preserve sh:path IRI.
3. Strip sh:closed, sh:ignoredProperties and its orphaned RDF-list cells ONLY when unreachable from any remaining node; sh:order, NodeShape rdfs:comment, unexpected sh:class. Do not remove vocabulary list cells; no sh:severity/sh:message/sh:sparql/sh:or/sh:hasValue. Do not create owl:Ontology headers. Remove any synthetic explicit sh:PropertyShape type; fail if other unexpected predicates remain.
4. Materialize rdfs:label as exact class title @en, sh:name as exact Property label @en, sh:description as stripped Definition @en; no class-description comment. Verify against audit all 19/165 literals. R09 trims only outer whitespace (including tab/newline D03, trailing space D09). Preserve internal whitespace.
5. Cardinality from effective semantic model: sh:minCount integer 1 if required, otherwise absent; sh:maxCount integer 1 if single, otherwise absent. Reject conflicting bounds; strip zero. Range dictates semantic LinkML type; remove synthetic rdfs:Literal or xsd:string on generic literal entries, apply exact profile sh:datatype, sh:node, sh:nodeKind including explicit null (absence); IRI terms only. Do not infer sh:node from inlining or emit class constraints. Explicit verified profile table covers all 165. 139 nodeKind present = 87 IRI + 51 Literal + 1 BlankNodeOrIRI; 26 absent, all nested sh:node, strip generator nodeKind there. Dataset/prov:wasGeneratedBy retains sh:BlankNodeOrIRI + hrishapes:ActivityShape. Both sh:in pairs retain sh:IRI even though native enum generation omits nodeKind. 27 nested targets total.
6. Apply allowlisted profile metadata: dash:viewer/editor IRIs on every pair; sh:uniqueLang typed xsd:boolean true on 17; sh:defaultValue absolute IRI on three; non-vocabulary sh:pattern plain literal on 13. Vocabulary registry adds exactly two sh:pattern and two ordered IRI sh:in lists, enforces editor_override consistency (not duplicate RDF authority). Reconcile both sources by pair only; reject conflicting values. Pattern values use RDF lexical text, not Turtle-escaped representation; preserve exact committed lexical text even where doubled backslashes appear (do not silently fix baseline; behavior regression tests must characterize).
7. Validate predicate allowlist exactly (18 below, plus rdf:first/rest only for reachable sh:in collections), expected RDF term types, graph counts, no extra node shapes/properties, no unknown predicates, no literal predicates, no unresolved sh:node in full scope. Deterministic sorted emission by class/property and prescribed list order, preserving URIs. Compare frozen baseline with only header normalization (see checklist); graph-isomorphism per piece, bundle and combined, pySHACL behavioral positive/negative, and meta-SHACL. For Phase 2 compare only selected pair subgraphs, retain target shape dependencies (Kind included); do not claim all 19 complete from partial mode.

| Predicate | Count | Exact realization |
| --- | --- | --- |
| dash:editor | 165 | profile IRI, vocabulary override consistency |
| dash:viewer | 165 | profile IRI |
| rdf:type | 19 | NodeShape only; never extra PropertyShape type |
| rdfs:label | 19 | class title @en |
| sh:datatype | 20 | exact profile IRI or omitted |
| sh:defaultValue | 3 | profile absolute IRI, no literal |
| sh:description | 165 | normalized Definition @en |
| sh:in | 2 | two ordered lists of IRIs from registry |
| sh:maxCount | 72 | integer 1 or absent |
| sh:minCount | 48 | integer 1 or absent, never 0 |
| sh:name | 165 | property title @en |
| sh:node | 27 | exact profile target NodeShape IRI or absent |
| sh:nodeKind | 139 | profile exact IRI or absence, including R03 |
| sh:path | 165 | expanded slot_uri IRI |
| sh:pattern | 15 | 13 profile + 2 vocab, exact lexical literal |
| sh:property | 165 | named IRI links, 165 |
| sh:targetClass | 19 | external class_uri IRI |
| sh:uniqueLang | 17 | boolean true or absent |

## 7. Exact future .linkmllint.yaml policy

```yaml
extends: recommended
rules:
  canonical_prefixes:
    level: disabled
  recommended:
    level: disabled
  standard_naming:
    level: error
    class_pattern: uppercamel
    slot_pattern: snake
  no_empty_title:
    level: disabled
  no_xsd_int_type:
    level: error
  no_invalid_slot_group:
    level: error
  no_invalid_slot_usage:
    level: error
  no_undeclared_slots:
    level: error
  no_undeclared_subsets:
    level: error
  no_undeclared_ranges:
    level: error
  one_identifier_per_class:
    level: error
  one_key_per_class:
    level: error
  root_type_checks:
    level: error

```
Use at repository root; lint the root schema and consolidated Reference/FDP exports and run linkml validate (metamodel), not --ignore-warnings. Config tested on Step 1B consolidated synthetic fixture: exit 0, empty JSON findings. Actual five-module model cannot be linted until Phase 2/3 authoring. Disable canonical_prefixes because 1.12.1 has no per-prefix exclusion; replace it with exact equality to published 25-prefix table, plus linkml and any explicitly required standard imported namespaces; reject inconsistent duplicate declarations, unresolved CURIEs, or changed namespace IRIs. Disable only nonstructural recommended completeness suggestions (class descriptions absent in source, common neutral shared slots), and replace with automated workbook completeness checks for titles, property description, usage/provenance/CKAN/history etc. All structural checks explicitly error; standard naming enforced. Do not auto-fix source names or prefixes. No root container/tree_root requirement, data catalogue has multiple independent roots. Do not weaken metamodel validation.

## 8. Implementation acceptance

Phase 2 proves four classes with partial pair selection; Phase 3 checks 100% workbook pair and metadata preservation plus exact profile/vocab completeness. Phase 4 compares 27 generated graphs header-normalized to frozen develop, checks exact Properties.yaml interface and existing tests; templates retained only pending transition resolution. Reserved and omitted Excel material remains archived. No schema/ profiles/ vocabularies/ files written in Phase 1.
