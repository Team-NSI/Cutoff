# CutOff Rehearse

Current launch path: [Render Free with private HTTPS artifact restore](docs/RENDER_FREE.md). This supersedes the paid-disk instructions below for the user's free service. Source through `71b1785` is published; the new Free-tier adaptation is pending review/publishing. The hosted backend is currently in bootstrap mode. Git alone does not contain the application data; private bundle storage and successful startup validation are required. Saved changes on Free are temporary.

Deployment preparation: [Render backend and Vercel frontend](docs/DEPLOYMENT.md). Configuration is local/uncommitted; no deployment or upload has occurred. The backend requires the validated application artifacts on persistent storage, not just a Git checkout.

Latest integration: teammate main `2d96a15` is merged locally as `12a6345`, with vulnerability/weather/map improvements preserved alongside Galileo and SafeHaven integration. Current combined checks: 376 backend tests, 43 frontend tests, 74 registered checksums and a passing production build. The Linux/amd64 Render image builds and validates restored artifacts. Additional edits remain uncommitted/unpushed. See [integration and deployment verification](docs/INTEGRATION_DEPLOYMENT_REPORT.md) for actual Linux/container and HTTP results.

Backend foundation for a space-enabled crisis preparedness and infrastructure resilience platform for the 12th CASSINI Hackathon.

## Current status

Phase 14 is prepared on `feature/final-galileo-integration`, based on merged main `1979a8b`. **Changes remain uncommitted/unpushed for review.** The merged React/Vite/Cesium frontend uses the existing FastAPI models; FINPOS Galileo broadcast navigation metadata and exploratory satellite geometry are integrated. See [Phase 14 report](docs/PHASE14_REPORT.md), [full-stack validation](docs/FINAL_FULLSTACK_REPORT.md), [Galileo observations](docs/GALILEO_OBSERVATIONS.md), [demo runbook](docs/DEMO_RUNBOOK.md) and [handover inventory](docs/HANDOVER_INVENTORY.md).

Actual checks: **368 backend tests, 74 registered checksums, 24 frontend tests, production build success, 59 backend HTTP requests, 6 frontend resources and 13 actual-response frontend-parser checks**. Native Chrome entry/workspace rendered; full browser workflow/console validation remains incomplete. Full-orbit independent numerical validation is not established. Historical Phase 12/13A reports preserve their original evidence.

Start backend from repository root: `conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`. In another terminal: `cd frontend && npm run dev -- --port 5173 --strictPort`. Frontend: `http://127.0.0.1:5173/`; Swagger: `http://127.0.0.1:8000/docs`; API: `http://127.0.0.1:8000/api/v1`. A Git checkout alone lacks required application artifacts; restore the reviewed bundle and validate first. No acquisition credentials are required for existing local evidence.

Radar changes are not confirmed damage; hypothetical closures are not historical events; GHSL counts are estimates. Public facilities are not verified emergency shelters. Predicted Galileo geometry is not measured reception/accuracy or receiver positioning; OSNMA and actual EWSS remain unavailable. Warning previews are local Exercise JSON. No approved disruptive real-data exercise exists. No external LLM is used and local processing does not certify GDPR compliance.

## Existing environment
Use the existing `cutoff` Conda environment with Python 3.12:

```sh
conda run -n cutoff python --version
```

`environment.yml` preserves the supplied export, its dependencies, and the conda-forge channel, with no machine-specific prefix. No additional installation is needed for this phase.

## Start the backend
From the repository root:

