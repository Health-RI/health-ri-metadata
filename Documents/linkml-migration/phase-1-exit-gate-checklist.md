# Phase 1 — Exit-gate checklist

**Disposition: PASS — design and qualification gate complete; Phase 2 4-class PoC authorized for orchestrator review and implementation planning.** No production schema/profile/vocabulary or generation implementation in this step. This gate establishes explicit approved target representations and checks design artifacts, not implementation equivalence (Phase 2–4).

Plan: [Health-RI Metadata LinkML SSOT Migration Plan](https://docs.google.com/document/d/1FbQ1EB6R9R7Kw4EQ_Kl5a_jj180nVAvVYirX7-bf01Q/edit) §4 Track 1 Phase 1. Its exit criterion is every workbook column and every known Excel-vs-SHACL discrepancy has an explicit, approved target representation. The locked decisions in Step 1C are the approval evidence; no new semantic constraints assumed. Baseline upstream develop **a0643906a3f6f234d0fad6f39b44069b6edce91c**, not tag v2.1.0 (c61ccb2415eeb4b1a803b05c3faacd4e4474e308). Parent Steps 1A/1B: [bbcf863](https://github.com/pedropaulofb/health-ri-metadata/commit/bbcf86373e4162698d6a8d4bee825c0a98921c83), [0e55f8c](https://github.com/pedropaulofb/health-ri-metadata/commit/0e55f8c4cd234d32d4edb6c66df6b832c9492df5). Step 1C files use relative links to the same committed tree.

## 1. Exit gate matrix

| Plan deliverable / exit criterion | Evidence | Verdict |
| --- | --- | --- |
| Freeze exact baseline artifacts/both workbook variants/CV instructions/19 Pieces/7 bundles/combined/Properties/templates/test/config/automation and deferred docs | [manifest](phase-1-baseline-manifest.json) and baseline anchor above | PASS |
| Workbook exhaustive inventory all 23 sheets each, CV workbook, 56 cell changes, non-table content | [inventory](phase-1-workbook-inventory.json) | PASS |
| All 19 classes/165 pairs + 18 predicates, 9 discrepancies, 5 template differences, graph and bundle checks | [audit](phase-1-shacl-discrepancy-audit.md), [machine evidence](phase-1-shacl-discrepancy-audit.json) | PASS |
| Exhaustive columns, all distinct ranges/cardinalities, 103 unique predicate naming, 19 class registry labels, 165 pair targets | [mapping spec](phase-1-excel-to-linkml-mapping-spec.md) | PASS |
| Independent classes, 2 cardinality/requirement + 13 range adaptations, 165 DASH pairs, 27 node, 17 uniqueLang, 15 patterns, 3 defaults, packaging | [profile spec](phase-1-fdp-profile-spec.md), [schema](schemas/fdp-profile.schema.json) | PASS |
| 49 vocabulary-relevant pairs reconciled, 37 instruction rows, 2 TSVs, exact two ordered sh:in lists, R01/R02, no membership from recommendations | [vocabulary spec](phase-1-vocabularies-spec.md), [schema](schemas/vocabularies.schema.json) | PASS |
| Pinned Python/Hatch/toolchain; baseline pytest; generator, SchemaView and CLI qualification | [qualification report](phase-1-toolchain-qualification.md), [JSON](phase-1-toolchain-qualification.json), [probe](../../scripts/linkml_migration/probe_linkml_toolchain.py) | PASS: 98 passed, 2 warnings |
| Coordinate open PRs; no upstream writes; reference-vs-FDP authority fixed | [1A PR status](phase-1-pr-coordination-status.md), refreshed alignment §5 | PASS |
| Schema checks, positive and negative snippet validation | §6 below | PASS |
| Every workbook column and every known discrepancy explicit approved target | Mapping §§2–6, profile and vocabulary inventories, discrepancy table §3 | PASS (owner locked decisions; implementation remains future work) |

### Baseline-vs-tag differences (manifest entries; false = different blob; null = absent at tag)

| Path | Matches v2.1.0? |
| --- | --- |
| .github/workflows/ci.yml | different |
| Documents/modelling-rationale/README.md | not present at tag |
| Documents/modelling-rationale/v2.0.0-rationale.pdf | not present at tag |
| Documents/modelling-rationale/v2.1.0-rationale.pdf | not present at tag |
| Formalisation(shacl)/Core/FairDataPointShape/Dataset.ttl | different |
| Formalisation(shacl)/Core/FairDataPointShape/README.md | different |
| Formalisation(shacl)/Core/PiecesShape/hrishapes-dataset.ttl | different |
| Formalisation(shacl)/Core/SHACL_pipeline_templates/README.md | different |
| Formalisation(shacl)/Core/SHACL_pipeline_templates/SHACL-dataset.xlsx | different |
| Formalisation(shacl)/Core/ValidationShape/HRI-Datamodel-shapes.ttl | different |
| pyproject.toml | different |
| tests/README.md | different |
| tests/TestingDocumentation.md | different |
| tests/conftest.py | not present at tag |
| tests/test_dataset_activity.py | not present at tag |
| tests/test_shacl.py | different |
| tests/test_shape_composition.py | not present at tag |
| tests/test_shape_integrity.py | not present at tag |
| tests/testdata/README.md | different |
| tests/testdata/knownBad.ttl | different |
| tests/testdata/knownGood.ttl | different |

The dataset piece, dataset FDP bundle, combined graph and Dataset template differ from tag; specifically the post-tag Activity/nodeKind fix is preserved. Manifest records exact commit/blob/checksum for every listed artifact. Equivalence is strictly develop anchor, not tag or live PR heads. Existing Properties.yaml tag-based inputDir retained as interface only.

## 2. Targeted pre-spec checks

### Ontology headers / tests

tests/test_shape_integrity.py: test_shape_files_discovered asserts each of Core/PiecesShape/**/*.ttl, Core/FairDataPointShape/**/*.ttl, Core/ValidationShape/**/*.ttl, Modules(Leaves_Petals)/**/*.shape.ttl has files. test_shape_integrity parses every file as Turtle, requires a rdf:type sh:NodeShape or sh:PropertyShape, calls meta_validate(inference="none", allow_warnings=False). No ontology metadata assertion or imports OWL/RDFS/DCTERMS.

tests/test_shape_composition.py: _load_shapes asserts named files exist (exact relative paths); BUNDLE_PIECES hardcoded 7 names and ordered member filenames aligned to Properties.yaml, which is not read/asserted directly. _assert_resolved_node_references asserts all sh:node objects declared; _assert_composed_from uses isomorphic and graph_diff. test_combined_shape_matches_all_pieces asserts pieces exist, compares union to ValidationShape/HRI-Datamodel-shapes.ttl strictly (no stripping). test_fdp_bundle_matches_configured_pieces loads exact <bundle>.ttl, removes only (subject,rdf:type,owl:Ontology) and rdfs:label/rdfs:comment/dct:description/owl:versionInfo on those ontology subjects on both sides; then compares isomorphically and resolves nodes. These are the only ontology-field uses; no requirement that any header exists. All NodeShape labels remain part of comparison.

**Approved Phase 2/4 header rule:** emit no legacy owl:Ontology headers; compare generated versus frozen pieces, bundles, combined after precisely the existing header-normalization function on both sides, preserving all other triples including node labels, descriptions, lists and unrelated ontology-subject fields if any. Generated pieces and generated combined remain strictly isomorphic (existing test). Existing bundle tests still compare header-normalized graphs. No legacy headers copied into profile; no auto-derived headers needed. Phase 2 selected-pair comparison restricts baseline to selected shapes/properties with dependency closure; Phase 4 strict 27-artifact normalized equivalence; no ignoring extra closure/order metadata.

### Versioned TSV value lists

| Exact path | Data rows + header | Columns | Git blob SHA | SHA-256 |
| --- | --- | --- | --- | --- |
| Formalisation(shacl)/Core/ValueLists/edam-has-topic.tsv | 9 + 1 | ["iri", "label", "source_vocabulary"] | 1131b0410a71fc98d140820ea9fdadb16cad9ec9 | b240b8b3845a726588c429cb2d625bca636b0e86627a303fa230d64e1a79079b |
| Formalisation(shacl)/Core/ValueLists/schema-measurement-technique.tsv | 27 + 1 | ["iri", "label", "source_vocabulary"] | dbce3c52bc3a2043e6573c1943a014bef1d6a6e4 | f7b82a1f2b83e2f0491d5723d24d9a52d8ef4c3cffab7fc3335cbcdf6c216c31 |

Present at pinned branch and upstream frozen tree (unchanged by Steps 1A/1B). ValueLists README notes EDAM Bioimaging pre-release resolver limitations. TSVs remain versioned recommendation lists, not current validation constraints.

### Workbook comments and intentional omissions

**G15** exact inventory comment:

```text
[Threaded comment]

Your version of Excel allows you to read this threaded comment; however, any edits to it will get removed if the file is opened in a newer version of Excel. Learn more: https://go.microsoft.com/fwlink/?linkid=870924

Comment:
    Is this still correct? According to HealthDCAT point to class License Document and add type from ADMS type vocabulary 
```

**D18** exact inventory comment:

```text
[Threaded comment]

Your version of Excel allows you to read this threaded comment; however, any edits to it will get removed if the file is opened in a newer version of Excel. Learn more: https://go.microsoft.com/fwlink/?linkid=870924

Comment:
    New vocabulary published in release 5: http://13.81.34.152:1101/resource/authority/publisher-type
```

G15 is a question about a possible HealthDCAT license-document/ADMS adaptation; the Reference conceptual dct:LicenseDocument range and existing URI realization are already mapped. It does not impose a new normative constraint, so do not import suggestion. D18 announces a new publisher-type vocabulary URL, not a reviewed source replacement; preserve existing ADMS link and governance review only. Both intentionally discarded from SSOT, archived unchanged in baseline workbook. Info/User Guide OOXML drawings/text and embedded JPEG; 65 instance-input cells and their column instructions: omit from SSOT, preserved in archived baseline. All SeMPyRO_* class/property columns unpopulated, defer PR #285/#36.

## 3. Field-level discrepancies and approved dispositions

| ID | Class/Property | Field | Excel or generator-derived | Committed target | Disposition |
| --- | --- | --- | --- | --- | --- |
| D01 | Dataset/dct:accessRights | sh:in | [] | [["http://publications.europa.eu/resource/authority/access-right/PUBLIC", "http://publications.europa.eu/resource/authority/access-right/RESTRICTED", "http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC"]] | R02 retain 3 ordered IRIs, Dataset only |
| D02 | Dataset/dct:accessRights | dash:editor | ["dash:URIEditor"] | ["dash:EnumSelectEditor"] | R02 exact EnumSelectEditor |
| D03 | Dataset/hri:healthConditionOfInterest | sh:description | ["\"\"\"\t\nRelates a dataset to a SNOMED CT, ICD-10, ICD-11, or ORPHAcode concept representing a disease, disorder, or other clinical condition that the dataset concerns as a whole.\"\"\"@en"] | ["\"Relates a dataset to a SNOMED CT, ICD-10, ICD-11, or ORPHAcode concept representing a disease, disorder, or other clinical condition that the dataset concerns as a whole.\"@en"] | R09 strip leading tab/newline/outer whitespace, retain content @en |
| D04 | Dataset/prov:wasGeneratedBy | sh:nodeKind | [] | ["sh:BlankNodeOrIRI"] | R03 explicit BlankNodeOrIRI plus ActivityShape |
| D05 | Distribution/adms:status | sh:in | [] | [["http://publications.europa.eu/resource/authority/distribution-status/COMPLETED", "http://publications.europa.eu/resource/authority/distribution-status/DEVELOP", "http://publications.europa.eu/resource/authority/distribution-status/WITHDRAWN", "http://publications.europa.eu/resource/authority/distribution-status/PLANNED", "http://publications.europa.eu/resource/authority/distribution-status/ARCHIVE", "http://publications.europa.eu/resource/authority/distribution-status/ONGOING", "http://publications.europa.eu/resource/authority/distribution-status/REQUIRED", "http://publications.europa.eu/resource/authority/distribution-status/OP_DATPRO", "http://publications.europa.eu/resource/authority/distribution-status/DEPRECATED"]] | R01 preserve exact ordered 9 IRIs (not 4 usage-note values) |
| D06 | Distribution/adms:status | dash:editor | ["dash:URIEditor"] | ["dash:EnumSelectEditor"] | R01 exact EnumSelectEditor |
| D07 | DataService/dct:accessRights | sh:in | [["http://publications.europa.eu/resource/authority/access-right/PUBLIC", "http://publications.europa.eu/resource/authority/access-right/RESTRICTED", "http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC"]] | [] | R02 DataService no sh:in even if external URL same |
| D08 | DataService/dct:accessRights | dash:editor | ["dash:EnumSelectEditor"] | ["dash:URIEditor"] | R02 DataService URIEditor (metadata-automation#48) |
| D09 | Identifier/skos:notation | sh:description | ["\"A string that is an identifier in the context of the identifier scheme referenced by its datatype. \"@en"] | ["\"A string that is an identifier in the context of the identifier scheme referenced by its datatype.\"@en"] | R09 strip trailing space, preserve @en |

### Five template-vs-SHACL discrepancies

| ID | Class/property | Template file / row | Field | Template | Committed target | Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| T01 | Dataset/hri:healthConditionOfInterest | SHACL-dataset.xlsx / 26 | sh:description | ["\"\"\"\t\nRelates a dataset to a SNOMED CT, ICD-10, ICD-11, or ORPHAcode concept representing a disease, disorder, or other clinical condition that the dataset concerns as a whole.\"\"\"@en"] | ["\"Relates a dataset to a SNOMED CT, ICD-10, ICD-11, or ORPHAcode concept representing a disease, disorder, or other clinical condition that the dataset concerns as a whole.\"@en"] | R09 trim outer whitespace |
| T02 | Distribution/dct:title | SHACL-distribution.xlsx / 31 | sh:minCount | [] | [1] | Distribution title strengthen to 1..n Mandatory; sh:minCount 1 |
| T03 | DataService/dct:accessRights | SHACL-dataservice.xlsx / 9 | dash:editor | ["dash:EnumSelectEditor"] | ["dash:URIEditor"] | R02 URIEditor |
| T04 | DataService/dct:accessRights | SHACL-dataservice.xlsx / 9 | sh:in | [["http://publications.europa.eu/resource/authority/access-right/PUBLIC", "http://publications.europa.eu/resource/authority/access-right/RESTRICTED", "http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC"]] | [] | R02 no sh:in |
| T05 | Identifier/skos:notation | SHACL-adms_identifier.xlsx / 9 | sh:description | ["\"A string that is an identifier in the context of the identifier scheme referenced by its datatype. \"@en"] | ["\"A string that is an identifier in the context of the identifier scheme referenced by its datatype.\"@en"] | R09 trim trailing whitespace |

### Locked decision sign-off trace

| Decision | Approved target | Spec |
| --- | --- | --- |
| R01 | Distribution/adms:status 9 ordered IRIs and EnumSelectEditor despite four-value note | vocabulary spec §3; profile §3 |
| R02 | Dataset only three-value enum; DataService open URIEditor | vocabulary §3, JSON schema class-aware mode const |
| R03 | Dataset/prov:wasGeneratedBy retains sh:BlankNodeOrIRI and ActivityShape | profile §3, full inventory |
| R09 | D03/D09 trim outer whitespace, exact committed description @en | mapping §6 |

## 4. Completeness and locked architecture

| Check | Evidence | Verdict |
| --- | --- | --- |
| 100% column headers across all sheets | mapping §2 includes prefixes 2, classes 10, all per-sheet column indices and exact names incl 25–52 Dataset blanks; CV 8; non-table and hyperlinks | PASS |
| 19 class registry labels (Catalog and Identifier verified) | read exact audit class_inventory, counts and names | PASS |
| 165 pairs / 103 distinct predicates | mapping pair inventory and profile realization inventory | PASS |
| 139 present / 26 omitted nodeKind | 87 IRI + 51 Literal + 1 BlankNodeOrIRI; all 26 omissions nested; R03 27th nested; both enums IRI | PASS |
| 13 range overrides; 2 cardinality overrides | Reference/FDP 56 individual cell differences accounted | PASS |
| All 18 committed predicates, all extras stripped | mapping §6 and Step 1B probe evidence; no raw annotations | PASS |
| 7 bundles and 5 resource names exact | profile packaging, Properties.yaml and test memberships; 19 + 7 + 1 | PASS |
| Vocabulary mode coverage 49 and 37 instruction rows | vocabulary inventory, two finite exact ordered lists, two patterned, two TSVs, open remainder | PASS |
| Ontology-header omission and strict normalization | §2; no tests require headers | PASS |
| Intentionally omitted Excel-only clutter / deferred SeMPyRO | §2; archived workbook | PASS |

## 5. Open PR alignment (fresh read-only status, 2026-12-16)

No PR merged, opened, edited or commented by this work; status is a snapshot, not an instruction to merge. Future Phase 5 coordination must align downstream automation to derived FDP profile, not regenerate from Reference Excel or globally scoped vocab URL. All comparisons pinned to develop anchor.

| PR | Status | Topic | Alignment |
| --- | --- | --- | --- |
| [health-ri-metadata#283](https://github.com/Health-RI/health-ri-metadata/pull/283) | Open | ci: add SHACL sync check and regenerate workflows | Preserve FDP semantics and class-scoped lists; do not run stale Excel generator |
| [health-ri-metadata#285](https://github.com/Health-RI/health-ri-metadata/pull/285) | Open | SeMPyRO enrichment review plan | Defer, empty reserved columns; no unreviewed enrichment |
| [health-ri-metadata#286](https://github.com/Health-RI/health-ri-metadata/pull/286) | Open (stacked #283) | sync-check FDP and validation SHACLs | Retain 19 + 7 + 1 artifact paths; old 6 FDP report predates current frozen seven |
| [health-ri-metadata#287](https://github.com/Health-RI/health-ri-metadata/pull/287) | Open (stacked #286) | Excel plan and check | Resolve Reference-vs-FDP by derived profile, not overwriting committed shapes |
| [health-ri-metadata#309](https://github.com/Health-RI/health-ri-metadata/pull/309) | Open | TOML manifest release ZIPs | Coordinate future release package manifest with immutable source checksums and retained paths; no changes here |
| [metadata-automation#36](https://github.com/Health-RI/metadata-automation/pull/36) | Open | SeMPyRO enrichment plan/apply | Defer review |
| [metadata-automation#39](https://github.com/Health-RI/metadata-automation/pull/39) | Merged | action output layout fix | Preserve three output dirs and combined filename; tag/release outside scope |
| [metadata-automation#40](https://github.com/Health-RI/metadata-automation/pull/40) | Open | apply-plan | Transitional Excel plan only; preserve nonmutation of baseline |
| [metadata-automation#41](https://github.com/Health-RI/metadata-automation/pull/41) | Merged | split derive-fdp-excel | Adopt equivalent reference/FDP separation; frozen Checksum xsd:hexBinary verified, not stale PR narrative |
| [metadata-automation#42](https://github.com/Health-RI/metadata-automation/pull/42) | Open | plan-excel | Transition review plan, replace with YAML validation after cutover |
| [metadata-automation#43](https://github.com/Health-RI/metadata-automation/pull/43) | Open | check-excel | Fail-fast coverage analogous to schema and composition checks |
| [metadata-automation#44](https://github.com/Health-RI/metadata-automation/pull/44) | Open | excel-plan/check actions | Future interface alignment, not imported |
| [metadata-automation#45](https://github.com/Health-RI/metadata-automation/pull/45) | Open | ignore-gaps | SeMPyRO gaps intentionally reserved |
| [metadata-automation#48](https://github.com/Health-RI/metadata-automation/pull/48) | Open | Scope access rights vocabulary to Dataset | R02 explicitly implements intended class-scoping; no adoption of changing upstream branch |

## 6. Programmatic validation run

Python 3.12.16, jsonschema 4.26.0, PyYAML 6.0.5, LinkML 1.12.1, qualified isolated Hatch environment reused. Draft202012Validator.check_schema on both; FormatChecker on actual YAML parsed by yaml.safe_load. Full scratch records are generated from audited baseline solely to verify schema permits full counts, not committed production YAML.

| Schema | Check | Result |
| --- | --- | --- |
| FDP | check_schema | PASS |
| FDP | Positive PoC YAML | PASS (0 errors) |
| FDP | Full baseline scratch YAML | PASS (0 errors) |
| FDP | Negative conflicting required/minimum | PASS (rejected at $.properties.Catalog['dcat:dataset'].cardinality_override.required — False was expected) |
| Vocabulary | check_schema | PASS |
| Vocabulary | Positive PoC YAML | PASS (0 errors) |
| Vocabulary | Full baseline scratch YAML | PASS (0 errors) |
| Vocabulary | Negative DataService enum leakage | PASS (rejected at $.entries.DataService['dct:accessRights'].mode — 'recommended_external' was expected) |

Additionally extracted the exact final YAML code blocks from both Markdown specifications, parsed them and validated with the corresponding FormatChecker-enabled validators: both PASS (0 errors). Direct RDFlib verification of all 165 property names, stripped definitions, cardinality presence, and five required realization fields (825 checks, including explicit omissions) against the committed RDF: PASS.

Synthetic Step 1B consolidated fixture lint with exact proposed .linkmllint.yaml: exit 0, [] (default warning handling); canonical prefix exemption replaced by explicit prefix validation; structural checks remain errors. No actual five-module schemas authored. Verified installed CLI rejects --no-include-annotations (exit 2), explicit supported --exclude-annotations preserves approved behavior.

## 7. Remaining risks / Phase 2 acceptance boundary

No open semantic decision blocking the four-class PoC within approved design. Use actual --exclude-annotations spelling; prove exact graph and behavioral equivalence, including existing regex lexical escapes (some frozen pattern strings contain doubled backslashes; preserve and characterize, do not silently improve), nested Kind, enum lists and multilingual literals. Profile and vocab JSON Schema constrain shape/keys/structural conflicts; SchemaView cross-document referential/coverage validations are mandatory runtime work, not claimed executed on uncreated schemas. The lint policy tested against synthetic fixture, not the future modular model. External vocabulary URLs are not immutable versions unless pinned; EDAM Bioimaging resolution caveat retained. Migration plan's PoC example dct:theme is a typo: actual dcat:theme. Header omission is intentional, tests do not require headers. Before Phase 4 verify downstream FDP and full normalized graph equivalence; Phase 5 coordination only after proofs. No unresolved generator incompatibility blocks design gate.

Only six new files under Documents/linkml-migration; no repository configuration, baseline workbook, tests or committed SHACL modifications; no production schema/profile/vocabulary files. Publishing is guarded by expected branch head and verified fork target.
