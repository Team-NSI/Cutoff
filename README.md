# CutOff Rehearse

Backend scaffold for a space-enabled crisis preparedness and infrastructure resilience platform for the 12th CASSINI Hackathon. The planned backend combines geographic, satellite, weather, infrastructure, and population evidence to support crisis scenarios and consequence analysis.

## Current status
Phase 1 only: directories, Python package placeholders, configuration template, and an empty dataset registry. No application, API endpoints, datasets, simulations, or AI features are implemented. Other team members own frontend development.

The project directory was empty at initialization. No existing project description, architecture document, implementation roadmap, or team code was available. This README and AGENTS.md document the supplied Phase 1 scope; they do not replace missing detailed design documents.

## Environment
Use the existing `cutoff` Conda environment (Python 3.12):

```sh
conda run -n cutoff python --version
conda run -n cutoff python -m json.tool data/manifest.json
```

`environment.yml` reuses the supplied `~/cutoff-environment.yml` export unchanged, preserving dependencies and the conda-forge channel. It contains no machine-specific prefix. No dependencies were installed. `.env.example` reserves space for future documented configuration; Phase 1 requires no environment variables. Never commit secrets or local `.env` files.

## Layout
- `backend/app/`: API routes, schemas, services, geospatial analysis, simulation, impact, routing, AI, and utilities. Module responsibilities are documented in AGENTS.md.
- `backend/tests/`: future backend tests. Run `conda run -n cutoff python -m pytest` once tests exist.
- `data/raw/`: source folders for FMI, Copernicus, GHSL, Luke, roads, power, and facilities.
- `data/processed/`, `data/scenarios/`, `data/results/`: derived data, scenario inputs, and results.
- `data/manifest.json`: empty registry with a `datasets` list.
- `scripts/`, `notebooks/`, `docs/`: reproducible tooling, exploration, and documentation.

Preserve raw datasets, record provenance, and distinguish real, synthetic, and simulated data. Use EPSG:3067 for metric spatial analysis in Finland and EPSG:4326 for frontend GeoJSON. Git ignore rules retain dataset manifests, configuration files, and placeholders while excluding local datasets and generated outputs.

## Proposed next phase (requires approval)
Agree on the first scenario, study region, source requirements, and dataset provenance/validation contract before acquiring datasets or implementing backend functionality.
