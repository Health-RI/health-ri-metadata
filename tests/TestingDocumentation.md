# Documentation for the testing harness

## Introduction

This folder contains files related to a testing harness for the SHACL shapes. The main purpose of
these is to catch errors at an early stage in development, for example data that should validate
but fails to validate, or minor syntax errors that hadn't come up before. We do this by testing
the shapes against test data of which we know the expected test result.

## Running the tests

GitHub Actions runs the tests when a pull request changes files that match the `pull_request.paths`
patterns in the [SHACL workflow](../.github/workflows/ci.yml).

To run the same workflow manually, open **Actions** in GitHub, select **Automated SHACL validation testing**,
choose **Run workflow**, select the branch to test, and click **Run workflow** again.

Use a Python version that meets the [`requires-python` requirement in `pyproject.toml`](../pyproject.toml).
Install [Hatch](https://hatch.pypa.io/latest/) using the
[installation instructions for your operating system](https://hatch.pypa.io/latest/install/).

To run the tests locally, run `hatch run test` from the repository root. The CI workflow currently
runs `hatch run pytest`; both commands run the pytest-based testing harness.

If any of the tests fail, the testing tool will show you which test failed and what the associated
error message was.

## Developing your own tests

The harness uses [pytest](https://docs.pytest.org/), RDFLib, and [pySHACL](https://github.com/RDFLib/pySHACL).
The [fixture guide](testdata/README.md) describes the two canonical data graphs and their named records.

The combined-shape tests check the full conforming graph and the expected report for the invalid graph. FDP bundle cases check the intended target class and focus nodes. This includes a Catalog with no Dataset links, as allowed by the FDP shapes.

For a single-property test, start with the `canonical_dataset` fixture or another isolated conforming record, including any needed supporting triples. Change one condition per case. Parameterize distinct inputs with readable IDs. For dateTime lexical tests, construct the input with `Literal(..., normalize=False)` and pass the RDFLib graph directly to pySHACL.

For a positive case, check conformance, the target, and zero validation results. For a negative case, check the expected focus node, path, constraint component, severity, source shape, and value where relevant. Check nested results under their parent and any corresponding direct results from supporting class shapes. This keeps unrelated violations from satisfying a negative assertion.

## Core shape composition

Run `hatch run pytest tests/test_shape_composition.py` to check that the combined graph contains all the individual core shapes and that each FDP bundle contains its configured pieces. These tests compare RDF graphs, so Turtle formatting and blank-node labels may differ. They also check that each `sh:node` reference resolves to a declared shape in the same graph.

Keep the bundle table in the test module aligned with the `schemas` mapping in [Properties.yaml](../Formalisation%28shacl%29/Core/Properties.yaml). The FDP comparisons exclude the descriptive fields on ontology headers that differ during bundling. All remaining triples are compared, including constraints, targets and lists.
