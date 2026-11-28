# Phase 11 development and integration readiness report

## Starting state

Work stayed on `backend`. The working tree was clean at entry: the earlier Phase 9/10 work had already been committed, contrary to the attachment's older starting-state description. No earlier work was discarded. The initial suite passed **323 tests**, and **44 registered local files** passed SHA-256 verification. No branch switching, commits, merges or pushes were performed in this phase.

## Implementation and contracts

Added one read-only endpoint, `GET /api/v1/status`, with separate software, data, demonstration and operational capability fields. It composes existing dataset, preprocessing, network, exposure, simulation, impact, preparedness, SafeHaven and Galileo status logic. Optional unavailable capabilities do not disable the core baseline chain. Existing response contracts and conservative legacy status flags remain compatible.

The existing sequential APIs are sufficient; no orchestration endpoint or analytical engine was added. The reusable verification script is a client of those APIs, not backend self-HTTP orchestration. No serialization defect required changing earlier contracts. Integration documentation addresses draft/review envelopes, dependent IDs, stage-specific errors and optional capability gaps.

Created `backend/app/{api/routes,schemas,services}/application_status*.py`, `backend/tests/test_integration.py`, `scripts/verify_backend_integration.py`, `scripts/export_api_inventory.py`, and the integration documentation/exports. Modified the API router, AGENTS.md, README.md and DATA_SOURCES.md. No frontend source, dependencies or dataset registry changes.

[API_INVENTORY.md](API_INVENTORY.md) and [api_inventory.json](api_inventory.json) describe **44 actual OpenAPI operations** across health, application integration, datasets, preprocessing, network, exposure, scenarios, simulations, population impact, preparedness, SafeHaven, Galileo capability and warning preview. [openapi.json](openapi.json) is the executed server's schema. Older untyped responses are explicitly identified; source-inspected runtime errors supplement OpenAPI declarations.

## Actual baseline execution

Thirty actual HTTP requests against temporary Uvicorn verified the baseline workflow, representative 404/422/409 responses and the 5173 CORS preflight. `/openapi.json` was additionally retrieved from that server. The selected observation timestamp was `2025-12-27T22:00:00Z`.

| Artifact | Actual returned identity |
| --- | --- |
| Scenario | `hannes_2025` |
| Simulation | `sim_9cd6f4f7e4a23796bccc3e329e025b6f` |
| Impact | `impact_081be99aecd63435708fb8e671f8e1df` |
| Preparedness draft | `plan_3e2dca7d0c14acc576bb514af5cec9e5` |
| Public facility | `facility_06d6d0c8ef6681716e29a507` |
| Analytical origin node | `10594938758` |
| Local Exercise preview | `preview_8449a87fc85922069c670825ab58ad97` |

Cross-stage IDs were checked. Full-cell population conservation difference and newly lost estimated population were **0.0**. The preparedness plan remained draft. The chosen facility's baseline and unchanged-scenario road distance was **1552.9488663634365 m**. This run selects an actual node returned by the API, so its origin/distance differ from the older Phase 10 reference route. Proximity association does not establish entrance access, mode permissions or safe passage.

Real source coverage remains the registered OSM road graph, GHSL population, observed FMI weather, tree-cover and forest-height inputs with their documented masks/coverage, plus the approved LIPAS public-facility source. Available maps include baseline nodes/roads/population associations, exposure segments, scenario road availability, impact cells, public facilities and conditional route geometry. Geographic exports use EPSG:4326 longitude/latitude; metric analysis uses EPSG:3067. No new source was downloaded.

The facility catalog remains **10 selected / 8 associated / 2 unmatched / 0 verified emergency destinations**. Opening, readiness and capacity remain unknown. Galileo receiver participation is unverified, independent OSNMA verification unavailable, and actual EWSS delivery unavailable. The preview is local JSON, explicitly Exercise, unofficial and not transmitted. Historical exposure is contextual evidence, not calibrated failure probability or observed closure evidence; limited network extent and unassociated population remain visible.

## Frontend handover

From the repository root:

```sh
conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

API base: `http://127.0.0.1:8000/api/v1`; Swagger: `http://127.0.0.1:8000/docs`. The user confirmed port **5173**. Existing CORS defaults already allow `http://localhost:5173` and `http://127.0.0.1:5173`; credentials remain disabled. Other origins use the existing `CUTOFF_CORS_ORIGINS` JSON-array setting. Separate-machine use requires deliberate private listener/origin configuration; loopback addresses refer to each machine itself. No public deployment was made.

Follow scenarios → supported exposure timestamps/summary/layers → baseline simulation → population impact → preparedness draft/evidence → facility layer/optional route → Galileo capability status → optional Exercise preview. See [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md) for exact bodies, fetch examples, layer styles, ID refresh rules, errors and mandatory labels.

Actual request bodies, status codes and full responses are in [data/results/integration/20261128T113222632997Z/api_examples.json](../data/results/integration/20261128T113222632997Z/api_examples.json). Machine-readable capability/population/route readiness is in [readiness.json](../data/results/integration/20261128T113222632997Z/readiness.json); verification evidence is in [verification.json](../data/results/integration/20261128T113222632997Z/verification.json). Outputs use a new timestamped directory and do not replace earlier examples. These generated results are local ignored artifacts; regenerate using the documented verifier when handing over a fresh checkout.

## Validation and remaining gates

- **327 tests passed, 0 failed**, including four focused integration tests for the complete offline chain/serialization/IDs/geography, optional gaps, missing data and configurable CORS.
- All **44 registered local-file checksums** reverified; registry bytes unchanged.
- All **95 previously captured immutable generated files** retain their hashes and modification times.
- Actual Uvicorn HTTP verification succeeded after scoped loopback permissions overcame sandbox restrictions. The server received SIGINT and logged application shutdown complete; the temporary process exited successfully.
- No external inference, downloads, personal location histories or frontend changes were introduced.

The backend is ready for **baseline final demo testing**. Frontend browser requests, actual map rendering and selection-refresh behavior still require the frontend team; they were not executed here. No approved disruptive real-data exercise exists, so disruptive end-to-end verification remains outstanding. The integration guide documents the exact request shape and explicit exercise inputs required. Emergency-destination evidence, genuine receiver evidence, an independent OSNMA verifier and actual EWSS transport remain external/unimplemented gates. Backend demo readiness does not imply operational readiness.

Stopped after Phase 11. No Phase 12 work is authorized by this report.
