# CutOff Rehearse frontend

React + TypeScript + Vite + CesiumJS geospatial workspace for Team NSI. All implementation is inside `frontend/`, on `frontend-niroj`. No backend, datasets, or pre-existing configuration files are changed.

## Run

Use Node.js 22.18+ (or Node 24+) and npm:

```sh
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The default backend URL is http://127.0.0.1:8000, matching the repository's documented FastAPI command and allowed CORS origin. Start the backend separately using the root README instructions. The globe and navigation work without the backend.

Optional: copy `frontend/.env.example` to `frontend/.env.local` and set `VITE_API_BASE_URL` to the backend origin or its `/api/v1` base. An empty value uses the same origin. Restart Vite after changing variables. GitHub contains backend code, not a running API or the teammate’s ignored local data artifacts. See [the inspected backend and integration notes](docs/BACKEND_INTEGRATION.md).

`VITE_CESIUM_ION_TOKEN` is optional. Use only a **public read-only, URL-restricted** token. All `VITE_` variables are browser-visible; never supply private credentials. Without ion, Esri World Imagery supplies geographic context and the terrain is an ellipsoid. A bundled Natural Earth II basemap remains underneath and is used if the external imagery provider reports a failure. The local fallback is low-resolution and is not high-detail satellite imagery. Provider credits remain visible in Cesium. Imagery is not historical storm evidence; its acquisition dates are not asserted.

## Implemented

- One persistent WebGL globe, atmosphere, starfield and slow intro rotation.
- Europe-facing opening view and skippable Europe → Finland camera flight; reduced-motion users enter directly.
- Original Team NSI logo preserved under `public/branding/`, with transparent full-colour and silver-blue derivatives for the landing and workspace headers. See [branding notes](public/branding/README.md).
- Finland overview, searchable official Finnish/Swedish municipality names and source camera extents, backend-selected study centres, zoom, north reset and fullscreen. Municipality navigation never implies analytical coverage.
- Collapsible layer/evidence panels with Satellite, Night, Analytical, Weather, Environmental and Terrain modes in the existing layer panel. Switching modes preserves the current camera and viewer.
- Independent visibility and opacity for available FMI station, Copernicus road-buffer tree-cover and OSM road overlays; selecting their real geometry opens source/measurement evidence in the existing information panel.
- Header Vulnerability view, backend higher-exposure road glow/markers, SVG legends, automatic municipality framing for Rehearsal, and separately styled server-generated hypothetical road obstructions. The latest advertised stored observation is selected initially. See [vulnerability map integration](docs/VULNERABILITY_MAP.md).
- Separate development-only [Helsinki, Espoo and Rovaniemi visual tests](src/dev/README.md) use real OSM road geometry with explicitly fictional style/obstruction assumptions. The production build excludes these examples; they are never backend findings.
- Typed, runtime-validated adapters for capabilities, scenario catalog, source datasets, exposure/network geometry and optional Sentinel-1 previews. Metadata requests time out after 15 seconds, cancel on teardown and retry on explicit refresh/selection.
- Dataset file/validation status, source links, units, CRS, reference years, observation/retrieval times, attribution and limitations. Null metadata stays unknown. Only real-category dataset metadata is shown.
- Stored observation selection inside Scenario Overview, using only the catalog’s actual timestamps. The former bottom timeline is removed. No interpolation or live-monitoring claims.
- Storm Hannes header film opens in an animated native video dialog over the dimmed globe. Add the supplied film as `public/videos/storm-hannes.mp4`; see [video instructions](public/videos/README.md). No placeholder footage is included.
- Existing Scenario Overview panel with historical findings, latest available dataset metadata and explicit backend rehearsal, population-accessibility and deterministic advisory steps. Calculation POSTs allow 60 seconds; dependent results are invalidated on changes. No frontend simulation engine or automatic road-failure prediction.
- Responsive layouts, keyboard focus styling, map guide, WebGL failure state, offline metadata states and external imagery fallback.

## Data boundary

The inspected backend currently supplies only a **1 km development area around Pirkkala**, from `data/scenarios/hannes_2025.json`. Study identity, coordinates and radius are read from the running backend catalog; Pirkkala is not a frontend default. The marker is a navigation annotation, not a measured observation. It does not represent all of Pirkkala or Pirkanmaa. Other municipalities remain geographic views until the backend supplies studies for them.

The weather window is **26–28 December 2025 in Europe/Helsinki**, equivalent to `[2025-12-25T22:00:00Z, 2025-12-28T22:00:00Z)`. Timestamps returned by the API display in Finland time. This is retrospective evidence, not forecasts, predictions or a simulation.

This checkout contains registry metadata but no processed dataset files. The merged backend includes real network/exposure contracts, but their artifacts must be present and validated on the backend machine. The frontend reads `GET /api/v1/exposure/summary`, `GET /api/v1/exposure/layers?offset=0&limit=5000` and `GET /api/v1/network/edges?offset=0&limit=5000`. These GETs never build, acquire or simulate anything. Missing/invalid responses leave controls explicitly unavailable; a failed source is not automatically retried.

Weather uses the stored summary's distinct gust and mean-wind values. A marker is created only when the real, currently validated FMI dataset metadata supplies a point extent in EPSG:4326 with matching station identity. One station does not justify a heatmap or spatial interpolation. Environmental colouring uses documented `tree_cover_mean_percent`/`tree_mean` values on the backend's original road-buffer geometry, with a 0–100% legend. It is not a continuous forest raster or storm-damage layer. Null/missing values stay unavailable (grey), distinct from valid zero. Road geometry is a contemporary OSM baseline, not historical storm closures. Only EPSG:4326 longitude/latitude coordinates are accepted; projected coordinates are rejected rather than relabelled. Pages are bounded at 5,000 features / 250,000 coordinate positions and any partial page is labelled.

Explicit rehearsal and population/advisory actions use the existing Python APIs, never a browser-side replacement model. Preparedness is local deterministic advice requiring human review, not generative AI or operational approval. No live feed, raster API, predicted hazard, synthetic observation, population impact or spatial weather variation is invented.

## Basemap sources and rendering

- **Satellite:** existing Cesium ion imagery when a public token is supplied, otherwise Esri World Imagery, with the bundled Natural Earth II fallback. Dates are not asserted as Hannes imagery.
- **Night:** legitimate NASA/NOAA Suomi NPP VIIRS **Earth at Night 2012** composite through NASA GIBS. The layer and `GoogleMapsCompatible_Level8` matrix were checked against the official [WMTS capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/1.0.0/WMTSCapabilities.xml); a provider tile returned HTTP 200. This is a historical, regional-resolution visual composite, never live lighting or evidence of power outages. World Mercator tiles stop at provider level 8; zooming closer cannot add detail. See [NASA GIBS visualization documentation](https://nasa-gibs.github.io/gibs-api-docs/available-visualizations/).
- **Analytical:** dark/desaturated styling of the geographic basemap, using Cesium's [imagery display properties](https://cesium.com/learn/cesiumjs/ref-doc/ImageryLayer.html). Styling is not a calculated scientific index. Weather and Environmental reuse this presentation under real overlays.
- **Terrain:** existing Cesium World Terrain integration when supported by a public ion token; loading/error/ellipsoid states are explicit. Other basemap modes can retain independently enabled terrain.

Provider credits stay in Cesium's attribution control. Satellite/Terrain use sun-direction lighting; Night shows the complete historical composite independently of the current day/night boundary. Lighting is presentation, independent of observation timestamps. Atmospheric scattering, restrained antialiasing and terrain vertex lighting improve rendering without enabling costly shadow maps. Basemap changes crossfade over 420 ms (instant with reduced motion) and never change camera position. The NASA layer is requested only on first selection; at most three base imagery layers exist, including the local fallback. A provider failure is stopped and labelled rather than silently presented as successful imagery.

## Performance and checks

```sh
npm test
npm run build
npm run preview
```

Cesium is lazy-loaded separately from the React shell. Its static worker/assets folders are served locally under `/cesium/` in both development and production, following the [Cesium quickstart](https://cesium.com/learn/cesiumjs-learn/cesiumjs-quickstart/). Deploy `dist/` at the origin root. The Cesium engine produces a large JS chunk; Vite reports that size as a warning. There is no second renderer or globe. Rendering uses explicit render requests after intro motion, low-power WebGL preference, capped drawing resolution, relaxed tile detail and an 80-tile cache. Input handlers, flights/timers, requests and WebGL resources are cleaned up on teardown.

Tests cover API response validation, unknown-value preservation, source URL safety, UTC-to-Finland conversion, geometry/observation validation, station identity, basemap camera independence, bounded provider caching/failures, opacity and resource cleanup using isolated synthetic fixtures. Browser checks exercised all six mode controls, real NASA night imagery, analytical styling, Earth/Europe/Finland/Pirkkala camera destinations and one-canvas preservation. The local backend is offline and no ion token is configured, so real backend overlays and elevated terrain could not be visually verified; their unavailable/fallback states were checked instead. These checks do not constitute a sustained GPU/memory performance benchmark.

## Added files

`src/App.tsx`, `src/components/Globe.tsx`, `src/api/client.ts`, `src/api/contracts.ts`, `src/main.tsx`, `src/styles.css`, `src/vite-env.d.ts`, `tests/contracts.test.ts`, `public/branding/nsi-satellite-orbit-logo.png`, `index.html`, `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `.gitignore`, `.env.example`, and this README. Existing `.gitkeep` and `example.js` are preserved. Hazard perspectives are a separate feature pending real-data and simulation contracts.
