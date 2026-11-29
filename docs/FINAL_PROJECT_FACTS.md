# Final project facts — verified prototype, not operational certification

## Phase 14 additions

The current prepared source is an integrated React/Vite/Cesium and FastAPI prototype, not yet committed/pushed. Eight analytical source families include FINPOS; Statistics Finland supplies an additional presentation-only municipality catalog. The existing analytical values below remain unchanged. Actual FINPOS results:

| Dataset | Records | Unique IDs | Analysis UTC | Epochs | Visible min / mean / max | Mean PDOP | Mean HDOP |
| --- | --- | --- | --- | --- | --- | --- | --- |
| historical | 371 | 28 | 2025-12-27T20:00:00Z → 2025-12-27T23:00:00Z | 181 | 5 / 8.066298 / 9 | 2.592225 | 1.056537 |
| recent | 351 | 30 | 2026-11-27T10:00:00Z → 2026-11-27T11:00:00Z | 61 | 7 / 7.868852 / 9 | 2.344871 | 1.192834 |

Both analysis windows use 60-second steps and a 10° mask; DOP is dimensionless. Modelled geometry is not observed signal reception, measured accuracy, a receiver fix or independently validated operational navigation. No genuine receiver observations, OSNMA, verified emergency destination or actual EWSS delivery is supplied. FINPOS reuse permission is not established.

Current evidence: 368 backend tests, 74 checksums, 24 frontend tests, production build success, 59 actual backend HTTP checks + 6 frontend resources and 13 actual-response frontend-parser checks. Native Chrome entry/workspace rendered; deeper browser workflow/console verification remains incomplete. Previous Phase 12 evidence below is retained as historical validation, not a new claim that Phase 14 is published.

Verified **28 November 2026**. CutOff Rehearse is a backend prototype for municipal preparedness/infrastructure analysts to inspect historical environmental evidence and rehearse explicitly assumed road-availability changes and estimated accessibility consequences. Study area: **1 km radius around 23.645 E, 61.465 N, Pirkkala, Finland**; it is not all Pirkkala/Pirkanmaa. The application is not a validated storm-damage forecasting or emergency-dispatch system.

## Actual sources and roles

| Source / provider | Actual date/year and coverage | Role and boundary |
| --- | --- | --- |
| Sentinel-1A / Copernicus CDSE Sentinel Hub | 17 Dec 2025 04:41:58 UTC and 29 Dec 2025 04:41:56 UTC; IW, descending relative orbit 153, VV/VH; approved 2 km square clipped to original footprint; circular analysis AOI | Genuine retrospective gamma0-terrain backscatter; original EPSG:32634, local EPSG:3067. Two successful Process calls historically reported 1.017253 PU. No new calls in final validation. Not causal storm-damage proof. |
| Copernicus Tree Cover Density / CLMS–EEA, FMI-hosted copy | **2018**, native 10 m EPSG:3035; study area/road envelope plus documented 500 m acquisition margin | Actual cover percentage supporting a relative wind–vegetation index; not 2025 vegetation truth or failure probability. |
| GHSL GHS-POP / European Commission JRC | **2020 epoch, R2023A release**, native 100 m Mollweide ESRI:54009 regional tile/window | Fractional estimated people per native cell, not exact present-day residents or medical vulnerability. |
| FMI historical station observations | Station **101118** at 23.62256 E / 61.4194 N; local 26–28 Dec 2025 source observations, ten-minute interval | Gust/mean wind/direction/temperature context; event exposure uses local 27–28 Dec. Not forecasts or spatial wind fields. Snow observations remain missing/unavailable. |
| OpenStreetMap contributors, imported road graph | Original snapshot/retrieval date and travel filter **unknown**, not inferred from file timestamp; geographic extent approximately 23.626277–23.663728 E, 61.456012–61.471832 N | Directed road topology and physical references; not necessarily December 2025 roads or verified pedestrian permissions. |
| Luke / Natural Resources Institute Finland MS-NFI | **2023**, native 16 m EPSG:3067, source heights in dm, regional bounded window | Supporting height converted to metres with masks; special missing/excluded codes remain distinct. Not used/imputed in primary exposure score. |
| LIPAS / University of Jyväskylä | Public response retrieved **28 Nov 2026**, within 1.5 km of the existing centre; original provider modification times lack timezone | 82 source records, ten conservatively selected municipal indoor public listings. Existence/type only; no verified emergency designation/current readiness/opening/capacity. |

The preserved raw Overpass cache reports `timestamp_osm_base=2026-11-27T13:07:19Z`; this does not establish the imported graph's original request/retrieval/filter or a December 2025 network snapshot.

Source terms/attribution and exact URLs are in `data/manifest.json`, [DATA_SOURCES.md](DATA_SOURCES.md), and the source sidecars. OSM ODbL, GHSL/FMI/Luke CC BY 4.0, LIPAS CC BY 4.0, Copernicus Sentinel legal notice and CLMS full/free/open terms are retained distinctly. No blanket invented licence applies to all data.

## Verified analytical results

