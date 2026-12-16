# Phase 1 — FDP profile specification

Baseline: upstream Health-RI/health-ri-metadata develop a0643906a3f6f234d0fad6f39b44069b6edce91c; tag v2.1.0 c61ccb2415eeb4b1a803b05c3faacd4e4474e308 is NOT the equivalence target. Step 1A [manifest](phase-1-baseline-manifest.json), [inventory](phase-1-workbook-inventory.json), [audit](phase-1-shacl-discrepancy-audit.md) and [Step 1B qualification](phase-1-toolchain-qualification.md) are normative evidence. Design only; no implementation files in this step.

## 1. Canonical serialization and validation contract

Future profiles/fdp.yaml is a YAML 1.2 mapping, no duplicate keys (reject at parse time), JSON-compatible scalar values only; validate against [fdp-profile.schema.json](schemas/fdp-profile.schema.json), Draft 2020-12 with FormatChecker, then semantic validations below. schema_version versions this configuration contract, not model release. Mapping keys are canonical LinkML class names and exact workbook property CURIEs, never URL-only. Full scope is required for Phase 3/4; poc is a deliberately partial demonstrator (no release publication, no complete bundle obligation). Unknown keys rejected even in poc. No legacy ontology headers stored.

| Top-level key | Type / required | Value/meaning |
| --- | --- | --- |
| schema_version | string; required | 1.0.0 |
| profile_name | string; required | fdp |
| target_namespace | string; required | http://data.health-ri.nl/core/p2/ |
| shape_suffix | string; required | Shape |
| base_reference_schema | string; required | schema/health-ri-core.yaml |
| scope | string; required | full or poc |
| classes | mapping; required | see registry |
| properties | mapping; required | class → exact CURIE → record |
| packaging | mapping; full required, poc optional | exact frozen packaging contract |

| Class entry key | Type | Rule |
| --- | --- | --- |
| sheet_name | string required | original workbook sheet |
| piece_filename | string required | exact filename |
| node_shape_name | string required | canonical name + Shape |
| independent_fdp_class | boolean required | seven true |
| fdp_bundle_filename | string iff independent | exact legacy bundle basename |

| Canonical class | sheet_name | piece_filename | node_shape_name | independent | bundle filename |
| --- | --- | --- | --- | --- | --- |
| Resource | Resource | hrishapes-resource.ttl | ResourceShape | True | Resource.ttl |
| Dataset | Dataset | hrishapes-dataset.ttl | DatasetShape | True | Dataset.ttl |
| Catalog | Catalogue | hrishapes-catalogue.ttl | CatalogShape | True | Catalog.ttl |
| Agent | Agent | hrishapes-agent.ttl | AgentShape | False | — |
| Kind | Kind | hrishapes-kind.ttl | KindShape | False | — |
| Distribution | Distribution | hrishapes-distribution.ttl | DistributionShape | True | Distribution.ttl |
| DatasetSeries | DatasetSeries | hrishapes-datasetseries.ttl | DatasetSeriesShape | True | DatasetSeries.ttl |
| DataService | DataService | hrishapes-dataservice.ttl | DataServiceShape | True | DataService.ttl |
| Identifier | adms_Identifier | hrishapes-adms_identifier.ttl | IdentifierShape | False | — |
| PeriodOfTime | PeriodOfTime | hrishapes-periodoftime.ttl | PeriodOfTimeShape | False | — |
| Attribution | Attribution | hrishapes-attribution.ttl | AttributionShape | False | — |
| Relationship | Relationship | hrishapes-relationship.ttl | RelationshipShape | False | — |
| QualityCertificate | QualityCertificate | hrishapes-qualitycertificate.ttl | QualityCertificateShape | False | — |
| Checksum | Checksum | hrishapes-checksum.ttl | ChecksumShape | False | — |
| TableGroup | TableGroup | hrishapes-tablegroup.ttl | TableGroupShape | True | TableGroup.ttl |
| Table | Table | hrishapes-table.ttl | TableShape | False | — |
| Column | Column | hrishapes-column.ttl | ColumnShape | False | — |
| Activity | Activity | hrishapes-activity.ttl | ActivityShape | False | — |
| ProvenanceStatement | ProvenanceStatement | hrishapes-provenancestatement.ttl | ProvenanceStatementShape | False | — |

## 2. Profile property record keys/types

