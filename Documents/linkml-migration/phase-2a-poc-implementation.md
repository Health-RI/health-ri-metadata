# Phase 2A — Representative LinkML PoC implementation

**Disposition: implementation and scoped smoke checks PASS.** This is the 4-class/13-property PoC only, not the Step 2B behavioral regression or Go/No-Go gate.

- Repository: `pedropaulofb/health-ri-metadata`; new branch `linkml/phase-2-poc` from Phase 1 commit `6f942180ba8bdf317780226d8327781059bf7115`.
- Frozen equivalence target: upstream develop `a0643906a3f6f234d0fad6f39b44069b6edce91c`, NOT the v2.1.0 tag. Fork develop verified at `e8818d4f09fbc6e46d8c24e3750fe78a9ac365ba` before branch creation. No upstream writes.
- Environment reused outside the working tree: Python 3.12.16; LinkML 1.12.1, linkml-runtime 1.12.1, RDFLib 7.6.0, pySHACL 0.40.2, pytest 9.2.0, PyYAML 6.0.5, jsonschema 4.26.0. No pre-existing file or dependency configuration modified.
- Exact sources: [mapping spec](phase-1-excel-to-linkml-mapping-spec.md), [FDP spec](phase-1-fdp-profile-spec.md), [vocabulary spec](phase-1-vocabularies-spec.md), [profile schema](schemas/fdp-profile.schema.json), [vocabulary schema](schemas/vocabularies.schema.json), [workbook inventory](phase-1-workbook-inventory.json), [SHACL audit](phase-1-shacl-discrepancy-audit.json).

## 1. Created files (16, additions only)


```text
Documents/linkml-migration/phase-2a-poc-implementation.md
poc/linkml/.linkmllint.yaml
poc/linkml/generated/PiecesShape/hrishapes-catalogue.ttl
poc/linkml/generated/PiecesShape/hrishapes-dataset.ttl
poc/linkml/generated/PiecesShape/hrishapes-distribution.ttl
poc/linkml/generated/PiecesShape/hrishapes-kind.ttl
poc/linkml/generated/consolidated-reference.yaml
poc/linkml/generated/derived-fdp.yaml
poc/linkml/profiles/fdp.yaml
poc/linkml/schema/catalogue-model.yaml
poc/linkml/schema/common.yaml
poc/linkml/schema/health-ri-core.yaml
poc/linkml/schema/supporting-entities.yaml
poc/linkml/vocabularies/vocabularies.yaml
scripts/linkml_migration/compose_profile.py
scripts/linkml_migration/generate_shacl.py
```
The four authoring modules use exactly the published 25 prefixes plus linkml, version 2.1.0, default_prefix hrishapes, default_range string. Import graph verified through SchemaView and metamodel validation: health-ri-core → catalogue-model, supporting-entities; catalogue-model → supporting-entities, common; supporting-entities → common; common → linkml:types. All imports relative without .yaml except linkml:types. No fallback needed; no tabular module in scope. All six shared global slots are neutral; pair-specific metadata is on slot_usage; the other six distinct predicates use class-local attributes. The four profile classes have 13 realization entries; vocabulary registry contains exactly four requested entries, excludes DataService, and preserves all three relevant instruction rows (2, 11, 27) and their exact hyperlinks. Independent comparison of all 13 effective Reference slots against the frozen inventory verified exact titles/trimmed definitions, all populated property metadata and source rows, cardinality, requirements and conceptual ranges. No non-vocabulary hyperlinks on these selected property rows were omitted; namespace hyperlink metadata is preserved. No raw technical annotations emitted.

## 2. Composition and generation smoke results

Both YAML configs validated with duplicate-key-rejecting loader, Draft202012Validator.check_schema, Draft202012Validator + FormatChecker, exact class/pair coverage and cross-source consistency. Reference export contains the neutral global slots; derived export contains class-local attributes only (no top-level slots, class slots or slot_usage). Deep copy and fresh SchemaView round trips preserve metadata and isolation. Specifically:

