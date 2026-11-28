# Defensive crisis rehearsal model and frontend handover

Phase 7 implements a reproducible comparison of the real baseline graph with **explicit user-supplied hypothetical road availability changes**. Rehearsal model/configuration version: `1.0.0`. It does not reconstruct historical closures, infer road failures, calculate affected population, invent geographical data or provide operational evacuation advice.

## Modes and request contract

The configured study scenario remains `hannes_2025`, the existing 1 km Pirkkala development area. `GET /api/v1/scenarios` returns the real configuration, available actual event timestamps and supported modes:

| `scenario_type` | Meaning |
|---|---|
| `baseline` | No hypothetical change; disruption list must be empty. |
| `storm_rehearsal` | Historical observed weather and calculated exposure provide context; each unavailable physical road must be explicitly supplied. |
| `infrastructure_outage_exercise` | Explicit defensive infrastructure-availability assumptions, initially scoped to the existing road network; actual weather context is still identified. |

No mode automatically selects roads, optimizes disruption, converts exposure into failure probability or supplies attack/targeting recommendations. Generic exercises do not invent electricity or other infrastructure datasets.

A complete, executable baseline request is:

```json
{
  "scenario_id": "hannes_2025",
  "scenario_type": "baseline",
  "weather_timestamp": "2025-12-27T22:00:00Z",
  "hypothetical_disruptions": [],
  "model_configuration_version": "1.0.0",
  "route": null,
  "description": "Baseline engineering verification with no hypothetical road availability changes."
}
```

For either exercise mode, `hypothetical_disruptions` must contain at least one object with:

- `physical_segment_id`: an existing physical reference copied from the registered network/exposure layer, not a geometry intersection or inferred asset.
- `availability`: exactly `"unavailable"` in this version.
- `hypothetical`: explicitly the JSON boolean `true`.
- `reason`: a user-supplied exercise explanation, 10–1000 characters after trimming.

No actual road is selected by this documentation. A client must supply its intended existing references. Duplicate IDs, unknown IDs and ambiguous physical mappings are rejected. Each physical reference removes all and only its mapped keyed directed edges from an independent graph copy. Unrelated parallel roads and one-way restrictions are preserved. Existing nodes remain present, including zero-degree nodes within the model.

`route` optionally accepts `{"origin":"<existing node ID>","destination":"<existing node ID>"}` using the existing original node identifiers. String and integer node IDs are accepted; unknown IDs and unsupported types are rejected. Description is required (10–1500 characters). Extra request/change/route fields are forbidden. Weather timestamps require an explicit offset, normalize to UTC and must exist among the 288 acquired event observations. Equivalent UTC/local-offset timestamps and reordered identical disruption lists normalize consistently. There are no guessed timestamps or interpolated weather values.

## Inputs and evidence separation

The service verifies the active baseline, physical mapping, preprocessing provenance, real historical exposure layers/time series/summary/report and their parent SHA-256 hashes. Exposure, network and vegetation must share the verified preprocessing/network generations. Active version directories are resolved through the registry. Source records retain dataset IDs, checksums, relative paths and generation IDs for reproducible saved routes; no absolute paths are exposed.

Results keep these meanings distinct:

| Evidence category | Interpretation |
|---|---|
| Observed weather | Actual FMI station/time/gust and ordinary speed/direction; contextual historical measurement, not forecast. Gust direction is unknown. |
| Published geographical data | Real OSM road geometry/topology and Copernicus/Luke statistics, with source IDs/reference years and availability flags. |
| Calculated exposure | The stored uncalibrated relative wind–vegetation index, fixed relative class reference, model version, buffer width and wind reference. |
| Hypothetical assumptions | Only the physical-road changes and reasons supplied in the validated request. Weather or an upper exposure class does not prove unavailability. |
| Calculated consequences | Before/after connectivity and route results within the bounded model, not observed damage or community isolation. |

Road map layers retain actual tree-cover evidence, optional height mean/max/median and valid-count/coverage/availability/source-year fields, required-data availability and geometry quality flags. Missing heights remain null and do not affect the primary exposure score or trigger changes. All roads share the actual selected station weather without fabricated spatial variation.

Population associations remain unchanged. Phase 7 preserves original node/component identifiers and transitions for Phase 8; it performs **no affected/isolated population aggregation** and makes no hospital, shelter or facility access claim.