| Key | Type / presence | Semantics |
| --- | --- | --- |
| dash:viewer | IRI CURIE required | exact committed viewer |
| dash:editor | IRI CURIE required | exact committed editor; vocabulary override must agree |
| sh:node | hrishapes CURIE or null required | explicit nested shape; null absence |
| sh:nodeKind | sh:IRI &#124; sh:Literal &#124; sh:BlankNodeOrIRI &#124; null required | explicit presence/absence independent of range |
| sh:datatype | allowed XSD CURIE or null required | exact datatype, null means omit |
| range_override | uri optional | 13 modeled class → URI adaptations, remove node/inlining |
| cardinality_override | mapping optional | replace atomic tuple, not merge fields |
| sh:uniqueLang | boolean true optional | omission no triple |
| sh:defaultValue | absolute IRI string optional | RDF URIRef, no literal or hasValue |
| sh:pattern | string optional | exact lexical regex for non-vocabulary patterns, 13; two vocabulary patterns registry only |

| cardinality_override key | Type | Rule |
| --- | --- | --- |
| required | boolean required | true iff min 1 |
| recommended | boolean required | true iff min 0, mutually exclusive with required |
| multivalued | boolean required | true iff max null |
| minimum_cardinality | integer 0 or 1 required | 0 means omit native minCount, clear inherited min |
| maximum_cardinality | integer 1 or null required | null unbounded, clear inherited max |

Two all-or-nothing overrides (Reference → FDP):

| Class/Property | Before | After | Atomic override |
| --- | --- | --- | --- |
| Catalog/dcat:dataset | 1..n / Mandatory | 0..n / Recommended | {"required": false, "recommended": true, "multivalued": true, "minimum_cardinality": 0, "maximum_cardinality": null} |
| Distribution/dct:title | 0..n / Recommended | 1..n / Mandatory | {"required": true, "recommended": false, "multivalued": true, "minimum_cardinality": 1, "maximum_cardinality": null} |

13 exact adaptations (all range_override uri, sh:node null, sh:nodeKind sh:IRI; DetailsViewer/BlankNodeEditor switch to URIViewer/URIEditor):

| Class | Property | Reference range | FDP range | Viewer | Editor |
| --- | --- | --- | --- | --- | --- |
| Dataset | healthdcatap:analytics | dcat:Distribution | dcat:Distribution (IRI) | dash:URIViewer | dash:URIEditor |
| Dataset | dcat:distribution | dcat:Distribution | dcat:Distribution (IRI) | dash:URIViewer | dash:URIEditor |
| Dataset | dcat:hasVersion | dcat:Dataset | dcat:Dataset (IRI) | dash:URIViewer | dash:URIEditor |
| Dataset | dcat:inSeries | dcat:DatasetSeries | dcat:DatasetSeries (IRI) | dash:URIViewer | dash:URIEditor |
| Dataset | adms:sample | dcat:Distribution | dcat:Distribution (IRI) | dash:URIViewer | dash:URIEditor |
| Dataset | dct:source | dcat:Dataset | dcat:Dataset (IRI) | dash:URIViewer | dash:URIEditor |
| Dataset | healthdcatap:hasVariables | csvw:TableGroup | csvw:TableGroup (IRI) | dash:URIViewer | dash:URIEditor |
| Catalog | dcat:catalog | dcat:Catalog | dcat:Catalog (IRI) | dash:URIViewer | dash:URIEditor |
| Catalog | dcat:dataset | dcat:Dataset | dcat:Dataset (IRI) | dash:URIViewer | dash:URIEditor |
| Catalog | dct:hasPart | dcat:Catalog | dcat:Catalog (IRI) | dash:URIViewer | dash:URIEditor |
| Catalog | dcat:service | dcat:DataService | dcat:DataService (IRI) | dash:URIViewer | dash:URIEditor |
| Distribution | dcat:accessService | dcat:DataService | dcat:DataService (IRI) | dash:URIViewer | dash:URIEditor |
| DataService | dcat:servesDataset | dcat:Dataset | dcat:Dataset (IRI) | dash:URIViewer | dash:URIEditor |

## 3. Exact realization inventory (165 pairs)

Each row requires the first five technical fields (dash viewer/editor, node, nodeKind, datatype); — denotes null/absent. Optional fields shown when present; regex indicated as vocab if owned by vocab registry. All 165 values pulled from committed actual terms, not reconstructed from Excel. For patterns below JSON-quoted lexical string, decode JSON once; no unescaping again.

