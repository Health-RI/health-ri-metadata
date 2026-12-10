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

> **Note:** This section is to be expanded

The testing is performed using [pySHACL](https://github.com/RDFLib/pySHACL) and [pytest](https://docs.pytest.org/).
Full documentation on these tools is currently outside of the scope of this document.
