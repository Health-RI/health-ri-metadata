<img align="right" src="Images/HRI-Prim-2023_RGB-small.jpg" alt="Health-RI Metadata Model" width="300"/>

[![Project DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.15395604.svg)](https://doi.org/10.5281/zenodo.15395604)
[![Project Status - Active](https://www.repostatus.org/badges/latest/active.svg)](https://www.repostatus.org/#active)
![GitHub last commit](https://img.shields.io/github/last-commit/Health-RI/health-ri-metadata)
![GitHub Created At](https://img.shields.io/github/created-at/Health-RI/health-ri-metadata)
![GitHub Release](https://img.shields.io/github/v/release/Health-RI/health-ri-metadata)
![GitHub Release Date](https://img.shields.io/github/release-date/Health-RI/health-ri-metadata)
![GitHub commits since latest release](https://img.shields.io/github/commits-since/Health-RI/health-ri-metadata/latest)
![GitHub contributors](https://img.shields.io/github/contributors/Health-RI/health-ri-metadata)

# Health-RI Metadata Model
This repository contains the **Health-RI Metadata Model** for the [National Health Data Catalogue](https://catalogus.healthdata.nl/). See the [catalogue release information](https://www.healthdata.nl/en/data-catalogue/release-information) for when schema versions are implemented in the catalogue.

## Technical specifications
See the [human-readable specification](https://w3id.org/health-ri/metadata/docs) for class and property definitions.

**Single source of truth:** the Reference model is maintained in [schema/](schema/), FDP-specific adaptations and packaging in [profiles/fdp.yaml](profiles/fdp.yaml), and vocabulary policy in [vocabularies/vocabularies.yaml](vocabularies/vocabularies.yaml). The [distribution LinkML schemas and provenance manifests](dist/linkml/) and both SHACL distributions are generated from these sources; do not edit them manually. The former v2.1.0 Excel workbooks are preserved in [Git history](https://github.com/pedropaulofb/health-ri-metadata/tree/6ba18130820cad414c9e758b6af6c4b58ebe65e8/Documents), not used by the current pipeline. See [which file to edit](schema/README.md#which-file-should-i-edit) for common modelling tasks. Follow the [LinkML contributor workflow](Documents/linkml-migration/CONTRIBUTING-LINKML.md) to make and verify changes.

The [latest model release](https://github.com/Health-RI/health-ri-metadata/releases/latest) contains the published workbooks and SHACL shapes. The repository now provides two separate Core-model SHACL distributions:

| Validation purpose | Combined SHACL graph |
|---|---|
| Reference model (implementation-independent validation) | [HRI-Reference-Datamodel-shapes.ttl](Formalisation%28shacl%29/Reference/ValidationShape/HRI-Reference-Datamodel-shapes.ttl) |
| FAIR Data Point (FDP-specific validation and publication) | [HRI-Datamodel-shapes.ttl](Formalisation%28shacl%29/Core/ValidationShape/HRI-Datamodel-shapes.ttl) |

Use the distribution appropriate to your validation purpose; see [which SHACL shapes to use](Formalisation%28shacl%29/README.md#which-shapes-should-i-use).

**Active LinkML workflow:** five selectable pipelines generate Reference Excel, UML, HTML documentation, Reference SHACL and FDP SHACL. Composition, packaging, synchronization and CI checks run in this repository. No separate `metadata-automation` installation or action is required. The [documentation source](docs/) is maintained here, reads the local Reference export and vocabulary policy, and is verified in the same CI. No separate documentation repository or synchronization workflow is required. The public specification PID stays unchanged; its planned redirect destination is `https://health-ri.github.io/health-ri-metadata/`, to be activated only after the new site is deployed and verified. See the [publication and PID handoff guide](docs/releases/README.md#pid-handoff-proposed-not-executed). A generated [Reference Excel workbook](dist/excel/Health-RI_Reference.xlsx) is also available for review; it is not an authoritative input.

**Generated Reference diagrams:** [PlantUML and Mermaid SVGs](dist/diagrams/) include an overview, full model, and every class's direct relationships. These are generated and checked separately from the SHACL distribution.

## Repository structure

| Location | Role |
|---|---|
| [schema/](schema/) | Authoritative Reference model |
| [profiles/](profiles/) and [vocabularies/](vocabularies/) | FDP-specific realization and vocabulary policy |
| [dist/](dist/) and [SHACL](Formalisation%28shacl%29/) | Generated distribution, Reference SHACL and FDP SHACL artifacts; Core also contains maintained value lists and supporting materials |
| [docs/](docs/) | Human-readable specification, generated HTML tables, and historical releases |
| [scripts/](scripts/) and [tests/](tests/) | Generation and verification tools |
| [Documents/](Documents/) | Modelling rationale, [contributor workflow and configuration contracts](Documents/linkml-migration/) |

## Modelling rationale

The [modelling rationale index](Documents/modelling-rationale/README.md) links to the historical v2 decision log and release-specific rationale PDFs.

[Health-RI Metadata Schema v2.1.0: Modelling Rationale and Design Considerations](https://doi.org/10.5281/zenodo.24396797) complements the technical specifications by explaining why the release reuses existing properties and introduces new Health-RI terms, how the controlled value lists were curated, and how the release advances alignment with HealthDCAT-AP.

## How to cite

This repository maintains the **Health-RI Metadata Model**, including LinkML schemas, SHACL shapes, controlled vocabulary resources, and related machine-readable artifacts.

If your work uses, implements, extends, or evaluates the metadata model or its artifacts, please cite this repository using the metadata provided in [CITATION.cff](CITATION.cff). GitHub's **Cite this repository** feature can also be used to generate a citation.

The corresponding **human-readable Health-RI Metadata Model specification** is maintained in [docs/](docs/). Cite its [preferred citation](docs/CITATION.cff) when relying on technical explanations, definitions, property descriptions, cardinalities, or usage guidance.

If your work relies on both resources, cite both. In all cases, identify the version(s) used.

## Using the model for your metadata
On our **Onboarding wiki**, you can find general information about [Onboarding](https://health-ri.atlassian.net/wiki/spaces/FSD/pages/279150593/Metadata+onboarding+on+the+National+Catalogue?atlOrigin=eyJpIjoiZTc2OTU4ZDAwNDAyNGY5Yzk0NzdmMTJhOTkyODcyNDAiLCJwIjoiYyJ9), [Metadata mapping](https://health-ri.atlassian.net/wiki/spaces/FSD/pages/279281676/4A+Metadata+mapping?atlOrigin=eyJpIjoiZjViNzBiYjE5NWFhNDIxZGI4NTMyYjNiMDE0NzQ5YjkiLCJwIjoiYyJ9) in general and a [Metadata mapping tutorial](https://health-ri.atlassian.net/wiki/spaces/FSD/pages/290291734/Mapping+tutorial?atlOrigin=eyJpIjoiOGYxOTE4YTRhOWViNGQ0YWFlZWE4MTMyODJjZWEwZmEiLCJwIjoiYyJ9).
 
## Questions, issues?
If you encounter an issue or identify a bug, please refer to the [CONTRIBUTING](https://github.com/Health-RI/health-ri-metadata/blob/master/CONTRIBUTING.md) page to see how to report issues or ask general questions.

