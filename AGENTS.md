# CutOff Rehearse project instructions

## Scope and workflow
Develop the backend only; preserve team code and configurations and do not modify the frontend. Use simple modular Python code suitable for a hackathon MVP. Implement incrementally and verify each phase. Phase 4A authorizes real limited-area Tree Cover Density/GHSL acquisition, optional Luke forest height, raster validation, provenance and engineering previews. No hazard scoring, simulation, affected-population calculations, AI, databases, Docker, Redis, Kubernetes, or cloud infrastructure are authorized. Later phases require explicit user approval. Do not commit or push without approval. Do not modify files outside this repository.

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
- `data/manifest.json`: validated dataset registry; pending sources are plans, not acquired data.
- `scripts/`, `notebooks/`, `docs/`: reproducible scripts, exploration, and documentation.

## Geospatial conventions
Use EPSG:3067 (ETRS-TM35FIN) for metric spatial analysis in Finland. Use EPSG:4326 for frontend GeoJSON, with longitude/latitude coordinate order. Validate source CRS and explicitly reproject rather than relabelling coordinates. Record units and check geometry validity, extent, and resolution before analysis.

## Data integrity
REAL DATA ONLY for application use. Never generate mock, synthetic, random or fictional population counts, tree cover, forest heights, weather, roads, electricity infrastructure, facilities, outage records, vulnerable residents/home-care clients or shelter capacities. If real data is missing, report it as pending or unavailable. Synthetic fixtures are allowed exclusively in isolated temporary unit tests: never register them as real project datasets or load them into the running application. Future hypothetical disruptions/assumptions require separate explicit simulation authorization and must be labelled simulated, never observed historical events. Missing forest-height inputs must remain missing in later models.

Record source, retrieval date, licensing, spatial/temporal coverage, CRS, units, preprocessing, and validation for each dataset. Preserve original raw files unchanged; write reproducible derived outputs separately. Clearly distinguish real observations from future explicitly authorized simulated conditions; synthetic fixtures stay exclusively in isolated tests. Validate schemas, missing values, geometry, and coverage. Prefer local caching over unnecessary live API requests. Never fabricate data, results, citations, or scientific claims.

Represent unknown metadata as null rather than inferred dates, CRS, units, versions or licenses. Keep original provider responses/cache material in raw storage; GraphML and map exports are derived representations. Use bounded timeouts/retries and stop repeated provider failures. Execute JSON registry writers sequentially; atomic replacement protects readers but is not a multi-writer transaction. Dataset HTTP endpoints are read-only and must not trigger downloads or expose absolute filesystem paths. Revalidate files that change after inspection.

For Hannes, use Finland-local December 26–28, 2025 observations with explicit UTC conversion, not November 2026 samples. Observations are retrospective evidence, not historical forecasts or validated pre-event predictions. Gust and mean wind speed remain distinct. Do not interpolate missing weather silently or treat raster NoData/provider-specific missing flags as zero. The 1 km Pirkkala buffer is a development area; current OSM snapshots and baseline disconnected components are not historical storm-damage evidence. Galileo demonstrations remain deferred, not operational integrations.

## Decision support
Ground AI recommendations in traceable evidence and documented scenario assumptions. Surface uncertainty and limitations. Require human review and approval of preparedness recommendations before operational use.

## Testing
Add meaningful tests with implemented behavior, covering validation, coordinate transformations, spatial calculations, simulation assumptions, routing, and API contracts as applicable. Prefer small explicitly labelled synthetic fixtures. Keep tests reproducible and independent of live services and large downloads. Run relevant checks in the existing environment. During scaffolding, verify structure, package initialization, configuration files, and valid registry JSON without implementing functionality or unnecessary tests.
