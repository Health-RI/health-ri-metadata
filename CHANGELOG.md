# Changelog
## v2.1.0

#### New properties Based on user requirements
The following properties have been added to meet user requirements
- Dataset: domain of the data (including [value list for edam:has_topic](https://github.com/Health-RI/health-ri-metadata/blob/v2.1.0/Formalisation%28shacl%29/Core/ValueLists/edam-has-topic.tsv))
- Dataset: measurement technique (including [value list for schema:measurementTechnique](https://github.com/Health-RI/health-ri-metadata/blob/v2.1.0/Formalisation%28shacl%29/Core/ValueLists/schema-measurement-technique.tsv))
- Dataset: health condition of interest
- Dataset: anatomical location covered
#### New classes and properties for closer alignment with HealthDCAT-AP
The following classes and properties have been added:
- Dataset: alternative
- Dataset: landing page
- Dataset: provenance (with range ProvenanceStatement)
- Dataset: variables (with range CSVW TableGroup)
- Table group class (CSVW)
- Table class (CSVW)
- Column class (CSVW)

#### Relaxed properties
The following properties are no longer mandatory:
- Distribution: bytesize
- Distribution: format
- Distribution: rights
- Dataset Series: contact point
- Kind: formatted name

#### Enhancements
- Grammar checks on definitions and usage notes
- Added Known Good (including all properties of the model) and Known Bad (causing validation errors for the changed properties in v2.1) data.
## v2.0.3

Enhancements:
- Added Excel file with instructions for using the different controlled vocabularies in the model
- Exchanged the Readme file in this repo by the more user-friendly documentation: https://health-ri.github.io/metadata-documentation/
- Adjusted several usage notes:
  - Catalogue - licence
  - Distribution - media type
  - Dataset - applicableLegislation
  - Dataset - legalBasis
  - Dataset - purpose

Chores:
- Updated the CONTRIBUTING.md 


## v2.0.2

Bug fixes:
- data type of dcat:byteSize fixed to be xsd:nonNegativeInteger

Chores:
- added templates for SHACL generation to the repo


## v2.0.1

Bug Fixes:
- Remove xsd:string datatype restrictions and apply uniqueLang constraint for language-tag uniqueness in SHACL shapes.
- Small adjustment in regex for xsd:dateTime

Enhancements:
- Expand property descriptions across multiple SHACL shape files.
- Make Excel of the model more user-friendly with additional value columns for multiple instances of main and supporting class
- Improve usage notes for several properties related to Agent/Kind:
  - Creator, contactPoint

Chores:
- Delete unused Project.ttl and Study.ttl shape files.

## [v.2.0.0.] - 2025-06-05  

### Overview

The new version (v2) of the Health-RI model is somewhat more extensive than v1. While it introduces only a limited number of new mandatory properties, there are many new recommended properties a data holder can use to describe their data. Most of these are taken from the [HealthDCAT-AP draft](https://healthdcat-ap.github.io/).

In [this sheet](https://github.com/Health-RI/health-ri-metadata/blob/v2.0.0/Documents/Metadata_CoreGenericHealth_v2.xlsx) we state for each property whether it is identical to v1, adapted compared to v1, or completely new (column I). In below table you find an overview of the number of mandatory and recommended properties in both versions.

---

### Summary of Changes

#### Property Counts

In the tables below, you can find an overview of the number of mandatory and recommended properties in both versions.


#### Mandatory Classes

| Class   | v1 Mandatory | v2 Mandatory | v1 Recommended | v2 Recommended |
|---------|--------------|--------------|----------------|----------------|
| Dataset | 10           | 10           | 5              | 37             |
| Catalog | 3            | 5            | 2              | 15             |
| Agent   | 2            | 4            | 0              | 4              |
| Kind    | 2            | 2            | 1              | 1              |

**Totals for Mandatory Classes**  
- **Mandatory properties**: increased from **17** to **21**  
- **Recommended properties**: increased from **8** to **57**

#### Remaining Classes

| Class           | v1 Mandatory | v2 Mandatory | v1 Recommended | v2 Recommended |
|----------------|--------------|--------------|----------------|----------------|
| Distribution   | 4            | 5            | 2              | 17             |
| Dataset Series | 10           | 2            | 3              | 10             |
| Data Service   | 2            | 10           | 2              | 12             |

**Totals for Remaining Classes**  
- **Mandatory properties**: increased from **16** to **17**  
- **Recommended properties**: increased from **7** to **39**

### Notable Changes

#### New Mandatory Properties

**Dataset**  
- `access rights`
- `keyword`  
- `applicable legislation`

**Catalog**  
- `contact point`
- `dataset`

**Agent**  
- `email`
- `homepage`

**Data Service**  
  Now includes 10 mandatory properties (up from 2), aligning with [DCAT-AP NL](https://docs.geostandaarden.nl/dcat/dcat-ap-nl30/) standards.
-  `access rights`
-  `contact point`
-  `description`
-  `end point description`
-  `identifier`
-  `licence`
-  `publisher`
-  `theme`

#### Deprecated Mandatory Properties (now optional or moved)

**Dataset**  
- `release date`  
- `modification date`  
- `licence` (now belongs to the Distribution class)

---

