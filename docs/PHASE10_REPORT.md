# Phase 10 actual development report

## A. Readiness verification

Branch **backend** was verified before edits and remains unchanged. All existing uncommitted Phase 9 work was preserved. The starting full suite passed **298 tests**; all **37 original registered local files** verified. Existing simulation, population-impact and local preparedness artifacts were accessible and compatible. Original road import metadata does not establish its travel filter; the existing graph is reused with permissions explicitly unverified.

## B. Implementation

Created `backend/app/safehaven/{__init__,facility_model}.py`, `backend/app/schemas/safehaven.py`, `backend/app/services/{safehaven_service,galileo_service,alert_preview_service}.py`, `backend/app/api/routes/safehaven.py`, `backend/app/geospatial/safehaven_previews.py`, `backend/tests/test_safehaven.py`, `scripts/{acquire_safehaven_facilities,import_lipas_facilities}.py`, `docs/SAFEHAVEN_MODEL.md`, `docs/GALILEO_INTEGRATION.md` and this report. Updated `AGENTS.md`, `README.md`, API router, `data/manifest.json` and `docs/DATA_SOURCES.md`. Prior uncommitted Phase 9 files remain present and functional.

Reused the existing dataset registry/safe-path/SHA-256 utilities, atomic JSON, original-node nearest association, network loading, immutable scenario copy/application, directed route comparison, saved simulation and preparedness evidence loaders. No new dependency, routing network, frontend, inference client, receiver stack, database or production authentication.

## C. Facility data and approval

Explicit user approval was received for the bounded public LIPAS query. Provider: **LIPAS / University of Jyväskylä**; public GET, no authentication; **CC BY 4.0**. Exact executed source URL is preserved in the raw retrieval sidecar and registered source provenance:

```text
https://api.lipas.fi/v1/sports-places?closeToLon=23.645&closeToLat=61.465&closeToDistanceKm=1.5&fields=name,type.name,type.typeCode,lastModified,owner,location.coordinates.wgs84&lang=en&pageSize=100&page=1
```

Actual raw response: **21,560 bytes / 82 records**, one HTTP-200 page; SHA-256 `cbe0e6c313a8a2f85ec917d92bc15998aef9b7eeef55851da097238b33c8e460`. The approved limit was 2 MB within 1.5 km. Metadata advertised no download size. No restricted shelter inventory or citizen location was requested. Municipal ArcGIS metadata was inspected only; unclear source terms/access meant no dataset was acquired from it.

Conservative normalization selects Municipality-owned published Gym/Gymnastics hall/Competition ice arena records: **10**, with 72 excluded and logged. These are published public indoor facility references, not verified emergency destinations. All **10** retain unknown emergency designation, current opening/readiness/capacity. Source `lastModified` has no offset; it is preserved verbatim, with no invented reference timezone. Distinct colocated source IDs remain separate. **8** facilities associate within the 250 m engineering threshold and existing road-geometry envelope; **2** remain unassociated.

| Facility ID | Original LIPAS ID | Published name | Published category | Associated node | Distance (m) | Accepted |
|---|---|---|---|---|---:|---|
| `facility_06d6d0c8ef6681716e29a507` | 605474 | Soljan lastentalo | Gymnastics hall | 390265091 | 67.259462 | True |
| `facility_1b26d9db1837f03218f915ff` | 601990 | Pirkkalan vapaa-aikakeskuksen monitoimisali | Gymnastics hall | 1598868213 | 126.607239 | True |
| `facility_237138b760ab2221f763ab42` | 88988 | Pirkkalan vapaa-aikakeskuksen liikuntasali | Gymnastics hall | 1598868213 | 67.351018 | True |
| `facility_24115110876523b2893545ff` | 78780 | Liikuntatalon kuntosali | Gym | 1598868213 | 103.488424 | True |
| `facility_6d0553a9e4a58a27b4d4a16e` | 614387 | Toimintasali | Gymnastics hall | 1598868213 | 42.050917 | True |
| `facility_7036d900631e61dd54e36a4a` | 514465 | Kurikanpirtin päiväkodin liikuntasali | Gymnastics hall | 395223182 | 172.670270 | True |
| `facility_b6bfb50780346d62bcaf6d81` | 514471 | Päiväkoti Kurikan Helmen liikuntasali | Gymnastics hall | unavailable | 294.913824 | False |
| `facility_c1bfd4f55843aa5cca3a5d59` | 89902 | Pirkkalan jäähalli | Competition ice arena | 394693623 | 91.317791 | True |
| `facility_d460348903c16cfb67adda17` | 614296 | Monitoimisali | Gymnastics hall | 395223025 | 147.081759 | True |
| `facility_d813c503ff6e89b5caab768d` | 514457 | Kurikankulman koulun liikuntasali | Gymnastics hall | unavailable | 250.944564 | False |

