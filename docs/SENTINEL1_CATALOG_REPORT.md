# CDSE Sentinel-1 authentication and catalogue check

Executed 28 November 2026 on `backend`. Both `CDSE_CLIENT_ID` and `CDSE_CLIENT_SECRET` are configured in the ignored, untracked local `.env`; no values or tokens are printed or persisted. OAuth client-credentials authentication and one complete Catalog search returned HTTP 200. The initial sandbox connection was blocked; the scoped network run succeeded. No imagery/Process request was issued, no model/registry data changed, and earlier uncommitted work was preserved.

## Actual scope and results

The existing 1 km Pirkkala buffer (23.645 E, 61.465 N) was built in EPSG:3067 and submitted as a longitude/latitude polygon. Search interval: `2025-12-12T00:00:00Z/2026-01-13T00:00:00Z`. This wider window finds same-geometry repeats around the 27–28 December event. Event dates in Europe/Helsinki correspond to the half-open UTC interval `[2025-12-26T22:00:00Z, 2025-12-28T22:00:00Z)`. Catalogue acquisition starts, not publication dates, are shown below.

**31 STAC items / one page**, all footprints fully cover the circular AOI when checked in EPSG:3067. Footprint coverage does not prove valid imagery at every pixel. STAC reports platform, orbit direction, absolute/relative orbit, mode, polarizations, spacing and nominal resolution. Raw metadata retains full footprints, product IDs and source paths. Source byte sizes and per-pixel incidence angles are not supplied in these records.

