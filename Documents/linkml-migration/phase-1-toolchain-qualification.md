# Phase 1 — Step 1B: LinkML toolchain qualification

**Disposition: QUALIFIED for Step 1C design, with an explicit Health-RI SHACL adapter.** The pinned toolchain and the existing dependencies coexist on Python 3.12; unmodified baseline tests pass. Raw `gen-shacl` output is not graph-compatible with Health-RI without normalization. No Health-RI LinkML schema or final mapping/profile specification was authored.

- Reference: `pedropaulofb/health-ri-metadata`, `linkml/phase-1-baseline` at Step 1A commit `bbcf86373e4162698d6a8d4bee825c0a98921c83` (upstream baseline `a0643906a3f6f234d0fad6f39b44069b6edce91c`).
- Date: 2026-12-16. Scope: 19 committed PiecesShape graphs, 19 NodeShapes, 165 attached PropertyShapes, exactly 18 distinct predicates on these shape subjects.
- Companion evidence: [machine-readable qualification](phase-1-toolchain-qualification.json) (complete CLI commands, exit codes, stdout/stderr, exact generated Turtle, RDF terms including datatypes/language tags/list order, synthetic YAML, validation outcomes and full resolved package inventory). The self-contained [probe](../../scripts/linkml_migration/probe_linkml_toolchain.py) uses a temporary directory, not the real Health-RI schema.

## 1. Dependency qualification and baseline regression

The existing repository declares Python `>=3.12`, `rdflib ~= 7.6`, `pyshacl ~= 0.40.2`, `pytest ~= 9.2`; the build uses `hatchling >= 1.27.0` and `hatchling.build`. Its default Hatch script is `test = "pytest {args:tests}"`, its lint environment is detached (Black/Ruff), and CI uses Python 3.12, installs Hatch with pipx and runs `hatch run pytest`. Existing files were read, not edited.

| Component | Recommended exact qualified version / status |
|---|---|
| Python | 3.12.16 (Linux, CPython) |
| Hatch | 1.18.2 (separate bootstrap environment) |
| Hatchling | 1.33.0 (bootstrap; satisfies build requirement) |
| linkml | **1.12.1** |
| linkml-runtime | **1.12.1** |
| linkml-model | No separate installed distribution; `linkml_runtime.linkml_model.meta` imported successfully (bundled with runtime 1.12.1); do not add a separate pin on this evidence. |
| rdflib | 7.6.0 |
| pyshacl | 0.40.2 |
| pytest | 9.2.0 |
| PyYAML | 6.0.5 |
| Click | 8.5.1 |
| openpyxl | 3.1.5 (also installed for migration tooling) |

**Hatch qualification:** a scratch Hatch project and Python 3.12 virtualenv outside the repository used the exact declared baseline dependency constraints plus the two requested LinkML pins and openpyxl; `skip-install = true` avoided installing/building the repository package. Dependencies were listed explicitly in the scratch environment (skip-install alone would otherwise omit project installation). Hatch created and synchronized the environment and ran the baseline suite with the working directory set to the untouched checkout. This qualifies combined dependency resolution and test execution, not a future modified pyproject, build artifact, or CI workflow.

`pip check`: **No broken requirements found.** No solver conflicts or core dependency downgrades; no fallback LinkML version needed. Full resolved inventory and logs are in JSON. No dependency deprecation warning observed in the installation/test log. The deliberately malformed annotation probe does produce an RDF canonicalization warning (see §3.8).

Baseline test result: **98 passed, 0 failed, 0 skipped, 2 warnings in 9.48 s**. Collection: dataset activity 18; SHACL 43; shape composition 8; shape integrity 29. Both warnings are pytest introspection of RDFlib namespaces (`_mock_name` not defined in XSD / DCAT, `_pytest/compat.py:249`). No production/test configuration or tests altered.

## 2. Capability matrix — all 18 baseline predicates

Legend: **N** native as-is for the indicated construct; **F** configurable via generator flag together with appropriate LinkML input; **A** Health-RI adapter required to preserve baseline structure/semantics. Multiple labels indicate a conditional path, not unconditional equivalence. Counts are direct triples on NodeShape and attached PropertyShape subjects across all 19 committed graphs.

