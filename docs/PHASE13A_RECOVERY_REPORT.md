# Phase 13A Recovery — actual Process API diagnostics

## Actual result

On `backend`, exactly **one additional before-scene Process POST** was made, after successful OAuth and fresh exact-product catalogue verification. This is **two Process attempts including the original Phase 13A attempt**. **No after-scene request and no automatic retry.**

| Diagnostic | Actual result |
| --- | --- |
| HTTP status | **400 Bad Request** |
| Content-Type | `application/json` |
| Content-Length | `672` bytes |
| Actual received body | **672 bytes**, complete |
| Provider code | `COMMON_BAD_PAYLOAD` |
| Provider message | `Invalid request` |
| Invalid parameter | `input->bounds` |
| Specific violation | `Unsupported CRS value. Check supported values at https://docs.sentinel-hub.com/api/latest/api/process/crs/` |
| Processing-unit usage | **Not reported / unavailable**; no zero-charge claim |
| Request/correlation ID | Not present in captured response headers |
| Retry-After | Not present |
| Raster acquired / registered | **No / no** |

The provider rejects `http://www.opengis.net/def/crs/EPSG/0/3067`. Its [supported CRS list](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Process/Crs.html) does not include EPSG:3067. A projected-CRS example does not imply arbitrary EPSG support. This whitelist should have been checked before the controlled attempt. The actual response now identifies a concrete request-validation defect.

The recovery payload is byte-for-value equivalent as parsed JSON to the original quantitative payload. This is strong evidence that unsupported CRS was also the original request's likely blocker; the original HTTP status and quota debit remain **unknown**, rather than retroactively assigned this response's values. No evidence shows the original client mistook a successful image/archive for failure. The recovery was definitively a JSON HTTP error, not a TIFF/TAR decoding failure. Additional validation errors could still exist after CRS correction; no successful Process result is claimed.

## Original configuration and documentation audit

Exact selected product: `S1A_IW_GRDH_1SDV_20251217T044158_20251217T044223_062350_07CF10_7874_COG.SAFE`; catalogue start **17 December 2025 04:41:58 UTC**, Sentinel-1A, IW GRD, descending, relative orbit **153**, VV/VH. The actual fresh catalogue record is preserved separately; it is not imagery-acquisition provenance.

| Request element | Audited configuration |
| --- | --- |
| Endpoint / method | `https://sh.dataspace.copernicus.eu/process/v1`, POST |
| Authentication | OAuth2 client credentials; bearer token in memory only |
| HTTP headers | Explicit `Content-Type: application/json`, `Accept: application/x-tar`; Authorization never retained |
| Collection | `sentinel-1-grd` |
| Time selection | `2025-12-17T04:41:58Z` through `2025-12-17T04:41:59Z`; exact catalogue uniqueness and full footprint verified before Process |
| Data filters | IW, DV (VV/VH), HIGH, DESCENDING; no unsupported relative-orbit filter inserted |
| Bounds | `[320256.17326603085, 6818182.4080326855, 322256.17326603085, 6820182.4080326855]` in requested EPSG:3067 — **rejected** |
| Raster size | 200 × 200; 10 m requested grid spacing, not native radar resolution |
| Backscatter | GAMMA0_TERRAIN, linear power VV/VH |
| Geometry processing | Orthorectification, COPERNICUS_30 DEM, radiometric terrain oversampling 2 |
| Speckle / interpolation | NONE / NEAREST |
| Evalscript | Version 3; ORBIT sampling; single orbit required; Float32 VV, VH and dataMask |
| Response parts | `default` TIFF and `userdata` JSON; therefore archive/multipart-aware handling required |

[Sentinel-1 reference](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S1GRD.html) documents the filters, linear-power bands and processing settings. [Official S1 examples](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Process/Examples/S1GRD.html) demonstrate Float32 output, projected bounds, terrain correction and TAR responses. [Evalscript reference](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Evalscript.html) and [metadata guidance](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/UserGuides/Metadata.html) were inspected for output and scene provenance. The [API reference](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/ApiReference.html) was also inspected. These documents support the structure, but successful provider evaluation of the entire evalscript/processing chain has **not** been established by a request rejected at bounds validation.

## Local investigation and corrections

The previous attempt retained only a sanitized request ledger and a generic failure log. No response body, partial file, TIFF, archive or request ID was found. The original ledger was preserved, not deleted or reused to bypass the retry safeguard.