| Class | Exact CURIE | dash:viewer | dash:editor | sh:node | sh:nodeKind | sh:datatype | uniqueLang | defaultValue (IRI) | pattern (JSON lexical) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dataset | dct:accessRights | dash:LabelViewer | dash:EnumSelectEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:alternative | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Dataset | healthdcatap:analytics | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | hri:anatomicalLocationCovered | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | vocabulary registry |
| Dataset | dcatap:applicableLegislation | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | http://data.europa.eu/eli/reg/2025/327/oj | — |
| Dataset | healthdcatap:hasCodeValues | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | healthdcatap:hasCodingSystem | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:conformsTo | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dcat:contactPoint | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:KindShape | — | — | — | — | — |
| Dataset | dct:creator | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| Dataset | dct:description | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | — | True | — | — |
| Dataset | dcat:distribution | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | foaf:page | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | edam:has_topic | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:accrualPeriodicity | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:spatial | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dcat:hasVersion | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | hri:healthConditionOfInterest | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | vocabulary registry |
| Dataset | healthdcatap:healthTheme | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:identifier | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Dataset | dcat:inSeries | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:isReferencedBy | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dcat:keyword | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Dataset | dcat:landingPage | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:language | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dpv:hasLegalBasis | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | healthdcatap:maxTypicalAge | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:nonNegativeInteger | — | — | — |
| Dataset | healthdcatap:minTypicalAge | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:nonNegativeInteger | — | — | — |
| Dataset | schema:measurementTechnique | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:modified | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Dataset | healthdcatap:numberOfRecords | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:nonNegativeInteger | — | — | — |
| Dataset | healthdcatap:numberOfUniqueIndividuals | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:nonNegativeInteger | — | — | — |
| Dataset | adms:identifier | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:IdentifierShape | — | — | — | — | — |
| Dataset | dpv:hasPersonalData | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | healthdcatap:populationCoverage | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Dataset | dct:provenance | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:ProvenanceStatementShape | — | — | — | — | — |
| Dataset | dct:publisher | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| Dataset | dpv:hasPurpose | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | prov:qualifiedAttribution | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AttributionShape | — | — | — | — | — |
| Dataset | dcat:qualifiedRelation | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:RelationshipShape | — | — | — | — | — |
| Dataset | dqv:hasQualityAnnotation | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:QualityCertificateShape | — | — | — | — | — |
| Dataset | dct:issued | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Dataset | healthdcatap:retentionPeriod | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:PeriodOfTimeShape | — | — | — | — | — |
| Dataset | adms:sample | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:source | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | adms:status | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dct:temporal | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:PeriodOfTimeShape | — | — | — | — | — |
| Dataset | dcat:temporalResolution | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:duration | — | — | — |
| Dataset | dcat:theme | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | http://publications.europa.eu/resource/authority/data-theme/HEAL | — |
| Dataset | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Dataset | dct:type | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | healthdcatap:hasVariables | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Dataset | dcat:version | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Dataset | adms:versionNotes | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Dataset | prov:wasGeneratedBy | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:ActivityShape | sh:BlankNodeOrIRI | — | — | — | — |
| Catalog | dcatap:applicableLegislation | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dcat:catalog | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dcat:contactPoint | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:KindShape | — | — | — | — | — |
| Catalog | dct:creator | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| Catalog | dcat:dataset | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:description | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | — | True | — | — |
| Catalog | dct:spatial | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:hasPart | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | foaf:homepage | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:language | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:license | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:modified | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Catalog | dct:publisher | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| Catalog | dct:issued | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Catalog | dct:rights | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dcat:service | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:temporal | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:PeriodOfTimeShape | — | — | — | — | — |
| Catalog | dcat:themeTaxonomy | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Catalog | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Agent | dct:spatial | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Agent | foaf:mbox | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | "^mailto:.+@.+\\..+$" |
| Agent | dct:identifier | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Agent | foaf:name | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Agent | healthdcatap:publishernote | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | — | True | — | — |
| Agent | healthdcatap:publishertype | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Agent | dct:type | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Agent | foaf:homepage | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Kind | vcard:hasURL | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Kind | vcard:hasEmail | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | "^mailto:.+@.+\\..+$" |
| Kind | vcard:fn | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:string | — | — | — |
| Distribution | dcat:accessService | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcat:accessURL | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcatap:applicableLegislation | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcatap:availability | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcat:byteSize | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:nonNegativeInteger | — | — | — |
| Distribution | spdx:checksum | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:ChecksumShape | — | — | — | — | — |
| Distribution | dcat:compressFormat | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:description | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | — | True | — | — |
| Distribution | foaf:page | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcat:downloadURL | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:format | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:language | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:license | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:conformsTo | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcat:mediaType | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:modified | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Distribution | dcat:packageFormat | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | dct:issued | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Distribution | healthdcatap:retentionPeriod | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:PeriodOfTimeShape | — | — | — | — | — |
| Distribution | dct:rights | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Distribution | adms:status | dash:LabelViewer | dash:EnumSelectEditor | — | sh:IRI | — | — | — | — |
| Distribution | dcat:temporalResolution | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | xsd:duration | — | — | — |
| Distribution | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| DatasetSeries | dcatap:applicableLegislation | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DatasetSeries | dcat:contactPoint | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:KindShape | — | — | — | — | — |
| DatasetSeries | dct:description | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | — | True | — | — |
| DatasetSeries | dct:accrualPeriodicity | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DatasetSeries | dct:spatial | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DatasetSeries | dct:modified | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| DatasetSeries | dct:publisher | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| DatasetSeries | dct:issued | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| DatasetSeries | dct:temporal | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:PeriodOfTimeShape | — | — | — | — | — |
| DatasetSeries | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| DataService | dct:accessRights | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dcatap:applicableLegislation | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:conformsTo | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dcat:contactPoint | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:KindShape | — | — | — | — | — |
| DataService | dct:creator | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| DataService | dct:rights | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:description | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | — | True | — | — |
| DataService | dcat:endpointDescription | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dcat:endpointURL | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:format | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dcatap:hvdCategory | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:identifier | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| DataService | dcat:keyword | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| DataService | dcat:landingPage | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:language | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:license | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dct:modified | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| DataService | adms:identifier | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:IdentifierShape | — | — | — | — | — |
| DataService | dct:publisher | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| DataService | dcat:servesDataset | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| DataService | dcat:theme | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | http://publications.europa.eu/resource/authority/data-theme/HEAL | — |
| DataService | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Identifier | skos:notation | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Identifier | adms:schemaAgency | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| PeriodOfTime | dcat:endDate | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| PeriodOfTime | dcat:startDate | dash:LiteralViewer | dash:DateTimePickerEditor | — | sh:Literal | xsd:dateTime | — | — | "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z&#124;[+-]\\d{2}:\\d{2})$" |
| Attribution | prov:agent | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:AgentShape | — | — | — | — | — |
| Attribution | dcat:hadRole | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Relationship | dcat:hadRole | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Relationship | dct:relation | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| QualityCertificate | oa:hasTarget | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| QualityCertificate | oa:hasBody | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Checksum | spdx:algorithm | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Checksum | spdx:checksumValue | dash:LiteralViewer | dash:TextAreaEditor | — | sh:Literal | xsd:hexBinary | — | — | — |
| TableGroup | csvw:table | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:TableShape | — | — | — | — | — |
| TableGroup | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Table | csvw:url | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Table | dct:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Table | dcat:keyword | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Table | csvw:column | dash:DetailsViewer | dash:BlankNodeEditor | hrishapes:ColumnShape | — | — | — | — | — |
| Column | csvw:name | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Column | csvw:title | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Column | dct:description | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |
| Column | csvw:datatype | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | — | — | — |
| Column | csvw:propertyUrl | dash:URIViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| Activity | dct:type | dash:LabelViewer | dash:URIEditor | — | sh:IRI | — | — | — | — |
| ProvenanceStatement | rdfs:label | dash:LiteralViewer | dash:TextFieldEditor | — | sh:Literal | — | True | — | — |

