import { test } from 'node:test';
import assert from 'node:assert/strict';
import { updateResponse, type ResponseState } from '../src/rehearsal/response.ts';
import { parsePlanReview, planReviewRequest, parseWarningPreview } from '../src/api/responseContracts.ts';

const at = '2026-01-01T00:00:00Z', id = 'isolated-exercise-road', known = new Set([id]);
test('response completion needs acknowledgement, a role and a documented exercise decision', () => {
  let state: ResponseState = { entries: {}, events: [] };
  assert.equal(updateResponse(state, known, { id: 'other-run', type: 'acknowledge', at }), state);
  assert.equal(updateResponse(state, known, { id, type: 'status', status: 'complete', at }), state);
  state = updateResponse(state, known, { id, type: 'acknowledge', at });
  state = updateResponse(state, known, { id, type: 'assign', role: 'Road authority liaison', at });
  assert.equal(updateResponse(state, known, { id, type: 'status', status: 'complete', at }), state);
  state = updateResponse(state, known, { id, type: 'note', note: 'Exercise assessment recorded; verification remains pending.', at });
  state = updateResponse(state, known, { id, type: 'status', status: 'complete', at });
  assert.equal(state.entries[id].status, 'complete');
  assert.equal(state.events.length, 3);
  assert.equal(Object.hasOwn(state.entries[id], 'assetRestored'), false, 'task completion never changes asset availability');
  const reopened = updateResponse(state, known, { id, type: 'note', note: 'A revised exercise decision needs another completion review.', at });
  assert.equal(reopened.entries[id].status, 'in_progress');
  assert.match(reopened.events.at(-1)!.message, /reopened/);
  state = updateResponse(state, known, { id, type: 'assign', role: 'Unassigned', at });
  assert.equal(state.entries[id].status, 'planned');
});
const plan = `plan_${'a'.repeat(32)}`, simulation = `sim_${'b'.repeat(32)}`;
const review = () => ({ plan_id: plan, status: 'draft', revision: 0, events: [], operational_authorisation: false, authentication: 'absent_demo_only' });
test('backend review binds identity, revision and exercise-only approval to the actual server contract', () => {
  const draft = parsePlanReview(review(), plan);
  assert.deepEqual(planReviewRequest(draft, 'reviewed', false), { status: 'reviewed', expected_revision: 0, acknowledge_exercise_only: false });
  assert.throws(() => planReviewRequest(draft, 'approved_for_exercise', true));
  const reviewed = parsePlanReview({ ...review(), status: 'reviewed', revision: 1, events: [{}] }, plan);
  assert.throws(() => planReviewRequest(reviewed, 'approved_for_exercise', false));
  assert.equal(planReviewRequest(reviewed, 'approved_for_exercise', true).expected_revision, 1);
  for (const invalid of [{ ...review(), operational_authorisation: true }, { ...review(), revision: 1 }, { ...review(), status: 'deployed' }, { ...review(), plan_id: 'other-plan' }]) assert.throws(() => parsePlanReview(invalid, plan));
});
test('warning previews cannot claim transmission or belong to another rehearsal', () => {
  const value = { simulation_id: simulation, plan_id: plan, preview_id: 'isolated-preview', description: 'Isolated exercise notice', evidence_ids: ['isolated-evidence'], review_status: 'approved_for_exercise', status: 'Exercise', preview_only: true, transmitted: false, received_from_satellite: false, official_public_warning: false, official_approval_verified: false };
  assert.equal(parseWarningPreview(value, simulation, plan).transmitted, false);
  for (const invalid of [{ ...value, transmitted: true }, { ...value, official_public_warning: true }, { ...value, official_approval_verified: true }, { ...value, simulation_id: 'other-simulation' }]) assert.throws(() => parseWarningPreview(invalid, simulation, plan));
});