| UTC acquisition | Platform | Mode / polarizations | Direction / relative orbit | Product identifier |
| --- | --- | --- | --- | --- |
| 2025-12-14T05:05:22Z | sentinel-1c | EW / HH+HV | descending / 22 | `S1C_EW_GRDM_1SDH_20251214T050522_20251214T050622_005443_00AD5B_136D_COG.SAFE` |
| 2025-12-15T04:58:17Z | sentinel-1a | IW / VV+VH | descending / 124 | `S1A_IW_GRDH_1SDV_20251215T045817_20251215T045842_062321_07CDF3_94E0_COG.SAFE` |
| 2025-12-16T04:48:59Z | sentinel-1c | EW / HH+HV | descending / 51 | `S1C_EW_GRDM_1SDH_20251216T044859_20251216T044959_005472_00AE5E_EF7A_COG.SAFE` |
| 2025-12-16T16:04:28Z | sentinel-1c | EW / HH+HV | ascending / 58 | `S1C_EW_GRDM_1SDH_20251216T160428_20251216T160528_005479_00AE98_690B_COG.SAFE` |
| 2025-12-17T04:41:58Z | sentinel-1a | IW / VV+VH | descending / 153 | `S1A_IW_GRDH_1SDV_20251217T044158_20251217T044223_062350_07CF10_7874_COG.SAFE` |
| 2025-12-17T15:57:19Z | sentinel-1a | IW / VV+VH | ascending / 160 | `S1A_IW_GRDH_1SDV_20251217T155719_20251217T155744_062357_07CF53_C301_COG.SAFE` |
| 2025-12-21T04:57:11Z | sentinel-1c | EW / HH+HV | descending / 124 | `S1C_EW_GRDM_1SDH_20251221T045711_20251221T045811_005545_00B0D6_A08C_COG.SAFE` |
| 2025-12-21T16:12:24Z | sentinel-1c | EW / HH+HV | ascending / 131 | `S1C_EW_GRDM_1SDH_20251221T161224_20251221T161324_005552_00B119_CD9E_COG.SAFE` |
| 2025-12-22T04:50:04Z | sentinel-1a | IW / VV+VH | descending / 51 | `S1A_IW_GRDH_1SDV_20251222T045004_20251222T045029_062423_07D1E4_4F1D_COG.SAFE` |
| 2025-12-22T16:05:37Z | sentinel-1a | IW / VV+VH | ascending / 58 | `S1A_IW_GRDH_1SDV_20251222T160537_20251222T160602_062430_07D22F_1A45_COG.SAFE` |
| 2025-12-23T04:40:51Z | sentinel-1c | EW / HH+HV | descending / 153 | `S1C_EW_GRDM_1SDH_20251223T044051_20251223T044151_005574_00B1E0_EF33_COG.SAFE` |
| 2025-12-26T05:05:21Z | sentinel-1c | EW / HH+HV | descending / 22 | `S1C_EW_GRDM_1SDH_20251226T050521_20251226T050621_005618_00B364_BF17_COG.SAFE` |
| 2025-12-27T04:58:15Z | sentinel-1a | IW / VV+VH | descending / 124 | `S1A_IW_GRDH_1SDV_20251227T045815_20251227T045840_062496_07D4C0_E4F7_COG.SAFE` |
| 2025-12-28T04:48:59Z | sentinel-1c | EW / HH+HV | descending / 51 | `S1C_EW_GRDM_1SDH_20251228T044859_20251228T044959_005647_00B464_0C0A_COG.SAFE` |
| 2025-12-28T16:04:28Z | sentinel-1c | EW / HH+HV | ascending / 58 | `S1C_EW_GRDM_1SDH_20251228T160428_20251228T160528_005654_00B49E_F8A2_COG.SAFE` |
| 2025-12-29T04:41:56Z | sentinel-1a | IW / VV+VH | descending / 153 | `S1A_IW_GRDH_1SDV_20251229T044156_20251229T044221_062525_07D5DB_0D84_COG.SAFE` |
| 2025-12-29T15:57:17Z | sentinel-1a | IW / VV+VH | ascending / 160 | `S1A_IW_GRDH_1SDV_20251229T155717_20251229T155742_062532_07D61A_7152_COG.SAFE` |
| 2025-12-30T15:48:08Z | sentinel-1c | EW / HH+HV | ascending / 87 | `S1C_EW_GRDM_1SDH_20251230T154808_20251230T154908_005683_00B5A3_C800_COG.SAFE` |
| 2026-01-02T04:57:10Z | sentinel-1c | EW / HH+HV | descending / 124 | `S1C_EW_GRDM_1SDH_20260102T045710_20260102T045810_005720_00B6D9_2817_COG.SAFE` |
| 2026-01-02T16:12:24Z | sentinel-1c | EW / HH+HV | ascending / 131 | `S1C_EW_GRDM_1SDH_20260102T161224_20260102T161324_005727_00B71E_BF26_COG.SAFE` |
| 2026-01-03T04:50:03Z | sentinel-1a | IW / VV+VH | descending / 51 | `S1A_IW_GRDH_1SDV_20260103T045003_20260103T045028_062598_07D8A7_81EE_COG.SAFE` |
| 2026-01-03T16:05:36Z | sentinel-1a | IW / VV+VH | ascending / 58 | `S1A_IW_GRDH_1SDV_20260103T160536_20260103T160601_062605_07D8F1_597E_COG.SAFE` |
| 2026-01-04T04:40:50Z | sentinel-1c | EW / HH+HV | descending / 153 | `S1C_EW_GRDM_1SDH_20260104T044050_20260104T044150_005749_00B7E4_9A15_COG.SAFE` |
| 2026-01-04T15:56:19Z | sentinel-1c | EW / HH+HV | ascending / 160 | `S1C_EW_GRDM_1SDH_20260104T155619_20260104T155719_005756_00B823_7491_COG.SAFE` |
| 2026-01-07T05:05:21Z | sentinel-1c | EW / HH+HV | descending / 22 | `S1C_EW_GRDM_1SDH_20260107T050521_20260107T050621_005793_00B96A_2DF8_COG.SAFE` |
| 2026-01-08T04:58:14Z | sentinel-1a | IW / VV+VH | descending / 124 | `S1A_IW_GRDH_1SDV_20260108T045814_20260108T045839_062671_07DB7E_FF45_COG.SAFE` |
| 2026-01-09T04:48:58Z | sentinel-1c | EW / HH+HV | descending / 51 | `S1C_EW_GRDM_1SDH_20260109T044858_20260109T044958_005822_00BA6F_4345_COG.SAFE` |
| 2026-01-09T16:04:27Z | sentinel-1c | EW / HH+HV | ascending / 58 | `S1C_EW_GRDM_1SDH_20260109T160427_20260109T160527_005829_00BAA8_A2CE_COG.SAFE` |
| 2026-01-10T04:41:55Z | sentinel-1a | IW / VV+VH | descending / 153 | `S1A_IW_GRDH_1SDV_20260110T044155_20260110T044220_062700_07DC97_6E54_COG.SAFE` |
| 2026-01-10T15:57:16Z | sentinel-1a | IW / VV+VH | ascending / 160 | `S1A_IW_GRDH_1SDV_20260110T155716_20260110T155741_062707_07DCD1_2D65_COG.SAFE` |
| 2026-01-11T15:48:07Z | sentinel-1c | EW / HH+HV | ascending / 87 | `S1C_EW_GRDM_1SDH_20260111T154807_20260111T154907_005858_00BBBF_E661_COG.SAFE` |