Reconciliation verified: 139 present (87 IRI, 51 Literal, 1 BlankNodeOrIRI) / 26 null nodeKind; all 26 null are nested sh:node. The 27th nested node is R03 Dataset/prov:wasGeneratedBy → hrishapes:ActivityShape plus BlankNodeOrIRI. Both enum pairs have IRI nodeKind. 17 uniqueLang true, three actual defaults (two HEAL and applicable legislation), 15 patterns split 13 + 2, 27 node references. Every viewer/editor present. Profile default values are independent defaults, not hasValue constraints. Regex strings are exact committed lexical text including doubled backslashes, not normalized. No raw annotations converted.

## 4. Packaging and FDP_resources

Independent shape bundles are explicitly unrelated to LinkML module boundaries. Full scope packaging is the exact mapping below, checked by schema const for frozen v2.1.0; a future approved version can revise schema contract and baseline. Bundle names use canonical class keys, publication_name preserves Properties.yaml labels (spaces). pieces array ordered exact filenames, no transitive guess. Union pieces with RDF graph semantics (deduplicate triples), concatenate neither text nor legacy headers. All pieces and combined use exact legacy paths. No headers. The existing combined graph test still requires strict union of generated pieces; compare generated to frozen graph after removing only five ontology-header fields on subjects explicitly typed owl:Ontology. Bundle test already performs this normalization.

