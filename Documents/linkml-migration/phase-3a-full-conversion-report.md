# Phase 3A — Full v2.1.0 SSOT conversion report

**PASS — authoring and full-scope composition ready for Step 3B independent completeness verification.** The seven authoritative SSOT files and root lint policy were generated deterministically; all three schema validations and lints passed. Final regressions: 117/117 isolated PoC tests and 98/98 unmodified baseline tests, zero failures or skips. This is not the Phase 3 exit-gate decision or a Phase 4 SHACL-generation/packaging verification.

- Target: `pedropaulofb/health-ri-metadata`, `linkml/phase-3-full-model`, created directly from [941447ca3c6ed38ce569b1c49a5b128940ac597c](https://github.com/pedropaulofb/health-ri-metadata/commit/941447ca3c6ed38ce569b1c49a5b128940ac597c). Equivalence anchor remains upstream develop `a0643906a3f6f234d0fad6f39b44069b6edce91c`, not the tag.
- Qualified environment reused without dependency changes: Python 3.12.16; linkml 1.12.1, linkml-runtime 1.12.1, rdflib 7.6.0, pyshacl 0.40.2, pytest 9.2.0, PyYAML 6.0.5, jsonschema 4.26.0, openpyxl 3.1.5.
- Authority: [mapping spec](phase-1-excel-to-linkml-mapping-spec.md), [profile spec](phase-1-fdp-profile-spec.md), [vocabulary spec](phase-1-vocabularies-spec.md), [profile schema](schemas/fdp-profile.schema.json), [vocabulary schema](schemas/vocabularies.schema.json), [inventory](phase-1-workbook-inventory.json), [audit](phase-1-shacl-discrepancy-audit.json), frozen workbooks and Properties.yaml. Both JSON documents validated with Draft 2020-12 + FormatChecker.
- The converter verifies archive SHA-256 against the baseline manifest, compares all inventoried workbook cells/hyperlinks, reconciles all 56 actual workbook value differences, derives Reference properties from workbook rows and uses exact committed technical terms from the Step 1A audit. It checks every English property name/trimmed definition against the committed audit; the slot table is verified against the 103-predicate specification. Vocabulary source alternatives and reconciliation notes come from the locked vocabulary table; the 37 instruction records are independently read from the frozen instruction workbook and compared with the embedded canonical records. Packaging is reconstructed from frozen Properties.yaml and five FDP_resources cells, then validated by the locked profile schema const. No live vocabulary retrieval.

## 1. File inventory

Only the following files belong to the Step 3A change. Physical lines include comments and blank lines; SHA-256 is over exact file bytes. All frozen baseline files, Phase 1/2 documents, PoC files, generate_shacl.py, dependency/CI configuration and existing tests are unchanged.

| Status | Repository path | Lines | SHA-256 |
| --- | --- | ---: | --- |
| Added | `schema/catalogue-model.yaml` | 3098 | `76c5104846209f2f2d5292d29a28e6b0d87847b804adf432fde67f8618caa66b` |
| Added | `schema/common.yaml` | 186 | `a75446f02c164b55091b2569c20fbefd549a215ddf94a91ffebdd6848ff4dbdf` |
| Added | `schema/health-ri-core.yaml` | 36 | `d659b0f47a268717775032dae71494406e7cddc43365369ce93591735f739f5e` |
| Added | `schema/supporting-entities.yaml` | 678 | `eb496ac888a3221f9eeeded029a9d79d08e52581d174864a9bba546138630380` |
| Added | `schema/tabular-model.yaml` | 299 | `bbfe2f41a67ce7a7e30af1630ed55f22f2269721df5c9cd606b9aa32dc2e4f2f` |
| Added | `profiles/fdp.yaml` | 1268 | `6148a597ff13af586fab0d6f251f8634e89f362971682211c0ce6e31ebd1f5fb` |
| Added | `vocabularies/vocabularies.yaml` | 1079 | `6ce104d8cd02f27bb6ab1eb589ba592bf7b2a78e4196f8bb2dbedaeb3ba5b2e4` |
| Added | `.linkmllint.yaml` | 31 | `faa48c546407bc5e56e1a6910ff2fe69f03a3ab9b510ca9701aaaa70a3d32b68` |
| Added | `scripts/linkml_migration/convert_v210_to_linkml.py` | 419 | `12832b92df0159ac65396034f091098fe137cac9c4635381795e7a2c45b67e6f` |
| Modified | `scripts/linkml_migration/compose_profile.py` | 425 | `35c889ab3b7d5133d587c21179a8541949fbbdc99eda5a24f310dcbc2dbfbeab` |
| Added | `Documents/linkml-migration/phase-3a-full-conversion-report.md` | 459 | — (self) |

Ten additions and one authorized modification. The 7 SSOT YAMLs plus lint config regenerate byte-for-byte; consolidated Reference/FDP exports and command logs remain outside Git. No Phase 4 graph or bundle was generated. No Step 3B suite was written.

## 2. Five-module layout

Each module declares the exact ID https://w3id.org/health-ri/linkml/<module-name>, name, version 2.1.0, default_prefix hrishapes, default_range string, the identical 25 published namespaces plus linkml. The root is the only complete entry point; no implicit Resource inheritance. Import graph is acyclic (catalogue depends on supporting and tabular, both depend on common, common imports linkml:types).

| Module | Classes (canonical) | Global slots | Shared slot uses / slot_usage records | Local attributes | Pairs | Imports (ordered) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| common | — | 29 | 0 | 0 | 0 | linkml:types |
| supporting-entities | Agent, Kind, Identifier, PeriodOfTime, ProvenanceStatement, Attribution, Relationship, QualityCertificate, Activity, Checksum | 0 | 7 | 18 | 25 | common |
| tabular-model | TableGroup, Table, Column | 0 | 4 | 7 | 11 | common |
| catalogue-model | Resource, Catalog, Dataset, DatasetSeries, Distribution, DataService | 0 | 80 | 49 | 129 | supporting-entities, tabular-model, common |
| health-ri-core | — | 0 | 0 | 0 | 0 | catalogue-model, supporting-entities, tabular-model |
| **Total** | **19** | **29** | **91** | **74** | **165** | |

The neutral global slots have only slot_uri and annotations.property_curie. The 29 shared predicates account for 91 pair-specific usages; 74 single-use predicates are local attributes (103 distinct total). Shared fields never inherit another class's semantic or cardinality metadata. Common declares four custom types: rdf_literal, nonnegative_integer, xml_duration, hex_binary. Resource survives both standalone exports with class_uri dcat:Resource, title Resource and zero slots/attributes. Catalog and Identifier use canonical native names with original workbook sheet and shape filename in registry.

## 3. Full count and key verification

Measured from the authored profile/vocabulary and induced slots in the standalone exports. All 165 Reference labels, trimmed definitions, original identity and semantic/metadata columns were checked against the frozen inventory; the composer checks preservation on reload and isolation. Exact source text, including internal whitespace, is retained. The non-vocabulary links on 11 pairs are preserved as column-keyed JSON-text annotations (including hyperlink target/location/display/tooltip where present; the DataService theme default cell's link remains provenance only). Prefix documentation links remain in common. No raw technical annotation RDF emission is authorized.

| Requirement | Expected | Observed | Result |
| --- | ---: | ---: | --- |
| Reference and derived classes | 19 each | 19 each | PASS |
| Independent FDP classes | 7 | 7 | PASS |
| Resource properties | 0 | 0 in both | PASS |
| Reference and FDP class/property pairs | 165 each | 165 each | PASS |
| Distinct predicates | 103 | 103 (29 shared, 74 local) | PASS |
| Reference vs FDP workbook changed cells | 56 | 56 (4 cardinality/requirement + 52 range/node/DASH) | PASS |
| Atomic cardinality overrides | 2 | 2 | PASS |
| Class-to-IRI adaptations | 13 | 13 | PASS |
| dash:viewer / dash:editor | 165 each | 165 each | PASS |
| sh:node | 27 | 27 | PASS |
| sh:nodeKind present / explicit null | 139 / 26 | 139 / 26 (87 IRI, 51 Literal, 1 BlankNodeOrIRI) | PASS |
| sh:datatype | 20 | 20 | PASS |
| sh:uniqueLang | 17 | 17 | PASS |
| sh:pattern | 13 profile + 2 vocab | 13 + 2 = 15 | PASS |
| sh:defaultValue IRI | 3 | 3 | PASS |
| Vocabulary pairs | 49 | 49 | PASS |
| enforced_sh_in / enforced_uri_pattern / value_list_tsv / recommended_external | 2 / 2 / 2 / 43 | 2 / 2 / 2 / 43 | PASS |
| Instruction rows 2–38 | 37 | 37 exact, unique | PASS |
| TSV files with verified SHA-1 Git blob, SHA-256 and schema | 2 | 2 | PASS |
| Bundle / resource / schemas_to_publish | 7 / 5 / 7 | 7 / 5 / 7, exact packaging const | PASS |
| property_curie, source_sheet, source_row, source_cardinality, requirement_level, conceptual_range, conceptual_range_curie | 165 each | 165 each | PASS |
| Usage notes | 149 | 149 | PASS |
| Modelling history | 162 populated | 162 | PASS |
| Constraint provenance | 157 | 157 | PASS |
| CKAN mappings | 96 | 96 | PASS |
| SeMPyRO_* | 0 | 0 | PASS |
| R09 | D03/D09 stripped | Both trimmed; all 165 descriptions equal committed target | PASS |

Reference overrides exact: Catalog/dcat:dataset mandatory 1..n → recommended 0..n; Distribution/dct:title recommended 0..n → mandatory 1..n. Thirteen range adaptations match canonical pair keys and clear inlining in the derived model. R03 retains sh:node hrishapes:ActivityShape and sh:nodeKind sh:BlankNodeOrIRI for Dataset/prov:wasGeneratedBy; all 26 other nested entries have null nodeKind. R01 exactly nine Distribution/adms:status IRIs in committed order; R02 only Dataset/dct:accessRights has the ordered three IRIs, DataService remains URIEditor/open guidance. Both theme defaults are HEAL as IRI, not hasValue; third default http://data.europa.eu/eli/reg/2025/327/oj on Dataset/dcatap:applicableLegislation. No other default. Legacy regex lexical values unchanged.

| TSV under Formalisation(shacl)/Core/ValueLists | Data rows | Columns | Git blob SHA | SHA-256 |
| --- | ---: | --- | --- | --- |
| edam-has-topic.tsv | 9 | iri, label, source_vocabulary | 1131b0410a71fc98d140820ea9fdadb16cad9ec9 | b240b8b3845a726588c429cb2d625bca636b0e86627a303fa230d64e1a79079b |
| schema-measurement-technique.tsv | 27 | iri, label, source_vocabulary | dbce3c52bc3a2043e6573c1943a014bef1d6a6e4 | f7b82a1f2b83e2f0491d5723d24d9a52d8ef4c3cffab7fc3335cbcdf6c216c31 |

Excel-only clutter omitted intentionally (Info/User Guide drawings/JPEG; comments G15/D18; 65 instance-input cells and instructions; Dataset blank columns 25–52). No SeMPyRO proposal imported.

## 4. Execution evidence

All commands executed from repository root in the reused scratch environment. Full output (stdout and stderr captured together) is appended verbatim below. Final run used the final composer implementation. No pytest skips/failures. Existing baseline namespace warning is unchanged.

| Command (verbatim) | Exit | Result |
| --- | ---: | --- |
| `env PYTHONHASHSEED=0 ../step1b-hatch-env/bin/python scripts/linkml_migration/convert_v210_to_linkml.py --root . --output-dir ../step3a-scratch/seed0` | 0 | 7 SSOT files + lint config generated |
| `env PYTHONHASHSEED=321 ../step1b-hatch-env/bin/python scripts/linkml_migration/convert_v210_to_linkml.py --root . --output-dir ../step3a-scratch/seed321` | 0 | identical bytes to seed 0 and authored files |
| `../step1b-hatch-env/bin/python scripts/linkml_migration/compose_profile.py --root . --output-dir ../step3a-scratch/composed` | 0 | 19 / 165; 49 / 37; two TSVs and packaging verified |
| `../step1b-hatch-env/bin/linkml validate schema/health-ri-core.yaml` | 0 | No issues found |
| `../step1b-hatch-env/bin/linkml validate ../step3a-scratch/composed/consolidated-reference.yaml` | 0 | No issues found |
| `../step1b-hatch-env/bin/linkml validate ../step3a-scratch/composed/derived-fdp.yaml` | 0 | No issues found |
| `../step1b-hatch-env/bin/linkml lint --config .linkmllint.yaml --format json schema/health-ri-core.yaml` | 0 | [] |
| `../step1b-hatch-env/bin/linkml lint --config .linkmllint.yaml --format json ../step3a-scratch/composed/consolidated-reference.yaml` | 0 | [] |
| `../step1b-hatch-env/bin/linkml lint --config .linkmllint.yaml --format json ../step3a-scratch/composed/derived-fdp.yaml` | 0 | [] |
| `../step1b-hatch-env/bin/pytest -v poc/linkml/tests` | 0 | 117 passed, 0 failed, 0 skipped; 24.91 s |
| `../step1b-hatch-env/bin/pytest -v tests` | 0 | 98 passed, 0 failed, 0 skipped; 1 existing warning; 5.94 s |

Determinism: compared each of the 7 YAMLs and root lint config in both seed-generated trees and against repository files; 8/8 exact byte matches. Same fixed serialization and input order; slot names sorted where shared and all RDF list orders preserved. Scratch-only ad hoc guard checks confirmed R03 wrong kind, missing uniqueLang, duplicate instruction row ID, unknown bundle piece and modified copies of both TSVs are rejected (observations in Appendix B). These are implementation smoke checks, not Step 3B's independent audit suite.

## 5. Composer extension and Step 3B notes

Composer physical LOC: **320 → 425 (+105)**. Existing CLI argument names/defaults, return tuple and importable signatures unchanged.


- New verify_tsv checks in-root existence, bytes-based Git blob SHA-1, SHA-256, UTF-8 TSV header and exact data-row/column count. No network or Git executable needed at composition time.
- New validate_full_config gated by scope full after both structural JSON Schema checks: correct 19/165/7 class/pair/independent counts; empty Resource registry; exact cardinality and range override keys; technical field counts; R03 exception and null nodeKind on other nested shapes; mode counts; unique instruction IDs and pair mapping; TSV integrity; packaging references resolved against class/pair registry and schema const. Verify exact reference atomic cardinality prior to override, full Resource metadata and zero induced properties, and Reference FDP-resource target classes during semantic validation; repeat semantic checks on both reloaded exports. Existing isolation, override and round-trip behavior is unchanged in scope poc. Success prints full scope evidence.
- The one-way catalogue-model import of supporting-entities, tabular-model and common resolves all modeled ranges under root. LinkML emits the known import-time schema alias messages (https → http → https) on merge; exact published namespace verification before/after merging passes. All 3 validate and lint invocations succeed with no findings, so no import fallback or lint relaxation needed.
- Only compose_profile.py modified. The existing generator, PoC files, baseline shapes, workbooks, all existing tests/configurations and Phase 1/2 evidence unchanged. No SHACL output or release packaging emitted. Generator compatibility for 19 pieces and 7 bundles remains the Phase 4 gate.
- Step 3B should independently compare all induced Reference metadata, profile technical values, vocabulary sources/instruction hyperlinks and actual TSV contents, the source/derived cardinalities and range adaptations, the locked packaging contract, and full-scope negative tests. The generated inputs are complete, but this report is not an independent completeness audit.

## Appendix A — Verbatim command outputs

### convert-0 (exit 0)

```text
Converted 19 classes / 165 pairs / 103 distinct predicates; 29 shared / 74 local; 49 vocabulary entries / 37 instruction rows; 56 workbook cell differences
```

### convert-321 (exit 0)

```text
Converted 19 classes / 165 pairs / 103 distinct predicates; 29 shared / 74 local; 49 vocabulary entries / 37 instruction rows; 56 workbook cell differences
```

### compose (exit 0)

```text
schema namespace is already mapped to https://schema.org/ - Overriding with mapping to http://schema.org/
schema namespace is already mapped to http://schema.org/ - Overriding with mapping to https://schema.org/
schema namespace is already mapped to https://schema.org/ - Overriding with mapping to http://schema.org/
schema namespace is already mapped to http://schema.org/ - Overriding with mapping to https://schema.org/
Full scope: 49 vocabulary entries / 37 instruction rows / 2 TSV checksums verified / packaging verified
Validated 19 classes / 165 pairs; wrote ../step3a-scratch/composed/consolidated-reference.yaml and ../step3a-scratch/composed/derived-fdp.yaml
```

### validate-root (exit 0)

```text
No issues found
```

### validate-reference (exit 0)

```text
No issues found
```

### validate-fdp (exit 0)

```text
No issues found
```

### lint-root (exit 0)

```text
[]
```

### lint-reference (exit 0)

```text
[]
```

### lint-fdp (exit 0)

```text
[]
```

### pytest-poc (exit 0)

```text
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /workspace/scratch/6d5fd164a467/step1b-hatch-env/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/6d5fd164a467/metadata-step3a
configfile: pyproject.toml
plugins: platformdirs-4.15.1
collecting ... collected 117 items

poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[duplicate-profile-compose] PASSED [  0%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[duplicate-profile-generate] PASSED [  1%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[duplicate-vocabulary-compose] PASSED [  2%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[duplicate-vocabulary-generate] PASSED [  3%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-profile-class-compose] PASSED [  4%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-profile-class-generate] PASSED [  5%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-profile-property-compose] PASSED [  5%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-profile-property-generate] PASSED [  6%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-vocab-class-compose] PASSED [  7%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-vocab-class-generate] PASSED [  8%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-vocab-property-compose] PASSED [  9%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[unknown-vocab-property-generate] PASSED [ 10%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[missing-pair-compose] PASSED [ 11%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[missing-pair-generate] PASSED [ 11%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[required-zero-min-compose] PASSED [ 12%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[required-zero-min-generate] PASSED [ 13%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[required-and-recommended-compose] PASSED [ 14%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[required-and-recommended-generate] PASSED [ 15%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[schema-prefix-drift-compose] PASSED [ 16%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[schema-prefix-drift-generate] PASSED [ 17%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[dct-prefix-drift-compose] PASSED [ 17%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[dct-prefix-drift-generate] PASSED [ 18%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[duplicate-pattern-compose] PASSED [ 19%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[duplicate-pattern-generate] PASSED [ 20%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[enum-editor-mismatch-compose] PASSED [ 21%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[enum-editor-mismatch-generate] PASSED [ 22%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[missing-default-compose] PASSED [ 23%]
poc/linkml/tests/test_fail_fast.py::test_invalid_config_no_output[missing-default-generate] PASSED [ 23%]
poc/linkml/tests/test_fail_fast.py::test_strip_ignored_list_safety[disjoint] PASSED [ 24%]
poc/linkml/tests/test_fail_fast.py::test_strip_ignored_list_safety[shared-tail] PASSED [ 25%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[catalog-minimal-no-dataset] PASSED [ 26%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[catalog-full] PASSED [ 27%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-minimal] PASSED [ 28%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-full] PASSED [ 29%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-minimal] PASSED [ 29%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-full] PASSED [ 30%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[kind-minimal] PASSED [ 31%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[kind-full] PASSED   [ 32%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-no-title] PASSED [ 33%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-no-title] PASSED [ 34%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-title-plain] PASSED [ 35%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-title-tagged] PASSED [ 35%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-title-distinct-languages] PASSED [ 36%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-title-duplicate-language] PASSED [ 37%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-title-plain] PASSED [ 38%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-title-tagged] PASSED [ 39%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-title-distinct-languages] PASSED [ 40%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-title-duplicate-language] PASSED [ 41%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[version-external-iri] PASSED [ 41%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[version-literal] PASSED [ 42%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[contact-blank-node] PASSED [ 43%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[contact-iri] PASSED [ 44%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[contact-missing-email] PASSED [ 45%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[contact-lang-name] PASSED [ 46%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[contact-integer-name] PASSED [ 47%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[access-public] PASSED [ 47%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[access-restricted] PASSED [ 48%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[access-non_public] PASSED [ 49%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[access-unlisted] PASSED [ 50%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[access-literal] PASSED [ 51%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-completed] PASSED [ 52%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-develop] PASSED [ 52%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-withdrawn] PASSED [ 53%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-planned] PASSED [ 54%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-archive] PASSED [ 55%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-ongoing] PASSED [ 56%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-required] PASSED [ 57%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-op_datpro] PASSED [ 58%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-deprecated] PASSED [ 58%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[status-unlisted] PASSED [ 59%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[condition-snomed] PASSED [ 60%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[condition-icd10] PASSED [ 61%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[condition-icd11] PASSED [ 62%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[condition-icd11-release] PASSED [ 63%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[condition-orpha] PASSED [ 64%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[condition-unmatched] PASSED [ 64%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[modified-utc] PASSED [ 65%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[modified-fractional] PASSED [ 66%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[modified-positive-offset] PASSED [ 67%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[modified-negative-offset] PASSED [ 68%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[modified-no-timezone] PASSED [ 69%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[modified-date-only] PASSED [ 70%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[email-standard] PASSED [ 70%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[email-no-dot] PASSED [ 71%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[email-no-mailto] PASSED [ 72%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[theme-other-iri] PASSED [ 73%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[theme-missing] PASSED [ 74%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[catalog-unknown-predicate] PASSED [ 75%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[dataset-unknown-predicate] PASSED [ 76%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[distribution-unknown-predicate] PASSED [ 76%]
poc/linkml/tests/test_poc_behavior.py::test_behavior[kind-unknown-predicate] PASSED [ 77%]
poc/linkml/tests/test_poc_behavior.py::test_pattern_lexical_escaping PASSED [ 78%]
poc/linkml/tests/test_poc_structure.py::test_regeneration_byte_identical PASSED [ 79%]
poc/linkml/tests/test_poc_structure.py::test_schema_cli[validate-root] PASSED [ 80%]
poc/linkml/tests/test_poc_structure.py::test_schema_cli[validate-reference] PASSED [ 81%]
poc/linkml/tests/test_poc_structure.py::test_schema_cli[validate-fdp] PASSED [ 82%]
poc/linkml/tests/test_poc_structure.py::test_schema_cli[lint-root] PASSED [ 82%]
poc/linkml/tests/test_poc_structure.py::test_schema_cli[lint-reference] PASSED [ 83%]
poc/linkml/tests/test_poc_structure.py::test_schema_cli[lint-fdp] PASSED [ 84%]
poc/linkml/tests/test_poc_structure.py::test_published_prefixes[reference] PASSED [ 85%]
poc/linkml/tests/test_poc_structure.py::test_published_prefixes[fdp] PASSED [ 86%]
poc/linkml/tests/test_poc_structure.py::test_cardinality_and_range_isolation PASSED [ 87%]
poc/linkml/tests/test_poc_structure.py::test_all_reference_metadata[Catalog] PASSED [ 88%]
poc/linkml/tests/test_poc_structure.py::test_all_reference_metadata[Dataset] PASSED [ 88%]
poc/linkml/tests/test_poc_structure.py::test_all_reference_metadata[Distribution] PASSED [ 89%]
poc/linkml/tests/test_poc_structure.py::test_all_reference_metadata[Kind] PASSED [ 90%]
poc/linkml/tests/test_poc_structure.py::test_frozen_isomorphism[Catalog] PASSED [ 91%]
poc/linkml/tests/test_poc_structure.py::test_frozen_isomorphism[Dataset] PASSED [ 92%]
poc/linkml/tests/test_poc_structure.py::test_frozen_isomorphism[Distribution] PASSED [ 93%]
poc/linkml/tests/test_poc_structure.py::test_frozen_isomorphism[Kind] PASSED [ 94%]
poc/linkml/tests/test_poc_structure.py::test_meta_shacl[Catalog] PASSED  [ 94%]
poc/linkml/tests/test_poc_structure.py::test_meta_shacl[Dataset] PASSED  [ 95%]
poc/linkml/tests/test_poc_structure.py::test_meta_shacl[Distribution] PASSED [ 96%]
poc/linkml/tests/test_poc_structure.py::test_meta_shacl[Kind] PASSED     [ 97%]
poc/linkml/tests/test_poc_structure.py::test_meta_shacl[union] PASSED    [ 98%]
poc/linkml/tests/test_poc_structure.py::test_predicate_allowlist_and_rdf_types PASSED [ 99%]
poc/linkml/tests/test_r02_scoping.py::test_r02_class_scoping PASSED      [100%]

============================= 117 passed in 24.91s =============================
```

### pytest-baseline (exit 0)

```text
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /workspace/scratch/6d5fd164a467/step1b-hatch-env/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/6d5fd164a467/metadata-step3a
configfile: pyproject.toml
plugins: platformdirs-4.15.1
collecting ... collected 98 items

tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[individual-shapes-no-activity] PASSED [  1%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[individual-shapes-inline-activity] PASSED [  2%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[individual-shapes-named-activity] PASSED [  3%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[individual-shapes-external-iri] PASSED [  4%]
tests/test_dataset_activity.py::test_dataset_rejects_literal_generation_activity[individual-shapes] PASSED [  5%]
tests/test_dataset_activity.py::test_dataset_rejects_invalid_generation_activity_type[individual-shapes] PASSED [  6%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[fdp-dataset-bundle-no-activity] PASSED [  7%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[fdp-dataset-bundle-inline-activity] PASSED [  8%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[fdp-dataset-bundle-named-activity] PASSED [  9%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[fdp-dataset-bundle-external-iri] PASSED [ 10%]
tests/test_dataset_activity.py::test_dataset_rejects_literal_generation_activity[fdp-dataset-bundle] PASSED [ 11%]
tests/test_dataset_activity.py::test_dataset_rejects_invalid_generation_activity_type[fdp-dataset-bundle] PASSED [ 12%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[combined-validation-no-activity] PASSED [ 13%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[combined-validation-inline-activity] PASSED [ 14%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[combined-validation-named-activity] PASSED [ 15%]
tests/test_dataset_activity.py::test_dataset_conforms_with_optional_generation_activity[combined-validation-external-iri] PASSED [ 16%]
tests/test_dataset_activity.py::test_dataset_rejects_literal_generation_activity[combined-validation] PASSED [ 17%]
tests/test_dataset_activity.py::test_dataset_rejects_invalid_generation_activity_type[combined-validation] PASSED [ 18%]
tests/test_shacl.py::test_fdp_bundle_accepts_known_good[dataset] PASSED  [ 19%]
tests/test_shacl.py::test_fdp_bundle_accepts_known_good[distribution] PASSED [ 20%]
tests/test_shacl.py::test_fdp_bundle_accepts_known_good[data-service] PASSED [ 21%]
tests/test_shacl.py::test_fdp_catalog_accepts_optional_dataset[empty-catalog] PASSED [ 22%]
tests/test_shacl.py::test_fdp_catalog_accepts_optional_dataset[linked-dataset] PASSED [ 23%]
tests/test_shacl.py::test_fdp_distribution_accepts_sparse_record PASSED  [ 24%]
tests/test_shacl.py::test_combined_shapes_accept_known_good PASSED       [ 25%]
tests/test_shacl.py::test_combined_shapes_report_known_bad PASSED        [ 26%]
tests/test_shacl.py::test_dataset_accepts_omitted_modification_date PASSED [ 27%]
tests/test_shacl.py::test_dataset_rejects_missing_required_property[publisher] PASSED [ 28%]
tests/test_shacl.py::test_dataset_rejects_missing_required_property[description] PASSED [ 29%]
tests/test_shacl.py::test_dataset_accepts_nested_metadata PASSED         [ 30%]
tests/test_shacl.py::test_dataset_rejects_invalid_nested_metadata[publisher-missing-name] PASSED [ 31%]
tests/test_shacl.py::test_dataset_rejects_invalid_nested_metadata[contact-point-missing-email] PASSED [ 32%]
tests/test_shacl.py::test_dataset_rejects_invalid_nested_metadata[contact-point-language-tagged-name] PASSED [ 33%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[utc-issued] PASSED [ 34%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[utc-modified] PASSED [ 35%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[utc-fractional-seconds-issued] PASSED [ 36%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[utc-fractional-seconds-modified] PASSED [ 37%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[utc-fractional-seconds-example-issued] PASSED [ 38%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[utc-fractional-seconds-example-modified] PASSED [ 39%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[positive-offset-issued] PASSED [ 40%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[positive-offset-modified] PASSED [ 41%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[negative-offset-issued] PASSED [ 42%]
tests/test_shacl.py::test_dataset_accepts_valid_timestamp[negative-offset-modified] PASSED [ 43%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[date-only-issued] PASSED [ 44%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[date-only-modified] PASSED [ 45%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[compact-date-issued] PASSED [ 46%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[compact-date-modified] PASSED [ 47%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[space-separator-issued] PASSED [ 48%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[space-separator-modified] PASSED [ 50%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[compact-datetime-issued] PASSED [ 51%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[compact-datetime-modified] PASSED [ 52%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[space-and-compact-offset-issued] PASSED [ 53%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[space-and-compact-offset-modified] PASSED [ 54%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[fractional-hour-issued] PASSED [ 55%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[fractional-hour-modified] PASSED [ 56%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[missing-timezone-issued] PASSED [ 57%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[missing-timezone-modified] PASSED [ 58%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[missing-seconds-issued] PASSED [ 59%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[missing-seconds-modified] PASSED [ 60%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[wrong-datatype-issued] PASSED [ 61%]
tests/test_shacl.py::test_dataset_rejects_invalid_timestamp[wrong-datatype-modified] PASSED [ 62%]
tests/test_shape_composition.py::test_combined_shape_matches_all_pieces PASSED [ 63%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[Resource] PASSED [ 64%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[Dataset] PASSED [ 65%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[Catalog] PASSED [ 66%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[Distribution] PASSED [ 67%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[DatasetSeries] PASSED [ 68%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[DataService] PASSED [ 69%]
tests/test_shape_composition.py::test_fdp_bundle_matches_configured_pieces[TableGroup] PASSED [ 70%]
tests/test_shape_integrity.py::test_shape_files_discovered PASSED        [ 71%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/Catalog.ttl] PASSED [ 72%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/DataService.ttl] PASSED [ 73%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/Dataset.ttl] PASSED [ 74%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/DatasetSeries.ttl] PASSED [ 75%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/Distribution.ttl] PASSED [ 76%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/Resource.ttl] PASSED [ 77%]
tests/test_shape_integrity.py::test_shape_integrity[Core/FairDataPointShape/TableGroup.ttl] PASSED [ 78%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-activity.ttl] PASSED [ 79%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-adms_identifier.ttl] PASSED [ 80%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-agent.ttl] PASSED [ 81%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-attribution.ttl] PASSED [ 82%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-catalogue.ttl] PASSED [ 83%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-checksum.ttl] PASSED [ 84%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-column.ttl] PASSED [ 85%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-dataservice.ttl] PASSED [ 86%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-dataset.ttl] PASSED [ 87%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-datasetseries.ttl] PASSED [ 88%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-distribution.ttl] PASSED [ 89%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-kind.ttl] PASSED [ 90%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-periodoftime.ttl] PASSED [ 91%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-provenancestatement.ttl] PASSED [ 92%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-qualitycertificate.ttl] PASSED [ 93%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-relationship.ttl] PASSED [ 94%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-resource.ttl] PASSED [ 95%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-table.ttl] PASSED [ 96%]
tests/test_shape_integrity.py::test_shape_integrity[Core/PiecesShape/hrishapes-tablegroup.ttl] PASSED [ 97%]
tests/test_shape_integrity.py::test_shape_integrity[Core/ValidationShape/HRI-Datamodel-shapes.ttl] PASSED [ 98%]
tests/test_shape_integrity.py::test_shape_integrity[Modules(Leaves_Petals)/Imaging Module/ImagingRules.shape.ttl] PASSED [100%]

=============================== warnings summary ===============================
../step1b-hatch-env/lib/python3.12/site-packages/_pytest/compat.py:249
  /workspace/scratch/6d5fd164a467/step1b-hatch-env/lib/python3.12/site-packages/_pytest/compat.py:249: UserWarning: Code: _mock_name is not defined in namespace DCAT
    return getattr(object, name, default)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================== 98 passed, 1 warning in 5.94s =========================
```

## Appendix B — Count and guard smoke-check output

```text
All 165 induced Reference slots: exact titles, trimmed definitions, source identity, 8 source columns and conceptual_range_curie; annotations preserved on derived FDP.
classes: 19 19 pairs: 165 165
Resource: [('dcat:Resource', 'Resource', 0), ('dcat:Resource', 'Resource', 0)]
distinct predicates: 103
metadata counts: {'property_curie': 165, 'source_sheet': 165, 'source_row': 165, 'source_cardinality': 165, 'requirement_level': 165, 'conceptual_range': 165, 'conceptual_range_curie': 165, 'usage_note': 149, 'modelling_history': 162, 'constraint_source': 157, 'ckan_field': 96, 'source_links': 11}
SeMPyRO counts: [0, 0]
cardinality changes: [('Catalog', 'dcat:dataset'), ('Distribution', 'dct:title')]
range changes: 13
profile field counts: {'dash:viewer': 165, 'dash:editor': 165, 'sh:node': 27, 'sh:nodeKind': 139, 'sh:datatype': 20, 'sh:uniqueLang': 17, 'sh:pattern': 13, 'sh:defaultValue': 3}
nodeKind: {'sh:IRI': 87, 'sh:Literal': 51, None: 26, 'sh:BlankNodeOrIRI': 1}
vocab modes: {'enforced_sh_in': 2, 'enforced_uri_pattern': 2, 'recommended_external': 43, 'value_list_tsv': 2}
instruction rows: 37
Workbook differences: 56
packaging: {'bundles': 7, 'resources': 5, 'schemas_to_publish': 7}
```

```text
R03 wrong kind: rejected (R03 realization mismatch)
missing uniqueLang: rejected (Full baseline requires 17 sh:uniqueLang entries)
duplicate instruction row: rejected (Full baseline requires instruction rows 2–38 exactly once)
unknown bundle piece: rejected (Dataset: unknown bundle piece)
('Dataset', 'edam:has_topic'): verified 9 rows; 1131b0410a71fc98d140820ea9fdadb16cad9ec9 / b240b8b3845a726588c429cb2d625bca636b0e86627a303fa230d64e1a79079b
('Dataset', 'edam:has_topic'): altered copy rejected (/tmp/tmpsll2s9nm/Formalisation(shacl)/Core/ValueLists/edam-has-topic.tsv: Git blob SHA mismatch)
('Dataset', 'schema:measurementTechnique'): verified 27 rows; dbce3c52bc3a2043e6573c1943a014bef1d6a6e4 / f7b82a1f2b83e2f0491d5723d24d9a52d8ef4c3cffab7fc3335cbcdf6c216c31
('Dataset', 'schema:measurementTechnique'): altered copy rejected (/tmp/tmp27_k7cn7/Formalisation(shacl)/Core/ValueLists/schema-measurement-technique.tsv: Git blob SHA mismatch)
```
