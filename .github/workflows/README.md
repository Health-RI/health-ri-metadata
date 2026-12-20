# GitHub Actions workflows

- [ci.yml](ci.yml): installs the qualified Python toolchain, validates and lints the Reference and FDP LinkML schemas, verifies generated artifact synchronization, and runs the complete test suite.
- [commitlint.yaml](commitlint.yaml): commit-message linting.
- [enforcer.yml](enforcer.yml): pull request branch checks.

Each workflow file defines its own triggers and conditions. See the [LinkML contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md) for the local quality gate.

## LinkML regeneration and documentation synchronization (fork qualification)

The existing CI jobs remain read-only on pushes and PRs. In the LinkML fork
branch, the existing `ci.yml` workflow also defines the manual regeneration
form. Select SHACL, Reference Excel, UML and/or HTML; **preview** is the default.
Preview uploads artifact files but does not commit or open pull requests.
Commit mode regenerates in scratch, rejects stale unselected publications, runs
the quality gate and pushes a generated-only commit to an explicitly allowed
metadata branch. HTML-only synchronization does not need metadata write access.

- [pr-regenerate.yml](pr-regenerate.yml): regenerate trusted, same-fork model
  PRs and commit to the verified PR head (never the PR base). Repeated runs
  with no changes are no-ops.
- [regenerate.yml](regenerate.yml): shared local publication build and guarded
  writeback. All 32 package outputs share provenance; UML has its own manifest.
- [documentation-sync.yml](documentation-sync.yml): after a merged metadata PR
  passes CI, or on explicit manual HTML selection, import the exact committed
  Reference schema, vocabulary and diagrams into the documentation fork and
  prepare a separate review PR. A second run does not create duplicates.
  A pending synchronization PR for a different source revision requires
  maintainer review. No automatic merge or website publication.

### Fork owner setup (not enabled by adding these files)

Configure a GitHub App installed **only** on the two personal forks. Give it
Contents: read/write and Pull requests: read/write, and Metadata: read.
In the metadata fork's Actions variables/secrets, configure:

| Setting | Purpose |
| --- | --- |
| `LINKML_APP_CLIENT_ID` (variable) | GitHub App client ID |
| `LINKML_APP_PRIVATE_KEY` (secret) | GitHub App private key; never put it in a workflow or Git |
| `LINKML_APP_BOT_LOGIN` (variable) | Exact App bot login, e.g. app-slug[bot] |
| `LINKML_WRITE_BRANCHES` (variable) | Comma-separated exact, approved, non-protected `linkml/…` head branches (no spaces) |
| `LINKML_AUTOMATION_ENABLED` (variable) | Set to `true` only after authorizing automatic PR writeback |
| `LINKML_DOCS_TARGET_BRANCH` (variable) | Initially `linkml/documentation-sync`; later `linkml/diagram-docs` only after integration |
| `LINKML_DOCUMENTATION_SYNC_ENABLED` (variable) | Set to `true` only after authorizing `linkml/docs-sync/<sha>` branches and documentation PRs |

Tokens are minted in the write step for one named repository at a time.
External PRs, protected branches, and unlisted metadata heads are excluded
from writeback. The automatic documentation job requires a verified merged
PR and successful CI on its accepted metadata head. The existing GitHub
Actions default-branch registration rules still apply: the fork's default
branch already contains `ci.yml`, but whether its manual form exposes the
branch-specific inputs must be checked in GitHub before relying on dispatch.
Do not modify a default branch merely to register a workflow without approval.

The generators retain their current v2.1.0 structural/count contracts. A
future change to those contracts or the model version can require an explicit
schema/profile/test update; regeneration must fail rather than bypass a guard.
