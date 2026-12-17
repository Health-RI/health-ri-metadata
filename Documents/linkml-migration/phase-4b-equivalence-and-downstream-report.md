# Phase 4B — Equivalence and downstream compatibility report

**Technical verdict: PASS for generated-artifact equivalence and the automated regression gate.** Proceed to Step 4C on a Docker-enabled local machine before deployment sign-off. No live FDP, production endpoint, upstream repository or consumer repository was modified.

- Repository: `pedropaulofb/health-ri-metadata`; branch: `linkml/phase-4-parallel-gen`.
- Step 4A parent: `564bda385cdee30f8aa2e8dfb0260ea96c664b43`.
- Frozen baseline: upstream develop `a0643906a3f6f234d0fad6f39b44069b6edce91c`.
- Run using the existing outside-tree Python 3.12.16 environment: LinkML/runtime 1.12.1, RDFLib 7.6.0, pySHACL 0.40.2, pytest 9.2.0.
- Added only `scripts/linkml_migration/tests/test_phase4_equivalence.py` and this report. All pre-existing files, including all pipeline scripts, manifest, seven SSOT YAMLs, frozen artifacts and tests, remain byte-identical. No generated SHACL or LinkML folders are committed.
- All new behavioral validation calls receive fresh independent copies of both RDFLib graphs; all explicit meta-SHACL calls receive fresh shape graphs. The staged 98 existing tests are executed **as authored**, without altering their validation code. During development a mistyped test-fixture predicate (`dcat:creator` instead of `dct:creator`) initially produced 22 positive-case failures; correction was confined to the new test file. No pipeline defect or fix was needed.

## 1. Execution summary

| Suite/category | Passed | Failed | Skipped | Evidence |
| --- | --- | --- | --- | --- |
| Phase 4 Cat. 1: structure, packaging, manifest, deterministic exports | 42 | 0 | 0 | 31 files; 10 source and 30 artifact manifest records; 27 Turtle checks; eight strict composition checks; two validate and two lint checks |
| Phase 4 Cat. 2: staged baseline subprocess | 1 | 0 | 0 | 98/98 inside this test |
| Phase 4 Cat. 3: behavioral matrix and coverage assertion | 162 | 0 | 0 | 161 behavioral cases + one coverage assertion |
| Phase 4 Cat. 4: packaging guards | 2 | 0 | 0 | Nonempty directory and PoC scope |
| Phase 4 subtotal | 207 | 0 | 0 | New tests |
| Phase 3 | 34 | 0 | 0 | Unmodified |
| Migration suite | 241 | 0 | 0 | 207 + 34 |
| PoC suite | 117 | 0 | 0 | Unmodified |
| Frozen baseline suite | 98 | 0 | 0 | Unmodified |
| Staged baseline suite | 98 | 0 | 0 | Subprocess; not counted in 456 outer tests |
| Outer total | 456 | 0 | 0 | 241 + 117 + 98 |

Commands executed in the qualified environment from the repository root (the extra capture option exposes exact per-case evidence without changing assertions):

```sh
python -m pytest -v scripts/linkml_migration/tests --capture=tee-sys
python -m pytest -v poc/linkml/tests
python -m pytest -v tests
```

All exit 0. The staged subprocess command was `[sys.executable, "-m", "pytest", "-v", "tests"]` with CWD set to pytest's temporary `staged_repo`. It copied the pre-existing tests, pyproject and entire Formalisation(shacl) tree (including Modules(Leaves_Petals) and ValueLists), then replaced exactly the 27 Turtle files and Properties.yaml, verified byte equality for all 28 files, checked that the staged combined graph has no ontology headers and the original does, and asserted the actual subprocess summary. All 98 staged tests passed.

### Verbatim final summaries

```text
Migration suite: ================== 241 passed, 1 warning in 106.38s (0:01:46) ==================
PoC suite: ============================= 117 passed in 28.03s =============================
Frozen baseline suite: ======================== 98 passed, 1 warning in 9.83s =========================
Staged baseline subprocess: ======================== 98 passed, 1 warning in 7.77s =========================
```

### Structural verification

- Two independent subprocess builds, `PYTHONHASHSEED=0` and `321`, into separate pytest temporary directories. 31/31 files byte-identical, including manifest identical to committed `phase-4-release-manifest.json`. All 10 source records and 30 generated records checked by exact paths, sizes and SHA-256; all 27 RDF triple counts and meta-SHACL flags checked against disk.
- 27/27 graph isomorphism, 27/27 meta-SHACL, 27/27 resolved `sh:node` reference checks (pieces resolve in the 19-piece union; bundles and combined resolve locally). Both generated and frozen sides normalized using the original baseline helper. Strict (not normalized) composition equals all seven configured generated piece unions and the generated combined graph.
- Counts in the generated piece union match all 18 frozen shape predicates (1,390 triples) plus the 24 ordered enum-list triples (12 `rdf:first`, 12 `rdf:rest`): 1,414. All 27 graphs have zero ontology headers.
- Generated Properties.yaml equals the frozen document across all nine keys and ordered lists. Both standalone distribution LinkML schemas validate and lint with no findings. The package rejects an occupied output directory leaving the sentinel byte-identical; rejects a PoC-scope root without creating any files.

## 2. Full behavioral regression matrix

Cases run on both generated and frozen graph(s) with inference="none"; both conforms and the exact multiset of pairs of sourceConstraintComponent and resultPath match, including nested SHACL detail results. Root-only result multisets match independently. Negative cases assert the specifically intended constraints, including nested leaf violations. Positive cases assert conformance. Names use exact property CURIEs. "Combined" denotes the full 19-class validation graph; bundle names denote standalone independent schema bundles. Each result cell lists all reported component/path pairs and their multiplicities (including nested child result nodes); a dash means none. All 19 classes have explicit minimal positive fixtures, including Resource and Activity with no mandated properties.