Actual registered source/output checksums:

| Dataset | SHA-256 |
|---|---|
| `lipas_facility_raw` | `cbe0e6c313a8a2f85ec917d92bc15998aef9b7eeef55851da097238b33c8e460` |
| `lipas_facility_request_metadata` | `54579dc3f65d1b487a2737515cc348a8e185d17b6c1154985d5ec8c8bd53335c` |
| `safehaven_facilities` | `fcfb604758201cb050ca72e2090b982bcca1c6044b7bdb2a9eab44335122c26e` |
| `safehaven_facility_associations` | `3d6fe2c5929b34577e7e7723805ec2076dffcc5281d2ff5af097e9ffc7195133` |
| `safehaven_facility_geojson` | `c303f6792a5b911ff7299f7bcaeda6d318fd9ff677b9783caac80ec51a4e8c22` |
| `safehaven_facility_report` | `be62d1b16fd4675a088b24c3c3c60288668a56c8b50e945b35d2a3f48db4c6d8` |
| `safehaven_facility_source` | `fcfb604758201cb050ca72e2090b982bcca1c6044b7bdb2a9eab44335122c26e` |

## D. Actual accessibility and routing

Existing baseline simulation: `sim_0133cb3a45abb44392656faae9b3e14f`. Explicit engineering origin: `107669506`. Actual public facility: **Soljan lastentalo**, `facility_06d6d0c8ef6681716e29a507`, original source ID **605474**, published type **Gymnastics hall**. This is an authority-facing public-facility assessment, not confirmed civilian shelter guidance.

- Outbound baseline distance: **1289.649499556 m**.
- Outbound scenario distance: **1289.649499556 m**.
- Outbound difference: **0.000000000 m**.
- Inbound baseline/scenario distance: **1298.497677182 m**; identical in this no-disruption baseline, but different from outbound because directed roads matter.
- Association distance: **67.259461839 m**; physical entrance/access unverified.
- Routing mode: `existing_road_network_permissions_unverified`. No verified pedestrian/vehicle permissions, travel times or safe passage are asserted.

All distances sum actual selected keyed edges via the existing routing module; graph immutability is validated. The original 42 potential boundary nodes and limited-extract uncertainty accompany responses. No unavailable route was manufactured in this real baseline; unmatched facilities remain explicitly network-association unavailable. Unreachable routes, one-way/parallel-edge selection and hypothetical route loss are exercised in isolated tests. There is no approved disruptive real-data scenario.

Emergency-destination purpose is rejected with HTTP 409 for this dataset because current official designation/open/readiness evidence is absent. No capacity or available space is invented.

## E. Galileo and OSNMA

