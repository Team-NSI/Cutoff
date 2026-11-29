# Final backend handover inventory

## Phase 14 prepared source and artifacts

Current development branch: `feature/final-galileo-integration`, based on main `1979a8b` after the teammate's frontend merge. Phase 14 changes are **uncommitted/unpushed** for user review. Do not confuse the committed pre-Phase-14 baseline described below with this new source snapshot. No Phase 14 final commit or publishing result exists.

The original `3a85dea` archive below remains a historical backup; its durable checksum was manually verified by the user. The new Phase 14 bundle includes both FINPOS ZIPs, extracted Galileo navigation members, the geometry generation and six previews, all previous artifacts, updated registry and source attributions. The bundle requires the reviewed Phase 14 code snapshot; remote main currently lacks it. Do not bypass fingerprints or force-add data. FINPOS redistribution permission is not established; no upload is authorised/performed.

- Verified durable archive: `/Users/samirbk/CutOff-Handover-Phase14/cutoff-phase14-artifacts-20261128.tar.gz`.
- Verified temporary original: `/private/tmp/cutoff-phase14-handover-20261128/cutoff-phase14-artifacts-20261128.tar.gz`.
- Size: **65,094,584 bytes (62.079 MiB)**; **506 payload files plus one embedded manifest**, **221,138,356 payload bytes**.
- SHA-256: `7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b`.
- Sidecar: archive filename with `.sha256` appended. Both archive copies were hashed successfully by Codex; no manual verification workaround was needed for this location.
- Test extraction: all payload hashes/sizes/nanosecond timestamps matched; copying the matching source snapshot into that temporary extraction and running the artifact validator verified **74 registered checksums and recomputed 242 Galileo epochs**.
- Preservation: all **488** earlier data/result files retain hashes/mtimes; all **69** previous registry entries are substantively identical. Thirteen nested source-archive members passed credential/path scans. No flagged credentials, personal-location fields, disposable caches, environments, node_modules or Git history are included. The registered original Overpass response under `data/raw/roads/cache` remains required source evidence.

The archive includes `docs/DATA_SOURCES.md` and `docs/GALILEO_OBSERVATIONS.md`; the other implementation/docs must come from the reviewed source snapshot. The previous archive is unchanged. The following extraction commands now target the Phase 14 archive; historical baseline details are retained separately below.

Before review, verify `git diff --check`, the 74 registered checksums, 368 backend tests, frontend tests/build and full-stack HTTP results. See [FINAL_FULLSTACK_REPORT.md](FINAL_FULLSTACK_REPORT.md) for remaining scientific/browser limitations. Stop before staging, committing or pushing.

## Historical baseline handover record (before Phase 14)

Handover preparation on **28 November 2026** verified branch **backend** at `3a85dea0a18133e536a4144a9ea445adaadf46c6`, matching live `origin/backend`. The implementation was committed and pushed; the working tree was clean before that documentation update. Backend was 77 commits ahead of `origin/main`, with zero behind. Upstream tracking was configured to `origin/backend`. No commit, push, merge, branch switch or history rewrite was performed during that preparation.

A checkout contains the backend implementation, but **does not contain all required application data**. Supply the separately packaged local artifacts below. Historical phase reports describe their original validation-time repository state and have not been rewritten. No archive was uploaded or transmitted.

## Required material

