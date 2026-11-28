# CutOff Rehearse

Backend foundation for a space-enabled crisis preparedness and infrastructure resilience platform for the 12th CASSINI Hackathon.

## Current status
Phase 2 implements a modular FastAPI application, centralized settings, API versioning, health checks, CORS, basic lifecycle logging, and automated tests. Health reports API liveness only: it does not indicate dataset availability or simulation readiness. The dataset registry remains empty. Dataset acquisition, geospatial processing, simulation, routing analysis, and AI are not implemented. Frontend development belongs to other team members.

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
- `backend/app/services/`, `geospatial/`, `simulation/`, `impact/`, `routing/`, `ai/`, `utils/`: reserved packages; responsibilities are described in AGENTS.md.
- `backend/tests/`: isolated configuration and HTTP tests without external services.
- `data/raw/`: original data folders for FMI, Copernicus, GHSL, Luke, roads, power, and facilities.
- `data/processed/`, `data/scenarios/`, `data/results/`: derived data, scenario inputs, and outputs.
- `data/manifest.json`: empty registry (`datasets: []`).
- `scripts/`, `notebooks/`, `docs/`: reproducible tooling, exploration, and documentation.

Preserve raw datasets, record provenance, and distinguish real, synthetic, and simulated data. Use EPSG:3067 for metric analysis in Finland and EPSG:4326 for frontend GeoJSON.

## Tests
From the repository root:

```sh
conda run -n cutoff python -m pytest backend/tests -v
```

Tests cover both health routes and their response contract, Swagger/ReDoc, OpenAPI, CORS origin handling, configurable routing/metadata, configuration validation, environment overrides, the example environment file, and working-directory-independent paths.

## Proposed next phase (requires approval)
Agree on the first scenario, study region, dataset sources, and provenance/validation contract before dataset acquisition or analysis implementation.