## Connectivity and boundary interpretation

For baseline and scenario, retain node/edge counts, weak and strong partitions, largest component sizes, per-node membership, directed reachability counts and unique physical availability counts/lengths. Stable component IDs derive from sorted original node memberships using the existing project convention. Each node can be joined to the existing population-association node ID in a later separately authorized phase.

Weak connectivity is not directed route accessibility. Reachability comparison explicitly records lost/gained ordered node pairs and per-source-node lost destination IDs. Removal-only scenarios cannot gain directed reachability; validation checks this invariant. No-disruption runs must exactly equal baseline partitions, counts, physical totals and reachability. Opposite directions count once in physical lengths and once each in directed topology.

The existing 100 m engineering boundary diagnostic identifies 42 potential boundary-adjacent nodes near the study boundary or road-geometry envelope proxy. These are **not verified external connections**. For each affected weak/strong component, retain candidate membership, why it is affected, external connectivity `unverified` and limited-extent uncertainty. Affected means membership changed, a hypothetical-change endpoint is present or a member's directed reachability changed. Components without candidates also retain external uncertainty: absence of a candidate does not prove absence of an external route.

Use wording such as “Disconnected within the modelled network,” “External connectivity unverified,” and “Modelled accessibility reduction.” Never translate a graph partition into an invented community boundary, damage area or definitive real-world isolation claim.

## Routing comparison

Baseline and scenario routes reuse directed shortest paths weighted by actual metric geometry length. Actual selected `(u,v,key)` and stable edge IDs accompany EPSG:4326 route geometry; the first parallel edge is not assumed to be shortest. Distance difference is returned only if both paths exist. If unavailable, the route outcome has `available=false`, `status="unreachable_within_model"`, null distance/geometry and no invented alternative. This is a valid comparison result (HTTP 200), not a fabricated closure record.

Same-node routes have zero distance and null line geometry. No speed, travel time, safe evacuation route or guaranteed passability is inferred. Baseline availability means presence in the validated model, not a survey of road openness.

## Persistence and reproducibility

```sh
# Actual source-backed engineering check; does not choose any unavailable roads.
conda run -n cutoff python -m scripts.run_simulation --baseline
# A real user request containing explicit assumptions, when supplied.
conda run -n cutoff python -m scripts.run_simulation --request path/to/request.json
conda run -n cutoff python -m pytest backend/tests -v
```

Each immutable snapshot lives under `data/results/simulations/<simulation_id>/`:

```text
request.json
result.json
summary.json
component_comparison.json
baseline_roads.geojson
scenario_roads.geojson
component_nodes.geojson
baseline_route.geojson
scenario_route.geojson
network_comparison.png
artifacts.json
```

The deterministic `sim_<32 hex characters>` identifier hashes the normalized request, source records/checksums, upstream generation IDs, scenario checksum and relevant engine/helper code. No random identifier or creation-time value changes analytical identity. Repeated identical requests reuse the validated snapshot and preserve file bytes/timestamps. Changing a reason/description changes the request fingerprint even if graph consequences coincide; changing actual source/code versions creates a separate snapshot.

The service stages and validates complete generations, atomically publishes the directory, verifies checksums on retrieval and handles concurrent identical publication by reusing the completed winner. Failed builds never publish partial snapshots. Plotting is serialized within a process because Matplotlib has shared state. No database, task queue, cloud service or global registry writer is introduced.

Snapshots are explicitly labelled `simulated` for exercise modes and `derived_baseline_analysis` for baseline. They are **not registered as real observed source datasets**. The existing real-source registry remains unchanged. Underlying baseline files and graph attributes are preserved; validation fingerprints logical graph content before and after analysis.

Saved results/layers are checksum-verified historical analytical snapshots. They remain readable when current inputs/code change; they do not imply current operational conditions. A route replay uses only the recorded checksum-verified source paths, never silently substitutes a newer baseline, and returns 409 if relevant engine code changed. Missing/changed source snapshots prevent recalculation with 503. Route replay does not modify the saved request/result; create a new simulation with `route` if that route comparison should be persisted.

## API handover

