# Galileo and warning integration: evidence boundary

## Phase 14 update

FINPOS broadcast navigation geometry is now implemented separately at `/api/v1/galileo/*`; see [GALILEO_OBSERVATIONS.md](GALILEO_OBSERVATIONS.md). Navigation metadata, modelled visibility and dimensionless DOP do not establish receiver participation, accuracy or OSNMA. The earlier receiver-status contract below remains unchanged and truthful. Full-orbit independent validation is not established. No EWSS delivery exists.

Phase 10 implements honest capability reporting and a local warning exercise preview. It does **not** implement Galileo signal processing, a receiver parser, OSNMA cryptographic verification or EWSS satellite delivery.

No genuine receiver log/device telemetry or supported documented receiver format is present in the local application data. `GET /api/v1/safehaven/galileo/status` therefore reports:

| Capability | Actual status |
|---|---|
| Supported receiver inputs | None; parser awaits genuine documented format |
| Receiver evidence available | false |
| Position source | unknown; no submitted position is interpreted as receiver evidence |
| Galileo participation | unknown |
| OSNMA authentication evidence | unavailable |
| Backend cryptographic verification | false |
| Authentication method / observation timestamp | null / null |
| Actual EWSS delivery | false |

The strict response schema cannot be populated with a fabricated authenticated/receiver-present status. There is no public endpoint accepting arbitrary asserted Galileo success or generating fake telemetry. No satellite IDs/counts, signal strength, accuracy or measurement timestamps are invented. Browser geolocation/latitude-longitude alone does not prove Galileo use. If genuine receiver data is later supplied, inspect the device protocol before implementing a parser; do not treat a receiver-reported authentication flag as independently verified backend cryptography.

Galileo is a positioning system, not a road-routing algorithm. [EUSPA's OSNMA reference](https://www.euspa.europa.eu/galileo-osnma) explains authentication of Galileo navigation-message data and the need for protocol-compatible receivers and trusted cryptographic material. That is distinct from authenticating the complete computed position; the application makes no jamming-immunity claim. A production verification stack/hardware integration is outside this phase.

[EUSPA's EWSS reference](https://www.euspa.europa.eu/galileo-ewss) describes a satellite warning capability. The local JSON preview here has no connection to that delivery system. Format generation is not delivery, receipt or service certification.

The preview uses a documented CAP-style subset with `status="Exercise"`, `scope="Private"`, explicit preview-only/not-transmitted/not-satellite-received/not-official flags, Unknown severity/urgency/certainty, no affected-area geometry and no invented official sender/approval. It reuses matching scenario/plan evidence and the actual historical observation timestamp. It does not issue evacuation orders or notifications. No full CAP validation or EWSS message compatibility is claimed.

Future evidence states must remain distinct: unknown position source, generic GNSS report, receiver-reported Galileo participation, receiver-reported navigation authentication, independently verified authentication (only if actually implemented), unavailable authentication and genuine reported failure. This version supports only the truthful unavailable/unknown branch because there is no receiver evidence. No green/red badge follows from coordinate validity.

Hardware/data requirements: genuine Galileo-compatible receiver logs, device/firmware/protocol documentation, source/observation provenance and, for independent OSNMA verification, separately approved implementation and trusted material. Do not install frameworks, download models or implement a full receiver/cryptographic stack without separate approval. No local/external LLM is used.

Public facility acquisition is separately approved public-data retrieval, not transfer of citizen locations. Routing and preview generation run locally. No citizen coordinate input/history is implemented. These facts do not establish GDPR compliance or secure operational authorisation. Existing demonstration-only human review is not official public-warning approval.


## Phase 10B evidence audit

The 28 November 2026 audit found no supplied genuine receiver export and made no parser/API/readiness changes. See [GNSS_EVIDENCE_HANDOVER.md](GNSS_EVIDENCE_HANDOVER.md) for the exact actual-file requirements and conditional local ingestion design, [SAFEHAVEN_SOURCE_REVIEW.md](SAFEHAVEN_SOURCE_REVIEW.md) for official EWSS test-access findings, and [PHASE10B_REPORT.md](PHASE10B_REPORT.md) for current verification. Receiver-reported fix usage and navigation authentication remain unknown/unavailable; independent verification is absent.
