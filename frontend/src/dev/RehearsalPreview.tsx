import { useEffect, useMemo, useState } from 'react';
import { Pause, Play, RotateCcw } from 'lucide-react';
import { realRoadSample, roadSampleBounds, rehearsalRoads, visualTestLayers } from './visualTestData';
import type { GeographicPage, GeographicFeature } from '../geospatial/visualModes';
import type { Municipality } from '../api/analysis';
import { areaNotices, type AreaNotice } from '../geospatial/areaNotices';
import AreaNotifications from '../components/AreaNotifications';
import { realPowerContext } from './powerContext';
import type { InformationPerspective } from '../components/ScenarioOverview';
import CrisisResponse from '../components/CrisisResponse';

const files = import.meta.glob('./fixtures/*-map-source.json', { import: 'default' });
const powerFiles = import.meta.glob('./fixtures/*-power-context.json', { import: 'default' });
export interface PreviewScene { cityId: string; source: GeographicPage; roads: GeographicPage; exposure: GeographicPage | null; power: GeographicPage | null; atmosphere: boolean; paused: boolean }
const stages = ['Baseline', 'Weather', 'Disruption', 'Review'];
export default function RehearsalPreview({ municipality, perspective, onPerspective, onScene, onFrame, onFocus, onPowerFocus, onExit }: {
  municipality: Municipality; perspective: InformationPerspective; onPerspective: (perspective: InformationPerspective) => void;
  onScene: (scene: PreviewScene) => void; onFrame: (bounds: [number, number, number, number]) => void; onFocus: (notice: AreaNotice) => void; onPowerFocus: (feature: GeographicFeature) => void; onExit: () => void;
}) {
  const [source, setSource] = useState<GeographicPage | null>(null), [error, setError] = useState('');
  const [power, setPower] = useState<GeographicPage | null>(null);
  const [powerFailure, setPowerFailure] = useState(true);
  const [ids, setIds] = useState<string[]>([]), [emphasis, setEmphasis] = useState(false), [atmosphere, setAtmosphere] = useState(true);
  const [progress, setProgress] = useState(0), [playing, setPlaying] = useState(false);
  const [runSequence, setRunSequence] = useState(0);
  const stage = progress < .15 ? 0 : progress < .45 ? 1 : progress < .8 ? 2 : 3;
  useEffect(() => {
    let disposed = false;
    setSource(null); setPower(null); setError(''); setPlaying(false); setProgress(0);
    const load = files[`./fixtures/${municipality.name.toLowerCase()}-map-source.json`];
    if (load) void load().then(value => {
      const page = realRoadSample(value);
      if (disposed) return;
      setSource(page); setPower(realPowerContext(value)); setIds(page.features.slice(0, 2).map(feature => String(feature.properties.physical_segment_id)));
      const powerLoad = powerFiles[`./fixtures/${municipality.name.toLowerCase()}-power-context.json`];
      if (powerLoad) void powerLoad().then(value => { if (!disposed) setPower(realPowerContext(value)); }).catch(() => {});
      onFrame(roadSampleBounds(page));
    }).catch(() => { if (!disposed) setError('The cached road sample is unavailable. No replacement geometry has been generated.'); });
    else setError('No verified road sample is available for this preview.');
    return () => { disposed = true; };
  }, [municipality.id, onFrame]);
  useEffect(() => {
    if (!playing) return;
    let last = performance.now();
    const timer = setInterval(() => {
      const now = performance.now(), delta = document.hidden ? 0 : Math.min(now - last, 250) / 12000; last = now;
      setProgress(value => Math.min(1, value + delta));
    }, 100);
    return () => clearInterval(timer);
  }, [playing]);
  useEffect(() => { if (progress === 1) setPlaying(false); }, [progress]);
  const layers = useMemo(() => source ? import.meta.env.DEV && emphasis ? visualTestLayers(source, stage >= 2, ids) : { roads: rehearsalRoads(source, stage >= 2, ids), exposure: null } : null, [source, stage >= 2, ids, emphasis]);
  const exercisePower = useMemo<GeographicPage | null>(() => power ? { ...power, features: power.features.map((feature, index) => ({ ...feature, properties: { ...feature.properties, exercise_power_unavailable: powerFailure && stage >= 2 && index === 0 } })) } : null, [power, powerFailure, stage >= 2]);
  const scene = useMemo(() => source && layers ? { cityId: municipality.id, source, roads: layers.roads, exposure: emphasis ? layers.exposure : null, power: exercisePower, atmosphere, paused: false } : null, [source, layers, municipality.id, emphasis, exercisePower, atmosphere]);
  useEffect(() => { if (scene) onScene(scene); }, [scene, onScene]);
  const openResponse = () => { setPlaying(false); setProgress(value => Math.max(.45, value)); onPerspective('response'); };
  const notices = useMemo(() => areaNotices(scene?.exposure ?? null, scene?.roads ?? null, true, scene?.power ?? null), [scene]);
  return <section className="rehearsal-preview" aria-label="Municipality rehearsal preview">
    <div className="context-kicker">REHEARSAL PREVIEW / SIMULATED CONDITIONS</div><h3>{municipality.name} test</h3>
    <div className="analysis-tabs"><button aria-pressed={perspective === 'rehearsal'} onClick={() => onPerspective('rehearsal')}>Rehearsal</button><button aria-pressed={perspective === 'vulnerability'} onClick={() => onPerspective('vulnerability')}>Vulnerable areas</button><button aria-pressed={perspective === 'response'} onClick={openResponse}>Crisis response</button></div>
    <p className="panel-description">A staged exercise on real road geometry. Restrictions, atmosphere and highlighted areas are assumptions, separate from historical backend findings.</p>
    <div hidden={perspective !== 'response'}><CrisisResponse key={`${municipality.id}:${ids.join(',')}:${powerFailure}:${runSequence}`} notices={notices} onFocus={onFocus} /></div>
    {perspective === 'vulnerability' ? <><AreaNotifications notices={notices} onFocus={onFocus} />{!notices.length && <button className="area-link" onClick={() => { setPlaying(false); setProgress(.45); }}>Show exercise disruptions →</button>}<button className="area-link" onClick={openResponse}>Coordinate crisis response →</button></> : perspective !== 'response' && <>
      <ol className="rehearsal-stages" aria-label="Rehearsal sequence">{stages.map((name, index) => <li key={name} aria-current={index === stage ? 'step' : undefined} className={index <= stage ? 'reached' : ''}><span>{index + 1}</span>{name}</li>)}</ol>
      <label className="analysis-field">Rehearsal sequence · {Math.round(progress * 100)}%<input aria-label="Rehearsal sequence" type="range" min="0" max="100" value={Math.round(progress * 100)} onChange={event => { setPlaying(false); setProgress(Number(event.target.value) / 100); }} /></label>
      <div className="rehearsal-playback"><button className="primary" disabled={!source || !!error} onClick={() => { if (progress === 1) { setProgress(0); setRunSequence(value => value + 1); } setPlaying(!playing); }}>{playing ? <Pause size={14} /> : <Play size={14} />}{playing ? 'Pause rehearsal' : progress === 1 ? 'Replay rehearsal' : 'Play rehearsal'}</button><button className="icon-button" aria-label="Reset rehearsal preview" onClick={() => { setPlaying(false); setProgress(0); setRunSequence(value => value + 1); }}><RotateCcw size={15} /></button></div>
      <p className="muted-note" role="status">{stage < 2 ? `${stages[stage]} · source roads remain available in this exercise.` : `${stages[stage]} · ${scene?.roads.features.filter(feature => feature.properties.hypothetical_change_applied === true).length ?? 0} source road ways assumed unavailable.`}</p>
      <label className="analysis-field">Road restrictions to rehearse<select multiple size={4} value={ids} onChange={event => { setPlaying(false); setIds(Array.from(event.target.selectedOptions, option => option.value)); }}>{source?.features.map(feature => <option key={String(feature.id)} value={String(feature.properties.physical_segment_id)}>{String(feature.properties.name)}</option>)}</select></label>
      {import.meta.env.DEV && <label className="analysis-ack"><input type="checkbox" checked={emphasis} onChange={event => setEmphasis(event.target.checked)} />Show scenario emphasis</label>}
      <label className="analysis-ack"><input type="checkbox" checked={atmosphere} onChange={event => setAtmosphere(event.target.checked)} />Include assumed snow and gust atmosphere</label>
      <p className="muted-note">The atmosphere layer stays animated while enabled. Playback controls the road-disruption sequence; snow and gusts are exercise assumptions.</p>
      {stage >= 2 && <button className="area-link" onClick={openResponse}>Continue to crisis response →</button>}
      <button className="area-link" disabled={!source} onClick={() => { if (source) onFrame(roadSampleBounds(source)); }}>Focus exercise roads →</button>
      <div className="section-label section-divider">POWER INFRASTRUCTURE CONTEXT</div>
      {!!power?.features.length && <label className="analysis-ack"><input type="checkbox" checked={powerFailure} onChange={event => setPowerFailure(event.target.checked)} />Include a power interruption at {String(power.features[0].properties.name ?? power.features[0].properties.source_element)}</label>}
      <p className="muted-note">{power?.features.length ? `${power.features.length} OSM power asset in the cached extract. Geometry only; electrical connections, operating state and outage consequences are not supplied.` : 'No power assets are present in this cached extract. This does not mean the municipality has no power infrastructure.'}</p>
      {exercisePower?.features.map(feature => <button key={String(feature.id)} className="area-link" onClick={() => onPowerFocus(feature)}>{feature.properties.exercise_power_unavailable ? '⚡ Power interruption · ' : ''}{String(feature.properties.name ?? feature.properties.source_element)} · view on map →</button>)}
    </>}
    {error && <p className="muted-note" role="status">{error}</p>}
    <p className="attribution">{source?.features.length ?? 0} real road ways · © OpenStreetMap contributors, ODbL. Bounded contemporary extracts; not historical Hannes damage records.</p>
    <button className="area-link" onClick={onExit}>Return to municipality overview →</button>
  </section>;
}
