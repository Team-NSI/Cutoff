# Local deterministic preparedness operator

Phase 9 is a Python rule engine over existing checksum-verified simulation and population-impact evidence. It uses **no generative AI, external API, local LLM, inference framework, API credential or model download**. All numerical calculations remain in Python. Execution mode is `local_deterministic_rules`; model and rule-set versions are `1.0.0`.

The operator is advisory. It creates draft exercise-review recommendations, never authorised operational commands, public warnings, resource deployments or evacuation orders. Real emergency decisions require authorised human professionals. No attack planning, road-selection strategy or disruption optimisation is implemented.

## Readiness and source compatibility

The mandatory starting suite passed **263 tests** before implementation. All **37 registered local-file SHA-256 checksums** verify. The saved Phase 8 baseline impact and Phase 7 simulation are readable, with conserved population, component/accessibility results and stable cell/component evidence references. Existing modules and APIs remain unchanged.

`preparedness_evidence.aggregate_evidence` reuses `read_impact`, `read_simulation`, `verify_recorded_sources`, `saved_layers`, the safe dataset resolver and streaming checksum functions. It verifies saved impact/simulation result and artifact-manifest checksums, matching scenario/simulation/impact identities, recorded population source bytes and underlying source records. Current-compatible impact code is required. Every Phase 8 cell evidence ID/category/population is checked against summary counts and totals, including exclusive loss categories; missing essential evidence blocks generation rather than inventing replacements.

Optional missing evidence produces explicit unavailable records/data gaps. An absent requested route is not zero distance. A pending facility source is not a verified emergency facility. Presence of a validated published facility inventory alone would still not establish operational availability or readiness; this phase does not invent a facility parser, facility capacities or current status.

## Aggregate evidence package

Evidence records preserve stable IDs, categories, source/artifact references, scenario/simulation/impact identities, structured values/units, geographic links, actual observation/reference metadata, checksums/provenance, assumptions, limitations and availability (`available`, `partial`, `unavailable`). A package and each finding are content-fingerprinted. Numerical dictionaries reject nonfinite JSON values and incompatible categories/identities.

The package explicitly separates:

| Evidence kind | Meaning |
|---|---|
| `observed_measurement` | Actual selected FMI station gust/speed/ordinary direction/temperature, missing parameters and station-distance limitations; historical observation, not forecast. Gust direction stays unknown. |
| `published_source` | Recorded environmental source reference years, coverage/missingness and methodological limitations. |
| `computed_exposure` | Stored relative wind–vegetation scores/classes, physical references, tree statistics, optional height availability, buffer/reference/model configuration and fixed class boundaries. |
| `hypothetical_assumptions` | Explicit saved road-availability assumptions and baseline/scenario counts; never inferred from exposure. |
| `calculated_consequence` | Population categories/conservation/components/directional findings, boundary diagnostics and route comparison when requested. |
| `unknown_information` | Missing route comparison, absent/unverified emergency readiness and any unavailable optional evidence. |

The package contains aggregate quantities and references rather than duplicating the dataset registry, full population polygons, raw weather series or all per-cell records. Geographic links reuse existing impact/simulation layer APIs. Upper-class physical references are lexically identified for traceability, not ranked for harm or disruption. No new geographic layer is created.

## Rules, order and priorities

Rules evaluate once in stable alphabetical order. Presentation sorts by priority (`high`, `medium`, `informational`) and then rule ID. Each rule has a stable identifier/version, prerequisites, documented trigger, category, controlled description/rationale templates, limitations and mandatory human verification. At most one recommendation per rule is allowed. Missing prerequisites generate a rule-level data gap; optional partial/unavailable findings also remain visible in the plan.

