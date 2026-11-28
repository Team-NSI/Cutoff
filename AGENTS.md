# CutOff Rehearse project instructions

## Scope and workflow
Develop the backend only; preserve team code and configurations and do not modify the frontend. Use simple modular Python code suitable for a hackathon MVP. Implement incrementally and verify each phase. Phase 2 authorizes the FastAPI foundation, configuration, health endpoints, CORS, logging, and tests. No dataset downloads, geospatial processing, simulation, AI, databases, Docker, Redis, Kubernetes, or cloud infrastructure are authorized. Later phases require explicit user approval. Do not commit or push without approval.

## Environment
Use the existing `cutoff` Conda environment with Python 3.12. Execute Python with `conda run -n cutoff python` and tests with `conda run -n cutoff python -m pytest`. The supplied interpreter is `/opt/anaconda3/envs/cutoff/bin/python`. Reuse installed dependencies and `environment.yml`; do not install or upgrade dependencies unnecessarily. Never commit secrets.

## Architecture
- `backend/app/main.py`: FastAPI application factory, middleware, logging, and router registration.
- `backend/app/config.py`: centralized Pydantic Settings and project-relative paths.
- `backend/app/api/routes/`: REST transport and route handlers.
- `backend/app/schemas/`: request/response models and validation.
- `backend/app/services/`: application workflows and orchestration.
- `backend/app/geospatial/`: spatial preprocessing and analysis.
- `backend/app/simulation/`: crisis scenario modelling.
- `backend/app/impact/`: exposure and population consequences.
- `backend/app/routing/`: infrastructure networks and accessibility.
- `backend/app/ai/`: evidence-grounded decision support.
- `backend/app/utils/`: small shared utilities.
- `backend/tests/`: backend validation and regression tests.
- `data/raw/`: original datasets, grouped by source or infrastructure domain.
- `data/processed/`, `data/scenarios/`, `data/results/`: derived data, scenario inputs, and simulation outputs.
- `data/manifest.json`: dataset registry, empty until actual acquisition.
- `scripts/`, `notebooks/`, `docs/`: reproducible scripts, exploration, and documentation.

## Geospatial conventions
Use EPSG:3067 (ETRS-TM35FIN) for metric spatial analysis in Finland. Use EPSG:4326 for frontend GeoJSON, with longitude/latitude coordinate order. Validate source CRS and explicitly reproject rather than relabelling coordinates. Record units and check geometry validity, extent, and resolution before analysis.

## Data integrity
Record source, retrieval date, licensing, spatial/temporal coverage, CRS, units, preprocessing, and validation for each dataset. Preserve original raw files unchanged; write reproducible derived outputs separately. Clearly distinguish real observations, synthetic inputs, and simulated results in metadata and outputs. Validate schemas, missing values, geometry, and coverage. Prefer local caching over unnecessary live API requests. Never fabricate data, results, citations, or scientific claims.

## Decision support
Ground AI recommendations in traceable evidence and documented scenario assumptions. Surface uncertainty and limitations. Require human review and approval of preparedness recommendations before operational use.

## Testing
Add meaningful tests with implemented behavior, covering validation, coordinate transformations, spatial calculations, simulation assumptions, routing, and API contracts as applicable. Prefer small explicitly labelled synthetic fixtures. Keep tests reproducible and independent of live services and large downloads. Run relevant checks in the existing environment. During scaffolding, verify structure, package initialization, configuration files, and valid registry JSON without implementing functionality or unnecessary tests.
