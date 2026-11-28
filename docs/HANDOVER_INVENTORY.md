# Final backend handover inventory

The branch remains **backend**, with earlier modified/untracked work retained. No commit, merge, push, file removal or ignore-rule change was performed. A checkout of the existing Git HEAD alone does **not** contain all current implementation or application data. Review/package the exact current working tree and its local data; no external transfer was performed by this validation.

## Required material

| Material | Include / purpose |
| --- | --- |
| `backend/`, `scripts/`, `docs/`, `environment.yml`, `.env.example` | Exact current source/configuration/docs, including untracked implementation files and the two final verification scripts; installed cutoff environment/dependency export. Model provenance fingerprints depend on exact source bytes. |
| `data/manifest.json`, `data/scenarios/` | Validated registry, existing scenario/configs and analysis parameters. Keep project-relative paths. |
| `data/raw/` | All original source windows/responses/sidecars and approved Sentinel-1 TIFF/TAR/request/catalogue/metadata/diagnostics. No reacquisition is authorised. |
| `data/processed/` | Current preprocessing, road/population/exposure/facility generations and satellite `1d512d8d7ef4a13c62c741f1`; include referenced supporting generations/artifacts. |
| `data/results/` | Current model reports, saved simulation/impact/plan/review/evidence/Exercise outputs, previews and actual integration examples. Dependencies are not limited to the 63 directly registered files. |
| Final documents | DEMO_RUNBOOK.md, FINAL_PROJECT_FACTS.md, PHASE12_REPORT.md, FRONTEND_INTEGRATION.md, SENTINEL1_OBSERVATIONS.md, API_INVENTORY.md, openapi.json/api_inventory.json |
| Final verification outputs | `data/results/integration/phase12_20261128T124932631725Z/` — readiness, actual responses, timings, OpenAPI, verification, independent satellite checks, hygiene and registered-file inventory |

Most data/artifact files above are **ignored by Git**. The machine [handover_inventory.json](../data/results/integration/phase12_20261128T124932631725Z/handover_inventory.json) lists all **63 registered local paths** with hashes/sizes and ignore status, plus measured storage/largest files. For a reliable full local handover, preserve the data tree and source snapshot rather than omitting unregistered dependency sidecars or older referenced generations. No dataset is reclassified as synthetic/real by packaging.

## Size and timestamp considerations

Measured local storage (before final documentation copies):

| Tree | Files | MiB |
| --- | --- | --- |
| `data/raw` | 85 | 14.793 |
| `data/processed` | 152 | 124.703 |
| `data/results` | 247 | 60.177 |
| `.cache` | 135 | 2.824 |
| `.git` | 677 | 1.323 |

The data trees together were about **199.673 MiB**. Largest measured file: `data/results/integration/phase12_20261128T124932631725Z/api_examples.json` (**13.071 MiB**). Repeated historical exposure generations and complete response examples contribute to size. No single measured file exceeded 100 MiB. Submission-platform limits were not supplied, so acceptance is not assumed. Do not commit raw data, change ignore rules or delete older validated artifacts to reduce size without explicit approval.

Preserve nanosecond modification times when transferring where possible. Older readiness readers compare recorded size/mtime before reporting validation-current; byte-identical files copied with altered timestamps can appear stale. Run the **read-only** validator and `/status` after transfer. If checksums match but recorded validation timestamps differ, obtain controlled revalidation from the backend maintainer; do not bypass provenance checks or silently rewrite raw files. Different source bytes/line endings can also stale code fingerprints.

## Exclude secrets and disposable caches

Do **not** distribute `.env`, OAuth credentials/tokens, machine environments or `.cache`/pytest/Matplotlib caches. `.env.example` has names/empty placeholders only. Acquisition credentials are unnecessary for the verified local demonstration. `.env` remains ignored/untracked; known local credential values were absent from tracked files and actual final API examples/logs; bearer/JWT token checks of API examples found none. Test-only placeholder strings are not real credentials. Existing ignore rules were inspected and unchanged.

Dataset licences/attributions in manifest and DATA_SOURCES.md still apply; packaging does not grant new rights. Public-facility listings are not verified emergency destinations. A separate frontend and any basemap/CDN resources are outside this backend bundle and have not been rendered or verified offline here.
