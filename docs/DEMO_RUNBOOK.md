# Backend demo runbook

## Phase 14 full-stack entry point

Use the reviewed Phase 14 source snapshot plus its final artifact bundle; Git main alone does not yet contain these uncommitted changes or ignored data. Validate first with `conda run -n cutoff python -m scripts.validate_backend_artifacts`. Start the backend using the command below; in a second terminal run `cd frontend && npm run dev -- --port 5173 --strictPort`. Open `http://127.0.0.1:5173/` and Swagger `http://127.0.0.1:8000/docs`.

Enter workspace→select Storm Hannes study→inspect historical weather/radar and Galileo Satellite Availability→Rehearsal tab→baseline description and acknowledgement→calculate→population estimate→preparedness draft→public facility/origin-node route→local Exercise preview. Do not choose a disruptive exercise without the explicit inputs described below. Galileo recent data are 27 November 2026, not live telemetry; DOP is dimensionless and lacks independent full-orbit validation. Browser validation is partial; HTTP workflow/build evidence is in [FINAL_FULLSTACK_REPORT.md](FINAL_FULLSTACK_REPORT.md).

Frontend tests/build: `cd frontend && npm test && npm run build`. Actual local verification from repository root: `conda run -n cutoff python -m scripts.verify_fullstack`; frontend parser check: `cd frontend && node --experimental-strip-types scripts/check-local-integration.mjs`. Basemap internet access can be required. The backend's absence of acquisition calls does not make basemap providers offline.

Final validation: **28 November 2026**, branch **backend**, Python **3.12.16**, Conda **cutoff**. Baseline backend demonstration and local Sentinel-1 observations are verified. This does not certify operational readiness or frontend rendering.

## Startup and preflight

Use the exact current backend working-tree snapshot and its local data; the data trees are mostly excluded from Git. From this machine:

```sh
cd /Users/samirbk/Cutoff
git branch --show-current
conda run -n cutoff python -m scripts.validate_backend_artifacts
conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Expected branch: `backend`; validator is **read-only** and verifies 63 registered local files plus independently recomputes satellite grids/statistics/roads. Do not use an acquisition CLI for demo setup. No CDSE credentials or API keys are required for existing local observations, simulations or preparedness. Existing `.env` can contain local configuration; never share it or display its contents.

API base: `http://127.0.0.1:8000/api/v1`; Swagger: `http://127.0.0.1:8000/docs`; schema: `http://127.0.0.1:8000/openapi.json`; aggregate readiness: `http://127.0.0.1:8000/api/v1/status`; liveness: `http://127.0.0.1:8000/health`. Compare capabilities individually. Expect emergency destinations, genuine Galileo evidence, independent OSNMA and actual EWSS delivery to remain unavailable. Keep the unauthenticated server private/loopback.

## Baseline five-stage sequence and independent satellite layer

| Screen/stage | Actual calls and operator action |
| --- | --- |
| 1. Situation/scenario | GET `/scenarios`, GET `/status`; choose an actual returned scenario and supported timestamp. GET `/exposure/summary`, `/exposure/timeseries`, `/exposure/layers`. These are historical FMI observations and uncalibrated environmental context. |
| Independent Sentinel-1 evidence | GET `/satellite/status`, `/satellite/acquisitions`, `/satellite/summary`, `/satellite/layers`. Use the returned preview URLs for seven PNG image panels. Label **Sentinel-1 Observed Radar Change**. The road GeoJSON is map-ready; PNG plots are not georeferenced overlays. |
| 2. Defensive rehearsal | POST `/simulations` in baseline mode with **empty** `hypothetical_disruptions`; retain `simulation_id`; retrieve its summary/layers. |
| 3. Population consequences | POST `/impact` with that simulation ID, then summary/layers; retain `impact_id`. Default no anchors means structural directed connectivity only. Show unassociated cells, estimated/fractional counts and zero conservation difference. |
| 4. Local preparedness | POST `/preparedness/plans` with that impact ID. Retain `response.plan.plan_id` and evidence package ID; GET `/preparedness/plans/{plan_id}/evidence`. Show draft/review status and evidence. Do not approve a plan as part of this baseline script. |
| 5. Conditional facility/communication assessment | GET `/safehaven/status`, `/safehaven/facilities`, `/safehaven/layers`; select an actually associated public facility. POST `/safehaven/accessibility` or `/safehaven/route` with the same simulation and an explicit analytical road-node origin. GET `/safehaven/galileo/status`; optionally POST `/safehaven/alerts/preview` with matching plan/simulation IDs. Show unknown emergency status and **Exercise / not transmitted**. |

