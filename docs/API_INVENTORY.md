# Actual backend API inventory

Generated from the current executed OpenAPI contract. Source-inspected HTTP errors supplement OpenAPI-declared responses; not every runtime HTTPException is declared by older routes. An untyped response is documented honestly rather than assigned an invented schema.

OpenAPI version: `3.1.0`. API application version: `0.1.0`.

Interactive documentation: `/docs`, `/redoc`; schema: `/openapi.json`. These documentation routes are not business operations in the OpenAPI paths.

## Health

None; liveness only. Does not establish data/scientific/operational readiness.

### GET /health

Health

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **HealthResponse**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: None; liveness only.
- Limitations: Does not establish data/scientific/operational readiness.

### GET /api/v1/health

Health

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **HealthResponse**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: None; liveness only.
- Limitations: Does not establish data/scientific/operational readiness.

## Datasets

Local manifest. Required-source validation checklist; optional pending sources remain unavailable. Legacy simulation_ready=false is conservative.

### GET /api/v1/datasets

List Datasets

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Local manifest.
- Limitations: Required-source validation checklist; optional pending sources remain unavailable. Legacy simulation_ready=false is conservative.

### GET /api/v1/datasets/status

Dataset Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Local manifest.
- Limitations: Required-source validation checklist; optional pending sources remain unavailable. Legacy simulation_ready=false is conservative.

### GET /api/v1/datasets/{dataset_id}

Get Dataset