| Case / constraint exercised | Target | Generated | Frozen | Matched component/path multiset |
| --- | --- | --- | --- | --- |
| knownGood | Combined | PASS | PASS | — |
| knownBad | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:minTypicalAge ×1; sh:DatatypeConstraintComponent → spdx:checksumValue ×6; sh:MinCountConstraintComponent → dct:creator ×1; sh:MinCountConstraintComponent → dct:title ×1; sh:NodeConstraintComponent → spdx:checksum ×3; sh:NodeConstraintComponent → dcat:contactPoint ×3; sh:NodeKindConstraintComponent → dcatap:availability ×1; sh:NodeKindConstraintComponent → edam:has_topic ×1; sh:NodeKindConstraintComponent → schema:measurementTechnique ×1; sh:NodeKindConstraintComponent → hri:anatomicalLocationCovered ×1; sh:PatternConstraintComponent → vcard:hasEmail ×4; sh:PatternConstraintComponent → hri:anatomicalLocationCovered ×1; sh:PatternConstraintComponent → hri:healthConditionOfInterest ×1 |
| bundle-Resource-minimal | Resource.ttl | PASS | PASS | — |
| bundle-Resource-open | Resource.ttl | PASS | PASS | — |
| bundle-Dataset-minimal | Dataset.ttl | PASS | PASS | — |
| bundle-Catalog-minimal | Catalog.ttl | PASS | PASS | — |
| bundle-Distribution-minimal | Distribution.ttl | PASS | PASS | — |
| bundle-DatasetSeries-minimal | DatasetSeries.ttl | PASS | PASS | — |
| bundle-DataService-minimal | DataService.ttl | PASS | PASS | — |
| bundle-TableGroup-minimal | TableGroup.ttl | PASS | PASS | — |
| bundle-TableGroup-open | TableGroup.ttl | PASS | PASS | — |
| Agent-minimal | Combined | PASS | PASS | — |
| Kind-minimal | Combined | PASS | PASS | — |
| Identifier-minimal | Combined | PASS | PASS | — |
| PeriodOfTime-minimal | Combined | PASS | PASS | — |
| ProvenanceStatement-minimal | Combined | PASS | PASS | — |
| Attribution-minimal | Combined | PASS | PASS | — |
| Relationship-minimal | Combined | PASS | PASS | — |
| QualityCertificate-minimal | Combined | PASS | PASS | — |
| Activity-minimal | Combined | PASS | PASS | — |
| Checksum-minimal | Combined | PASS | PASS | — |
| TableGroup-minimal | Combined | PASS | PASS | — |
| Table-minimal | Combined | PASS | PASS | — |
| Column-minimal | Combined | PASS | PASS | — |
| Resource-minimal | Combined | PASS | PASS | — |
| Catalog-minimal | Combined | PASS | PASS | — |
| Dataset-minimal | Combined | PASS | PASS | — |
| Distribution-minimal | Combined | PASS | PASS | — |
| DatasetSeries-minimal | Combined | PASS | PASS | — |
| DataService-minimal | Combined | PASS | PASS | — |
| Resource-open | Combined | PASS | PASS | — |
| Agent-duplicate-lang-name | Combined | FAIL (expected) | FAIL (expected) | sh:UniqueLangConstraintComponent → foaf:name ×1 |
| Agent-foaf:homepage-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → foaf:homepage ×1 |
| Identifier-skos:notation-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → skos:notation ×1 |
| Identifier-skos:notation-two | Combined | FAIL (expected) | FAIL (expected) | sh:MaxCountConstraintComponent → skos:notation ×1 |
| ProvenanceStatement-rdfs:label-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → rdfs:label ×1 |
| ProvenanceStatement-rdfs:label-duplicate-lang | Combined | FAIL (expected) | FAIL (expected) | sh:UniqueLangConstraintComponent → rdfs:label ×1 |
| Attribution-nested-valid | Combined | PASS | PASS | — |
| Attribution-invalid-agent | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → prov:agent ×1; sh:NodeKindConstraintComponent → foaf:homepage ×2 |
| Attribution-dcat:hadRole-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → dcat:hadRole ×1 |
| Relationship-dcat:hadRole-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dcat:hadRole ×1 |
| Relationship-dcat:hadRole-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → dcat:hadRole ×1 |
| Relationship-dct:relation-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dct:relation ×1 |
| Relationship-dct:relation-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → dct:relation ×1 |
| QualityCertificate-valid | Combined | PASS | PASS | — |
| QualityCertificate-oa:hasTarget-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → oa:hasTarget ×1 |
| QualityCertificate-oa:hasBody-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → oa:hasBody ×1 |
| Checksum-spdx:algorithm-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → spdx:algorithm ×1 |
| Checksum-spdx:checksumValue-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → spdx:checksumValue ×1 |
| Checksum-spdx:checksumValue-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → spdx:checksumValue ×1 |
| TableGroup-invalid-Column-csvw:name | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → csvw:name ×3; sh:NodeConstraintComponent → csvw:column ×2; sh:NodeConstraintComponent → csvw:table ×1 |
| TableGroup-invalid-Column-csvw:title | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → csvw:column ×2; sh:NodeConstraintComponent → csvw:table ×1; sh:UniqueLangConstraintComponent → csvw:title ×3 |
| TableGroup-invalid-Column-dct:description | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → csvw:column ×2; sh:NodeConstraintComponent → csvw:table ×1; sh:UniqueLangConstraintComponent → dct:description ×3 |
| TableGroup-invalid-Column-csvw:propertyUrl | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → csvw:column ×2; sh:NodeConstraintComponent → csvw:table ×1; sh:NodeKindConstraintComponent → csvw:propertyUrl ×3 |
| TableGroup-invalid-Table-title | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → csvw:table ×1; sh:UniqueLangConstraintComponent → dct:title ×2 |
| Activity-dct:type-IRI | Combined | PASS | PASS | — |
| Activity-dct:type-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → dct:type ×1 |
| R03-blank | Combined | PASS | PASS | — |
| R03-named | Combined | PASS | PASS | — |
| R03-external | Combined | PASS | PASS | — |
| R03-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → prov:wasGeneratedBy ×1 |
| R03-invalid-nested | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → prov:wasGeneratedBy ×1; sh:NodeKindConstraintComponent → dct:type ×2 |
| DatasetSeries-dct:title-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dct:title ×1 |
| DatasetSeries-dct:description-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dct:description ×1 |
| DatasetSeries-dct:description-duplicate-lang | Combined | FAIL (expected) | FAIL (expected) | sh:UniqueLangConstraintComponent → dct:description ×1 |
| DatasetSeries-invalid-publisher | Combined | FAIL (expected) | FAIL (expected) | sh:NodeConstraintComponent → dct:publisher ×1; sh:NodeKindConstraintComponent → foaf:homepage ×2 |
| DataService-dct:accessRights-R02-custom-combined | Combined | PASS | PASS | — |
| DataService-dct:accessRights-R02-custom-bundle | DataService.ttl | PASS | PASS | — |
| Dataset-dct:accessRights-R02-custom-combined | Combined | FAIL (expected) | FAIL (expected) | sh:InConstraintComponent → dct:accessRights ×1 |
| Dataset-dct:accessRights-R02-custom-bundle | Dataset.ttl | FAIL (expected) | FAIL (expected) | sh:InConstraintComponent → dct:accessRights ×1 |
| DataService-dcat:endpointURL-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dcat:endpointURL ×1 |
| DataService-dcat:endpointDescription-missing | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dcat:endpointDescription ×1 |
| DataService-dcat:servesDataset-literal | Combined | FAIL (expected) | FAIL (expected) | sh:NodeKindConstraintComponent → dcat:servesDataset ×1 |
| Dataset-dcat:theme-non-default | Combined | PASS | PASS | — |
| Dataset-dcat:theme-missing-default | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dcat:theme ×1 |
| DataService-dcat:theme-non-default | Combined | PASS | PASS | — |
| DataService-dcat:theme-missing-default | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dcat:theme ×1 |
| Dataset-dcatap:applicableLegislation-non-default | Combined | PASS | PASS | — |
| Dataset-dcatap:applicableLegislation-missing-default | Combined | FAIL (expected) | FAIL (expected) | sh:MinCountConstraintComponent → dcatap:applicableLegislation ×1 |
| Dataset-healthdcatap:numberOfRecords-nonnegative | Combined | PASS | PASS | — |
| Dataset-healthdcatap:numberOfRecords-negative | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:numberOfRecords ×1 |
| Dataset-healthdcatap:numberOfRecords-string | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:numberOfRecords ×1 |
| Dataset-healthdcatap:numberOfUniqueIndividuals-nonnegative | Combined | PASS | PASS | — |
| Dataset-healthdcatap:numberOfUniqueIndividuals-negative | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:numberOfUniqueIndividuals ×1 |
| Dataset-healthdcatap:numberOfUniqueIndividuals-string | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:numberOfUniqueIndividuals ×1 |
| Dataset-healthdcatap:minTypicalAge-nonnegative | Combined | PASS | PASS | — |
| Dataset-healthdcatap:minTypicalAge-negative | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:minTypicalAge ×1 |
| Dataset-healthdcatap:minTypicalAge-string | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:minTypicalAge ×1 |
| Dataset-healthdcatap:maxTypicalAge-nonnegative | Combined | PASS | PASS | — |
| Dataset-healthdcatap:maxTypicalAge-negative | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:maxTypicalAge ×1 |
| Dataset-healthdcatap:maxTypicalAge-string | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → healthdcatap:maxTypicalAge ×1 |
| Distribution-dcat:byteSize-nonnegative | Combined | PASS | PASS | — |
| Distribution-dcat:byteSize-negative | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dcat:byteSize ×1 |
| Distribution-dcat:byteSize-string | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dcat:byteSize ×1 |
| Dataset-dcat:temporalResolution-duration | Combined | PASS | PASS | — |
| Dataset-dcat:temporalResolution-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dcat:temporalResolution ×1 |
| Distribution-dcat:temporalResolution-duration | Combined | PASS | PASS | — |
| Distribution-dcat:temporalResolution-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dcat:temporalResolution ×1 |
| Distribution-valid-checksum | Combined | PASS | PASS | — |
| Distribution-invalid-checksum | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → spdx:checksumValue ×2; sh:NodeConstraintComponent → spdx:checksum ×1 |
| Kind-vcard:fn-string | Combined | PASS | PASS | — |
| Kind-vcard:fn-langString | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → vcard:fn ×1 |
| Catalog-dct:issued-regex-valid | Combined | PASS | PASS | — |
| Catalog-dct:issued-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:issued ×1 |
| Catalog-dct:issued-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:issued ×1 |
| Catalog-dct:modified-regex-valid | Combined | PASS | PASS | — |
| Catalog-dct:modified-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:modified ×1 |
| Catalog-dct:modified-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:modified ×1 |
| DataService-dct:modified-regex-valid | Combined | PASS | PASS | — |
| DataService-dct:modified-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:modified ×1 |
| DataService-dct:modified-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:modified ×1 |
| DatasetSeries-dct:issued-regex-valid | Combined | PASS | PASS | — |
| DatasetSeries-dct:issued-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:issued ×1 |
| DatasetSeries-dct:issued-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:issued ×1 |
| DatasetSeries-dct:modified-regex-valid | Combined | PASS | PASS | — |
| DatasetSeries-dct:modified-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:modified ×1 |
| DatasetSeries-dct:modified-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:modified ×1 |
| Dataset-dct:issued-regex-valid | Combined | PASS | PASS | — |
| Dataset-dct:issued-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:issued ×1 |
| Dataset-dct:issued-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:issued ×1 |
| Dataset-dct:modified-regex-valid | Combined | PASS | PASS | — |
| Dataset-dct:modified-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:modified ×1 |
| Dataset-dct:modified-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:modified ×1 |
| Distribution-dct:issued-regex-valid | Combined | PASS | PASS | — |
| Distribution-dct:issued-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:issued ×1 |
| Distribution-dct:issued-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:issued ×1 |
| Distribution-dct:modified-regex-valid | Combined | PASS | PASS | — |
| Distribution-dct:modified-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dct:modified ×1 |
| Distribution-dct:modified-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dct:modified ×1 |
| PeriodOfTime-dcat:startDate-regex-valid | Combined | PASS | PASS | — |
| PeriodOfTime-dcat:startDate-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dcat:startDate ×1 |
| PeriodOfTime-dcat:startDate-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dcat:startDate ×1 |
| PeriodOfTime-dcat:endDate-regex-valid | Combined | PASS | PASS | — |
| PeriodOfTime-dcat:endDate-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → dcat:endDate ×1 |
| PeriodOfTime-dcat:endDate-datetime-wrong-datatype | Combined | FAIL (expected) | FAIL (expected) | sh:DatatypeConstraintComponent → dcat:endDate ×1 |
| Agent-foaf:mbox-regex-valid | Combined | PASS | PASS | — |
| Agent-foaf:mbox-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → foaf:mbox ×1 |
| Kind-vcard:hasEmail-regex-valid | Combined | PASS | PASS | — |
| Kind-vcard:hasEmail-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → vcard:hasEmail ×1 |
| Dataset-hri:anatomicalLocationCovered-regex-valid | Combined | PASS | PASS | — |
| Dataset-hri:anatomicalLocationCovered-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → hri:anatomicalLocationCovered ×1 |
| Dataset-hri:healthConditionOfInterest-regex-valid | Combined | PASS | PASS | — |
| Dataset-hri:healthConditionOfInterest-regex-invalid | Combined | FAIL (expected) | FAIL (expected) | sh:PatternConstraintComponent → hri:healthConditionOfInterest ×1 |
| PeriodOfTime-both-timezone | Combined | PASS | PASS | — |
| Dataset-hri:healthConditionOfInterest-ICD10 | Combined | PASS | PASS | — |
| Dataset-hri:healthConditionOfInterest-ICD11 | Combined | PASS | PASS | — |
| Dataset-hri:healthConditionOfInterest-ORPHA | Combined | PASS | PASS | — |
| Dataset-dct:accessRights-enum-1-PUBLIC | Combined | PASS | PASS | — |
| Dataset-dct:accessRights-enum-2-RESTRICTED | Combined | PASS | PASS | — |
| Dataset-dct:accessRights-enum-3-NON_PUBLIC | Combined | PASS | PASS | — |
| Dataset-dct:accessRights-enum-unlisted | Combined | FAIL (expected) | FAIL (expected) | sh:InConstraintComponent → dct:accessRights ×1 |
| Distribution-adms:status-enum-1-COMPLETED | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-2-DEVELOP | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-3-WITHDRAWN | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-4-PLANNED | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-5-ARCHIVE | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-6-ONGOING | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-7-REQUIRED | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-8-OP_DATPRO | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-9-DEPRECATED | Combined | PASS | PASS | — |
| Distribution-adms:status-enum-unlisted | Combined | FAIL (expected) | FAIL (expected) | sh:InConstraintComponent → adms:status ×1 |

