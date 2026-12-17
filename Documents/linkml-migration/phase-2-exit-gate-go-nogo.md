# Phase 2 exit gate and Go/No-Go assessment

**GO — proceed to Phase 3 (full 19-class / 165-pair conversion) with official LinkML gen-shacl plus the bounded Health-RI adapter.** Phase 2's complete selected-scope verification passed: 117/117 PoC tests, 98/98 unmodified baseline tests; no failed or skipped tests. All 61 RDF cases have identical generated-vs-frozen outcomes and exact violation-component/path sets. All four selected pieces are strictly RDF-isomorphic after baseline header/selection normalization (149/149 shared triples, 0 missing and 0 extra). This is a PoC acceptance decision, not a Phase 4 full-release equivalence or FDP deployment sign-off.

Repository: `pedropaulofb/health-ri-metadata`; dedicated branch `linkml/phase-2-poc`. Step 2A base [e20d69c9cb5ecfd63147ce9c0d2f1056c7bdd490](https://github.com/pedropaulofb/health-ri-metadata/commit/e20d69c9cb5ecfd63147ce9c0d2f1056c7bdd490), tree c14ad319dce0f6e655fb0826a1d275576fb53eb8. Equivalence anchor: upstream develop a0643906a3f6f234d0fad6f39b44069b6edce91c, not the v2.1.0 tag. Phase 1 baseline 6f942180ba8bdf317780226d8327781059bf7115 and fork develop e8818d4f09fbc6e46d8c24e3750fe78a9ac365ba remain protected. All pre-existing files unchanged, including both Step 2A Python scripts and committed generated shapes.

## 1. Phase 2 exit-gate verification

Source: [Health-RI Metadata LinkML SSOT Migration Plan](https://docs.google.com/document/d/1FbQ1EB6R9R7Kw4EQ_Kl5a_jj180nVAvVYirX7-bf01Q/edit), Track 1 Phase 2 and §5 Core Verification and Regression Matrix. This table maps all five plan deliverables and the two exit conditions (all edge cases pass; adapter bounded and maintainable), plus the plan's four key tasks. The plan's dct:theme spelling is resolved to the frozen dcat:theme by the Phase 1 mapping decision; no model change.

| Plan deliverable / criterion | Evidence at Step 2A / Step 2B | Verdict |
| --- | --- | --- |
| Working modular four-class LinkML PoC | Step 2A `poc/linkml/schema/{common,supporting-entities,catalogue-model,health-ri-core}.yaml`, profile, registry, lint config, and six generated files; A regeneration, validate/lint, metadata and cardinality/range tests | PASS |
| Validated SchemaView profile merger | Step 2A `scripts/linkml_migration/compose_profile.py` 320 LOC; A exact pair and metadata preservation; D unknown/missing key, conflict, prefix, vocabulary and duplicate-key tests for both composer and generator | PASS |
| Prototype SHACL adapter | Step 2A `scripts/linkml_migration/generate_shacl.py` 289 LOC; A all four pieces and union strict comparison, RDF term and allowlist checks, five meta-SHACL tests; C class-scoping; D list-cell tests | PASS |
| PoC automated test suite | Step 2B `poc/linkml/tests/` six files; 117 passed, no skips/failures; both reference and frozen FDP expectations asserted | PASS |
| Go/No-Go assessment on complexity vs custom generator | This report §4; measured 320 + 289 = 609 LOC, seven adapter steps, 18 shape predicates | GO |
| Structural edge cases and RDFLib comparison | A: six byte-identical regenerated outputs, root and both exports lint/validate clean, shared title remains correct, 25 prefixes, 13 source metadata records, all four isomorphic graphs, union 149 triples | PASS |
| Behavioral edge cases including plan §5 | B: 61 RDF cases, exact conformance and violation-component/path sets against both graphs; four LinkML Reference instance checks; separate lexical escaping verification; all eight matrix topics covered | PASS |
| Adapter scope bounded and maintainable | A/C/D evidence; unchanged scripts, frozen profile/vocab schema boundaries and explicit predicate allowlist; §4 demonstrates the trade-off | PASS |
| No regressions in unmodified baseline suite (Step 2B constraint) | 98 passed; one existing doctest namespace warning, no failures or skips | PASS |
| Repository isolation, read-only frozen comparison, curated handoff | Only six new files in `poc/linkml/tests/` and this report; no upstream writes; no updates to protected branches | PASS |

## 2. Test execution and structure results

Reused Step 1B/2A isolated Python 3.12.16 environment outside Git: linkml 1.12.1, linkml-runtime 1.12.1, rdflib 7.6.0, pyshacl 0.40.2, pytest 9.2.0, PyYAML 6.0.5, jsonschema 4.26.0. No dependency changes. Commands from repository root (absolute environment under workspace is represented by its actual relative path):

- `../step1b-hatch-env/bin/pytest -v poc/linkml/tests` — exit 0.
- `../step1b-hatch-env/bin/pytest -v tests` — exit 0.
- Full verbatim final command outputs in Appendix A and B. Scratch logs were not committed or uploaded separately.

| Category | Test file | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| A: structure, determinism, metadata, isomorphism | test_poc_structure.py | 24 | 0 | 0 |
| B: behavioral comparisons + lexical regex assertion | test_poc_behavior.py | 62 | 0 | 0 |
| C: R02 scope isolation | test_r02_scoping.py | 1 | 0 | 0 |
| D: fail-fast / adapter list-cell safety | test_fail_fast.py | 30 | 0 | 0 |
| **PoC total** | | **117** | **0** | **0** |
| Existing baseline | tests/ (unchanged) | **98** | **0** | **0** |

Category A regenerated the two standalone YAML exports and all four Turtle files into a pytest temporary output directory, byte-comparing the six outputs with the Step 2A committed files. All six lint/validate commands exited 0 (lint JSON findings [] and validate No issues found). All 25 published namespace IRIs, including https://schema.org/, survive consolidation. All 13 original property labels, whitespace-trimmed definitions, source rows, conceptual ranges and populated provenance/usage/history/CKAN metadata match the frozen workbook inventory; all annotations survive the FDP transformation. The two range overrides clear inlining, the Catalog relaxation and Distribution strengthening are correct, and Dataset title remains mandatory.

| Class | Selected pairs | Frozen selected triples | Regenerated triples | Common | Baseline only | Generated only | Isomorphic | Meta-SHACL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Catalog | 1 | 10 | 10 | 10 | 0 | 0 | Yes | Pass |
| Dataset | 7 | 71 | 71 | 71 | 0 | 0 | Yes | Pass |
| Distribution | 2 | 39 | 39 | 39 | 0 | 0 | Yes | Pass |
| Kind | 3 | 29 | 29 | 29 | 0 | 0 | Yes | Pass |
| **Union** | **13** | **149** | **149** | **149** | **0** | **0** | **Yes** | **Pass** |

Each selected baseline piece comprises its named NodeShape, links to the explicitly selected named PropertyShapes, every triple on those properties, and their reachable sh:in RDF-list cells; unrelated classes/properties/ontology headers excluded. No other graph changes. RDFLib isomorphic and graph_diff are asserted per piece; union isomorphism is asserted on the byte-identical committed generated pieces. Five meta_validate checks with inference=none and allow_warnings=False pass. The union contains only the 18 shape predicates and rdf:first/rest (12 reachable list cells); exact IRI/literal, count, language-tag, default and uniqueLang term types checked. No unexpected blank-node property shapes or ontology headers.

**Test isolation finding:** the first combined execution (116 passed, 1 failed) revealed that pySHACL 0.40.2 mutates the passed shapes graph even with inference=none, adding two triples on the first validation: owl:Class rdfs:subClassOf rdfs:Class, and owl:DatatypeProperty rdfs:subClassOf rdf:Property. Reproduced on a fresh union; no original artifact changed. The new behavioral test now copies the input data and shapes for each invocation, independently validating both untouched 149-triple originals. The final combined run is 117/117. This was a test-fixture isolation issue, not a defect in composer or adapter. No production script fix or regeneration of committed files was needed.

## 3. Complete behavioral regression matrix

Both graphs are validated for **every** RDF case using `pyshacl.validate(..., inference="none")` on independent graph copies. All 44 expected-conforming and 17 expected-nonconforming cases matched both graphs, including every expected constraint component and resultPath (exact sets, recursively including sh:detail nested results); no unexpected components. For the four explicit Reference LinkML instance cases, the CLI runs `linkml validate -s consolidated-reference.yaml --target-class <class> <instance.yaml>` and fails specifically on the omitted required field where expected. Other rows are RDF-only and their Reference outcome is marked not run rather than inventing LinkML constraints that are deliberately FDP-only. Namespace abbreviations refer to the frozen published prefixes. For negative RDF rows, the displayed constraint/path pairs occurred identically in both graphs.

| Case ID | Class | Input / constraint exercised | Reference LinkML | Generated FDP | Frozen FDP | Exact violations (both) |
| --- | --- | --- | --- | --- | --- | --- |
| catalog-minimal-no-dataset | Catalog | No dcat:dataset (FDP relaxation) | FAIL (required slot) | PASS | PASS | — |
| catalog-full | Catalog | External dataset IRI | Not run (RDF-only) | PASS | PASS | — |
| dataset-minimal | Dataset | All required properties and nested Kind | PASS | PASS | PASS | — |
| dataset-full | Dataset | All seven selected properties; full nested Kind | Not run (RDF-only) | PASS | PASS | — |
| distribution-minimal | Distribution | Required title only | Not run (RDF-only) | PASS | PASS | — |
| distribution-full | Distribution | Title and status | Not run (RDF-only) | PASS | PASS | — |
| kind-minimal | Kind | Required mailto:user@example.org | Not run (RDF-only) | PASS | PASS | — |
| kind-full | Kind | Email, URL and xsd:string formatted name | Not run (RDF-only) | PASS | PASS | — |
| distribution-no-title | Distribution | Missing title (FDP strengthening) | PASS | FAIL | FAIL | sh:MinCountConstraintComponent / dct:title |
| dataset-no-title | Dataset | Missing title (isolation) | FAIL (required slot) | FAIL | FAIL | sh:MinCountConstraintComponent / dct:title |
| dataset-title-plain | Dataset | Title: "Title" | Not run (RDF-only) | PASS | PASS | — |
| dataset-title-tagged | Dataset | Title: "Title"@en | Not run (RDF-only) | PASS | PASS | — |
| dataset-title-distinct-languages | Dataset | Title: "Title"@en, "Titel"@nl | Not run (RDF-only) | PASS | PASS | — |
| dataset-title-duplicate-language | Dataset | Title: "A"@en, "B"@en | Not run (RDF-only) | FAIL | FAIL | sh:UniqueLangConstraintComponent / dct:title |
| distribution-title-plain | Distribution | Title: "Title" | Not run (RDF-only) | PASS | PASS | — |
| distribution-title-tagged | Distribution | Title: "Title"@en | Not run (RDF-only) | PASS | PASS | — |
| distribution-title-distinct-languages | Distribution | Title: "Title"@en, "Titel"@nl | Not run (RDF-only) | PASS | PASS | — |
| distribution-title-duplicate-language | Distribution | Title: "A"@en, "B"@en | Not run (RDF-only) | FAIL | FAIL | sh:UniqueLangConstraintComponent / dct:title |
| version-external-iri | Dataset | Version IRI without local description | Not run (RDF-only) | PASS | PASS | — |
| version-literal | Dataset | Literal version | Not run (RDF-only) | FAIL | FAIL | sh:NodeKindConstraintComponent / dcat:hasVersion |
| contact-blank-node | Dataset | Valid nested blank-node Kind | Not run (RDF-only) | PASS | PASS | — |
| contact-iri | Dataset | Valid nested IRI Kind | Not run (RDF-only) | PASS | PASS | — |
| contact-missing-email | Dataset | Nested Kind missing email | Not run (RDF-only) | FAIL | FAIL | sh:MinCountConstraintComponent / vcard:hasEmail; sh:NodeConstraintComponent / dcat:contactPoint |
| contact-lang-name | Dataset | Nested Kind language-tagged formatted name | Not run (RDF-only) | FAIL | FAIL | sh:DatatypeConstraintComponent / vcard:fn; sh:NodeConstraintComponent / dcat:contactPoint |
| contact-integer-name | Dataset | Nested Kind integer formatted name | Not run (RDF-only) | FAIL | FAIL | sh:DatatypeConstraintComponent / vcard:fn; sh:NodeConstraintComponent / dcat:contactPoint |
| access-public | Dataset | Access Rights IRI PUBLIC | Not run (RDF-only) | PASS | PASS | — |
| access-restricted | Dataset | Access Rights IRI RESTRICTED | Not run (RDF-only) | PASS | PASS | — |
| access-non_public | Dataset | Access Rights IRI NON_PUBLIC | Not run (RDF-only) | PASS | PASS | — |
| access-unlisted | Dataset | Unlisted access-right IRI | Not run (RDF-only) | FAIL | FAIL | sh:InConstraintComponent / dct:accessRights |
| access-literal | Dataset | Literal "PUBLIC" | Not run (RDF-only) | FAIL | FAIL | sh:InConstraintComponent / dct:accessRights; sh:NodeKindConstraintComponent / dct:accessRights |
| status-completed | Distribution | Distribution Status IRI COMPLETED | Not run (RDF-only) | PASS | PASS | — |
| status-develop | Distribution | Distribution Status IRI DEVELOP | Not run (RDF-only) | PASS | PASS | — |
| status-withdrawn | Distribution | Distribution Status IRI WITHDRAWN | Not run (RDF-only) | PASS | PASS | — |
| status-planned | Distribution | Distribution Status IRI PLANNED | Not run (RDF-only) | PASS | PASS | — |
| status-archive | Distribution | Distribution Status IRI ARCHIVE | Not run (RDF-only) | PASS | PASS | — |
| status-ongoing | Distribution | Distribution Status IRI ONGOING | Not run (RDF-only) | PASS | PASS | — |
| status-required | Distribution | Distribution Status IRI REQUIRED | Not run (RDF-only) | PASS | PASS | — |
| status-op_datpro | Distribution | Distribution Status IRI OP_DATPRO | Not run (RDF-only) | PASS | PASS | — |
| status-deprecated | Distribution | Distribution Status IRI DEPRECATED | Not run (RDF-only) | PASS | PASS | — |
| status-unlisted | Distribution | Unlisted distribution status IRI | Not run (RDF-only) | FAIL | FAIL | sh:InConstraintComponent / adms:status |
| condition-snomed | Dataset | http://snomed.info/id/123456 | Not run (RDF-only) | PASS | PASS | — |
| condition-icd10 | Dataset | http://id.who.int/icd/release/10/2019/A00 | Not run (RDF-only) | PASS | PASS | — |
| condition-icd11 | Dataset | http://id.who.int/icd/entity/257068234 | Not run (RDF-only) | PASS | PASS | — |
| condition-icd11-release | Dataset | http://id.who.int/icd/release/11/2024-01/mms/123 | Not run (RDF-only) | PASS | PASS | — |
| condition-orpha | Dataset | http://www.orpha.net/ORDO/Orphanet_558 | Not run (RDF-only) | PASS | PASS | — |
| condition-unmatched | Dataset | Unrelated terminology IRI | Not run (RDF-only) | FAIL | FAIL | sh:PatternConstraintComponent / hri:healthConditionOfInterest |
| modified-utc | Dataset | xsd:dateTime 2024-12-31T23:59:59Z (normalize=False) | Not run (RDF-only) | PASS | PASS | — |
| modified-fractional | Dataset | xsd:dateTime 1992-03-04T00:00:00.923Z (normalize=False) | Not run (RDF-only) | PASS | PASS | — |
| modified-positive-offset | Dataset | xsd:dateTime 2024-07-11T11:48:00+02:00 (normalize=False) | Not run (RDF-only) | PASS | PASS | — |
| modified-negative-offset | Dataset | xsd:dateTime 2018-04-01T15:20:15-07:00 (normalize=False) | Not run (RDF-only) | PASS | PASS | — |
| modified-no-timezone | Dataset | ISO timestamp without required timezone | Not run (RDF-only) | FAIL | FAIL | sh:PatternConstraintComponent / dct:modified |
| modified-date-only | Dataset | xsd:date, not dateTime | Not run (RDF-only) | FAIL | FAIL | sh:DatatypeConstraintComponent / dct:modified; sh:PatternConstraintComponent / dct:modified |
| email-standard | Kind | mailto:user@example.org | Not run (RDF-only) | PASS | PASS | — |
| email-no-dot | Kind | mailto:user@exampleorg | Not run (RDF-only) | FAIL | FAIL | sh:PatternConstraintComponent / vcard:hasEmail |
| email-no-mailto | Kind | https://example.org/contact | Not run (RDF-only) | FAIL | FAIL | sh:PatternConstraintComponent / vcard:hasEmail |
| theme-other-iri | Dataset | TECH (HEAL default does not constrain values) | Not run (RDF-only) | PASS | PASS | — |
| theme-missing | Dataset | Missing theme is still invalid | Not run (RDF-only) | FAIL | FAIL | sh:MinCountConstraintComponent / dcat:theme |
| catalog-unknown-predicate | Catalog | Extra unknown predicate | Not run (RDF-only) | PASS | PASS | — |
| dataset-unknown-predicate | Dataset | Extra unknown predicate | Not run (RDF-only) | PASS | PASS | — |
| distribution-unknown-predicate | Distribution | Extra unknown predicate | Not run (RDF-only) | PASS | PASS | — |
| kind-unknown-predicate | Kind | Extra unknown predicate | Not run (RDF-only) | PASS | PASS | — |


### Regex characterization (legacy escaping)

The two committed Turtle strings use escaped backslashes. After parsing Turtle, both the generated and frozen RDF graphs have the **single-backslash regex lexical value**, asserted by a separate test. There is no doubled-backslash regex defect in this baseline.

```text
Dataset/dct:modified: ^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$
Kind/vcard:hasEmail: ^mailto:.+@.+\..+$
```

The strings above show the decoded lexical text, not the doubled serialization escape in Turtle. Standard xsd:dateTime lexical forms with Z, fractional seconds, positive and negative offsets all pass; a timestamp without timezone fails PatternConstraintComponent; a date-only xsd:date fails both Pattern and Datatype. RDFLib literals use normalize=False exactly as the existing baseline tests, to avoid normalizing disallowed lexical forms before validation. Standard mailto:user@example.org passes; no-dot domain and no-mailto prefix fail Pattern. Nested valid Kind email passes in both blank-node and IRI representations. This aligns with checked baseline tests/test_shacl.py (valid timestamp tests and nested constraints) and tests/testdata/knownGood.ttl (standard timestamps/mailto IRIs). No escaping correction is warranted: Phase 2–4 preserves exact frozen behavior. A separate post-cutover semantic review may consider broader email syntax requirements, but the tested evidence does not justify an escape fix. No vocabulary terminology membership beyond the committed regex is inferred.

### R01, R02 and adapter safety

- R01 all nine committed distribution-status IRIs pass (the four prose-mentioned values COMPLETED, DEVELOP, WITHDRAWN, DEPRECATED and the additional PLANNED, ARCHIVE, ONGOING, REQUIRED, OP_DATPRO); unlisted fails. R02 three Dataset Access Rights IRIs PUBLIC, RESTRICTED, NON_PUBLIC pass, unknown IRI fails In; literal PUBLIC fails In and NodeKind.
- Category C constructs a five-class temporary authoring copy, sharing the same exact dct:accessRights predicate and EU URL. It composes and generates all five pieces; Dataset shape retains the ordered three IRIs, EnumSelectEditor and IRI nodeKind. DataService shape has no sh:in triples, URIEditor and IRI nodeKind. No PoC authored source or profile is changed.
- Category D checks invalid config inputs through both importable APIs using temporary source/config/schema copies, requiring ValueError with the expected message and absence of an output directory. 14 invalid inputs × 2 APIs = 28 passed; two RDF-list safety checks (disjoint, shared tail) pass with exact remaining triple equality and intact sh:in collection and unrelated list. Details:

| Invalid input | compose | generate | Expected error |
| --- | --- | --- | --- |
| Duplicate profile key | Rejected | Rejected | Duplicate YAML key |
| Duplicate vocabulary key | Rejected | Rejected | Duplicate YAML key |
| Unknown profile class | Rejected | Rejected | Profile JSON Schema |
| Unknown profile property | Rejected | Rejected | Profile JSON Schema |
| Unknown vocabulary class | Rejected | Rejected | Vocabulary JSON Schema |
| Unknown vocabulary property | Rejected | Rejected | Vocabulary JSON Schema |
| Missing Kind/vcard:fn | Rejected | Rejected | FDP pair mismatch |
| required true + min 0 | Rejected | Rejected | Profile JSON Schema |
| required true + recommended true | Rejected | Rejected | Profile JSON Schema |
| schema prefix HTTP instead of HTTPS | Rejected | Rejected | Prefix drift |
| dct prefix changed | Rejected | Rejected | Prefix drift |
| Duplicate vocabulary/profile pattern | Rejected | Rejected | Duplicate pattern ownership |
| Enforced enum but URIEditor | Rejected | Rejected | Enum editor/registry mismatch |
| Default linkage but profile default absent | Rejected | Rejected | Missing profile default |

## 4. Architectural Go/No-Go assessment

### Measured complexity

| Component | Step 2A LOC | Step 2B LOC | Responsibility |
| --- | ---: | ---: | --- |
| compose_profile.py | 320 | 320 | Duplicate-key and JSON Schema checks, cross-document class/pair and prefix/constraint validation, isolated SchemaView merge/deep-copy, round-trip verification |
| generate_shacl.py | 289 | 289 | Pinned official generator, seven deterministic adaptation steps and validation/splitting |
| **Combined** | **609** | **609** | No production fix required |

Physical LOC includes blank lines/comments. The 320-line composer is necessary regardless of the choice of SHACL generator; it must preserve the Reference and FDP distinction rather than encode profile policy directly in RDF emission. The 289-line generator includes the official generator call, shape transformation, strict checking, serialization and meta-validation. Its adaptation boundaries remain exactly those demonstrated in Step 2A: (1) official non-closed gen-shacl + parse/target assertion; (2) identify by expanded path and deterministic named PropertyShape IRI; (3) remove known extraneous triples and only unreachable ignored-list cells; (4) canonical English label/name/description; (5) exact cardinality and technical node/datatype/nodeKind; (6) allowlisted DASH, defaults, uniqueLang, pattern and ordered IRI lists; (7) strict invariants, piece splitting and meta-SHACL. No raw annotations, ontology header, enum-by-URL dispatch or unconstrained predicate injection.

| Consideration | Official gen-shacl + bounded adapter | Fully custom generator |
| --- | --- | --- |
| Semantic extraction/composition | SchemaView + same validated profile/vocab composer; gen-shacl contributes standard class/slot shape generation | Still needs the same composer and cross-document validation |
| Health-RI exact shape IRIs, list order, datatype/nested realization, DASH/defaults | Seven measured transformations explicit; some upstream output must be removed/replaced | Can emit exact triples directly, removing the need for some stripping/skolemization, but still must implement targets, paths, cardinality, datatype, nested constraints, list ordering and all profile-authoritative metadata |
| Upgrade risk | Pinned LinkML/runtime 1.12.1; upgrades may change native generation or SchemaView. Guarded by exact regeneration, isomorphism, term-type, behavior and negative tests; qualify upgrades before changing pins | Less dependence on gen-shacl output changes, but continued SchemaView dependency and more responsibility for implementing/maintaining model-to-SHACL semantics |
| Evidence / maintenance | 609 LOC combined, no changes during Step 2B, 117/117 new tests and 98/98 baseline; demonstrated scope at four classes and 13 pairs | No implemented custom alternative or measured LOC; cannot claim empirical cost savings. Would add a second implementation/qualification burden to the migration |
| Scale and assurance | Data-driven class/pair keys and profile modes, no class-specific hardcoded emission; strict fail-fast plus exact graph equivalence | Could be viable if upstream adaptation expands substantially, but must meet the same full equivalence gates |

**Recommendation: GO with the official generator and adapter.** Current measured cost is bounded and maintenance risk is controlled by executable guardrails. No observed divergence or complexity spike warrants replacing the generator now. Reassess if full-model Phase 3/4 exposes incompatible upstream generation or requires unbounded bespoke transformations. This recommendation is conditional on the separate full-coverage and compatibility gates, not a claim that the 4-class subset proves all 19-class semantics.

## 5. Phase 3/4 scaling readiness and known findings

- Carry forward the modular common/catalogue/supporting/root architecture and acyclic one-way imports (add tabular-model in Phase 3), exact prefix policy and .linkmllint.yaml, validated compose_profile.py and generate_shacl.py, Draft 2020-12 profile/vocab schemas and tests. The import alias warning during composition is already characterized in Step 2A; the final effective schema namespace is exact.
- Complete all 5 LinkML modules and 19 classes / 165 pairs; populate exact 2 cardinality and 13 range adaptations, 165 DASH pairs, 27 sh:node links, 17 uniqueLang, 15 patterns and 3 default IRIs; preserve all workbook semantic metadata and deferred SeMPyRO policy. Include R03 Dataset/prov:wasGeneratedBy sh:BlankNodeOrIRI (explicit nested exception not present in the selected PoC); verify it under full composed schema. Reconcile all 49 vocabulary pairs and enforce the two TSV value-list checksum/row/column contracts (edam-has-topic.tsv and schema-measurement-technique.tsv). Phase 3 needs full source completeness audit, validate and lint.
- Phase 4 still requires generation of all 19 pieces and 7 FDP bundles, combined graph and Properties.yaml from the locked packaging contract, exact 27-artifact header-normalized comparisons, release manifest, downstream disposable FDP and consumer compatibility tests. No release cutover or upstream automation edits are authorized by this PoC.
- Pin the qualified toolchain and rerun exact artifact/behavioral checks on any upgrade. Keep legacy regex lexical and behavioral targets anchored to frozen develop; no separate escape fix is needed based on this evidence. Treat any independently approved new semantics as post-cutover changes, not baseline-equivalence fixes.
- Reuse the behavioral test isolation finding: validators should receive fresh copies, not mutate shared comparison fixtures. Retain the Step 2A cross-PYTHONHASHSEED byte identity evidence; Step 2B independently regenerates and compares all six outputs. No pre-existing files or generator scripts changed.

## Appendix A — Final PoC pytest output (verbatim)

Command: `../step1b-hatch-env/bin/pytest -v poc/linkml/tests`

```text

============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /workspace/scratch/6d5fd164a467/step1b-hatch-env/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/6d5fd164a467/metadata-step2a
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

============================= 117 passed in 24.51s =============================
```

## Appendix B — Final baseline pytest output (verbatim)

Command: `../step1b-hatch-env/bin/pytest -v tests`

```text
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /workspace/scratch/6d5fd164a467/step1b-hatch-env/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/6d5fd164a467/metadata-step2a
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
======================== 98 passed, 1 warning in 6.00s =========================
```
