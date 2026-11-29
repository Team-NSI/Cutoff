# Frontend integration quick-start and data contracts

## Phase 14 current integration

The merged React/Vite/Cesium frontend is present. Work is uncommitted on `feature/final-galileo-integration` based on main `1979a8b`; frontend changes are limited to evidence/API integration. Run `cd frontend && npm run dev -- --port 5173 --strictPort`; open `http://127.0.0.1:5173/`. Default API origin is `http://127.0.0.1:8000` (`VITE_API_BASE_URL` may include `/api/v1`). Do not set it blank without a same-origin API proxy. No private credentials belong in VITE_ variables.

The Hannes overview now provides Galileo datasets/summary/epoch table/figures from `/api/v1/galileo/*`, all seven radar images plus actual acquisition facts, and baseline-dependent SafeHaven/warning controls. Conditional routes use explicit analytical node IDs and the returned simulation ID; warning previews require the matching plan ID. Changing selection invalidates dependent results. No live receiver or verified emergency capability is claimed. See [FINAL_FULLSTACK_REPORT.md](FINAL_FULLSTACK_REPORT.md) for the actual HTTP/build evidence and partial browser coverage.

The following sections retain the existing backend contracts; earlier statements about a placeholder-only frontend describe the pre-integration handover.

This is a backend API handover, not confirmation of frontend rendering. Work stays on `backend`; frontend files were not modified. Teammates confirmed development port **5173**. This checkout has only a frontend placeholder/example, so the separately developed frontend must still be connected and rendered by its team.

## 1. Start the backend

From the repository root:

```sh
cd /Users/samirbk/Cutoff
conda activate cutoff
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Equivalent command without activating the shell:

```sh
conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- API base: `http://127.0.0.1:8000/api/v1`
- Health: `http://127.0.0.1:8000/health`
- Swagger: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Live schema: `http://127.0.0.1:8000/openapi.json`
- Exported schema: [openapi.json](openapi.json)
- Every method/path/parameter/body/response/dependency/error: [API_INVENTORY.md](API_INVENTORY.md)

The frontend runs separately, typically at `http://localhost:5173` or `http://127.0.0.1:5173`. The API is on port **8000**, not the frontend dev port. Restart the backend after environment changes because settings are cached.

## 2. CORS and network access

Existing `CUTOFF_CORS_ORIGINS` uses a JSON array. Defaults explicitly allow localhost/127.0.0.1 on ports 5173 and 3000, no credentials, and GET/POST. This covers the confirmed 5173 requirement without a config change or wildcard. Example override in the existing backend `.env`:

```dotenv
CUTOFF_CORS_ORIGINS='["http://localhost:5173","http://127.0.0.1:5173"]'
```

Origins include scheme, hostname and port; `localhost` and `127.0.0.1` are different origins. Do not add path components. JSON bodies should send `Content-Type: application/json`; browsers preflight POST requests. A rejected origin has no allow-origin response, even when a direct nonbrowser request succeeds. No credential cookies are required; do not set `credentials: "include"` for this demo.

On another machine, `localhost`/`127.0.0.1` refer to that machine, not the backend host. Separate-machine testing requires **deliberate operator configuration**: bind Uvicorn to the backend's private LAN interface (for example `--host <backend-private-LAN-IP>`), permit the exact frontend private origin through `CUTOFF_CORS_ORIGINS`, set the frontend's API base to `http://<backend-private-LAN-IP>:8000/api/v1`, and arrange trusted-network/firewall access. Uvicorn's explicit `--host/--port` determine the listener; changing `CUTOFF_HOST` alone does not override those CLI flags. No LAN/public binding was enabled by this phase.

Do not expose this unauthenticated backend publicly. Review endpoints are demonstration functionality, not secure authorisation. CORS is not authentication or network access control. Actual same-machine loopback HTTP and configured-origin preflight were tested; separate-machine networking and frontend rendering were not.

## 3. Recommended screen/workflow sequence

No new orchestration endpoint is needed: the existing APIs already form a clear sequential chain. Use their underlying IDs directly and preserve stage-specific errors. The only new endpoint is `GET /api/v1/status`, which composes existing status helpers without new analytical engines or internal self-HTTP calls.

