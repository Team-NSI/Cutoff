# Explainable wind–vegetation exposure model

Phase 6 implements `wind_vegetation_exposure`, version `1.0.0`, as an uncalibrated relative index derived from real measurements. It does not implement road closures, disruptions, affected population or failure probabilities. `simulation_ready` remains false.

## Formula and engineering assumptions

For observed station gust `g` (m/s), positive normalization reference `r` (m/s) and mean valid tree-cover percentage `t`:

```text
wind_factor       = min(max(g / r, 0), 1)
tree_cover_factor = t / 100
exposure_index    = 100 * wind_factor * tree_cover_factor
```

The index is dimensionless and bounded 0–100. The default reference is **35 m/s** and default road buffer **50 m**. References 25/35/45 m/s and buffers 25/50/100 m are retained for sensitivity. Normalization saturation and buffer widths are configurable engineering choices, not scientifically validated failure thresholds. Parameters are not selected to maximize high-class segments.

Inputs are validated before calculation. Negative/nonfinite gusts, tree percentages outside 0–100 and nonpositive/nonfinite references are rejected. Required null gust or tree mean produces null exposure with explicit missing-input reasons. Valid zero gust/tree cover produces a valid zero index. Missing data is never replaced with zero.

This measures relative wind–vegetation exposure only. It is **not** probability of road failure/tree fall, verified closure, structural road vulnerability, total storm hazard, snow/flood exposure or verified historical damage. No observed road-closure dataset is available for calibration.

## Real inputs and physical identities

Resolve active artifacts through `data/manifest.json`; never hardcode generation directories. Inputs include validated `road_features` (physical roads and all buffer statistics), `baseline_network`, `physical_segment_mapping`, `hannes_observations`, weather/preprocessing/network reports and their verified real parent checksums. The network's population dependencies are retained as indirect provenance; population does not enter the exposure formula.

| Input | Representation and interpretation |
|---|---|
| Physical roads | One result per physical-segment reference. Preserve each associated original `(u,v,key)` and stable edge ID, source-derived geometry, metric length and geometry-origin flags. Opposite directions are not independent physical results. References are not a surveyed asset inventory. |
| Geometry | EPSG:3067 for analysis/length; EPSG:4326 longitude/latitude for GeoJSON. Endpoint-derived geometry remains flagged. Topology is never reconstructed from line intersections. |
| Tree cover | Copernicus TCD 2018 mean valid %, with median/maximum, native pixel-centre sample counts, valid/footprint fractions, availability and source year. No raster resampling. Partial coverage stays explicit. |
| Historical gust | FMI `wg_10min`, m/s, station 101118 and exact UTC timestamp. Every segment shares the selected contextual observation; no spatial variation is fabricated. |
| Supporting wind context | FMI `ws_10min`, m/s, and `wd_10min`, ordinary direction in degrees. Neither enters this primary formula. Gust direction remains null; ordinary direction at peak time is not gust direction. |
| Optional height | Luke MS-NFI 2023 actual valid dm values already converted to metres. Preserve mean/median/maximum, valid sample count, valid/footprint fractions, availability category and source year. Missing/excluded heights remain null. |

Height is excluded from the primary formula across **all** segments. Missing heights receive neither a penalty nor a reward. Never fill them with zero, averages or inferred heights. Codes 32766 (unavailable estimate) and 32767 (outside eligible forestry land/outside Finland) remain distinct exclusions. Positive tree cover cannot establish missing heights or classify the mixed 32767 land category.

## Temporal observations

The configured event is local December 27–28, 2025 in Europe/Helsinki: UTC `[2025-12-26T22:00:00Z, 2025-12-28T22:00:00Z)`. Outputs retain all **288 acquired event gust timestamps**, with 209 physical segments each (**60,192 rows**). The wider three-day source acquisition contains 432 observations per core parameter and remains unchanged. Timestamp selection serves stored event results only; outside-event, off-grid or unacquired timestamps return 404. ISO timestamps require explicit offsets; malformed/naive inputs return 422. Equivalent offsets normalize to UTC.

The observed event peak is **20.4 m/s** at **2025-12-27 22:00 UTC / 2025-12-28 00:00 Europe/Helsinki**. Ordinary wind speed at that timestamp is **11.0 m/s** and ordinary direction **337°**. Actual gust direction is unknown. If multiple peak observations tie, choose the earliest UTC timestamp deterministically and record all ties. Missing gust values remain unavailable at their actual timestamps; no interpolation or invented observations. All-missing event gusts cannot define an observed peak reference and block publication with an explicit validation error. Missing snow is excluded from the formula and stays missing in source data.

## Fixed, honest relative classification