Exact bodies/fetch examples and dependency refresh rules are in [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md); satellite schemas/units/PNG semantics are in [SENTINEL1_OBSERVATIONS.md](SENTINEL1_OBSERVATIONS.md). Every subsequent result must use the active upstream IDs. Changing scenario/time or hypothetical availability invalidates simulation-dependent impact, plan, route comparison and warning selection. Changing impact anchors/direction invalidates its plan/preview. Satellite pair/run identity is independent retrospective evidence; never use the 29 December scene as pre-storm knowledge.

To execute the complete checked baseline API sequence against your running backend:

```sh
conda run -n cutoff python -m scripts.verify_final_backend
```

This loopback-only client performs the baseline workflow, optional satellite reads, representative errors/CORS checks and repeated timings. It reuses deterministic baseline artifacts, never chooses disruptions, acquires imagery, changes review state or sends warnings. It writes a new timestamped integration report. It can take roughly a minute on this machine; show stage progress rather than repeatedly launching it. The independent final-validation server was additionally instrumented to block external traffic and disable acquisition credentials; a normal server does not itself enforce that temporary audit firewall.

## Actual verified results / offline fallback

Resolve IDs from APIs rather than hardcoding them into frontend code. This final run used:

| Result | Verified identity/path |
| --- | --- |
| Scenario | `hannes_2025` |
| Baseline simulation | `sim_9cd6f4f7e4a23796bccc3e329e025b6f` |
| Impact | `impact_081be99aecd63435708fb8e671f8e1df` |
| Preparedness draft | `plan_3e2dca7d0c14acc576bb514af5cec9e5` |
| Facility | `facility_06d6d0c8ef6681716e29a507` — Soljan lastentalo |
| Analytical origin | `10594938758` |
| Exercise preview | `preview_8449a87fc85922069c670825ab58ad97` |
| Satellite comparison | `1d512d8d7ef4a13c62c741f1` |

Actual outbound baseline/scenario distance is **1552.948866 m**, delta zero. This measures selected directed road edges to an associated node; entrance/mode permissions/safety are unverified. The facility is a public listing, not an emergency destination.

Offline artifacts: `data/results/simulations/sim_9cd6f4f7e4a23796bccc3e329e025b6f/`, `data/results/impact/impact_081be99aecd63435708fb8e671f8e1df/`, `data/results/preparedness/plan_3e2dca7d0c14acc576bb514af5cec9e5/`, and `data/results/safehaven/alerts/preview_8449a87fc85922069c670825ab58ad97/`. Satellite analysis is `data/processed/sentinel1/1d512d8d7ef4a13c62c741f1/summary.json`, `road_observations.geojson`, aligned/change/mask TIFFs; seven PNGs are in `data/results/sentinel1/1d512d8d7ef4a13c62c741f1/` (`before_vv`, `after_vv`, `before_vh`, `after_vh`, `delta_vv`, `delta_vh`, `valid_overlap`, each `.png`). The actual API responses are in `data/results/integration/phase12_20261128T124932631725Z/api_examples.json`.

All these paths are checked in the final report. Display existing PNGs or read persisted summaries if a live demo needs a fallback; no new acquisition is authorised. For local reprocessing only: `conda run -n cutoff python -m scripts.build_satellite_observations` reuses acquired bytes. Basemap tiles/font/CDN/frontend dependencies may require connectivity; **only backend offline operation is verified**.

## Disruptive demonstration gate