| Pair | Reference | Derived FDP |
| --- | --- | --- |
| Catalog/dcat:dataset | Dataset, 1..n Mandatory, inlined/list | uri, 0..n Recommended, no inlining |
| Dataset/dct:title | rdf_literal, 1..n Mandatory | unchanged |
| Distribution/dct:title | rdf_literal, 0..n Recommended | rdf_literal, 1..n Mandatory |
| Dataset/dcat:hasVersion | Dataset, 0..n Recommended, inlined/list | uri, 0..n Recommended, no inlining |
| Dataset/dcat:contactPoint | Kind, 1 Mandatory, inlined | unchanged; exact sh:node KindShape, no sh:nodeKind |

The isolated environment's python and linkml executables were used for each command, from repository root; no installed dependencies changed.

| Exact command (qualified env) | Exit | Stdout (exact single line or section below) | Stderr |
| --- | --- | --- | --- |
| python scripts/linkml_migration/compose_profile.py --root poc/linkml --output-dir poc/linkml/generated | 0 | Validated 4 classes / 13 pairs; wrote poc/linkml/generated/consolidated-reference.yaml and poc/linkml/generated/derived-fdp.yaml | See exact composer stderr below |
| linkml validate poc/linkml/schema/health-ri-core.yaml | 0 | No issues found | (empty) |
| linkml lint --config poc/linkml/.linkmllint.yaml --format json poc/linkml/schema/health-ri-core.yaml | 0 | [] | (empty) |
| linkml validate poc/linkml/generated/consolidated-reference.yaml | 0 | No issues found | (empty) |
| linkml lint --config poc/linkml/.linkmllint.yaml --format json poc/linkml/generated/consolidated-reference.yaml | 0 | [] | (empty) |
| linkml validate poc/linkml/generated/derived-fdp.yaml | 0 | No issues found | (empty) |
| linkml lint --config poc/linkml/.linkmllint.yaml --format json poc/linkml/generated/derived-fdp.yaml | 0 | [] | (empty) |
| python scripts/linkml_migration/generate_shacl.py --root poc/linkml --derived poc/linkml/generated/derived-fdp.yaml --output-dir poc/linkml/generated/PiecesShape | 0 | See exact generator stdout below | (empty) |

**Composer stderr (verbatim; exit 0):**
```text
schema namespace is already mapped to https://schema.org/ - Overriding with mapping to http://schema.org/
schema namespace is already mapped to http://schema.org/ - Overriding with mapping to https://schema.org/
schema namespace is already mapped to https://schema.org/ - Overriding with mapping to http://schema.org/
schema namespace is already mapped to http://schema.org/ - Overriding with mapping to https://schema.org/
```
The warning reflects the standard LinkML types schema mapping schema.org to HTTP during import traversal; actual effective published HTTPS mapping checked before and after merge and on both standalone reloads. No namespace drift.

**Generator stdout (verbatim; exit 0):**
```text
hrishapes-catalogue.ttl: 10 triples; Validation Report
Conforms: True
hrishapes-dataset.ttl: 71 triples; Validation Report
Conforms: True
hrishapes-distribution.ttl: 39 triples; Validation Report
Conforms: True
hrishapes-kind.ttl: 29 triples; Validation Report
Conforms: True
Generated 4 pieces / 13 property shapes / 149 triples
```

**Independent meta-SHACL on each serialized file:** `pyshacl.entrypoints.meta_validate(Graph().parse(file), inference="none", allow_warnings=False)` returned True for each; exact report follows.

hrishapes-catalogue.ttl
```text
Validation Report
Conforms: True
```

hrishapes-dataset.ttl
```text
Validation Report
Conforms: True
```

hrishapes-distribution.ttl
```text
Validation Report
Conforms: True
```

hrishapes-kind.ttl
```text
Validation Report
Conforms: True
```

A second generation with PYTHONHASHSEED=321, compared to PYTHONHASHSEED=0, produced byte-identical copies of all six generated files (two YAML exports, four Turtle pieces). Two limited fail-fast smoke controls outside the Git working tree: duplicate scope YAML key → exit 1 / no output directory; missing Kind/vcard:fn from profile → exit 1 / no output directory. These are not the Step 2B test suite.