Derive the reference once from **positive available default-model scores at the observed event peak**. Use NumPy linear empirical quantiles at 1/3 and 2/3. Valid zero and unavailable scores remain separate. Actual default boundaries are **8.860098522167487** and **14.87522077922078**:

| Label | Rule |
|---|---|
| `unavailable` | Required score unavailable |
| `valid_zero` | Valid score exactly zero |
| `relative_lower` | Positive score ≤ lower boundary |
| `relative_middle` | Lower boundary < score ≤ upper boundary |
| `relative_upper` | Score > upper boundary |

Values equal to a boundary stay in the lower class. Ties never split, and collapsed quantiles can leave a class empty; no jitter or arbitrary adjustment is used. An all-zero reference generates only valid-zero classes. A constant-positive reference uses `relative_uniform_positive`, without creating upper-class segments. Positive scores compared against an all-zero/unavailable reference use `positive_without_positive_reference`, without implying high exposure. All-unavailable reference handling remains explicit in the reusable classifier.

The recorded peak boundaries stay fixed across **every timestamp and every sensitivity combination**. Calm conditions cannot acquire a new high class merely by recalculating percentiles. Class labels are relative within this small study network, not operational hazard thresholds or failure probabilities. Raw scores remain available.

## Summaries and sensitivity

The default peak has 209 available scores and zero unavailable scores. The index ranges **0–45.301641337**, with mean **11.803694506** and median **11.739894180**. Four segments have valid zero scores. All 209 segments have complete tree samples at 50 m; height is partial on 93 and unavailable/null on 116.

Summaries preserve class counts and physical length, score percentiles, weather timestamps/values, vegetation coverage/height availability and missingness. Opposite directed edges never double-count physical length. Sensitivity evaluates all nine real buffer/reference combinations at the actual event peak using the same fixed default boundaries. It reports mean/median/max/percentiles, class counts/lengths, class changes, mean absolute score difference and Spearman rank consistency against default. Undefined rank correlations remain null.

## Outputs, reproducibility and API

```sh
conda run -n cutoff python -m scripts.build_exposure_model
conda run -n cutoff python -m pytest backend/tests -v
```

Configuration: `data/scenarios/hannes_2025_exposure.config.json`. Versioned outputs: `data/processed/exposure/hannes_2025/<run_id>/{road_exposure.gpkg,road_exposure.geojson,exposure_timeseries.csv,exposure_summary.json,exposure_sensitivity.json,run_report.json}`. Latest report: `data/results/exposure_model_report.json`. Previews: `data/results/previews/exposure/<run_id>/`. Reports record source/config/code/output hashes, upstream generation IDs, source metadata, validation and limitations.

The offline builder verifies source and derived hashes, checks shared preprocessing/network provenance and physical mappings, validates serialized formulas/geometry/height nulls/temporal observations/physical lengths, and registers only complete generations. Existing raw, preprocessed and baseline files remain unchanged. Unchanged valid reruns preserve artifact bytes and timestamps. Publication follows the existing single-writer convention; no new database/service is introduced.

- `GET /api/v1/exposure/status`: validated/stale/not-run and readiness.
- `GET /api/v1/exposure/summary?timestamp=<offset ISO timestamp>`: selected event summary; default is peak.
- `GET /api/v1/exposure/layers?timestamp=<offset ISO timestamp>`: selected stored physical results as EPSG:4326 GeoJSON.
- `GET /api/v1/exposure/timeseries`: stored event summaries; optional `physical_segment_id` selects one physical segment's rows.
- `GET /api/v1/exposure/sensitivity`: all peak-event engineering comparisons.

Layer/time-series pagination uses `offset=0`, `limit=500` (maximum 5000). Unknown physical IDs return 404. Missing/stale/invalid artifacts return 503. Responses include fixed class reference, assumptions and limitations; no absolute paths. HTTP never acquires data or runs the model/preprocessing. First artifact reads verify checksums; status uses validated registry checksums and file size/mtime freshness. Exposure becomes ready only after output validation; simulation stays false.

## Scientific limits and next phase

The station is about 5.22 km from the study centre and supplies contextual historical observations, not historical forecasts or measured spatial road winds. Gust direction is unknown. TCD 2018, Luke 2023, OSM 2026 and FMI 2025 cannot exactly reconstruct historical conditions. Buffer statistics use native cell centres, overlap spatially and are not independent forest-area samples. Physical references and endpoint-derived geometry are approximate. External network alternatives and actual access paths remain unverified. No facilities, damage, closure calibration or affected-population claims are added.

There is no operational validation of this heuristic. Recommended next phase, only with explicit approval: specify transparent hypothetical physical-road disruption assumptions and baseline comparisons, keeping simulated conditions distinct from observed evidence and addressing boundary effects. Do not treat these exposure classes directly as calibrated failure probabilities. Phase 6 stops before disruption simulation.
