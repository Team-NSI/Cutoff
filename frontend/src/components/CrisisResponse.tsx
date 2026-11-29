import { useMemo, useState } from 'react';
import { Check, MapPin, X, Zap } from 'lucide-react';
import type { AreaNotice } from '../geospatial/areaNotices';
import type { Advice, Impact } from '../api/analysis';
import { displayTime } from '../api/contracts';
import { responseRoles, updateResponse, emptyResponseEntry, type ResponseState, type ResponseInput, type ActionStatus, type ResponseRole } from '../rehearsal/response';
import PlanReviewControls from './PlanReviewControls';

export default function CrisisResponse({ notices, onFocus, advice, impact, simulationId, onImpact, onAdvice, busy = false }: {
  notices: AreaNotice[]; onFocus: (notice: AreaNotice) => void; advice?: Advice | null; impact?: Impact | null; simulationId?: string;
  onImpact?: () => void; onAdvice?: () => void; busy?: boolean;
}) {
  const incidents = useMemo(() => notices.filter(notice => notice.kind !== 'exposure'), [notices]);
  const known = useMemo(() => new Set(incidents.map(incident => incident.id)), [incidents]);
  const [state, setState] = useState<ResponseState>({ entries: {}, events: [] });
  const [draft, setDraft] = useState(''), [recipient, setRecipient] = useState('Public information team');
  const command = (value: ResponseInput) => {
    setState(current => updateResponse(current, known, { ...value, at: new Date().toISOString() }));
  };
  const acknowledged = incidents.filter(incident => state.entries[incident.id]?.acknowledgedAt).length;
  const complete = incidents.filter(incident => state.entries[incident.id]?.status === 'complete').length;
  const exportReport = () => {
    const report = { category: 'exercise_response_session', exported_at: new Date().toISOString(), simulation_id: simulationId ?? null, plan_id: advice?.plan.plan_id ?? null,
      incidents: incidents.map(incident => ({ id: incident.id, title: incident.title, kind: incident.kind, asset_state: 'assumed_out_of_service', response: state.entries[incident.id] ?? emptyResponseEntry() })), events: state.events, message_draft: draft, intended_role: recipient, transmitted: false };
    const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }));
    const link = document.createElement('a'); link.href = url; link.download = 'cutoff-exercise-response.json'; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  return <section className="crisis-response" aria-label="Crisis response workspace">
    <div className="context-kicker">CRISIS RESPONSE / EXERCISE DESK</div>
    <h3>Coordinate the response.</h3>
    <p className="muted-note">Acknowledge incidents, assign response roles and record exercise actions. Completing a task does not restore an asset or establish public route safety.</p>
    <div className="response-counters"><span><strong>{incidents.length}</strong> incidents</span><span><strong>{acknowledged}</strong> acknowledged</span><span><strong>{complete}</strong> actions complete</span></div>
    {!incidents.length && <p className="muted-note" role="status">No disruptions are active. Use the rehearsal’s Disruption stage to begin the response.</p>}
    {incidents.slice(0, 20).map(incident => {
      const entry = state.entries[incident.id] ?? emptyResponseEntry();
      const ready = !!entry.acknowledgedAt && entry.role !== 'Unassigned';
      return <article className="response-incident" key={incident.id}>
        <div className="response-incident-header">{incident.kind === 'power' ? <Zap size={17} /> : <X size={17} />}<span>OUT OF SERVICE</span><small>{entry.acknowledgedAt ? 'Acknowledged' : 'New incident'}</small></div>
        <h4>{incident.title}</h4><p>{incident.kind === 'power' ? 'Power interruption at the selected source asset.' : 'Selected road unavailable in the exercise.'}</p>
        <button className="text-button" onClick={() => onFocus(incident)}><MapPin size={13} /> Locate incident</button>
        <button className="area-link" disabled={!!entry.acknowledgedAt} onClick={() => command({ id: incident.id, type: 'acknowledge' })}>{entry.acknowledgedAt ? <><Check size={13} /> Acknowledged</> : 'Acknowledge incident'}</button>
        <label className="analysis-field">Responsible exercise role<select value={entry.role} onChange={event => command({ id: incident.id, type: 'assign', role: event.target.value as ResponseRole })}>{responseRoles.map(role => <option key={role}>{role}</option>)}</select></label>
        <p className="response-action-prompt">{incident.kind === 'power' ? 'Coordinate a status assessment with the utility role and record the evidence needed to evaluate service restoration.' : 'Coordinate the restriction with the road authority role and review a backend route assessment before proposing any public diversion.'}</p>
        <label className="analysis-field">Action progress<select value={entry.status} onChange={event => command({ id: incident.id, type: 'status', status: event.target.value as ActionStatus })}><option value="planned">Planned</option><option value="in_progress" disabled={!ready}>In progress</option><option value="complete" disabled={!ready || entry.note.trim().length < 10}>Completed in exercise</option></select></label>
        <label className="analysis-field">Decision and exercise evidence<textarea maxLength={1500} value={entry.note} onChange={event => command({ id: incident.id, type: 'note', note: event.target.value })} placeholder="Record the assessment, coordination and remaining checks. A completion needs at least 10 characters." /></label>
      </article>;
    })}
    {incidents.length > 20 && <p className="muted-note">Showing 20 of {incidents.length} incidents.</p>}
    {simulationId && <div className="response-consequences"><div className="section-label section-divider">MODELLED CONSEQUENCES</div>
      <p className="muted-note">{impact ? `${impact.full_cell.included_population.toLocaleString('en-GB')} modelled people included in the source-cell estimate. This is not a count of confirmed affected residents.` : 'No population consequence result has been calculated for this exercise yet.'}</p>
      {onImpact && <button className="area-link" disabled={busy} onClick={onImpact}>Assess modelled consequences</button>}
      {onAdvice && <button className="area-link" disabled={busy || !impact} onClick={onAdvice}>Generate backend response draft</button>}
    </div>}
    {advice && <><div className="section-label section-divider">BACKEND RESPONSE DRAFT</div><p className="muted-note">{advice.plan.situation_summary}</p>{advice.plan.recommendations.map((recommendation, index) => <details key={index}><summary>{recommendation.title}</summary><p className="muted-note">{recommendation.description}</p><p className="muted-note">{recommendation.rationale}</p><small>Evidence: {recommendation.evidence_ids.join(', ')}</small></details>)}<PlanReviewControls key={advice.plan.plan_id} planId={advice.plan.plan_id} simulationId={advice.plan.simulation_id} /></>}
    <div className="section-label section-divider">PUBLIC COMMUNICATION</div>
    <label className="analysis-field">Intended response role<select value={recipient} onChange={event => setRecipient(event.target.value)}>{['Public information team', 'Municipal coordination team', 'Road authority liaison', 'Utility operator liaison'].map(role => <option key={role}>{role}</option>)}</select></label>
    <button className="area-link" disabled={!incidents.length} onClick={() => setDraft(`EXERCISE — NOT SENT\nFor: ${recipient}\n\n${incidents.map(incident => `${incident.kind === 'power' ? 'Power interruption' : 'Road restriction'}: ${incident.title}`).join('\n')}\n\nPublic-information draft: selected infrastructure is unavailable in this exercise. Affected service areas and safe alternative routes require verification by the responsible roles before public instructions are issued.`)}>Prepare exercise notice</button>
    {draft && <label className="analysis-field">Message draft · not sent<textarea rows={8} maxLength={12000} value={draft} onChange={event => setDraft(event.target.value)} /></label>}
    <div className="section-label section-divider">RESPONSE REVIEW LOG</div>
    <p className="muted-note">Role assignments and action progress are held in this session. Backend plan reviews are saved separately by the API.</p>
    <ol className="response-log">{state.events.slice(-15).map((event, index) => <li key={`${index}:${event.timestamp}`}><time>{displayTime(event.timestamp)}</time><span>{incidents.find(incident => incident.id === event.incidentId)?.title ?? event.incidentId} · {event.message}</span></li>)}</ol>
    <button className="area-link" disabled={!incidents.length} onClick={exportReport}>Download exercise response report</button>
  </section>;
}
