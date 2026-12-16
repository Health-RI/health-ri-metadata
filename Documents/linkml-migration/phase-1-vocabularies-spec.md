# Phase 1 — Vocabulary governance specification

Baseline: upstream Health-RI/health-ri-metadata develop a0643906a3f6f234d0fad6f39b44069b6edce91c; tag v2.1.0 c61ccb2415eeb4b1a803b05c3faacd4e4474e308 is NOT the equivalence target. Step 1A [manifest](phase-1-baseline-manifest.json), [inventory](phase-1-workbook-inventory.json), [audit](phase-1-shacl-discrepancy-audit.md) and [Step 1B qualification](phase-1-toolchain-qualification.md) are normative evidence. Design only; no implementation files in this step.

## 1. Authority and schema contract

Future vocabularies/vocabularies.yaml stores the vocabulary registry keyed by canonical LinkML class name then exact property CURIE. Never apply mappings globally by vocabulary URL or predicate name. Parse YAML with duplicate keys rejected; validate against [vocabularies.schema.json](schemas/vocabularies.schema.json), Draft 2020-12 and FormatChecker. schema_version 1.0.0 (contract), baseline_commit exact develop SHA, scope full or poc, entries map class → CURIE → typed rule. Full 49 pairs, all 37 linked instruction rows; poc intentionally partial. Unknown class/property/key rejected. No raw annotations. Every listed source preserves provenance and exact discovered concepts; do not fetch current vocabularies during deterministic generation, no automatic widening/narrowing. For unversioned external guidance retain URL as published, not pretend an immutable remote release; future changes require prior review and versioned revision/checksum where available. Pinned TSVs and finite lists are materialized at frozen commit.

| Field | Type/presence | Rules |
| --- | --- | --- |
| schema_version | string required | 1.0.0 |
| baseline_commit | string required | frozen develop SHA |
| scope | enum required | full &#124; poc |
| entries | nested mapping required | canonical class then exact property CURIE |
| mode | enum required | four mutually exclusive modes below |
| workbook_text | string or null required | exact workbook column D incl NA |
| sources | array required | source objects label required string, url optional absolute IRI; preserve alternatives in order |
| instructions | array required | exact row objects; empty if no instruction or illustrative partial only |
| guidance_status | enum required | listed &#124; no_prescribed_vocabulary; NA without identified source is not an invented recommendation |
| reconciliation_note | string optional | audit discrepancy/provenance |
| default_value_from_profile | true optional | lookup default by same pair; no independent value or new constraint |
| values | ordered nonempty unique IRI array required only enforced_sh_in | materialized list RDF URIRefs |
| editor_override | dash:EnumSelectEditor required only enforced_sh_in | must agree profile |
| pattern | nonempty string required only enforced_uri_pattern | exact RDF lexical regex; not semantic membership |
| tsv | object required only value_list_tsv | path, git_blob_sha, sha256, data_rows integer, columns array; exact committed record |

| Instruction row key | Type | Source |
| --- | --- | --- |
| class_label | string or null required | Sheet1 column 1 |
| property_label | string or null required | Sheet1 column 2 |
| property_curie | string or null required | Sheet1 column 3 |
| vocabulary | string or null required | Sheet1 column 4 |
| description | string or null required | Sheet1 column 5 |
| example | string or null required | Sheet1 column 6 |
| rdf_example | string or null required | Sheet1 column 7 |
| alternative_view | string or null required | Sheet1 column 8 |
| row | integer required | 2–38 |
| hyperlinks | optional map field→absolute IRI | exact cell hyperlink targets, no comment |

| Mode | Enforcement / adapter action |
| --- | --- |
| enforced_sh_in | emit exact ordered IRI list and EnumSelectEditor; both have sh:IRI from profile; no LinkML enum globally, keep Reference open conceptual RDF range |
| enforced_uri_pattern | emit only lexically exact sh:pattern; regex cannot prove membership, hierarchy descendants or terminology validity; no sh:in |
| value_list_tsv | validate file checksums and row/column contract, preserve guidance; no sh:in or pattern from TSV |
| recommended_external | open guidance, no membership constraint or editor change. NA sentinel no prescribed vocabulary is explicitly retained (including nested properties); never fabricate URL. |

## 2. All 49 reconciled pairs

Reference text and source links are exact. Instruction row numbers refer to full preservation in §4. Non-vocabulary patterns (dateTime and mailto) are profile-only, not counted here.

