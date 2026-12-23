# SHACL tests

The permanent test suite covers both SHACL distributions and the LinkML single source of truth.

- The original SHACL validation, dataset activity, shape composition and integrity tests remain in place. The two canonical RDF fixtures are in [testdata/](testdata/).
- [test_linkml_ssot.py](test_linkml_ssot.py): LinkML validation and lint, deterministic regeneration, synchronization and manifest checks (including actual file drift and invalid CLI modes), external-working-directory and contract-path checks, profile and vocabulary rejection tests, and Reference/FDP instance validation.
- [test_linkml_shacl_behavior.py](test_linkml_shacl_behavior.py): behavioural regression and structural checks against the generated Core shapes and FDP bundles.
- [test_linkml_reference_shacl.py](test_linkml_reference_shacl.py): Reference coverage, canonical cardinalities and ranges, vocabulary policy, meta-SHACL, independence from FDP inputs, behavioural separation, deterministic generation and Reference manifest/drift checks.
- [test_linkml_regeneration.py](test_linkml_regeneration.py) and [test_linkml_workflow_writeback.py](test_linkml_workflow_writeback.py): all five pipeline selections, partial-write safeguards, provenance and trusted writeback boundaries.

Run `pytest -v tests` from the repository root in the qualified environment. See the [LinkML contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for setup and the complete quality gate, and [TestingDocumentation.md](TestingDocumentation.md) for the original SHACL test harness and how to add cases.
