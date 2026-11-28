# Phase 13A — completed Sentinel-1 acquisition and exploratory observations

## Actual outcome

Completed on the existing **backend** branch, preserving all prior uncommitted work. Both explicitly authorised descending Sentinel-1A scenes were genuinely retrieved and exact returned product provenance verified. The before scene passed validation before the after request was sent. **Exactly two Process requests in this authorisation, both HTTP 200; no retries, ascending pair or other acquisitions.** Earlier original/diagnostic attempts remain separate immutable records; the known EPSG:3067 rejection is documented in [PHASE13A_RECOVERY_REPORT.md](PHASE13A_RECOVERY_REPORT.md). Including those two earlier attempts, four Process calls have been attempted across the complete history, not four calls under the current two-call approval.

Provider-reported usage: **0.5086263172415784 PU per scene**, **1.0172526344831567 PU total** for these two successful requests. These are response-header measurements, not estimates or verified remaining account balance. Prior failed-attempt charges remain unknown.

## Actual acquired products

| Role | Acquisition UTC | Exact returned source product | TIFF bytes | Response TAR bytes | SHA-256 of immutable TIFF |
| --- | --- | --- | --- | --- | --- |
| before | 2025-12-17T04:41:58Z | `S1A_IW_GRDH_1SDV_20251217T044158_20251217T044223_062350_07CF10_7874_COG.SAFE` | 281151 | 283136 | `888cc8bb705d6b3d808e7d496066d9d20069fa29cd57a99fa22f45e2a2d3d4a9` |
| after | 2025-12-29T04:41:56Z | `S1A_IW_GRDH_1SDV_20251229T044156_20251229T044221_062525_07D5DB_0D84_COG.SAFE` | 280072 | 282112 | `9d4a5a56a8ed24c0e2bbc8a9a13eab363f5993ac212cde9a51cfb1ffe1edd37c` |

Both are **Sentinel-1A / IW / descending / relative orbit 153 / VV+VH**. Fresh catalogue metadata verified exact timestamps, orbit attributes and full study-area footprint; returned `sentinel1ProductId` values independently matched the exact approved COG.SAFE identities. There was no date-only acceptance or silent multi-date mosaic. Original TAR responses, TIFF bytes, catalogue, returned metadata, diagnostic headers/counts, sanitized requests and validation records are retained under `data/raw/copernicus/sentinel1/utm34_pair_v1/{before,after}/`. No Authorization header, token or credential is persisted. Six raw-acquisition/source metadata/response registry entries were added; sidecars preserve checksums for the associated evidence files. Registry provenance references the full sanitized request by checksum and sidecar instead of duplicating dense polygon coordinates.

