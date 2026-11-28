# Population impact and directed accessibility

Phase 8 computes cell-conserving population accessibility estimates for an **existing, explicitly configured Phase 7 simulation**. It does not reconstruct historical isolation or infer vulnerable individuals. Python performs every numerical calculation; Phase 9 AI is not implemented.

## Readiness gate and integration

Before implementation the complete existing suite passed **236 tests**. All **37 registered local-file checksums** verified. The saved current-engine simulation `sim_0133cb3a45abb44392656faae9b3e14f` was reconstructed from its recorded baseline graph and physical mapping; baseline immutability, directed reachability and component membership were confirmed. It is a baseline exercise with no hypothetical unavailable roads. No disruptive real-data simulation was present, so no unavailable real road was manufactured to produce nonzero population impacts. Disruption cases use isolated synthetic tests only.

Integration reuses `read_simulation`, `verify_recorded_sources`, `load_baseline`, `apply_hypothetical_changes`, `run_analysis`, the original keyed routing implementation, registered population associations and atomic JSON publication. Creation requires current-compatible simulation engine code, recorded source SHA-256 matches, reproducible saved connectivity/partitions and a population-association generation matching the saved network and GHSL checksum. It does not silently update or repair Phase 7.

## Population estimates and identity

The real GHSL R2023A 2020 native-cell counts remain fractional and unchanged. The existing registered `population_associations` analytical GeoPackage supplies included cells, stable native IDs/rows/columns, full polygons and centres, population estimate, inclusion status, separate area-weighted estimate, source ID/year, associated node, measured distance, threshold and association quality. Analytical geometry is EPSG:3067; output is EPSG:4326 longitude/latitude. No cell geometry or count is resampled, interpolated, subdivided or translated into households.

Primary estimation is `full_cell`: every valid native cell with positive study-area intersection contributes its full original count. The separate `area_weighted_sensitivity` repeats the same categories using the existing weighted estimate and explicitly assumes uniform population within a cell. It is not a more exact census or a replacement primary method. Requests cannot submit arbitrary population quantities or unsupported estimation methods.

Invalid/null/negative/nonfinite included population values, duplicate native IDs, invalid geometry and invalid weighted values reject the analysis. They are never silently dropped or converted to zero. Zero-population cells remain present and counted. Missing accepted graph nodes or invalid association distances produce `other_unavailable`, retaining the cell's population. A null associated-node ID gives `population_unassociated` without guessing an access path.

## Directional accessibility definitions

Without references, compare each associated node's **directed reachable road-node sets** before and after the scenario. Outbound uses descendants; inbound uses ancestors. A structural loss means at least one previously reachable node is no longer reachable in a requested direction. This describes structural connectivity reduction, not loss of emergency services. Baseline access requires at least one other reachable node in the selected direction; `both` requires each direction separately. Weak-component membership alone never establishes assistance access.

Optional `reference_node_ids` are explicit **analytical accessibility anchors**, not hospitals, shelters, rescue bases or warming centres. With references, baseline/scenario access is the existence of a route to at least one supplied anchor (outbound) or from at least one supplied anchor (inbound). A node can reach itself at zero distance. For `both`, evaluate each direction independently; the reachable anchor may differ by direction. A newly lost result means complete loss of all reachable anchors in at least one requested direction. Partial anchor losses are separate `lost_outbound_reference_ids` / `lost_inbound_reference_ids` indicators and do not add overlapping population totals.

The same native-cell-to-node association is reused in both graphs. Nearest-node association, including the 250 m engineering threshold, does not verify walking, driving, emergency assistance or actual access barriers. Every result retains `actual_access_verified=false`.

Distances, where anchors are supplied, use existing directed metric shortest routing and the shortest reachable anchor per direction. Preserve baseline/scenario distances and their differences when both exist. Anchors may differ between snapshots, so nearest-anchor distance differences must not be interpreted as travel-time changes or necessarily the same journey. Null means unavailable/not applicable, not zero. No invented speeds or paths.

## Mutually exclusive primary categories

Apply this precedence once per cell:

| Category | Definition |
|---|---|
| `population_unassociated` | No accepted existing road association. |
| `other_unavailable` | Accepted association has missing graph node or invalid distance; population remains counted. |
| `baseline_accessibility_unavailable` | No baseline access under the selected directional/reference definition; not newly lost. |
| `boundary_uncertain_impact` | Newly lost under the selected definition, and scenario weak component contains a potential boundary-adjacent node. |
| `modelled_accessibility_lost` | Newly lost within the model without that boundary-candidate condition; still not verified real-world isolation. |
| `modelled_accessibility_retained` | No new loss under the selected definition. |