## 3. Strict frozen-subgraph comparison

Read the corresponding committed baseline PiecesShape files (unchanged from frozen upstream commit). Select the named NodeShape subject and its links to selected property shapes only, include every triple on each selected PropertyShape and recursively its sh:in RDF-list cells. Do not select owl:Ontology headers or nonselected properties; no semantic triple normalization, renaming, rewriting or inferred triples. Compare using RDFLib `isomorphic` plus `graph_diff(to_isomorphic(baseline), to_isomorphic(generated))`. The Dataset→Kind node target is retained and defined in its own generated piece.

| Class | Pairs | Full baseline piece triples (incl headers) | Selected baseline triples | Generated triples | Common triples | Baseline-only | Generated-only | Isomorphic |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Catalog | 1 | 158 | 10 | 10 | 10 | 0 | 0 | True |
| Dataset | 7 | 442 | 71 | 71 | 71 | 0 | 0 | True |
| Distribution | 2 | 216 | 39 | 39 | 39 | 0 | 0 | True |
| Kind | 3 | 34 | 29 | 29 | 29 | 0 | 0 | True |
| Total | 13 | 850 | 149 | 149 | 149 | 0 | 0 | 4/4 True |

**0 unexpected differences**: 149 baseline-selected and 149 generated triples, 149 shared, 0 missing and 0 extra. 13 named property shapes; no ontology headers, closed shapes, ignoredProperties, sh:order, sh:class, explicit PropertyShape types or literal predicates. Exactly two ordered IRI sh:in collections (3 and 9 members), 3 patterns, 2 uniqueLang true, 1 default IRI, 1 nested sh:node, with no nodeKind for that nested property.


## 4. Complexity metrics (physical lines, including comments and blanks)

Each function's span is AST end_lineno − lineno + 1; function counts include the duplicate-key loader method; the remainder is imports/constants/spacing/module entry. Reusable functions are called by the CLI and importable; no general full module or bundle packaging implementation yet.

### compose_profile.py — 320 LOC; 15 functions/methods

| Function | Lines | Span | Responsibility |
| --- | --- | --- | --- |
| construct_mapping | 54–62 | 9 | Duplicate-key-rejecting YAML mapping loader |
| read_yaml | 65–67 | 3 | Safe config loading |
| relative_to_root | 70–71 | 2 | Resolve relative config paths |
| require | 74–76 | 3 | Fail-fast guard |
| validate_document | 79–86 | 8 | Draft 2020-12 + FormatChecker |
| load_config | 89–95 | 7 | Both configs and scope agreement |
| expand | 98–104 | 7 | Exact published CURIE expansion |
| verify_prefixes | 107–122 | 16 | Module/effective namespace checks |
| annotation | 125–129 | 5 | Required structured annotation lookup |
| pair_slots | 132–147 | 16 | Induced slots keyed by canonical class/CURIE |
| cardinality | 150–160 | 11 | Effective cardinality consistency |
| flattened | 163–164 | 2 | Nested map to pair-key index |
| validate_semantics | 167–237 | 71 | Class/pair coverage, vocabulary ownership, range/cardinality, exact explicit RDF terms |
| compose | 240–302 | 63 | Merge, deep copy, per-class attributes, atomic overrides, round-trip check, publish exports |
| main | 305–316 | 12 | CLI argument handling |

### generate_shacl.py — 289 LOC; 13 functions/methods

