# CutOff Rehearse project instructions

## Scope and workflow
Develop the backend only on the existing backend branch; report branch differences rather than switching automatically. Preserve team code, configurations and uncommitted work; do not modify the frontend. Use simple modular Python code suitable for a hackathon MVP. Phase 10 authorizes evidence-backed public facility schemas, approved bounded acquisition, metric associations, conditional saved-scenario road accessibility, honest Galileo/OSNMA capability reporting and local CAP-style exercise previews. The user explicitly approved the LIPAS public query within 1.5 km of the existing Pirkkala centre, maximum 2 MB; other new acquisitions require approval. No restricted/private residential shelter data, fabricated emergency readiness/capacity/GNSS telemetry, independent authentication claims without implementation, actual warning transmission, operational evacuation instructions, LLM inference, invented resources, deployment/public-warning automation, new database/cloud services or unnecessary dependencies are authorized. Earlier APIs/artifacts remain compatible. Phase 11 authorizes backend integration, aggregate capability status, actual local API verification and frontend handover documentation. Do not commit, merge or push. Do not modify files outside this repository.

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

## Preprocessing conventions
Preserve every keyed directed graph edge and original node identifier; keep source length separately from metric geometry length. Flag endpoint-derived geometries explicitly. Geometry/OSM-supported physical segment references avoid counting opposite graph directions as independent physical infrastructure; they are not a surveyed asset inventory. Road buffers of 25/50/100 m are configurable engineering assumptions, not failure thresholds. Use native raster pixel-centre inclusion and documented NoData masks without resampling forest rasters. Convert only valid Luke dm values to metres; keep 32766 and 32767 distinct, and do not infer water/urban/other land classes from the mixed 32767 code.

Preserve population counts and native tile row/column identities when projecting cell geometry. Default selection includes full valid cells with positive study-area intersection. Area weighting is a separate uniform-within-cell comparison, never exact allocation; preserve fractional estimates and verify conservation before/after export. Keep complete ten-minute weather separately from roads. Use circular direction statistics; ordinary wind direction at a gust timestamp is not gust direction. Publish only complete validated generations, record source/config/code/output hashes, and keep simulation_ready false. Do not run expensive preprocessing from HTTP requests.

## Decision support
Generate preparedness advice locally using documented deterministic rules and controlled templates. All numbers must originate from verified structured evidence; preserve observed/published/computed/hypothetical/unknown distinctions and source identities. Expose missing evidence instead of inferring replacements. Plans default to draft, require explicit human review, and exercise approval never authorises real emergency operations. No LLM/credentials/inference or additional tracking. Local processing alone does not establish GDPR compliance or anonymity. Production authorisation is not implemented.

## Testing
Add meaningful tests with implemented behavior, covering validation, coordinate transformations, spatial calculations, simulation assumptions, routing, and API contracts as applicable. Prefer small explicitly labelled synthetic fixtures. Keep tests reproducible and independent of live services and large downloads. Run relevant checks in the existing environment. During scaffolding, verify structure, package initialization, configuration files, and valid registry JSON without implementing functionality or unnecessary tests.

## Baseline network conventions
Keep the original source graph unchanged and enrich a deep copy. Preserve original node IDs and every directed `(u,v,key)`; never reconstruct topology from line intersections. Routes use positive metric geometry lengths and return the actual selected parallel-edge identity and geometry. No invented speeds or travel times. Physical references require compatible OSM/endpoint/geometry evidence; flag same-direction ambiguities and do not equate references with surveyed assets.

Nearest-node association uses included full GHSL cells, their original fractional counts and metric centres, with a configurable maximum distance. Keep unassociated cells and area-weighted estimates separate; count each cell once and verify conservation. Proximity does not verify access and does not create connecting paths. Weak connectivity differs from directed reachability. Boundary candidates are heuristic, not verified external connections. Existing components are baseline characteristics, not storm damage or community isolation. HTTP reads never run the offline build. Baseline APIs keep simulation_ready false.

## Exposure conventions
Use the approved bounded index `100 * min(max(observed_gust / reference, 0), 1) * (mean_valid_tree_cover / 100)` after rejecting invalid negative/nonfinite inputs and out-of-range cover. Required missing inputs produce unavailable scores with reasons; valid zero stays distinct. Compute one result per physical segment. Height remains optional supporting evidence and never affects the primary index or gets imputed. Keep ordinary direction separate from unknown gust direction; station weather is contextual and historical, with no fabricated spatial variation or interpolation.

Reference classes use positive peak-event default-model empirical tertiles, with zero/unavailable separate and ties in the lower class. Reuse fixed boundaries across timestamps and all real buffer/reference sensitivities. Constant/all-zero distributions must not manufacture upper exposure classes. An index/class is not a failure probability, closure or observed damage. Verify serialized formulas, temporal identity, physical lengths and source/config/code/output provenance before registration. Existing exposure/network APIs retain conservative simulation_ready flags; the dedicated simulation status reports defensive rehearsal capability only.

