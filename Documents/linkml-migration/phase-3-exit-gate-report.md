# Phase 3 exit gate — full Health-RI v2.1.0 LinkML model

**Scope:** Track 1, Step 3B. Frozen upstream development anchor `a0643906a3f6f234d0fad6f39b44069b6edce91c`; Step 3A input commit `dc9e4dfc8893bf50481d58e1f2cca2a62c7b05f6` on `pedropaulofb/health-ri-metadata:linkml/phase-3-full-model`. The branch head was verified before authoring; the local checkout's tree matched the remote commit tree `ddfe20dd5d4779bfd258cbc83f2c7297f5696056`.

**Verdict:** PASS / READY FOR PHASE 4, subject to the Phase 4 equivalence and integration exit gate. Phase 3 does not establish full generated SHACL isomorphism or FDP deployment equivalence.

## 1. Exit-gate matrix

Migration Plan, [Phase 3: Full v2.1.0 Model Conversion](https://docs.google.com/document/d/1FbQ1EB6R9R7Kw4EQ_Kl5a_jj180nVAvVYirX7-bf01Q/edit), evaluated against the actual seven files introduced in [Step 3A](https://github.com/pedropaulofb/health-ri-metadata/commit/dc9e4dfc8893bf50481d58e1f2cca2a62c7b05f6), and this step's independent verification.

| Requirement | Evidence | Verdict |
|---|---|---|
| Five modular Reference schemas, 19 classes and 165 pairs | `schema/{health-ri-core,common,catalogue-model,supporting-entities,tabular-model}.yaml`; audit categories 1–3 | PASS |
| FDP profile: two cardinality overrides, 13 class-to-IRI realizations, every technical constraint and 165 DASH pairs | `profiles/fdp.yaml`; audit category 4, raw FDP workbook and RDF comparisons | PASS |
| Seven independent classes, five resources, exact bundle membership and publication interface | `profiles/fdp.yaml`; audit categories 2 and 6 | PASS |
| Vocabulary governance, finite sets, TSV version pins, and recommendation vs. enforcement | `vocabularies/vocabularies.yaml`; audit categories 4–5 | PASS |
| Preserve semantic and non-constraint metadata/authoring guidance | Audit categories 3 and 5, exact raw metadata including 149 usage notes, 162 history, 157 provenance, 96 CKAN mappings, 11 non-vocabulary link records; 37 instruction rows | PASS |
| SeMPyRO remains deferred, Excel-only clutter omitted | Audit category 7; no unapproved SeMPyRO fields | PASS |
| LinkML validation and lint on modular root and both resolved exports | Six automated CLI checks | PASS |
| Automated completeness audit and report | `scripts/linkml_migration/audit_completeness.py`, this report; no converter or Phase 1 generated inventory JSON oracle | PASS |
| 100% of 19 classes, 165 pairs, constraints and preserved metadata pass | All seven audit categories; no discrepancies; regeneration and full-model instance tests | PASS |

## 2. Independent audit

The auditor parses the actual Reference and FDP workbooks using openpyxl, all 19 frozen PiecesShape Turtle graphs using RDFLib, the instructions workbook, raw Properties.yaml and raw TSV bytes. It composes into a scratch directory by calling the existing composer as a black box, then independently compares the resulting SchemaView definitions and the raw committed YAML. It neither imports the converter nor reads either Phase 1 inventory/audit JSON. Explicit locked policy exceptions (R01, R02, R03, R09 and eight open-guidance NA pairs) are identified independently rather than treating an Excel NA as a closed vocabulary.

| Category | Observed scope and result | Discrepancies |
|---|---|---:|
| Prefixes and architecture | 5 modules, 25 published prefixes + linkml; 23 prefix links; 29 neutral global slots used 91 times; 74 local predicates = 103 distinct; 4 custom types; acyclic import DAG | 0 |
| Class registry | 19 raw class rows, 19 frozen NodeShapes, 7 independent classes; Resource has zero properties in both exports | 0 |
| Reference | All 165 pairs: labels/definitions/IRIs/ranges/cardinalities/annotations; 2 approved outer-whitespace normalizations; 149 usage notes, 162 modelling history, 157 provenance, 96 CKAN mappings, 11 source-link-bearing pairs | 0 |
| FDP realization | 56 changed workbook cells across 14 pairs: 2 cardinality/requirement overrides and 13 range/node/DASH overrides, one overlapping pair; 151 unchanged pairs. 165 viewers and editors, 27 sh:node, 139 node kinds (87 IRI, 51 Literal, 1 BlankNodeOrIRI), 26 null, 20 datatypes, 17 uniqueLang, 15 patterns (13 profile + 2 vocab), 3 IRI defaults, 2 ordered sh:in lists (3 and 9 values); no enum leakage to DataService | 0 |
| Vocabularies | 49 entries (2 enforced sh:in, 2 URI pattern, 2 TSV, 43 recommended); 60 source records, 37 rows 2–38 with hyperlinks, both TSVs 9 + 27 rows, Git and SHA-256 digests and exact schema verified | 0 |
| Packaging | 9 Properties.yaml keys with all values, 7 ordered bundle piece lists, parent/child hierarchy, 5 workbook-derived resources including expanded relation IRIs, 7 published schemas | 0 |
| Omission | 69 instance-input headers, 65 populated instance-input cells, 29 distinctive drawing paragraphs checked, 2 excluded review comments, 28 trailing blank Dataset columns, zero SeMPyRO annotations | 0 |
| **Total** | **7 categories** | **0** |

The composition comparison excludes only the expected class-local materialization bookkeeping and the actual 2 cardinality and 13 range overrides; it compares all other induced-slot fields. Exact materialized `domain_of` is checked in serialized YAML (SchemaView recomputes apparent ownership for identically named attributes). Omission checks distinguish the generic word “Value” and legitimate source examples from spreadsheet-only instructions and values. The audit never emits SHACL, FDP bundles, or Properties.yaml.

### Frozen TSV identity

| File (under `Formalisation(shacl)/Core/ValueLists/`) | Data rows | Git blob SHA | SHA-256 |
|---|---:|---|---|
| edam-has-topic.tsv | 9 | `1131b0410a71fc98d140820ea9fdadb16cad9ec9` | `b240b8b3845a726588c429cb2d625bca636b0e86627a303fa230d64e1a79079b` |
| schema-measurement-technique.tsv | 27 | `dbce3c52bc3a2043e6573c1943a014bef1d6a6e4` | `f7b82a1f2b83e2f0491d5723d24d9a52d8ef4c3cffab7fc3335cbcdf6c216c31` |

Both TSVs use the exact header `iri`, `label`, `source_vocabulary`.

## 3. Automated test execution

Qualified isolated Python 3.12.16 environment; LinkML and linkml-runtime 1.12.1, RDFLib 7.6.0, pySHACL 0.40.2, pytest 9.2.0. All runs are from the repository root with the qualified virtual environment outside the Git working tree.

### Full-scope negative controls

All mutations are on disposable copies; each error is asserted and the output directory contains zero files. For TSV structural controls, the test-only JSON Schema's digest constants are updated alongside the temporary registry so the frozen checksum contract cannot mask the independent header/row guard; the frozen production schema is untouched.

| Mutation | Guard tested |
|---|---|
| R03 nodeKind null | Required full-scope nodeKind count |
| R03 nodeKind IRI | R03 specific constraint |
| Any other nested nodeKind non-null | Required count |
| Swap R03 and other nested nodeKind; count unchanged | R03 specific constraint |
| Set other nested nodeKind, erase unrelated IRI nodeKind; count unchanged | Only R03 may combine node and nodeKind |
| DataService access-rights enum + EnumSelectEditor | Locked vocabulary scope or mode counts |
| EDAM and measurement TSV: one-byte corruption | Git blob SHA mismatch (two tests) |
| Both TSVs: altered byte, recomputed Git hash only | SHA-256 mismatch (two tests) |
| Both TSVs: modified header, both hashes updated | TSV header mismatch (two tests) |
| Both TSVs: removed data row, both hashes updated | TSV row/column mismatch (two tests) |
| Missing instruction row; duplicated instruction row | Exact coverage of rows 2–38 |
| Remove uniqueLang; remove default | Frozen field count |
| Unknown piece in bundle; omit Resource | Packaging/registry or frozen schema contract |

### Full-model LinkML instance validation

| Test case | Reference | Derived FDP |
|---|---|---|
| Catalog with all other mandatory fields, no dcat_dataset | FAIL (expected missing dcat_dataset) | PASS |
| Distribution with access URL and licence, no dct_title | PASS | FAIL (expected missing dct_title) |
| TableGroup → Table → Column (nested instances, required fields) | PASS | Not requested |
| Dataset with mandatory fields and nested Activity via prov_was_generated_by | PASS | Not requested |

Both expected failures use the LinkML CLI and assert the corresponding missing field. Activity is expressed as a multivalued nested list, consistent with Reference cardinality.

## 4. Phase 4 readiness

- [ ] Run the existing Health-RI SHACL adapter at full scope on all 19 classes, including empty Resource and R03's Activity shape with BlankNodeOrIRI. Maintain exact R01/R02 vocabulary scoping and R09 normalization.
- [ ] Build all 19 PiecesShape, seven FDP bundles, one combined validation graph, and Properties.yaml from the composed model and packaging profile, preserving the frozen ordered interface.
- [ ] Verify strict header-normalized graph isomorphism across all 27 shape artifacts; run full pySHACL behavioral regression including legacy regex behavior, RDF list order and the full nodeKind reconciliation. Document and obtain sign-off on any intentional difference.
- [ ] Produce consolidated Reference and derived FDP distribution LinkML schemas plus a release manifest with exact source revisions, tool versions and checksums.
- [ ] Verify disposable FDP schema import, resource hierarchy, DASH widgets, and controlled vocabularies; test img2catalog and metadata-shacl-validation configurations without modifying production deployments.
- [ ] Obtain Phase 4 exit-gate approval: zero unexplained or unapproved differences across graphs, SHACL behavior, FDP deployment, and artifact paths/interfaces. Until cutover, keep the frozen Excel authority; no dual editable source.

No pre-existing files, including the seven SSOT YAMLs, converter, composer, generator or baseline artifacts, were changed by Step 3B. No genuine implementation defect was identified; no fix to an existing file was needed. No Phase 4 SHACL artifact was generated or committed.

## 5. Verbatim command results

| Command | Exit | Result |
|---|---:|---|
| `../step1b-hatch-env/bin/python scripts/linkml_migration/audit_completeness.py --root .` | 0 | 0 discrepancies, seven categories |
| `../step1b-hatch-env/bin/pytest -v scripts/linkml_migration/tests` | 0 | 34 passed, 0 failed, 0 skipped |
| `../step1b-hatch-env/bin/pytest -v poc/linkml/tests` | 0 | 117 passed, 0 failed, 0 skipped |
| `../step1b-hatch-env/bin/pytest -v tests` | 0 | 98 passed, 0 failed, 0 skipped; 1 existing warning |

Phase 3: 1 independent audit, 6 schema CLI checks (3 validate / 3 lint), 1 regeneration test (seeds 0 and 321), 20 fail-fast negative cases, 6 instance cases; total 34. All 249 pytest tests passed across the three suites.

### audit

```text
$ ../step1b-hatch-env/bin/python scripts/linkml_migration/audit_completeness.py --root .
{
  "categories": {
    "prefixes_architecture": {
      "counts": {
        "modules": 5,
        "published_prefixes": 25,
        "prefix_links": 23,
        "neutral_slots": 29,
        "distinct_predicates": 103,
        "local_predicates": 74,
        "custom_types": 4,
        "shared_uses": 91
      },
      "discrepancies": []
    },
    "class_registry": {
      "counts": {
        "classes": 19,
        "frozen_pieces": 19,
        "independent_classes": 7,
        "resource_properties": 0
      },
      "discrepancies": []
    },
    "reference_pairs": {
      "counts": {
        "pairs": 165,
        "whitespace_normalizations": 2,
        "property_curie": 165,
        "source_sheet": 165,
        "source_row": 165,
        "source_cardinality": 165,
        "requirement_level": 165,
        "conceptual_range": 165,
        "conceptual_range_curie": 165,
        "usage_note": 149,
        "modelling_history": 162,
        "constraint_source": 157,
        "ckan_field": 96,
        "source_links": 11
      },
      "discrepancies": []
    },
    "fdp_realization": {
      "counts": {
        "changed_cells": 56,
        "changed_pairs": 14,
        "cardinality_overrides": 2,
        "range_overrides": 13,
        "unchanged_pairs": 151,
        "nodekind_iri": 87,
        "nodekind_literal": 51,
        "nodekind_blank_node_or_iri": 1,
        "nodekind_null": 26,
        "dash:viewer": 165,
        "dash:editor": 165,
        "sh:nodeKind": 139,
        "sh:in": 2,
        "vocabulary_patterns": 2,
        "sh:pattern": 15,
        "sh:defaultValue": 3,
        "sh:node": 27,
        "sh:uniqueLang": 17,
        "sh:datatype": 20,
        "profile_patterns": 13
      },
      "discrepancies": []
    },
    "vocabularies": {
      "counts": {
        "entries": 49,
        "instructions": 37,
        "source_records": 60,
        "tsv_files": 2,
        "tsv_data_rows": 36,
        "recommended_external": 43,
        "enforced_sh_in": 2,
        "value_list_tsv": 2,
        "enforced_uri_pattern": 2
      },
      "discrepancies": []
    },
    "packaging": {
      "counts": {
        "properties_yaml_fields": 9,
        "bundles": 7,
        "resources": 5,
        "schemas_to_publish": 7
      },
      "discrepancies": []
    },
    "intentional_omissions": {
      "counts": {
        "omitted_instance_headers": 69,
        "omitted_instance_cells": 65,
        "checked_drawing_paragraphs": 29,
        "omitted_comments": 2,
        "dataset_blank_columns": 28,
        "sempyro_annotations": 0
      },
      "discrepancies": []
    }
  },
  "discrepancies": 0
}
```

### phase3

```text
$ ../step1b-hatch-env/bin/pytest -v scripts/linkml_migration/tests
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /workspace/scratch/6d5fd164a467/step1b-hatch-env/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/6d5fd164a467/metadata-step3a
configfile: pyproject.toml
plugins: platformdirs-4.15.1
collecting ... collected 34 items

scripts/linkml_migration/tests/test_phase3_completeness.py::test_independent_completeness PASSED [  2%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_schema_cli[validate-health-ri-core.yaml] PASSED [  5%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_schema_cli[validate-consolidated-reference.yaml] PASSED [  8%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_schema_cli[validate-derived-fdp.yaml] PASSED [ 11%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_schema_cli[lint-health-ri-core.yaml] PASSED [ 14%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_schema_cli[lint-consolidated-reference.yaml] PASSED [ 17%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_schema_cli[lint-derived-fdp.yaml] PASSED [ 20%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_regeneration_determinism PASSED [ 23%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[r03-null] PASSED [ 26%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[r03-iri] PASSED [ 29%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[nested-kind] PASSED [ 32%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[nested-kind-swap] PASSED [ 35%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[nested-kind-count-preserved] PASSED [ 38%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[r02] PASSED [ 41%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[instruction-drop] PASSED [ 44%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[instruction-duplicate] PASSED [ 47%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[unique-lang] PASSED [ 50%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[default-value] PASSED [ 52%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[bundle-piece] PASSED [ 55%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[resource-omitted] PASSED [ 58%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-0-byte] PASSED [ 61%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-0-sha256] PASSED [ 64%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-0-header] PASSED [ 67%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-0-rows] PASSED [ 70%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-1-byte] PASSED [ 73%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-1-sha256] PASSED [ 76%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-1-header] PASSED [ 79%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_scope_rejects_without_output[tsv-1-rows] PASSED [ 82%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_model_instances[catalog-reference] PASSED [ 85%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_model_instances[catalog-fdp] PASSED [ 88%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_model_instances[distribution-reference] PASSED [ 91%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_model_instances[distribution-fdp] PASSED [ 94%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_model_instances[tablegroup-reference] PASSED [ 97%]
scripts/linkml_migration/tests/test_phase3_completeness.py::test_full_model_instances[dataset-activity-reference] PASSED [100%]

============================= 34 passed in 42.18s ==============================
```

### poc

```text
$ ../step1b-hatch-env/bin/pytest -v poc/linkml/tests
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

============================= 117 passed in 26.86s =============================
```

### baseline

```text
$ ../step1b-hatch-env/bin/pytest -v tests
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
======================== 98 passed, 1 warning in 6.77s =========================
```
