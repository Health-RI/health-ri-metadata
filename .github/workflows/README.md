# GitHub Actions workflows

- [ci.yml](ci.yml): read-only LinkML validation, lint, artifact synchronization, tests, rendered diagram checks, and documentation build/test. Downloads a complete `metadata-site-preview` artifact; no live deployment.
- [regenerate.yml](regenerate.yml): shared scratch build and separately authorized generated-only writeback. All 32 package outputs share provenance; UML has its own manifest.
- [pr-regenerate.yml](pr-regenerate.yml): same-fork, explicitly allowlisted PR heads; model or presentation generator edits select all four local pipelines. Narrative-only changes are covered by documentation CI.
- [commitlint.yaml](commitlint.yaml) and [enforcer.yml](enforcer.yml): existing contribution checks.

## Manual regeneration

In **Actions → Automated SHACL validation testing → Run workflow**, select the
consolidation branch and any nonempty combination of SHACL, Reference Excel,
UML and HTML. All four default to selected; **preview** is the default mode.
HTML previews include a complete downloadable site. Commit mode rejects
unselected stale outputs and stages only tracked generated files, never the
site tree or historical snapshots.

## Owner setup (not enabled by adding these files)

Only the metadata fork requires a GitHub App for same-repository writeback.
The default workflow token normally suppresses subsequent push-triggered CI;
the narrowly scoped App allows that CI to run. No cross-repository token is
needed. Configure only after explicit approval:

| Setting | Purpose |
| --- | --- |
| `LINKML_APP_CLIENT_ID` | GitHub App client ID (Contents read/write on metadata fork only) |
| `LINKML_APP_PRIVATE_KEY` | Secret; never commit |
| `LINKML_APP_BOT_LOGIN` | Exact App bot login |
| `LINKML_WRITE_BRANCHES` | Comma-separated approved exact `linkml/…` heads |
| `LINKML_AUTOMATION_ENABLED` | Set true only when automatic PR writeback is authorized |

External PRs, protected branches, earlier migration branches and unlisted
heads cannot receive writeback. Each push verifies the exact remote head,
with no force push. A fresh no-change regeneration is a no-op. New class or
version changes may require explicit narrative/includes and schema/profile/test
updates. Live deployment and PID changes remain separately reviewed.

See [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md)
and [documentation](../../docs/README.md).
