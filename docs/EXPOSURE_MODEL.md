# Future exposure-engine input contract

Phase 5 defines inputs only. No exposure formula, score, probability, road closure or disruption is implemented.

The future primary model must run consistently for every physical segment using road geometry, tree-cover statistics and available contextual wind observations. Forest height is an optional supplementary input and must not be required for the primary model. Missing heights stay null; never replace them with zero, averages or inferred values.

| Input | Available representation and units | Required interpretation |
|---|---|---|
| Road identity | Original directed `(u,v,key)`, stable edge ID and physical-segment ID | One physical reference can support opposite directions; retain distinct parallel roads and flag ambiguous mappings. These references are not a surveyed inventory. |
| Geometry and length | EPSG:3067 line geometry and `metric_length_m`; EPSG:4326 map export | Source lengths remain separate. `geometry_origin` flags endpoint-derived lines; preserve source attributes and one-way topology. |
| Observed gust | FMI `wg_10min`, m/s, explicit UTC timestamp and station ID | Historical observations, not historical forecasts or predicted local road conditions. |
| Observed wind speed | FMI `ws_10min`, m/s | Distinct from gust; do not silently substitute between parameters. |
| Ordinary wind direction | FMI `wd_10min`, degrees from north | Use circular statistics. Gust direction is unknown; ordinary direction at the gust timestamp is not gust direction. |
| Tree cover | Copernicus TCD 2018, mean/median/maximum %, valid/excluded/missing sample counts and coverage fractions | Native pixel-centre buffer samples, no resampling. Missing and partial coverage remain explicit. |
| Optional stand height | Luke 2023 valid dm converted to metres; null mean/median/maximum where unavailable | Codes 32766 and 32767 remain excluded with distinct meanings. Positive tree cover does not justify filling missing height. |
| Buffers | Default 50 m; retained 25/50/100 m sensitivity statistics and geometries | Engineering analytical widths, not validated failure thresholds. Buffer samples overlap and do not describe unique forest area. |
| Availability | Source checksum/year, buffer width, sample counts, valid fractions, availability/category flags | Never treat missing data as no exposure. Future output must retain missingness and input provenance. |

Resolve current `road_features`, `hannes_observations` and `hannes_weather_summary` through the registry. Validate their shared preprocessing generation and parent checksums. Keep station time series separate from per-road features. Bind timestamps explicitly in any later authorized engine. `tree_*`, `height_*` and availability fields are retained on metric baseline edges; `road_buffers` contains all sensitivity widths. A physical-segment output should avoid duplicating opposite directions as separate physical exposure assets.

The FMI station 101118 is about 5.22 km from the study centre and provides contextual measurements only; spatially uniform wind over all roads is not established. The acquired maximum gust is 20.4 m/s at 2025-12-27 22:00 UTC (2025-12-28 00:00 Europe/Helsinki). Gust direction is unknown. No spatial wind interpolation or missing-data imputation is authorized.

A future exposure index is not a calibrated probability of road failure. No actual road-closure observations have been acquired for calibration. TCD 2018, GHSL 2020, Luke 2023, OSM 2026 and FMI December 2025 combine different reference years and cannot exactly reconstruct historical conditions. Source licensing and attribution follow the registry and preprocessing report.

The present graph is a small development extract with uncertain external alternatives. Nearest-node population associations are proximity proxies, not verified pedestrian or vehicle access. Full-cell GHSL estimates remain primary; area weighting is a separate uniform-within-cell sensitivity. Verified emergency facilities are unavailable. None of these inputs establishes storm damage, safe passage, facility access or affected/isolated population.

Any later implementation requires explicit phase approval, a documented formula and missing-data behavior, sensitivity analysis and validation against suitable evidence. `simulation_ready` remains false.
