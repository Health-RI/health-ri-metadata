# GitHub Actions workflows

- [ci.yml](ci.yml): installs the qualified Python toolchain, validates and lints the Reference and FDP LinkML schemas, verifies generated artifact synchronization, and runs the complete test suite.
- [commitlint.yaml](commitlint.yaml): commit-message linting.
- [enforcer.yml](enforcer.yml): pull request branch checks.

Each workflow file defines its own triggers and conditions. See the [LinkML contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for the local quality gate.
