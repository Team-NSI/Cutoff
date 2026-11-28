# Phase 9 actual development report

Implemented on **backend**, with no commits/pushes. This report describes actual executed local results.

## A. Readiness verification

Starting suite: **263 passed**. Final suite: **298 passed**, including **35 new tests**. All **37 registered local-file SHA-256 checksums** verify. The dataset registry is byte-identical to the start of Phase 9. Saved Phase 8 cell evidence is validated against conserved category totals and matching Phase 7 source snapshots; the evidence contract is compatible. No replacement application data is generated.

## B. Implementation

Created: `backend/app/schemas/preparedness.py`; `backend/app/ai/preparedness_rules.py`; `backend/app/services/preparedness_evidence.py`; `backend/app/services/preparedness_service.py`; `backend/app/api/routes/preparedness.py`; `backend/tests/test_preparedness.py`; `scripts/build_preparedness_plan.py`; `docs/PREPAREDNESS_OPERATOR.md`; this report.

Updated: `backend/app/api/router.py`, `AGENTS.md`, `README.md` and `docs/DATA_SOURCES.md`. Earlier numerical modules, APIs and source artifacts are preserved. No frontend changes, dependencies, downloads, API key configuration, inference provider or AI model.

Reused: existing impact/simulation loaders, source verification, safe relative paths, registry SHA-256 mechanism and atomic JSON helper. Aggregate evidence is minimized; original polygons/raw rows remain in earlier artifacts. Rules A–J use controlled templates in deterministic order. Complete plan recomputation validates numerical prose, priorities, evidence IDs, limitations and draft provenance. Separate local review uses explicit transitions, optimistic revisions, an OS file lock, atomic writes and checksum-linked events. No personal reviewer identity is collected.

## C. Actual real-data results

- Scenario: `hannes_2025`
- Simulation: `sim_0133cb3a45abb44392656faae9b3e14f` (baseline, explicitly no hypothetical changes)
- Impact: `impact_99900a227a6ae80f507770c06e032dbc`
- Evidence package: `evidence_625749f68c4ca7b1c3e868f4185b94a6`
- Plan: `plan_9dcafd40bd16d2b7e01c8db62db164b1`
- Execution: `local_deterministic_rules`
- Review: **draft**, revision **0**; no real-data review/approval was performed automatically.

### Actual situation summary

The scenario represents 3,035.06 estimated people in 355 included population cells. Under its assumptions, newly lost structural directed connectivity represents an estimated 0.00 people; 35 cells representing an estimated 122.61 people remain unassociated with road nodes. These are model estimates, not observed isolated residents or verified emergency-service access.

### Actual recommendation text, priorities and evidence references

#### Rule C — medium — Review population associations

Verify local accessibility and review road coverage and association assumptions for 35 unassociated cells representing an estimated 122.61 people.

Rationale: Unassociated population is not established to be isolated, vulnerable or physically inaccessible.

Recommendation ID: `recommendation_95b1a87f06170b6900841f45d1de174e`. Evidence: `finding_22fc40a9f7626c5768a81fb1979c6a85`. Human verification: required.

#### Rule D — medium — Verify possible external connectivity

Verify possible external routes before drawing isolation conclusions; consider a larger contextual network. The model identifies 42 potential boundary-adjacent nodes.

Rationale: External connections remain unverified; missing modelled alternatives are not confirmed unavailable roads.

Recommendation ID: `recommendation_1a19adedd0a710f7dc7f192c66a38e4e`. Evidence: `finding_612b0e85806e974466ebd6a06f0f61e0`. Human verification: required.

#### Rule H — medium — Obtain verified facility readiness information

Obtain current emergency facility availability and readiness information from responsible civil authorities before making facility-dependent decisions.

Rationale: Verified emergency readiness information is unavailable or incomplete; no facility locations, names, capacities or opening statuses are inferred.

Recommendation ID: `recommendation_7aae801db627467ec648b8e68cefd54e`. Evidence: `finding_e936d92a420aea509bb1cc93f3ea5232`. Human verification: required.

#### Rule A — informational — Continue preparedness review

Continue monitoring and preparedness review. No additional structural directed connectivity loss was calculated under the current scenario assumptions.

Rationale: The evidence reports zero newly lost modelled accessibility; this does not establish real-world safety or remove the need for professional judgement.

