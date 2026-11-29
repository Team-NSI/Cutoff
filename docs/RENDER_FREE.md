# Render Free: private HTTPS startup restore

The user chose Render Free and private HTTPS delivery on 29 November 2026. Free services have no persistent disk or Shell/SSH. `render.yaml` now selects Free without a disk. No account, plan, upload or cloud configuration was changed by the agent.

## Private bundle storage

Use the existing verified archive unchanged:

```
/Users/samirbk/CutOff-Handover-Phase14/cutoff-phase14-artifacts-20261128.tar.gz
SHA-256 7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b
65,094,584 bytes; 506 payload files plus embedded inventory
```

The operator must select private storage and upload this bundle. No provider/link has been configured or tested yet. Keep attribution metadata and previously confirmed Render hosting permission; do not publish the archive/raw datasets in Git, public releases or public buckets.

Storage must provide a direct HTTPS GET returning exact archive bytes with HTTP 200. File-sharing HTML pages and redirect links are unsupported. A signed URL's query string is a secret: enter it only in Render Environment, never chat, source, logs or Vercel. Expiring URLs must be renewed before expiry, because every fresh instance needs the bundle again. Follow the chosen provider's expiry/access policy. A running server can stay healthy while its next cold start would fail on an expired link.

## Configure Render

First review/publish the new source containing `scripts/fetch_deployment_artifacts.py`; commit `71b1785` alone does not include it. Use main, Docker runtime, repository root build context and the existing Dockerfile/CMD. Keep the existing service on Free. A manually created service does not automatically apply render.yaml settings.

| Key | Value |
| --- | --- |
| `CUTOFF_PROJECT_ROOT` | `/app` |
| `CUTOFF_ENVIRONMENT` | `production` |
| `CUTOFF_DEBUG` | `false` |
| `CUTOFF_CORS_ORIGINS` | `["https://cutoff-rehearse.vercel.app"]` |
| `CUTOFF_ARTIFACT_URL` | Private direct HTTPS download URL, set only in Render |
| `CUTOFF_ARTIFACT_SHA256` | `7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b` |
| `CUTOFF_BOOTSTRAP_ONLY` | `true` while configuring; `false` when ready for restore/validation |

No CDSE credentials, Shell, SCP, disk or build-command override is needed. Bootstrap mode does not download anything. Only activate after the private URL and new source are ready.

## Startup and verification

Set `CUTOFF_BOOTSTRAP_ONLY=false`, save and deploy. Startup streams at most 128 MiB into a temporary file, using bounded timeouts and a five-minute chunk deadline, without retries/redirects. It checks SHA-256 before the existing safe importer checks member allowlists, payload hashes, conflicts and exact nanosecond mtimes. The temporary download is removed. Offline registered-artifact/provenance validation must then succeed before Uvicorn starts. No new satellite acquisition occurs and no provenance check is bypassed.

Logs should show `Verified/restored 506 approved artifact files.`, then successful validation of 74 registered files and 242 Galileo epochs. The downloader does not print private URLs or provider response bodies. Failure stops startup. Privately check provider access/expiry/content; do not change the expected hash or regenerate evidence to suppress errors.

Check these after activation:

```
https://cutoff-backend-gldb.onrender.com/health
https://cutoff-backend-gldb.onrender.com/api/v1/status
https://cutoff-backend-gldb.onrender.com/api/v1/galileo/status
https://cutoff-backend-gldb.onrender.com/docs
```

Health must no longer say bootstrap_only. Inspect baseline readiness and honest unavailable operational capabilities. Then configure Vercel's `VITE_API_BASE_URL=https://cutoff-backend-gldb.onrender.com` and rebuild. Verify hosted HTTPS/CORS, imagery/figures and the baseline browser workflow.

## Limits and evidence

Free instances lose local changes on restart/redeploy/spin-down. Every fresh instance restores the original approved snapshot: new simulations/plans/review states are temporary. Preserve the authoritative local archive. Download/validation increases cold-start latency and repeated restores consume provider transfer/Render service-initiated bandwidth allowances. This design does not provide durable storage or immediate availability.

Validation of this adaptation: **388 backend tests passed in 61.81 seconds** on macOS; **18 deployment tests passed** in the rebuilt Linux/amd64 image. No new dependencies were added.

The existing Linux image passed offline artifact validation under a 512 MiB cap, with measured cgroup peak 300,023,808 bytes (about 286 MiB). A separate final-image check performed a real loopback HTTPS download of the approved archive, using a test CA with certificate verification enabled, and the actual startup entry point restored all 506 files and validated the artifacts before serving. It completed 30 baseline workflow HTTP checks plus Galileo status, satellite status and Swagger (33 checks total). External container networking was disabled; the source bundle was mounted read-only and all restored data remained inside the temporary container.

The full restore/workflow test's cgroup memory peak reached its **512 MiB cap** (includes test processes and file cache). This demonstrates a successful sequential check under that bound, not spare capacity, concurrency/load safety, real provider transfer or actual Render startup deadlines. Hosted acceptance remains pending. The API still lacks production authentication; CORS is not access control.

Preservation review found all 503 bundled raw/processed/result files unchanged in bytes and nanosecond mtimes. The tracked data/manifest.json still matches the archive byte-for-byte; its filesystem mtime differs following the previously approved Git main merge, which rewrote that tracked file. No dataset or registry content was changed by this adaptation. No source publication, account creation or artifact upload occurred.

Sources: [Render Free limitations](https://render.com/docs/free), [service-initiated bandwidth](https://render.com/docs/outbound-bandwidth).

## Hosted connection diagnosis — 29 November 2026

After deployment of e0489d9, direct read-only checks confirmed the live backend health returned healthy/production and the deployed Vercel JavaScript embedded `https://cutoff-backend-gldb.onrender.com`. The live scenario response returned HTTP 200 with `Access-Control-Allow-Origin: https://cutoff-rehearse.vercel.app`. The production frontend catalogue parser accepted its Hannes/Pirkkala entry and 288 historical observation timestamps. The dataset was present; the map's unavailable-study message did not establish missing data.

A timed catalogue request took **117.073401 seconds** under the then-current service load. The full readiness endpoint exceeded a separate 60-second diagnostic deadline. The frontend's old 15-second GET timeout could therefore discard valid responses. The prepared fix uses bounded 180-second requests (without automatic write retries), publishes dataset/catalogue responses independently, and defers the full capability audit until catalogue completion. All **49 frontend tests** and the production build initially passed; after preserving teammate main through `e523f5a`, **52 frontend tests** and the combined production build passed. This fix does not speed up backend computation or certify Free-tier concurrency; hosted browser acceptance after publication remains required. Use Refresh availability once rather than repeatedly adding expensive overlapping requests.