| packaging key | Type | Rule |
| --- | --- | --- |
| bundles | canonical class → object | publication_name string; pieces ordered nonempty filename list |
| parent_child | class → array of class names | Resource children exact order |
| resources | resource name → object | parent_class canonical; property_curie exact; schema_class canonical |
| schemas_to_publish | ordered canonical class list | render publication_name |
| schema_version | string | 2.1.0 |
| input_dir | string URL | preserve existing tag-path interface (not equivalence anchor) |
| pieces_dir | string | PiecesShape |
| fair_data_point_dir | string | FairDataPointShape |
| validation_dir | string | ValidationShape |

| Bundle key | Properties.yaml name | Output filename | Ordered source pieces |
| --- | --- | --- | --- |
| Resource | Resource | Resource.ttl | ["hrishapes-resource.ttl"] |
| Dataset | Dataset | Dataset.ttl | ["hrishapes-dataset.ttl", "hrishapes-kind.ttl", "hrishapes-agent.ttl", "hrishapes-adms_identifier.ttl", "hrishapes-provenancestatement.ttl", "hrishapes-attribution.ttl", "hrishapes-relationship.ttl", "hrishapes-qualitycertificate.ttl", "hrishapes-periodoftime.ttl", "hrishapes-activity.ttl"] |
| Catalog | Catalog | Catalog.ttl | ["hrishapes-catalogue.ttl", "hrishapes-kind.ttl", "hrishapes-agent.ttl", "hrishapes-periodoftime.ttl"] |
| Distribution | Distribution | Distribution.ttl | ["hrishapes-distribution.ttl", "hrishapes-checksum.ttl", "hrishapes-periodoftime.ttl"] |
| DatasetSeries | Dataset Series | DatasetSeries.ttl | ["hrishapes-datasetseries.ttl", "hrishapes-kind.ttl", "hrishapes-agent.ttl", "hrishapes-periodoftime.ttl"] |
| DataService | Data Service | DataService.ttl | ["hrishapes-dataservice.ttl", "hrishapes-kind.ttl", "hrishapes-agent.ttl", "hrishapes-adms_identifier.ttl"] |
| TableGroup | Table Group | TableGroup.ttl | ["hrishapes-tablegroup.ttl", "hrishapes-table.ttl", "hrishapes-column.ttl"] |

| FDP_resources name | Parent class | Property CURIE | schema_class | parentRelationIri |
| --- | --- | --- | --- | --- |
| Analytics Distribution | Dataset | healthdcatap:analytics | Distribution | http://healthdataportal.eu/ns/health#analytics |
| Dataset Series | Dataset | dcat:inSeries | DatasetSeries | http://www.w3.org/ns/dcat#inSeries |
| Sample Distribution | Dataset | adms:sample | Distribution | http://www.w3.org/ns/adms#sample |
| Variable | Dataset | healthdcatap:hasVariables | TableGroup | http://healthdataportal.eu/ns/health#hasVariables |
| Data Service | Distribution | dcat:accessService | DataService | http://www.w3.org/ns/dcat#accessService |

Exact packaging mapping (all keys):