- Network: **183 nodes / 368 directed edges / 209 physical references**, 42 heuristic boundary-adjacent candidates; current baseline is strongly connected within this limited extract. Physical references are geometry/OSM-supported, not surveyed infrastructure assets.
- Population: **355 included full cells**, **3035.060692461** estimated people; **320 associated cells / 2912.451371051**, **35 unassociated / 122.609321410**. Conservation difference **0**, tolerance 1e-9. Separate uniform-within-cell area-weighted estimate **2757.984719425**; it is not exact spatial allocation.
- Exposure: `100 × clip(observed_gust/35, 0, 1) × mean_valid_tree_cover/100`. Fixed positive peak-event empirical tertile classes; valid zero/unavailable separate. Actual event peak gust is **20.4 m/s at 27 Dec 2025 22:00 UTC**. Mean wind and ordinary direction are separate; gust direction and missing snow are not inferred. Height never changes the primary score.
- Sentinel-1: comparison **`1d512d8d7ef4a13c62c741f1`**, **30331** valid joint pixels / **31372** circular samples (**96.681754%**). Both 200×200 delivery grids align in EPSG:32634; reprojection produces aligned EPSG:3067 10 m analytical grids. Pixel spacing is not native resolution.
- Radar signed delta means: **VV -1.076044067 dB**, **VH -1.791790032 dB**; medians **-1.224007733 / -1.811790250 dB**. These are descriptive intensity differences, not damage effects or probabilities.
- Road corridors: all **209** references retained at **50 m** buffer; **200** have radar samples, **9** unavailable. Shared corridor pixels are not independent observations.
- Simulation: explicit hypothetical availability assumptions, directed reachability and keyed-edge distance comparisons. Only the **real-data baseline** is demonstrated; an approved disruptive real-data exercise remains outstanding. No observed Hannes closures are fabricated.
- Preparedness: **ten deterministic rules A–J** and controlled evidence-backed templates; this baseline generated **7** recommendations, draft review status. No local/external LLM, inference API or keys. Human review is demonstration-only and unauthenticated, not official authority or GDPR certification.
- Public facilities: **10 listings / 8 associated / 2 unmatched / 0 verified emergency destinations**. Example Soljan lastentalo (`facility_06d6d0c8ef6681716e29a507`) from analytical node `10594938758` has outbound baseline/scenario distance **1552.948866 m**, difference zero. Association does not verify entrances, access permissions or safety.
- Warning preview: `preview_8449a87fc85922069c670825ab58ad97`, **Exercise / Private / not official / not transmitted / not satellite-received**. Actual EWSS transport is absent.

## Engineering evidence

**356 tests passed**, both initial and final suites; no tests added merely to increase count. **63 registered local-file SHA-256 checksums** verify; all **480** pre-existing data/result files retain hashes/mtimes and registry bytes are unchanged. **104 actual Uvicorn HTTP requests**, 1,559 valid geographic geometries checked, all critical endpoint groups and seven PNGs verified, exact OpenAPI export **49 operations**, CORS for all four configured local origins verified. The temporary server shut down cleanly.

Server external Python socket/DNS calls were blocked, acquisition credentials disabled and **zero external attempts** observed. Ordinary baseline/weather/exposure/satellite/simulation/impact/preparedness/facility/route/Exercise flows worked locally; **zero additional Process calls**. Satellite grids, dB/absolute statistics, masks, road samples and display ranges were independently recomputed against raw bytes, not accepted solely from the saved summary. Local persisted satellite validation/reuse timings were 0.660, 0.220, 0.231 s. The complete frontend/basemap offline behavior was not verified.

Timing context: macOS-26.6.2-arm64-arm-64bit, Python 3.12.16, single local Uvicorn process and sequential persistent HTTP session; each operation has three later measurements. Repeated medians: health **0.629 ms**, status **2.260 s**, satellite summary **53.968 ms**, persisted-input simulation POST **1.304 s**. Not a concurrent-load or fresh cold-generation benchmark; see the final report for all samples.

## Capability classification for pitch/Q&A

| Classification | Actual capabilities |
| --- | --- |
| Implemented and verified for this bounded prototype | Local source validation, preprocessing, directed road model, historical exposure, baseline simulation, conserved population impact, deterministic draft advice, public-facility evidence/conditional routing, Sentinel-1 exploratory observations and seven PNGs/read-only APIs |
| Software interfaces/logic implemented but external evidence missing | Verified emergency-destination/current readiness and a real-data disruptive exercise demonstration; public listings alone do not satisfy the destination gate |
| Exercise preview only | Local CAP-style JSON and demonstration human review; no official alert approval or transport |
| Not implemented / unavailable | Genuine receiver ingestion/evidence, independent OSNMA verifier, actual EWSS delivery, production authentication/public deployment; no verified frontend rendering |

Galileo detection, use in a fix, receiver-reported navigation authentication and independent verification are distinct; browser coordinates prove none of them. OSNMA is not complete-position authentication. No receiver evidence has been supplied. No confirmed historical damage reconstruction, verified closure dataset, operational shelter guidance, current resident/medical vulnerability inference, guaranteed safe route or GDPR compliance is claimed. Post-event imagery never becomes pre-event preparedness input. Future capabilities must be presented as proposals, not demonstrated results.

[PHASE12_REPORT.md](PHASE12_REPORT.md) links the actual final response examples, measurements and machine verification. Use [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) for operations.