No approved disruptive real-data exercise exists in the inspected scenario inputs or validated saved simulations. Placeholder examples and isolated synthetic tests are not operator approval. Baseline success is not a demonstrated disruptive real-data scenario. Do not derive closures from radar/exposure or select roads to maximise impact.

An authorised operator must supply the exact physical-road IDs and explicit unavailability assumptions, reason, mode and supported observation timestamp, plus documented exercise approval/scope. The existing API permits 1–1000 unique changes for nonbaseline modes; `availability` is only `unavailable`, `hypothetical` must literally be true, reason is 10–1000 characters, description 10–1500 characters and configuration version is 1.0.0. Both directed representations of the selected physical reference are handled by the existing engine. Unknown references are rejected. This is the existing schema, not a new endpoint.

**Contract-only placeholder — not executed; replace the ID/reasons with explicitly approved inputs before POST `/api/v1/simulations`:**

```json
{
  "scenario_id": "hannes_2025",
  "scenario_type": "storm_rehearsal",
  "weather_timestamp": "2025-12-27T22:00:00Z",
  "hypothetical_disruptions": [
    {
      "physical_segment_id": "OPERATOR_SUPPLIED_APPROVED_PHYSICAL_SEGMENT_ID",
      "availability": "unavailable",
      "hypothetical": true,
      "reason": "REPLACE with the explicit approved defensive exercise assumption and its scope."
    }
  ],
  "model_configuration_version": "1.0.0",
  "route": null,
  "description": "REPLACE with the approved hypothetical defensive exercise description; not observed historical closures."
}
```

After a separately approved exercise: retain the returned simulation ID, POST `/impact`, then `/preparedness/plans`, fetch evidence/layers, and optionally assess a public facility/route and generate the matching Exercise preview. Preserve inbound/outbound distinctions, conservation and study-boundary uncertainty. Full schemas are in `docs/openapi.json` (`SimulationRequest`, `RoadAvailabilityChange`).

## Recovery and operating guidance

- Restart: Ctrl+C the server you started, then rerun the startup command. Settings are cached; restart after configuration changes. Stop the temporary demo server cleanly when done.
- Port conflict: do not kill an unknown process. Stop your own prior server or deliberately choose another port and update the frontend API base. Uvicorn `--host/--port` control the listener separately from Settings values.
- CORS: scheme, hostname and port must match. Defaults allow localhost/127.0.0.1 on 5173 and 3000, credentials disabled. Use an explicit `CUTOFF_CORS_ORIGINS` JSON array and restart. Do not use wildcard CORS or credential cookies for this demo.
- Separate machines: each machine's loopback refers to itself. Deliberately bind the backend to its private LAN address and permit the exact frontend origin only after operator/network review. Point the teammate's frontend at that backend LAN address; never expose the unauthenticated prototype publicly.
- Missing/stale/corrupt artifacts: 503 or false capability; run the read-only validator, check the copied source snapshot/data tree and registry paths. Do not silently reacquire imagery, bypass fingerprints or overwrite raw data. Preserve nanosecond file mtimes during transfer where possible: older status readers use recorded size/mtime. A matching-SHA copy with different timestamps can require controlled revalidation by the backend maintainer.
- Invalid IDs/timestamps: use the currently returned upstream IDs and available observation timestamps. 404 means unknown/unavailable identity/time; 422 malformed/unsupported input. A 409 emergency-purpose route means evidence is absent, not a reason to relabel an ordinary facility as verified.
- Optional gaps: continue core baseline analysis; show unavailable Galileo, OSNMA, emergency readiness and delivery explicitly. Never manufacture a green capability badge.
- Performance: aggregate status repeats at about **2.260 s** on this machine; poll deliberately (for example every 10 s or on selection changes), not every render. Simulation POST with persisted inputs is about **1.304 s**. Keep loading states and reuse returned IDs. No additional caching architecture was added.

See [PHASE12_REPORT.md](PHASE12_REPORT.md) for complete evidence, timings, readiness and limitations, and [HANDOVER_INVENTORY.md](HANDOVER_INVENTORY.md) for the exact submission/data requirements.
