# GitHub Actions workflows

- [ci.yml](ci.yml): read-only LinkML validation, lint, artifact synchronization, tests, rendered diagram checks, and documentation build/test. Downloads a complete `metadata-site-preview` artifact; no live deployment.
- [regenerate.yml](regenerate.yml): read-only shared scratch build and validation of selected publications. The existing 32-output package and the independent 21-output Reference SHACL package have separate manifests; UML retains its own manifest.
- [pr-regenerate.yml](pr-regenerate.yml): PRs targeting `develop` or the migration feature branch build and validate all five local pipelines without privileged credentials. Narrative-only changes are covered by documentation CI.
- [writeback.yml](writeback.yml): trusted default-branch workflow that checks authorization and stages only generated files from a successful candidate artifact; no candidate code runs here.
- [publish-documentation.yml](publish-documentation.yml): validated site preview and Pages artifact; public deployment only after successful CI on the expressly approved branch.
- [commitlint.yaml](commitlint.yaml) and [enforcer.yml](enforcer.yml): existing contribution checks.

## Manual regeneration

In **Actions → Automated SHACL validation testing → Run workflow**, select a
working branch containing this implementation (such as `feat/linkml-reference-shacl`)
and any nonempty combination of FDP SHACL (`shacl`),
Reference SHACL (`reference_shacl`), Reference Excel (`excel`), UML (`uml`) and HTML (`html`).
The existing four inputs still default to selected; the new Reference SHACL input
defaults to unselected for backward compatibility. **Preview** is the default mode.
Select all five for complete regeneration. The equivalent local CLI selectors
are `shacl`, `reference-shacl`, `excel`, `uml`, and `html`.
HTML previews include a complete downloadable site built from the local
Reference model and `docs/` in this repository. No cross-repository
documentation synchronization is required. Public documentation uses
[the stable specification PID](https://w3id.org/health-ri/metadata/docs); the
[publication and PID handoff guide](../../docs/releases/README.md#pid-handoff-proposed-not-executed)
describes the transition, which requires separate approval.

Commit mode checks all five pipelines before accepting partial writes, rejects
unselected stale outputs, and stages only tracked generated files, never the
site tree or historical snapshots. The separate Reference SHACL paths and manifest
are allowed only once the updated trusted writeback policy is installed on the
protected default branch; the existing authorization requirements still apply.

## Documentation publication (disabled by default)

The **Build and publish metadata documentation** workflow builds the complete
website on pushes to `develop` or `feat/linkml-ssot-migration`, and on manual
dispatch once the workflow is present on the default branch. Download
`metadata-site-preview` from its run to inspect the site locally. The same
verified site is packaged as a `github-pages` artifact. Neither preview nor
packaging requires enabling Pages or grants deployment permissions.

After maintainer approval, public deployment requires the following setup in
the intended repository:

1. Merge the reviewed workflow into the protected default branch.
2. In **Settings → Pages**, choose **GitHub Actions** as the publishing source.
3. Choose the exact protected publication branch (for example `develop`, or a
   stable release branch if that is the agreed publication policy). Set the
   repository variable `LINKML_PAGES_BRANCH` to that branch name. Restrict the
   `github-pages` environment to the protected default branch and configure
   maintainer approval where appropriate.
4. Only when ready to deploy, set the repository variable
   `LINKML_PAGES_ENABLED` to `true`. A successful **push** run of the existing
   CI workflow on the approved branch triggers a new build from the exact
   verified commit, followed by deployment. Failed CI, PR runs, manual
   previews, other branches and other repositories cannot trigger deployment.
   The deployment job rechecks the approved branch head after any approval or
   queue wait, and only that job has Pages write and OIDC permissions.

If either variable is missing, publication is disabled. To switch publication
off, remove or set `LINKML_PAGES_ENABLED` to `false`. This does not remove a site
already published. Do not change the live W3ID redirects until maintainers
have verified the new official site and approved the handoff; see the
[release guide](../../docs/releases/README.md#pid-handoff-proposed-not-executed).

## Owner setup (not enabled by adding these files)

Both the personal fork and the official metadata repository support read-only
previews. Commit mode first builds and validates a candidate in scratch. It
requires the separate `writeback.yml` workflow to be installed on the repository's
protected default branch (`develop`). Until then, or when automation is disabled,
no commit is made. The same separation applies to PR regeneration.

Each repository needs its own explicitly approved GitHub App installation for
writeback (the App token triggers subsequent push CI). No cross-repository token
is needed. Configure only after maintainer review and explicit approval:

| Setting | Purpose |
| --- | --- |
| `LINKML_APP_CLIENT_ID` | GitHub App client ID (Contents read/write on this metadata repository only) |
| `LINKML_APP_PRIVATE_KEY` | **Environment secret only**, in `linkml-writeback`; never a repository-level secret |
| `LINKML_APP_BOT_LOGIN` | Exact App bot login; bot-triggered candidates cannot write back |
| `LINKML_WRITE_BRANCHES` | Comma-separated exact approved `linkml/…` or `feat/…` heads, including `feat/linkml-ssot-migration` only if approved |
| `LINKML_WRITE_ACTORS` | Comma-separated exact approved maintainer logins (run actor, rerun actor and PR author) |
| `LINKML_AUTOMATION_ENABLED` | Set true only when manual and automatic writeback are authorized |

Restrict the `linkml-writeback` environment to the protected default branch,
require maintainer review as appropriate, and remove any previous repository-level
private-key secret before enabling. The candidate workflow never receives the
App key. The trusted workflow checks the originating workflow ID, same-repository
head, exact branch/SHA, actor allowlist, current open PR targeting `develop`
(or the fork migration feature branch), and successful candidate artifact. It
rechecks after environment approval and applies the ZIP as data only, rejecting
untracked, non-generated or symlinked paths before minting the write token.
External PRs, protected branches, earlier migration branches and unlisted heads
cannot receive writeback. Each push verifies the exact remote head, with no force
push. A fresh no-change regeneration is a no-op. New class or version changes may
require explicit narrative/includes and schema/profile/test updates. Live deployment
and PID changes remain separately reviewed.

See [contributor workflow](../../Documents/linkml-migration/CONTRIBUTING-LINKML.md)
and [documentation](../../docs/README.md).
