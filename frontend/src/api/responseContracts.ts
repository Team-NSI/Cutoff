import { isObject } from '../geospatial/visualModes.ts';
export const reviewTransitions = { draft: ['reviewed', 'rejected'], reviewed: ['approved_for_exercise', 'rejected'], approved_for_exercise: ['reviewed', 'rejected'], rejected: ['reviewed'] } as const;
export type ReviewStatus = keyof typeof reviewTransitions;
export interface PlanReview { plan_id: string; status: ReviewStatus; revision: number; events: Record<string, unknown>[]; operational_authorisation: false; authentication: 'absent_demo_only' }
export function parsePlanReview(value: unknown, planId: string): PlanReview {
  if (!isObject(value) || value.plan_id !== planId || !/^plan_[a-f0-9]{32}$/.test(planId) || typeof value.status !== 'string' || !Object.hasOwn(reviewTransitions, value.status) || !Number.isSafeInteger(value.revision) || Number(value.revision) < 0 || !Array.isArray(value.events) || value.events.length !== value.revision || !value.events.every(isObject) || value.operational_authorisation !== false || value.authentication !== 'absent_demo_only') throw Error('Review response could not be verified');
  return value as unknown as PlanReview;
}
export function planReviewRequest(review: PlanReview, status: ReviewStatus, acknowledgement: boolean) {
  if (!(reviewTransitions[review.status] as readonly string[]).includes(status) || (status === 'approved_for_exercise' && !acknowledgement)) throw Error('Review transition needs explicit confirmation');
  return { status, expected_revision: review.revision, acknowledge_exercise_only: acknowledgement };
}
export interface WarningPreview { preview_id: string; description: string; evidence_ids: string[]; review_status: string; transmitted: false }
export function parseWarningPreview(value: unknown, simulationId: string, planId: string): WarningPreview {
  if (!isObject(value) || value.simulation_id !== simulationId || value.plan_id !== planId || value.status !== 'Exercise' || value.preview_only !== true || value.transmitted !== false || value.received_from_satellite !== false || value.official_public_warning !== false || value.official_approval_verified !== false || typeof value.preview_id !== 'string' || typeof value.description !== 'string' || typeof value.review_status !== 'string' || !Array.isArray(value.evidence_ids) || !value.evidence_ids.every(id => typeof id === 'string')) throw Error('Warning preview could not be verified');
  return value as unknown as WarningPreview;
}
