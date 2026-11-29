# Integrated source and deployment verification — 29 November 2026

Remote main `2d96a15` was fetched and merged into `feature/final-galileo-integration` as local merge `12a6345`, preserving prior Galileo commit `3786b56` and all teammate history. The full pre-merge tracked/untracked local preparation was saved in a retained stash, then reapplied. One ScenarioOverview import conflict was manually resolved by retaining both sets of imports, the teammate's controlled perspective/vulnerability interface, and local Galileo/radar/SafeHaven panels. No reset/rebase, branch deletion, force-push or cloud deployment occurred. The new/reapplied work remains unstaged for review.

## Combined application

The latest teammate weather forecast, municipality navigation, vulnerability/exposure views, source power-asset context and map labels remain intact. Development-only city rehearsal illustrations remain development-only; they are not registered historical damage or population results. DWD forecast imagery remains separate from stored Hannes weather/exposure. Existing Galileo interpretation limitations, public-facility uncertainties and Exercise warning flags are preserved.

The Vercel build validates the configured HTTPS API base and rejects missing/loopback/non-HTTPS settings when VERCEL=1. Existing Cesium assets are copied by Vite. `VITE_USE_CESIUM_ION=false` documents the new teammate opt-in mechanism; private acquisition credentials never belong in browser variables. Render uses the existing Docker/persistent-data/bootstrap configuration with a versioned micromamba base and runtime dependency subset. No source model fingerprints or validated data bytes were changed for deployment.

## Actual checks

- macOS cutoff backend after deployment-portability fixes: **376 passed in 65.85 s** (374 initial combined cases plus two regression cases).
- Combined frontend: **43 passed**; production Vite/TypeScript build passed. Existing Cesium chunk-size warning remains.
- Vercel-mode build with an HTTPS example API origin passed; missing API origin correctly failed with an actionable configuration error.
- **74 registered local-file SHA-256 checksums** passed; independent Sentinel-1 verification and same-implementation recomputation of **242 Galileo epochs** passed.
- Actual loopback workflow: **59 backend HTTP checks + 6 served frontend resources**, including baseline→impact→preparedness→conditional route→Exercise preview, satellite metadata/figures and Galileo data/figures. Evidence: `data/results/integration/phase14_20261128T231739669469Z/` (UTC-stamped directory).
- Frontend production contract parsers accepted **13 actual backend responses**.
- A pre-existing Vite server already occupied port 5173; its working directory was verified as this repository's frontend and it was reused, not killed. The separate verification backend had acquisition credentials disabled and external Python connections blocked.
- Browser connector still reports “browser access host is unavailable.” Complete browser interactions/console verification are not claimed. The user should perform the manual workflow in DEPLOYMENT.md before public sharing.
- Fresh preservation check passed for all **504 bundled data files**, including `data/manifest.json` and the prior application artifacts, with exact hashes and nanosecond mtimes. The reviewed source scan covered 289 files before the final report edits, with no configured credentials/JWT/private-key matches; `.env` remains excluded. No source ZIP, analytical generation or model output was replaced.

## Linux image and final status

The Linux/amd64 image built successfully as `cutoff-render:integrated` (local image ID `sha256:e66f339b1ca281e31ae93c6da9451926b69f2e6ebddcb009a69ccb0b8eeac798`). The actual approved bundle was restored into a temporary data directory: 506 payload files passed the importer. Linux artifact validation passes all 74 registered hashes, Sentinel-1 source/output checks and 242 Galileo epochs; no external requests or registry write occurred.

### Portability defects found and fixed

The initial Linux check correctly failed exact projected-request and affine comparisons: PROJ arithmetic differs by nanometres across OSes. `cached_request_matches` now allows at most **1e-7 metre** absolute rounding in bbox/polygon coordinates only. Geometry structure, all processing/evalscript/time/identity fields and source hashes remain exact. Tests reject changed processing, millimetre shifts, malformed geometry and nonfinite values.

The verifier checks the intended grid against the serialized grid within the same coordinate tolerance, then uses its exact serialized affine. Raw-source warp values must match within **2 Float32 eps relative, zero absolute floor**, with exactly matching validity/NoData masks. Measured Linux maximum absolute linear-power difference was **1.4901161193847656e-8**, maximum relative difference **1.1244890174566535e-7**. The independently verified serialized power then drives the strict saved dB/statistic/road checks, avoiding cumulative platform drift. No model algorithm, stored request, raster or analytical value was changed. This is a quantified roundoff bound, not a disabled provenance check.

The Galileo verifier previously compared nested epoch lists for exact equality instead of recursively applying its existing strict numeric tolerance. List recursion now retains exact lengths/identities and rejects material drift, with an isolated regression test. Independent complete orbit validation remains unestablished.

The final container completed **56 actual HTTP checks** with `--network none`, including the full baseline chain, matching simulation/impact/plan IDs, conditional facility routing, local Exercise preview, Galileo metadata/geometry/six figures and Sentinel-1 sources/seven figures. CORS was exercised with an explicitly configured HTTPS example Vercel origin. Its startup artifact validation passed before serving the APIs. This is real TCP inside the Linux container, not a mocked transport, and does not certify a cloud URL that has not been created. The temporary Linux and macOS verification API servers stopped cleanly; the pre-existing frontend server was left alone.

**The complete corrected Linux/amd64 backend suite passed: 376 tests in 594.92 seconds**, with external networking disabled. This run used the built runtime image and a read-only mount of the final corrected test directory; Linux/amd64 emulation ran on the Apple Silicon host. Linux also exposed overly broad path-leak test assertions: `/app` matched legitimate relative `backend/app/...` provenance. Those assertions now match JSON values starting with the absolute project root, while retaining exact response/provenance checks. The corrected macOS full suite passed all 376 cases. Superseded diagnostic runs were stopped; the final complete run used current test assertions and the validated runtime image. No paid service, Render account connection, Vercel project, data upload or remote push has been performed. The user still needs to publish the reviewed complete source, choose access control, configure actual platform URLs and import the approved artifact bundle.