| Predicate | Committed occurrences | Capability | Observed behavior and boundary |
|---|---:|---|---|
| `rdf:type` | 19 | N | `a sh:NodeShape` generated; attached property shapes have no explicit `rdf:type sh:PropertyShape` in either baseline or probes. |
| `rdfs:label` | 19 | F | Class `title` emitted; `--default-language en` yields `"Synthetic dataset"@en`. No title means no label; preserve exact baseline title. |
| `sh:targetClass` | 19 | N | Both naming modes emit `dcat:Dataset` from explicit external `class_uri`. |
| `sh:property` | 165 | A | Generator attaches blank nodes, baseline attaches named IRIs. Skolemize using the exact per-class property-shape URI convention, retaining graph links and constraints. |
| `sh:path` | 165 | N | Explicit `slot_uri` expands to the actual IRI; preserve exact CURIE alias separately for the property-shape name. |
| `sh:name` | 165 | F | Slot `title` + `--default-language en` generates English label. No title = no generated name. |
| `sh:description` | 165 | F | Slot `description` + language flag produces `@en`; preserve content exactly (including whitespace). |
| `sh:minCount` | 48 | N/A | `required: true` gives 1; optional/recommended omit. Explicit min=0 emits 0; baseline omits it, so normalize/remove if present. |
| `sh:maxCount` | 72 | N | Single-valued 1; multivalued omitted; explicit bounded cardinalities supported. |
| `sh:datatype` | 20 | N/A | Native string yields xsd:string; datetime xsd:dateTime; custom URI types tested for the other baseline datatypes. Remove extraneous datatype for generic literal slots; retain only the explicitly required baseline datatype. |
| `sh:nodeKind` | 139 | N/A | uri/uriorcurie yield IRI; literal types Literal; class references select IRI or BlankNodeOrIRI by identifier presence, not inline setting; enum lacks nodeKind. Reconcile exact presence and value, including omission. |
| `sh:node` | 27 | F/A | Native-name mode produces local nested shape IRI. Class-URI mode emits `sh:class` instead. Class-range inlining flags do not distinguish nested constraints from mere references; enforce exact intended baseline constraint. |
| `sh:pattern` | 15 | N | Exact regex lexical text emitted unmodified. Keep distinct from finite enum lists. |
| `sh:defaultValue` | 3 | F/A | `ifabsent: uri(...)` emits xsd:anyURI literal; the baseline's 3 defaults are IRIs. Qualified `sh:defaultValue` annotation + include-annotations produces an actual IRI; avoid/normalize conflicting native defaults. |
| `sh:uniqueLang` | 17 | F | No dedicated native constraint observed; explicit qualified annotation + include-annotations yields typed boolean true. Duplicate-language instance fails with UniqueLangConstraintComponent. |
| `sh:in` | 2 | N/A | Enum meanings generate ordered RDF list of IRIs; enum labels without meanings produce strings. Supply exactly committed list and order; ensure required nodeKind where applicable, do not convert every vocabulary to closed enum. |
| `dash:viewer` | 165 | F | Qualified annotations + include-annotations yield exact expanded IRI (e.g. `dash:LabelViewer`). |
| `dash:editor` | 165 | F | Same for `dash:URIEditor`; verify per-slot value and do not infer an editor merely from range. |

The most promising tested configuration (candidate for Step 1C, not final mapping spec):

```sh
gen-shacl --non-closed --use-native-names --suffix Shape \
  --default-language en --include-annotations --no-emit-rules synthetic.yaml
```

All 18 committed predicates appear on shape subjects in the annotation-enabled synthetic probe. Coverage is not equivalence: terms, structure, omission and per-pair constraints require checking.

## 3. Nine empirical probes

### 3.1 CLI and Python API

