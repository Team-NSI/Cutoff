# Sentinel-1 Observed Radar Change — frontend handover

This optional backend module provides genuine **17 December 2025 04:41:58 UTC** and **29 December 2025 04:41:56 UTC** Sentinel-1A IW VV/VH descending relative-orbit-153 observations over the existing Pirkkala area. It is an independent retrospective intensity comparison. Use the label **“Sentinel-1 Observed Radar Change”** and retain exploratory warnings. No frontend rendering was tested here.

## Calls and schemas

Use the existing `http://127.0.0.1:8000/api/v1` base and localhost/127.0.0.1 frontend port 5173 CORS configuration. Start the backend using the main frontend guide. All satellite routes are GET and use stored artifacts only.

| Route | Contract / display |
| --- | --- |
| `/satellite/status` | `SatelliteStatus`: software, source-pair availability, analysis_ready, run_id, reasons, limitations. A 200 can mean unavailable. |
| `/satellite/acquisitions` | `SatelliteAcquisitions`: two actual identities/timestamps, orbit/mode/polarizations, original EPSG:32634 grids/validity, processing, sizes, hashes and measured PUs. |
| `/satellite/summary` | `SatelliteSummary`: active run_id, target_grid, coverage, VV/VH before/after/signed/absolute statistics, road counts, display_ranges and previews. |
| `/satellite/layers?offset=0&limit=500` | `SatelliteLayer`: FeatureCollection, total, offset/limit, coordinate convention, limitations. Limit 1–5000. Preserve all unavailable roads; fetch remaining pages. |
| `/satellite/previews/{name}` | Binary `image/png`, allowlisted name; use returned preview URLs. |

`/status` also adds optional `capabilities.satellite_observations`, operational capability **analysis_only**. Missing satellite analysis does not disable baseline simulations or imply Galileo readiness.

```javascript
const BASE = 'http://127.0.0.1:8000/api/v1';
async function read(path) {
  const response = await fetch(BASE + path);
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
  return body;
}
const status = await read('/satellite/status');
if (status.analysis_ready) {
  const summary = await read('/satellite/summary');
  const roads = await read('/satellite/layers?offset=0&limit=500');
  // summary.previews[].url starts with /api/v1: prefix only the backend origin.
  const previewUrls = summary.previews.map(p => 'http://127.0.0.1:8000' + p.url);
}
```

## Actual response excerpts

Successful actual HTTP run: active `run_id="1d512d8d7ef4a13c62c741f1"`, two verified acquisitions, **30331** common pixels / **31372** circular-AOI samples (**96.6818%**), **209** physical road references, **200** with radar data and **9** unavailable. Full real request/status/response examples are in [data/results/integration/phase13a_20261128T123259704407Z/api_examples.json](../data/results/integration/phase13a_20261128T123259704407Z/api_examples.json); no synthetic examples are substituted. See [PHASE13A_REPORT.md](PHASE13A_REPORT.md) for exact product identities and source checksums.

## Geography, values and visual semantics

Road features are **EPSG:4326 longitude, latitude**, original physical-reference lines. Use `properties.physical_segment_id` as the stable feature key. Preserve `data_available=false`, null statistics and `valid_coverage_fraction=null` where no target pixel centre samples the corridor. `sampled_corridor_pixels` counts pixel centres within the configured 50 m buffer and circular AOI; its fraction is not road length, accessibility or safe-passage coverage. Multiple buffers can share pixels.

Per-feature fields include `VV_delta_db` and `VH_delta_db` statistics; `VV_absolute_delta_db` and `VH_absolute_delta_db`; source acquisition IDs; buffer/sampled/valid counts; unmodified exposure index/class/timestamp for context; and limitations. Min/max/mean/median/population standard deviation/5th,25th,75th,95th percentiles and sign counts are descriptive. Do not sum adjacent-road pixel counts or style them as closures/damage. No disruption ranking or causal correlation is supplied.

The original delivered rasters are **EPSG:32634, 200×200, ~10.875 m spacing**, three Float32 VV/VH linear-power and validity bands. Local aligned rasters are **EPSG:3067, 200×200, 10 m spacing**, with bounds `[320256.17326603085, 6818182.4080326855, 322256.17326603085, 6820182.4080326855]`. Original and processed files remain local artifacts; there is no unrestricted TIFF-download endpoint. Retrieval uses an explicitly transformed polygon clip to preserve the approved area. The target geographic envelope is `[23.626263552724996, 61.45603601327296, 23.663736025264352, 61.47396397489829]` in west/south/east/north order.

Local processing uses masked bilinear interpolation of **linear power**, nearest-neighbour validity, explicit NoData and the circular AOI. Valid positive powers become `10*log10(power)`; signed delta is after minus before in dB. Red/blue preview colours mean positive/negative backscatter difference only, not damage. Absolute magnitude has no direction and no damage threshold. Missing values are null in statistics and NoData in analytical TIFFs, never valid zero change.

Seven PNG names: `before_vv.png`, `after_vv.png`, `before_vh.png`, `after_vh.png`, `delta_vv.png`, `delta_vh.png`, `valid_overlap.png`. PNGs are **labeled engineering plots with axes and legends**, suitable for an image panel, **not georeferenced overlays/tiles**. Do not drape the whole plot over a map bounding box. Render the EPSG:4326 road layer on a map. Before/after share per-polarization contrast limits; change limits are symmetric. Percentile display clipping is contrast only; full statistics preserve extrema. Magenta is excluded/missing in intensity/change plots, distinct from white near-zero change; the overlap plot explicitly uses black/white for invalid/valid.

## State, loading and limitations

Retain the returned satellite run_id and acquisition IDs independently from simulation/impact/plan IDs. This satellite pair is fixed historical evidence, not re-simulated by scenario selection. Never inject 29 December observations into a pre-storm preparedness view. Refresh satellite resources if run_id changes; discard stale asynchronous responses. Wait for analysis_ready; 503 means missing/stale/corrupt offline artifacts, 422 means invalid pagination/preview name. Display reasons; frontend requests must not initiate downloads/builds. Returned PNG URLs require the backend origin, not the frontend Vite origin.

Keep these warnings visible: exploratory radar change across **17→29 December**, no unique Storm Hannes attribution, snow/moisture/freeze-thaw/vegetation/speckle confounders, nominal resolution differs from pixel spacing, no individual-tree or road-damage proof, no observed closure dataset, no damage probabilities. Existing exposure remains uncalibrated relative evidence and unchanged. Same orbit/polarization improves comparability without proving cause. No operational readiness, Galileo/OSNMA, satellite warning delivery or confirmed emergency facility capability follows from imagery availability.

For offline regeneration use `conda run -n cutoff python -m scripts.build_satellite_observations`; it reuses downloaded bytes with no authentication/Process request. Frontend integration/rendering and any georeferenced raster-serving design remain separate work; no frontend files were modified.


## Final verification and demo use

Phase 12 independently recomputed source-to-target raster values, all signed/absolute statistics, masks, display ranges and 209 corridor observations; all matched current artifacts. The complete backend workflow served these observations offline with acquisition credentials disabled and no extra Process requests. See [PHASE12_REPORT.md](PHASE12_REPORT.md) and [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) for actual responses, timings and fallback paths. PNGs remain engineering figures, not map overlays; actual frontend rendering is unverified.
