# Render backend and Vercel frontend — deployment preparation

**Current launch choice: Render Free with private HTTPS startup restore.** Follow [RENDER_FREE.md](RENDER_FREE.md). The user selected this after bootstrap deployment succeeded. The paid persistent-disk upload procedure below is an alternative. Source through `71b1785` is committed and pushed; the new Free-tier changes require review/publishing. The live backend is currently bootstrap-only, not application-ready. `render.yaml` now selects Free without a disk; paid storage descriptions below describe the earlier alternative.

Latest remote integration: `origin/main` at `2d96a15` was merged into `feature/final-galileo-integration` in local merge `12a6345`, preserving the Galileo backend commit `3786b56` and teammate history. The ScenarioOverview import conflict was resolved by retaining vulnerability/navigation changes alongside Galileo/radar/SafeHaven panels. A pre-integration stash is retained as a backup. Additional source, frontend and deployment edits remain uncommitted for review. No cloud resource has been created, archive uploaded or code pushed. Select and publish the complete reviewed snapshot before connecting the platforms; current remote main alone does not contain all local work.

## Architecture

- Render Docker web service, one Uvicorn worker, persistent disk mounted at `/app/data`.
- Vercel project rooted at `frontend/`, Vite build into `dist/`.
- HTTPS API calls from the exact Vercel production origin to the Render origin.
- No imagery acquisition, FINPOS download or CDSE credentials are required.

Docker uses the runtime/test dependency subset in `environment.render.yml`, derived from `environment.yml`, including native geospatial libraries from conda-forge. A versioned micromamba base and conda-forge-only solve avoid the earlier slow mixed-channel Miniconda resolution. Notebook kernels are omitted. A successful macOS suite does not certify Linux numerical/provenance compatibility; the actual image and artifact checks are recorded in the integration report.

Integrated local checks: **376 backend tests passed on both macOS and Linux/amd64**, **43 frontend tests passed**, Vite/TypeScript production build passed (existing Cesium chunk-size advisory), **74 registered checksums verified** and 242 Galileo epochs recomputed. Six isolated deployment tests cover conflict refusal, path safety, archive checksum failure, nanosecond restoration and non-overwriting configuration seeding. The deployment importer also restored the actual bundle into a temporary directory: 506 payload files and all 74 registered hashes/mtimes matched. A temporary loopback bootstrap server returned health and rejected business GET/POST calls with 503, then stopped. Render YAML/Vercel JSON syntax and paths passed local checks; `git diff --check` passed. Vercel builds now fail explicitly if VITE_API_BASE_URL is missing, non-HTTPS or a loopback URL. A build with an HTTPS example origin passed; no service exists at that example origin.

The initial Miniconda build was stopped during the earlier files-only preparation. The replacement integrated Linux/amd64 image builds successfully and validates the restored artifacts, including quantified cross-platform floating-point checks; see `INTEGRATION_DEPLOYMENT_REPORT.md` for full runtime/suite results. No services/accounts were connected, artifacts uploaded or code pushed. The user will connect the repository and configure the platforms manually.

