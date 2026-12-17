# Step 4A — Full parallel SHACL generation and packaging

**Verdict: PASS — ready for Step 4B (not Phase 4 exit-gate closure).**

## 1. Scope and Git safety

- Target: `pedropaulofb/health-ri-metadata`, dedicated branch `linkml/phase-4-parallel-gen`, created directly from the verified Phase 3 HEAD `b7a82076a0a487c139f307d65d9c220c0429b50a`.
- Frozen equivalence target: upstream development commit `a0643906a3f6f234d0fad6f39b44069b6edce91c`; the local parent tree matched the verified remote Phase 3 commit tree `f99848bbc193faf1884faf3a41c701bc594473f7`.
- Generation and verification ran outside the working tree with the isolated qualified Python 3.12.16 environment. No upstream writes, protected file edits, earlier-branch commits, generated SHACL/distribution folders, Excel bridge or Step 4B/4C tests were committed.

| Repository file | Change | LOC (physical lines) |
|---|---|---:|
| `scripts/linkml_migration/package_artifacts.py` | Added | 225 |
| `Documents/linkml-migration/phase-4-release-manifest.json` | Added; exact verified generated manifest | 282 |
| `Documents/linkml-migration/phase-4a-parallel-generation-report.md` | Added | 147 |
| `scripts/linkml_migration/generate_shacl.py` | Unchanged; 289 → 289 | 289 |

**Zero pre-existing files modified.** The existing generator succeeded on the first full-scope scratch probe: 19 pieces, 165 PropertyShapes, 1,414 RDF triples; every piece passed meta-SHACL. Resource was exactly its three NodeShape triples with no properties. Dataset/prov:wasGeneratedBy emitted both `sh:node hrishapes:ActivityShape` and `sh:nodeKind sh:BlankNodeOrIRI`; the other 26 nested properties omit nodeKind. No generator adjustment was necessary; its API and CLI signatures remain intact.

## 2. Parallel packaging implementation

The importable `package(root, output_dir, schema_dir=...)` function and CLI validate full scope before generating. The caller supplies an absent or empty output directory to avoid mixing outputs with stale files. The pipeline only reads the authoritative SSOT, schema contracts, lint policy and versioned TSVs; it never uses the frozen Turtle files or frozen Properties.yaml as generation inputs.

1. Compose both standalone distribution LinkML schemas through the existing composer.
2. Generate 19 pieces through the existing adapter; independently check the full predicate totals, named properties, absence of headers, Resource and R03; verify each piece's meta-SHACL and its targets against the union.
3. Build seven FDP bundles via RDFLib graph union of the exact profile piece lists. Each standalone bundle's node references resolve internally; canonical blank-node identifiers and published prefixes are used before serialization, with strict graph round-trip comparison and meta-SHACL on a fresh graph copy.
4. Build the combined graph with the same checks and verify strict isomorphism against the union of all 19 generated pieces.
5. Produce Properties.yaml solely from the profile packaging mapping plus the published namespaces, preserving names and list order.
6. Write sorted-key release-manifest JSON: ten source records (seven SSOT YAMLs, lint policy, two TSVs) and 30 artifact records grouped by LinkML, pieces, FDP bundles, validation and config. All paths are relative POSIX paths, with SHA-256 and exact byte size; 27 Turtle records also contain exact triple counts and meta-SHACL status. No timestamps, absolute paths or self-referential manifest hash are included.

The committed manifest is byte-identical to both independently generated manifests. Its SHA-256 is `11d45036a03147e8446a05260ed932fbf815e24206e687300e52253d3ec57402`. Independent readback checked all 10 source and 30 artifact size/hash records and all 27 RDF triple counts.

### Qualified toolchain

| Component | Version |
|---|---|
| PyYAML | 6.0.5 |
| jsonschema | 4.26.0 |
| linkml | 1.12.1 |
| linkml-runtime | 1.12.1 |
| pyshacl | 0.40.2 |
| python | 3.12.16 |
| rdflib | 7.6.0 |
| pytest | 9.2.0 |