## Population impact conventions
Verify Phase 7 tests, checksums, reproducible graph reconstruction and baseline immutability before Phase 8 work. Resolve the saved simulation and registered associations by provenance, not hardcoded generation hashes. Preserve fractional native-cell counts, IDs, geometry and source year. Full-cell estimates are primary; area weighting is a separate uniform-within-cell sensitivity. Count every cell once in exclusive categories and conserve population with absolute tolerance 1e-9. Missing/unassociated nodes and zero-population cells must remain accounted for; invalid population values reject processing.

Use directed outbound/inbound reachability separately. Without supplied anchors report structural connectivity only; arbitrary reference road nodes are analytical anchors, never verified emergency facilities. Boundary candidates do not prove external connections, and their absence never proves no external route exists. Modelled losses are hypothetical within the limited extract, not observed isolated residents. Persist impact evidence with local checksum manifests without registering hypothetical impacts as real observations. No demographic vulnerability/resource inference or AI implementation. Preserve old APIs/artifacts.

## Preparedness conventions
Verify the full existing suite, local checksums and Phase 8 evidence compatibility before implementation. Minimize aggregate evidence copies and reuse geographic API references rather than duplicating polygons/raw records. Document rule prerequisites/triggers/order/priority; missing optional prerequisites produce data gaps, missing essential or inconsistent evidence rejects generation. Priorities order exercise review only, not medical triage, rescue-service decisions or failure probabilities. Validate complete generated plans against deterministic templates and evidence IDs before save/return. Preserve source artifacts and substantive plan identity on identical reruns.

Keep review metadata separate from immutable draft content. Require explicit transitions, revision checks and exercise-only acknowledgement for approval; collect no reviewer names. Unauthenticated review is demonstration functionality, not secure production authority. No approved disruptive real-data exercise exists unless explicitly supplied; do not manufacture one or claim it was tested.

## SafeHaven and positioning conventions
Separate facility existence/type, official emergency designation, current opening/readiness/capacity and modelled road access. Require explicit source-backed evidence for known facts and current validity for operational status. Never infer shelter/warming status or capacity from a building type/area. Preserve source IDs and original public coordinates; do not merge colocated records or invent entrances/access links. Unmatched facilities remain unavailable, not discarded. Use EPSG:3067 distances and EPSG:4326 GeoJSON. The imported network's original travel filter is unknown; expose existing-road-network mode with unverified permissions, never verified walking routes or guaranteed safety.

Galileo participation requires genuine documented receiver evidence; coordinates/browser geolocation alone do not prove it. No receiver parser or independent OSNMA verifier is supplied in this phase; return unknown/unavailable rather than fake authentication. OSNMA navigation-message authentication is not complete position authentication or jamming immunity. Warning previews are local CAP-style JSON only: Exercise, not official, not transmitted or satellite-received, Unknown severity/urgency/certainty, no invented affected area/authority. No transport implementation. Route APIs accept analytical node IDs only and do not persist citizen locations or route histories. Phase 10B authorizes targeted official-source/receiver-format audit and capability completion only when genuine supplied evidence and concrete acquisition approval permit it. Inspect an actual supplied receiver file before implementing any parser; never substitute demonstration recordings. Stop after Phase 10B; later work requires explicit approval.


## Phase 13A Sentinel-1 observations

The user explicitly approved only the Sentinel-1A descending relative-orbit-153 IW VV/VH pair on 17 December 2025 04:41:58 UTC and 29 December 2025 04:41:56 UTC, maximum 200×200 each. Two corrected EPSG:32634 Process calls succeeded; that request allowance is consumed. Preserve source bytes/diagnostics and reuse them for offline analysis. Transform coordinates explicitly; EPSG:3067 is unsupported for provider retrieval, but remains the local analytical grid. Keep nearest validity separate from masked quantitative linear-power interpolation. Compute dB only on finite positive power, use valid common coverage and report unknown/excluded data honestly. No damage probabilities, closures, disruption ranking or temporal leakage into exposure/preparedness. Satellite APIs are read-only and independent; no new requests without explicit approval. Stop after Phase 13A.


## Final Phase 12 scope freeze

The user authorised final read-only validation/stabilisation/documentation after Phase 13A. Existing real-data baseline and satellite observations are verified; no new Process request or datasets are authorised. Preserve the current models, source files, IDs and artifacts. Use scripts.validate_backend_artifacts for read-only validation and the demo runbook for local operation. Do not fabricate an approved disruptive exercise or promote missing emergency/Galileo/OSNMA/EWSS evidence. Stop after Phase 12; no automatic further engineering, frontend changes, commits, merges or pushes.