Created `backend/app/services/sentinel1_recovery.py`, `scripts/recover_sentinel1_before.py`, `backend/tests/test_sentinel1_recovery.py` and this report. The before-only recovery entry point does not call the pair-acquisition loop. An exclusive, fsynced recovery ledger is written before its only Process POST; subsequent invocations stop before authentication. No after acquisition can be triggered by this command. Existing client/configuration/APIs and earlier uncommitted work were retained.

The new client records status and allowlisted Content-Type/Length, request/correlation IDs, Retry-After and PU headers **before** raising errors or reading the full body. It counts received bytes and records completeness; retains a bounded sanitized error body plus provider code/message; and records redacted timeout/connection exception type/details. Tokens, client secrets, client IDs, Authorization headers and nonallowlisted headers are excluded. Error bodies are not preserved unsanitized. Diagnostic files have restrictive local permissions. No known quota insufficiency was established; account balance remains unverified. Authentication succeeded before the Process request.

Successful TIFF/TAR/multipart dispatch is tested locally. TAR members must be regular allowlisted files, without duplicate/traversal names, and remain in memory rather than extracting supplied paths. Multipart parts require known names/types. A standalone TIFF can be decoded but cannot be registered without returned acquisition provenance. Any success must pass exact returned product-ID, dimensions, Float32 bands, CRS, bounds/grid, finite positive backscatter and study-area-validity checks before registration. These success branches are **fixture-tested, not a claim of real imagery validation** in this run.

## Preserved evidence and checksums

The complete actual sanitized provider error is in [diagnostics.json](../data/raw/copernicus/sentinel1/before_recovery_1/diagnostics.json), alongside the exact request [attempt.json](../data/raw/copernicus/sentinel1/before_recovery_1/attempt.json) and fresh [catalog.json](../data/raw/copernicus/sentinel1/before_recovery_1/catalog.json). No raw successful-response artifact exists because no successful response was received. A raw error body containing potential sensitive echoes is intentionally not stored; its measured received byte count is retained separately.

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `data/raw/copernicus/sentinel1/before_recovery_1/diagnostics.json` | 1428 | `50ded8afdba0124b1ba8744ae15dc2855e6b18215ce79bc0afd21dbee483ba07` |
| `data/raw/copernicus/sentinel1/before_recovery_1/attempt.json` | 2257 | `30b35e5a7768e7fe1da607bb89665bdbb768b11092ea6ad497ab5e4f2737d60e` |
| `data/raw/copernicus/sentinel1/before_recovery_1/catalog.json` | 5214 | `edd2323ed5a20f9457493e3928207b2aafde2151fdf0b201ca337dfae118c945` |

No acquired-raster checksum, raster coverage or acquired scene identity is invented. The selected catalogue identity is confirmed; actual image provenance is unavailable because no image was returned. No imagery dataset was registered. [Machine verification](../data/results/sentinel1/phase13a_recovery_1/verification.json) distinguishes these states.

## Integrity and tests

All **44 registered local-file checksums** verify; registry bytes are unchanged. All **418 pre-existing raw/processed/result files** retain hashes and modification times, including the original failed-attempt record. No exposure-model, frontend or existing API changes, new dependency, commit, merge or push. Final full backend suite: **346 passed, 0 failed**, 37.26 seconds (336 preserved + 10 recovery tests). The actual recovery CLI was rerun locally and refused before authentication/network activity; this was not another Process attempt.

Ten local tests cover TIFF/TAR/multipart dispatch, archive traversal/duplicate/missing-part rejection, secret redaction, HTTP error/body/header retention, connection exceptions, durable one-attempt enforcement and raster grid/NoData validity. Synthetic arrays and mocked provider responses occur exclusively inside isolated tests. The actual HTTP 400 above is separately executed evidence.

## Recommended next action

**Do not repeat the EPSG:3067 Process request.** Prepare a revised request using a documented supported delivery CRS (for example EPSG:4326), transform the original geographic bounds/geometry explicitly without enlarging the approved study footprint, retain the 200×200 cap and quantitative settings, then reproject the preserved source raster locally onto the common EPSG:3067 analytical grid. Do not relabel coordinates or assert 10 m native resolution. Reassess alignment/coverage, units and request budget before proposing that concrete acquisition for fresh approval.

No revised-CRS request was executed or scheduled. Further requests need separate explicit approval because the single controlled recovery request is exhausted. The after scene remains unrequested; before/after analysis, corridor statistics, previews and satellite APIs remain deferred. The known CRS defect is diagnosed, but acquisition remains blocked pending a corrected, separately authorised request. Stopped after the single controlled attempt.