| Class | Exact CURIE | Mode | Workbook text | Source(s) (label / URL) | Instruction rows | Committed editor | Reconciliation / status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dataset | dct:accessRights | enforced_sh_in | http://publications.europa.eu/resource/authority/access-right | [{"label": "http://publications.europa.eu/resource/authority/access-right", "url": "http://publications.europa.eu/resource/authority/access-right"}] | [2] | dash:EnumSelectEditor | Workbook usage note and instruction row 2 require exactly the three listed alternatives; the main and tag dictionaries and committed sh:in agree on PUBLIC, RESTRICTED, NON_PUBLIC. Excel URIEditor is overridden by EnumSelectEditor. |
| Dataset | hri:anatomicalLocationCovered | enforced_uri_pattern | NA | [{"label": "http://snomed.info/id/91723000", "url": "http://snomed.info/id/91723000"}] | [3] | dash:URIEditor | Instructions require descendants of SNOMED CT 91723000; identifier-format regex cannot enforce descendant membership. Workbook vocabulary cell is NA. |
| Dataset | healthdcatap:hasCodeValues | recommended_external | NA | [] | [] | dash:URIEditor | no_prescribed_vocabulary |
| Dataset | healthdcatap:hasCodingSystem | recommended_external | NA | [] | [] | dash:URIEditor | no_prescribed_vocabulary |
| Dataset | dct:conformsTo | recommended_external | NA | [] | [] | dash:URIEditor | no_prescribed_vocabulary |
| Dataset | edam:has_topic | value_list_tsv | NA | [] | [] | dash:URIEditor | Usage note directs users to Core/ValueLists/edam-has-topic.tsv; no explicit vocabulary field, instruction row, mapping, enum or regex. |
| Dataset | dct:accrualPeriodicity | recommended_external | http://publications.europa.eu/resource/authority/frequency | [{"label": "http://publications.europa.eu/resource/authority/frequency", "url": "http://publications.europa.eu/resource/authority/frequency"}] | [4] | dash:URIEditor | listed |
| Dataset | dct:spatial | recommended_external | EU Vocabularies Continents Named Authority List | [{"label": "EU Vocabularies Continents Named Authority List", "url": "http://publications.europa.eu/resource/authority/continent"}, {"label": "EU Vocabularies Countries Named Authority List", "url": "http://publications.europa.eu/resource/authority/country"}, {"label": "EU Vocabularies Places Named Authority List", "url": "http://publications.europa.eu/resource/authority/place"}, {"label": "GeoNames", "url": "http://sws.geonames.org/"}, {"label": "https://vocabs.cbs.nl/nl/", "url": "https://vocabs.cbs.nl/nl/"}] | [5] | dash:URIEditor | listed |
| Dataset | hri:healthConditionOfInterest | enforced_uri_pattern | NA | [] | [] | dash:URIEditor | Usage note limits to disease/disorder/clinical condition concepts in the specified terminologies; regex validates URI format, not concept membership or semantic category; instructions missing. |
| Dataset | healthdcatap:healthTheme | recommended_external | NA | [] | [] | dash:URIEditor | no_prescribed_vocabulary |
| Dataset | dct:language | recommended_external | http://publications.europa.eu/resource/authority/language | [{"label": "http://publications.europa.eu/resource/authority/language", "url": "http://publications.europa.eu/resource/authority/language"}] | [6] | dash:URIEditor | listed |
| Dataset | dpv:hasLegalBasis | recommended_external | https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html#vocab-legal-basis | [{"label": "https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html#vocab-legal-basis", "url": "https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html"}, {"label": "https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html#vocab-legal-basis", "url": "https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html#vocab-legal-basis"}] | [7] | dash:URIEditor | listed |
| Dataset | schema:measurementTechnique | value_list_tsv | NA | [] | [] | dash:URIEditor | Usage note directs users to Core/ValueLists/schema-measurement-technique.tsv; no explicit vocabulary field, instruction row, mapping, enum or regex. |
| Dataset | dpv:hasPersonalData | recommended_external | https://w3c.github.io/dpv/2.0/pd/ | [{"label": "https://w3c.github.io/dpv/2.0/pd/", "url": "https://w3c.github.io/dpv/2.0/pd/"}] | [8] | dash:URIEditor | listed |
| Dataset | dpv:hasPurpose | recommended_external | https://w3c.github.io/dpv/2.1/dpv/#vocab-purposes | [{"label": "https://w3c.github.io/dpv/2.1/dpv/#vocab-purposes", "url": "https://w3c.github.io/dpv/2.1/dpv/"}, {"label": "https://w3c.github.io/dpv/2.1/dpv/#vocab-purposes", "url": "https://w3c.github.io/dpv/2.1/dpv/#vocab-purposes"}] | [9] | dash:URIEditor | listed |
| Dataset | prov:qualifiedAttribution | recommended_external | NA | [] | [] | dash:BlankNodeEditor | Indirect controlled vocabulary reference belongs to Attribution/dcat:hadRole, not a direct enum on this property. |
| Dataset | dcat:qualifiedRelation | recommended_external | NA | [] | [] | dash:BlankNodeEditor | Indirect vocabulary reference belongs to Relationship/dcat:hadRole, not a direct enum on this property. |
| Dataset | adms:status | recommended_external | https://publications.europa.eu/resource/authority/dataset-status | [{"label": "https://publications.europa.eu/resource/authority/dataset-status", "url": "https://publications.europa.eu/resource/authority/dataset-status"}] | [10] | dash:URIEditor | listed |
| Dataset | dcat:theme | recommended_external | Dataset Theme Vocabulary | [{"label": "Dataset Theme Vocabulary", "url": "http://publications.europa.eu/resource/authority/data-theme"}] | [11] | dash:URIEditor | Usage note and instructions say HEAL is required in the Health Data Catalogue; sh:defaultValue HEAL is not sh:hasValue and does not enforce inclusion. Other themes allowed. |
| Dataset | dct:type | recommended_external | Dataset-type authority table | [{"label": "Dataset-type authority table", "url": "http://publications.europa.eu/resource/authority/dataset-type"}] | [12] | dash:URIEditor | listed |
| Catalog | dct:spatial | recommended_external | EU Vocabularies Continents Named Authority List | [{"label": "EU Vocabularies Continents Named Authority List", "url": "http://publications.europa.eu/resource/authority/continent"}, {"label": "EU Vocabularies Countries Named Authority List", "url": "http://publications.europa.eu/resource/authority/country"}, {"label": "EU Vocabularies Places Named Authority List", "url": "http://publications.europa.eu/resource/authority/place"}, {"label": "GeoNames", "url": "http://sws.geonames.org/"}, {"label": "https://vocabs.cbs.nl/nl/", "url": "https://vocabs.cbs.nl/nl/"}] | [13] | dash:URIEditor | listed |
| Catalog | dct:language | recommended_external | http://publications.europa.eu/resource/authority/language | [{"label": "http://publications.europa.eu/resource/authority/language", "url": "http://publications.europa.eu/resource/authority/language"}] | [14] | dash:URIEditor | listed |
| Catalog | dct:license | recommended_external | https://definities.geostandaarden.nl/dcat-ap-nl/nl/ | [{"label": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/", "url": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/"}] | [15] | dash:URIEditor | listed |
| Catalog | dcat:themeTaxonomy | recommended_external | NA | [] | [] | dash:URIEditor | Usage note requires at least NAL:data-theme; no sh:hasValue or other membership constraint. Vocabulary cell NA and instruction row absent. |
| Agent | dct:spatial | recommended_external | https://publications.europa.eu/resource/authority/country | [{"label": "https://publications.europa.eu/resource/authority/country", "url": "https://publications.europa.eu/resource/authority/country"}] | [16] | dash:URIEditor | Instruction row 16 says country of Catalogue despite the Agent class/property; workbook note says this property will be deprecated. |
| Agent | dct:identifier | recommended_external | ORCID: https://orcid.org/<br>ROR: https://ror.org/<br>ISNI: https://isni.org/page/search-database/<br>TOOI: https://standaarden.overheid.nl/tooi/waardelijsten/<br>Wikidata: https://www.wikidata.org/wiki/Wikidata:Main_Page | [{"label": "https://orcid.org/", "url": "https://orcid.org/"}, {"label": "https://ror.org/", "url": "https://ror.org/"}, {"label": "https://isni.org/page/search-database/", "url": "https://isni.org/page/search-database/"}, {"label": "https://standaarden.overheid.nl/tooi/waardelijsten/", "url": "https://standaarden.overheid.nl/tooi/waardelijsten/"}, {"label": "https://www.wikidata.org/wiki/Wikidata:Main_Page", "url": "https://www.wikidata.org/wiki/Wikidata:Main_Page"}] | [17] | dash:TextFieldEditor | Workbook recommends ORCID/ROR and allows other identifiers, instructions mention ORCID/ROR/ISNI/TOOI/Wikidata; workbook and committed shape use a literal/text-field editor, not enforceable URI membership. Not a schema error by itself. |
| Agent | healthdcatap:publishertype | recommended_external | https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf | [{"label": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf", "url": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf"}] | [18] | dash:URIEditor | Usage note lists eleven ADMS publisher types and indicates deprecation in next major release; no sh:in or pattern in committed shape; instructions refer to the ADMS list. |
| Agent | dct:type | recommended_external | https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf | [{"label": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf", "url": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf"}] | [19] | dash:URIEditor | listed |
| Distribution | dcatap:availability | recommended_external | http://publications.europa.eu/resource/authority/planned-availability | [{"label": "http://publications.europa.eu/resource/authority/planned-availability", "url": "http://publications.europa.eu/resource/authority/planned-availability"}] | [20] | dash:URIEditor | listed |
| Distribution | dcat:compressFormat | recommended_external | IANA Media Types | [{"label": "IANA Media Types", "url": "http://www.iana.org/assignments/media-types/media-types.xhtml"}] | [21] | dash:URIEditor | listed |
| Distribution | dct:format | recommended_external | http://publications.europa.eu/resource/authority/file-type | [{"label": "http://publications.europa.eu/resource/authority/file-type", "url": "http://publications.europa.eu/resource/authority/file-type"}] | [22] | dash:URIEditor | listed |
| Distribution | dct:language | recommended_external | http://publications.europa.eu/resource/authority/language | [{"label": "http://publications.europa.eu/resource/authority/language", "url": "http://publications.europa.eu/resource/authority/language"}] | [23] | dash:URIEditor | listed |
| Distribution | dct:license | recommended_external | https://definities.geostandaarden.nl/dcat-ap-nl/nl/ | [{"label": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/", "url": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/"}] | [24] | dash:URIEditor | Instruction row 24 says not-open or CC0; workbook says Creative Commons for public and not-open for most non-public distributions. Committed shape has neither enum nor pattern. Clarify narrower instruction vs workbook guidance. |
| Distribution | dcat:mediaType | recommended_external | IANA Media Types | [{"label": "IANA Media Types", "url": "http://www.iana.org/assignments/media-types/media-types.xhtml"}] | [25] | dash:URIEditor | Workbook prioritizes IANA but permits other ontologies such as ZonMw when unavailable; instructions row 25 only mentions IANA. No SHACL vocabulary membership restriction. |
| Distribution | dcat:packageFormat | recommended_external | IANA Media Types | [{"label": "IANA Media Types", "url": "http://www.iana.org/assignments/media-types/media-types.xhtml"}] | [26] | dash:URIEditor | listed |
| Distribution | adms:status | enforced_sh_in | <br>EU Vocabularies Distribution Status | [{"label": "\nEU Vocabularies Distribution Status", "url": "http://publications.europa.eu/resource/authority/distribution-status"}] | [27] | dash:EnumSelectEditor | R01: Excel usage note says Completed, Deprecated, Under Development or Withdrawn; preserve nine committed IRIs in exact order. No narrowing. |
| DatasetSeries | dct:accrualPeriodicity | recommended_external | http://publications.europa.eu/resource/authority/frequency | [{"label": "http://publications.europa.eu/resource/authority/frequency", "url": "http://publications.europa.eu/resource/authority/frequency"}] | [28] | dash:URIEditor | listed |
| DatasetSeries | dct:spatial | recommended_external | EU Vocabularies Continents Named Authority List | [{"label": "EU Vocabularies Continents Named Authority List", "url": "http://publications.europa.eu/resource/authority/continent"}, {"label": "EU Vocabularies Countries Named Authority List", "url": "http://publications.europa.eu/resource/authority/country"}, {"label": "EU Vocabularies Places Named Authority List", "url": "http://publications.europa.eu/resource/authority/place"}, {"label": "GeoNames", "url": "http://sws.geonames.org/"}, {"label": "https://vocabs.cbs.nl/nl/", "url": "https://vocabs.cbs.nl/nl/"}] | [29] | dash:URIEditor | listed |
| DataService | dct:accessRights | recommended_external | http://publications.europa.eu/resource/authority/access-right | [{"label": "http://publications.europa.eu/resource/authority/access-right", "url": "http://publications.europa.eu/resource/authority/access-right"}] | [30] | dash:URIEditor | R02: recommended/open external guidance only, no sh:in; dash:URIEditor. metadata-automation#48. |
| DataService | dct:format | recommended_external | http://publications.europa.eu/resource/authority/file-type | [{"label": "http://publications.europa.eu/resource/authority/file-type", "url": "http://publications.europa.eu/resource/authority/file-type"}] | [31] | dash:URIEditor | listed |
| DataService | dct:language | recommended_external | http://publications.europa.eu/resource/authority/language | [{"label": "http://publications.europa.eu/resource/authority/language", "url": "http://publications.europa.eu/resource/authority/language"}] | [32] | dash:URIEditor | listed |
| DataService | dct:license | recommended_external | https://definities.geostandaarden.nl/dcat-ap-nl/nl/ | [{"label": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/", "url": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/"}] | [33] | dash:URIEditor | listed |
| DataService | dcat:theme | recommended_external | Dataset Theme Vocabulary | [{"label": "Dataset Theme Vocabulary", "url": "https://publications.europa.eu/resource/authority/data-theme"}] | [34] | dash:URIEditor | Usage note says most data services use HEAL; default agrees, not a mandatory value. |
| Attribution | dcat:hadRole | recommended_external | https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xml<br>or<br>https://jats4r.niso.org/credit-taxonomy/#table-1-credit-terms-and-urls | [{"label": "https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xml", "url": "https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xml"}, {"label": "https://jats4r.niso.org/credit-taxonomy/#table-1-credit-terms-and-urls", "url": "https://jats4r.niso.org/credit-taxonomy/#table-1-credit-terms-and-urls"}] | [35] | dash:URIEditor | listed |
| Relationship | dcat:hadRole | recommended_external | IANA Link Relations: https://www.iana.org/assignments/link-relations/link-relations.xhtml<br>or<br>ISO Codelist: https://standards.iso.org/iso/19115/resources/Codelists/gml/DS_AssociationTypeCode.xml | [{"label": "https://www.iana.org/assignments/link-relations/link-relations.xhtml", "url": "https://www.iana.org/assignments/link-relations/link-relations.xhtml"}, {"label": "https://standards.iso.org/iso/19115/resources/Codelists/gml/DS_AssociationTypeCode.xml", "url": "https://standards.iso.org/iso/19115/resources/Codelists/gml/DS_AssociationTypeCode.xml"}] | [36] | dash:URIEditor | listed |
| Checksum | spdx:algorithm | recommended_external | https://spdx.org/rdf/terms/#d4e2129 | [{"label": "https://spdx.org/rdf/terms/#d4e2129", "url": "https://spdx.org/rdf/terms/"}, {"label": "https://spdx.org/rdf/terms/#d4e2129", "url": "https://spdx.org/rdf/terms/#d4e2129"}] | [37] | dash:URIEditor | listed |
| Column | csvw:datatype | recommended_external | https://w3c.github.io/csvw/metadata/#datatypes | [{"label": "https://w3c.github.io/csvw/metadata/#datatypes", "url": "https://w3c.github.io/csvw/metadata/"}, {"label": "https://w3c.github.io/csvw/metadata/#datatypes", "url": "https://w3c.github.io/csvw/metadata/#datatypes"}] | [] | dash:TextFieldEditor | Dedicated CSVW datatype vocabulary and example labels (string/integer/boolean), but absent from instructions and no enum or regex. Literal TextFieldEditor is consistent with workbook. |
| Column | csvw:propertyUrl | recommended_external | NA | [] | [] | dash:URIEditor | Open reference to a semantic property in arbitrary vocabularies, not a specified closed value list. |
| Activity | dct:type | recommended_external | Health Activity NAL | [{"label": "Health Activity NAL", "url": "https://hdeu-dcat.data.health.europa.eu/resource/authority/health-activity"}] | [38] | dash:URIEditor | listed |

