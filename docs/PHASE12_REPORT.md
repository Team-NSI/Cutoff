# Phase 12 — final backend validation, stabilisation and demo readiness

Final validation date: **28 November 2026**, following the completed Phase 13A acquisition/analysis. This is the final planned backend phase, not a restart. **Baseline backend demo ready; disruptive real-data exercise and external/operational capabilities remain explicitly unavailable.**

## A. Starting state and preservation

Verified existing branch **backend** before work. The working tree already contained uncommitted Phase 11, Phase 10B, Copernicus and Phase 13A implementation/docs/manifest changes; these were retained. Initial suite: **356 passed, 0 failed**, 52.60 s. Initial fingerprint validation: **63 registered local files**. The entry snapshot captured **480 existing raw/processed/result files** and the exact manifest digest.

No branch switching, frontend editing, dependency installation, new dataset, Process request, inference call, model change, commit, merge or push occurred. Existing app source was not modified in this phase; changes are read-only validation tooling and documentation corrections/consolidation.

## B. Final validation and actual HTTP/offline evidence

Final full suite: **356 passed, 0 failed**, **53.35 s**. No tests were added to inflate counts; all existing 356 remain passing. Full command: `conda run -n cutoff python -m pytest backend/tests -v`.

All **63 registered local-file SHA-256 checksums** verify. Registry bytes are unchanged. All **480 entry-snapshot files** retain hashes **and nanosecond mtimes**, including the original network/exposure inputs/outputs, satellite sources and prior simulations/plans/previews. No previous analytical generation or raw input was overwritten.

The requested command was executed on loopback port 8000:

