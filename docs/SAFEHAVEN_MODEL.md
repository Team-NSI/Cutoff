# SafeHaven public-facility evidence and conditional accessibility

Phase 10 extends the existing backend on `backend`, preserving uncommitted Phase 9 work and earlier APIs/artifacts. The mandatory starting suite passed **298 tests** and all **37 registered local files** verified. There was no acquired facility dataset or supplied compatible receiver evidence initially.

## Approved public source and provenance

The user explicitly approved a bounded LIPAS public-facility query, within 1.5 km of the existing Pirkkala centre (23.645 longitude, 61.465 latitude), at most 2 MB. Public metadata inspection preceded approval. Provider: University of Jyväskylä / LIPAS. Source: `https://api.lipas.fi/v1/sports-places`, public GET, no authentication. [Provider API documentation](https://api.lipas.fi/v1/swagger-ui/index.html) and [University of Jyväskylä open-data terms](https://www.jyu.fi/fi/liikunta/yhteistyo/lipas-liikunnan-paikkatietojarjestelma/avoimet-rajapinnat-ja-ladattavat-lipas-aineistot) specify CC BY 4.0. Attribution: “LIPAS / University of Jyväskylä, CC BY 4.0.”

Exact approved request:

```text
https://api.lipas.fi/v1/sports-places?closeToLon=23.645&closeToLat=61.465&closeToDistanceKm=1.5&fields=name,type.name,type.typeCode,lastModified,owner,location.coordinates.wgs84&lang=en&pageSize=100&page=1
```

The provider did not advertise response size in documentation. Actual download was **21,560 bytes**, **82 records**, HTTP 200, one complete page. Raw SHA-256: `cbe0e6c313a8a2f85ec917d92bc15998aef9b7eeef55851da097238b33c8e460`. Raw response and retrieval URL/time/checksum sidecar remain immutable under `data/raw/facilities/lipas/`. No private residential or restricted shelter inventory was requested. Public-listing acquisition never sends citizen coordinates or operational scenario information: only the already-public fixed development centre was queried.

Selected fields are public name, published type/code, last modification string, owner and published WGS84 location. They do **not** establish emergency designation, current opening, readiness, capacity or space. LIPAS V1 is maintained for compatibility and documented; no nationwide archive was downloaded. The source's date strings lack an offset, so they remain verbatim supporting provenance and are not assigned an invented timezone/reference instant.

The normalizer selects records explicitly labelled `owner="Municipality"` and published type `Gym`, `Gymnastics hall` or `Competition ice arena`: **10 public indoor records**. It excludes 72 outdoor/route/other-ownership records from this assessment, with reasons in an immutable selection log. Simple coordinates for route records can represent start points, so such records are not silently converted into building destinations. One company-owned listing is not selected. Different IDs at the same location remain separate; no coordinate-based deduplication is performed.

The supplied Pirkkala municipal ArcGIS metadata was inspected read-only. Its copyright/license text was blank and layer metadata access was inconsistent, so it was not used as an acquired source. No emergency status was assumed from that service either.

## Facility semantics and evidence

`Facility` preserves stable source-derived ID, original source ID, public name/type, real coordinates, source dataset/URL/reference information, license/attribution, existence evidence, explicit optional designation/availability/readiness/capacity evidence, supporting records and limitations. IDs hash the source dataset ID plus original source ID; unrelated colocated records cannot merge.

Keep these separate:

1. A real public facility exists in the source.
2. Its published category is known.
3. Official emergency designation may be unknown.
4. Current opening/availability may be unknown.
5. Readiness and current capacity/space may be unknown.
6. Modelled directed road accessibility may be available independently.

Known facts require supporting evidence; official emergency designation requires an official public authority source. Known current availability/readiness also require observation/check timestamps and an explicit validity window. Evidence expires; expired/future status is not presented as current. Capacity is never estimated from area or facility type. The current application has **zero verified emergency destinations** and all ten facilities retain unknown designation, opening, readiness and capacity.

A `verified_emergency_destination` classification requires official designation plus current evidence of open availability and ready status. It is still conditional evidence, not a guarantee of entrance, actual readiness, capacity/space or safe passage. A verified school, gym or arena is otherwise a `verified_public_facility`, never automatically a shelter/warming point. Public existence information is available even when operational availability is unknown.

## Metric associations and network mode

Use the registered metric baseline graph and existing nearest-node helper, with EPSG:3067 calculations. The default **250 m** maximum association distance is an engineering assumption, not a validated access standard. Also require the facility to lie within the actual existing road-geometry envelope; do not silently expand road coverage. A 1 micrometre numerical envelope tolerance accommodates CRS round-trip noise only. Original facilities outside coverage or threshold remain in output with nearest candidate/distance and unavailable accepted association.

Actual result: **8 associated / 2 unassociated**, with all ten published coordinates preserved. Association records retain facility/node IDs, measured distance, threshold/method, geometry-envelope status, candidate boundary membership, external uncertainty and `physical_access_verified=false`. No connecting access paths are generated. Entrance, public admission, vehicle access and pedestrian access remain unverified.

The acquired road command's future download mode is `drive`, but the actual imported historical experiment does not preserve its original network filter. Do not assert a verified vehicle network or walking network. The API mode is explicitly **`existing_road_network_permissions_unverified`**. It supports directed keyed road-distance comparisons only. `walking` or other modes are rejected; no second routing graph is acquired.

## Baseline/scenario routing and destination safeguards

Requests use an existing saved simulation ID, explicit analytical origin road-node ID, verified public facility ID, `outbound`/`inbound` direction, supported routing mode and purpose. No citizen coordinate input is accepted in this version. Unsupported coordinates are rejected rather than stored or passed to an external service.

The service verifies recorded source checksums, current-compatible simulation code and facility/network generation agreement. It reuses existing graph loading, independent hypothetical-change application and `compare_routes`. Outbound means analytical origin → associated facility node; inbound reverses that direction. Returned distances/edge identities/geometries are the actual selected directed graph edges, including correct parallel-edge choice. Original baseline graph content remains unchanged. No speeds/travel times, pedestrian claims, route-safety guarantees or operational evacuation instructions are generated.

`purpose="authority_assessment"` permits assessment of a public facility despite unknown emergency status, which is clearly returned. `purpose="conditional_emergency_destination"` requires the current official designation/open/readiness evidence and returns 409 when absent. The present dataset cannot satisfy that emergency-destination request. Reachable public facilities are not presented as confirmed civilian emergency guidance.

Status outcomes:

- `modelled_route_available`: “Modelled route available under the specified exercise assumptions.”
- `unreachable_within_model`: no scenario directed path; real-world inaccessibility is not established.
- `network_association_unavailable`: facility lies outside coverage/threshold or no accepted node exists; the facility is retained.

The original 42 potential boundary-adjacent nodes remain heuristic, not verified external connections. Every response includes bounded-network uncertainty and saved scenario assumptions. Lack of a modelled alternative is not proof that an external route does not exist.

## Local Galileo and warning capabilities

[GALILEO_INTEGRATION.md](GALILEO_INTEGRATION.md) describes the actual capability boundary: no supplied receiver evidence, no supported device parser, Galileo participation unknown, OSNMA unavailable, no independent cryptographic verification and no live EWSS delivery. Coordinates alone cannot promote these statuses.

The warning endpoint builds a **local CAP-style JSON subset** from a matching existing validated preparedness plan and simulation. It is labelled Exercise, private preview only, not transmitted, not satellite-received, not an official public warning and not an evacuation instruction. Sender is a local exercise identifier, not an invented authority. Severity, urgency and certainty remain `Unknown`; no affected-area/community polygon is generated. The actual selected historical weather timestamp is labelled as observation context, not an invented alert transmission time. Exercise review status does not imply official public-warning authorisation.

No CAP XML/full CAP validation or EWSS message compatibility is claimed. There is no email/SMS/notification/satellite transport implementation. The preview is persisted deterministically as local JSON plus checksum manifest under `data/results/safehaven/alerts/<preview_id>/`; no external message is sent.

## API handover

| Endpoint | Behavior |
|---|---|
| `GET /api/v1/safehaven/status` | Separate facility schema/data/association/access/routing/emergency destination/Galileo/OSNMA/preview/delivery readiness; full readiness remains false while essential evidence/hardware is absent. |
| `GET /api/v1/safehaven/facilities` | Typed public-source facility catalog; unknown emergency status remains unknown. |
| `GET /api/v1/safehaven/facilities/{facility_id}` | Facility, association and time-qualified destination status. |
| `GET /api/v1/safehaven/layers` | Actual source point coordinates as EPSG:4326 GeoJSON with associations/current evidence status. |
| `POST /api/v1/safehaven/accessibility` | Explicit origin/facility baseline/scenario directional assessment. |
| `POST /api/v1/safehaven/route` | Same conservative route contract, authority assessment by default. |
| `GET /api/v1/safehaven/galileo/status` | Actual receiver/OSNMA/EWSS capability gaps; no simulated authentication. |
| `POST /api/v1/safehaven/alerts/preview` | Local matching-plan exercise preview; no transmission. |

Route request:

```json
{
 "simulation_id":"<existing simulation ID>",
 "origin_node_id":"<existing original road node ID>",
 "facility_id":"<existing facility ID>",
 "direction":"outbound",
 "routing_mode":"existing_road_network_permissions_unverified",
 "purpose":"authority_assessment"
}
```

Preview request: `{"plan_id":"<existing plan ID>","simulation_id":"<matching simulation ID>"}`. Arbitrary alert text, emergency severity, citizen coordinates or provider authentication results are not accepted.

Unknown well-formed IDs return 404; malformed IDs, unknown origins, coordinates or unsupported modes return 422; unsupported emergency-destination purpose/current evidence or incompatible simulation code return 409; missing/corrupt/stale artifacts return 503. An unassociated facility or unreachable modelled route is an explicit HTTP 200 assessment outcome. No-facility deployments return an explicitly unavailable empty catalog/layer, not fictional markers. Existing OpenAPI documents actual schemas.

## Persistence and reproduction

```sh
# Only after explicit approval for this exact bounded source/query; cached reruns verify bytes.
conda run -n cutoff python -m scripts.acquire_safehaven_facilities --approved-lipas-query
# Offline normalization/build from the approved original response.
conda run -n cutoff python -m scripts.import_lipas_facilities data/raw/facilities/lipas/pirkkala_1500m_page_1.json
conda run -n cutoff python -m pytest backend/tests -v
```

Raw response and retrieval sidecar are immutable. Normalized source/selection reports live under `data/processed/facilities/sources/<source_generation>/`. Derived facility JSON, association JSON, GeoJSON and validation/provenance report live under `data/processed/facilities/hannes_2025/<run_id>/`. New real public-source and derived artifacts are registered with SHA-256, source/acquisition metadata, license, missingness and limitations, preserving prior entries. Version identities include source/network hashes, metric threshold and code. Complete staged generations publish before atomic single-writer registration. Unchanged processing preserves manifest/artifact bytes and timestamps. Requests never download or rebuild facility data.

No citizen coordinates or user route history are persisted by route requests; only public source information, deterministic association artifacts and explicitly labelled engineering verification outputs are stored. No new location tracking/analytics, inference service, restricted/private residential facility data or medical inference is introduced. Local processing does not itself establish GDPR compliance.

## Remaining limits and Phase 11

Actual public-facility association and baseline routing can be verified with this approved data, but current emergency designation/readiness/capacity, genuine Galileo/OSNMA receiver evidence and actual satellite delivery remain unavailable. No approved disruptive real-data scenario exists; disruption behavior is tested in isolated synthetic fixtures only. Phase 10 must not be reported fully ready. Minimum follow-up requires explicit scope for current official destination evidence and genuine documented receiver data/hardware; real warning delivery and operational authorisation require separate approval/infrastructure. Stop after Phase 10.