| Function | Lines | Span | Responsibility |
| --- | --- | --- | --- |
| shape_iri | 34–35 | 2 | Named NodeShape IRI |
| property_iri | 38–39 | 2 | Named PropertyShape IRI |
| base_graph | 42–50 | 9 | Qualified gen-shacl invocation and parse |
| identify_and_skolemize | 53–78 | 26 | Steps 1–2: identify nodes/targets and rename by expanded path |
| list_cells | 81–91 | 11 | Walk and validate RDF lists |
| strip_generator_extras | 94–116 | 23 | Step 3: strip known extras and only orphaned ignored list cells |
| replace | 119–122 | 4 | Replace/omit predicate values |
| reconcile_semantics | 125–140 | 16 | Steps 4–5: language tags, counts, datatype/node/nodeKind |
| apply_realization | 143–165 | 23 | Step 6: DASH, uniqueLang, defaults, regex, ordered URI lists |
| verify_invariants | 168–221 | 54 | Step 7: strict graph-wide predicates, terms, shape/list coverage |
| split_piece | 224–236 | 13 | Per-class subgraph and published prefix bindings |
| generate | 239–269 | 31 | Run pipeline, round-trip Turtle, meta-SHACL, write pieces |
| main | 272–285 | 14 | CLI argument handling |

## 5. Step 2B edge cases / remaining scope

- Behavior tests must characterize legacy regex lexical text, especially doubled backslashes in committed dateTime and mailto patterns; exact graph equivalence intentionally preserves those rather than silently correcting them.
- Verify positive/negative instances for both exact enums, open-shape acceptance, nullable nested nodeKind, correct RDF term types, cardinality relaxation/strengthening, uniqueLang, and HEAL default (not hasValue). Test R02 isolation with DataService in an independent fixture; it is deliberately not in this PoC.
- Exercise duplicate-key, schema-invalid and cross-file-semantic errors more systematically, including unknown class/property/prefix, pattern double ownership, enum editor/default mismatch, stale inherited min/max, and orphaned ignoredProperties lists sharing a tail with an sh:in list.
- LinkML namespaces may log the known HTTPS/HTTP alias warning during imports, despite exact effective namespace equality. Also, SchemaView can infer shared domain_of from same-named per-class attributes on induced-slot inspection; the serialized derived attributes are class-local and the checked induced cardinalities/metadata and emitted graphs remain independent.
- Dataset references KindShape across piece boundaries; do not treat a Dataset piece alone as a complete behavioral validation bundle. This PoC validates each file's SHACL syntax and the full selected shape closure, not all seven FDP bundles or 19 classes. Full Phase 2B behavioral regression/Go-No-Go and Phase 3/4 full packaging remain out of scope.

## 6. Verbatim generated Turtle

### hrishapes-catalogue.ttl

```turtle
@prefix dash: <http://datashapes.org/dash#> .
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix hrishapes: <http://data.health-ri.nl/core/p2/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

hrishapes:CatalogShape a sh:NodeShape ;
    rdfs:label "Catalog"@en ;
    sh:property <http://data.health-ri.nl/core/p2/CatalogShape#dcat:dataset> ;
    sh:targetClass dcat:Catalog .

<http://data.health-ri.nl/core/p2/CatalogShape#dcat:dataset> dash:editor dash:URIEditor ;
    dash:viewer dash:URIViewer ;
    sh:description "A dataset that is listed in the catalogue."@en ;
    sh:name "dataset"@en ;
    sh:nodeKind sh:IRI ;
    sh:path dcat:dataset .

```

### hrishapes-dataset.ttl

