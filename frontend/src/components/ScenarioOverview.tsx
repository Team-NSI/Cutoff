import { useEffect, useMemo, useState } from 'react';
import { Info, LocateFixed } from 'lucide-react';
import type { BackendEvidence } from '../api/useBackendEvidence';
import { exerciseRequest, type Municipality, type Scenario, type ScenarioType } from '../api/analysis';
import { useBackendRehearsal } from '../api/useBackendRehearsal';
import { displayTime, safeSourceUrl, type Dataset } from '../api/contracts';
import { previewUrl } from '../api/client';
import type { GeographicPage } from '../geospatial/visualModes';
import VulnerabilityOverview from './VulnerabilityOverview';
import type { AreaNotice } from '../geospatial/areaNotices';
import GalileoPanel from './GalileoPanel';
import SafeHavenPanel from './SafeHavenPanel';
import RadarFacts from './RadarFacts';
import CrisisResponse from './CrisisResponse';

const number = (value: number | null, digits = 1) => value === null ? 'Unavailable' : value.toLocaleString('en-GB', { maximumFractionDigits: digits });
const scenarioNames: Record<ScenarioType, string> = { baseline: 'Baseline comparison', storm_rehearsal: 'Storm rehearsal', infrastructure_outage_exercise: 'Infrastructure outage exercise' };
export type InformationPerspective = 'historical' | 'latest' | 'rehearsal' | 'vulnerability' | 'response';
export default function ScenarioOverview({ backend, municipality, onStudy, onRoads, onDataset, notices, onFocus, perspective: tab, onPerspective: setTab }: { backend: BackendEvidence; municipality: Municipality | null; onStudy: (s: Scenario) => void; onRoads: (scope: string, page: GeographicPage | null) => void; onDataset: (id: string) => void; notices: AreaNotice[]; onFocus: (notice: AreaNotice) => void; perspective: InformationPerspective; onPerspective: (value: InformationPerspective) => void }) {
  const { scenario, evidence, scope, capabilities } = backend;
  const [type, setType] = useState<ScenarioType>('baseline');
  const [ids, setIds] = useState<string[]>([]), [reason, setReason] = useState(''), [description, setDescription] = useState(''), [ack, setAck] = useState(false), [formError, setFormError] = useState('');
  const [previewError, setPreviewError] = useState(false);
  const observation = evidence.exposure?.weather.reading;
  const observationValue = backend.time || scenario?.available_weather_timestamps_utc.find(time => Date.parse(time) === Date.parse(observation?.timestamp_utc ?? '')) || '';
  const requestScope = `${scope}:${observation?.timestamp_utc ?? ''}:${type}:${JSON.stringify(ids)}:${reason}:${description}:${ack}`;
  const exercise = useBackendRehearsal(requestScope);
  const physicalIds = useMemo(() => [...new Set((evidence.forest?.features ?? []).flatMap(f => typeof f.properties.physical_segment_id === 'string' ? [f.properties.physical_segment_id] : []))].sort(), [evidence.forest]);
  useEffect(() => { setIds([]); setReason(''); setDescription(''); setAck(false); setFormError(''); setPreviewError(false); setType('baseline'); }, [scenario?.scenario_id, municipality?.id]);
  useEffect(() => { onRoads(scope, tab === 'rehearsal' || tab === 'response' ? exercise.roads : null); }, [scope, tab, exercise.roads, onRoads]);
  const datasets = backend.availability?.datasets.filter(d => d.data_category === 'real') ?? [];
  const canRun = capabilities?.capabilities.simulation?.demonstration_ready === true && !!observation && !evidence.loading;
  const run = () => {
    if (!scenario || !observation) return;
    try { const request = exerciseRequest(scenario, type, observation.timestamp_utc, type === 'baseline' ? [] : ids, reason, description, ack, new Set(physicalIds)); setFormError(''); void exercise.run(request); }
    catch { setFormError('Select an available observation, document your exercise and acknowledge its assumptions. Disruptive exercises also need selected roads and a reason of at least 10 characters.'); }
  };
  return <>
    <div className="context-kicker">{scenario ? `${scenario.study_area.region} / ${scenario.study_area.country}` : 'FINLAND'}</div>
    <h3>{municipality?.name ?? (scenario ? scenario.study_area.development_area : 'Finland overview')}</h3>
    <div className="analysis-tabs" role="group" aria-label="Evidence perspective">
      <button aria-pressed={tab === 'historical'} onClick={() => setTab('historical')}>Historical</button><button aria-pressed={tab === 'latest'} onClick={() => setTab('latest')}>Datasets</button><button aria-pressed={tab === 'rehearsal'} onClick={() => setTab('rehearsal')}>Rehearsal</button><button aria-pressed={tab === 'response'} disabled={!exercise.exercise} onClick={() => setTab('response')}>Crisis response</button>
    </div>
    {!scenario && <>
      {tab !== 'vulnerability' && <p className="panel-description">{backend.loading ? 'Checking available studies…' : municipality ? backend.catalog ? 'No analytical study is configured for this municipality. You can explore its geography; results from other areas are not applied here.' : 'Analytical coverage cannot be checked right now. Geographic navigation remains available.' : 'Choose a municipality or an available study. Analytical findings apply only to the backend’s documented study area.'}</p>}
      {!municipality && backend.catalog?.scenarios.map(s => <button key={s.scenario_id} className="area-link" onClick={() => onStudy(s)}><LocateFixed size={14} />{s.name}<small>{s.study_area.development_area} · {number(s.study_area.radius_metres,0)} m study radius</small></button>)}
      {tab !== 'vulnerability' && !backend.loading && !backend.catalog && <p className="muted-note">Study results are not available on this device yet. Please try refreshing later.</p>}
    </>}
    {scenario && <>
      <label className="analysis-field">Available study<select value={scenario.scenario_id} onChange={e => { const s = backend.scenarios.find(s => s.scenario_id === e.target.value); if (s) onStudy(s); }}>{backend.scenarios.map(s => <option key={s.scenario_id} value={s.scenario_id}>{s.name}</option>)}</select></label>
      <p className="muted-note">Coverage: {number(scenario.study_area.radius_metres,0)} m radius around the configured study centre. This is a limited extract, not the whole municipality.</p>
      <button className="area-link" onClick={() => onStudy(scenario)}><LocateFixed size={14} />Locate study area</button>
      {tab !== 'latest' && scenario.available_weather_timestamps_utc.length > 0 && <label className="analysis-field">Stored observation · latest available by default<select value={observationValue} onChange={event => backend.selectTime(event.target.value)}><option value="" disabled>Select a stored observation</option>{scenario.available_weather_timestamps_utc.map(time => <option key={time} value={time}>{displayTime(time)}</option>)}</select></label>}
    </>}
    {tab === 'vulnerability' && <VulnerabilityOverview backend={backend} notices={notices} onFocus={onFocus} onRehearsal={() => setTab('rehearsal')} />}
    {tab === 'historical' && scenario && <>
      {evidence.loading ? <p className="panel-description" role="status">Loading the selected historical evidence…</p> : evidence.exposure ? <>
        <p className="panel-description">{scenario.name}. Showing a stored observation at {displayTime(observation!.timestamp_utc)}.</p>
        <dl className="metadata"><div><dt>Observed gust</dt><dd>{number(observation!.wind_gust_mps)}{observation!.wind_gust_mps === null ? '' : ' m/s'}</dd></div><div><dt>Observed mean wind</dt><dd>{number(observation!.ordinary_wind_speed_mps)}{observation!.ordinary_wind_speed_mps === null ? '' : ' m/s'}</dd></div><div><dt>Physical road references</dt><dd>{number(evidence.exposure.summary.evaluated_physical_segments,0)}</dd></div><div><dt>Available exposure scores</dt><dd>{number(evidence.exposure.summary.available_scores,0)}</dd></div><div><dt>Mean relative exposure</dt><dd>{number(evidence.exposure.summary.mean_exposure_index)}</dd></div><div><dt>Unavailable scores</dt><dd>{number(evidence.exposure.summary.unavailable_scores,0)}</dd></div></dl>
        <div className="evidence-note"><Info size={15} /><p>Historical observations and calculated wind–vegetation exposure. The exposure index is not a failure probability, damage observation or forecast.</p></div>
        {evidence.exposure.limitations.map((l,i) => <p className="limitation" key={i}>{l}</p>)}
      </> : <p className="panel-description">Historical findings are currently unavailable for this study. No values have been estimated to fill the gap.</p>}
      {evidence.radar && <details className="radar-evidence"><summary>{evidence.radar.label}</summary><RadarFacts runId={evidence.radar.run_id} /><p className="muted-note">Retrospective, exploratory radar comparison. Post-event observations are not pre-event predictions or proof of storm damage.</p>{!previewError && evidence.radar.previews.map(p => { const url = previewUrl(p.url); return url ? <img key={p.url} src={url} alt={`Backend Sentinel-1 engineering figure ${p.name ?? p.url.split("/").pop()}, with source axes and legend`} loading="lazy" onError={() => setPreviewError(true)} /> : null; })}{previewError && <p className="muted-note">The source preview is unavailable.</p>}{evidence.radar.limitations.map((l,i) => <p className="limitation" key={i}>{l}</p>)}<p className="attribution">Copernicus Sentinel-1 · source-specific licence and provenance in Datasets.</p></details>}
    </>}
    {scenario && <GalileoPanel key={scenario.scenario_id} />}
    {exercise.exercise && (tab === 'rehearsal' || tab === 'response') && <SafeHavenPanel key={requestScope} simulationId={exercise.exercise.simulation_id} planId={exercise.advice?.plan.plan_id ?? null} />}
    {exercise.exercise && <div hidden={tab !== 'response'}><CrisisResponse key={exercise.exercise.simulation_id} simulationId={exercise.exercise.simulation_id} notices={notices} onFocus={onFocus} advice={exercise.advice} impact={exercise.impact} busy={!!exercise.working} onImpact={capabilities?.capabilities.population_impact?.demonstration_ready ? () => void exercise.estimate() : undefined} onAdvice={capabilities?.capabilities.preparedness?.demonstration_ready ? () => void exercise.advise() : undefined} />{exercise.error && <p role="status" className="limitation">{exercise.error}</p>}</div>}
    {tab === 'latest' && <>
      <p className="panel-description">Latest available files reported by the connected data registry. Reference years and observation dates can differ. This is not live monitoring.{!scenario ? ' These entries describe backend coverage, not measurements for the current map location.' : ''}</p>
      {!datasets.length && <p className="muted-note">Dataset details are currently unavailable.</p>}
      {datasets.map(d => <DatasetEntry key={d.dataset_id} dataset={d} onSelect={() => onDataset(d.dataset_id)} />)}
    </>}
    {tab === 'rehearsal' && scenario && <>
      <p className="panel-description">What-if consequences calculated from real source data and your explicit assumptions. No validated weather forecast or automatic road-failure prediction is provided.</p>
      <label className="analysis-field">Exercise mode<select value={type} onChange={e => { setType(e.target.value as ScenarioType); setIds([]); setAck(false); }}>{scenario.scenario_types.map(t => <option key={t} value={t}>{scenarioNames[t]}</option>)}</select></label>
      <p className="muted-note">Observation: {observation ? displayTime(observation.timestamp_utc) : 'Unavailable'}. Select a stored observation above.</p>
      {type !== 'baseline' && <><label className="analysis-field">Hypothetically unavailable road references<select multiple size={5} value={ids} onChange={e => setIds(Array.from(e.target.selectedOptions, o => o.value))} disabled={!physicalIds.length}>{physicalIds.map(id => <option key={id} value={id}>{id}</option>)}</select></label><small className="muted-note">Select explicit source references. Exposure never selects closures automatically. {ids.length} selected.</small><label className="analysis-field">Defensive exercise assumption<textarea value={reason} maxLength={1000} onChange={e => setReason(e.target.value)} placeholder="Explain why these roads are assumed unavailable for this exercise." /></label></>}
      <label className="analysis-field">Exercise description<textarea value={description} maxLength={1500} onChange={e => setDescription(e.target.value)} placeholder="Describe the comparison you want to rehearse (at least 10 characters)." /></label>
      <label className="analysis-ack"><input type="checkbox" checked={ack} onChange={e => setAck(e.target.checked)} />I understand that this is an exercise within a limited road extract, not observed closures or a safety guarantee.</label>
      <button className="primary analysis-action" disabled={!canRun || !!exercise.working || !ack || description.trim().length < 10 || (type !== 'baseline' && (!ids.length || reason.trim().length < 10))} onClick={run}>{exercise.working || 'Calculate rehearsal'}</button>
      {!canRun && <p className="muted-note">Rehearsal is unavailable until this study’s validated inputs and a stored observation are ready.</p>}
      {(formError || exercise.error) && <p className="limitation" role="status">{formError || exercise.error}</p>}
      {exercise.exercise && <>
        <button className="area-link" onClick={() => setTab('response')}>Continue to crisis response →</button>
        <div className="section-label section-divider">{exercise.exercise.result_category === 'simulated' ? 'HYPOTHETICAL CONSEQUENCES' : 'DERIVED BASELINE COMPARISON'}</div>
        <table className="analysis-comparison"><caption>Within the selected road extract</caption><thead><tr><th>Metric</th><th>Before</th><th>Exercise</th></tr></thead><tbody>{([['Directed edges','directed_edge_count'],['Weak components','weak_component_count'],['Strong components','strong_component_count'],['Reachable ordered pairs','reachable_ordered_node_pairs']] as const).map(([label,key]) => <tr key={key}><td>{label}</td><td>{number(exercise.exercise!.baseline[key],0)}</td><td>{number(exercise.exercise!.scenario[key],0)}</td></tr>)}</tbody></table>
        <p className="muted-note">Unavailable physical references: {number(exercise.exercise.scenario.physical_availability.unavailable_physical_segments,0)}. Modelled distance: {number(exercise.exercise.scenario.physical_availability.unavailable_physical_length_m)} m. Orange dashed roads show hypothetical unavailability, not historical damage.</p>
        {exercise.exercise.limitations.map((l,i) => <p className="limitation" key={i}>{l}</p>)}
        <button className="area-link" disabled={!!exercise.working || !capabilities?.capabilities.population_impact?.demonstration_ready} onClick={() => void exercise.estimate()}>Estimate modelled population accessibility</button>
      </>}
      {exercise.impact && <><div className="section-label section-divider">MODELLED POPULATION · FULL-CELL ESTIMATE</div><p className="muted-note">Included estimate: {number(exercise.impact.full_cell.included_population)} people (GHSL source epoch, not current residents). Without reference nodes, categories describe structural directed connectivity.</p><dl className="metadata">{Object.entries(exercise.impact.full_cell.categories).map(([key,v]) => <div key={key}><dt>{key.replaceAll('_',' ')}</dt><dd>{number(v.estimated_population)} estimated people</dd></div>)}</dl>{exercise.impact.limitations.map((l,i) => <p className="limitation" key={i}>{l}</p>)}<button className="area-link" disabled={!!exercise.working || !capabilities?.capabilities.preparedness?.demonstration_ready} onClick={() => void exercise.advise()}>Prepare advisory review draft</button></>}
      {exercise.advice && <><div className="section-label section-divider">LOCAL RULE-BASED ADVICE</div><p className="panel-description">{exercise.advice.plan.situation_summary}</p>{exercise.advice.plan.recommendations.map((r,i) => <details key={i}><summary>{r.title}</summary><p className="muted-note">{r.description}</p><p className="muted-note">{r.rationale}</p><small className="muted-note">Evidence: {r.evidence_ids.join(', ')}</small></details>)}<p className="limitation">Human review required. These are exercise recommendations, not authorised response commands.</p></>}
    </>}
  </>;
}
function DatasetEntry({ dataset: d, onSelect }: { dataset: Dataset; onSelect: () => void }) {
  const url = safeSourceUrl(d.source_url);
  return <div className="registry-entry"><button className="area-link" onClick={onSelect}>{d.name}</button><small>{d.provider ?? 'Provider not documented'} · {d.status === 'validated' && d.local_file_exists && d.validation_current ? 'Validated file available' : 'Not currently available for analysis'}</small><small>Reference year: {d.reference_year ?? 'Not documented'}</small><small>Observations: {displayTime(d.observation_start)} – {displayTime(d.observation_end)}</small><small>Retrieved: {displayTime(d.acquisition_timestamp)}</small><small>{d.attribution ?? d.provider} · {d.license ?? 'Licence not documented'}</small>{url && <a className="source-link" href={url} target="_blank" rel="noreferrer">Provider source</a>}</div>;
}