```sh
conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- Health: http://127.0.0.1:8000/health
- Capability status: http://127.0.0.1:8000/api/v1/status
- Versioned health: http://127.0.0.1:8000/api/v1/health
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json
- Datasets: http://127.0.0.1:8000/api/v1/datasets
- Dataset availability: http://127.0.0.1:8000/api/v1/datasets/status
- Dataset metadata: http://127.0.0.1:8000/api/v1/datasets/osm_roads (unknown IDs return 404)
- Preprocessing status: http://127.0.0.1:8000/api/v1/preprocessing/status
- Actual preprocessing report: http://127.0.0.1:8000/api/v1/preprocessing/report

Stop with Ctrl+C. Health responses contain `status`, `service`, `version`, and `environment`.

## Configuration
Defaults work without a `.env` file. For local overrides, copy `.env.example` to `.env` at the repository root. All supported variables are listed in that template and use the `CUTOFF_` prefix. Process environment variables override the file. CORS origins use a JSON array and default to explicit localhost/loopback origins on ports 3000 and 5173. Credentials are disabled; allowed methods are GET and POST for baseline routing.

Settings resolve paths independently of the working directory. A relative project root is anchored to the source repository; relative dataset paths are anchored to the configured project root. Absolute paths are also supported. Settings do not create directories or download files. The default `.env` location remains the source repository root even when the data project root is overridden.

Settings are cached per process; restart after changes. `CUTOFF_HOST` and `CUTOFF_PORT` provide application configuration values; Uvicorn's explicit `--host` and `--port` flags control its listener and must be changed separately when using the command above. Never commit secrets or local `.env` files.

## Architecture
- `backend/app/main.py`: application factory, metadata, lifecycle logging, CORS, and router registration.
- `backend/app/config.py`: Pydantic Settings and resolved project/data paths.
- `backend/app/api/router.py`: versioned route aggregation.
- `backend/app/api/routes/health.py`: shared unversioned/versioned liveness handler.
- `backend/app/schemas/health.py`: validated health response contract.
- `backend/app/schemas/dataset.py`: dataset metadata, validation reports and registry schema.
- `backend/app/services/dataset_service.py`: safe project paths, checksums, atomic registry replacement, and availability.
- `backend/app/services/acquisition.py`: bounded cached HTTP reads for acquisition scripts.
- `backend/app/api/routes/datasets.py`: read-only metadata/status routes; never triggers downloads.
- `backend/app/geospatial/study_area.py`: scenario configuration, UTC windows and metric study-area buffers.
- `backend/app/geospatial/validation.py`: raster/vector/graph/weather structural and coverage checks.
- `backend/app/geospatial/raster_io.py`: bounded cached range reads, CRS-aware native-grid extraction, product semantics and masked statistics.
- `backend/app/services/raster_acquisition.py`: shared real-raster acquisition, registration and engineering previews.
- `docs/raster_products.json`: exact verified default product URLs, years, versions, units, licenses and special values.
- `backend/app/geospatial/{road_preprocessing,forest_features,population_preprocessing,weather_preprocessing}.py`: real-data feature preparation and descriptive statistics.
- `backend/app/services/preprocessing_service.py`: verified-input orchestration, complete versioned generations, atomic registry publication, reproducible reruns and lightweight status.
- `backend/app/schemas/preprocessing.py`: documented preprocessing assumptions and safe output configuration.
- `data/scenarios/hannes_2025_preprocessing.config.json`: default 50 m buffer, all three sensitivity widths, population/missing-data rules and output directories.
- `backend/app/simulation/network_{model,validation}.py`: baseline graph, topology, mapping, components and boundary diagnostics.
- `backend/app/routing/baseline.py`: directed distance routing and nearest-node lookup.
- `backend/app/impact/population_association.py`: cell associations, threshold sensitivities and population conservation.
- `backend/app/services/network_service.py`, `schemas/network.py`, `api/routes/network.py`: offline publication, freshness and read-only baseline APIs.
- `backend/app/ai/`, `utils/`: reserved packages; responsibilities are described in AGENTS.md.
- `backend/tests/`: isolated configuration and HTTP tests without external services.
- `data/raw/`: original data folders for FMI, Copernicus, GHSL, Luke, roads, power, and facilities.
- `data/processed/`, `data/scenarios/`, `data/results/`: derived data, scenario inputs, and outputs.
- `data/manifest.json`: actual dataset metadata and explicit pending plans.
- `data/scenarios/hannes_2025.json`: user-supplied event dates, acquisition window and small study area, without impact results.
- `scripts/`, `notebooks/`, `docs/`: reproducible tooling, exploration, and documentation.

Preserve raw datasets, record provenance, and distinguish real, synthetic, and simulated data. Use EPSG:3067 for metric analysis in Finland and EPSG:4326 for frontend GeoJSON.

## Tests
From the repository root:

```sh
conda run -n cutoff python -m pytest backend/tests -v
```

Tests cover existing health/configuration behavior, registry upserts and atomic-write failure, unsafe paths, checksums, status changes, dataset API responses, geometry/CRS conventions, raster/vector/graph validation, historical weather coverage, local imports and bounded cached HTTP. All new fixtures are explicitly synthetic, temporary, and independent of provider availability.

## Acquire, import and validate datasets

Run commands sequentially from the repository root in the existing environment:

```sh
# Add missing planned source entries, preserving existing IDs.
conda run -n cutoff python -m scripts.register_dataset --planned
# Reuse a valid project road graph or the previous local experiment; no network.
conda run -n cutoff python -m scripts.acquire_roads --offline
# Allow a bounded small OSMnx request only if no suitable local graph exists.
conda run -n cutoff python -m scripts.acquire_roads
# Three historical FMI daily requests; successful responses are reused from cache.
conda run -n cutoff python -m scripts.acquire_weather
# Local fallback with explicit historical timestamps, station ID and units.
conda run -n cutoff python -m scripts.acquire_weather --import-csv path/to/hannes_long.csv
conda run -n cutoff python -m scripts.register_dataset path/to/verified_metadata.json
conda run -n cutoff python -m scripts.validate_data
conda run -n cutoff python -m scripts.validate_data --dataset-id fmi_weather
# Real raster products: cached on rerun, no global raster downloads.
conda run -n cutoff python -m scripts.acquire_tree_cover
conda run -n cutoff python -m scripts.acquire_population
conda run -n cutoff python -m scripts.acquire_forest_height
conda run -n cutoff python -m scripts.report_rasters
```

Use module execution (`-m scripts...`) so imports resolve from the repository root. The lightweight JSON registry supports a single writer; API reads can continue during atomic replacement. Registered paths cannot escape the project. Validation never rewrites original raw files. Structural validation and file presence do not establish scientific fitness; API reads flag missing files and files changed since validation.

Actual results: 183 road nodes, 368 directed edges, one weakly connected component, and an already-simplified 2026 OSM snapshot. FMI station 101118 provides 432 ten-minute observations each for gust, wind speed, direction and temperature from 2025-12-25 22:00 UTC through 2025-12-28 21:50 UTC. All 432 snow-depth observations are missing and remain missing. The prior November 2026 weather CSV is excluded. These are observations for retrospective replay, not historical forecasts or a validated prediction.

See [DATA_SOURCES.md](docs/DATA_SOURCES.md) for exact selected raster names/URLs, actual metadata/checksums, licensing, original-response provenance, reproducible commands and manual fallback instructions. Local raster imports use `--import-raster path/to/authentic_native_grid_subset.tif`; deliberately selected alternatives require complete verified `--product-metadata path/to/product.json`. Preview PNGs are under `data/results/previews/`; detailed measured metadata is in `data/results/raster_metadata_summary.json`. Original regional archives and unchanged provider byte ranges are preserved under raw storage; extracted GeoTIFFs are explicitly derived. Missing/special values never become zero. No global raster products were downloaded. Detailed project/scientific design documents are still unavailable.

## Historical scaffold plan (superseded; no new phase authorised)
Review the Phase 6 exposure results and limitations, then explicitly authorize a specification for hypothetical physical-road disruption assumptions and baseline comparisons. Exposure classes are not calibrated failure probabilities. Stop after Phase 6.

## Offline preprocessing

```sh
conda run -n cutoff python -m scripts.preprocess_data
# Explicit sensitivity choice for the main road layer; all three buffer layers remain available.
conda run -n cutoff python -m scripts.preprocess_data --buffer 25
conda run -n cutoff python -m scripts.preprocess_data --buffer 100
```

Defaults are in `data/scenarios/hannes_2025_preprocessing.config.json`; its location is configurable with `CUTOFF_PREPROCESSING_CONFIG_PATH`. The study area and 500 m acquisition margin remain unchanged. Buffer widths are engineering assumptions, not failure thresholds. Source checksums are verified before and after processing. Native forest pixel centres determine buffer inclusion. Only valid Luke values are converted from dm to m; missing/excluded values remain null and distinct.

Population geometry is projected, while original native cell IDs/rows/columns and fractional people-per-cell estimates remain unchanged. Default selection uses full cells with positive study-area intersection; a separate area-weighted comparison explicitly assumes uniform within-cell population. Neither total is an isolated/affected population result. Weather stays separate from roads; circular statistics handle ordinary wind direction and gust direction remains unknown.

Outputs are published under `data/processed/preprocessing/hannes_2025/<run_id>/{roads,population,weather}/` rather than overwriting acquired subsets. Road GeoPackage layers contain `nodes`, `directed_edges`, `physical_segments`, and `road_buffers`. Source/configuration/code fingerprints identify each complete generation. Identical valid reruns reuse existing output bytes; incomplete generations never become validated registry entries. Previews are under `data/results/previews/preprocessing/<run_id>/`. The latest report is `data/results/preprocessing_report.json`, with exact paths and checksums. Read-only API requests never trigger preprocessing and report stale/missing outputs instead of declaring them ready.

See [DATA_SOURCES.md](docs/DATA_SOURCES.md) for Phase 4B policies, actual results, known limitations and the current output tree.

## Phase 5 baseline network

```sh
conda run -n cutoff python -m scripts.build_network_model
```

This offline command resolves the active preprocessing generation through the registry, verifies source/output checksums and provenance, preserves the original keyed OSM MultiDiGraph, and publishes a separate metric baseline. No provider requests or new dependencies are needed. Configuration is in `data/scenarios/hannes_2025_network.config.json` (initial nearest-node threshold 250 m, boundary diagnostic band 100 m). These are engineering assumptions. The initial association threshold was chosen after inspecting the measured median 83.65 m and 90th percentile 249.34 m; the report also compares 100/250/500 m.

Outputs are versioned under `data/processed/network/hannes_2025/<run_id>/`: `baseline.graphml`, `physical_segment_mapping.json`, `population_associations.gpkg`, `population_associations.geojson`, `baseline_components.json` and `run_report.json`. The current report is `data/results/network_model_report.json`; four actual-data previews are under `data/results/previews/network/<run_id>/`. Identical valid reruns verify artifacts and preserve their bytes, manifest and timestamps. Single-writer publication registers only complete validated generations.

The actual baseline has 183 nodes, 368 keyed directed edges and 209 physical references, with one weak and one strong component. Routing uses metric geometry length, selects the correct parallel edge and returns its actual geometry. Population remains a fractional native-cell estimate, counted once per included cell. At 250 m, 320 cells associate and 35 remain unassociated; proximity does not verify access. External alternatives outside this small extract are missing, and boundary-adjacent nodes are only heuristic candidates.

Read existing artifacts through:

- `GET /api/v1/network/status`
- `GET /api/v1/network/summary`
- `GET /api/v1/network/nodes`
- `GET /api/v1/network/edges`
- `GET /api/v1/network/population-associations`
- `POST /api/v1/network/route` with `{"origin":"<existing node ID>","destination":"<existing node ID>"}`

Feature collections use EPSG:4326 and accept `offset` (default 0) and `limit` (default 500, maximum 5000). Route distance is in metres; no travel time is inferred. Unknown nodes return 404, unreachable directed destinations 409, malformed requests 422 and unavailable/stale artifacts 503. Same-node routes have distance zero, no edges and null geometry. Requests never build or acquire datasets. CORS permits GET and POST for configured origins, with no credentials. Status uses registry hashes plus file metadata for freshness; offline builds/integration checks rehash bytes.

The [exposure-model specification](docs/EXPOSURE_MODEL.md) documents the subsequent Phase 6 implementation and missing-data behavior. Height remains optional and missing values remain null. No verified facilities, road closures, disruptions or affected/isolated population are provided. `simulation_ready` is false; further model development requires explicit approval.

## Phase 6 explainable exposure

```sh
conda run -n cutoff python -m scripts.build_exposure_model
```

The offline model computes `100 * min(gust / reference, 1) * (mean_valid_tree_cover_percent / 100)` after validating nonnegative finite gusts, cover in 0–100 and a positive finite reference. Default configuration is `data/scenarios/hannes_2025_exposure.config.json`: 50 m buffer and 35 m/s reference. Required missing inputs give unavailable results; valid zero stays zero. Actual Luke heights are retained as evidence and never enter the primary score. This is relative wind–vegetation exposure, not road failure probability, total storm hazard or observed damage.

Actual peak-event results: 209 available physical scores, range 0–45.301641, mean 11.803695, median 11.739894. The measured peak gust is 20.4 m/s at 2025-12-27 22:00 UTC (Dec 28 00:00 Helsinki). Positive peak-score tertiles define fixed boundaries 8.860099 and 14.875221; zero/unavailable are separate and ties stay in the lower class. All timestamps and all nine 25/50/100 m × 25/35/45 m/s comparisons reuse these boundaries. Constant/all-zero references do not manufacture upper classes.

The full local Dec 27–28 event contains 288 observed timestamps, producing 60,192 stored physical-segment rows. Missing weather is never interpolated; ordinary wind direction is contextual, and gust direction is unknown. All segments use the same real station observation without fabricated spatial variation. The wider three-day source remains unchanged. Historical observations are not forecasts; source years differ, and actual closure calibration is unavailable.

Versioned artifacts are under `data/processed/exposure/hannes_2025/<run_id>/`: `road_exposure.gpkg`, `road_exposure.geojson`, `exposure_timeseries.csv`, `exposure_summary.json`, `exposure_sensitivity.json`, `run_report.json`. The latest report is `data/results/exposure_model_report.json`. Four actual-data previews are under `data/results/previews/exposure/<run_id>/`. Source and output checksums, shared upstream generations, formulas, geometry, temporal identity, height nulls and physical lengths are verified before registration. Unchanged valid reruns preserve bytes and timestamps.

Read-only APIs:

- `GET /api/v1/exposure/status`
- `GET /api/v1/exposure/summary?timestamp=<ISO timestamp with offset>` (default peak)
- `GET /api/v1/exposure/layers?timestamp=<ISO timestamp with offset>` (EPSG:4326 GeoJSON)
- `GET /api/v1/exposure/timeseries?physical_segment_id=<optional ID>` (default aggregate timeline)
- `GET /api/v1/exposure/sensitivity` (peak-event comparisons)

Feature/time-series pagination supports `offset` and `limit` (default 500, maximum 5000). Timestamp selection uses stored event observations only: malformed/naive timestamps return 422, unavailable/off-grid/outside-event timestamps 404. Unknown physical IDs return 404 and stale/missing artifacts 503. HTTP never builds, acquires or preprocesses data. `exposure_ready` is true only after successful output validation; `simulation_ready` remains false.

See [EXPOSURE_MODEL.md](docs/EXPOSURE_MODEL.md) for the mathematical specification, fixed class policy, supporting-height semantics, reproducible commands, API contracts and scientific limitations, and [DATA_SOURCES.md](docs/DATA_SOURCES.md) for measured results and exact output paths. Stop after Phase 6 pending further approval.


## Phase 8 population accessibility

First verify Phase 7 operational readiness and existing saved simulation IDs. Use an existing simulation; do not derive unavailable roads automatically from exposure.

```sh
conda run -n cutoff python -m scripts.build_population_impact <existing-simulation-id>
conda run -n cutoff python -m pytest backend/tests -v
```

The request accepts `simulation_id`, primary `estimation_method="full_cell"`, optional `reference_node_ids`, `accessibility_direction` (`outbound`, `inbound`, `both`) and `model_version="1.0.0"`. It accepts no user-supplied population counts. Full-cell estimates are primary; existing area-weighted estimates are a uniform-within-cell sensitivity. Each native cell remains in exactly one primary category; conservation uses an absolute tolerance of 1e-9 estimated people.

Without analytical anchors, results compare directed reachable road-node sets, not emergency-service access. With explicit anchors, outbound travel and inbound access are evaluated separately. Anchors are ordinary analytical road nodes, not invented hospitals or shelters. All results retain unverified physical access and external connectivity. Boundary-uncertain modelled losses are separate from other modelled losses; neither proves historical isolation.

- `GET /api/v1/impact/status`
- `POST /api/v1/impact`
- `GET /api/v1/impact/{impact_id}`
- `GET /api/v1/impact/{impact_id}/summary`
- `GET /api/v1/impact/{impact_id}/layers` (EPSG:4326; `offset=0`, `limit=500`, maximum 5000)

Outputs live under `data/results/impact/<impact_id>/`: validated request/result/summary, original-cell GeoJSON, separate weak/strong component views, structured evidence, a real-data preview and a checksum manifest. Identical requests reuse immutable outputs. Hypothetical impact artifacts follow Phase 7 local manifests and never enter the real-source registry as observed impacts. Numerical calculations remain in Python; no AI or demographic/resource inference is implemented.

See [POPULATION_IMPACT_MODEL.md](docs/POPULATION_IMPACT_MODEL.md) for definitions, category precedence, conservation, boundary assumptions, error codes and Phase 9 evidence handover; [SIMULATION_MODEL.md](docs/SIMULATION_MODEL.md) for the Phase 7 contract; and [DATA_SOURCES.md](docs/DATA_SOURCES.md) for actual verification/results. Stop after Phase 8 pending further approval.

## Phase 9 local deterministic preparedness

The preparedness operator uses **local Python rules and controlled evidence-based templates**. It uses no generative AI, external/local LLM, inference API, API key or model download. It consumes existing checksum-verified impacts and saved simulations; it does not generate road disruptions or resource needs.

```sh
# Dynamically select an existing compatible baseline impact.
conda run -n cutoff python -m scripts.build_preparedness_plan
# Or select an existing impact explicitly.
conda run -n cutoff python -m scripts.build_preparedness_plan --impact-id <existing-impact-id>
```

Recommendations preserve the distinction between observed weather, published geography, calculated exposure, hypothetical availability assumptions, computed population/accessibility consequences and unknown information. Every recommendation has a stable rule/version, exercise-review priority, rationale, traceable evidence IDs, limitations and mandatory human verification. No-disruption results do not produce unsupported urgent evacuation/deployment recommendations. Missing facility readiness is disclosed rather than invented.

- `GET /api/v1/preparedness/status`
- `POST /api/v1/preparedness/plans` with `{"impact_id":"<existing-impact-id>"}`
- `GET /api/v1/preparedness/plans/{plan_id}`
- `GET /api/v1/preparedness/plans/{plan_id}/evidence`
- `POST /api/v1/preparedness/plans/{plan_id}/review`

Plan responses contain immutable `plan` content plus separate current `review` state. Generation always defaults to draft. Review requires an explicit state transition and `expected_revision`; exercise approval additionally requires `acknowledge_exercise_only=true`. It authorises no operational commands. No authentication is added: review is demonstration functionality, not secure production authorisation. No reviewer names are collected.

Outputs under `data/results/preparedness/<plan_id>/` include `plan.json`, aggregate `evidence.json`, `validation.json`, versioned `rules.json` and `artifacts.json`; `review.json` exists only after an explicit action. Identical inputs preserve plan identity/content/bytes/timestamps. All claims are validated against controlled templates and existing evidence; prior datasets and registry remain unchanged. The full backend suite passes 298 tests, including offline real-baseline generation with outbound connections blocked and inference credentials absent.

See [PREPAREDNESS_OPERATOR.md](docs/PREPAREDNESS_OPERATOR.md) for rule definitions, privacy, review semantics and frontend contracts, and [PHASE9_REPORT.md](docs/PHASE9_REPORT.md) for actual executed IDs, generated text and API responses. Advice is not an emergency command; population is estimated, exposure is not failure probability, hypothetical consequences are not historical damage, and routes/facilities are not verified safe/ready. Local processing does not by itself establish GDPR compliance. Stop after Phase 9 pending further approval.


## Phase 10 SafeHaven

The user-approved public LIPAS query is limited to 1.5 km around the existing centre and at most 2 MB. No new study/road region is acquired. Publicly listed gyms/arenas are not automatically shelters or warming points. Current emergency opening, readiness and capacity remain unknown. Facilities outside the current network association policy are retained unmatched.

```sh
# Cached acquisition or new acquisition only with explicit approval for this exact query.
conda run -n cutoff python -m scripts.acquire_safehaven_facilities --approved-lipas-query
conda run -n cutoff python -m scripts.import_lipas_facilities data/raw/facilities/lipas/pirkkala_1500m_page_1.json
conda run -n cutoff python -m pytest backend/tests -v
```

- `GET /api/v1/safehaven/status`
- `GET /api/v1/safehaven/facilities`
- `GET /api/v1/safehaven/facilities/{facility_id}`
- `GET /api/v1/safehaven/layers`
- `POST /api/v1/safehaven/accessibility`
- `POST /api/v1/safehaven/route`
- `GET /api/v1/safehaven/galileo/status`
- `POST /api/v1/safehaven/alerts/preview`

Routes accept an existing simulation, analytical origin node, facility ID and inbound/outbound direction. Mode is `existing_road_network_permissions_unverified`: the imported source filter is unknown, so walking-mode claims are rejected. Default purpose is authority assessment; conditional emergency-destination requests require explicit current official designation/open/readiness evidence. No route is guaranteed safe and no citizen coordinate input/history is implemented. The warning endpoint accepts only a matching existing plan/simulation and returns Exercise/preview-only/not-transmitted/not-satellite-received/not-official JSON with Unknown severity and no invented affected area.

The complete suite passes 323 tests; all 44 registered local files verify, including seven new approved real facility/source-derived files. Source/pre-existing registry records remain unchanged. Real baseline routing, source identities, deterministic reruns and local no-network route/preview execution are verified. No genuine receiver, independent OSNMA verifier, verified emergency destination or actual EWSS transport is supplied. Therefore overall readiness is not claimed.

See [SAFEHAVEN_MODEL.md](docs/SAFEHAVEN_MODEL.md), [GALILEO_INTEGRATION.md](docs/GALILEO_INTEGRATION.md) and [PHASE10_REPORT.md](docs/PHASE10_REPORT.md) for exact source/approval, current outputs, executed API examples, actual route distances, privacy and separate readiness/blockers. Local processing is not a GDPR compliance determination. Stop after Phase 10; no commits, merges, pushes or automatic Phase 11 work.
