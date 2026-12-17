# LinkML SSOT migration records and contributor resources

This folder documents the migration of Health-RI Core v2.1.0 from Excel to the LinkML single source of truth (SSOT). It contains both **active resources** and historical evidence.

## Active resources

- [CONTRIBUTING-LINKML.md](CONTRIBUTING-LINKML.md): current authoring, generation, verification and review workflow.
- [schemas/](schemas/): active JSON Schema contracts for the FDP profile and vocabulary registry, required by the generation pipeline.

## Historical records

| Stage | Evidence |
|---|---|
| Phase 1 | Baseline manifest, workbook inventory, SHACL discrepancy audit, PR coordination, toolchain qualification, mapping/profile/vocabulary specifications and exit-gate checklist |
| Phase 2 | [PoC implementation](phase-2a-poc-implementation.md) and [Go/No-Go assessment](phase-2-exit-gate-go-nogo.md) |
| Phase 3 | [Full conversion](phase-3a-full-conversion-report.md) and [independent completeness verification](phase-3-exit-gate-report.md) |
| Phase 4 | [Parallel generation](phase-4a-parallel-generation-report.md), [equivalence and downstream assessment](phase-4b-equivalence-and-downstream-report.md), and [parallel-build manifest](phase-4-release-manifest.json) |
| Phase 5A | [Official cutover report](phase-5a-cutover-report.md), including the post-cutover review correction |

The Phase 1–5A reports, associated JSON evidence and Phase 4 manifest record the verified migration history. Preserve them as historical records; they do not define new model revisions. The current generated manifest is in [dist/linkml/](../../dist/linkml/). The active model is maintained in [schema/](../../schema/), [profiles/](../../profiles/) and [vocabularies/](../../vocabularies/).
