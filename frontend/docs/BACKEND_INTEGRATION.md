# Backend inspection and frontend integration

Inspected remote `origin/backend` at `3a85dea0a18133e536a4144a9ea445adaadf46c6` on 28 November 2026. `origin/main` was `593c9064ac2e1e01926bc094b585741b75ec2bcd`. Fetched references without merging or checking out another branch. Backend source, datasets and configuration are unchanged by this integration.

## Architecture and actual capabilities

FastAPI/Pydantic routes delegate to modular Python services, geospatial preprocessing, directed routing, simulation, population association, deterministic preparedness and satellite processing. Registered real sources and versioned artifacts are verified through provenance/checksums. Read endpoints consume existing local artifacts; they never acquire or build datasets. Explicit POST exercise actions persist reproducible results. Frontend calculations do not replace the Python models.

Only `hannes_2025` is currently configured: a 1 km development radius around the Pirkkala centre, with a bounded road extract and additional documented acquisition margins. This does not cover the municipality as a whole, Pirkanmaa or Finland. Pirkkala was originally hardcoded because this was the sole study configuration; it is now selected from the backend catalog instead of being the landing/default location.

Real inputs include FMI historical station observations for December 2025; Copernicus TCD 2018; GHSL 2020 population estimates; optional Luke 2023 forest height; an OSM source road graph whose original retrieval/filter are not fully known; public LIPAS facility listings; and Sentinel-1 before/after observations. Source epochs, licences, retrieval dates and availability are distinct. Missing snow/height never become zero. Public facilities are not verified emergency destinations.

The exposure index is `100 × clip(observed gust / wind reference, 0, 1) × mean valid tree cover / 100`. Fixed relative reference classes are not failure probabilities. Historical weather is not a forecast. Sentinel-1 radar differences are exploratory retrospective evidence, not proof of storm damage, and post-event imagery is never used as a pre-event prediction.

Scenario types are `baseline`, `storm_rehearsal`, and `infrastructure_outage_exercise`. Exercise types require explicitly selected existing physical references, hypothetical flags and documented reasons; exposure never chooses closures. Python compares directed connectivity and route distances, then optionally estimates conserved population accessibility categories. Local preparedness uses deterministic rules and evidence-backed templates, not an LLM. No genuine storm-damage forecasting, nationwide analytical coverage, live monitoring, independent OSNMA verification or EWSS delivery is provided.

## Consumed contracts

| API | Frontend use |
| --- | --- |
| `GET /api/v1/status` | Separate implemented software, data availability and demonstration readiness; no public technical status badge. |
| `GET /api/v1/scenarios` | Scenario IDs, actual study centre/radius, modes, configuration version and available stored timestamps. |
| `GET /api/v1/datasets/status` | Source metadata, reference years, retrieval/observation dates, validation, attribution and limitations. Registry entries describe backend coverage, not the currently browsed municipality. |
| `GET /api/v1/exposure/summary?timestamp=...` | Verified selected historical observation and computed segment statistics. The frontend initially supplies the latest advertised stored catalog timestamp and retains valid explicit user selections. The backend still defaults to its stored peak when a timestamp is omitted. |
| `GET /api/v1/exposure/layers` | Original road-buffer geometry and source tree-cover values; requested timestamp matches the selected historical time. |
| `GET /api/v1/network/edges` | Original source road geometry/IDs; no claim of observed road openness. |
| `POST /api/v1/simulations` | User-submitted baseline or explicit hypothetical changes; retain returned simulation ID, result category and assumptions. |
| `GET /api/v1/simulations/{id}/layers?layer=scenario_roads` | Orange dashed hypothetical unavailable roads. `availability_is_observed=false` must be retained. |
| `POST /api/v1/impact` | Same simulation, full-cell estimate, both directions, no user population counts. Preserve unassociated/boundary-uncertain categories. |
| `POST /api/v1/preparedness/plans` | Same impact; display `response.plan` and separate current `response.review`. Human review required; no approval or operational commands are submitted. |
| `GET /api/v1/satellite/summary`, returned preview URLs | Optional exploratory source engineering image. PNGs contain axes/legends and are displayed as figures, never draped over the globe. |

All GeoJSON is EPSG:4326 `[longitude, latitude]`. Python performs metric calculations in EPSG:3067. Missing values stay null, zero remains valid and selected observation times are never interpolated. Map layers remain bounded to 5,000 features; partial pages are explicitly labelled, not treated as full coverage. Actual current study collections fit this bound.

Changing municipality/scenario/time/assumptions invalidates dependent exercise, population and advice results. Cancelled requests cannot publish results for a newer selection. HTTP failures are presented as stage-specific, nontechnical availability messages. No polling, silent retry loop, automatic POST, acquisition or preprocessing is introduced. Metadata GETs have a 15-second timeout; explicit calculation POSTs allow 60 seconds.

## Navigation source

The searchable selector uses all **308** official 2026 municipality names/codes from Statistics Finland’s `kunta1000k_2026` WFS layer, including Finnish and Swedish names. Geographic envelopes frame the camera only; they do not establish analytical coverage. `public/navigation/provenance.json` records the exact request, retrieval time, CRS, source hash, licence and transformation. Original response bytes are preserved separately. Rebuild the small derived navigation catalog with:

```sh
node scripts/prepare-municipalities.mjs
```

[Official interface documentation](https://stat.fi/en/services/statistical-data-services/open-data-and-interfaces/interface-use-of-geographic-data), [CC BY 4.0 terms](https://stat.fi/en/about-us/get-to-know-statistics-finland/legislation/terms-of-use).

## Running with actual analytical data

GitHub contains code, registry metadata and configurations, but excludes the real processed files and generated results. Fetching a branch does not start an API or transfer these artifacts. The backend operator must run the latest backend with its existing local data package, following that branch’s `docs/FRONTEND_INTEGRATION.md`. No backend installation/configuration is changed here.

The frontend defaults to `http://127.0.0.1:8000`. Existing `VITE_API_BASE_URL` accepts either the server origin or the documented `/api/v1` base. A remote teammate’s `127.0.0.1` is not this computer: sharing requires the team’s deliberate server/CORS/network setup. Do not expose the unauthenticated demonstration API publicly. No such setup is performed by the frontend.

Verification commands:

```sh
npm test
node scripts/check-backend-contract.mjs
npm run build
```

Tests use explicitly synthetic isolated fixtures plus read-only verification of the official municipality source. The OpenAPI check reads the fetched backend’s exported schema; it does not assert server/data readiness. Browser checks cover default Finland, Finnish/Swedish municipal search, Helsinki/Oulu navigation, small-screen layout, mode selection, attribution, unavailable evidence and one-canvas preservation. A local backend was not running, so actual analytical layers, POST workflows and ion elevation still require an end-to-end check with the operator’s real server/artifacts. No replacement application data is provided to hide that limitation.