**Behavioral result:** 161/161 matched; 81 conforming, 80 intentionally nonconforming. Includes actual knownGood and knownBad fixtures, every independent bundle, all 15 regex-bearing pairs (positive and negative), each of the five explicit datatype families, all three non-binding IRI defaults, all nine R01 enumerants and all three R02 enumerants, and all R03 cases. The R02 custom IRI is literally the same term in Dataset and DataService tests for both combined and bundle graphs. R03 permits blank, named and externally referenced Activity nodes; literals and invalid nested Activities are rejected. The valid ISO-8601 timezone-bearing dateTimes and mailto IRIs pass under pySHACL 0.40.2; malformed mailto and timezone-less dateTimes fail their frozen regexes. Turtle escape notation was not substituted for the actual decoded lexical regex. No baseline constraints changed.

## 3. Intentional Difference Sign-Off Record

| Difference ID | Decision | Technical disposition | Deployment/maintainer disposition |
|---|---|---|---|
| P4-HDR-01 | Omit only the legacy ontology-header triples on subjects explicitly typed owl:Ontology, per Phase 1 locked header-normalization policy | ACCEPTED as the sole intentional graph delta: 335 triples; 0 unexplained differences, 98/98 staged tests; parser evidence below | Pending disposable FDP/consumer runtime sign-off in Step 4C; no production authorization inferred |