```yaml
bundles:
  Resource:
    publication_name: Resource
    pieces:
    - hrishapes-resource.ttl
  Dataset:
    publication_name: Dataset
    pieces:
    - hrishapes-dataset.ttl
    - hrishapes-kind.ttl
    - hrishapes-agent.ttl
    - hrishapes-adms_identifier.ttl
    - hrishapes-provenancestatement.ttl
    - hrishapes-attribution.ttl
    - hrishapes-relationship.ttl
    - hrishapes-qualitycertificate.ttl
    - hrishapes-periodoftime.ttl
    - hrishapes-activity.ttl
  Catalog:
    publication_name: Catalog
    pieces:
    - hrishapes-catalogue.ttl
    - hrishapes-kind.ttl
    - hrishapes-agent.ttl
    - hrishapes-periodoftime.ttl
  Distribution:
    publication_name: Distribution
    pieces:
    - hrishapes-distribution.ttl
    - hrishapes-checksum.ttl
    - hrishapes-periodoftime.ttl
  DatasetSeries:
    publication_name: Dataset Series
    pieces:
    - hrishapes-datasetseries.ttl
    - hrishapes-kind.ttl
    - hrishapes-agent.ttl
    - hrishapes-periodoftime.ttl
  DataService:
    publication_name: Data Service
    pieces:
    - hrishapes-dataservice.ttl
    - hrishapes-kind.ttl
    - hrishapes-agent.ttl
    - hrishapes-adms_identifier.ttl
  TableGroup:
    publication_name: Table Group
    pieces:
    - hrishapes-tablegroup.ttl
    - hrishapes-table.ttl
    - hrishapes-column.ttl
parent_child:
  Resource:
  - Dataset
  - Catalog
  - DataService
resources:
  Analytics Distribution:
    parent_class: Dataset
    property_curie: healthdcatap:analytics
    schema_class: Distribution
  Dataset Series:
    parent_class: Dataset
    property_curie: dcat:inSeries
    schema_class: DatasetSeries
  Sample Distribution:
    parent_class: Dataset
    property_curie: adms:sample
    schema_class: Distribution
  Variable:
    parent_class: Dataset
    property_curie: healthdcatap:hasVariables
    schema_class: TableGroup
  Data Service:
    parent_class: Distribution
    property_curie: dcat:accessService
    schema_class: DataService
schemas_to_publish:
- Resource
- Dataset
- Catalog
- Distribution
- DatasetSeries
- DataService
- TableGroup
schema_version: 2.1.0
input_dir: https://raw.githubusercontent.com/Health-RI/health-ri-metadata/refs/tags/v2.1.0/Formalisation(shacl)/Core/PiecesShape/
pieces_dir: PiecesShape
fair_data_point_dir: FairDataPointShape
validation_dir: ValidationShape

```
Generate Properties.yaml with exact schemas keys and file arrays from bundles by publication_name, parentChild from parent_child translated by publication_name, resources names unchanged with parentResource and schema publication_name, parentRelationIri expanded property_curie, schemasToPublish from schemas_to_publish in listed order, schemaVersion/inputDir/piecesDir/fairDataPointDir/validationDir from corresponding keys. Semantic comparison to frozen YAML must match all nine top-level keys, strings and ordered lists (inputDir remains v2.1.0 tag, explicit downstream contract not new baseline anchor).

## 5. Fail-fast composition and semantic checks

1. Parse YAML with duplicate-key rejection, schema check and validate (FormatChecker). Full requires exactly registry 19 classes and all properties for each, no extras; PoC scope permits subset; no release outputs in PoC. Semantic check class set equals selected SchemaView class set (registry includes Resource even when no properties). Pair set equals selected induced slots, not arbitrary subset once Phase 2 selection declared. Every class entry and actual slot has exact expanded slot_uri and exact property_curie metadata. CURIE resolve only against published table, reject missing/invalid prefixes, relative IRIs or malformed URIRef. Reject unknown pairs/duplicate expanded paths.
2. Load root SchemaView; merge imports and copy resolved Reference before mutation. Materialize class-specific attributes from induced slots to avoid changing other classes; apply all-or-nothing cardinality tuples. Reject contradictory min/max, required/recommended, multivalued/max; clear min if zero, max if null, no stale inherited fields. range_override uri only for locked 13 class ranges, clear inlined/inlined_as_list semantics. Compare before/after exact two cardinality and 13 range changes in full. Preserve metadata annotations and Reference untouched.
3. Verify all five required per-pair fields; check exact known allowed DASH term IRIs and each node target. Null means remove even if generator adds. Flag forbidden cross-key fields, datatype and nodeKind mismatch, uniqueLang nonliteral, defaults not IRIs, conflict pattern source, vocab enum mismatch with editor or nodeKind, enforce exact order and list membership for R01/R02. Validate values against §3 and Step 1A; schema validates structural shape, not every semantic triple independently. For full, assert actual counts above; for PoC assert selected target pair presence and dependency resolution, no full bundle inference.
4. set_modified() and export consolidated YAML with yaml_dumper; reload and compare effective induced slots, linkml validate and lint per mapping spec. Preserve original Reference source checksum. Generator uses exclude-annotations and adapter only allowlisted technical fields. Structural validation precedes any filesystem output; on error report canonical pair, source row and field, abort without partial generated artifacts.