`gen-shacl --version` reports 1.12.1. Installed help and `inspect.signature(ShaclGenerator)` confirm paired closure, naming, annotation, import, expansion and rule switches; `--suffix`, `--default-language`, `--message-template`, `--metadata/--no-metadata`, `--generation-date/--no-generation-date` (default off), `--mergeimports/--no-mergeimports`, `--format ttl`, `--useuris/--metauris`, `--importmap`. `--diff-stable` is **not an option** (exit 2, “No such option '--diff-stable'”). Repeated same-command output was byte-identical and RDF-isomorphic; the Python API (same options) was RDF-isomorphic to CLI output. This is demonstrated on the test schema, not a general guarantee across tool versions. Exact signature and help are in JSON. Rule and message switches are available; no rule/message template is required by this baseline and the main probes suppress rule emission.

### 3.2 Open vs. closed

Under `--non-closed`, generator emits `sh:closed false` **and** `sh:ignoredProperties` with RDF list member `rdf:type`. Under `--closed`, closure is true with the ignored list. Known-only instance conforms to open output; extra unknown property conforms to open output, fails closed output with `sh:ClosedConstraintComponent` on `ex:unknown`. Baseline has neither predicate. Remove both and the orphaned list-support triples for ignoredProperties; never globally delete RDF list triples needed by `sh:in`.

### 3.3 Shape identity and labels

| Mode | Dataset NodeShape IRI | Target class | Label with language flag |
|---|---|---|---|
| Native names + suffix Shape | `http://data.health-ri.nl/core/p2/DatasetShape` | `dcat:Dataset` | `"Synthetic dataset"@en` |
| Class-URI names + suffix Shape | `http://www.w3.org/ns/dcat#DatasetShape` | `dcat:Dataset` | `"Synthetic dataset"@en` |
| Native names, no language flag | `http://data.health-ri.nl/core/p2/DatasetShape` | `dcat:Dataset` | `"Synthetic dataset"` (untagged) |

Every generated attached PropertyShape is a blank node (no explicit property-shape type); e.g. a synthetic `sh:path ex:plainLiteral` is not named. Baseline requires e.g. `http://data.health-ri.nl/core/p2/DatasetShape#dct:title`. Class description produces extra `rdfs:comment` on NodeShape, not in the baseline's shape predicate set. No title means no label.

### 3.4 Cardinality

| Slot definition | minCount | maxCount | severity |
|---|---|---|---|
| required true, single | 1 | 1 | absent |
| required false, single | absent | 1 | absent |
| recommended true, single | absent | 1 | absent |
| required false, multivalued | absent | absent | absent |
| required true, multivalued | 1 | absent | absent |
| multivalued min 2, max 4 | 2 | 4 | absent |
| explicit min 0, max 1 | 0 | 1 | absent |
| exact_cardinality 1 | 1 | 1 | absent |

Counts are RDF integer literals. Recommended is not a warning constraint; keep recommendation as metadata, not a new SHACL severity. Generator emits `sh:order` for all slots regardless of cardinality.

### 3.5 Class/URI relationships

| Range / inlining | Native names: relationship | Class-URI names: relationship | nodeKind (both) |
|---|---|---|---|
| ProbeChild (identifier), inlined true | `sh:node probe:ProbeChildShape` | `sh:class foaf:Agent` | IRI |
| ProbeChild, inlined false | same | same | IRI |
| ProbeChild, inlined_as_list true, multivalued | same | same | IRI |
| AnonymousChild (no identifier), inlined true | `sh:node probe:AnonymousChildShape` | `sh:class ex:AnonymousChild` | BlankNodeOrIRI |
| uri | neither | neither | IRI |
| uriorcurie | neither | neither | IRI |

Only the inlined list case is multivalued here; single cases have maxCount 1. Thus do not rely on `inlined` to differentiate SHACL nesting. Adapter must explicitly preserve FDP-specific class/nodeKind treatment and not emit `sh:class` instead of intended `sh:node`.

### 3.6 Literal types and unique language