Recommendation ID: `recommendation_e1d7d5535db455c9a11fb95f943b3223`. Evidence: `finding_22fc40a9f7626c5768a81fb1979c6a85`. Human verification: required.

#### Rule G — informational — Review relative environmental exposure

Consider reviewing environmental evidence and supplementary observations: 68 physical references are in the fixed study-network relative upper exposure class.

Rationale: This relative class is not a failure probability, predicted closure or emergency severity class; it does not select roads for disruption.

Recommendation ID: `recommendation_4f844c84023f5ba3417590a0bdf0d444`. Evidence: `finding_c946939a76531d6bbd8585fc306fcaad`. Human verification: required.

#### Rule I — informational — Retain environmental uncertainty

Retain missing-weather, forest-height, reference-year and station-representativeness limitations; seek supplementary verified information where needed.

Rationale: Contextual historical station measurements are not forecasts. Missing values are not imputed and ordinary wind direction is not gust direction.

Recommendation ID: `recommendation_bad2a4d8f0764a4e3a42465383df6f62`. Evidence: `finding_7708b5fd5adb391c675c6a5f162f4280`. Human verification: required.

#### Rule J — informational — Interpret population estimates cautiously

Treat population quantities as modelled estimates. Road proximity is an analytical association and does not establish demographic or medical vulnerability.

Rationale: The evidence uses GHSL estimates and conserved native cells, not exact current residents, households or individual support requirements.

Recommendation ID: `recommendation_9f093491c91d98f188366d18570eb997`. Evidence: `finding_22fc40a9f7626c5768a81fb1979c6a85`. Human verification: required.

### Actual evidence records consumed

355 underlying Phase 8 cell evidence records are checked and aggregated; the new package contains these nine aggregate records without duplicating population polygons or raw weather rows:

| Metric/category | Kind | Availability | Evidence ID |
|---|---|---|---|
| population | calculated_consequence | available | `finding_22fc40a9f7626c5768a81fb1979c6a85` |
| simulation | hypothetical_assumptions | available | `finding_000e70c1af95f3f8ccd5a2a870aa4cf5` |
| boundary | calculated_consequence | available | `finding_612b0e85806e974466ebd6a06f0f61e0` |
| direction | calculated_consequence | available | `finding_f0f5b63bd24f59b164f70b7d42918640` |
| route | unknown_information | unavailable | `finding_f6e51919209edbc8d7ebf9d76f63f1ae` |
| environment | computed_exposure | available | `finding_c946939a76531d6bbd8585fc306fcaad` |
| weather | observed_measurement | partial | `finding_47f705866d6f0f66912043f67724277a` |
| facilities | unknown_information | partial | `finding_e936d92a420aea509bb1cc93f3ea5232` |
| limitations | published_source | partial | `finding_7708b5fd5adb391c675c6a5f162f4280` |

### Actual data gaps

- Required evidence unavailable: route This rule was not evaluated; no replacement quantity or recommendation was invented.
- No route origin/destination was requested in the saved simulation; no route comparison is available. Obtain verified information before making decisions dependent on this evidence.
- Missing weather parameters: snow_aws. Gust direction is unmeasured; no values are imputed. Obtain verified information before making decisions dependent on this evidence.
- No verified current emergency facility readiness/availability evidence is supported by the existing artifacts. Obtain verified information before making decisions dependent on this evidence.
- Environmental evidence has missing parameters/height and mixed-year/contextual-station limitations. Obtain verified information before making decisions dependent on this evidence.

### Required scientific and advisory limitations

- Advisory exercise review only; recommendations are not authorised emergency response commands.
- Hypothetical availability changes and calculated consequences are not observed historical road damage or isolated residents.
- GHSL contains modelled population estimates, not exact current individuals or demographic/medical vulnerability. Road proximity does not verify physical access.
- Without analytical reference nodes, accessibility findings describe structural directed connectivity, not emergency-service access.
- Relative environmental exposure is not calibrated failure probability, predicted road closure or official emergency severity.
- External connectivity is unverified in this limited extract. Outbound travel does not establish inbound assistance; route geometry does not guarantee safe passage.
- Historical station measurements are contextual observations, not forecasts. Gust direction is unknown; missing measurements and forest heights remain missing.
- Facility availability/readiness is unknown without verified current evidence; no facility names, capacities or resource requirements are invented.
- Priorities order exercise review only; they are not medical triage, official rescue priorities or operational deployment authority.
- Local processing makes no claim of GDPR compliance, universal anonymity or suitability for unrestricted publication; production privacy/security assessment is still required.
- Review actions have no production authentication and are demonstration functionality, not secure operational authorisation. Real emergency decisions require authorised human professionals.

