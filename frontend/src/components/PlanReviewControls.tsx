import { useEffect, useRef, useState } from 'react';
import { get, ApiError } from '../api/client';
import { isObject } from '../geospatial/visualModes';
import { parsePlanReview, planReviewRequest, reviewTransitions, parseWarningPreview, type PlanReview, type ReviewStatus, type WarningPreview } from '../api/responseContracts';

export default function PlanReviewControls({ planId, simulationId }: { planId: string; simulationId: string }) {
  const [review, setReview] = useState<PlanReview | null>(null), [warning, setWarning] = useState<WarningPreview | null>(null);
  const [ack, setAck] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState('');
  const controller = useRef<AbortController | null>(null);
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const c = new AbortController(); controller.current = c; setReview(null); setWarning(null); setAck(false); setBusy(true); setError('');
    void get(`/api/v1/preparedness/plans/${encodeURIComponent(planId)}`, c.signal).then(value => {
      if (!isObject(value) || !isObject(value.plan) || value.plan.simulation_id !== simulationId) throw Error();
      const parsed = parsePlanReview(value.review, planId); if (!c.signal.aborted) setReview(parsed);
    }).catch(() => { if (!c.signal.aborted) setError('The saved review could not be loaded. Refresh it before continuing.'); }).finally(() => { if (!c.signal.aborted) setBusy(false); });
    return () => { c.abort(); controller.current?.abort(); };
  }, [planId, simulationId, refresh]);
  async function act(status?: ReviewStatus) {
    if (!review || busy) return;
    const current = review;
    controller.current?.abort(); const c = new AbortController(); controller.current = c; setBusy(true); setError(''); setWarning(null);
    try {
      if (status) {
        const value = await get(`/api/v1/preparedness/plans/${encodeURIComponent(planId)}/review`, c.signal, planReviewRequest(current, status, ack));
        const next = parsePlanReview(value, planId);
        if (next.status !== status || next.revision !== current.revision + 1) throw Error();
        if (!c.signal.aborted) { setReview(next); setAck(false); }
      } else {
        const value = await get('/api/v1/safehaven/alerts/preview', c.signal, { simulation_id: simulationId, plan_id: planId });
        const next = parseWarningPreview(value, simulationId, planId); if (!c.signal.aborted) setWarning(next);
      }
    } catch (e) {
      if (!c.signal.aborted) { setError(e instanceof ApiError && e.status === 409 ? 'Another review changed this plan. Load the latest review before trying again.' : 'The server could not confirm this action. Load the latest review before retrying.'); setReview(null); }
    } finally { if (!c.signal.aborted) setBusy(false); }
  }
  return <section className="response-review" aria-label="Backend plan review">
    <div className="section-label section-divider">SAVED PLAN REVIEW</div>
    <p className="muted-note">{review ? `${review.status.replaceAll('_', ' ')} · revision ${review.revision}` : busy ? 'Loading saved review…' : 'Review unavailable'}</p>
    {review && <><label className="analysis-ack"><input type="checkbox" checked={ack} onChange={event => setAck(event.target.checked)} />I have reviewed this draft for exercise use.</label>
      {reviewTransitions[review.status].map(status => <button className="area-link" key={status} disabled={busy || (status === 'approved_for_exercise' && !ack)} onClick={() => void act(status)}>{status === 'reviewed' ? 'Record human review' : status === 'rejected' ? 'Reject draft' : 'Approve for exercise'}</button>)}
      <button className="area-link" disabled={busy || review.status !== 'approved_for_exercise'} onClick={() => void act()}>Prepare backend warning preview</button></>}
    {warning && <div className="response-message"><strong>Warning preview · not sent</strong><p>{warning.description}</p><small>Saved reference: {warning.preview_id}</small></div>}
    {error && <p role="status" className="limitation">{error}</p>}
    <button className="text-button" disabled={busy} onClick={() => setRefresh(value => value + 1)}>Load latest review</button>
  </section>;
}
