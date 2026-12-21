# Introduction # {#introduction}

## Scope and Current State of the Schema ## {#scope-and-current-state-of-the-schema}

Version 2.1.0 of the Health-RI metadata schema defines metadata for describing health data resources in the [National Health Data Catalogue](https://catalogus.healthdata.nl/). It draws on [DCAT-AP NL](https://docs.geostandaarden.nl/dcat/dcat-ap-nl30/) and the OPEN variant of the [HealthDCAT-AP draft snapshot taken on December 16, 2024](https://github.com/healthDCAT-AP/healthDCAT-AP.github.io/tree/ecf64cec714faf72b136a838232e661f61e2d3e5), with documented Health-RI-specific adaptations.

This version expands Dataset descriptions with data domains (`edam:has_topic`), measurement techniques (`schema:measurementTechnique`), health conditions of interest (`hri:healthConditionOfInterest`), and anatomical coverage (`hri:anatomicalLocationCovered`). It also adds alternative dataset names, landing pages, provenance statements, and [CSV on the Web (CSVW) variable descriptions](#csvw-variables) using Table Group, Table, and Column.

Selected property requirements are relaxed compared with version 2.0.3. The class and property tables in this specification define the applicable ranges, cardinalities, and usage requirements for version 2.1.0. An overview of the changes is available in the [model changelog](https://github.com/Health-RI/health-ri-metadata/blob/v2.1.0/CHANGELOG.md#v210).

CSVW variable descriptions are included for testing purposes. Their current implementation status in the National Health Data Catalogue is explained in the [CSVW Variables section](#csvw-variables).

## Used Prefixes ## {#used-prefixes}
<table class="larger-font">
  <thead>
    <tr>
      <th>Prefix</th>
      <th>Namespace IRI</th>
    </tr>
  </thead>
  <tbody>
    <tr><td>adms</td><td>http://www.w3.org/ns/adms#</td></tr>
    <tr><td>csvw</td><td>http://www.w3.org/ns/csvw#</td></tr>
    <tr><td>dcat</td><td>http://www.w3.org/ns/dcat#</td></tr>
    <tr><td>dcatap</td><td>http://data.europa.eu/r5r/</td></tr>
    <tr><td>dct</td><td>http://purl.org/dc/terms/</td></tr>
    <tr><td>dpv</td><td>https://w3id.org/dpv#</td></tr>
    <tr><td>pd</td><td>https://w3id.org/dpv/pd#</td></tr>
    <tr><td>dqv</td><td>http://www.w3.org/ns/dqv#</td></tr>
    <tr><td>edam</td><td>http://edamontology.org/</td></tr>
    <tr><td>eli</td><td>http://data.europa.eu/eli/ontology#</td></tr>
    <tr><td>foaf</td><td>http://xmlns.com/foaf/0.1/</td></tr>
    <tr><td>hri</td><td>https://w3id.org/health-ri/metadata-vocabulary#</td></tr>
    <tr><td>oa</td><td>http://www.w3.org/ns/oa#</td></tr>
    <tr><td>owl</td><td>http://www.w3.org/2002/07/owl#</td></tr>
    <tr><td>prov</td><td>http://www.w3.org/ns/prov#</td></tr>
    <tr><td>rdf</td><td>http://www.w3.org/1999/02/22-rdf-syntax-ns#</td></tr>
    <tr><td>rdfs</td><td>http://www.w3.org/2000/01/rdf-schema#</td></tr>
    <tr><td>schema</td><td>https://schema.org/</td></tr>
    <tr><td>skos</td><td>http://www.w3.org/2004/02/skos/core#</td></tr>
    <tr><td>spdx</td><td>http://spdx.org/rdf/terms#</td></tr>
    <tr><td>time</td><td>http://www.w3.org/2006/time#</td></tr>
    <tr><td>vcard</td><td>http://www.w3.org/2006/vcard/ns#</td></tr>
    <tr><td>xsd</td><td>http://www.w3.org/2001/XMLSchema#</td></tr>
    <tr><td>healthdcatap</td><td>http://healthdataportal.eu/ns/health#</td></tr>
  </tbody>
</table>

# Overview and Diagram # {#overview-and-diagram}

The following diagrams are generated automatically from the canonical Reference LinkML model, not the derived FDP profile. The overview shows all modeled classes and direct relationships; the detailed view also lists literal and external-class range properties.

Arrows point from the class declaring a property to its modeled range class. Each arrow shows the property CURIE and the target-side cardinality. M means Mandatory and R means Recommended. Colors distinguish core, supporting and tabular classes; in each class-specific view the selected class is highlighted. The diagrams do not infer inverse multiplicities or undeclared inheritance. Each class section links to its direct incoming and outgoing relationships.

A tabular overview of all classes and properties—including their range, cardinality, controlled vocabulary (if applicable), and usage notes—is provided below. The Reference LinkML model (`dist/linkml/consolidated-reference.yaml` in the [metadata repository](https://w3id.org/health-ri/metadata/git)) contains this information and also documents property histories (compared to v1 of the Health-RI metadata schema) and specifies the origins of new constraints (whether they stem from DCAT-AP v3, DCAT-AP NL, or HealthDCAT-AP).


<!-- Preserve the previous version-specific fragment URL. -->
<div id="uml-class-diagram-v210"></div>
## UML Class Diagram v2.1.0 ## {#uml-class-diagram}

The links open SVG diagrams in a new tab; zoom as needed.

<table class="no-style">
  <thead><tr><th>View</th><th>PlantUML</th><th>Mermaid</th></tr></thead>
  <tbody>
    <tr><td>Overview</td><td><a href="src/images/diagrams/v2.1.0/plantuml/overview.svg" target="_blank" rel="noopener noreferrer">PlantUML</a></td><td><a href="src/images/diagrams/v2.1.0/mermaid/overview.svg" target="_blank" rel="noopener noreferrer">Mermaid</a></td></tr>
    <tr><td>Detailed model</td><td><a href="src/images/diagrams/v2.1.0/plantuml/full.svg" target="_blank" rel="noopener noreferrer">PlantUML</a></td><td><a href="src/images/diagrams/v2.1.0/mermaid/full.svg" target="_blank" rel="noopener noreferrer">Mermaid</a></td></tr>
    <tr><td>Resource (no declared properties)</td><td><a href="src/images/diagrams/v2.1.0/plantuml/classes/Resource.svg" target="_blank" rel="noopener noreferrer">PlantUML</a></td><td><a href="src/images/diagrams/v2.1.0/mermaid/classes/Resource.svg" target="_blank" rel="noopener noreferrer">Mermaid</a></td></tr>
  </tbody>
</table>

Class-specific diagrams for the other 18 classes are linked within their respective sections.

Usage directions for the properties and their associated constraints that apply in the context of this profile, and the range of properties, are listed below.