```turtle
@prefix dash: <http://datashapes.org/dash#> .
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix hri: <https://w3id.org/health-ri/metadata-vocabulary#> .
@prefix hrishapes: <http://data.health-ri.nl/core/p2/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

hrishapes:DatasetShape a sh:NodeShape ;
    rdfs:label "Dataset"@en ;
    sh:property <http://data.health-ri.nl/core/p2/DatasetShape#dcat:contactPoint>,
        <http://data.health-ri.nl/core/p2/DatasetShape#dcat:hasVersion>,
        <http://data.health-ri.nl/core/p2/DatasetShape#dcat:theme>,
        <http://data.health-ri.nl/core/p2/DatasetShape#dct:accessRights>,
        <http://data.health-ri.nl/core/p2/DatasetShape#dct:modified>,
        <http://data.health-ri.nl/core/p2/DatasetShape#dct:title>,
        <http://data.health-ri.nl/core/p2/DatasetShape#hri:healthConditionOfInterest> ;
    sh:targetClass dcat:Dataset .

<http://data.health-ri.nl/core/p2/DatasetShape#dcat:contactPoint> dash:editor dash:BlankNodeEditor ;
    dash:viewer dash:DetailsViewer ;
    sh:description "Relevant contact information for the catalogued resource."@en ;
    sh:maxCount 1 ;
    sh:minCount 1 ;
    sh:name "contact point"@en ;
    sh:node hrishapes:KindShape ;
    sh:path dcat:contactPoint .

<http://data.health-ri.nl/core/p2/DatasetShape#dcat:hasVersion> dash:editor dash:URIEditor ;
    dash:viewer dash:URIViewer ;
    sh:description "This resource has a more specific, versioned resource."@en ;
    sh:name "has version"@en ;
    sh:nodeKind sh:IRI ;
    sh:path dcat:hasVersion .

<http://data.health-ri.nl/core/p2/DatasetShape#dcat:theme> dash:editor dash:URIEditor ;
    dash:viewer dash:LabelViewer ;
    sh:defaultValue <http://publications.europa.eu/resource/authority/data-theme/HEAL> ;
    sh:description "A main category of the resource. A resource can have multiple themes."@en ;
    sh:minCount 1 ;
    sh:name "theme"@en ;
    sh:nodeKind sh:IRI ;
    sh:path dcat:theme .

<http://data.health-ri.nl/core/p2/DatasetShape#dct:accessRights> dash:editor dash:EnumSelectEditor ;
    dash:viewer dash:LabelViewer ;
    sh:description "Information about who can access the resource or an indication of its security status."@en ;
    sh:in ( <http://publications.europa.eu/resource/authority/access-right/PUBLIC> <http://publications.europa.eu/resource/authority/access-right/RESTRICTED> <http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC> ) ;
    sh:maxCount 1 ;
    sh:minCount 1 ;
    sh:name "access rights"@en ;
    sh:nodeKind sh:IRI ;
    sh:path dct:accessRights .

<http://data.health-ri.nl/core/p2/DatasetShape#dct:modified> dash:editor dash:DateTimePickerEditor ;
    dash:viewer dash:LiteralViewer ;
    sh:datatype xsd:dateTime ;
    sh:description "Date on which the resource was changed."@en ;
    sh:maxCount 1 ;
    sh:name "modification date"@en ;
    sh:nodeKind sh:Literal ;
    sh:path dct:modified ;
    sh:pattern "^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?(Z|[+-]\\d{2}:\\d{2})$" .

<http://data.health-ri.nl/core/p2/DatasetShape#dct:title> dash:editor dash:TextFieldEditor ;
    dash:viewer dash:LiteralViewer ;
    sh:description "A name given to the resource."@en ;
    sh:minCount 1 ;
    sh:name "title"@en ;
    sh:nodeKind sh:Literal ;
    sh:path dct:title ;
    sh:uniqueLang true .

<http://data.health-ri.nl/core/p2/DatasetShape#hri:healthConditionOfInterest> dash:editor dash:URIEditor ;
    dash:viewer dash:LabelViewer ;
    sh:description "Relates a dataset to a SNOMED CT, ICD-10, ICD-11, or ORPHAcode concept representing a disease, disorder, or other clinical condition that the dataset concerns as a whole."@en ;
    sh:name "health condition of interest"@en ;
    sh:nodeKind sh:IRI ;
    sh:path hri:healthConditionOfInterest ;
    sh:pattern "^(http://snomed[.]info/id/[0-9]+|http://id[.]who[.]int/icd/entity/[0-9]+|http://id[.]who[.]int/icd/release/10/([0-9]{4}/)?[A-Za-z0-9][A-Za-z0-9.-]*|http://id[.]who[.]int/icd/release/11/.+|http://www[.]orpha[.]net/ORDO/Orphanet_[0-9]+)$" .

```

### hrishapes-distribution.ttl

