# Final full-stack validation report

Phase 14 is prepared on `feature/final-galileo-integration`, based on merged main `1979a8b`. Changes are uncommitted/unpushed for user review. Frontend integration was already merged by the teammate; it was not merged again.

## Actual architecture and findings

React 19 + Vite 6 + TypeScript + Cesium, existing npm lockfile. Commands: `npm run dev` (loopback 5173), `npm test`, `npm run build` (TypeScript then Vite). No lint script is configured. API base defaults to `http://127.0.0.1:8000`; `VITE_API_BASE_URL` accepts the server origin or `/api/v1`. A blank base means same-origin and needs an explicit reverse proxy; Vite here does not proxy API requests.

Existing production scenario/weather/tree/road/radar/simulation/impact/preparedness displays use backend responses with runtime parsers, cancellation and scope identity. No mock analytical production values were found in those flows. Static municipal navigation, branding and the teammate's illustrative film are presentation/context, not analytical observations. No citizen location/history input was introduced.

Missing integration found: Galileo, public-facility routing and warning-preview controls were absent; satellite display showed only one figure without acquisition dates/statistics. Added minimal existing-style evidence components and direct existing API calls. Facility origins come from real network node IDs; no arbitrary citizen coordinate or invented emergency designation is accepted. Warning previews require the active returned plan/simulation IDs and verify Exercise/not-transmitted/not-received/not-official response flags. The frontend never approves plans automatically. Radar figures remain sidebar images, never georeferenced map overlays.

## Executed evidence

- Backend: **368 passed**, 60.91 s. Initial unchanged suite: **356 passed**, 56.07 s.
- Registered checksums: **74 verified**, including all previous 63. New Galileo recomputation: **242 epochs**. Existing independent Sentinel-1 recomputation remains valid.
- Frontend: **24 tests passed**, production build succeeds. Existing Cesium chunk exceeds Vite's 500 kB advisory; no lint script exists. No additional packages beyond the approved existing lockfile were introduced.
- Actual Uvicorn HTTP workflow: **59 backend requests**, all expected statuses, and **6 served frontend resources**. Includes sequential baseline→simulation→impact→draft→facility route→Exercise warning, satellite sources/summary/roads/seven previews, Galileo metadata/summary/visibility/geometry/six previews, validation errors and CORS from the actual origin `http://127.0.0.1:5173`.
- Frontend production parsers independently accepted **13 actual backend responses** (`node --experimental-strip-types scripts/check-local-integration.mjs`). This is contract execution, not a substitute for browser interaction.
- Evidence: `data/results/integration/phase14_20261128T150425803818Z/{http_verification,api_examples}.json`; subsequent verification runs may add further phase14 directories.
- Native Chrome rendered the globe, entry screen and workspace with actual validated dataset availability. The browser connector host was unavailable; native accessibility control became unreliable/timed out during deeper study navigation. **Complete visual workflow, map-layer interactions, console/network inspection, Galileo UI interaction and mobile layout are not certified.** The conversation contains actual rendered screenshot evidence; no fabricated screenshot was generated.
- No new satellite/FINPOS downloads or external inference. No observed closures were invented. Offline backend numerical validation works; full frontend offline operation is not established because basemaps/CDNs may need network.
- The final 59-request backend workflow was repeated with external Python DNS/connect calls blocked and acquisition credentials disabled; zero external attempts were recorded. Both temporary servers stopped cleanly. All 488 earlier data/result files retain hashes and nanosecond mtimes; all 69 earlier registry entries remain substantively identical.
- Final bundle: `/Users/samirbk/CutOff-Handover-Phase14/cutoff-phase14-artifacts-20261128.tar.gz`, 65,094,584 bytes, 506 payload files plus one embedded manifest; SHA-256 `7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b`. Temporary original and historical archive retained. Test extraction with the matching source snapshot passed 74 checksums and 242-epoch recomputation. No archive was uploaded.
- The exact documented extractor also passed a fresh 506-file extraction. Re-running the Galileo builder reused the same generation without changing registry bytes or its mtime. Structural OpenAPI comparison confirms all 49 previous operations and existing schemas are unchanged; seven Galileo operations bring the total to 56.

## Operation and remaining gates

From repository root: `conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`. In a second terminal: `cd frontend && npm run dev -- --port 5173 --strictPort`. Open `http://127.0.0.1:5173/`, Swagger `http://127.0.0.1:8000/docs`. Select the actual Hannes study. Historical evidence→Galileo panel; Rehearsal→baseline description/acknowledgement→calculate→population→draft→conditional facility route→Exercise preview. Public facilities remain unverified for emergency use.

After restoring the artifact bundle, run `conda run -n cutoff python -m scripts.validate_backend_artifacts`. Then backend tests, frontend tests/build, and `conda run -n cutoff python -m scripts.verify_fullstack`; run the frontend production-parser check from frontend/. Stop on checksum/provenance/readiness failures, never bypass them. Missing artifacts must show unavailable states. Restart backend after code/config changes and Vite after changing VITE_API_BASE_URL.

Remaining: approved disruptive exercise inputs (exact physical IDs, supported timestamp, reason/mode and explicit approval); independent complete orbital reference validation; FINPOS redistribution permission; complete browser/console verification; genuine receiver positioning/accuracy/OSNMA; verified emergency destinations; actual EWSS transport. Geometry is not measured reception or accuracy; radar difference is not damage; local processing is not GDPR certification. Review all changes and the archive before any commit/push. No publication or main merge was performed.