| Screen/stage | Calls and dependencies |
|---|---|
| Startup/capabilities | `GET /health`, `GET /api/v1/status`; optionally dataset/subsystem status for detail. Liveness does not imply data/operational readiness. |
| Scenario and time | `GET /api/v1/scenarios`; select an actual configured scenario and one of `available_weather_timestamps_utc`. |
| Environmental context | `GET /api/v1/exposure/summary?timestamp=<encoded ISO time>`, `/layers`, `/timeseries`, `/sensitivity`. Summary weather is the actual selected observation; default is actual event peak. |
| Baseline network | `GET /api/v1/network/nodes`, `/edges`, `/summary`. Retain original string node IDs. |
| Rehearsal | `POST /api/v1/simulations`; retain `simulation_id`. Read `/{id}/summary`, `/{id}/layers`; optionally compare a route with `POST /{id}/route`. |
| Population impact | `POST /api/v1/impact` with that simulation; retain `impact_id`. Read summary and original-cell GeoJSON. |
| Local preparedness | `POST /api/v1/preparedness/plans` with that impact; retain `response.plan.plan_id` and `evidence_package_id`. Read evidence and current review state. |
| Public facilities | `GET /api/v1/safehaven/status`, `/facilities`, `/layers`, `/facilities/{id}`. Optional; unavailable facilities do not block core analysis. |
| Facility assessment | After user selects a public facility and analytical origin, `POST /api/v1/safehaven/accessibility` or `/route` with the same simulation. Default authority-assessment purpose is not civilian shelter guidance. |
| Positioning gap | `GET /api/v1/safehaven/galileo/status`; display unknown/unavailable, never authenticated. |
| Local warning preview | `POST /api/v1/safehaven/alerts/preview` using the matching plan and simulation. Display every Exercise/not-transmitted flag. |

The workflow runs entirely over existing local data; POST creation persists validated versioned results and identical requests reuse IDs. An older saved result can be incompatible with changed engine code; handle 409 explicitly rather than replacing sources behind the user's back. Do not trigger upstream downloads or preprocessing from frontend requests.

## 4. Fetch examples using actual implemented contracts

Documentation only; no frontend SDK/package is introduced.

```javascript
const BASE = "http://127.0.0.1:8000/api/v1";
async function api(path, body) {
  const response = await fetch(`${BASE}${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? { Accept: "application/json" }
      : { Accept: "application/json", "Content-Type": "application/json" },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(`Backend request failed (${response.status})`);
    error.status = response.status;
    error.detail = data.detail; // string for application errors, array for validation errors
    throw error;
  }
  return data;
}

const capabilities = await api("/status");
const { scenarios } = await api("/scenarios");
const scenario = scenarios[0]; // UI should let the operator select an available scenario
const exposure = await api("/exposure/summary"); // actual observed peak by default
const timestamp = exposure.summary.weather.timestamp_utc;
const exposureLayer = await api(`/exposure/layers?${new URLSearchParams({ timestamp })}`);