- Required path parameters: `dataset_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `dataset_id` (path): `{"type":"string","title":"Dataset Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 404, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Local manifest.
- Limitations: Required-source validation checklist; optional pending sources remain unavailable. Legacy simulation_ready=false is conservative.

## Preprocessing

Current preprocessing config/report and registered inputs. Read-only; does not run acquisition/preprocessing. Analysis geometry EPSG:3067.

### GET /api/v1/preprocessing/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Current preprocessing config/report and registered inputs.
- Limitations: Read-only; does not run acquisition/preprocessing. Analysis geometry EPSG:3067.

### GET /api/v1/preprocessing/report

Report

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 404, 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Current preprocessing config/report and registered inputs.
- Limitations: Read-only; does not run acquisition/preprocessing. Analysis geometry EPSG:3067.

## Network

Current validated baseline network. Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

### GET /api/v1/network/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **NetworkStatus**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Current validated baseline network.
- Limitations: Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

### GET /api/v1/network/summary

Summary

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **NetworkSummary**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Current validated baseline network.
- Limitations: Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

### GET /api/v1/network/nodes

Nodes

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **NetworkFeatureCollection**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Current validated baseline network.
- Limitations: Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

### GET /api/v1/network/edges

Edges

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **NetworkFeatureCollection**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Current validated baseline network.
- Limitations: Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

### GET /api/v1/network/population-associations

Associations

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **NetworkFeatureCollection**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Current validated baseline network.
- Limitations: Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

### POST /api/v1/network/route

Route

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **RouteRequest**, required.
- HTTP 200 response (application/json): **NetworkFeature**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Current validated baseline network.
- Limitations: Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.

## Exposure

Registered stored exposure generation and actual event observations. Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.

### GET /api/v1/exposure/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ExposureStatus**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Registered stored exposure generation and actual event observations.
- Limitations: Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.

### GET /api/v1/exposure/summary

Summary

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `timestamp` (query): `{"anyOf":[{"type":"string","maxLength":80},{"type":"null"}],"title":"Timestamp"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ExposureSummaryResponse**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Registered stored exposure generation and actual event observations.
- Limitations: Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.

### GET /api/v1/exposure/layers

Layers

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `timestamp` (query): `{"anyOf":[{"type":"string","maxLength":80},{"type":"null"}],"title":"Timestamp"}` optional.
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ExposureCollection**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Registered stored exposure generation and actual event observations.
- Limitations: Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.

### GET /api/v1/exposure/timeseries

Timeseries

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `physical_segment_id` (query): `{"anyOf":[{"type":"string","maxLength":100},{"type":"null"}],"title":"Physical Segment Id"}` optional.
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ExposureSeriesResponse**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Registered stored exposure generation and actual event observations.
- Limitations: Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.

### GET /api/v1/exposure/sensitivity

Sensitivity

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ExposureSensitivityResponse**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Registered stored exposure generation and actual event observations.
- Limitations: Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.

## Scenarios

Local scenario plus stored exposure timestamps. Historical weather context; no historical closure evidence.

### GET /api/v1/scenarios

List configured real study scenarios and supported defensive exercise modes

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ScenarioCatalog**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Local scenario plus stored exposure timestamps.
- Limitations: Historical weather context; no historical closure evidence.

## Simulations

Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes. Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

### GET /api/v1/simulations/status

Report defensive rehearsal input readiness, not operational safety

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SimulationStatus**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes.
- Limitations: Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

### POST /api/v1/simulations

Persist an explicit defensive rehearsal; never infer disruptions from exposure

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **SimulationRequest**, required.
- HTTP 200 response (application/json): **SimulationResult**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes.
- Limitations: Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

### GET /api/v1/simulations/{simulation_id}

Get Simulation

- Required path parameters: `simulation_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `simulation_id` (path): `{"type":"string","maxLength":36,"pattern":"^sim_[a-f0-9]{32}$","title":"Simulation Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SimulationResult**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes.
- Limitations: Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

### GET /api/v1/simulations/{simulation_id}/summary

Summary

- Required path parameters: `simulation_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `simulation_id` (path): `{"type":"string","maxLength":36,"pattern":"^sim_[a-f0-9]{32}$","title":"Simulation Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SimulationSummary**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes.
- Limitations: Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

### GET /api/v1/simulations/{simulation_id}/layers

Layers

- Required path parameters: `simulation_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `simulation_id` (path): `{"type":"string","maxLength":36,"pattern":"^sim_[a-f0-9]{32}$","title":"Simulation Id"}` required.
  - `layer` (query): `{"anyOf":[{"enum":["baseline_roads","scenario_roads","component_nodes","baseline_route","scenario_route"],"type":"string"},{"type":"null"}],"title":"Layer"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SimulationLayers | FeatureCollection**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes.
- Limitations: Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

### POST /api/v1/simulations/{simulation_id}/route

Compare an explicitly selected route using the saved rehearsal source snapshot

- Required path parameters: `simulation_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `simulation_id` (path): `{"type":"string","maxLength":36,"pattern":"^sim_[a-f0-9]{32}$","title":"Simulation Id"}` required.
- JSON body: **RouteSelection**, required.
- HTTP 200 response (application/json): **RouteComparison**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes.
- Limitations: Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.

## Population impact

Existing saved compatible simulation plus registered population associations. Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.

### GET /api/v1/impact/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ImpactStatus**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Existing saved compatible simulation plus registered population associations.
- Limitations: Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.

### POST /api/v1/impact

Calculate estimated population accessibility under saved scenario assumptions, not historical isolation

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **ImpactRequest**, required.
- HTTP 200 response (application/json): **ImpactResult**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing saved compatible simulation plus registered population associations.
- Limitations: Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.

### GET /api/v1/impact/{impact_id}

Result

- Required path parameters: `impact_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `impact_id` (path): `{"type":"string","pattern":"^impact_[a-f0-9]{32}$","title":"Impact Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ImpactResult**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing saved compatible simulation plus registered population associations.
- Limitations: Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.

### GET /api/v1/impact/{impact_id}/summary

Summary

- Required path parameters: `impact_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `impact_id` (path): `{"type":"string","pattern":"^impact_[a-f0-9]{32}$","title":"Impact Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ImpactSummary**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing saved compatible simulation plus registered population associations.
- Limitations: Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.

### GET /api/v1/impact/{impact_id}/layers

Layers

- Required path parameters: `impact_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `impact_id` (path): `{"type":"string","pattern":"^impact_[a-f0-9]{32}$","title":"Impact Id"}` required.
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ImpactLayer**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing saved compatible simulation plus registered population associations.
- Limitations: Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.

## Preparedness

Existing impact and matching simulation; local deterministic evidence. Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.

### GET /api/v1/preparedness/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **PreparednessStatus**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Existing impact and matching simulation; local deterministic evidence.
- Limitations: Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.

### POST /api/v1/preparedness/plans

Generate local deterministic advisory recommendations; draft only, no operational commands

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **PlanRequest**, required.
- HTTP 200 response (application/json): **PlanResponse**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing impact and matching simulation; local deterministic evidence.
- Limitations: Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.

### GET /api/v1/preparedness/plans/{plan_id}

Plan

- Required path parameters: `plan_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `plan_id` (path): `{"type":"string","pattern":"^plan_[a-f0-9]{32}$","title":"Plan Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **PlanResponse**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing impact and matching simulation; local deterministic evidence.
- Limitations: Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.

### GET /api/v1/preparedness/plans/{plan_id}/evidence

Evidence

- Required path parameters: `plan_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `plan_id` (path): `{"type":"string","pattern":"^plan_[a-f0-9]{32}$","title":"Plan Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **EvidencePackage**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing impact and matching simulation; local deterministic evidence.
- Limitations: Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.

### POST /api/v1/preparedness/plans/{plan_id}/review

Explicit unauthenticated demo review; exercise approval never authorises real operations

- Required path parameters: `plan_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `plan_id` (path): `{"type":"string","pattern":"^plan_[a-f0-9]{32}$","title":"Plan Id"}` required.
- JSON body: **ReviewRequest**, required.
- HTTP 200 response (application/json): **ReviewState**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Existing impact and matching simulation; local deterministic evidence.
- Limitations: Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.

## SafeHaven

Approved validated public facilities; routes also need an existing saved simulation and node ID. Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

### GET /api/v1/safehaven/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SafeHavenStatus**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Approved validated public facilities; routes also need an existing saved simulation and node ID.
- Limitations: Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

### GET /api/v1/safehaven/facilities

Facilities

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **FacilityList**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Approved validated public facilities; routes also need an existing saved simulation and node ID.
- Limitations: Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

### GET /api/v1/safehaven/facilities/{facility_id}

Facility

- Required path parameters: `facility_id`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `facility_id` (path): `{"type":"string","pattern":"^facility_[a-f0-9]{24}$","title":"Facility Id"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **FacilityDetail**.
- Expected errors: 404, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Approved validated public facilities; routes also need an existing saved simulation and node ID.
- Limitations: Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

### GET /api/v1/safehaven/layers

Layers

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **FacilityLayer**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Approved validated public facilities; routes also need an existing saved simulation and node ID.
- Limitations: Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

### POST /api/v1/safehaven/accessibility

Authority-facing baseline/scenario accessibility to a public facility; no shelter suitability claim

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **SafeHavenRouteRequest**, required.
- HTTP 200 response (application/json): **SafeHavenRouteResult**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Approved validated public facilities; routes also need an existing saved simulation and node ID.
- Limitations: Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

### POST /api/v1/safehaven/route

Conditional existing-network route comparison, not guaranteed safe civilian guidance

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **SafeHavenRouteRequest**, required.
- HTTP 200 response (application/json): **SafeHavenRouteResult**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Approved validated public facilities; routes also need an existing saved simulation and node ID.
- Limitations: Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.

## Galileo capability

No receiver inputs supported in this version. Unknown Galileo participation, unavailable OSNMA; capability reporting is not signal processing.

### GET /api/v1/safehaven/galileo/status

Galileo

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **GalileoStatus**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: No receiver inputs supported in this version.
- Limitations: Unknown Galileo participation, unavailable OSNMA; capability reporting is not signal processing.

## Warning exercise preview

Matching existing preparedness plan and simulation. CAP-style local Exercise preview; not official, not transmitted/satellite-received, no affected-area invention.

### POST /api/v1/safehaven/alerts/preview

Local CAP-style exercise JSON only; no authority approval, satellite receipt or transmission

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **AlertPreviewRequest**, required.
- HTTP 200 response (application/json): **AlertPreview**.
- Expected errors: 404, 409, 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Matching existing preparedness plan and simulation.
- Limitations: CAP-style local Exercise preview; not official, not transmitted/satellite-received, no affected-area invention.

## Application integration

Existing status services and validated local artifacts. Read capabilities independently; no operational all-clear or frontend rendering claim.

### GET /api/v1/status

Separate software, data, demo and unavailable operational capabilities

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **ApplicationStatus**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Existing status services and validated local artifacts.
- Limitations: Read capabilities independently; no operational all-clear or frontend rendering claim.

## Satellite observations

Validated local Sentinel-1 before/after pair and offline analysis generation. Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.

### GET /api/v1/satellite/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SatelliteStatus**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Validated local Sentinel-1 before/after pair and offline analysis generation.
- Limitations: Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.

### GET /api/v1/satellite/acquisitions

Scene List

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SatelliteAcquisitions**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Validated local Sentinel-1 before/after pair and offline analysis generation.
- Limitations: Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.

### GET /api/v1/satellite/summary

Summary

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SatelliteSummary**.
- Expected errors: 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Validated local Sentinel-1 before/after pair and offline analysis generation.
- Limitations: Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.

### GET /api/v1/satellite/layers

Layers

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":5000,"minimum":1,"default":500,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **SatelliteLayer**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Validated local Sentinel-1 before/after pair and offline analysis generation.
- Limitations: Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.

### GET /api/v1/satellite/previews/{name}

Preview

- Required path parameters: `name`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `name` (path): `{"type":"string","pattern":"^(before_vv|after_vv|before_vh|after_vh|delta_vv|delta_vh|valid_overlap)\\.png$","title":"Name"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (image/png): **string (binary PNG)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Validated local Sentinel-1 before/after pair and offline analysis generation.
- Limitations: Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.

## Galileo modelled geometry

Validated local FINPOS navigation files and precomputed geometry generation. Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/status

Status

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **GalileoAnalysisStatus**.
- Expected errors: none expected for ordinary valid service execution.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/datasets

Datasets

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/summary

Summary

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `dataset_id` (query): `{"enum":["historical","recent"],"type":"string","default":"historical","title":"Dataset Id"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/visibility

Visibility

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `dataset_id` (query): `{"enum":["historical","recent"],"type":"string","default":"historical","title":"Dataset Id"}` optional.
  - `offset` (query): `{"type":"integer","minimum":0,"default":0,"title":"Offset"}` optional.
  - `limit` (query): `{"type":"integer","maximum":1500,"minimum":1,"default":250,"title":"Limit"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/geometry

Geometry

- Required path parameters: none.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `dataset_id` (query): `{"enum":["historical","recent"],"type":"string","default":"historical","title":"Dataset Id"}` optional.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/previews

Previews

- Required path parameters: none.
- Required query parameters: none.
- JSON body: **none**, optional / absent.
- HTTP 200 response (application/json): **untyped JSON object (current contract)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

### GET /api/v1/galileo/previews/{dataset_id}/{name}

Preview

- Required path parameters: `dataset_id`, `name`.
- Required query parameters: none.
- All parameters (actual defaults/constraints are retained in OpenAPI):
  - `dataset_id` (path): `{"enum":["historical","recent"],"type":"string","title":"Dataset Id"}` required.
  - `name` (path): `{"enum":["skyplot.png","visibility.png","dop.png"],"type":"string","title":"Name"}` required.
- JSON body: **none**, optional / absent.
- HTTP 200 response (image/png): **string (binary PNG)**.
- Expected errors: 422, 503.
- OpenAPI-declared statuses: 200, 422.
- Workflow dependencies: Validated local FINPOS navigation files and precomputed geometry generation.
- Limitations: Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.

## Error interpretation

Validation errors are FastAPI `HTTPValidationError` (`detail` list); application errors generally use `{"detail":"..."}`. A missing optional capability may instead be an explicit HTTP-200 unavailable result. Unknown IDs: 404; malformed input: 422; evidence/review conflict: 409; missing/stale/corrupt prerequisites: 503. Unreachable simulation/SafeHaven route comparisons are ordinary model outcomes with null route/distance, while the standalone network route uses 409. Health remains liveness only.

JSON schemas, required body fields, enum values and constraints are preserved verbatim in [openapi.json](openapi.json). No analytical engine or old request contract is replaced by this inventory.
