# CutOff Rehearse

Backend foundation for a space-enabled crisis preparedness and infrastructure resilience platform for the 12th CASSINI Hackathon.

## Current status
Phase 4A adds real Copernicus Tree Cover Density (2018, 10 m), GHS-POP modelled residential population (2020, 100 m), and optional Luke stand mean height (2023, 16 m). All three native-grid subsets are acquired, registered and structurally/domain validated for the original study area plus actual roads and a documented 500 m acquisition margin. Tree cover/population have full valid study-cell coverage; Luke height is missing/excluded for about 86% of study cells. Existing road/weather acquisition, FastAPI settings, versioning, CORS, logging and health endpoints remain working. Health reports API liveness only. No hazard scoring, simulation, population-impact calculation, or AI is implemented; `simulation_ready` remains false. Frontend development belongs to other team members. Application datasets are strictly real; synthetic fixtures exist only in isolated unit tests and are never labelled real.

No separate project description, detailed architecture document, or implementation roadmap was present. This README and AGENTS.md document the supplied scope; missing detailed requirements have not been invented.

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
- Versioned health: http://127.0.0.1:8000/api/v1/health
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json
- Datasets: http://127.0.0.1:8000/api/v1/datasets
- Dataset availability: http://127.0.0.1:8000/api/v1/datasets/status
- Dataset metadata: http://127.0.0.1:8000/api/v1/datasets/osm_roads (unknown IDs return 404)

Stop with Ctrl+C. Health responses contain `status`, `service`, `version`, and `environment`.

## Configuration
Defaults work without a `.env` file. For local overrides, copy `.env.example` to `.env` at the repository root. All supported variables are listed in that template and use the `CUTOFF_` prefix. Process environment variables override the file. CORS origins use a JSON array and default to explicit localhost/loopback origins on ports 3000 and 5173. Credentials are disabled and allowed methods currently cover the GET-only API.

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
- `backend/app/simulation/`, `impact/`, `routing/`, `ai/`, `utils/`: reserved packages; responsibilities are described in AGENTS.md.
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

## Proposed next phase (requires approval)
Establish scientifically justified CRS-aware preprocessing, alignment and missing-data rules for the real inputs, including conservation of native population counts and sparse forest-height support. Hazard scoring and simulation require a later explicit approval. Phase 4A acquisition is complete; stop here until the next phase is approved.