```turtle
@prefix adms: <http://www.w3.org/ns/adms#> .
@prefix dash: <http://datashapes.org/dash#> .
@prefix dcat: <http://www.w3.org/ns/dcat#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix hrishapes: <http://data.health-ri.nl/core/p2/> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

hrishapes:DistributionShape a sh:NodeShape ;
    rdfs:label "Distribution"@en ;
    sh:property <http://data.health-ri.nl/core/p2/DistributionShape#adms:status>,
        <http://data.health-ri.nl/core/p2/DistributionShape#dct:title> ;
    sh:targetClass dcat:Distribution .

<http://data.health-ri.nl/core/p2/DistributionShape#adms:status> dash:editor dash:EnumSelectEditor ;
    dash:viewer dash:LabelViewer ;
    sh:description "The status of the Asset in the context of a particular workflow process."@en ;
    sh:in ( <http://publications.europa.eu/resource/authority/distribution-status/COMPLETED> <http://publications.europa.eu/resource/authority/distribution-status/DEVELOP> <http://publications.europa.eu/resource/authority/distribution-status/WITHDRAWN> <http://publications.europa.eu/resource/authority/distribution-status/PLANNED> <http://publications.europa.eu/resource/authority/distribution-status/ARCHIVE> <http://publications.europa.eu/resource/authority/distribution-status/ONGOING> <http://publications.europa.eu/resource/authority/distribution-status/REQUIRED> <http://publications.europa.eu/resource/authority/distribution-status/OP_DATPRO> <http://publications.europa.eu/resource/authority/distribution-status/DEPRECATED> ) ;
    sh:maxCount 1 ;
    sh:name "status"@en ;
    sh:nodeKind sh:IRI ;
    sh:path adms:status .

<http://data.health-ri.nl/core/p2/DistributionShape#dct:title> dash:editor dash:TextFieldEditor ;
    dash:viewer dash:LiteralViewer ;
    sh:description "A name given to the resource."@en ;
    sh:minCount 1 ;
    sh:name "title"@en ;
    sh:nodeKind sh:Literal ;
    sh:path dct:title ;
    sh:uniqueLang true .

```

### hrishapes-kind.ttl

```turtle
@prefix dash: <http://datashapes.org/dash#> .
@prefix hrishapes: <http://data.health-ri.nl/core/p2/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix vcard: <http://www.w3.org/2006/vcard/ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

hrishapes:KindShape a sh:NodeShape ;
    rdfs:label "Kind"@en ;
    sh:property <http://data.health-ri.nl/core/p2/KindShape#vcard:fn>,
        <http://data.health-ri.nl/core/p2/KindShape#vcard:hasEmail>,
        <http://data.health-ri.nl/core/p2/KindShape#vcard:hasURL> ;
    sh:targetClass vcard:Kind .

<http://data.health-ri.nl/core/p2/KindShape#vcard:fn> dash:editor dash:TextFieldEditor ;
    dash:viewer dash:LiteralViewer ;
    sh:datatype xsd:string ;
    sh:description "The formatted text corresponding to the name of the object."@en ;
    sh:maxCount 1 ;
    sh:name "formatted name"@en ;
    sh:nodeKind sh:Literal ;
    sh:path vcard:fn .

<http://data.health-ri.nl/core/p2/KindShape#vcard:hasEmail> dash:editor dash:URIEditor ;
    dash:viewer dash:URIViewer ;
    sh:description "To specify the electronic mail address for communication with the object."@en ;
    sh:maxCount 1 ;
    sh:minCount 1 ;
    sh:name "has email"@en ;
    sh:nodeKind sh:IRI ;
    sh:path vcard:hasEmail ;
    sh:pattern "^mailto:.+@.+\\..+$" .

<http://data.health-ri.nl/core/p2/KindShape#vcard:hasURL> dash:editor dash:URIEditor ;
    dash:viewer dash:URIViewer ;
    sh:description "To specify a uniform resource locator associated with the object."@en ;
    sh:name "contact page"@en ;
    sh:nodeKind sh:IRI ;
    sh:path vcard:hasURL .

```