`string` emits `sh:datatype xsd:string; sh:nodeKind sh:Literal`; plain string validates, tagged English string fails DatatypeConstraintComponent. Custom `rdf_literal` (base str, URI rdfs:Literal) emits **both** `sh:datatype rdfs:Literal` and `sh:nodeKind sh:Literal`. pySHACL accepts plain string, language-tagged string and integer literal for this custom type. Ordinary baseline literal slots have nodeKind Literal but no datatype, so remove synthetic generic datatype for graph compatibility. `datetime` maps to xsd:dateTime; custom URI types emit xsd:nonNegativeInteger, xsd:duration and xsd:hexBinary exactly; all five committed datatype IRIs were observed. The two discovered metamodel fields `in_language`, `list_elements_unique` together emit no `sh:uniqueLang`; duplicate English values validate. Qualified annotation yields `sh:uniqueLang true` and duplicate English values fail UniqueLangConstraintComponent.

### 3.7 Vocabularies, regex and defaults

- Enum meanings generate the IRI RDF list in order: `<http://publications.europa.eu/resource/authority/access-right/PUBLIC>`, `<http://publications.europa.eu/resource/authority/access-right/RESTRICTED>`, `<http://publications.europa.eu/resource/authority/access-right/NON_PUBLIC>`. No `sh:nodeKind` accompanies the enum. The IRI instance passes; both literal "PUBLIC" and the full IRI as a string literal fail InConstraintComponent. Without meanings: the list contains `"alpha"` and `"beta"` literals.
- Regex emitted exactly as Turtle `sh:pattern "^https://example\\.org/[0-9]+$"` (two backslashes in Turtle encode one in RDF); URI slot also has `sh:nodeKind sh:IRI`.
- `ifabsent: uri(https://example.org/probe/default)` generates `sh:defaultValue "https://example.org/probe/default"^^xsd:anyURI`, **not** an IRI. `equals_string: fixed` emits `sh:in ("fixed")`, not a default. Explicit `sh:defaultValue: ex:default` annotation generates `sh:defaultValue ex:default` with include-annotations. These are distinct RDF terms and must not be interchanged.

### 3.8 Annotations and complete extra-predicate diff

Qualified annotation keys are expanded; CURIE values become IRI terms, boolean true becomes xsd:boolean. Exact Turtle terms from the annotation-enabled probe (full serialized blocks and canonical list nodes in JSON):

```turtle
dash:editor dash:URIEditor ;
dash:viewer dash:LabelViewer ;
sh:defaultValue ex:default ;
sh:uniqueLang true .
```

Without the flag these four annotation-derived triples are absent. An **unqualified** annotation key `default` emits a **literal predicate** `"default"^^xsd:string`, not standard RDF, even though CLI returns 0. Generator emits RDFCanonicalizationWarning and falls back from pyoxigraph RDFC-1.0 to RDFlib canonicalization. Require qualified, allowlisted annotations and validate graph RDF terms.

| Extra predicate on shape subjects (exhaustive union across probes) | Disposition for baseline equivalence |
|---|---|
| `sh:closed` | Strip explicit false/true; select non-closed generation mode. |
| `sh:ignoredProperties` | Strip and clean orphaned list cells only. |
| `sh:order` | Strip; not present on committed shapes. |
| `sh:class` | Class-URI naming mode only; prefer native mode and preserve exact intended node/path constraints, no extra class constraint. |
| `rdfs:comment` | Class description adds it on NodeShape; remove there. Do not remove independent committed ontology-header comments. |
| literal predicate `"default"^^xsd:string` | Malformed unqualified annotation negative control; reject, never publish non-standard RDF. |

`rdf:first/rdf:rest` are list-support predicates (already present in baseline graph outside shape subjects); preserve for sh:in. No `rdf:type sh:PropertyShape` was emitted, and rdf:type itself is a committed predicate. `sh:severity`, `sh:message`, `sh:hasValue`, `sh:or`, `sh:sparql` were not emitted by these probes; they are not in the 18. Availability of rule/message switches is not evidence that these other predicates were emitted. With annotations off, native-name output lacks `dash:editor`, `dash:viewer`, `sh:uniqueLang`; class-URI naming also lacks `sh:node`. With annotations on, none of the 18 is absent in the synthetic rich test, but empty title/name fields, generic datatypes, enum nodeKind and named PropertyShape structure still require a mapping/adapter policy. The baseline also contains 19 separate aux ontology headers with owl:Ontology, rdfs:label/comment, dct:description and owl:versionInfo; raw generator does not reproduce those. Preserve these independently if whole-graph isomorphism is the contract.