IW entries have 10 m pixel spacing but catalogue nominal range/azimuth resolution is 20/22 m; these are different concepts. EW entries have 40 m spacing and nominal 93/87 m resolution. EW HH/HV must not be substituted into an IW VV/VH pair, even with the same relative orbit number.

## Comparable candidate pairs

Grouped by identical platform, mode, direction, relative orbit, polarizations and spacing; nearest strictly-before and strictly-after observations selected within each group. No acquisitions during the configured event are silently treated as pre-event. All candidates have full AOI footprint coverage. Full pair records and individual footprint bounding boxes are in `analysis.json`.

| Before UTC | After UTC | Platform / mode | Direction / relative orbit | Polarizations |
| --- | --- | --- | --- | --- |
| 2025-12-17T04:41:58Z | 2025-12-29T04:41:56Z | sentinel-1a / IW | descending / 153 | VV+VH |
| 2025-12-17T15:57:19Z | 2025-12-29T15:57:17Z | sentinel-1a / IW | ascending / 160 | VV+VH |
| 2025-12-22T04:50:04Z | 2026-01-03T04:50:03Z | sentinel-1a / IW | descending / 51 | VV+VH |
| 2025-12-22T16:05:37Z | 2026-01-03T16:05:36Z | sentinel-1a / IW | ascending / 58 | VV+VH |
| 2025-12-15T04:58:17Z | 2026-01-08T04:58:14Z | sentinel-1a / IW | descending / 124 | VV+VH |
| 2025-12-21T04:57:11Z | 2026-01-02T04:57:10Z | sentinel-1c / EW | descending / 124 | HH+HV |
| 2025-12-21T16:12:24Z | 2026-01-02T16:12:24Z | sentinel-1c / EW | ascending / 131 | HH+HV |
| 2025-12-23T04:40:51Z | 2026-01-04T04:40:50Z | sentinel-1c / EW | descending / 153 | HH+HV |
| 2025-12-26T05:05:21Z | 2026-01-07T05:05:21Z | sentinel-1c / EW | descending / 22 | HH+HV |
| 2025-12-16T04:48:59Z | 2026-01-09T04:48:58Z | sentinel-1c / EW | descending / 51 | HH+HV |
| 2025-12-16T16:04:28Z | 2026-01-09T16:04:27Z | sentinel-1c / EW | ascending / 58 | HH+HV |

Recommended initial option: **Sentinel-1A IW descending orbit 153, 17 December 04:41:58Z → 29 December 04:41:56Z**, VV/VH. Ascending orbit 160, 17 December 15:57:19Z → 29 December 15:57:17Z, is a separate useful viewing geometry, not an interchangeable mosaic. Their exact product IDs are listed above and in the machine report. The 27 December 04:58:15Z IW observation is within the event interval; relative orbit 124's strict bracketing pair is 15 December → 8 January, with a longer confounding interval.

