# GitHub configuration

- [workflows/](workflows/): automated quality gates, commit-message checks and pull request branch checks.
- [ISSUE_TEMPLATE/](ISSUE_TEMPLATE/): templates for reporting bugs and proposing features.
- [dependabot.yml](dependabot.yml): automated Python dependency update configuration.

The quality gate validates and lints the LinkML model, verifies generated artifacts against the authoritative sources and runs the test suite. See the [contributor workflow](../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for running these checks locally.
