# Rehearsal → Vulnerable areas → Crisis response

The existing panels, municipality navigation, Earth viewer and backend implementation are preserved. Road barriers and interrupted power assets carry an X; exercise response tasks never change the source asset’s operating state or restore its map availability.

## Test cities

In the municipality selector, choose **Helsinki test**, **Espoo test** or **Rovaniemi test** and select **Crisis response**. These labelled rehearsals are available in development and deployed builds. This advances the existing sequence to Disruption, revealing the explicitly selected road restrictions and power interruption. Rehearsal and Vulnerable areas remain available in the same panel.

The response desk supports incident acknowledgement, role assignment, action progress, decision notes, a public-information draft and a downloadable JSON review report. A completed exercise task requires acknowledgement, an assigned role and a decision note of at least ten characters. Editing a completed decision reopens its action. Role assignment is an exercise choice, not a verified assignment to a real organisation or staff member.

The log records actual UI actions and their current timestamps, not historical incident times. These records remain in memory until the municipality, selected disruptions or rehearsal run changes. Map focus, closing the panel and switching tabs retain the current response. Reset/replay begins a new response session. Downloads include the source incident IDs, optional backend simulation/plan IDs, decisions, event log and an explicit `transmitted: false` field. No notification delivery, email, SMS, public warning broadcast or satellite transmission is implemented.

The deployed rehearsals load their real OSM source geometry on demand and keep simulated restrictions separate from backend results. Decorative exposure scores and the standalone inspection page remain development-only. No routing, service-area, electricity-topology or affected-population result is invented for those cities.

## Existing backend connection

For an available real study, run the existing backend rehearsal and select Crisis response. Its simulation ID scopes the response desk. The current APIs provide modelled consequences, evidence-grounded draft recommendations, saved human review and a local warning preview:

| Operation | Existing endpoint |
| --- | --- |
| Rehearsal calculation | `POST /api/v1/simulations` |
| Scenario roads | `GET /api/v1/simulations/{simulation_id}/layers` |
| Modelled accessibility/population | `POST /api/v1/impact` |
| Response draft | `POST /api/v1/preparedness/plans` |
| Current saved plan/review | `GET /api/v1/preparedness/plans/{plan_id}` |
| Human review | `POST /api/v1/preparedness/plans/{plan_id}/review` |
| Local warning preview | `POST /api/v1/safehaven/alerts/preview` |

Review requests use the exact server revision and allowed state transition. Exercise approval requires an explicit acknowledgement. Conflicts and uncertain writes require loading the latest review; POSTs are never retried automatically. Warning responses are rejected if they claim transmission, official approval, satellite receipt, or another plan/simulation identity. The backend review remains demonstration-only and grants no operational authority.

Existing conditional facility routing remains in the response view. Public facility listings, road-network models and exercise approvals do not establish that a route or shelter is safe for public use. The UI asks the responsible roles to verify evidence rather than generating unvalidated public diversion or evacuation instructions.

Role assignments and per-incident action records have no corresponding backend endpoint and are honestly kept session-local. Only existing plan review and preview APIs persist their own records. A future shared incident/task service can consume the exported response shape after a separately reviewed backend contract is added; this change creates no new backend, configuration or dataset requirements.

## Verification

Automated checks cover response prerequisites, invalid/cross-run IDs, review identity/revision and approval rules, untransmitted warning contracts, current transport semantics and the exported OpenAPI operations. Browser checks cover the Rovaniemi incident flow, retained assignments/notes/drafts across tabs and map focus, and independent out-of-service markers. Hosted read-only readiness checks and full write-workflow acceptance are separate from contract and UI checks.
