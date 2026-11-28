# Phase 10B — genuine capability completion audit

Reviewed **28 November 2026**, on the existing **backend** branch. Phase 11's 15 modified/untracked files were present at entry and preserved. This phase completed the source/format feasibility audit and practical handover; **no missing external capability was newly verified**. Overall Phase 10 readiness remains **false**. The existing baseline backend demonstration remains ready. No frontend changes, dependencies, application-data downloads, inference, commits, merges or pushes.

## Exact readiness blockers

| Capability | Current evidence and software | What is required |
| --- | --- | --- |
| Public facilities and association | Implemented; ten real LIPAS records, eight associated, two unmatched | Already available for conditional authority assessment |
| Verified emergency destinations | Zero; LIPAS existence/type does not establish designation, open/readiness or capacity | Publicly shareable official designation plus explicit current evidence and a valid road association |
| Galileo participation | No genuine receiver file found in repository data or supplied attachment filenames; no parser | Actual receiver export, its documented version and provenance |
| Receiver-reported use in fix | Unknown; coordinates and raw signal detection are insufficient | Explicit supported satellite-status fix-use records |
| OSNMA | Unavailable; no compatible receiver authentication record; no independent verifier | Documented genuine receiver authentication evidence, or separately approved verification implementation/trust material |
| EWSS reception/delivery | No transport/decoder or genuine received message; preview only | Authorised testing access and compatible documented hardware/evidence; real delivery remains outside authorised scope |

The current implementation deliberately has strict unavailable-only `GalileoStatus` literals, no supported positioning input, and no method/timestamp. `SafeHavenStatus` receiver/OSNMA/delivery fields are false, `status_value` conservatively sets `phase10_fully_ready=False`, and aggregate status marks receiver/independent verification/delivery software unimplemented. These are **software limitations as well as evidence gaps**: merely copying a log into the repository cannot activate a capability. Once genuine evidence is inspected, the supported parser, strict schema and status composition must be extended together. No flags were changed to suggest completion.

Facility schemas already support separate official designation and time-bounded availability/readiness evidence, capacity evidence and supporting source records. No schema extension is justified without a real source. Changes to fingerprinted facility code would also stale earlier validated artifacts; this audit leaves them intact.

## Genuine Galileo and OSNMA evidence

Actual files consumed: **none**. Local searches included ignored repository data and likely receiver attachment filenames; no supplied observation file was identified. No fake log, sample-app demonstration recording or public third-party observation was substituted for your receiver evidence. There is no executable ingestion parser or endpoint added.

[GNSS_EVIDENCE_HANDOVER.md](GNSS_EVIDENCE_HANDOVER.md) prepares the local ingestion design and specifies the practical input: a short genuine versioned GNSSLogger text export with its actual headers and satellite Status/Raw rows, UTC context and nonunique device/firmware information. It explains minimisation, hashing/redaction provenance, strict validation, missing timestamps, signal-versus-satellite counts and the distinct evidence needed for fix use. No coordinates/history or device identifiers need be retained by application outputs. A future receiver-reported result must remain distinct from independent backend cryptographic verification. See the [Android raw GNSS reference](https://developer.android.com/develop/sensors-and-location/sensors/gnss) and [EUSPA OSNMA reference](https://www.euspa.europa.eu/galileo-osnma).

## Official facilities and EWSS

[SAFEHAVEN_SOURCE_REVIEW.md](SAFEHAVEN_SOURCE_REVIEW.md) records exact reviewed municipality, wellbeing-county and rescue-authority URLs, geographic coverage, available metadata, unestablished dataset licences and acquisition decisions. No appropriate current, licensed Pirkkala emergency-destination dataset was established. This is a bounded review finding, not proof that authorities possess no relevant records. No restricted/private shelter inventory was sought or imported. The full municipal plan was not downloaded; its search metadata was not promoted to evidence. Original LIPAS provenance remains unchanged; official emergency designation/readiness/capacity are still unknown for all ten records.

Before any later acquisition, obtain an exact public source/permission, licence, extent, fields, current evidence, size bound and method, then request approval for that concrete dataset. No speculative dataset-download approval is pending. The handover includes the exact authority request and evidence fields needed; no message was sent to an authority.

[GSC Service Notice 28](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo-service-notice-28-v1.0.pdf) describes an internal EWSS test window through 30 November 2026 and subsequent external manufacturer testing opportunities. It establishes neither project participation nor a public integration sandbox. No authorised project test environment was established or integrated. Contact/access conditions, a confirmed campaign, compatible receiver output and genuine reception evidence would be needed before proposing separately approved integration. Existing warning preview is still **Exercise / Private / not transmitted / not satellite-received / unofficial**, with no real warning transport.

## Changes and API compatibility

Created this report, `docs/GNSS_EVIDENCE_HANDOVER.md` and `docs/SAFEHAVEN_SOURCE_REVIEW.md`. Updated `AGENTS.md`, `README.md`, `docs/GALILEO_INTEGRATION.md` and `docs/DATA_SOURCES.md` with the targeted phase scope and handover links. Created separate ignored verification outputs under `data/results/integration/phase10b_20261128T114643252364Z`. Existing uncommitted Phase 11 implementation and handover files were retained.

**No application-code or API changes.** Existing SafeHaven, Galileo, aggregate status and preview responses retain their established schemas and behavior. No redundant tests were added for documentation changes. The complete suite and actual server checks exercise the existing contracts.

## Validation

- **327 tests passed, zero failed**, using `conda run -n cutoff python -m pytest backend/tests -v` (37.36 s).
- **44 registered local-file SHA-256 checksums** reverified using existing DatasetService fingerprinting; manifest bytes unchanged.
- **411 prior files** under raw/processed/results retain hashes and modification times, including previous examples and previews.
- Six actual HTTP GETs passed: `/health`, `/api/v1/safehaven/status`, `/api/v1/safehaven/galileo/status`, `/api/v1/status`, `/api/v1/safehaven/facilities`, `/openapi.json`. CORS for `http://localhost:5173` was verified. The executed OpenAPI equals the Phase 11 export exactly.
- Temporary loopback-only Uvicorn started with scoped network permission, then stopped cleanly. This is actual HTTP evidence, separate from TestClient tests. No updated endpoint required additional contract tests.

Machine-readable [verification.json](../data/results/integration/phase10b_20261128T114643252364Z/verification.json) and actual [api_examples.json](../data/results/integration/phase10b_20261128T114643252364Z/api_examples.json) contain the status evidence. These are new local ignored outputs; no prior validated example was overwritten. Frontend rendering was not tested.

## What you need to supply next

1. **Receiver evidence:** the genuine short GNSSLogger export described in the handover, with actual Status headers/rows and version documentation; or a genuine vendor log plus its protocol manual. Inspect that file before implementing a parser. A missing UsedInFix field stays unknown.
2. **OSNMA evidence:** a compatible receiver's documented timestamped authentication report and semantic definitions. Phone/Galileo visibility alone is insufficient. Independent verification needs separate scope and approval.
3. **Official facility evidence:** an explicitly public, licensed authority source establishing designation and current validity; known capacity only when actually documented. Approve the concrete bounded retrieval after metadata review.
4. **EWSS demonstration:** confirmed authorised test participation, compatible hardware/decoder documentation and genuine reception evidence. Do not treat CAP-style preview generation as satellite delivery.

The available work is complete for the evidence currently supplied. External capability completion remains conditional on those inputs; Phase 10 full/operational readiness remains false. Baseline analysis, conditional public-facility routes and local Exercise previews remain usable. Stop after this targeted Phase 10B audit; do not proceed automatically to another phase.
