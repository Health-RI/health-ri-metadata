# Saved specifications and release guide

Saved versions are immutable HTML and accompanying assets, imported intact
from the original documentation repository. Do not regenerate older snapshots.

| Version | Snapshot | Persistent identifier |
|---|---|---|
| v2.0.3 | [HTML](v2.0.3/index.html) | [PID](https://w3id.org/health-ri/metadata/docs/v2.0.3) |
| v2.1.0 | [HTML](v2.1.0/index.html) | [PID](https://w3id.org/health-ri/metadata/docs/v2.1.0) |

For a new version, review source/model version, update Bikeshed status/date
and URL/Canonical URL/Previous Version fields, update class sections and diagram
links, and review the citation. Keep TR and Repository PIDs unchanged.
Regenerate the four pipelines from the same authoritative source, run all CI
checks, and build a staged site using the [maintainer guide](../src/README.md).
Copy the staged current `index.html` and required `src/images/` assets into a
new `docs/releases/vX.Y.Z/` folder; do not copy previous release folders into it.
Check the version's navigation, images, metadata and local links. Review the
new snapshot and update this inventory before publication.

The official site transition is **not deployed by this branch**.
The [publication workflow](../../.github/workflows/publish-documentation.yml)
builds a downloadable preview and a Pages-ready artifact. Public deployment is
disabled by default. After maintainer approval, follow the
[Pages setup guide](../../.github/workflows/README.md#documentation-publication-disabled-by-default)
to enable deployment only after successful push CI on the approved branch.
Keep root `index.html`, `src/images/` and `releases/vX.Y.Z/` unchanged as public paths.

## PID handoff (proposed, not executed)

After the new official Pages location is verified, maintainers should update
only documentation destinations in the existing w3id configuration:

| Route under https://w3id.org/health-ri/ | Future destination |
|---|---|
| metadata (and metadata-schema) | https://health-ri.github.io/health-ri-metadata/ |
| metadata/docs (doc and documentation aliases) | https://health-ri.github.io/health-ri-metadata/ |
| metadata/docs/vX.Y.Z | https://health-ri.github.io/health-ri-metadata/releases/vX.Y.Z/ |
| metadata/docs/git (repo alias) | https://github.com/Health-RI/health-ri-metadata/ |

Preserve alias/slash handling, redirect status, and all unrelated routes.
Verify current and versioned PIDs, historical assets and links before retiring
the old site. Roll back redirects if verification fails. Archive the old
repository only after explicit approval and successful transition.

Known historical exception: v2.0.3 links to an unavailable
`Documents/Metadata_CoreGenericHealth_v2.xlsx` file. The source archive has
this same missing link; its HTML is preserved rather than rewritten.