These are metadata-compatible options, not proven pixel-level comparability. Match calibration/backscatter, DEM, orthorectification, grid alignment, interpolation and any speckle filtering; inspect masks, incidence angles and image quality after approved retrieval. Same orbit does not remove changes due to moisture, freeze/thaw, snow, vegetation or speckle. GRD intensity cannot provide SLC interferometric coherence, confirm road damage, validate closures or isolate storm causation. The exposure model is unchanged.

## Proposed acquisition budget — approval required before execution

For the recommended two scenes only: common EPSG:3067 2 km × 2 km bounding square, 10 m grid, **200 × 200 pixels**, VV/VH plus dataMask as Float32. Uncompressed payload is **480,000 bytes per scene / 960,000 bytes total** (~0.916 MiB), excluding TIFF headers. Compressed transfer is unknown. Proposed download stop limit: **4 MiB total**. Full source products are not requested and their sizes remain unknown.

Use terrain-corrected gamma0, orthorectification and the same Copernicus 30 m DEM, initially without speckle filtering. [Official PU rules](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Overview/ProcessingUnit.html) give the planning estimate `2 × (200×200 / 512²) × (2/3) × 2 × 2.5 = 1.0173 PU` for two single-sample requests: VV/VH counted, dataMask excluded, Float32 multiplier 2, terrain correction multiplier 2.5 (includes orthorectification). Reserve **4 PU**, not a claimed measured debit; filtering/extra inputs/retries can change cost. This single 32-day tiny-AOI catalogue request is estimated around 0.02 PU under the documented area/time minima, not a measured account charge.

[Published public-service limits](https://documentation.dataspace.copernicus.eu/Quotas.html) list 10,000 PU/month and 300 PU/minute for Sentinel Hub. The account's tier, remaining quota and processing entitlement were **not queried or verified**. Successful OAuth/Catalog access does not prove Process access or image quality. Confirm the account dashboard before approved processing.

## Reproduction and next step

```sh
conda run -n cutoff python -m scripts.check_sentinel1_catalog
```

The CLI reads the two named environment variables or ignored `.env`, uses fixed official OAuth/Catalog endpoints, suppresses provider error bodies, rejects redirects, paginates with a ten-page bound and persists public catalogue metadata only. Token response and authenticated headers stay in memory. Missing variables produce a names-only error. No token caching, imagery endpoint, download function, frontend endpoint or exposure change was added. Requests/python-dotenv reuse installed dependencies; no installation is needed.

Official [authentication](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Overview/Authentication.html), [Catalog](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Catalog.html) and [S1 GRD](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S1GRD.html) references were inspected. Current catalogue endpoint is `https://sh.dataspace.copernicus.eu/catalog/v1/search`; token endpoint is `https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token`.

Next implementation step, after explicit approval of exact pair and bounds: implement a separate bounded Process retrieval with acquisition-time/orbit/polarization restrictions, verify returned scene metadata matches selected product IDs, retain source provenance/checksums and masks, and validate alignment/coverage before any exploratory comparison. Do not silently mosaic other dates or infer damage. No acquisition is approved by this report.

Actual local outputs: [data/results/catalog_checks/20261128T120050281427Z/catalog.json](../data/results/catalog_checks/20261128T120050281427Z/catalog.json) and [analysis.json](../data/results/catalog_checks/20261128T120050281427Z/analysis.json). These versioned outputs are ignored by Git; this repository report preserves the actual acquisition identities. **44 registered local-file checksums verified.**


## Validation and files

Full backend suite: **329 passed, 0 failed** (327 preserved + 2 focused metadata-client tests), 37.97 s. Tests cover sanitized provider errors and bounded fixed-endpoint pagination without live authentication. All 44 registered file checksums verify; registry bytes are unchanged. Actual successful OAuth and catalogue responses establish access independently of mocks. Credential values were checked absent from the new source/report/output files; no access token was persisted. `.env` remains ignored and untracked.

Created `scripts/check_sentinel1_catalog.py`, `backend/tests/test_sentinel1_catalog.py` and this report; added empty optional credential entries to `.env.example`. Earlier modified/untracked Phase 11/10B files are preserved. No application API changes, imagery processing, frontend edits, new dependencies, commits, merges or pushes. Stopped before imagery retrieval.