The unchanged normalization function `tests/test_shape_composition.py::_remove_ontology_metadata` removes only `rdf:type owl:Ontology` and `rdfs:label`, `rdfs:comment`, `dct:description`, `owl:versionInfo` on those ontology subjects. Thus raw baseline count minus normalized count is the entire authorized omission, not an arbitrary subtraction. The generated graph is unmodified by normalization.

| Artifact | Frozen raw | Frozen normalized | Generated | Headers omitted | Missing | Extra | Iso / meta / node refs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PiecesShape/hrishapes-activity.ttl | 15 | 10 | 10 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-adms_identifier.ttl | 25 | 20 | 20 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-agent.ttl | 76 | 71 | 71 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-attribution.ttl | 24 | 19 | 19 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-catalogue.ttl | 158 | 153 | 153 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-checksum.ttl | 27 | 22 | 22 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-column.ttl | 52 | 47 | 47 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-dataservice.ttl | 185 | 180 | 180 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-dataset.ttl | 442 | 437 | 437 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-datasetseries.ttl | 90 | 85 | 85 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-distribution.ttl | 216 | 211 | 211 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-kind.ttl | 34 | 29 | 29 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-periodoftime.ttl | 28 | 23 | 23 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-provenancestatement.ttl | 17 | 12 | 12 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-qualitycertificate.ttl | 24 | 19 | 19 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-relationship.ttl | 24 | 19 | 19 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-resource.ttl | 8 | 3 | 3 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-table.ttl | 40 | 35 | 35 | 5 | 0 | 0 | PASS / PASS / PASS |
| PiecesShape/hrishapes-tablegroup.ttl | 24 | 19 | 19 | 5 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/Catalog.ttl | 296 | 276 | 276 | 20 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/DataService.ttl | 320 | 300 | 300 | 20 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/Dataset.ttl | 709 | 659 | 659 | 50 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/DatasetSeries.ttl | 228 | 208 | 208 | 20 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/Distribution.ttl | 271 | 256 | 256 | 15 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/Resource.ttl | 8 | 3 | 3 | 5 | 0 | 0 | PASS / PASS / PASS |
| FairDataPointShape/TableGroup.ttl | 116 | 101 | 101 | 15 | 0 | 0 | PASS / PASS / PASS |
| ValidationShape/HRI-Datamodel-shapes.ttl | 1509 | 1414 | 1414 | 95 | 0 | 0 | PASS / PASS / PASS |
| TOTAL | 4966 | 4631 | 4631 | 335 | 0 | 0 | 27/27 each |

The header-free outputs passed the unmodified baseline suite and the actual metadata-automation RDF merge path. A supplemental Java source probe also parsed all 27 files (see limitations below). **Important:** publication may still be classified as UPDATE by an existing FDP schema tool's strict RDF comparison, and a schema version bump may follow; this is a change-detection effect, not a syntax or validation failure. It must be tested at Step 4C.

## 4. Downstream consumer compatibility (read-only)

Inspected default branch heads and the deployed SchemaTool image's matching source tag using immutable GitHub commit references. No consumer repo was changed. Checks against scratch generated artifacts used the same deterministic Step 4A bytes confirmed by the new cross-seed/committed-manifest test.