Mode counts: {"enforced_sh_in": 2, "enforced_uri_pattern": 2, "recommended_external": 43, "value_list_tsv": 2}.

## 3. Exact enforced lists, patterns, defaults and TSVs

**Dataset / dct:accessRights** — exact committed ordered IRI list:

1. http://publications.europa.eu/resource/authority/access-right/PUBLIC
2. http://publications.europa.eu/resource/authority/access-right/RESTRICTED
3. http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC

**Dataset / hri:anatomicalLocationCovered** — exact RDF lexical pattern (JSON string; decode once):

```json
"^http://snomed\\.info/id/[0-9]{6,18}$"
```

**Dataset / hri:healthConditionOfInterest** — exact RDF lexical pattern (JSON string; decode once):

```json
"^(http://snomed[.]info/id/[0-9]+|http://id[.]who[.]int/icd/entity/[0-9]+|http://id[.]who[.]int/icd/release/10/([0-9]{4}/)?[A-Za-z0-9][A-Za-z0-9.-]*|http://id[.]who[.]int/icd/release/11/.+|http://www[.]orpha[.]net/ORDO/Orphanet_[0-9]+)$"
```

**Distribution / adms:status** — exact committed ordered IRI list:

1. http://publications.europa.eu/resource/authority/distribution-status/COMPLETED
2. http://publications.europa.eu/resource/authority/distribution-status/DEVELOP
3. http://publications.europa.eu/resource/authority/distribution-status/WITHDRAWN
4. http://publications.europa.eu/resource/authority/distribution-status/PLANNED
5. http://publications.europa.eu/resource/authority/distribution-status/ARCHIVE
6. http://publications.europa.eu/resource/authority/distribution-status/ONGOING
7. http://publications.europa.eu/resource/authority/distribution-status/REQUIRED
8. http://publications.europa.eu/resource/authority/distribution-status/OP_DATPRO
9. http://publications.europa.eu/resource/authority/distribution-status/DEPRECATED

