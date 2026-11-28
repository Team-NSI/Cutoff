import { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import Globe, { type GlobeHandle } from '../components/Globe';
import { parseMunicipalities, type Municipality } from '../api/analysis';
import type { GeographicPage } from '../geospatial/visualModes';
import type { OverlayControls } from '../geospatial/OverlayManager';
import { realRoadSample, roadSampleBounds, visualTestLayers } from './visualTestData';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import '../styles.css';
import './visual-test.css';

const files = import.meta.glob('./fixtures/*-map-source.json', { import: 'default' });
const names = ['Helsinki', 'Espoo', 'Rovaniemi'];
function VisualTest() {
  const globe = useRef<GlobeHandle>(null);
  const [city, setCity] = useState(() => { const name = new URLSearchParams(window.location.search).get('city'); return name && names.includes(name) ? name : 'Helsinki'; });
  const [places, setPlaces] = useState<Municipality[]>([]);
  const [source, setSource] = useState<GeographicPage | null>(null);
  const [ready, setReady] = useState(false), [error, setError] = useState('');
  const [obstructed, setObstructed] = useState(true), [emphasis, setEmphasis] = useState(true);
  const [selection, setSelection] = useState('');
  const municipality = places.find(place => place.name === city) ?? null;
  useEffect(() => {
    const abort = new AbortController();
    void fetch('/navigation/municipalities.json', { signal: abort.signal }).then(response => response.json()).then(value => { if (!abort.signal.aborted) setPlaces(parseMunicipalities(value)); }).catch(() => { if (!abort.signal.aborted) setError('Official municipality navigation is unavailable.'); });
    return () => abort.abort();
  }, []);
  useEffect(() => {
    let disposed = false; setSource(null); setSelection(''); setError('');
    const loader = files[`./fixtures/${city.toLowerCase()}-map-source.json`];
    if (!loader) { setError('The real road sample is unavailable. No road geometry is invented.'); return; }
    void loader().then(value => { const page = realRoadSample(value); if (!disposed) setSource(page); }).catch(() => { if (!disposed) setError('The cached real road sample could not be verified.'); });
    return () => { disposed = true; };
  }, [city]);
  useEffect(() => { if (ready && source) globe.current?.flyToArea(roadSampleBounds(source)); }, [ready, source]);
  const layers = useMemo(() => source ? visualTestLayers(source, obstructed) : null, [source, obstructed]);
  const data = useMemo(() => ({ forest: null, weather: null, roads: layers?.roads ?? null, exposure: layers?.exposure ?? null }), [layers]);
  const overlays: OverlayControls = { power: { visible: false, opacity: .9 }, forest: { visible: false, opacity: 0 }, weather: { visible: false, opacity: 0 }, roads: { visible: true, opacity: .95 }, exposure: { visible: emphasis, opacity: .95 } };
  return <main className="app visual-test-app">
    <Globe ref={globe} intro={false} imagery terrain={false} mode="analytical" overlays={overlays} overlayData={data} studyArea={null} municipality={municipality} regionLabel={city} visualTest onReady={() => setReady(true)} onError={setError} onImagery={() => {}} onTerrain={() => {}} onLocation={() => {}} onPick={() => setSelection('Municipality navigation marker from official bounds; not a risk location.')} onOverlayPick={pick => setSelection(`${pick.title} · ${String(pick.properties.name ?? '')}. Simulated conditions; actual road availability and exposure are unknown.`)} onOverlayError={() => setError('A visual test layer could not be displayed.')} />
    <header className="visual-test-header"><a href="/">CutOff Rehearse ↗</a><label>Rehearsal preview<select value={city} onChange={event => setCity(event.target.value)}>{names.map(name => <option key={name} value={name}>{name} test</option>)}</select></label></header>
    <div className="visual-test-banner" role="note">REHEARSAL PREVIEW · REAL ROAD GEOMETRY · SIMULATED CONDITIONS</div>
    <section className="panel visual-test-panel" aria-label="Rehearsal preview controls">
      <div className="context-kicker">SCENARIO EXPLORER</div><h2>{city} test</h2>
      <p>Explore simulated disruption on real OpenStreetMap roads. Highlighted areas and road restrictions are exercise assumptions, not observed damage.</p>
      <label><input type="checkbox" checked={emphasis} onChange={event => setEmphasis(event.target.checked)} />Show scenario emphasis</label>
      <label><input type="checkbox" checked={obstructed} onChange={event => setObstructed(event.target.checked)} />Assume two sample roads obstructed</label>
      <button className="area-link" disabled={!ready || !source} onClick={() => { if (source) globe.current?.flyToArea(roadSampleBounds(source)); }}>Inspect real road sample →</button>
      <button className="area-link" disabled={!ready || !municipality} onClick={() => { if (municipality) globe.current?.flyToArea(municipality.bounds); }}>Frame municipality →</button>
      <svg viewBox="0 0 260 62" role="img" aria-label="Rehearsal legend: rose shows scenario emphasis, dashed orange shows a simulated obstruction"><path d="M8 15 H62" stroke="#de8b91" strokeWidth="7" /><circle cx="35" cy="15" r="5" fill="#de8b91" stroke="#10171d" strokeWidth="2" /><text x="76" y="19">Scenario emphasis</text><path d="M8 44 H62" stroke="#e7a17d" strokeWidth="4" strokeDasharray="8 5" /><text x="76" y="48">Simulated obstruction</text></svg>
      <p>{source ? `${source.features.length} real road ways in this bounded sample. ` : 'Loading cached source geometry… ' }No backend API is called and no exercise result is saved.</p>
      {selection && <p role="status">{selection}</p>}{error && <p role="status">{error}</p>}
      <p className="attribution">© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors · ODbL</a>. Municipality navigation: Statistics Finland · CC BY 4.0.</p>
      <a href="/">Return to real-data application →</a>
    </section>
  </main>;
}
if (import.meta.env.DEV) createRoot(document.getElementById('root')!).render(<VisualTest />);
else document.getElementById('root')!.textContent = 'This isolated visual test is available only during local development.';