| Consumer (branch / exact commit) | Inspected files | Artifact / metadata contract | Header impact / disposition |
| --- | --- | --- | --- |
| [Health-RI/img2catalog](https://github.com/Health-RI/img2catalog) main `064aa46c8b24508980642e7b119d8fb49daa30a0` | `dev-setup/README.md`, `dev-setup/fdp/compose.yml`, `dev-setup/fdp/properties-v2.1.0.yaml`, `dev-setup/fdp/application-v210.yml`, `dev-setup/fdp/seed/seed_catalogs.py`, `docs/fdp.md`, `src/img2catalog/outputs/fdp.py` | Exact structural equality of the v2.1.0 config against generated Properties.yaml (all nine keys, seven publication names, ordered filenames, five resources, default paths). Compose mounts it read-only for schema-tool-v210 (image 1.0.6); inputDir still points upstream v2.1.0. Production output code parses RDF responses, not local SHACL headers. | PASS config and path inspection; no header requirement found. FDP schema publication and img2catalog integration not executed; use disposable environment. |
| [Health-RI/metadata-shacl-validation](https://github.com/Health-RI/metadata-shacl-validation) master `1a8ddc65b102a3c43dd7215d180c2739e01d25df` | `README.md`, `docker-compose.yml`, `validator/resources/healthri/config.properties` | Remote text/turtle combined artifact path for develop/testing and v2.0.2. Generated combined name/path matches the current layout. Existing pinned v1.0.2 URLs point to historical unprefixed Piece filenames (Resource.ttl, Catalog.ttl, Dataset.ttl, DatasetSeries.ttl, Distribution.ttl, DataService.ttl); those old tag paths must remain unchanged, not redirected to v2.1.0 output. | PASS current artifact path and content-type inspection; no header-dependent configuration found. External isaitb/shacl-validator image (latest) cannot be tested without Docker; actual remote validation runtime unverified. |
| [Health-RI/metadata-automation](https://github.com/Health-RI/metadata-automation) main `cb5ee7ee9d05b123215564d0728cf345905968a7` | `README.md`, `action.yml`, `metadata_automation/cli.py`, `metadata_automation/fdp/properties.py`, `metadata_automation/fdp/shapes.py`, `inputs/fdp/Properties-base.yaml` | Consumes class-sheet-derived memberships and base Properties; writes three directories. The default combined filename is hrishapes-shapes.ttl; action validation-file-name override HRI-Datamodel-shapes.ttl matches generated output. Checked exact seven bundle memberships and all nine keys. | PASS actual merge_fdp_shapes + generate_properties scratch execution, no ontology header dependency. See measured results below. |
| [Health-RI/FairDataPointSchemaTool](https://github.com/Health-RI/FairDataPointSchemaTool) master `92df44b2ba568b0c374072c3b66fb6d0dbb550c6`; tag v1.0.6 peeled commit `0a2d7982b319ab65ffba5bd01182b9729ff019a0` | `README.md`, `Properties.yaml`, `pom.xml`, and under `src/main/java/nl/healthri/fdp/uploadschema/`: `config/fdp/Properties.java`, `SchemaTools.java`, `services/SchemaToolService.java`, `services/ShapeTaskService.java`, `services/ResourceTaskService.java`, `utils/FileHandler.java`, `utils/RdfUtils.java`, `utils/SchemaInfo.java`, `utils/ResourceInfo.java`; tag additionally `domain/Version.java` | Resolved actual upstream URL from metadata-automation README. Properties loader maps all nine keys and the three nested resource fields; reads the piece URIs using inputDir + filename; local template mode emits space-stripped bundle names and HRI-Datamodel-shapes.ttl. Publication names, parent relationships, files and version all resolve. Optional outputRoot/templateDir are absent in both frozen and generated v2.1.0 config; needed for template command, not the normal schema/resource publish path. | PASS static configuration and loading contract; actual identical FileHandler source parsed 27/27 with locally available RDF4J 4.2.3 (supplemental). Tag uses RDF4J 5.1.3/Jackson 2.18.3, master RDF4J 5.3.1/Jackson 2.22.3; those exact runtimes and live schema updates not executed. Strict graph comparison may mark header-only delta UPDATE. |

### Direct compatibility observations

All publication names in `schemasToPublish` match keys in `schemas`: Resource, Dataset, Catalog, Distribution, Dataset Series, Data Service, Table Group. All ordered piece filenames exist; each space-stripped bundle name maps to the generated corresponding TTL; all parent/child and resource schema labels resolve. The configuration preserves the frozen historical `inputDir` URL exactly. A cutover test **must deliberately override this in a scratch copy** to a local generated-piece mount or a disposable HTTP server; otherwise it would exercise the original tagged files.

The actual metadata-automation checkout at `cb5ee7ee9d05b123215564d0728cf345905968a7` was clean. In the existing audit environment (Python 3.12.16, RDFLib 7.6.0, pandas 2.2.3, PyYAML 6.0.3; used only for the consumer probe because the qualified migration environment has no pandas), `fdp_schema_classes` independently read the frozen FDP workbook, `merge_fdp_shapes` loaded the generated pieces and emitted the eight consumer outputs, and `generate_properties` accepted the generated config as base and recomputed its three derived sections from the frozen FDP workbook. All nine fields were equal. The default combined filename was as documented; its contents were isomorphic.

```text
Workbook-derived names and dependencies match: True
Workbook schema memberships {'Resource': ['resource'], 'Dataset': ['dataset', 'kind', 'agent', 'adms_identifier', 'provenancestatement', 'attribution', 'relationship', 'qualitycertificate', 'periodoftime', 'activity'], 'Catalog': ['catalogue', 'kind', 'agent', 'periodoftime'], 'Distribution': ['distribution', 'checksum', 'periodoftime'], 'Dataset Series': ['datasetseries', 'kind', 'agent', 'periodoftime'], 'Data Service': ['dataservice', 'kind', 'agent', 'adms_identifier'], 'Table Group': ['tablegroup', 'table', 'column']}
FairDataPointShape/Resource.ttl 3 isomorphic
FairDataPointShape/Dataset.ttl 659 isomorphic
FairDataPointShape/Catalog.ttl 276 isomorphic
FairDataPointShape/Distribution.ttl 256 isomorphic
FairDataPointShape/DatasetSeries.ttl 208 isomorphic
FairDataPointShape/DataService.ttl 300 isomorphic
FairDataPointShape/TableGroup.ttl 101 isomorphic
ValidationShape/hrishapes-shapes.ttl 1414 isomorphic
PASS: actual metadata-automation merge_fdp_shapes parser and writer
Properties as base plus regenerated schemas/resources/schemasToPublish: True
schemas True
parentChild True
resources True
schemasToPublish True
schemaVersion True
inputDir True
piecesDir True
fairDataPointDir True
validationDir True
```

The inspected SchemaTool `FileHandler.java` at master and v1.0.6 is byte-identical. Executed its actual `readFiles` method in Java 21 source-file mode, adding only a local probe entry point and using the existing xls2rdf jar's RDF4J 4.2.3 dependency (not pretending to run the deployed RDF4J 5.1.3). No HTTP calls or FDP authentication; every URI was a local scratch file. It loaded all 27 outputs with these measured counts:

```text
PARSED FairDataPointShape/Catalog.ttl 276
PARSED FairDataPointShape/DataService.ttl 300
PARSED FairDataPointShape/Dataset.ttl 659
PARSED FairDataPointShape/DatasetSeries.ttl 208
PARSED FairDataPointShape/Distribution.ttl 256
PARSED FairDataPointShape/Resource.ttl 3
PARSED FairDataPointShape/TableGroup.ttl 101
PARSED PiecesShape/hrishapes-activity.ttl 10
PARSED PiecesShape/hrishapes-adms_identifier.ttl 20
PARSED PiecesShape/hrishapes-agent.ttl 71
PARSED PiecesShape/hrishapes-attribution.ttl 19
PARSED PiecesShape/hrishapes-catalogue.ttl 153
PARSED PiecesShape/hrishapes-checksum.ttl 22
PARSED PiecesShape/hrishapes-column.ttl 47
PARSED PiecesShape/hrishapes-dataservice.ttl 180
PARSED PiecesShape/hrishapes-dataset.ttl 437
PARSED PiecesShape/hrishapes-datasetseries.ttl 85
PARSED PiecesShape/hrishapes-distribution.ttl 211
PARSED PiecesShape/hrishapes-kind.ttl 29
PARSED PiecesShape/hrishapes-periodoftime.ttl 23
PARSED PiecesShape/hrishapes-provenancestatement.ttl 12
PARSED PiecesShape/hrishapes-qualitycertificate.ttl 19
PARSED PiecesShape/hrishapes-relationship.ttl 19
PARSED PiecesShape/hrishapes-resource.ttl 3
PARSED PiecesShape/hrishapes-table.ttl 35
PARSED PiecesShape/hrishapes-tablegroup.ttl 19
PARSED ValidationShape/HRI-Datamodel-shapes.ttl 1414
```

Static inspection of `Properties.load` (Jackson YAML), `FileHandler.readFiles` (RDF4J Rio TURTLE), `RdfUtils`, `ShapeTaskService.createTasks` and `SchemaToolService` shows no reliance on owl:Ontology headers. The latter uses strict `Models.isomorphic` to decide SAME versus UPDATE against stored FDP schema definitions; `Version.next` returns the requested version if higher, otherwise increments the stored patch. A prior definition containing the omitted headers can therefore trigger a change/update even at requested 2.1.0. This is not a SHACL behavior difference, but is a real deployment consideration. Header omission is not yet a claim of full live compatibility: the installed image's exact RDF4J/Jackson, the external validator runtime, and FDP/UI/REST publication were not executed here. No inaccessible repository; runtime limits are disclosed rather than extrapolated.

### Step 4C disposable FDP verification plan

**Executor result:** `command -v docker` returned no executable; `/var/run/docker.sock` absent. Docker CLI/Compose/daemon not available, so neither `docker info` nor `docker compose version` could run. Java 21 present; Maven unavailable. Step 4C must run on a Docker-enabled local/authorized executor, not this sandbox.

1. In a sandboxed checkout of the fork's approved Phase 4 branch, generate all 31 files using the pinned Python environment; check manifest bytes/digests and the 27 equivalence checks before using them. Retain generated output outside Git.
2. Take a disposable copy of img2catalog's exact v2.1.0 dev-setup, using the pinned FDP 1.19.1, client 1.0.16, Mongo 8.0, GraphDB 10.8.2 and schema update tool 1.0.6. Use a unique Compose project name and new volumes/ports; do not connect to any existing or production FDP. Check Docker daemon and Compose version locally.
3. Mount generated `Core/Properties.yaml` as a **scratch copy**; change only `inputDir` to e.g. `file:///generated/Core/PiecesShape/` inside the schema-tool container, mount generated Core read-only, explicitly verify the tool logs load these exact files (not the upstream tag). Check seven schema publication names, expected inheritance and five resource relationships. The tool may exit zero on failure; require logs and REST GET results, not just status code. The optional template path is not needed.
4. Instantiate and retrieve test records using known-good/minimal examples, nested Kind/Agent, Resource, TableGroup/Table/Column and R03 Activity; test invalid enum/nested cases and DASH editor/default rendering. Compare actual retrieved RDF and shape constraints to the generated bundles and baseline. Exercise the validator combined graph using a scratch validator config pointed at the generated file, and confirm good/bad results.
5. For upgrade behavior, first seed a disposable FDP with the frozen pieces and then substitute the header-free generated pieces; record actual SAME/UPDATE decisions, version impact and resource links. Run again against already updated shapes to verify idempotence; do not force update unless explicitly authorized for the disposable test. Distinguish approved header omission from accidental schema semantic differences. Verify img2catalog's v2.1.0 seed/push path with disposable input data and report status.
6. Stop/remove **only the disposable project's** containers and volumes, record the command output and evidence in the Step 4C report, and request deployment sign-off. No real FDP cutover in this phase.

## 5. Complete Phase 4 test list

These are the exact 207 collected test IDs from the final passing migration run (34 existing Phase 3 tests not repeated here); per-behavior outcomes are in section 2.

```text
test_cat1_determinism_manifest
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-activity.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-adms_identifier.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-agent.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-attribution.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-catalogue.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-checksum.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-column.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-dataservice.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-dataset.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-datasetseries.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-distribution.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-kind.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-periodoftime.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-provenancestatement.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-qualitycertificate.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-relationship.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-resource.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-table.ttl]
test_cat1_artifact_equivalence_and_meta[PiecesShape/hrishapes-tablegroup.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/Catalog.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/DataService.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/Dataset.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/DatasetSeries.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/Distribution.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/Resource.ttl]
test_cat1_artifact_equivalence_and_meta[FairDataPointShape/TableGroup.ttl]
test_cat1_artifact_equivalence_and_meta[ValidationShape/HRI-Datamodel-shapes.ttl]
test_cat1_strict_composition[combined]
test_cat1_strict_composition[Resource]
test_cat1_strict_composition[Dataset]
test_cat1_strict_composition[Catalog]
test_cat1_strict_composition[Distribution]
test_cat1_strict_composition[DatasetSeries]
test_cat1_strict_composition[DataService]
test_cat1_strict_composition[TableGroup]
test_cat1_predicate_totals
test_cat1_properties
test_cat1_distribution_linkml[validate-consolidated-reference.yaml]
test_cat1_distribution_linkml[validate-derived-fdp.yaml]
test_cat1_distribution_linkml[lint-consolidated-reference.yaml]
test_cat1_distribution_linkml[lint-derived-fdp.yaml]
test_cat2_staged_baseline
test_cat3_coverage
test_cat3_behavior[knownGood]
test_cat3_behavior[knownBad]
test_cat3_behavior[bundle-Resource-minimal]
test_cat3_behavior[bundle-Resource-open]
test_cat3_behavior[bundle-Dataset-minimal]
test_cat3_behavior[bundle-Catalog-minimal]
test_cat3_behavior[bundle-Distribution-minimal]
test_cat3_behavior[bundle-DatasetSeries-minimal]
test_cat3_behavior[bundle-DataService-minimal]
test_cat3_behavior[bundle-TableGroup-minimal]
test_cat3_behavior[bundle-TableGroup-open]
test_cat3_behavior[Agent-minimal]
test_cat3_behavior[Kind-minimal]
test_cat3_behavior[Identifier-minimal]
test_cat3_behavior[PeriodOfTime-minimal]
test_cat3_behavior[ProvenanceStatement-minimal]
test_cat3_behavior[Attribution-minimal]
test_cat3_behavior[Relationship-minimal]
test_cat3_behavior[QualityCertificate-minimal]
test_cat3_behavior[Activity-minimal]
test_cat3_behavior[Checksum-minimal]
test_cat3_behavior[TableGroup-minimal]
test_cat3_behavior[Table-minimal]
test_cat3_behavior[Column-minimal]
test_cat3_behavior[Resource-minimal]
test_cat3_behavior[Catalog-minimal]
test_cat3_behavior[Dataset-minimal]
test_cat3_behavior[Distribution-minimal]
test_cat3_behavior[DatasetSeries-minimal]
test_cat3_behavior[DataService-minimal]
test_cat3_behavior[Resource-open]
test_cat3_behavior[Agent-duplicate-lang-name]
test_cat3_behavior[Agent-foaf:homepage-literal]
test_cat3_behavior[Identifier-skos:notation-missing]
test_cat3_behavior[Identifier-skos:notation-two]
test_cat3_behavior[ProvenanceStatement-rdfs:label-missing]
test_cat3_behavior[ProvenanceStatement-rdfs:label-duplicate-lang]
test_cat3_behavior[Attribution-nested-valid]
test_cat3_behavior[Attribution-invalid-agent]
test_cat3_behavior[Attribution-dcat:hadRole-literal]
test_cat3_behavior[Relationship-dcat:hadRole-missing]
test_cat3_behavior[Relationship-dcat:hadRole-literal]
test_cat3_behavior[Relationship-dct:relation-missing]
test_cat3_behavior[Relationship-dct:relation-literal]
test_cat3_behavior[QualityCertificate-valid]
test_cat3_behavior[QualityCertificate-oa:hasTarget-literal]
test_cat3_behavior[QualityCertificate-oa:hasBody-literal]
test_cat3_behavior[Checksum-spdx:algorithm-missing]
test_cat3_behavior[Checksum-spdx:checksumValue-missing]
test_cat3_behavior[Checksum-spdx:checksumValue-wrong-datatype]
test_cat3_behavior[TableGroup-invalid-Column-csvw:name]
test_cat3_behavior[TableGroup-invalid-Column-csvw:title]
test_cat3_behavior[TableGroup-invalid-Column-dct:description]
test_cat3_behavior[TableGroup-invalid-Column-csvw:propertyUrl]
test_cat3_behavior[TableGroup-invalid-Table-title]
test_cat3_behavior[Activity-dct:type-IRI]
test_cat3_behavior[Activity-dct:type-literal]
test_cat3_behavior[R03-blank]
test_cat3_behavior[R03-named]
test_cat3_behavior[R03-external]
test_cat3_behavior[R03-literal]
test_cat3_behavior[R03-invalid-nested]
test_cat3_behavior[DatasetSeries-dct:title-missing]
test_cat3_behavior[DatasetSeries-dct:description-missing]
test_cat3_behavior[DatasetSeries-dct:description-duplicate-lang]
test_cat3_behavior[DatasetSeries-invalid-publisher]
test_cat3_behavior[DataService-dct:accessRights-R02-custom-combined]
test_cat3_behavior[DataService-dct:accessRights-R02-custom-bundle]
test_cat3_behavior[Dataset-dct:accessRights-R02-custom-combined]
test_cat3_behavior[Dataset-dct:accessRights-R02-custom-bundle]
test_cat3_behavior[DataService-dcat:endpointURL-missing]
test_cat3_behavior[DataService-dcat:endpointDescription-missing]
test_cat3_behavior[DataService-dcat:servesDataset-literal]
test_cat3_behavior[Dataset-dcat:theme-non-default]
test_cat3_behavior[Dataset-dcat:theme-missing-default]
test_cat3_behavior[DataService-dcat:theme-non-default]
test_cat3_behavior[DataService-dcat:theme-missing-default]
test_cat3_behavior[Dataset-dcatap:applicableLegislation-non-default]
test_cat3_behavior[Dataset-dcatap:applicableLegislation-missing-default]
test_cat3_behavior[Dataset-healthdcatap:numberOfRecords-nonnegative]
test_cat3_behavior[Dataset-healthdcatap:numberOfRecords-negative]
test_cat3_behavior[Dataset-healthdcatap:numberOfRecords-string]
test_cat3_behavior[Dataset-healthdcatap:numberOfUniqueIndividuals-nonnegative]
test_cat3_behavior[Dataset-healthdcatap:numberOfUniqueIndividuals-negative]
test_cat3_behavior[Dataset-healthdcatap:numberOfUniqueIndividuals-string]
test_cat3_behavior[Dataset-healthdcatap:minTypicalAge-nonnegative]
test_cat3_behavior[Dataset-healthdcatap:minTypicalAge-negative]
test_cat3_behavior[Dataset-healthdcatap:minTypicalAge-string]
test_cat3_behavior[Dataset-healthdcatap:maxTypicalAge-nonnegative]
test_cat3_behavior[Dataset-healthdcatap:maxTypicalAge-negative]
test_cat3_behavior[Dataset-healthdcatap:maxTypicalAge-string]
test_cat3_behavior[Distribution-dcat:byteSize-nonnegative]
test_cat3_behavior[Distribution-dcat:byteSize-negative]
test_cat3_behavior[Distribution-dcat:byteSize-string]
test_cat3_behavior[Dataset-dcat:temporalResolution-duration]
test_cat3_behavior[Dataset-dcat:temporalResolution-wrong-datatype]
test_cat3_behavior[Distribution-dcat:temporalResolution-duration]
test_cat3_behavior[Distribution-dcat:temporalResolution-wrong-datatype]
test_cat3_behavior[Distribution-valid-checksum]
test_cat3_behavior[Distribution-invalid-checksum]
test_cat3_behavior[Kind-vcard:fn-string]
test_cat3_behavior[Kind-vcard:fn-langString]
test_cat3_behavior[Catalog-dct:issued-regex-valid]
test_cat3_behavior[Catalog-dct:issued-regex-invalid]
test_cat3_behavior[Catalog-dct:issued-datetime-wrong-datatype]
test_cat3_behavior[Catalog-dct:modified-regex-valid]
test_cat3_behavior[Catalog-dct:modified-regex-invalid]
test_cat3_behavior[Catalog-dct:modified-datetime-wrong-datatype]
test_cat3_behavior[DataService-dct:modified-regex-valid]
test_cat3_behavior[DataService-dct:modified-regex-invalid]
test_cat3_behavior[DataService-dct:modified-datetime-wrong-datatype]
test_cat3_behavior[DatasetSeries-dct:issued-regex-valid]
test_cat3_behavior[DatasetSeries-dct:issued-regex-invalid]
test_cat3_behavior[DatasetSeries-dct:issued-datetime-wrong-datatype]
test_cat3_behavior[DatasetSeries-dct:modified-regex-valid]
test_cat3_behavior[DatasetSeries-dct:modified-regex-invalid]
test_cat3_behavior[DatasetSeries-dct:modified-datetime-wrong-datatype]
test_cat3_behavior[Dataset-dct:issued-regex-valid]
test_cat3_behavior[Dataset-dct:issued-regex-invalid]
test_cat3_behavior[Dataset-dct:issued-datetime-wrong-datatype]
test_cat3_behavior[Dataset-dct:modified-regex-valid]
test_cat3_behavior[Dataset-dct:modified-regex-invalid]
test_cat3_behavior[Dataset-dct:modified-datetime-wrong-datatype]
test_cat3_behavior[Distribution-dct:issued-regex-valid]
test_cat3_behavior[Distribution-dct:issued-regex-invalid]
test_cat3_behavior[Distribution-dct:issued-datetime-wrong-datatype]
test_cat3_behavior[Distribution-dct:modified-regex-valid]
test_cat3_behavior[Distribution-dct:modified-regex-invalid]
test_cat3_behavior[Distribution-dct:modified-datetime-wrong-datatype]
test_cat3_behavior[PeriodOfTime-dcat:startDate-regex-valid]
test_cat3_behavior[PeriodOfTime-dcat:startDate-regex-invalid]
test_cat3_behavior[PeriodOfTime-dcat:startDate-datetime-wrong-datatype]
test_cat3_behavior[PeriodOfTime-dcat:endDate-regex-valid]
test_cat3_behavior[PeriodOfTime-dcat:endDate-regex-invalid]
test_cat3_behavior[PeriodOfTime-dcat:endDate-datetime-wrong-datatype]
test_cat3_behavior[Agent-foaf:mbox-regex-valid]
test_cat3_behavior[Agent-foaf:mbox-regex-invalid]
test_cat3_behavior[Kind-vcard:hasEmail-regex-valid]
test_cat3_behavior[Kind-vcard:hasEmail-regex-invalid]
test_cat3_behavior[Dataset-hri:anatomicalLocationCovered-regex-valid]
test_cat3_behavior[Dataset-hri:anatomicalLocationCovered-regex-invalid]
test_cat3_behavior[Dataset-hri:healthConditionOfInterest-regex-valid]
test_cat3_behavior[Dataset-hri:healthConditionOfInterest-regex-invalid]
test_cat3_behavior[PeriodOfTime-both-timezone]
test_cat3_behavior[Dataset-hri:healthConditionOfInterest-ICD10]
test_cat3_behavior[Dataset-hri:healthConditionOfInterest-ICD11]
test_cat3_behavior[Dataset-hri:healthConditionOfInterest-ORPHA]
test_cat3_behavior[Dataset-dct:accessRights-enum-1-PUBLIC]
test_cat3_behavior[Dataset-dct:accessRights-enum-2-RESTRICTED]
test_cat3_behavior[Dataset-dct:accessRights-enum-3-NON_PUBLIC]
test_cat3_behavior[Dataset-dct:accessRights-enum-unlisted]
test_cat3_behavior[Distribution-adms:status-enum-1-COMPLETED]
test_cat3_behavior[Distribution-adms:status-enum-2-DEVELOP]
test_cat3_behavior[Distribution-adms:status-enum-3-WITHDRAWN]
test_cat3_behavior[Distribution-adms:status-enum-4-PLANNED]
test_cat3_behavior[Distribution-adms:status-enum-5-ARCHIVE]
test_cat3_behavior[Distribution-adms:status-enum-6-ONGOING]
test_cat3_behavior[Distribution-adms:status-enum-7-REQUIRED]
test_cat3_behavior[Distribution-adms:status-enum-8-OP_DATPRO]
test_cat3_behavior[Distribution-adms:status-enum-9-DEPRECATED]
test_cat3_behavior[Distribution-adms:status-enum-unlisted]
test_cat4_nonempty_output
test_cat4_poc_rejected
```