Actual supplied receiver evidence: **none**. Supported receiver parsers: **none**. Galileo participation **unknown**; OSNMA status **unavailable**; independent backend cryptographic verification **false**; method/timestamp **null**. No telemetry, satellite count/IDs, signal strength, accuracy or authentication result is fabricated. Browser coordinates are not Galileo evidence. A schema/status endpoint is not signal processing. See [official EUSPA OSNMA reference](https://www.euspa.europa.eu/galileo-osnma) and [the implementation boundary](GALILEO_INTEGRATION.md).

Genuine receiver logs, documented device/firmware format and separately approved verification/hardware work are still required. OSNMA navigation-message authentication is not complete position authentication or jamming immunity.

## F. Actual local warning preview

Preview ID: `preview_9e8d68f38a79b215b268125670504e09`. Source plan `plan_9dcafd40bd16d2b7e01c8db62db164b1` and simulation `sim_0133cb3a45abb44392656faae9b3e14f` match. Format: `CAP_style_JSON_subset_not_CAP_validated`. Actual historical observation context: `2025-12-27T22:00:00Z`.

```json
{
  "preview_id": "preview_9e8d68f38a79b215b268125670504e09",
  "status": "Exercise",
  "scope": "Private",
  "preview_only": true,
  "transmitted": false,
  "received_from_satellite": false,
  "official_public_warning": false,
  "sender": "local_exercise_preview_no_official_authority",
  "severity": "Unknown",
  "urgency": "Unknown",
  "certainty": "Unknown",
  "area": null,
  "official_approval_verified": false,
  "review_status": "draft",
  "headline": "EXERCISE PREVIEW ONLY — NOT TRANSMITTED",
  "description": "EXERCISE PREVIEW ONLY. The scenario represents 3,035.06 estimated people in 355 included population cells. Under its assumptions, newly lost structural directed connectivity represents an estimated 0.00 people; 35 cells representing an estimated 122.61 people remain unassociated with road nodes. These are model estimates, not observed isolated residents or verified emergency-service access. This is not an official warning, evacuation instruction or statement of facility availability."
}
```

No real alert was transmitted or received from a satellite. No transport/SMS/email/notification client exists. No actual EWSS delivery or CAP validation/compatibility certification is claimed. Existing demonstration exercise review is not official warning approval.

## G. Executed API handover

All eight documented endpoints returned HTTP 200 for their valid real-data request: status, facility list/detail, GeoJSON layer, accessibility comparison, route comparison, Galileo capability and exercise preview. Typed request/response schemas appear in OpenAPI. Exact full requests/responses are saved in `data/results/safehaven/api_examples.json`.

Actual route request:

```json
{
  "simulation_id": "sim_0133cb3a45abb44392656faae9b3e14f",
  "origin_node_id": "107669506",
  "facility_id": "facility_06d6d0c8ef6681716e29a507",
  "direction": "outbound",
  "routing_mode": "existing_road_network_permissions_unverified",
  "purpose": "authority_assessment"
}
```

Frontend displays public source point geometry/type, separate emergency designation/current availability, accepted/unmatched association, conditional directed comparison, actual route geometry, Galileo/OSNMA gaps and preview-only warning flags. No fictional shelter markers or frontend code are added. Unsupported walking mode/coordinates return 422, unknown IDs 404, missing/stale data 503, unverified emergency destination or incompatible engine 409. Unreachable/unassociated route outcomes return explicit HTTP-200 model results rather than real-world impossibility claims.

## H. Validation and privacy

**323 tests pass**, including all 298 existing tests and 25 new tests. All **44 registered local files** verify: 37 original plus seven new source/derived records. Every pre-existing registry record and file remains unchanged. Atomic deterministic facility processing preserves output/manifest bytes and timestamps on unchanged reruns; source bytes and source IDs are preserved. New tests cover evidence/schema/date/capacity/coordinates, duplicate IDs, association thresholds/unmatched coverage, direction/parallel edges/baseline copies, hypothetical loss, unknown Galileo/OSNMA, strict preview flags, missing artifacts/API errors, integrity, offline routes/previews and real approved integration.

Actual route/preview execution succeeded with outbound socket connections blocked. No citizen coordinate input, persistent citizen route history, location telemetry, inference call, API key or medical vulnerability inference is introduced. Public acquisition used only the approved fixed development centre. Local processing is not a GDPR compliance determination. The real public-facility engineering map was visually inspected; it includes real source points, roads, study boundary, associated/unmatched labels and an explicit no-verified-emergency-destinations title.

## I. Separate readiness and remaining blockers

| Capability | Actual readiness |
|---|---|
| `actual_ewss_delivery_available` | **false** |
| `facility_associations_ready` | **true** |
| `facility_data_available` | **true** |
| `facility_schema_ready` | **true** |
| `galileo_receiver_evidence_available` | **false** |
| `osnma_verification_available` | **false** |
| `phase10_fully_ready` | **false** |
| `routing_ready` | **true** |
| `scenario_accessibility_ready` | **true** |
| `verified_emergency_destinations_available` | **false** |
| `warning_exercise_preview_ready` | **true** |

Facility data/associations and conditional authority-facing route assessment are operational. There are **zero verified emergency destinations**. Genuine Galileo evidence, independent OSNMA verification and actual EWSS delivery remain absent, so **overall Phase 10 readiness is false**, intentionally. No successful hardware/satellite integration is claimed.

Minimum Phase 11 prerequisites still needing explicit scope/approval: current official designation/open/readiness evidence for any civilian emergency destination; genuine receiver/device documentation for Galileo/OSNMA work; separately authorised operational warning infrastructure/authority if delivery is desired. No approved disruptive real-data scenario exists; no harm-maximising selection or historical closure is invented. Stop after Phase 10; no automatic Phase 11, commits, merges or pushes.

## Outputs

```text
data/raw/facilities/lipas/pirkkala_1500m_page_1.json
data/raw/facilities/lipas/pirkkala_1500m_page_1.source.json
data/processed/facilities/sources/<source_generation>/facilities.json
data/processed/facilities/sources/<source_generation>/selection.json
data/processed/facilities/hannes_2025/279a6d479f28c7845bd72c66/
  facilities.json
  associations.json
  facilities.geojson
  report.json
data/results/safehaven/
  public_facility_associations.png
  api_examples.json
  verification.json
  alerts/preview_9e8d68f38a79b215b268125670504e09/
    preview.json
    artifacts.json
docs/SAFEHAVEN_MODEL.md
docs/GALILEO_INTEGRATION.md
docs/PHASE10_REPORT.md
```

Exact source-generation path and output checksums are dynamically recorded in the registry/source provenance and verification JSON. Earlier uncommitted Phase 9 files and generated artifacts remain preserved.