R01: Distribution/adms:status Excel states four labels (Completed, Deprecated, Under Development, Withdrawn), while committed list has nine ordered IRIs. Preserve all nine and EnumSelectEditor; record discrepancy, no narrowing. R02: Dataset/dct:accessRights only has 3-value list and EnumSelectEditor; DataService/dct:accessRights retains URIEditor and no sh:in; class-aware even with identical source URL (metadata-automation#48). Both enum pairs retain sh:IRI. Dataset/dcat:theme and DataService/dcat:theme each have the IRI http://publications.europa.eu/resource/authority/data-theme/HEAL default, not hasValue, not enum, not dct:theme; profile is authoritative, vocabulary record points to profile. Dataset/dcatap:applicableLegislation profile default IRI http://data.europa.eu/eli/reg/2025/327/oj. Values and patterns are never inferred from usage note/source URL. For anatomy, regex does not verify descendants of SNOMED root 91723000; for clinical conditions regex does not validate membership. Preserve actual lexical escaping.

| TSV path | Data rows (excluding header) | Columns | Git blob SHA | SHA-256 |
| --- | --- | --- | --- | --- |
| Formalisation(shacl)/Core/ValueLists/edam-has-topic.tsv | 9 | ["iri", "label", "source_vocabulary"] | 1131b0410a71fc98d140820ea9fdadb16cad9ec9 | b240b8b3845a726588c429cb2d625bca636b0e86627a303fa230d64e1a79079b |
| Formalisation(shacl)/Core/ValueLists/schema-measurement-technique.tsv | 27 | ["iri", "label", "source_vocabulary"] | dbce3c52bc3a2043e6573c1943a014bef1d6a6e4 | f7b82a1f2b83e2f0491d5723d24d9a52d8ef4c3cffab7fc3335cbcdf6c216c31 |

Both have one header row: totals 10 and 28 lines respectively. ValueLists README documents pre-release EDAM Bioimaging IRI resolver limitations; preserve original identifiers and review only on approved future update. No live lookup required for current generation.

## 4. Complete controlled-vocabulary instruction workbook content (37 rows)

Preserve exact text, examples (documentation only) and hyperlinks for every field. The JSON-compatible row records below are canonical field mapping; null means blank. All comments excluded; G15 (question re LicenseDocument / ADMS type) and D18 (new publisher-type release URL) are unreviewed notes, not normative, retained only in archived workbook.

### Sheet1 row 2: Dataset / dct:accessRights

```json
{
  "class_label": "Dataset",
  "property_label": "access rights",
  "property_curie": "dct:accessRights",
  "vocabulary": "http://publications.europa.eu/resource/authority/access-right",
  "description": "The EU authority table, containing values for access rights of the Dataset. You can choose between the values PUBLIC, NON_PUBLIC and RESTRICTED, even though in the vocabulary itself more values are included. Depending on the value that is choosed here, one of the three different versions of HealthDCAT-AP will be used. ",
  "example": "http://publications.europa.eu/resource/authority/access-right/PUBLIC",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dct:accessRights                <http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/access-right",
  "row": 2,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/access-right",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/access-right"
  }
}
```

### Sheet1 row 3: Dataset / hri:anatomicalLocationCovered

```json
{
  "class_label": "Dataset",
  "property_label": "anatomical location covered",
  "property_curie": "hri:anatomicalLocationCovered",
  "vocabulary": "Children of http://snomed.info/id/91723000",
  "description": "Select the relevant anatomical structure from SNOMED CT. Multiple anatomical locations can be provided.",
  "example": "http://snomed.info/id/39607008",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> hri:anatomicalLocationCovered                <http://snomed.info/id/39607008>.",
  "alternative_view": null,
  "row": 3,
  "hyperlinks": {
    "vocabulary": "http://snomed.info/id/91723000",
    "example": "http://snomed.info/id/39607008"
  }
}
```

### Sheet1 row 4: Dataset / dct:accrualPeriodicity

```json
{
  "class_label": "Dataset",
  "property_label": "frequency",
  "property_curie": "dct:accrualPeriodicity",
  "vocabulary": "http://publications.europa.eu/resource/authority/frequency",
  "description": "EU authority table, containing possible values to use in order to describe the frequency at which the dataset is updated.",
  "example": "http://publications.europa.eu/resource/authority/frequency/WEEKLY",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dct:accrualPeriodicity              <http://publications.europa.eu/resource/authority/frequency/WEEKLY>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/frequency",
  "row": 4,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/frequency",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/frequency"
  }
}
```

### Sheet1 row 5: Dataset / dct:spatial

```json
{
  "class_label": "Dataset",
  "property_label": "geographical coverage",
  "property_curie": "dct:spatial",
  "vocabulary": "http://publications.europa.eu/resource/authority/continent\nhttp://publications.europa.eu/resource/authority/country\nhttp://publications.europa.eu/resource/authority/place\nhttp://sws.geonames.org/\nhttps://vocabs.cbs.nl/nl/\n",
  "description": "For this property you can use controlled vocabularies depending on which best represents your dataset. The EU provides three relevant authority tables - for continent, country, and place, with country codes aligned to ISO standards where applicable. Your choice depends on the granularity of the geographical coverage: for example, if your dataset covers the entire Netherlands, you can use http://publications.europa.eu/resource/authority/country/NLD from the Country authority table, while for a specific city you should check the Place authority table. Since the Place table has limited coverage, you can also use Geonames, a widely used geographical database with global coverage, or CBS vocabularies, which focus on places in the Netherlands. In general, prefer EU authority URIs first, then Geonames, and finally national vocabularies for finer-grained locations.",
  "example": "Example for Dataset covering the Netherlands: http://publications.europa.eu/resource/authority/country/NLD;\nExample for Dataset covering Utrecht:\nhttps://sws.geonames.org/2745912/",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dct:spatial     <http://publications.europa.eu/resource/authority/country/NLD>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/continent\n\nhttps://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country\n\nhttps://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/place",
  "row": 5
}
```

### Sheet1 row 6: Dataset / dct:language

```json
{
  "class_label": "Dataset",
  "property_label": "language",
  "property_curie": "dct:language",
  "vocabulary": "http://publications.europa.eu/resource/authority/language",
  "description": "Choose the language of the dataset in the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/language/NDL",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dct:language <http://publications.europa.eu/resource/authority/language/NDL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language",
  "row": 6,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/language",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language"
  }
}
```

### Sheet1 row 7: Dataset / dpv:hasLegalBasis

```json
{
  "class_label": "Dataset",
  "property_label": "legal basis",
  "property_curie": "dpv:hasLegalBasis",
  "vocabulary": "https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html#vocab-legal-basis",
  "description": "You can select one of the subclasses of dpv:LegalBasis to describe the legal basis for processing your dataset. All possible options are defined in the DPV ontology, including Consent, Contract, LegalObligation, LegitimateInterest, VitalInterest, etc. Some of these have further subclasses for more precise specification; for example, Consent can be specialized as InformedConsent → ExpressedConsent → ExplicitlyExpressedConsent. Choose the term that best reflects the legal basis applicable to your dataset.",
  "example": "https://w3id.org/dpv#DataTransferLegalBasis",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dpv:hasLegalBasis            <https://w3id.org/dpv#DataTransferLegalBasis>.",
  "alternative_view": null,
  "row": 7,
  "hyperlinks": {
    "vocabulary": "https://w3c.github.io/dpv/2.0/dpv/modules/legal_basis.html"
  }
}
```

### Sheet1 row 8: Dataset / dpv:hasPersonalData

```json
{
  "class_label": "Dataset",
  "property_label": "personal data",
  "property_curie": "dpv:hasPersonalData",
  "vocabulary": "https://w3c.github.io/dpv/2.0/pd/",
  "description": "For this propery, you should specify the type(s) of personal data that your dataset contains or processes. These types are defined in the DPV ontology and include classes such as dpv:Age, dpv:BirthDate and dpv:Gender. Choose the classes that describe personal data inside your Dataset.",
  "example": "https://w3id.org/dpv/pd#Age",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dpv:hasPersonalData      <https://w3id.org/dpv/pd#Age>, <https://w3c.github.io/dpv/2.0/pd/#BirthDate>, <https://w3c.github.io/dpv/2.0/pd/#Gender>.",
  "alternative_view": null,
  "row": 8,
  "hyperlinks": {
    "vocabulary": "https://w3c.github.io/dpv/2.0/pd/"
  }
}
```

### Sheet1 row 9: Dataset / dpv:hasPurpose

```json
{
  "class_label": "Dataset",
  "property_label": "purpose",
  "property_curie": "dpv:hasPurpose",
  "vocabulary": "https://w3c.github.io/dpv/2.1/dpv/#vocab-purposes",
  "description": "Choose the purposes that describe your Dataset from the DPV Purposes, which include classes such as dpv:PublicBenefit, dpv:CommercialPurpose, dpv:Marketing, and dpv:NonCommercialPurpose. ",
  "example": "https://w3id.org/dpv#NonCommercialPurpose",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dpv:hasPurpose <https://w3id.org/dpv#NonCommercialPurpose>.",
  "alternative_view": null,
  "row": 9,
  "hyperlinks": {
    "vocabulary": "https://w3c.github.io/dpv/2.1/dpv/"
  }
}
```

### Sheet1 row 10: Dataset / adms:status

```json
{
  "class_label": "Dataset",
  "property_label": "status",
  "property_curie": "adms:status",
  "vocabulary": "https://publications.europa.eu/resource/authority/dataset-status",
  "description": "Choose the status of the dataset in the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/dataset-status/COMPLETED",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> adms:status <http://publications.europa.eu/resource/authority/dataset-status/COMPLETED>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/dataset-status",
  "row": 10,
  "hyperlinks": {
    "vocabulary": "https://publications.europa.eu/resource/authority/dataset-status",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/dataset-status"
  }
}
```

### Sheet1 row 11: Dataset / dcat:theme

```json
{
  "class_label": "Dataset",
  "property_label": "theme",
  "property_curie": "dcat:theme",
  "vocabulary": "http://publications.europa.eu/resource/authority/data-theme",
  "description": "Choose the theme(s) of the dataset in the EU authority table. In the Health Data Catalogue, all datasets will use the theme 'HEAL' (http://publications.europa.eu/resource/authority/data-theme/HEAL), but additional values from the same vocabulary are allowed.",
  "example": "http://publications.europa.eu/resource/authority/data-theme/HEAL",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dcat:theme <http://publications.europa.eu/resource/authority/data-theme/HEAL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/data-theme",
  "row": 11,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/data-theme",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/data-theme"
  }
}
```

### Sheet1 row 12: Dataset / dct:type

```json
{
  "class_label": "Dataset",
  "property_label": "type",
  "property_curie": "dct:type",
  "vocabulary": "http://publications.europa.eu/resource/authority/dataset-type",
  "description": "Choose the type of the dataset in the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/dataset-type/SYNTHETIC_DATA",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dct:type <http://publications.europa.eu/resource/authority/dataset-type/SYNTHETIC_DATA>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/dataset-type",
  "row": 12,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/dataset-type",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/dataset-type"
  }
}
```

### Sheet1 row 13: Catalog / dct:spatial

```json
{
  "class_label": "Catalog",
  "property_label": "geographical coverage",
  "property_curie": "dct:spatial",
  "vocabulary": "http://publications.europa.eu/resource/authority/continent\nhttp://publications.europa.eu/resource/authority/country\nhttp://publications.europa.eu/resource/authority/place\nhttp://sws.geonames.org/\nhttps://vocabs.cbs.nl/nl/\n",
  "description": "For this property you can use controlled vocabularies depending on which best represents your catalogue. The EU provides three relevant authority tables - for continent, country, and place, with country codes aligned to ISO standards where applicable. Your choice depends on the granularity of the geographical coverage: for example, if your catalogue covers the entire Netherlands, you can use http://publications.europa.eu/resource/authority/country/NLD from the Country authority table, while for a specific city you should check the Place authority table. Since the Place table has limited coverage, you can also use Geonames, a widely used geographical database with global coverage, or CBS vocabularies, which focus on places in the Netherlands. In general, prefer EU authority URIs first, then Geonames, and finally national vocabularies for finer-grained locations.",
  "example": "Example for Catalog covering the Netherlands: http://publications.europa.eu/resource/authority/country/NLD;\nExample for Catalog covering Utrecht:\nhttps://sws.geonames.org/2745912/",
  "rdf_example": "<http://example.healthdata.nl/set/catalog> dct:spatial     <http://publications.europa.eu/resource/authority/country/NLD>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/continent\n\nhttps://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country\n\nhttps://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/place",
  "row": 13
}
```

### Sheet1 row 14: Catalog / dct:language

```json
{
  "class_label": "Catalog",
  "property_label": "language",
  "property_curie": "dct:language",
  "vocabulary": "http://publications.europa.eu/resource/authority/language",
  "description": "Choose the language of the catalog in the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/language/NDL",
  "rdf_example": "<http://example.healthdata.nl/set/catalog> dct:language <http://publications.europa.eu/resource/authority/language/NDL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language",
  "row": 14,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/language",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language"
  }
}
```

### Sheet1 row 15: Catalog / dct:license

```json
{
  "class_label": "Catalog",
  "property_label": "licence",
  "property_curie": "dct:license",
  "vocabulary": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/",
  "description": "Choose a license that is applicable to your Catalog. You can choose one from the DCAT-AP NL provided list, which uses Creative Commons licenses. If you need help choosing one, it is recommended to use the chooser tool from Creative Commons (https://creativecommons.org/chooser/).",
  "example": "https://creativecommons.org/licenses/by/4.0/",
  "rdf_example": "<http://example.healthdata.nl/set/dataset> dct:license <https://creativecommons.org/licenses/by/4.0/>.",
  "alternative_view": null,
  "row": 15,
  "hyperlinks": {
    "vocabulary": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/"
  }
}
```

### Sheet1 row 16: Agent / dct:spatial

```json
{
  "class_label": "Agent",
  "property_label": "country",
  "property_curie": "dct:spatial",
  "vocabulary": "https://publications.europa.eu/resource/authority/country",
  "description": "Choose country of the Catalogue from the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/country/NLD",
  "rdf_example": "<http://example.healthdata.nl/set/agent> dct:spatial <http://publications.europa.eu/resource/authority/country/NLD>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country",
  "row": 16,
  "hyperlinks": {
    "vocabulary": "https://publications.europa.eu/resource/authority/country",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country"
  }
}
```

### Sheet1 row 17: Agent / dct:identifier

```json
{
  "class_label": "Agent",
  "property_label": "identifier",
  "property_curie": "dct:identifier",
  "vocabulary": "ORCID: https://orcid.org/\nROR: https://ror.org/\nISNI: https://isni.org/page/search-database/\nTOOI: https://standaarden.overheid.nl/tooi/waardelijsten/\nWikidata: https://www.wikidata.org/wiki/Wikidata:Main_Page",
  "description": "Provide an ORCID identifier for person, ROR for organization. If these are not available, it is also allowed to use ISNI, TOOI or Wikidata.",
  "example": "ORCID: https://orcid.org/0000-0002-1825-0097\nROR: https://ror.org/04dkp9463\nISNI: https://isni.org/isni/0000000084992262\nTOOI: \nhttps://identifier.overheid.nl/tooi/id/gemeente/gm0363\nWikidata: https://www.wikidata.org/wiki/Q214341",
  "rdf_example": "<http://example.healthdata.nl/set/agent> dct:identifier <https://ror.org/04dkp9463>.",
  "alternative_view": null,
  "row": 17
}
```

### Sheet1 row 18: Agent / healthdcatap:publishertype

```json
{
  "class_label": "Agent",
  "property_label": "publisher type",
  "property_curie": "healthdcatap:publishertype",
  "vocabulary": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf",
  "description": "Choose the publisher type from the ADMS publishertype list.",
  "example": "http://purl.org/adms/publishertype/Academia-ScientificOrganisation",
  "rdf_example": "<http://example.healthdata.nl/set/agent> healthdcatap:publishertype <http://purl.org/adms/publishertype/Academia-ScientificOrganisation>.",
  "alternative_view": null,
  "row": 18,
  "hyperlinks": {
    "vocabulary": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf"
  }
}
```

### Sheet1 row 19: Agent / dct:type

```json
{
  "class_label": "Agent",
  "property_label": "type",
  "property_curie": "dct:type",
  "vocabulary": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf",
  "description": "Choose the type of Agent from the ADMS publishertype list.",
  "example": "http://purl.org/adms/publishertype/Academia-ScientificOrganisation",
  "rdf_example": "<http://example.healthdata.nl/set/agent> dct:type <http://purl.org/adms/publishertype/Academia-ScientificOrganisation>.",
  "alternative_view": null,
  "row": 19,
  "hyperlinks": {
    "vocabulary": "https://raw.githubusercontent.com/SEMICeu/ADMS-AP/master/purl.org/ADMS_SKOS_v1.00.rdf"
  }
}
```

### Sheet1 row 20: Distribution / dcatap:availability

```json
{
  "class_label": "Distribution",
  "property_label": "availability",
  "property_curie": "dcatap:availability",
  "vocabulary": "http://publications.europa.eu/resource/authority/planned-availability",
  "description": "Choose the availability of the Distribution from the EU Authority table.",
  "example": "http://publications.europa.eu/resource/authority/planned-availability/AVAILABLE",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> dcatap:availability <http://publications.europa.eu/resource/authority/planned-availability/AVAILABLE>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/dataset/-/resource?uri=http://publications.europa.eu/resource/dataset/planned-availability",
  "row": 20,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/planned-availability",
    "example": "http://publications.europa.eu/resource/authority/planned-availability/AVAILABLE",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/dataset/-/resource?uri=http://publications.europa.eu/resource/dataset/planned-availability"
  }
}
```

### Sheet1 row 21: Distribution / dcat:compressFormat

```json
{
  "class_label": "Distribution",
  "property_label": "compression format",
  "property_curie": "dcat:compressFormat",
  "vocabulary": "http://www.iana.org/assignments/media-types/media-types.xhtml",
  "description": "Choose the compression format of the Distribution from the IANA media type list.",
  "example": "https://www.iana.org/assignments/media-types/application/gzip",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> dcat:compressFormat <https://www.iana.org/assignments/media-types/application/gzip>.",
  "alternative_view": null,
  "row": 21,
  "hyperlinks": {
    "vocabulary": "http://www.iana.org/assignments/media-types/media-types.xhtml"
  }
}
```

### Sheet1 row 22: Distribution / dct:format

```json
{
  "class_label": "Distribution",
  "property_label": "format",
  "property_curie": "dct:format",
  "vocabulary": "http://publications.europa.eu/resource/authority/file-type",
  "description": "Choose the format of the Distribution from the EU Authority table.",
  "example": "http://publications.europa.eu/resource/authority/file-type/CSV",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> dct:format <http://publications.europa.eu/resource/authority/file-type/CSV>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/file-type",
  "row": 22,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/file-type",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/file-type"
  }
}
```

### Sheet1 row 23: Distribution / dct:language

```json
{
  "class_label": "Distribution",
  "property_label": "language",
  "property_curie": "dct:language",
  "vocabulary": "http://publications.europa.eu/resource/authority/language",
  "description": "Choose the language of the distribution in the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/language/NDL",
  "rdf_example": "<http://example.healthdata.nl/set/catalog> dct:language <http://publications.europa.eu/resource/authority/language/NDL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language",
  "row": 23,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/language",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language"
  }
}
```

### Sheet1 row 24: Distribution / dct:license

```json
{
  "class_label": "Distribution",
  "property_label": "licence",
  "property_curie": "dct:license",
  "vocabulary": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/",
  "description": "For license of Distribution, please choose between \"not-open\" licence for non-public data or \"CC0\" for public data.",
  "example": "Non-public data: https://definities.geostandaarden.nl/dcat-ap-nl/id/waardelijst/licenties/niet_open \nPublic data: http://creativecommons.org/publicdomain/zero/1.0/deed.nl",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> dct:license <https://creativecommons.org/publicdomain/zero/1.0/deed.nl>.",
  "alternative_view": null,
  "row": 24,
  "hyperlinks": {
    "vocabulary": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/"
  }
}
```

### Sheet1 row 25: Distribution / dcat:mediaType

```json
{
  "class_label": "Distribution",
  "property_label": "media type",
  "property_curie": "dcat:mediaType",
  "vocabulary": "http://www.iana.org/assignments/media-types/media-types.xhtml",
  "description": "Choose the media type of the Distribution from the IANA media type list.",
  "example": "https://www.iana.org/assignments/media-types/text/csv",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> dcat:mediaType <https://www.iana.org/assignments/media-types/text/csv>.",
  "alternative_view": null,
  "row": 25,
  "hyperlinks": {
    "vocabulary": "http://www.iana.org/assignments/media-types/media-types.xhtml"
  }
}
```

### Sheet1 row 26: Distribution / dcat:packageFormat

```json
{
  "class_label": "Distribution",
  "property_label": "packaging format",
  "property_curie": "dcat:packageFormat",
  "vocabulary": "http://www.iana.org/assignments/media-types/media-types.xhtml",
  "description": "Choose the package format of the Distribution from the IANA media type list.",
  "example": "https://www.iana.org/assignments/media-types/application/vnd.microsoft.portable-executable",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> dcat:packageFormat <https://www.iana.org/assignments/media-types/application/vnd.microsoft.portable-executable>.",
  "alternative_view": null,
  "row": 26,
  "hyperlinks": {
    "vocabulary": "http://www.iana.org/assignments/media-types/media-types.xhtml"
  }
}
```

### Sheet1 row 27: Distribution / adms:status

```json
{
  "class_label": "Distribution",
  "property_label": "status",
  "property_curie": "adms:status",
  "vocabulary": "http://publications.europa.eu/resource/authority/distribution-status",
  "description": "Choose the status of the distribution from the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/distribution-status/COMPLETED",
  "rdf_example": "<http://example.healthdata.nl/set/distribution> adms:status <http://publications.europa.eu/resource/authority/distribution-status/COMPLETED>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/distribution-status",
  "row": 27,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/distribution-status",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/distribution-status"
  }
}
```

### Sheet1 row 28: Dataset Series / dct:accrualPeriodicity

```json
{
  "class_label": "Dataset Series",
  "property_label": "frequency",
  "property_curie": "dct:accrualPeriodicity",
  "vocabulary": "http://publications.europa.eu/resource/authority/frequency",
  "description": "Choose the frequency with which items are added to a collectio from the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/frequency/ANNUAL",
  "rdf_example": "<http://example.healthdata.nl/set/dataset-series> dct:accrualPeriodicity <http://publications.europa.eu/resource/authority/frequency/ANNUAL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/frequency",
  "row": 28,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/frequency",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/frequency"
  }
}
```

### Sheet1 row 29: Dataset Series / dct:spatial

```json
{
  "class_label": "Dataset Series",
  "property_label": "geographical coverage",
  "property_curie": "dct:spatial",
  "vocabulary": "http://publications.europa.eu/resource/authority/continent\nhttp://publications.europa.eu/resource/authority/country\nhttp://publications.europa.eu/resource/authority/place\nhttp://sws.geonames.org/\nhttps://vocabs.cbs.nl/nl/\n",
  "description": "For this property you can use controlled vocabularies depending on which best represents your dataset series. The EU provides three relevant authority tables - for continent, country, and place, with country codes aligned to ISO standards where applicable. Your choice depends on the granularity of the geographical coverage: for example, if your dataset series covers the entire Netherlands, you can use http://publications.europa.eu/resource/authority/country/NLD from the Country authority table, while for a specific city you should check the Place authority table. Since the Place table has limited coverage, you can also use Geonames, a widely used geographical database with global coverage, or CBS vocabularies, which focus on places in the Netherlands. In general, prefer EU authority URIs first, then Geonames, and finally national vocabularies for finer-grained locations.",
  "example": "Example for Dataset Seriescovering the Netherlands: http://publications.europa.eu/resource/authority/country/NLD;\nExample for Dataset Series covering Utrecht:\nhttps://sws.geonames.org/2745912/",
  "rdf_example": "<http://example.healthdata.nl/set/dataset-series> dct:spatial     <http://publications.europa.eu/resource/authority/country/NLD>.",
  "alternative_view": "\"https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/continent\n\nhttps://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/country\n\nhttps://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/place\"",
  "row": 29
}
```

### Sheet1 row 30: Data Service / dct:accessRights

```json
{
  "class_label": "Data Service",
  "property_label": "access rights",
  "property_curie": "dct:accessRights",
  "vocabulary": "http://publications.europa.eu/resource/authority/access-right",
  "description": "Choose the term for the access rights of the data service from the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/access-right/RESTRICTED",
  "rdf_example": "<http://example.healthdata.nl/set/data-service> dct:accessRights <http://publications.europa.eu/resource/authority/access-right/RESTRICTED>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/access-right",
  "row": 30,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/access-right",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/access-right"
  }
}
```

### Sheet1 row 31: Data Service / dct:format

```json
{
  "class_label": "Data Service",
  "property_label": "format",
  "property_curie": "dct:format",
  "vocabulary": "http://publications.europa.eu/resource/authority/file-type",
  "description": "Choose the format of the data service from the EU athority table.",
  "example": "http://publications.europa.eu/resource/authority/file-type/HTML",
  "rdf_example": "<http://example.healthdata.nl/set/data-service> dct:format <http://publications.europa.eu/resource/authority/file-type/HTML>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/file-type",
  "row": 31,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/file-type",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/file-type"
  }
}
```

### Sheet1 row 32: Data Service / dct:language

```json
{
  "class_label": "Data Service",
  "property_label": "language",
  "property_curie": "dct:language",
  "vocabulary": "http://publications.europa.eu/resource/authority/language",
  "description": "Choose the language of the data service in the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/language/NDL",
  "rdf_example": "<http://example.healthdata.nl/set/data-service> dct:language <http://publications.europa.eu/resource/authority/language/NDL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language",
  "row": 32,
  "hyperlinks": {
    "vocabulary": "http://publications.europa.eu/resource/authority/language",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/language"
  }
}
```

### Sheet1 row 33: Data Service / dct:license

```json
{
  "class_label": "Data Service",
  "property_label": "licence",
  "property_curie": "dct:license",
  "vocabulary": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/",
  "description": "Choose a license that is applicable to your data service. You can choose one from the DCAT-AP NL provided list, which uses Creative Commons licenses. If you need help choosing one, it is recommended to use the chooser tool from Creative Commons (https://creativecommons.org/chooser/).",
  "example": "https://creativecommons.org/licenses/by/4.0/",
  "rdf_example": "<http://example.healthdata.nl/set/data-service> dct:license <https://creativecommons.org/licenses/by/4.0/>.",
  "alternative_view": null,
  "row": 33,
  "hyperlinks": {
    "vocabulary": "https://definities.geostandaarden.nl/dcat-ap-nl/nl/"
  }
}
```

### Sheet1 row 34: Data Service / dcat:theme

```json
{
  "class_label": "Data Service",
  "property_label": "theme",
  "property_curie": "dcat:theme",
  "vocabulary": "https://publications.europa.eu/resource/authority/data-theme",
  "description": "Choose the theme of the data service from the EU authority table.",
  "example": "http://publications.europa.eu/resource/authority/data-theme/HEAL",
  "rdf_example": "<http://example.healthdata.nl/set/data-service> dcat:theme <http://publications.europa.eu/resource/authority/data-theme/HEAL>.",
  "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/data-theme",
  "row": 34,
  "hyperlinks": {
    "vocabulary": "https://publications.europa.eu/resource/authority/data-theme",
    "alternative_view": "https://op.europa.eu/en/web/eu-vocabularies/concept-scheme/-/resource?uri=http://publications.europa.eu/resource/authority/data-theme"
  }
}
```

### Sheet1 row 35: Attribution / dcat:hadRole

```json
{
  "class_label": "Attribution",
  "property_label": "role",
  "property_curie": "dcat:hadRole",
  "vocabulary": "https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xml\nor\nhttps://jats4r.niso.org/credit-taxonomy/#table-1-credit-terms-and-urls",
  "description": "Choose the role of the attributed agent from either the ISO RoleCode list or from the Credit taxonomy.",
  "example": "https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xml#funder OR https://credit.niso.org/contributor-roles/supervision/",
  "rdf_example": "<http://example.healthdata.nl/set/attribution> prov:agent [ a foaf:Agent;\n...];\ndcat:hadRole <https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xml#funder>.",
  "alternative_view": null,
  "row": 35,
  "hyperlinks": {
    "vocabulary": "https://standards.iso.org/iso/19115/resources/Codelists/gml/CI_RoleCode.xmlorhttps:/jats4r.niso.org/credit-taxonomy/"
  }
}
```

### Sheet1 row 36: Relationship / dcat:hadRole

```json
{
  "class_label": "Relationship",
  "property_label": "role",
  "property_curie": "dcat:hadRole",
  "vocabulary": "IANA Link Relations: https://www.iana.org/assignments/link-relations/link-relations.xhtml\nor\nISO Codelist: https://standards.iso.org/iso/19115/resources/Codelists/gml/DS_AssociationTypeCode.xml",
  "description": "Choose the role of the related resource from either the IANA link relations or ISO Association type code list.",
  "example": "IANA Link Relations example: https://www.iana.org/assignments/link-relations/link-relations.xhtml#archives\nISO Association Type Code example: https://standards.iso.org/iso/19115/resources/Codelists/gml/DS_AssociationTypeCode.xml#isComposedOf ",
  "rdf_example": "<http://example.healthdata.nl/set/relationship> a dcat:Relationship;\ndct:relation [ a dcat:Dataset;\n...];\ndcat:hadRole <https://www.iana.org/assignments/link-relations/link-relations.xhtml#archives>.",
  "alternative_view": null,
  "row": 36
}
```

### Sheet1 row 37: Checksum / spdx:algorithm

```json
{
  "class_label": "Checksum",
  "property_label": "algorithm",
  "property_curie": "spdx:algorithm",
  "vocabulary": "https://spdx.org/rdf/terms/#d4e2129",
  "description": "Choose one of the subclasses of spdx:ChecksumAlgorithm class to indicate the algorithm used.",
  "example": "http://spdx.org/rdf/terms#checksumAlgorithm_md5",
  "rdf_example": "<http://example.healthdata.nl/set/checksum> a spdx:Checksum ;\n    spdx:algorithm spdx:checksumAlgorithm_md5 ;\n    spdx:checksumValue \"5d41402abc4b2a76b9719d911017c592\"^^xsd:hexBinary .",
  "alternative_view": null,
  "row": 37,
  "hyperlinks": {
    "vocabulary": "https://spdx.org/rdf/terms/"
  }
}
```

### Sheet1 row 38: Activity / dct:type

```json
{
  "class_label": "Activity",
  "property_label": "type",
  "property_curie": "dct:type",
  "vocabulary": "https://hdeu-dcat.data.health.europa.eu/resource/authority/health-activity",
  "description": "Choose the type of the activity from the Health Activity controlled vocabulary.",
  "example": "https://hdeu-dcat.data.health.europa.eu/resource/authority/health-activity/HEALTH_REGISTRIES",
  "rdf_example": "<http://example.healthdata.nl/set/activity> dct:type <https://hdeu-dcat.data.health.europa.eu/resource/authority/health-activity/HEALTH_REGISTRIES>.",
  "alternative_view": null,
  "row": 38,
  "hyperlinks": {
    "vocabulary": "https://hdeu-dcat.data.health.europa.eu/resource/authority/health-activity",
    "example": "https://hdeu-dcat.data.health.europa.eu/resource/authority/health-activity/HEALTH_REGISTRIES"
  }
}
```

## 5. Semantic validation and regeneration

Before writing generation outputs: reject duplicate pairs, wrong class alias, unknown class/property keys, invalid absolute IRI or malformed CURIE; validate against JSON schema and selected SchemaView pairs. Full mode requires exactly 49 audited entries and all instruction rows with correct keys/link targets. Cross-check profile defaults, exact editor and nodeKind; reject sh:in on any other pair and mode fields not allowed; ensure list items are true URIRefs, no duplicates, order frozen, regex RDF lexical text matches baseline; TSV path, git blob, sha256 and columns match frozen bytes, row counts exclude header. No network lookup or live vocabulary enrichment in build. Source URL and guidance text are presentation metadata only. If a changed external source needs new materialized list or semantic hierarchy validation, require reviewed migration decision, not an automatic generator update. Verify exact sh:in two lists and sh:pattern two vocabulary regexes alongside 13 non-vocab profile patterns. Full docs links join Reference properties using exact pair, not URL-only. Illustrative PoC snippet omits instruction rows for compactness; production full requires them. DataService entry shows class scoping even though not one of four PoC classes.

## 6. Valid illustrative YAML

```yaml
schema_version: 1.0.0
baseline_commit: a0643906a3f6f234d0fad6f39b44069b6edce91c
scope: poc
entries:
  Dataset:
    dct:accessRights:
      mode: enforced_sh_in
      workbook_text: http://publications.europa.eu/resource/authority/access-right
      sources:
      - label: http://publications.europa.eu/resource/authority/access-right
        url: http://publications.europa.eu/resource/authority/access-right
      instructions: []
      guidance_status: listed
      values:
      - http://publications.europa.eu/resource/authority/access-right/PUBLIC
      - http://publications.europa.eu/resource/authority/access-right/RESTRICTED
      - http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC
      editor_override: dash:EnumSelectEditor
    dcat:theme:
      mode: recommended_external
      workbook_text: Dataset Theme Vocabulary
      sources:
      - label: Dataset Theme Vocabulary
        url: http://publications.europa.eu/resource/authority/data-theme
      instructions: []
      guidance_status: listed
      default_value_from_profile: true
    hri:healthConditionOfInterest:
      mode: enforced_uri_pattern
      workbook_text: NA
      sources: []
      instructions: []
      guidance_status: listed
      pattern: ^(http://snomed[.]info/id/[0-9]+|http://id[.]who[.]int/icd/entity/[0-9]+|http://id[.]who[.]int/icd/release/10/([0-9]{4}/)?[A-Za-z0-9][A-Za-z0-9.-]*|http://id[.]who[.]int/icd/release/11/.+|http://www[.]orpha[.]net/ORDO/Orphanet_[0-9]+)$
  DataService:
    dct:accessRights:
      mode: recommended_external
      workbook_text: http://publications.europa.eu/resource/authority/access-right
      sources:
      - label: http://publications.europa.eu/resource/authority/access-right
        url: http://publications.europa.eu/resource/authority/access-right
      instructions: []
      guidance_status: listed
  Distribution:
    adms:status:
      mode: enforced_sh_in
      workbook_text: '

        EU Vocabularies Distribution Status'
      sources:
      - label: '

          EU Vocabularies Distribution Status'
        url: http://publications.europa.eu/resource/authority/distribution-status
      instructions: []
      guidance_status: listed
      values:
      - http://publications.europa.eu/resource/authority/distribution-status/COMPLETED
      - http://publications.europa.eu/resource/authority/distribution-status/DEVELOP
      - http://publications.europa.eu/resource/authority/distribution-status/WITHDRAWN
      - http://publications.europa.eu/resource/authority/distribution-status/PLANNED
      - http://publications.europa.eu/resource/authority/distribution-status/ARCHIVE
      - http://publications.europa.eu/resource/authority/distribution-status/ONGOING
      - http://publications.europa.eu/resource/authority/distribution-status/REQUIRED
      - http://publications.europa.eu/resource/authority/distribution-status/OP_DATPRO
      - http://publications.europa.eu/resource/authority/distribution-status/DEPRECATED
      editor_override: dash:EnumSelectEditor

```