### 3.9 Five-module composition, validation and lint

Five acyclic local relative-import modules: root imports classes and vocab; classes imports slots; slots imports types and vocab; types imports standard linkml:types. SchemaView loads the closure. `merge_imports()` materializes imported elements, then direct mutations + `set_modified()` update induced slots. `yaml_dumper` produces standalone consolidated YAML (imports list empty), and reloading preserves every change.

| Synthetic slot | Before | After, including reload |
|---|---|---|
| relaxed | required true, sample_text | required false, sample_text |
| strengthened | required false, string | required true, string |
| updated | sample_text, dash:TextFieldEditor | uri, dash:URIEditor |

`linkml validate root.yaml` and `linkml validate consolidated.yaml` both exit 0 ("No issues found"); without `--schema` this is metamodel validation. With `--schema consolidated.yaml --target-class SampleRecord`, valid instance exits 0; missing newly required strengthened field exits 1. The generator on the root with imports included emits 1 NodeShape / 3 properties; `--exclude-imports` emits none because root defines no class. Generate from consolidated schema or deliberately include imports. Induced-slot annotations may be a JsonObj rather than dict; use supported serialization/normalization instead of assuming `.items()`.

**Lint caveat and pass:** default lint on the first consolidated schema exits 1 with two `canonical_prefixes` warnings (dct versus dcterms, and ex mapped to a synthetic namespace). Renaming only these aliases to dcterms and sample (including their internal prefix declarations and CURIE references) yields default `linkml lint --format json lint_ready.yaml` exit 0 with `[]`, and metamodel validation exit 0. Generated before/after graphs are RDF-isomorphic. This is a lint-clean, standalone five-module consolidation without suppressing warnings.

The normalization experiment is a synthetic lint test only; do not rename Health-RI's published prefixes to satisfy a lint preference. Decide on targeted lint configuration in Step 1C.

## 4. Adapter boundary for Phase 2 (qualification finding, not final mapping)

- Native generator handles target-class/path IRIs, required/max cardinalities, explicitly typed datatypes, exact regex, enum list terms and most straightforward node-kind/reference constraints.
- Configure native names and suffix, open generation, English language tags and qualified annotations. Control import composition and suppress unexpected rule generation. The tested options reduce, but do not eliminate, discrepancies.
- Adapter must assign named PropertyShape IRIs from exact class/path identifiers; normalize blank-node links, omit extra open/ignored/order/comment/class predicates, remove only orphaned list cells, reconcile explicit vs absent datatype/nodeKind/node/cardinality per pair, preserve defaults as IRIs and exact vocabulary lists/editors, and reject invalid annotation RDF. Preserve committed aux ontology metadata separately if matching the full graph. Rebuild and verify bundles/templates according to Step 1A invariants in later implementation, not here.
- Treat the Step 1A discrepancy audit (Excel vs actual committed SHACL) as outstanding design input; qualification proves mechanisms, not which source wins creative/semantic conflicts. Verify graph isomorphism and 19/165 coverage in Phase 2; no real Health-RI schema generated here.
- Pin the qualified versions, capture the full environment lock/freeze for repeatability, and make any actual pyproject or CI adjustments only in the authorized later step. The probe tests synthetic instances and a five-module composition, not all future model/profile designs.

## 5. Reproduction

Run from checkout with the qualified Python environment activated, after installing the scratch dependencies described above:

```sh
python scripts/linkml_migration/probe_linkml_toolchain.py --output /tmp/qualification.json
```

Optional `--pytest-log`, `--freeze-log`, `--install-log`, `--hatch-version` and `--hatchling-version` add independently captured evidence; the qualification JSON contains that evidence. Probe stdout/stderr, exact generated Turtle and normalized RDF terms are retained; temp paths and signature repr addresses are runtime-specific. The synthetic YAML and actual probe output may be inspected in JSON in place of creating extra files in the repository or handoff folder.