## 3. Full 27-artifact RDF comparison and SHACL checks

The one-off verification script in scratch imported the exact frozen `tests/test_shape_composition.py::_remove_ontology_metadata` helper and applied it to **both** graphs. Only `(s, rdf:type, owl:Ontology)` and `rdfs:label`, `rdfs:comment`, `dct:description`, `owl:versionInfo` on those ontology subjects were removed. All other triples were compared through RDFLib `isomorphic` and `graph_diff`. Generated graphs contain no ontology headers, literal predicates or blank-node PropertyShapes. Ordered RDF collections remain intact.

For pieces, a resolution check against the generated 19-piece union is necessary because several frozen pieces intentionally reference NodeShapes in other classes. All piece targets resolve there; each bundle and the combined graph independently resolve their own targets to declared NodeShapes. The report distinguishes **union** versus **local** resolution and gives the number of distinct targets outside a given piece. The frozen composition helper `_assert_resolved_node_references` was applied unchanged to the entire piece union and each standalone aggregate; the independent check additionally requires a NodeShape rather than merely a PropertyShape as the target. Meta-SHACL was run afresh on every generated Turtle file with `inference="none", allow_warnings=False`.

| Artifact (relative to Core/) | Frozen raw | Frozen normalized | Generated | Common | Missing | Extra | Isomorphic | Meta-SHACL | sh:node resolved | External targets |
|---|---:|---:|---:|---:|---:|---:|---|---|---|---:|
| `PiecesShape/hrishapes-activity.ttl` | 15 | 10 | 10 | 10 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-adms_identifier.ttl` | 25 | 20 | 20 | 20 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-agent.ttl` | 76 | 71 | 71 | 71 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-attribution.ttl` | 24 | 19 | 19 | 19 | 0 | 0 | PASS | PASS | PASS (union) | 1 |
| `PiecesShape/hrishapes-catalogue.ttl` | 158 | 153 | 153 | 153 | 0 | 0 | PASS | PASS | PASS (union) | 3 |
| `PiecesShape/hrishapes-checksum.ttl` | 27 | 22 | 22 | 22 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-column.ttl` | 52 | 47 | 47 | 47 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-dataservice.ttl` | 185 | 180 | 180 | 180 | 0 | 0 | PASS | PASS | PASS (union) | 3 |
| `PiecesShape/hrishapes-dataset.ttl` | 442 | 437 | 437 | 437 | 0 | 0 | PASS | PASS | PASS (union) | 9 |
| `PiecesShape/hrishapes-datasetseries.ttl` | 90 | 85 | 85 | 85 | 0 | 0 | PASS | PASS | PASS (union) | 3 |
| `PiecesShape/hrishapes-distribution.ttl` | 216 | 211 | 211 | 211 | 0 | 0 | PASS | PASS | PASS (union) | 2 |
| `PiecesShape/hrishapes-kind.ttl` | 34 | 29 | 29 | 29 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-periodoftime.ttl` | 28 | 23 | 23 | 23 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-provenancestatement.ttl` | 17 | 12 | 12 | 12 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-qualitycertificate.ttl` | 24 | 19 | 19 | 19 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-relationship.ttl` | 24 | 19 | 19 | 19 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-resource.ttl` | 8 | 3 | 3 | 3 | 0 | 0 | PASS | PASS | PASS (union) | 0 |
| `PiecesShape/hrishapes-table.ttl` | 40 | 35 | 35 | 35 | 0 | 0 | PASS | PASS | PASS (union) | 1 |
| `PiecesShape/hrishapes-tablegroup.ttl` | 24 | 19 | 19 | 19 | 0 | 0 | PASS | PASS | PASS (union) | 1 |
| `FairDataPointShape/Catalog.ttl` | 296 | 276 | 276 | 276 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `FairDataPointShape/DataService.ttl` | 320 | 300 | 300 | 300 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `FairDataPointShape/Dataset.ttl` | 709 | 659 | 659 | 659 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `FairDataPointShape/DatasetSeries.ttl` | 228 | 208 | 208 | 208 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `FairDataPointShape/Distribution.ttl` | 271 | 256 | 256 | 256 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `FairDataPointShape/Resource.ttl` | 8 | 3 | 3 | 3 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `FairDataPointShape/TableGroup.ttl` | 116 | 101 | 101 | 101 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| `ValidationShape/HRI-Datamodel-shapes.ttl` | 1509 | 1414 | 1414 | 1414 | 0 | 0 | PASS | PASS | PASS (local) | 0 |
| **Total (per-file sum)** | **4966** | **4631** | **4631** | **4631** | **0** | **0** | **27/27** | **27/27** | **27/27** | — |