The existing 42 boundary candidates are heuristic and not verified external connections. Every component/cell retains external uncertainty, including components without candidates. Missing external roads may change reachability. “Modelled accessibility lost” means within this bounded network, never “people actually isolated.” Component transitions, directed node-count losses, partial anchor loss and distance increases remain separate indicators. They can overlap categories and must never be added to the category population sum.

## Conservation and component results

Use `math.fsum` and absolute tolerance **1e-9 estimated people**:

```text
included population = sum(all exclusive primary-category populations)
included population = associated population + unassociated population
```

Check both full-cell and area-weighted tables. Cell-count totals must also equal the included-cell count. Category percentages use the explicit included-population denominator for that table; a zero total yields null percentages. Do not round internally.

Weak and strong component outputs provide separate partitions of associated valid-node cells, counts/estimates, category counts, original node references, boundary flags, optional directional reference indicators and stable evidence IDs. Validate cell/population totals within each partition. **Never add weak and strong totals together**: they are two views of the same population. Unassociated or missing-node cells remain accounted for in the exclusive summary categories.

## Request and API handover

```json
{
  "simulation_id": "sim_0133cb3a45abb44392656faae9b3e14f",
  "estimation_method": "full_cell",
  "reference_node_ids": [],
  "accessibility_direction": "both",
  "model_version": "1.0.0"
}
```

Use an existing saved simulation ID from your own execution. Integer/string anchor IDs normalize to sorted unique strings; unknown nodes, duplicates and unsupported values are rejected. Unknown request fields are forbidden. Supported direction values are `outbound`, `inbound`, `both`.

| Endpoint | Meaning |
|---|---|
| `GET /api/v1/impact/status` | Current population and defensive rehearsal readiness; not operational validation. |
| `POST /api/v1/impact` | Validate an existing simulation and real population, calculate/persist the model estimate; identical requests reuse the same ID. |
| `GET /api/v1/impact/{impact_id}` | Full checksum-verified result, summary, component results and evidence. |
| `GET /api/v1/impact/{impact_id}/summary` | Population metrics, categories/denominators, assumptions and provenance. |
| `GET /api/v1/impact/{impact_id}/layers` | Original GHSL polygons with classifications, components, associations, evidence IDs and uncertainty; EPSG:4326. |

Layer pagination: `offset=0`, `limit=500`, maximum 5000. No frontend changes are made. Existing APIs and their earlier readiness flags remain compatible. Unknown well-formed simulation/impact IDs return 404; malformed IDs, invalid anchors/configuration/methods return 422; incompatible simulation engine returns 409; missing/corrupt/inconsistent required artifacts return 503. Error messages expose no absolute paths. Missing saved files are not automatically recreated. HTTP never downloads data, rebuilds preprocessing/exposure or creates a disruption simulation.

## Versioned outputs and evidence

```sh
conda run -n cutoff python -m scripts.build_population_impact <existing-simulation-id>
# Optional explicitly analytical anchors and direction:
conda run -n cutoff python -m scripts.build_population_impact <existing-simulation-id> --reference-node <existing-node-id> --direction outbound
conda run -n cutoff python -m pytest backend/tests -v
```

Under `data/results/impact/<impact_id>/`:

```text
request.json
result.json
summary.json
population_impact.geojson
components.json
evidence.json
population_impact_map.png
artifacts.json
```

The deterministic fingerprint includes normalized impact configuration, engine code/model version, saved simulation identity/result/manifest checksums and the active population artifact's checksum/generation/provenance. Complete generations are staged, serialized outputs validated and atomically published. Unchanged reruns preserve bytes/timestamps; failed builds leave no published partial outputs. Concurrent same-ID publication reuses the completed generation. Every read verifies the local artifact manifest.

Impact results are derived hypothetical/baseline analyses and use local per-impact checksum manifests, like Phase 7 simulations. They are **not registered as real observed impact datasets**; the existing dataset registry remains unchanged. Prior validated sources, simulation snapshots and baseline graphs remain immutable. Saved impact retrieval presents its recorded evidence, not current real-world conditions.

Phase 9 evidence contains stable cell/component/summary evidence IDs, simulation/impact IDs, Python-calculated population quantities, cell/node/component references, source IDs/checksums, hypothetical assumptions, missing association reasons and limitations. Geographic references point to real cell polygons or original road nodes. The structured evidence contract does not infer resource quantities, demographics, disease, vulnerability or staffing and does not implement AI recommendations.

## Interpretation and next phase

The real baseline integration must show zero newly lost modelled access and preserve all included population. No nonzero disruption result is manufactured for presentation. Full-cell versus weighted estimates, native grid/year, proximity association, directional definition, external connectivity and mixed source years are material limitations. No operational facility/access verification exists.

Phase 8 stops after numerical evidence and API handover. A subsequent explicitly approved Phase 9 may consume this structured evidence, but Python remains responsible for calculations and claims must respect the scenario assumptions and uncertainty.