| Rule | Trigger | Review priority | Controlled advisory intent |
|---|---|---|---|
| A | Zero newly lost modelled population accessibility | Informational | Continue monitoring/preparedness review; no additional calculated loss does not establish real-world safety. Use structural-connectivity terminology when no anchors exist. |
| B | Positive newly lost modelled accessibility, with simulation evidence | High | Verify accessibility, assess possible civilian support needs and review alternatives. State actual model estimate and hypothetical consequence; do not infer stranded residents. |
| C | At least one unassociated population cell, even if its estimate is zero | Medium | Review measured association assumptions/coverage and verify local access. Do not call unassociated cells isolated or vulnerable. |
| D | Potential boundary nodes, boundary-uncertain population or affected components | Medium | Verify possible external routes and consider a larger contextual graph before drawing isolation conclusions. |
| E | Different inbound/outbound availability or reachable-node counts | Medium | Verify both travel directions and one-way restrictions; outbound does not establish inbound assistance. |
| F | Requested baseline route lost; or both routes exist with changed metric distance | High for route loss; Medium for distance change | Review the requested route and existing alternatives, using actual stored distances only. No travel times or guaranteed safety. |
| G | Positive count of fixed-reference relative upper exposure segments | Informational | Consider environmental review/observations; upper class is not closure, failure probability or emergency severity. |
| H | Verified current emergency facility readiness is absent/incomplete | Medium | Obtain current information from responsible civil authorities. No invented names, capacities or opening status. |
| I | Environmental limitations present | Informational | Retain missing weather/height, mixed-year and station-representativeness limitations; seek verified supplements. |
| J | GHSL estimates used | Informational | Population methodology advisory: estimates, analytical proximity and no demographic/medical inference. |

These priorities order **exercise review**, not official rescue priorities, medical triage, calibrated emergency severity or failure probability. The baseline does not trigger unsupported urgent evacuation or deployment advice. Counts/totals are read dynamically, never hardcoded to current Pirkkala values. Fractional estimates retain full precision in structured JSON and display with documented two-decimal formatting in prose; integer counts display as counts.

## Controlled text and validation

`preparedness_rules` uses only maintained text templates. User descriptions/road-assumption reasons remain structured assumptions, not instructions or templates to execute. No prompt engineering or free-form model generation is involved. Recommendation and situation-summary numeric claims are populated from validated structured evidence. Resource quantities, health attributes and unsupported facility claims have no generation rule.

Before saving **and returning** a plan, validation recomputes the entire expected plan from the evidence and versioned identity and compares it exactly. This rejects changed prose/numbers, invented facility/resource claims, unknown evidence IDs, priority mutations, omitted limitations or non-draft generation. It also validates conservation, exclusive category consistency, evidence fingerprints, scenario identities and reference resolution. Successful validation is saved separately. File checksums are verified before retrieval.

## Plan schema and frontend use

Creation accepts only:

```json
{
  "impact_id": "<existing impact ID>",
  "model_version": "1.0.0",
  "rule_set_version": "1.0.0"
}
```

No arbitrary population metrics, API keys, reviewer names or other unsupported fields are accepted. `PlanRequest`, `PreparednessPlan`, `EvidencePackage`, `Recommendation`, `DataGap`, `ReviewRequest`, `ReviewState` and `PlanResponse` appear in OpenAPI.

`PlanResponse` contains two independent objects:

- `plan`: immutable generated draft; plan/scenario/simulation/impact/package IDs, versions/mode, situation summary and metrics, prioritised recommendations, data gaps, limitations and deterministic generation metadata.
- `review`: current separate review state and revision/history; absence of a review record means draft revision zero.

Recommendation cards contain stable recommendation/rule IDs, category, review priority, title, description, rationale, evidence IDs, explicit assumptions, limitations, mandatory human verification and a generic responsible-authority type. No specific organisation/partnership/commitment is invented. Display limitations and the local-processing indicator alongside cards. Resolve evidence IDs through the evidence endpoint; reuse its existing geographic links instead of creating or duplicating map layers.

## API contract

| Endpoint | Behavior |
|---|---|
| `GET /api/v1/preparedness/status` | Supported versions/mode, no inference/credential requirement, compatible impacts, evidence prerequisites and readiness limitations. |
| `POST /api/v1/preparedness/plans` | Generate/reuse a locally validated draft for an existing impact; HTTP 200 for new and reused content. |
| `GET /api/v1/preparedness/plans/{plan_id}` | Checksum-verified immutable plan with current separate review state. |
| `GET /api/v1/preparedness/plans/{plan_id}/evidence` | Aggregate, typed, fingerprint-verified evidence package. |
| `POST /api/v1/preparedness/plans/{plan_id}/review` | Explicit demonstration review action with optimistic revision and exercise-only acknowledgement. |

Unknown well-formed impact/simulation/plan IDs return 404; malformed IDs/requests or unsupported configuration/fields return 422; invalid review transitions/stale revisions or incompatible saved model code return 409; missing/corrupt/inconsistent essential artifacts return 503. Responses expose relative code/source references and hashes but no absolute filesystem paths, API credentials or raw runtime configuration. Existing routes retain their contracts. No upstream acquisition, simulation or population/exposure analysis is rerun by preparedness endpoints.