**All 27 graphs matched exactly after the authorized normalization.** Generated triple count by group: 1,414 pieces + 1,803 bundles + 1,414 combined = 4,631 (per-file sum, not a deduplicated union). Exactly 335 frozen ontology-header triples were removed across the 27 files, and none from the generated graphs. Missing = 0, extra = 0.

**Strict combined graph vs. union of the 19 generated pieces:** PASS, 1,414/1,414 triples; no normalization required.

## 4. All 18 shape predicate counts

| Predicate | Frozen target (1A/1C) | Parsed frozen pieces (normalized) | Generated pieces |
|---|---:|---:|---:|
| `rdf:type` | 19 | 19 | 19 |
| `rdfs:label` | 19 | 19 | 19 |
| `sh:targetClass` | 19 | 19 | 19 |
| `sh:property` | 165 | 165 | 165 |
| `sh:path` | 165 | 165 | 165 |
| `sh:name` | 165 | 165 | 165 |
| `sh:description` | 165 | 165 | 165 |
| `sh:minCount` | 48 | 48 | 48 |
| `sh:maxCount` | 72 | 72 | 72 |
| `sh:nodeKind` | 139 | 139 | 139 |
| `sh:datatype` | 20 | 20 | 20 |
| `sh:node` | 27 | 27 | 27 |
| `sh:pattern` | 15 | 15 | 15 |
| `sh:defaultValue` | 3 | 3 | 3 |
| `sh:uniqueLang` | 17 | 17 | 17 |
| `sh:in` | 2 | 2 | 2 |
| `dash:viewer` | 165 | 165 | 165 |
| `dash:editor` | 165 | 165 | 165 |

All 18 committed shape predicate counts match. The additional 12 `rdf:first` and 12 `rdf:rest` list triples bring the shape-predicate total of 1,390 to 1,414. There are exactly two ordered vocabulary lists, exactly 139 node kinds (26 omissions), and no unexpected predicates or shape subjects.

## 5. Packaging and cross-seed reproducibility

- `Properties.yaml`: **PASS**, exact `yaml.safe_load` equality, including all nine top-level keys, publication names, ordered piece lists, hierarchy, five resources, expanded parent relation IRIs, seven published schemas, schema version and path interfaces. Top-level key order also matches. Keys: `schemas`, `parentChild`, `resources`, `schemasToPublish`, `schemaVersion`, `inputDir`, `piecesDir`, `fairDataPointDir`, `validationDir`. The published `inputDir` still deliberately points to the frozen v2.1.0 tag path, as required by the profile; build generation never dereferences this URL.
- **31/31 files byte-identical** across PYTHONHASHSEED 0 and 321, including every Turtle file, both distribution YAMLs, Properties.yaml and the release manifest. Both runs emitted the exact requested file set.
- Both LinkML distribution exports: schema validation 2/2; JSON lint 2/2 with zero findings.

## 6. Command and exit-code summary

The following actual commands were executed from the repository root in the qualified isolated environment; the scratch directory is its sibling, outside the working tree. Output excerpts are verbatim; the complete per-artifact results are above.