| Material | Include / purpose |
| --- | --- |
| `backend/`, `scripts/`, `docs/`, `environment.yml`, `.env.example` | Committed source/configuration/docs, including the final verification scripts. Use the existing cutoff environment, or recreate it from environment.yml on a teammate's machine. Model provenance fingerprints depend on exact source bytes. |
| `data/manifest.json`, `data/scenarios/` | Validated registry, existing scenario/configs and analysis parameters. Keep project-relative paths. |
| `data/raw/` | All original source windows/responses/sidecars and approved Sentinel-1 TIFF/TAR/request/catalogue/metadata/diagnostics. No reacquisition is authorised. |
| `data/processed/` | Current preprocessing, road/population/exposure/facility generations and satellite `1d512d8d7ef4a13c62c741f1`; include referenced supporting generations/artifacts. |
| `data/results/` | Current model reports, saved simulation/impact/plan/review/evidence/Exercise outputs, previews and actual integration examples. Dependencies are not limited to the 63 directly registered files. |
| Final documents | DEMO_RUNBOOK.md, FINAL_PROJECT_FACTS.md, PHASE12_REPORT.md, FRONTEND_INTEGRATION.md, SENTINEL1_OBSERVATIONS.md, API_INVENTORY.md, openapi.json/api_inventory.json |
| Final verification outputs | `data/results/integration/phase12_20261128T124932631725Z/` — readiness, actual responses, timings, OpenAPI, verification, independent satellite checks, hygiene and registered-file inventory |

Most data/artifact files above are **ignored by Git**. The machine [handover_inventory.json](../data/results/integration/phase12_20261128T124932631725Z/handover_inventory.json) lists all **63 registered local paths** with hashes/sizes and ignore status, plus measured storage/largest files. For a reliable full local handover, preserve the data tree and source snapshot rather than omitting unregistered dependency sidecars or older referenced generations. No dataset is reclassified as synthetic/real by packaging.

## Size and timestamp considerations

Measured application storage at handover preparation:

| Tree | Files | MiB |
| --- | --- | --- |
| `data/raw` | 85 | 14.793 |
| `data/processed` | 152 | 124.703 |
| `data/results` | 251 | 60.206 |

The data trees together are **199.702 MiB** (488 files). Largest measured file: `data/results/integration/phase12_20261128T124932631725Z/api_examples.json` (**13.071 MiB**). Repeated historical exposure generations and complete response examples contribute to size. No single measured file exceeded 100 MiB. Submission-platform limits were not supplied, so acceptance is not assumed. Do not commit raw data, change ignore rules or delete older validated artifacts to reduce size without explicit approval.

Preserve nanosecond modification times when transferring where possible. Older readiness readers compare recorded size/mtime before reporting validation-current; byte-identical files copied with altered timestamps can appear stale. Run the **read-only** validator and `/status` after transfer. If checksums match but recorded validation timestamps differ, obtain controlled revalidation from the backend maintainer; do not bypass provenance checks or silently rewrite raw files. Different source bytes/line endings can also stale code fingerprints.

## Exclude secrets and disposable caches

Do **not** distribute `.env`, OAuth credentials/tokens, machine environments or `.cache`/pytest/Matplotlib caches. `.env.example` has names/empty placeholders only. Acquisition credentials are unnecessary for the verified local demonstration. `.env` remains ignored/untracked; known local credential values were absent from tracked files and actual final API examples/logs; bearer/JWT token checks of API examples found none. Test-only placeholder strings are not real credentials. Existing ignore rules were inspected and unchanged.

Dataset licences/attributions in manifest and DATA_SOURCES.md still apply; packaging does not grant new rights. Public-facility listings are not verified emergency destinations. A separate frontend and any basemap/CDN resources are outside this backend bundle and have not been rendered or verified offline here.

## Historical pre-Phase-14 artifact bundle

- Durable location: `/Users/samirbk/Documents/CutOff-Handover/cutoff-backend-artifacts-3a85dea.tar.gz`.
- Temporary original retained: `/private/tmp/cutoff-handover-20261128/cutoff-backend-artifacts-3a85dea.tar.gz`.
- Compressed size: **63,465,599 bytes (60.525 MiB)**.
- Contents: **490 payload files**, totalling **209,850,989 bytes**, plus `HANDOVER_BUNDLE_MANIFEST.json` (**491 regular archive entries**).
- SHA-256: `fc10af0f8f8f8eb611a57346c9fb3711c063903b79fc3d42ad6c40323d067dbb`.
- Checksum sidecar: the same archive path with `.sha256` appended.