Render uses an ephemeral filesystem unless a paid persistent disk is attached. Only `/app/data` persists here. Disk-backed services are single-instance and do not provide zero-downtime deploys. The disk is unavailable during image build/pre-deploy commands, so the startup script performs artifact validation at runtime. Sources: [Render Docker](https://render.com/docs/docker), [persistent disks](https://render.com/docs/disks), [Blueprint specification](https://render.com/docs/blueprint-spec).

## Render settings

Use repository root as the build context, Dockerfile `./Dockerfile`. Do not set root directory to `backend/`: imports, scripts, scenario configuration and provenance paths require the repository structure. For the paid-disk alternative, select **Standard compute and a 1 GB disk** in Frankfurt; review cost/region before creation. The current `render.yaml` instead selects Free without a disk. No resource was purchased here. Resource capacity under concurrent users is not load-tested. Auto-deploy is disabled to prevent accidental deployment of unreviewed commits.

Set these environment variables in Render:

```text
CUTOFF_ENVIRONMENT=production
CUTOFF_DEBUG=false
CUTOFF_PROJECT_ROOT=/app
CUTOFF_CORS_ORIGINS=["https://YOUR-PROJECT.vercel.app"]
CUTOFF_BOOTSTRAP_ONLY=true
```

Replace the origin placeholder when Vercel assigns the real URL. It must have scheme/hostname and no trailing slash or path. Add custom domains explicitly. Do not allow all `*.vercel.app` projects or assume previews are trusted. No API/host URLs exist yet. Render supplies `PORT`; `scripts.start_render` binds `0.0.0.0:$PORT`. Health check `/health` tests process health, not analytical readiness.

Bootstrap mode exposes only `/health` (with `application_ready=false`); other requests return 503. It allows provisioning the persistent disk without serving the application's write endpoints before data preparation. Do not point the public frontend at a bootstrap-only backend and call it ready.

## Provision application data (explicit operator action)

Git and the Docker build deliberately exclude raw/processed/results data and archives. The new Docker context also excludes `.env`, frontend dependencies and Git history. The disk is seeded with the tracked registry/scenarios only; that does not create missing application data.

Existing verified bundle:

```text
/Users/samirbk/CutOff-Handover-Phase14/cutoff-phase14-artifacts-20261128.tar.gz
SHA-256 7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b
65,094,584 bytes; 506 payload files plus embedded manifest
```

The user explicitly reported on 29 November 2026 that permission to host the FINPOS files has been confirmed. This is user-provided permission evidence; the original dataset licence metadata is not rewritten or invented. Hosting approval does not automatically authorise public raw-file redistribution. No upload has been performed. Keep attribution/terms with artifacts, do not expose the data directory as static hosting, and never transfer `.env` or account credentials.

After service creation, use Render's documented SSH/SCP connection details to transfer this approved bundle into `/app/data/import/` (create the directory using Render Shell). Use the actual Render dashboard endpoint/port/key settings, not an invented SSH hostname. Do not put the bundle in Git or use a public download URL. [Render disk transfer instructions](https://render.com/docs/disks#transferring-files).

In Render Shell, from `/app`:

```sh
python -m scripts.restore_deployment_artifacts \
  /app/data/import/cutoff-phase14-artifacts-20261128.tar.gz \
  --sha256 7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b
python -m scripts.validate_backend_artifacts
```

The importer verifies the archive, safe members, inventory, payload hashes, conflicts and exact integer nanosecond mtimes. It refuses differing existing files rather than overwriting them. The saved data registry must match the reviewed source/bundle. Stop on any mismatch; do not delete existing outputs or bypass provenance. For later deployments, retain the disk and deliberately migrate compatible data; configuration seeding never overwrites existing registry/config files.

After the validator passes (currently expected: 74 registered files and 242 Galileo epochs), set `CUTOFF_BOOTSTRAP_ONLY=false` and manually redeploy/restart. Normal startup refuses to serve the business API if artifact validation fails. Do not re-enable bootstrap just to mask a broken application. Inspect `/api/v1/status` and `/api/v1/galileo/status`; unavailable receiver/OSNMA/EWSS/emergency capabilities should remain unavailable.

## Vercel settings

Import the reviewed repository/branch after it has been approved and pushed. Settings:

| Setting | Value |
| --- | --- |
| Root Directory | `frontend` |
| Framework | Vite |
| Install Command | `npm ci` |
| Build Command | `npm run build` |
| Output Directory | `dist` |
| `VITE_API_BASE_URL` | `https://YOUR-API.onrender.com` |
| `VITE_CESIUM_ION_TOKEN` | Optional public, URL-restricted Cesium token; leave unset for fallback |
| `VITE_USE_CESIUM_ION` | `false` by default; set `true` only to opt into the configured public ion token |

`frontend/vercel.json` records those build settings. Existing Vite configuration copies Cesium Workers/Assets/ThirdParty/Widgets into the build. The current app has no history-router deep-link routes, so no blanket rewrite is added that could turn missing worker/image URLs into HTML. [Vercel Vite documentation](https://vercel.com/docs/frameworks/frontend/vite).

VITE_ values are browser-visible build-time settings. Never put private tokens or CDSE credentials there. Use an HTTPS Render URL to avoid mixed content. Changing the API URL requires a Vercel rebuild. Set the exact assigned Vercel origin in Render's JSON CORS list, then restart the backend. A blank API base means same-origin and will not work without a deliberately configured proxy. Vercel previews have different origins and require explicit separate approval/configuration.

## Acceptance before sharing

The current API has no production authentication or role enforcement, including plan review and filesystem-persisting POST workflows. CORS is not authentication or a firewall. This preparation does not certify a safe unrestricted public service. Keep access behind an explicitly chosen access-control layer for a restricted demo, or separately approve/implement API authentication before unrestricted public use. Never embed a shared private backend API key in VITE_ settings. An authenticated proxy would need a separately reviewed server-side design.

Run existing backend tests and artifact validator, frontend tests/build and the complete manual browser workflow. Check actual hosted HTTPS/CORS responses, Cesium workers, imagery attribution, Galileo and satellite images, returned workflow IDs, errors and state resets. The existing full-stack verifier intentionally permits loopback only; do not weaken it for cloud tests. Use read-only hosted checks below, then deliberately test approved baseline POSTs in the browser. No disruptive exercise is approved.

```sh
curl --fail https://YOUR-API.onrender.com/health
curl --fail https://YOUR-API.onrender.com/api/v1/status
curl --fail https://YOUR-API.onrender.com/api/v1/galileo/status
curl --fail https://YOUR-API.onrender.com/openapi.json
curl -i -X OPTIONS https://YOUR-API.onrender.com/api/v1/simulations \
  -H 'Origin: https://YOUR-PROJECT.vercel.app' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: content-type'
```

Verify that data and saved results survive a controlled restart. Keep backups outside the service. Watch disk growth from saved workflows and logs, CPU/memory and timeouts; concurrency/resource limits have not been established. One worker reduces concurrent filesystem writers but does not provide a transaction/authorisation system. Do not enable multiple workers or instances without reviewing those assumptions.

## Rollback and remaining decisions

Record the exact reviewed source commit, container digest and data generation before deployment. A source rollback can invalidate fingerprinted artifacts; validate the matching source/data pair before reactivating traffic. Do not overwrite the historical bundles or regenerate scientific data merely to force readiness.

Outstanding: actual Render/Vercel URLs, reviewed source publishing, real cloud provisioning/data upload, chosen access control and complete browser acceptance. Teammate source reconciliation is completed locally; see the integration report for the container outcome. A history-preserving remote merge was made locally at the user's integration request; the restored/new work is not committed or pushed. No cloud creation or deployment occurred.