| Command | Exit | Output excerpt |
|---|---:|---|
| `../step1b-hatch-env/bin/python scripts/linkml_migration/compose_profile.py --root . --output-dir ../step4a-scratch/probe/linkml` | 0 | Validated 19 classes / 165 pairs |
| `../step1b-hatch-env/bin/python scripts/linkml_migration/generate_shacl.py --root . --derived ../step4a-scratch/probe/linkml/derived-fdp.yaml --output-dir ../step4a-scratch/probe/PiecesShape` | 0 | Generated 19 pieces / 165 property shapes / 1414 triples |
| `PYTHONHASHSEED=0 ../step1b-hatch-env/bin/python scripts/linkml_migration/package_artifacts.py --root . --output-dir ../step4a-scratch/seed0` | 0 | Packaged 19 pieces / 7 bundles / 1 combined graph; 1414 union triples |
| `PYTHONHASHSEED=321 ../step1b-hatch-env/bin/python scripts/linkml_migration/package_artifacts.py --root . --output-dir ../step4a-scratch/seed321` | 0 | Packaged 19 pieces / 7 bundles / 1 combined graph; 1414 union triples |
| `../step1b-hatch-env/bin/python ../step4a-scratch/verify_parallel.py` (one-off scratch verification) | 0 | Determinism: 31/31 files byte-identical; Strict combined/19-piece union isomorphism: true |
| `../step1b-hatch-env/bin/linkml validate ../step4a-scratch/seed0/linkml/consolidated-reference.yaml` | 0 | No issues found |
| `../step1b-hatch-env/bin/linkml validate ../step4a-scratch/seed0/linkml/derived-fdp.yaml` | 0 | No issues found |
| `../step1b-hatch-env/bin/linkml lint --config .linkmllint.yaml --format json ../step4a-scratch/seed0/linkml/consolidated-reference.yaml` | 0 | [] |
| `../step1b-hatch-env/bin/linkml lint --config .linkmllint.yaml --format json ../step4a-scratch/seed0/linkml/derived-fdp.yaml` | 0 | [] |
| `../step1b-hatch-env/bin/pytest -v scripts/linkml_migration/tests` | 0 | 34 passed in 45.08s |
| `../step1b-hatch-env/bin/pytest -v poc/linkml/tests` | 0 | 117 passed in 26.55s |
| `../step1b-hatch-env/bin/pytest -v tests` | 0 | 98 passed, 1 warning in 7.00s |

**Regression summary:** 34 Phase 3 + 117 PoC + 98 unmodified baseline tests = **249 passed, zero failed, zero skipped**. The baseline suite retains its existing DCAT namespace warning; no dependencies or test files changed. The 98 tests in this step still run against the frozen baseline, not the parallel generated directory.

## 7. Handoff to Step 4B and Step 4C

- Step 4B should regenerate from a fresh scratch directory and run the existing 98 baseline tests directly against the generated shapes via an isolated test fixture/disposable checkout. Do not overwrite the frozen comparison artifacts or accidentally treat the published tag inputDir URL as the generated graph source.
- Automate all 27 header-normalized comparisons, strict generated union/composition checks, exact Properties.yaml equality, byte determinism and manifest verification. For piece-level node references, validate against the complete piece union; bundles and combined graph must be standalone.
- Execute the full behavioral matrix (not just structural isomorphism), including mandatory/optional behavior, nested shape references, nodeKind, 3/9-value vocabularies, language-tagged literals, legacy date/email regex escaping, URI defaults and open shapes. Preserve baseline behavior; separate any intentional maintenance correction from migration equivalence.
- Check downstream FDP-related consumer interfaces, including the unchanged published Properties.yaml path and publication-name contract, img2catalog and metadata-shacl-validation configurations. Use the generated scratch artifacts rather than altering production configuration.
- Step 4C remains the disposable FDP deployment test. Meta-SHACL and graph-isomorphism success in Step 4A do not independently establish complete pySHACL behavioral or live FDP integration equivalence. No authority cutover yet.

**Step 4A complete; proceed to Step 4B.**