The PAX tar.gz contains every file in `data/raw/`, `data/processed/` and `data/results/`, plus `data/manifest.json` and `docs/DATA_SOURCES.md`. Source licence/attribution metadata and supporting generations are retained. Scenario definitions/configurations come from Git. The registered original Overpass response under `data/raw/roads/cache/` is required immutable source evidence, not a disposable runtime cache; it is deliberately included. Disposable caches, environments, Git history and `.env` are excluded.

Every payload file has a recorded SHA-256, size and integer nanosecond mtime in the embedded manifest; PAX timestamps retain fractional seconds. A test extraction verified all 490 payload hashes/sizes and restored nanosecond timestamps, including all 63 registered checksums. The exact documented extractor below also passed a separate temporary-directory extraction. Original payload bytes and mtimes were verified unchanged after packaging. Content checks found no configured credential values, JWT/private-key/bearer-token signatures or flagged personal-location fields; three nested source-archive members also passed credential/path checks. Public facility, road, weather-station and aggregate population geography are intentional application data, not citizen location histories. These checks do not establish GDPR compliance or replace source review.

The existing read-only `scripts.validate_backend_artifacts` passed again after packaging: 63 registered local files, independently recomputed satellite grids/statistics/roads and seven previews verified; zero network requests and no registry write. This was artifact validation, not a rerun of the historical 356-test/104-HTTP-check suite.

The archive and checksum sidecar were copied to the durable Documents location above; the temporary originals remain intact. The user manually verified the durable archive in macOS Terminal and reported SHA-256 `fc10af0f8f8f8eb611a57346c9fb3711c063903b79fc3d42ad6c40323d067dbb`, exactly matching the expected digest. This is user-provided verification evidence: Codex could inspect copied file sizes but could not read the Documents copy because of local access restrictions. No upload or external transfer occurred. Agree recipients before transfer and preserve the checksum sidecar with the archive. Redistribution must retain applicable source credits, licence links, modification notices and ODbL obligations; combined outputs retain their source terms rather than acquiring a blanket software licence. No project software LICENSE is currently tracked.

## Teammate setup and extraction

Phase 14 source is currently uncommitted locally. Use this reviewed working tree for local review. Only **after separate user approval and publication** may a teammate obtain the integration source with the following commands; the remote feature branch does not yet exist:

```sh
git clone --branch feature/final-galileo-integration --single-branch https://github.com/Team-NSI/Cutoff.git Cutoff
cd Cutoff
git rev-parse HEAD
```

The Phase 14 artifact bundle was verified against the uncommitted integration source based on `1979a8b`. No final Phase 14 commit exists yet. After publication, record the reviewed commit explicitly; do not substitute changed model source bytes. For an existing checkout, preserve local work and deliberately obtain the reviewed integration source rather than overwriting files. The old `3a85dea` source is sufficient only for the historical archive, not the new Galileo generation.

Use the existing `cutoff` environment. Only on a new machine without it, create it from the committed definition (dependency installation was not performed during handover preparation):

```sh
conda env create -f environment.yml
conda activate cutoff
python --version
```

The validated environment used Python 3.12.16. `environment.yml` is not a fully pinned environment lock; platform-dependent resolution can differ and must pass validation.

Place the supplied archive and sidecar together. In that directory, verify:

```sh
shasum -a 256 -c cutoff-phase14-artifacts-20261128.tar.gz.sha256
```

From the repository root, set the actual received archive path and run the following standard-library extractor in `cutoff`. It rejects unexpected members and conflicting existing bytes, verifies payload hashes, and restores exact nanosecond mtimes instead of relying on a tar extractor's fractional-timestamp handling:

```sh
export CUTOFF_ARTIFACT_ARCHIVE=/absolute/path/to/cutoff-phase14-artifacts-20261128.tar.gz
python - <<'PY'
import hashlib, json, os, shutil, tarfile
from pathlib import Path

archive = Path(os.environ['CUTOFF_ARTIFACT_ARCHIVE'])
expected = '7f51a56300088e638c985a75a5a5b12148327f393f76e3f3b1916e411bf38e6b'
assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected
root = Path.cwd().resolve()
assert (root / 'backend/app/main.py').is_file(), 'Run from repository root'
with tarfile.open(archive, 'r:gz') as tf:
    members = tf.getmembers()
    assert len({m.name for m in members}) == len(members)
    assert all(m.isfile() and not Path(m.name).is_absolute()
               and '..' not in Path(m.name).parts for m in members)
    inventory = json.load(tf.extractfile('HANDOVER_BUNDLE_MANIFEST.json'))
    records = inventory['files']
    assert {m.name for m in members} == {r['path'] for r in records} | {'HANDOVER_BUNDLE_MANIFEST.json'}
    for r in records:
        target = root / r['path']
        assert target.resolve().is_relative_to(root), 'Path escapes repository'
        assert not any(p.is_symlink() for p in [target, *target.parents])
        if target.exists():
            assert target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == r['sha256'], 'Conflicting file: ' + r['path']
    for r in records:
        target = root / r['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with tf.extractfile(r['path']) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst)
        assert target.stat().st_size == r['size_bytes']
        assert hashlib.sha256(target.read_bytes()).hexdigest() == r['sha256']
        os.utime(target, ns=(r['mtime_ns'], r['mtime_ns']))
        assert target.stat().st_mtime_ns == r['mtime_ns'], 'Filesystem lacks required timestamp precision'
print('Verified and extracted', len(records), 'payload files')
PY
conda run -n cutoff python -m scripts.validate_backend_artifacts
```

Stop on any checksum, timestamp, provenance or readiness failure. Do not bypass checks, silently reacquire imagery or regenerate models to hide an incompatibility; consult the backend maintainer. The embedded bundle manifest stays in the archive and is not added to the repository.

Start FastAPI from the repository root:

```sh
conda run --no-capture-output -n cutoff python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open Swagger at `http://127.0.0.1:8000/docs` and inspect readiness at `http://127.0.0.1:8000/api/v1/status`. Use `http://127.0.0.1:8000/api/v1` as the frontend API base. Frontend origins `http://localhost:5173` and `http://127.0.0.1:5173` are allowed by default. Follow `FRONTEND_INTEGRATION.md` for API contracts and returned workflow IDs, and `DEMO_RUNBOOK.md` for the verified baseline. On separate machines, loopback addresses refer to different hosts; deliberately configure a private-LAN listener, frontend API base and exact allowed origin after network review. Do not expose the unauthenticated prototype publicly. No CDSE credentials are needed for this local demo.

## Integration references and review gate

Live remote heads inspected during this preparation:

| Branch | Commit |
| --- | --- |
| `backend` | `3a85dea0a18133e536a4144a9ea445adaadf46c6` |
| `main` | `593c9064ac2e1e01926bc094b585741b75ec2bcd` |
| `frontend-niroj` | `57d250382f842ebbe4d425d13143b8680f552942` |

The frontend has advanced from the earlier audited `5f3d599`; the earlier no-overlapping-paths finding must not be assumed for its new tip. Refresh the comparison during PR review. Recommend reviewing/merging backend into main first, then reviewing the frontend against updated main and testing the combined baseline: API base/CORS, returned simulation/impact/plan IDs, missing-artifact behavior, facility limitations, satellite image panels and unavailable emergency/Galileo capabilities. Browser rendering and full frontend offline operation remain unverified.

The earlier baseline documentation commit and backend-to-main merge completed before Phase 14. The frontend was subsequently merged by the teammate at main `1979a8b` (frontend tip `8c579fd` is an ancestor). Phase 14 does not repeat either merge. Current explicit instruction: keep all Phase 14 changes uncommitted and unpushed for review. Preserve the existing commits and branches.