## 6. Valid illustrative PoC snippet

Deliberately partial four-class selection; not an actual profile file. Schema scope poc allows omitted unrelated pairs/packaging, and the semantic checker compares selected pair closure in Phase 2; R03 is fully specified in §3 and deferred to the full implementation because Activity is outside the four-class PoC.

```yaml
schema_version: 1.0.0
profile_name: fdp
target_namespace: http://data.health-ri.nl/core/p2/
shape_suffix: Shape
base_reference_schema: schema/health-ri-core.yaml
scope: poc
classes:
  Catalog:
    sheet_name: Catalogue
    piece_filename: hrishapes-catalogue.ttl
    node_shape_name: CatalogShape
    independent_fdp_class: true
    fdp_bundle_filename: Catalog.ttl
  Dataset:
    sheet_name: Dataset
    piece_filename: hrishapes-dataset.ttl
    node_shape_name: DatasetShape
    independent_fdp_class: true
    fdp_bundle_filename: Dataset.ttl
  Distribution:
    sheet_name: Distribution
    piece_filename: hrishapes-distribution.ttl
    node_shape_name: DistributionShape
    independent_fdp_class: true
    fdp_bundle_filename: Distribution.ttl
  Kind:
    sheet_name: Kind
    piece_filename: hrishapes-kind.ttl
    node_shape_name: KindShape
    independent_fdp_class: false
properties:
  Catalog:
    dcat:dataset:
      dash:viewer: dash:URIViewer
      dash:editor: dash:URIEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
      cardinality_override:
        required: false
        recommended: true
        multivalued: true
        minimum_cardinality: 0
        maximum_cardinality: null
      range_override: uri
  Dataset:
    dct:title:
      dash:viewer: dash:LiteralViewer
      dash:editor: dash:TextFieldEditor
      sh:node: null
      sh:nodeKind: sh:Literal
      sh:datatype: null
      sh:uniqueLang: true
    dct:accessRights:
      dash:viewer: dash:LabelViewer
      dash:editor: dash:EnumSelectEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
    dcat:contactPoint:
      dash:viewer: dash:DetailsViewer
      dash:editor: dash:BlankNodeEditor
      sh:node: hrishapes:KindShape
      sh:nodeKind: null
      sh:datatype: null
    dcat:hasVersion:
      dash:viewer: dash:URIViewer
      dash:editor: dash:URIEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
      range_override: uri
    dct:modified:
      dash:viewer: dash:LiteralViewer
      dash:editor: dash:DateTimePickerEditor
      sh:node: null
      sh:nodeKind: sh:Literal
      sh:datatype: xsd:dateTime
      sh:pattern: ^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$
    hri:healthConditionOfInterest:
      dash:viewer: dash:LabelViewer
      dash:editor: dash:URIEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
    dcat:theme:
      dash:viewer: dash:LabelViewer
      dash:editor: dash:URIEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
      sh:defaultValue: http://publications.europa.eu/resource/authority/data-theme/HEAL
  Distribution:
    dct:title:
      dash:viewer: dash:LiteralViewer
      dash:editor: dash:TextFieldEditor
      sh:node: null
      sh:nodeKind: sh:Literal
      sh:datatype: null
      cardinality_override:
        required: true
        recommended: false
        multivalued: true
        minimum_cardinality: 1
        maximum_cardinality: null
      sh:uniqueLang: true
    adms:status:
      dash:viewer: dash:LabelViewer
      dash:editor: dash:EnumSelectEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
  Kind:
    vcard:hasURL:
      dash:viewer: dash:URIViewer
      dash:editor: dash:URIEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
    vcard:hasEmail:
      dash:viewer: dash:URIViewer
      dash:editor: dash:URIEditor
      sh:node: null
      sh:nodeKind: sh:IRI
      sh:datatype: null
      sh:pattern: ^mailto:.+@.+\..+$
    vcard:fn:
      dash:viewer: dash:LiteralViewer
      dash:editor: dash:TextFieldEditor
      sh:node: null
      sh:nodeKind: sh:Literal
      sh:datatype: xsd:string

```