## D. Executed API handover

Actual creation request returned **HTTP 200**:

```json
{"impact_id": "impact_99900a227a6ae80f507770c06e032dbc"}
```

Actual response excerpt:

```json
{
  "plan": {
    "plan_id": "plan_9dcafd40bd16d2b7e01c8db62db164b1",
    "scenario_id": "hannes_2025",
    "simulation_id": "sim_0133cb3a45abb44392656faae9b3e14f",
    "impact_id": "impact_99900a227a6ae80f507770c06e032dbc",
    "execution_mode": "local_deterministic_rules",
    "evidence_package_id": "evidence_625749f68c4ca7b1c3e868f4185b94a6",
    "human_review_status": "draft"
  },
  "review": {
    "plan_id": "plan_9dcafd40bd16d2b7e01c8db62db164b1",
    "status": "draft",
    "revision": 0,
    "events": [],
    "operational_authorisation": false,
    "authentication": "absent_demo_only"
  }
}
```

Executed and verified HTTP 200 for:

- `GET /api/v1/preparedness/status`
- `POST /api/v1/preparedness/plans`
- `GET /api/v1/preparedness/plans/plan_9dcafd40bd16d2b7e01c8db62db164b1`
- `GET /api/v1/preparedness/plans/plan_9dcafd40bd16d2b7e01c8db62db164b1/evidence`

Also implemented `POST /api/v1/preparedness/plans/{plan_id}/review`; review/approval/rejection, stale revision, transition errors and concurrent updates are exercised in isolated tests, not silently on the real plan. Actual full requests/responses are saved in `data/results/preparedness_api_examples.json`. OpenAPI exposes the typed request/plan/evidence/recommendation/review models. Frontend should display situation metrics, cards, evidence links, limitations, local-processing mode and **effective `review.status`**, retaining immutable draft provenance in `plan.human_review_status`. No frontend code is changed.

## E. Privacy and offline verification

Actual generation and identical rerun succeeded with `socket.socket.connect` and `socket.create_connection` patched to reject connections, and inference credential variables removed. No external inference/local LLM client or key is required. No additional personal reviewer information, health/vulnerability inference, analytics or telemetry is introduced. API responses contain no project absolute paths or runtime secrets. These tests verify local generation; they do **not** establish GDPR compliance, universal anonymity, unrestricted publication safety or production authentication. The review endpoint is unauthenticated demonstration functionality.

## F. Validation

**298 tests passed** (263 preserved + 35 new). New coverage includes evidence extraction/fingerprints/identities, missing prerequisites, observed-versus-hypothetical separation, controlled numerical claims, rule A–J behavior, dynamic population/route values, priority/deduplication, unsupported claim rejection, schema/API errors, local offline generation, immutable persistence, atomic failure, checksum corruption, review transitions/acknowledgement/revision races/tampering and real baseline integration. All **37 registered local files** verify. Real plan recommendation IDs resolve to all referenced evidence; default review remains draft. Identical rerun preserved every immutable plan/evidence/validation/rule file byte and timestamp. Source hashes and registry remain unchanged.

## G. Outputs

```text
data/results/preparedness/plan_9dcafd40bd16d2b7e01c8db62db164b1/
  plan.json
  evidence.json
  validation.json
  rules.json
  artifacts.json
data/results/preparedness_api_examples.json
data/results/preparedness_verification.json
docs/PREPAREDNESS_OPERATOR.md
docs/PHASE9_REPORT.md
```

No `review.json` was created for the real plan because no explicit human review was requested. There are no new geographic layers.

## H. Limits and readiness

`preparedness_ready=true` for the local advisory feature. There is no approved disruptive real-data simulation, so disruptive recommendation behavior is tested with isolated synthetic fixtures only. No historical closure or nonzero impact is invented. Missing facility readiness, unrequested route, environmental missingness, contextual weather, modelled population/proximity and bounded-network uncertainty remain visible. No operational deployment/evacuation recommendation is generated for this baseline.

Phase 10 numerical evidence/API handover prerequisites are implemented. Phase 10 scope/approval, production authentication, verified facilities, field validation and real operational authority are not supplied or implied. Stop after Phase 9; no automatic continuation, commits or pushes.
