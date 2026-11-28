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

Optional: copy `frontend/.env.example` to `frontend/.env.local` and set `VITE_API_BASE_URL`. An empty value uses the same origin. Restart Vite after changing variables.

`VITE_CESIUM_ION_TOKEN` is optional. Use only a **public read-only, URL-restricted** token. All `VITE_` variables are browser-visible; never supply private credentials. Without ion, Esri World Imagery supplies geographic context and the terrain is an ellipsoid. A bundled Natural Earth II basemap remains underneath and is used if the external imagery provider reports a failure. The local fallback is low-resolution and is not high-detail satellite imagery. Provider credits remain visible in Cesium. Imagery is not historical storm evidence; its acquisition dates are not asserted.

## Implemented

- One persistent WebGL globe, atmosphere, starfield and slow intro rotation.
- Europe-facing opening view and skippable Europe → Finland camera flight; reduced-motion users enter directly.
- Official Team NSI logo, preserved unchanged under `public/branding/`, shared by both header states.
- Geographic navigation, Pirkkala study-centre inspection, zoom, north reset and fullscreen.
- Collapsible layer/evidence panels, imagery visibility and optional ion terrain.
- Typed, runtime-validated adapters for existing `GET /api/v1/health` and `GET /api/v1/datasets/status` only. Requests time out after eight seconds, cancel on teardown and retry only on user refresh.
- Dataset file/validation status, source links, units, CRS, reference years, observation/retrieval times, attribution and limitations. Null metadata stays unknown. Only real-category dataset metadata is shown.
- Historical timeline shell with explicit unavailable state. Playback, pause, reset and scrubbing are disabled because no observation series is served.
- Responsive layouts, keyboard focus styling, map guide, WebGL failure state, offline metadata states and external imagery fallback.

## Data boundary

The documented study centre is longitude **23.645**, latitude **61.465**, with a **1 km development radius**, from `data/scenarios/hannes_2025.json`. The marker is a navigation annotation, not a measured observation. No approximate analysis boundary is drawn. It does not represent all of Pirkkala or Pirkanmaa.

The weather window is **26–28 December 2025 in Europe/Helsinki**, equivalent to `[2025-12-25T22:00:00Z, 2025-12-28T22:00:00Z)`. Timestamps returned by the API display in Finland time. This is retrospective evidence, not forecasts, predictions or a simulation.

This checkout contains registry metadata but no processed dataset files. Existing APIs serve metadata/status only. Geographic roads, raster overlays, environmental heatmaps, measured-value legends and observation playback require future read-only geometry, imagery and series contracts from the backend team. This frontend does not invent these endpoints, copy registry data into browser assets, reinterpret native raster CRS, or fabricate observations. Gust and mean wind remain separate; missing snow/forest-height values are never filled. AI and simulation remain unavailable.

## Performance and checks

```sh
npm test
npm run build
npm run preview
```

Cesium is lazy-loaded separately from the React shell. Its static worker/assets folders are served locally under `/cesium/` in both development and production, following the [Cesium quickstart](https://cesium.com/learn/cesiumjs-learn/cesiumjs-quickstart/). Deploy `dist/` at the origin root. The Cesium engine produces a large JS chunk; Vite reports that size as a warning. There is no second renderer or globe. Rendering uses explicit render requests after intro motion, low-power WebGL preference, capped drawing resolution, relaxed tile detail and an 80-tile cache. Input handlers, flights/timers, requests and WebGL resources are cleaned up on teardown.

Tests cover API response validation, unknown-value preservation, source URL safety and UTC-to-Finland conversion using isolated synthetic fixtures. They do not substitute for interactive GPU/browser profiling. Browser visual, responsive and performance verification must be completed on the demonstration laptop; automation access was blocked in this session before the page could be inspected.

## Added files

`src/App.tsx`, `src/components/Globe.tsx`, `src/api/client.ts`, `src/api/contracts.ts`, `src/main.tsx`, `src/styles.css`, `src/vite-env.d.ts`, `tests/contracts.test.ts`, `public/branding/nsi-satellite-orbit-logo.png`, `index.html`, `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `.gitignore`, `.env.example`, and this README. Existing `.gitkeep` and `example.js` are preserved. Hazard perspectives are a separate feature pending real-data and simulation contracts.