const simulation = await api("/simulations", {
  scenario_id: scenario.scenario_id,
  scenario_type: "baseline",
  weather_timestamp: timestamp,
  hypothetical_disruptions: [],
  model_configuration_version: scenario.model_configuration_version,
  route: null,
  description: "Frontend integration baseline verification; no hypothetical road availability changes.",
});
const impact = await api("/impact", {
  simulation_id: simulation.simulation_id,
  estimation_method: "full_cell",
  reference_node_ids: [],
  accessibility_direction: "both",
  model_version: "1.0.0",
});
const preparedness = await api("/preparedness/plans", { impact_id: impact.impact_id });
const planId = preparedness.plan.plan_id; // envelope: not preparedness.plan_id
const reviewStatus = preparedness.review.status; // effective review, immutable plan stays draft
const evidence = await api(`/preparedness/plans/${planId}/evidence`);
const populationLayer = await api(`/impact/${impact.impact_id}/layers`);
const scenarioRoads = await api(`/simulations/${simulation.simulation_id}/layers?layer=scenario_roads`);
const preview = await api("/safehaven/alerts/preview", {
  plan_id: planId, simulation_id: simulation.simulation_id,
});
```

Optional authority-facing facility route after explicit UI selection:

```javascript
const route = await api("/safehaven/route", {
  simulation_id: simulation.simulation_id,
  origin_node_id: selectedOriginalNodeId,
  facility_id: selectedFacilityId,
  direction: "outbound", // "inbound" reverses the route
  routing_mode: "existing_road_network_permissions_unverified",
  purpose: "authority_assessment",
});
```

The existing catalog has no verified current emergency destination. `purpose="conditional_emergency_destination"` intentionally returns 409. Unsupported walking mode or coordinate fields return 422. This version accepts analytical road-node IDs only and keeps no citizen coordinate history.

The simulation `route` field, if supplied, accepts `{ "origin": "<existing node ID>", "destination": "<existing node ID>" }`. A route replay request to `/simulations/{id}/route` uses those two keys; SafeHaven instead uses `origin_node_id`, `facility_id` and `direction`. Do not confuse these request schemas.

## 5. Explicit disruptive-exercise handover gate

No approved disruptive real-data exercise is currently supplied. The baseline flow is complete; the disruptive end-to-end demo remains outstanding. Do not select roads automatically from exposure or optimise changes for impact.

The team must explicitly supply a valid existing physical reference and documented defensive hypothetical reason:

```json
{
  "scenario_id": "<available scenario ID>",
  "scenario_type": "storm_rehearsal",
  "weather_timestamp": "<actual available observation with timezone offset>",
  "hypothetical_disruptions": [
    {
      "physical_segment_id": "<explicitly chosen existing physical reference>",
      "availability": "unavailable",
      "hypothetical": true,
      "reason": "<team-supplied defensive exercise assumption, at least 10 characters>"
    }
  ],
  "model_configuration_version": "1.0.0",
  "route": null,
  "description": "<team-supplied exercise description, at least 10 characters>"
}
```

This is a contract template, **not an executed scenario or new application data**. `infrastructure_outage_exercise` also requires explicit changes; baseline requires an empty list. Source geometry stays real, changes stay hypothetical, population must still conserve and boundary uncertainty must remain visible. Ordinary exposure classes are not failure probabilities or historical closure records.

## 6. Geographic layers, units and missingness

Every frontend GeoJSON follows **EPSG:4326, coordinates `[longitude, latitude]`**. Do not reinterpret as projected metres. Internally EPSG:3067 is used for metric distances; output distance fields with `_m` are metres, gust/speed are m/s, tree cover is percent and population is fractional estimated people. Timestamps are offset-aware ISO-8601; URI-encode values, especially a `+02:00` offset (`URLSearchParams` handles this). No interpolation to off-grid timestamps occurs.

| Layer | Styling/identity fields and meaning |
|---|---|
| `/network/nodes` | Original `node_id`; preserve strings and keyed edge references. |
| `/network/edges` | `edge_id`, `u/v/key`, `physical_segment_id`, `metric_length_m`, geometry-origin flags. Directed lines are not unique physical infrastructure. |
| `/exposure/layers` | One physical reference, raw `exposure_index`, `relative_exposure_class`, timestamp, tree/optional height evidence. Fixed peak reference classes; zero and unavailable stay distinct. |
| `/simulations/{id}/layers?layer=baseline_roads` | Actual physical geometry with baseline presence, not verified road openness. |
| `...?layer=scenario_roads` | `available_in_model`, `availability`, `hypothetical_change_applied`, `hypothetical_reason`, original keyed references. Unavailable geometry remains for display; do not label as observed damage. |
| `...?layer=component_nodes` | Original nodes and baseline/scenario weak/strong membership. No invented community boundaries. |
| `...?layer=baseline_route` / `scenario_route` | FeatureCollection; empty when absent/unreachable. Check route comparison status to distinguish no request from no path. |
| `/impact/{id}/layers` | Real native GHSL cell polygons and IDs; `population_estimate`, separate area-weighted comparison, `primary_impact_category`, component IDs, association/direction/boundary evidence. |
| `/safehaven/layers` | Real public point coordinates, published type, nested `association`, `destination_status`; no fictional shelter designation. Coincident source records remain distinct. |

Exposure labels: `valid_zero`, `relative_lower`, `relative_middle`, `relative_upper`, `unavailable`; constant/all-zero reference handling has additional documented labels. Classes are relative within the study network and fixed across timestamps/sensitivities, not official hazard severity or failure probabilities. See [EXPOSURE_MODEL.md](EXPOSURE_MODEL.md).

Population labels: `modelled_accessibility_retained`, `modelled_accessibility_lost`, `baseline_accessibility_unavailable`, `boundary_uncertain_impact`, `population_unassociated`, `other_unavailable`. Categories are exclusive/conserved; separate fragmentation/distance indicators may overlap and must not be added to totals. Without reference nodes, loss means structural directed-network change, not emergency-service access. Preserve full precision for calculations; round display only. GHSL 2020 is not a live count of exact affected individuals.

Pagination uses `offset`/`limit` on network, exposure and impact collections (default 500, maximum 5000). Inspect `total`; request further pages rather than assuming the first response is the whole layer. Simulation layers return either a named bundle or a single selected collection. SafeHaven is the small complete catalog and has no pagination parameter. A same-node route may be available at zero distance with null geometry; never assume null line geometry always means failure. Other unavailable values are null, not zero; JSON must never be rendered as NaN/Infinity or coerced into invented measurements.

## 7. State and dependency refresh

Keep scenario ID, actual timestamp, simulation ID, impact ID, plan/package IDs and optional selected node/facility IDs in frontend state. Do not derive IDs from array positions or hardcode report hashes. Dataset/run IDs identify immutable generations and can change independently of scenario labels.

Changing scenario, timestamp, hypothetical assumptions or simulation route selection means creating/selecting the matching simulation and then refreshing dependent impact, preparedness, facility-route comparison and alert preview. Changing impact anchors/direction creates a different impact and invalidates its dependent plan/preview selections. A facility route must use the same simulation as the active workflow; an alert requires that plan's exact simulation. Changing facility selection only refreshes its assessment. Fetch current review state separately; a review change does not mutate generated evidence or authorise real operations.

Avoid enabling dependent actions until upstream IDs and capabilities exist. Keep cancelled/stale requests from overwriting state for a newer selection. POST requests can legitimately take longer than simple metadata reads; show stage-specific progress and retain the original error. Do not discard a valid impact merely because optional Galileo/facility data is unavailable.

## 8. Loading, errors and capabilities

`GET /status` separates `software_implemented`, `data_available`, `demonstration_ready` and `operational_capability` per capability, alongside health and explicit frontend/operational unverified flags. `baseline_backend_demo_ready` means the **core baseline** API chain is usable, not all external capabilities. Existing older status flags remain unchanged (some still conservatively say `simulation_ready=false`); use the dedicated simulation status or aggregate capability entry for that feature.

- 404: unknown artifact/ID or unacquired event timestamp; keep selection editable and obtain valid upstream IDs.
- 422: request validation, naive/malformed timestamp, unknown origin/anchor or unsupported mode; show returned detail.
- 409: incompatible recorded engine, invalid/stale review transition, or unverified emergency destination; do not silently bypass evidence requirements.
- 503: missing/stale/corrupt local prerequisite; show the stage as unavailable and ask the backend operator to inspect/rebuild offline. The frontend should not trigger acquisition/preprocessing.
- HTTP 200 can still mean an explicitly unavailable feature/route/capability. Standalone `/network/route` returns 409 for no path; simulation/SafeHaven comparisons return a structured unreachable outcome. Read the schema rather than globally treating all null routes as server errors.

Keep backend liveness separate from data readiness and frontend rendering. No unrestricted wildcard CORS, public deployment or authentication was added. TestClient and loopback Uvicorn verification do not prove that your frontend map component rendered correctly.

## 9. Labels and warnings that must remain visible

- Hypothetical disruptions/consequences are not observed Storm Hannes closures or historically isolated communities.
- Full-cell/area-weighted estimates, proximity associations, bounded-road context, unknown external routes and one-way direction matter.
- Preparedness is local deterministic advisory text with evidence, not an authorised command. Default review is draft; explicit exercise approval is not operational approval. Demo review lacks authentication.
- Public facility is not verified emergency shelter/warming availability. Opening/readiness/capacity remain unknown, association is not entrance access and modelled routes are not guaranteed safe.
- Browser coordinates do not prove Galileo participation. Show Galileo unknown and OSNMA unavailable; never show authenticated merely because coordinates are valid.
- Warning preview is Exercise, private preview only, not official, not transmitted or satellite-received. Severity/urgency/certainty unknown, no affected-area polygon. It is not actual EWSS delivery or full CAP validation.
- Historical station observations are not forecasts; exposure is not calibrated failure probability; optional heights/missing snow/gust direction remain missing/unknown.
- Local processing does not itself establish GDPR compliance or unrestricted data-publication safety.

## 10. Real executed examples and final demo checklist

The actual versioned HTTP run, IDs, representative response excerpts, capabilities and remaining blockers are linked in [PHASE11_REPORT.md](PHASE11_REPORT.md). Full successful and representative negative HTTP examples, actual status codes, CORS response and OpenAPI response are stored under its `data/results/integration/<execution>/` directory. Older phase examples are preserved. The checked-in [API_INVENTORY.md](API_INVENTORY.md) and [openapi.json](openapi.json) are exported from the actual running backend contract, not a proposed API.

Before the team demo: start the backend, connect the actual 5173 frontend, check its browser CORS/network console, render each actual layer, verify selection-refresh behavior, show optional capability gaps and preserve required labels. Supply a separately approved explicit defensive exercise only if a disruptive demo is desired. No such exercise is invented by this phase. Frontend rendering remains an outstanding team integration check, not a backend test result.


### Executed response excerpts

The following values are copied from the timestamped actual HTTP run, not templates. Large responses are deliberately excerpted; retain their full warning fields in the application.

`GET /health` → HTTP 200

```json
{
  "environment": "development",
  "service": "CutOff Rehearse",
  "status": "healthy",
  "version": "0.1.0"
}
```

`GET /api/v1/status` → HTTP 200 (selected fields)

```json
{
  "backend_health": "healthy",
  "baseline_backend_demo_ready": true,
  "frontend_rendering_verified": false,
  "operational_readiness_verified": false
}
```

Actual public-facility GeoJSON geometry (HTTP 200; first returned feature, properties omitted here):

```json
{
  "type": "Feature",
  "geometry": {
    "coordinates": [
      23.632426194879773,
      61.466877326791455
    ],
    "type": "Point"
  }
}
```

This is a public source location, with no verified emergency designation or access guarantee. Full feature properties and all executed request/response bodies are in the versioned `api_examples.json` linked from the report.


## Sentinel-1 retrospective observations

Phase 13A adds the optional [Sentinel-1 Observed Radar Change module](SENTINEL1_OBSERVATIONS.md): read-only satellite status/acquisitions/summary/road layers and seven labeled PNG previews. Actual 17→29 December 2025 scenes were verified, retrieved in EPSG:32634 and reprojected locally to a common EPSG:3067 grid. The road layer is EPSG:4326 longitude/latitude; PNGs are engineering figures, not map tiles. Preserve exploratory/causality/missing-data warnings and never show this as confirmed storm damage or pre-storm knowledge. Existing simulation/impact/preparedness IDs and Galileo readiness are unchanged. See the module guide for actual schemas, fetch examples, pixel coverage and source identities.


## Final Phase 12 handover

The [demo runbook](DEMO_RUNBOOK.md), [final fact sheet](FINAL_PROJECT_FACTS.md) and [final validation report](PHASE12_REPORT.md) consolidate the five-stage workflow above and independent Sentinel-1 layer. Actual final HTTP examples, cross-stage IDs, performance, offline evidence and required limitations are linked there. Backend-only offline operation is verified; frontend/basemap rendering remains a team integration check. Use returned IDs/run_id to refresh dependent state. Status takes about 2.26 s median here: avoid polling every render. No new satellite acquisition is authorised. Data and uncommitted source needed for handover are listed in [HANDOVER_INVENTORY.md](HANDOVER_INVENTORY.md).