Preparedness readiness becomes true only when a compatible checksum-verified impact is available and a locally generated real-artifact plan has passed validation. It means readiness of this advisory feature, not preparedness of a municipality or operational validation.

## Human review semantics

Generated content always has immutable `human_review_status="draft"`. The effective state is `response.review.status`; display that state and retain the draft provenance. Re-generating identical content does not reset or auto-approve review.

Allowed transitions:

```text
draft -> reviewed | rejected
reviewed -> approved_for_exercise | rejected
approved_for_exercise -> reviewed | rejected
rejected -> reviewed
```

Example actions, only when explicitly initiated:

```json
{"status":"reviewed","expected_revision":0}
```

```json
{"status":"approved_for_exercise","expected_revision":1,"acknowledge_exercise_only":true}
```

Approval never authorises resource deployment, actual evacuation, public warnings or emergency commands. Direct draft-to-approval, missing acknowledgement, stale revision and unsupported transitions return 409. Review events store revision, UTC timestamp, state transition, acknowledgement and a checksum chain. No reviewer name or unnecessary free-text personal information is collected. A local file lock serializes review updates; atomic JSON preserves complete state. The chain detects inconsistent edits but is **not a cryptographic signature or production identity control**.

Authentication/authorization is absent. These review actions are hackathon demonstration functionality, not secure production approval. Restrict exposure appropriately; future operational use requires a separate authenticated workflow/security assessment. This phase does not introduce user management.

## Persistence and reproducibility

```sh
# Dynamically choose an existing compatible baseline impact; no new disruption is selected.
conda run -n cutoff python -m scripts.build_preparedness_plan
# Or explicitly select an existing impact.
conda run -n cutoff python -m scripts.build_preparedness_plan --impact-id <existing-impact-id>
conda run -n cutoff python -m pytest backend/tests -v
```

Versioned outputs live under `data/results/preparedness/<plan_id>/`:

```text
plan.json
evidence.json
validation.json
rules.json
artifacts.json
review.json      # only after an explicit review action; mutable, separate
.review.lock     # local writer lock only after review
```

The plan fingerprint includes normalized supported request, model/rule-set versions, relevant code hashes and evidence package identity. Evidence fingerprints include saved impact/simulation hashes, recorded source identities and actual aggregate values/limitations. There is no random ID or creation timestamp in substantive generated content. Timestamps belong to explicitly initiated mutable review events only.

Complete generation directories publish atomically after schema/template/source validation. Repeated identical requests reuse the same immutable plan and file bytes/timestamps. Failed builds publish no partial plan. Source evidence is verified again before publication. Plans follow existing per-result checksum manifests rather than registering hypothetical advice as real observed datasets. No database/task queue/cloud service is introduced. Saved plans using incompatible current rule code return 409 rather than silently revalidating with changed rules.

## Privacy and offline properties

Generation is entirely local over already available files. There is no inference client/import, external request, key lookup, model download, analytics or additional telemetry. Tests disable outbound socket connections and remove inference credential environment variables during actual real-data generation and deterministic reruns. Aggregate results and existing geographic references are retained; no personal attributes, individual health, demographics or resource needs are inferred. Existing general API request logs remain unchanged; no new tracking is added.

These are verified implementation properties, **not a GDPR compliance determination**. Aggregation/geography is not guaranteed anonymous, and infrastructure information is not necessarily suitable for unrestricted publication. Production use with sensitive/personal data requires an appropriate privacy/security assessment and authorised professional oversight.

## Limits and next phase

The real-data baseline alone is exercised; no approved saved disruptive real-data case is available. Disruptive recommendation behavior is tested with isolated synthetic rule fixtures, never application datasets or alleged historical closures. No urgent outcome is manufactured.

Missing facility readiness, no requested route, missing snow/unknown gust direction, incomplete optional height, mixed reference years, contextual station weather, modelled population/proximity and limited external roads remain explicit. Recommendations are reproducible advisory review prompts with human verification, not forecasts, calibrated probabilities or commands. Phase 9 stops here; Phase 10 requires separate scope and approval. Numerical evidence/API handover prerequisites are implemented, but production authentication, facility verification, field validation and real emergency authorisation are not supplied by this phase.