| Method and path | Behavior |
|---|---|
| `GET /api/v1/scenarios` | Configured study scenario, supported modes, actual available timestamps and assumptions contract. |
| `GET /api/v1/simulations/status` | Current network/exposure freshness and readiness for defensive rehearsals only. |
| `POST /api/v1/simulations` | Validate, execute and persist a complete request; return the structured result. Identical requests reuse the same ID/result. |
| `GET /api/v1/simulations/{simulation_id}` | Read the checksum-verified full snapshot, including node/component transitions and source provenance. |
| `GET /api/v1/simulations/{simulation_id}/summary` | Counts/physical totals, reachability change, optional route comparison, exposure context and limitations. |
| `GET /api/v1/simulations/{simulation_id}/layers` | Named GeoJSON collections for both road states, component nodes and both routes. |
| `POST /api/v1/simulations/{simulation_id}/route` | Compare explicitly selected origin/destination using the recorded request and source snapshots. |

Layer selection supports `?layer=baseline_roads`, `scenario_roads`, `component_nodes`, `baseline_route` or `scenario_route` for a single `FeatureCollection`. With no selection, return a typed bundle of all five collections. All geometry uses EPSG:4326 longitude/latitude. Component membership is represented on original road nodes and road endpoints, **not fabricated polygons**. Unavailable roads retain actual source geometry for display, with `available_in_model=false`, `availability="hypothetically_unavailable"`, explicit reason and `availability_is_observed=false`. Retained roads also have `availability_is_observed=false`.

Route collections are empty when no route was requested or a path is unavailable; inspect the comparison outcome to distinguish those cases. An unavailable route is an expected HTTP 200 analysis outcome. POST creation/reuse returns HTTP 200. OpenAPI supplies actual request/response models for the result, summary, layer bundle/collections, status and route comparisons.

| Error | HTTP status |
|---|---:|
| Unknown configured scenario, unacquired/off-grid/outside-event timestamp, unknown well-formed simulation ID | 404 |
| Invalid mode/version, malformed/naive timestamp, duplicate/unknown/ambiguous physical references, invalid assumptions, unknown route node | 422 |
| Malformed simulation ID | 422 |
| Saved route replay uses different relevant engine code, or immutable identity conflict | 409 |
| Missing/stale/invalid required inputs, changed recorded sources, corrupted persisted artifacts | 503 |

HTTP creation/replay performs the requested bounded graph analysis and reads already-prepared real evidence. It never downloads data, runs preprocessing, recalculates exposure, installs dependencies or mutates the real registry/baseline. CORS already allows configured-origin GET/POST without credentials.

`/simulations/status` can report `simulation_ready=true` for the newly implemented **defensive rehearsal capability only** when current input freshness checks pass; creation verifies required SHA-256/provenance. This is not operational/crisis prediction readiness. Existing dataset/network/exposure endpoints retain their earlier conservative `simulation_ready=false` contracts and immutable outputs; frontend rehearsal readiness must use the simulation status endpoint.

## Scientific limits and next phase

The current 183-node/368-edge graph is a small contemporary extract, not a complete municipality or historical damage reconstruction. Exposure is an uncalibrated relative environmental index with no observed closure calibration. Mixed source years, sparse optional forest height, contextual station wind, unknown gust direction, boundary alternatives, approximate physical references and unverified access limit all interpretations.

The persisted real-data engineering run uses baseline mode with **no selected unavailable roads**. Hypothetical disruption, detour, directional disconnection, parallel-edge preservation and boundary behavior are exercised only with isolated synthetic unit fixtures, never as real project datasets. This avoids inventing an actual exercise assumption on the user's behalf.

Phase 7 stops at network consequences and frontend contracts. Recommended next step, subject to explicit approval: Phase 8 population/accessibility comparison using existing cell-to-node associations, preserving conservation, association uncertainty, directional reachability and boundary limits. No affected-population results are implemented in Phase 7.


## Phase 8 integration

The separately implemented [population impact model](POPULATION_IMPACT_MODEL.md) consumes checksum-verified saved simulations and reconstructs the exact recorded baseline/scenario graphs using the existing functions. Phase 7 outputs and APIs remain immutable and unchanged. New population results, directional analytical anchors, conservation and evidence are exposed under `/api/v1/impact`; no population aggregation is retroactively added to saved simulation results.