TIFF total: **561223 bytes**; complete successful response total: **565248 bytes**. Both responses were `application/x-tar`. Copernicus Sentinel Data Legal Notice applies; attribution: “Contains modified Copernicus Sentinel data (2025), processed via CDSE Sentinel Hub.” [Provider terms](https://dataspace.copernicus.eu/terms-and-conditions).

## CRS correction and exact processing

The [official supported CRS list](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Process/Crs.html) includes WGS84 UTM northern zones, including EPSG:32634. Provider retrieval uses `http://www.opengis.net/def/crs/EPSG/0/32634`.

- Original approved EPSG:3067 bounds: `[320256.17326603085, 6818182.4080326855, 322256.17326603085, 6820182.4080326855]`.
- Transformed EPSG:32634 envelope: `[639846.350023443, 6816354.07581467, 642021.3448302263, 6818529.070618043]`.
- PyProj `Transformer(..., always_xy=True).transform_bounds(..., densify_pts=100)` transforms the true bounds. A 20 m-densified original square is independently reprojected as the request geometry. The bounding envelope is about **18.3001% larger** because of rotation; polygon clipping preserves the original approved geographic footprint instead of retrieving the extra envelope area. Inverse-transform area agreement is unit-tested at relative tolerance 1e-8. No coordinate relabelling.
- Both originals are **200 × 200**, three **Float32** bands in VV, VH, dataMask order. Original pixel spacing is **[10.874974033916368, 10.874974016863852] m**, not 10 m and not native spatial resolution. Catalogue nominal IW range/azimuth resolution is 20/22 m.
- Backscatter: **GAMMA0_TERRAIN, LINEAR_POWER**, orthorectification **true**, DEM **COPERNICUS_30**, radiometric terrain oversampling **2**, speckle filter **NONE**, upsampling **NEAREST**. Same parameters, bounds and output sizes for both scenes.
- Selection: one-second exact acquisition-start window, IW, DV, HIGH, DESCENDING; no invented relative-orbit request parameter. Exact catalogue and returned product IDs enforce the orbit selection. Evalscript ORBIT requires one orbit sample; three Float32 output bands plus returned `userdata.json` are requested together.
- Fixed Process endpoint, bounded transfer/timeouts, explicit Content-Type/Accept, sanitized errors/headers and exclusive attempt records remain enabled. Four-MiB pair ceiling was respected. Successfully cached acquisitions require no credentials/network on rerun.

## Real source raster validation

All raw rasters are readable, EPSG:32634, correctly aligned to their shared requested bounds, 200×200×3 Float32. NoData metadata is null; the actual dataMask plus Rasterio masks and finite positive VV/VH values determine availability. NaNs/nonpositive values are excluded, never silently changed into valid zero backscatter.

| Source validation | Before | After |
| --- | --- | --- |
| Finite positive valid VV/VH pixels | 33648 | 33274 |
| Invalid source pixels | 6352 | 6726 |
| Circular AOI sampled pixels | 26522 | 26522 |
| Valid circular AOI pixels | 26188 | 25958 |
| Nonfinite measurement pixels | 5820 | 5820 |

Counts include masking and differ between source and target grids. Source NaNs outside the polygon clip are retained in the immutable originals. No reason such as water/snow/damage is inferred solely from invalid pixels.

## Local common grid and methodology

Analysis generation: **`1d512d8d7ef4a13c62c741f1`**, with source, code, scenario, exposure-config and analysis-config fingerprints. Immutable sources stay in EPSG:32634. Local derived rasters use the original **EPSG:3067 bounds**, identical affine transform, **200×200 / 10 m** target grid, explicit `-9999` NoData and band descriptions. No source image is overwritten.

Backscatter is reprojected **as linear power using bilinear interpolation**, with invalid source samples set to NaN and explicitly excluded by Rasterio's source-NoData semantics. The validity mask is separately reprojected using **nearest neighbour**. A target sample must also have finite positive VV and VH values and a pixel centre within the original circular 1 km study area. No invalid source zeros enter the quantitative interpolation. Both acquisitions share exactly the same target CRS, bounds, affine, dimensions and missing-data rules.

For positive valid linear power: `dB = 10*log10(linear)`. Already-dB handling is tested separately and does not convert twice. Signed change is `after_db - before_db`; absolute change is its magnitude. Differences use the **joint valid intersection of both bands and both scenes**. Invalid/outside pixels remain NoData, not zero change.

| Common-grid coverage | Actual pixels |
| --- | --- |
| Full 200×200 grid | 40,000 |
| Circular study area | 31372 |
| Before valid | 30973 |
| After valid | 30695 |
| Joint valid overlap | **30331** |
| Invalid/excluded including outside AOI | 9669 |

Overlap is **96.681754%** of sampled circular-AOI pixels. No pixel-count conservation is claimed between differently spaced grids.

## Actual radar change statistics

Statistics below are **signed change in dB**, over the same 30,331 valid pixels. Standard deviation uses population `ddof=0`. Full before/after dB statistics and absolute-change statistics are in the machine summary.

| Statistic | VV | VH |
| --- | --- | --- |
| Minimum | -16.408097018 | -23.796901004 |
| Maximum | 16.288618503 | 20.612370377 |
| Mean | -1.076044067 | -1.791790032 |
| Median | -1.224007733 | -1.811790250 |
| Standard deviation | 3.255102771 | 3.171542565 |
| Percentile 5 | -6.096450294 | -6.835804692 |
| Percentile 25 | -3.224279224 | -3.767704200 |
| Percentile 75 | 0.883170406 | 0.179881667 |
| Percentile 95 | 4.541691012 | 3.334472812 |
| Positive-change pixels | 10468 | 8147 |
| Negative-change pixels | 19863 | 22184 |
| Zero-change pixels | 0 | 0 |

Absolute mean change is **2.724813423 dB (VV)** and **2.879047751 dB (VH)**. Positive/negative intensity differences are not damage classifications or calibrated probabilities. No causal or statistical-significance claim follows from these descriptive values.

## Physical road observations

All **209** existing physical road-reference identities and original geometries are retained, sorted by ID for deterministic output. Using the actual configured **50 m** road buffer, **200** references have valid adjacent radar samples and **9** remain explicitly unavailable. No roads are silently dropped. Denominators count target pixel centres inside the buffer **and** circular AOI; coverage is a valid-pixel fraction, not a percentage of road length, passability or safe access. Adjacent corridors can share pixels and must not be summed as independent observations.

Each EPSG:4326 longitude/latitude GeoJSON feature retains physical ID, buffer, sampled/valid counts, valid fraction, VV/VH signed/absolute descriptive statistics, acquisition IDs, data availability and limitations. The existing event-peak wind–vegetation exposure index/class/timestamp is included only for side-by-side context. Exposure scores/thresholds, source artifacts and analytical engines are unchanged. Roads are not ranked for disruption; no closure, damage or operational route decision is inferred.

## Generated artifacts and visual QA

Local analytical files: `data/processed/sentinel1/1d512d8d7ef4a13c62c741f1/` — `before_aligned.tif`, `after_aligned.tif`, `change.tif` (VV signed, VH signed, VV absolute, VH absolute dB), `overlap.tif`, `road_observations.geojson`, `summary.json`. Preview directory: `data/results/sentinel1/1d512d8d7ef4a13c62c741f1/`.

Seven PNGs were generated and visually inspected: before/after VV, before/after VH, signed VV/VH change, and valid overlap. Before/after share pooled 2nd–98th-percentile display limits per polarization; changes use a symmetric 98th-percentile absolute-change range. Display saturation is visual contrast only, not a scientific threshold; all actual extrema remain in statistics/rasters. Magenta means excluded/missing in intensity/change previews, while valid-overlap black/white encodes 0/1. Every preview labels Pirkkala, dates, satellite, polarization, units and exploratory status. These PNGs are **engineering figures, not georeferenced map tiles**; the road GeoJSON is the map-ready layer.

Earlier development generations remain preserved. The active registry points to the validated fingerprint above. No previous validated artifact was overwritten during local development.

## Implemented APIs and actual execution

- `GET /api/v1/satellite/status` — local acquisition/analysis readiness, exploratory-only limitations.
- `GET /api/v1/satellite/acquisitions` — exact identities, original grids, units, processing, checksums, sizes and reported PUs.
- `GET /api/v1/satellite/summary` — common-grid coverage, actual statistics, road coverage and preview URLs.
- `GET /api/v1/satellite/layers?offset=0&limit=500` — paginated road observation GeoJSON; maximum limit 5000.
- `GET /api/v1/satellite/previews/{name}` — seven allowlisted PNG names; no arbitrary file paths, raster payload JSON or acquisition/build endpoint.

`GET /api/v1/status` adds optional `satellite_observations` with independent software/data/demo/analysis-only status. Core baseline readiness does not depend on it. Galileo/OSNMA/EWSS flags remain unchanged. APIs expose neither absolute local paths nor credentials. Missing/stale/corrupt inputs yield explicit status gaps or HTTP 503; validation errors use 422. No background HTTP acquisition or processing.

**19 actual loopback Uvicorn HTTP checks passed**, including all seven PNGs, satellite JSON routes, invalid requests, CORS for `http://localhost:5173`, and existing exposure/Galileo status. The initial verification-script filename shadowed Python's `http` package and was renamed before the successful server run; it did not issue a Process call. The temporary server stopped cleanly. Full executed examples and schema are in [data/results/integration/phase13a_20261128T123259704407Z/api_examples.json](../data/results/integration/phase13a_20261128T123259704407Z/api_examples.json) and [openapi.json](../data/results/integration/phase13a_20261128T123259704407Z/openapi.json). Repository API exports now document **49 operations**.

## Reproduction, integrity and files

```sh
conda run -n cutoff python -m scripts.build_satellite_observations
```

This analysis command never authenticates or requests imagery. Identical reruns reuse verified files and preserve bytes/mtimes. Tests block network connections during local reprocessing. The complete cached acquisition command was also rerun locally and reused both sources without authentication/Process calls. No further imagery request is needed or authorised by a rebuild.

**356 tests passed, 0 failed** (346 preserved + three CRS tests + seven satellite tests), 67.62 s. Full suite: `conda run -n cutoff python -m pytest backend/tests -v`. Coverage includes CRS transformation, request parity/no retry, returned identity, alignment/NoData, positive-power/dB handling, overlap, signed/absolute values, corridor denominators/unavailable roads, JSON/PNG APIs, configurable missing data, offline deterministic reuse, and previous capabilities.

All **63 registered local-file SHA-256 checksums** verify, including all original **44**. All **50 prior registry records** are unchanged except the registry receives new records. All **422 pre-existing raw/processed/result files** retain hashes and modification times. Original failed-request ledgers and recovery diagnostics remain intact. Secret values are absent from persisted metadata/reports. [Machine verification](../data/results/sentinel1/1d512d8d7ef4a13c62c741f1/verification.json) records these checks and actual request/PUs/coverage results.

Created CRS acquisition and offline analysis services/CLIs, numerical and preview helpers, satellite schemas/routes/tests and observation handover docs. Reused existing registry, atomic JSON, catalogue/authentication, diagnostic response handling, physical-road geometries and exposure artifacts. Modified the shared response validator to accept the explicitly selected expected CRS and per-scene request ledger label; original diagnostics are preserved. Updated router, optional aggregate status, manifest, API inventory/OpenAPI, AGENTS, README, DATA_SOURCES and frontend handover. No new dependency, frontend source, external inference, exposure model, commit, merge or push changes.

## Scientific limitations and remaining work

This is **Sentinel-1 Observed Radar Change**, an exploratory retrospective comparison. The before scene is 17 December and after is 29 December; changes may reflect snow, moisture, freeze/thaw, vegetation, surface conditions, acquisition effects or speckle as well as unverified disturbances. Matching orbit and polarisation improves comparability but establishes no Storm Hannes causal attribution. There is no verified historical road-closure dataset, damage probability, individual fallen-tree inference or operational guidance. No speckle filter was applied; pixel observations are spatially correlated and the mean is not a causal effect estimate.

The post-event image is excluded from pre-event preparedness and exposure inputs to prevent temporal leakage. Raster download provenance and byte integrity do not establish scientific damage-validation. Independent ground truth, environmental controls and a separately designed/approved validation study would be needed for stronger interpretation. Frontend browser rendering remains unverified; georeferenced raster tiles are not implemented. Galileo/emergency-facility external-evidence gaps remain as before. There is no remaining acquisition blocker for this approved pair. Stopped after Phase 13A.