```sh
conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

For this verification, temporary `sitecustomize` instrumentation additionally blocked nonloopback **Python socket/DNS** calls and set acquisition credential environment variables to empty. The application loaded normally and the complete existing workflow passed with **zero external socket/DNS attempts**. This is application-process instrumentation, not an OS firewall or a claim about unrelated frontend/native software. Acquisition-related request ledgers/artifacts are unchanged: **zero new Sentinel Hub Process calls**.

**104 actual HTTP requests** passed expected statuses: **95×200, 4×422, 3×404, 1×409, 1×400**. Coverage includes health/versioned health, exact OpenAPI, aggregate/dataset metadata/status, preprocessing/report, scenario and historical exposure/weather, baseline simulation and layers, impact/summary/cells, draft/evidence, public facilities/layers/accessibility/conditional route, Galileo status and local Exercise preview, plus all satellite JSON paths and seven PNGs. Invalid timestamps/IDs/anchors/pagination/preview names, unverified emergency-purpose routing and denied CORS produce the intended errors rather than 500s. This is actual Uvicorn verification, not only TestClient.

CORS succeeded for `localhost` and `127.0.0.1` on **5173 and 3000**, credentials disabled; an unapproved HTTPS origin was denied. All **1,559 inspected GeoJSON geometries** were valid/nonempty, with longitude/latitude ranges; stable IDs and scientific styling fields remained present. Every JSON response tested serialized with `allow_nan=False`, with no exposed absolute home/interpreter paths or acquisition credentials. The actual schema exactly matches the existing **49-operation** OpenAPI export; not every possible input combination was exhaustively exercised.

The temporary server received SIGINT and logged **Application shutdown complete / Finished server process**. It is no longer running. Backend offline operation is verified; browser rendering, basemap/CDN access and the whole frontend offline experience are not.

## C. Independent Sentinel-1 verification

Current comparison ID dynamically resolved as **`1d512d8d7ef4a13c62c741f1`**. Exact catalogue/returned identities are:

| Role | Verified source product |
| --- | --- |
| before | `S1A_IW_GRDH_1SDV_20251217T044158_20251217T044223_062350_07CF10_7874_COG.SAFE` |
| after | `S1A_IW_GRDH_1SDV_20251229T044156_20251229T044221_062525_07D5DB_0D84_COG.SAFE` |

The genuine source observations remain **17 Dec 2025 04:41:58 UTC / 29 Dec 2025 04:41:56 UTC**, Sentinel-1A IW, VV/VH, descending relative orbit 153. Each source is 200×200×3 Float32 **EPSG:32634** (~10.874974 m output spacing), gamma0 terrain linear power, orthorectified with COPERNICUS_30/oversampling 2, no speckle filtering, NEAREST provider upsampling. Exact source hashes/sizes, dates, masks and returned product IDs were independently checked against the local immutable raster/metadata bytes. Source TIFFs are **281,151 / 280,072 bytes**; no new OAuth/catalogue/Process access was required. Historic successful acquisition PUs remain reported 1.0172526344831567, not new usage or account balance.

The read-only numerical verifier recomputed from source rasters rather than accepting summary numbers: masked linear-power bilinear warp, nearest validity, identical original EPSG:3067 bounds and affine, 200×200 / 10 m target grid, finite positive common VV/VH coverage and circular pixel-centre AOI. Saved before/after aligned rasters match the recomputed values exactly; signed/absolute TIFF bands match after Float32 serialization; NoData stays excluded. No invalid zero entered interpolation. Positive power uses `10*log10`; after minus before defines signed change.

Actual coverage: **30331** overlapping pixels out of **31372** circular samples (**96.681754%**); before valid **30973**, after **30695**; full grid 40,000, excluded/outside common overlap **9669**.

| Signed change statistic (dB) | VV | VH |
| --- | --- | --- |
| Minimum | -16.408097018 | -23.796901004 |
| Maximum | 16.288618503 | 20.612370377 |
| Mean | -1.076044067 | -1.791790032 |
| Median | -1.224007733 | -1.811790250 |
| Population standard deviation | 3.255102771 | 3.171542565 |
| Percentile 5 | -6.096450294 | -6.835804692 |
| Percentile 25 | -3.224279224 | -3.767704200 |
| Percentile 75 | 0.883170406 | 0.179881667 |
| Percentile 95 | 4.541691012 | 3.334472812 |

Absolute mean changes remain **2.724813423 / 2.879047751 dB** (VV/VH). All **209 road references** were independently rechecked against physical road geometries: **200** with radar samples, **9** explicitly unavailable; **50 m** pixel-centre buffer statistics and denominators match, without dropping roads or altering exposure. Independent computations found **no numerical discrepancies** against current artifacts/Phase 13A results.

All seven PNGs passed checksum/readability verification. Existing pooled before/after ranges and symmetric signed-change ranges were recomputed and match metadata; source plot code/bytes remain unchanged from visual QA. Missing/excluded intensity/change pixels are magenta, distinct from near-zero delta; overlap uses explicit black/white validity. These are **labeled engineering figures, not georeferenced overlays**. Road observations are EPSG:4326 longitude/latitude GeoJSON. Preview names/URLs, geobounds and units are in the satellite guide and actual responses. There is no unrestricted raster download or raster tile endpoint.

Offline persisted satellite revalidation/reuse was timed three times with all socket access blocked and no credentials: **0.659895, 0.219737, 0.231352 s**. It reused the same generation and preserved bytes/mtimes. Fresh independent numerical verification took **0.816977 s** including **0.094395 s** for registered checksums on this machine. These are local processing/reuse times, not HTTP latency or new imagery generation.

## D. Core baseline results and disruptive gate

| Verified identity | Actual value |
| --- | --- |
| Scenario | `hannes_2025` |
| Observation timestamp | `2025-12-27T22:00:00Z` |
| Baseline simulation | `sim_9cd6f4f7e4a23796bccc3e329e025b6f` |
| Impact | `impact_081be99aecd63435708fb8e671f8e1df` |
| Preparedness draft | `plan_3e2dca7d0c14acc576bb514af5cec9e5` |
| Public facility | `facility_06d6d0c8ef6681716e29a507` — Soljan lastentalo |
| Analytical origin | `10594938758` |
| Exercise preview | `preview_8449a87fc85922069c670825ab58ad97` |

Returned IDs successfully drove the corresponding next stage and evidence/layer retrieval. The fixed satellite pair/comparison IDs match its acquisition metadata and road-layer source IDs, independently of simulation/plan identity. No old report ID was hardcoded into production responses or into source selection.

Baseline: no hypothetical road changes, no lost ordered reachability, **zero newly lost estimated population**. Full-cell included estimate **3035.060692461**, associated **2912.451371051**, unassociated **122.609321410**; **355 cells / 320 associated / 35 unassociated**. Population conservation difference **0**, tolerance 1e-9. Area-weighted sensitivity remains a separate **2757.984719425** estimate. These are 2020 GHSL estimates, not exact residents or verified isolated people.

Preparedness stayed **draft**, recommendations/evidence identities matched; generation is local deterministic rules/templates and did not call an inference service. Public facilities remain **10 / 8 associated / 2 unmatched / 0 verified emergency destinations**. Actual outbound baseline/scenario distance to the selected associated public node was **1552.948866 m**, difference zero. No physical entrance, travel permission, current readiness/capacity or safe passage was inferred.

The matching warning preview stayed **Exercise / Private / not official / not transmitted / not satellite-received**, unknown severity/urgency/certainty. Galileo participation remains unknown; independent OSNMA and actual EWSS remain unavailable.

No explicitly approved disruptive real-data exercise was found in scenario inputs or validated saved simulations. No one was fabricated or selected from radar/high-exposure roads. Consequently disruptive real-data end-to-end demonstration remains **outstanding**. The runbook contains the exact existing request contract and the required operator-supplied physical IDs, reasons, timestamp and explicit hypothetical/approval scope. Software tests of synthetic disruptions do not establish a demonstrated real-data exercise.

## E. Actual performance and low-risk stabilisation decisions

Context: **macOS-26.6.2-arm64-arm-64bit**, Python **3.12.16**, single Uvicorn process, local sequential persistent requests Session (`trust_env=False`). `perf_counter` surrounds HTTP request/response transfer, excluding subsequent JSON parsing. All three later samples are retained below; warm caches/OS state and this machine affect timings. POST samples use identical already-persisted deterministic inputs, **not fresh cold analytical generation**. First-observed means the first same-path request seen during this run; “—” means that exact query URL had no earlier pre-benchmark sample. No concurrent-load benchmark is claimed.

| Operation | First observed HTTP (ms) | Three later samples (ms) | Repeated median (ms) |
| --- | --- | --- | --- |
| health | 19.070 | 0.877, 0.629, 0.590 | 0.629 |
| aggregate_status | 2644.474 | 2268.758, 2255.491, 2259.817 | 2259.817 |
| scenarios | 439.994 | 419.906, 420.793, 415.992 | 419.906 |
| exposure_summary | 219.426 | 211.445, 211.524, 214.922 | 211.524 |
| exposure_layers_2 | — | 632.189, 690.953, 672.718 | 672.718 |
| satellite_summary | 54.695 | 61.710, 52.211, 53.968 | 53.968 |
| satellite_preview | 54.586 | 53.493, 52.828, 52.282 | 52.828 |
| satellite_roads_2 | — | 57.306, 56.209, 57.823 | 57.306 |
| simulation_persisted_POST | 1300.669 | 1303.974, 1294.029, 1364.210 | 1303.974 |
| impact_persisted_POST | 237.867 | 224.565, 178.617, 189.671 | 189.671 |
| preparedness_persisted_POST | 105.801 | 67.066, 64.104, 63.628 | 64.104 |
| public_facilities | 168.557 | 170.081, 211.728, 165.442 | 170.081 |
| conditional_route | 276.098 | 273.369, 264.033, 310.892 | 273.369 |
| exercise_preview | 9.067 | 9.133, 7.831, 7.613 | 7.831 |


Bottlenecks are repeated aggregate integrity/status composition (~2.26 s), persisted simulation POST (~1.30 s) and exposure layer retrieval (~0.67 s for two features). Satellite summary/PNG reads are ~54/53 ms, and local cached analysis reuse ~0.23 s median. These latencies do not block the intended sequential demo. Runbook guidance is to preflight once, poll status deliberately (for example 10 s/on selection changes), retain IDs and show loading states. No checksum validation was weakened and no database/queue/cache architecture was introduced merely to improve figures.

## F. Corrections and scientific accuracy audit

**No functional application defect was found requiring an API/model change. No production app code was edited and no new capabilities were added.** Necessary documentation corrections: DATA_SOURCES' old “facilities/Sentinel-1 pending” row and “no simulation pipeline implemented” statement were stale; they now distinguish current availability from the conservative legacy dataset-level `simulation_ready` flag. README's current-state/freeze and older scaffold-plan labels were clarified. Historical phase reports are retained as historical results.

Scientific statements were checked across source metadata, API warnings and handover docs: historical FMI observation vs forecast/spatial wind field; unavailable snow/gust direction; relative uncalibrated exposure vs failure probability; missing heights vs imputation; radar intensity vs damage/causation; post-event temporal leakage; hypothetical closures vs observed history; structural connectivity vs community isolation/external routes; fractional GHSL/association vs exact residents/physical access/vulnerability; local deterministic drafts vs operational authority/GDPR claims; ordinary public facility vs verified emergency destination; unverified mode/safe routing; receiver visibility vs fix use/OSNMA/full-position authentication; and local Exercise JSON vs actual warning delivery. Limits remain visible. No model thresholds changed to create dramatic results.

Created two verification CLIs: `scripts/validate_backend_artifacts.py` (read-only fingerprint and independent satellite recomputation), `scripts/verify_final_backend.py` (loopback full workflow/errors/CORS/performance). They reuse existing services/HTTP contracts and dependencies. Validation tooling is not an application orchestration endpoint. New documentation: this report, DEMO_RUNBOOK.md, FINAL_PROJECT_FACTS.md and HANDOVER_INVENTORY.md. Existing README, AGENTS, DATA_SOURCES and frontend/satellite guides receive final handover links/corrections. Existing API schemas/models/router/analysis and acquisition code are untouched in this phase.

## G. Final deliverables / hygiene

- [Demo runbook](DEMO_RUNBOOK.md): exact startup, sequence, IDs, disrupted-exercise gate, recovery, offline fallback.
- [Final project fact sheet](FINAL_PROJECT_FACTS.md): verified source dates/providers/coverage, current results, capability classification and Q&A limits.
- [Frontend integration](FRONTEND_INTEGRATION.md) and [satellite guide](SENTINEL1_OBSERVATIONS.md): five-stage sequence, independent observations, schemas/units/bounds/preview/state handling.
- [Current OpenAPI](openapi.json), [API inventory](API_INVENTORY.md), [machine inventory](api_inventory.json): **49 operations**, equal to actual server schema.
- Actual [API examples](../data/results/integration/phase12_20261128T124932631725Z/api_examples.json), [readiness](../data/results/integration/phase12_20261128T124932631725Z/readiness.json), [performance](../data/results/integration/phase12_20261128T124932631725Z/performance.json), [verification](../data/results/integration/phase12_20261128T124932631725Z/verification.json), [independent satellite checks](../data/results/integration/phase12_20261128T124932631725Z/satellite_independent_verification.json), [hygiene](../data/results/integration/phase12_20261128T124932631725Z/hygiene.json).
- [Handover inventory](HANDOVER_INVENTORY.md) and [registered-file machine list](../data/results/integration/phase12_20261128T124932631725Z/handover_inventory.json): ignored reproducibility dependencies, sizes and copy considerations.

`.env` remains ignored/untracked; no known client credential value was found in tracked files, final examples or logs. Token-shaped bearer/JWT checks of examples found none. Source requests/diagnostics retain sanitisation; no secret values are printed in reports. Ignore rules are unchanged. Data trees measured about **199.673 MiB** before final metadata copies; largest measured example file ~13.071 MiB. No data/caches were removed, committed or uploaded. Git alone excludes most application data; preserve the exact working tree plus data dependencies and attribution. Nanosecond mtime/source-byte fingerprints create a documented transfer/revalidation consideration; no local metadata was changed to bypass it.

## H. Final readiness assessment

| Capability | Final status |
| --- | --- |
| Backend baseline demonstration | **Ready**, actually executed offline over HTTP |
| Approved disruptive real-data demonstration | **Outstanding** — no supplied approved assumptions |
| Copernicus integration | Acquired real TCD/GHSL/Sentinel-1 and past authenticated retrieval verified; local demo ready; fresh OAuth/quota not retested |
| Sentinel-1 observations | **Ready for exploratory display**, independently verified; no damage validation |
| Environmental exposure | **Ready**, relative historical context; unchanged |
| Population impact | **Ready for model estimates**, baseline conservation/direction verified |
| Preparedness | **Ready for local draft demonstration**, human review required |
| Public facilities and associations | **Ready for public-listing assessment**, not emergency designation |
| Conditional routing | **Ready for bounded-model authority assessment**, permissions/access/safety unverified |
| Verified emergency destination | **Unavailable**, no current official evidence |
| Genuine Galileo evidence | **Unavailable**, no supplied genuine receiver log/parser |
| Independent OSNMA verification | **Not implemented** |
| Warning exercise preview | **Ready, local Exercise only** |
| Actual EWSS delivery | **Not implemented** |
| Actual frontend rendering/integration | **Not verified**; separate team check |
| Verified operational emergency readiness | **Not established** |

The aggregate endpoint already separates software/data/demo/operational interpretation per capability. Satellite acquisition availability is its `data_available` field; analysis readiness is its `demonstration_ready` field, with direct `/satellite/status` exposing both. No unavailable flag was changed just to complete this phase.

## I. Genuine remaining issues by priority

**Before the intended full demonstration:** the frontend team must genuinely connect/render the browser and maps, verify selected-ID refresh/error states and confirm basemap/CDN availability. Supply separately approved explicit defensive availability assumptions only if a disruptive real-data segment is part of the intended demonstration; otherwise state it is outstanding and use the verified baseline. Package the actual uncommitted source snapshot and ignored local data; a fresh Git HEAD checkout is insufficient. Preflight CORS, local paths and validation-current state after transfer.

**External data/hardware dependencies:** officially shareable/current emergency designation/open/readiness/capacity evidence; genuine supported Galileo receiver/fix/authentication evidence; any separately approved independent OSNMA implementation and authorised EWSS hardware/test/delivery infrastructure. They are not blockers for an honestly labelled baseline analysis demo, but are blockers to claiming those capabilities.

**Post-hackathon improvements:** independent damage/closure validation with environmental controls, historical network validation, georeferenced raster tile serving if needed, portable timestamp-aware handover/revalidation tooling, production authentication/authorisation/privacy assessment, and load/performance work if requirements justify it. No such expansion was implemented now.

## J. Repository state and stop

Branch remains **backend**. Existing uncommitted implementation/data manifest changes are preserved; only the final validation tools/docs described above were added/updated in this phase. All source/raw/model/Sentinel-1 artifacts remain intact. No new Process requests, frontend edits, dependency installs, external inference, commits, merges or pushes. No broad deployment or external message was sent. **Scope frozen after Phase 12.**
