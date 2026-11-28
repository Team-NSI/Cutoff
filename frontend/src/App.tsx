import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowUpRight, Check, ChevronLeft, ChevronRight, Compass,
  Eye, EyeOff, Globe2, Info, Layers3, Maximize, Minus, Mountain,
  Pause, Play, Plus, RotateCcw, Satellite, Wind, X, Keyboard, LocateFixed,
} from 'lucide-react';
import type { Destination, GlobeHandle } from './components/Globe';
import { api } from './api/client';
import { displayTime, safeSourceUrl, type Availability, type Dataset } from './api/contracts';
import VisualLayerControls, { OverlayLayerControls, type OverlayAvailability } from './components/VisualLayerControls';
import { stationLocation, treePercentage, type GeographicPage, type OverlayId, type VisualMode, type WeatherEvidence } from './geospatial/visualModes';
import type { OverlayControls, OverlaySelection } from './geospatial/OverlayManager';

const Globe = lazy(() => import('./components/Globe'));

const catalog = [
  { id: 'fmi_weather', name: 'Weather observations', note: 'FMI · historical measurements', icon: Wind },
  { id: 'tree_cover_density', name: 'Tree cover density', note: 'Copernicus · environmental context', icon: Layers3 },
  { id: 'ghsl_population', name: 'Residential population', note: 'GHSL · modelled baseline', icon: Layers3 },
  { id: 'luke_forest', name: 'Forest height', note: 'Luke · optional context', icon: Layers3 },
  { id: 'osm_roads', name: 'Road network', note: 'OpenStreetMap · current snapshot', icon: Layers3 },
];

export default function App() {
  const globe = useRef<GlobeHandle>(null);
  const flightTimers = useRef<ReturnType<typeof setTimeout>[]>([]);
  const [phase, setPhase] = useState<'intro' | 'flight' | 'workspace'>('intro');
  const [ready, setReady] = useState(false);
  const [renderError, setRenderError] = useState('');
  const [imagery, setImagery] = useState(true);
  const [imageryName, setImageryName] = useState('Loading bundled imagery…');
  const [mode, setMode] = useState<VisualMode>('satellite');
  const [overlays, setOverlays] = useState<OverlayControls>({ weather: { visible: false, opacity: 0.9 }, forest: { visible: false, opacity: 0.65 }, roads: { visible: false, opacity: 0.8 } });
  const [forestData, setForestData] = useState<GeographicPage | null>(null);
  const [roadData, setRoadData] = useState<GeographicPage | null>(null);
  const [weatherEvidence, setWeatherEvidence] = useState<WeatherEvidence | null>(null);
  const [overlayAvailability, setOverlayAvailability] = useState<Record<OverlayId, OverlayAvailability>>({ weather: { ready: false, note: 'Backend observations not connected' }, forest: { ready: false, note: 'Backend tree-cover layer not connected' }, roads: { ready: false, note: 'Backend network not connected' } });
  const [overlaySelection, setOverlaySelection] = useState<OverlaySelection | null>(null);
  const [terrain, setTerrain] = useState(false);
  const [terrainReady, setTerrainReady] = useState(false);
  const [terrainError, setTerrainError] = useState(false);
  const [layersOpen, setLayersOpen] = useState(true);
  const [infoOpen, setInfoOpen] = useState(true);
  const [help, setHelp] = useState(false);
  const [location, setLocation] = useState('Earth');
  const [selected, setSelected] = useState<string | null>(null);
  const [availability, setAvailability] = useState<Availability | null>(null);
  const [apiState, setApiState] = useState<'loading' | 'online' | 'offline'>('loading');
  const [apiError, setApiError] = useState('');
  const [registryError, setRegistryError] = useState('');
  const [refresh, setRefresh] = useState(0);
  const [notice, setNotice] = useState('');
  const guideRef = useRef<HTMLElement>(null);
  const tokenAvailable = Boolean(import.meta.env.VITE_CESIUM_ION_TOKEN?.trim());
  const workspace = phase !== 'intro';
  const dataset = availability?.datasets.find(d => d.dataset_id === selected);
  const realDatasets = availability?.datasets.filter(d => d.data_category === 'real') ?? [];
  const weatherPosition = stationLocation(availability?.datasets.find(d => d.dataset_id === 'fmi_weather'), weatherEvidence?.reading.station_id);
  const longitude = weatherPosition?.[0], latitude = weatherPosition?.[1];
  const overlayData = useMemo(() => ({ forest: forestData, roads: roadData, weather: weatherEvidence && longitude !== undefined && latitude !== undefined ? { reading: weatherEvidence.reading, position: [longitude, latitude] as [number, number] } : null }), [forestData, roadData, weatherEvidence, longitude, latitude]);

  useEffect(() => {
    const controller = new AbortController();
    setApiState('loading'); setApiError(''); setRegistryError(''); setAvailability(null);
    void Promise.allSettled([api.health(controller.signal), api.datasets(controller.signal)]).then(([health, data]) => {
      if (controller.signal.aborted) return;
      setApiState(health.status === 'fulfilled' ? 'online' : 'offline');
      if (health.status === 'rejected') setApiError('The backend did not respond with a valid health response.');
      if (data.status === 'fulfilled') setAvailability(data.value);
      else setRegistryError('Dataset information is unavailable. Check the backend connection and try again.');
    });
    return () => controller.abort();
  }, [refresh]);

  useEffect(() => {
    const controller = new AbortController();
    setForestData(null); setRoadData(null); setWeatherEvidence(null); setOverlaySelection(null);
    setOverlayAvailability({ weather: { ready: false, note: availability ? 'Checking verified historical observations…' : 'Backend observations unavailable' }, forest: { ready: false, note: availability ? 'Checking real tree-cover statistics…' : 'Backend tree-cover layer unavailable' }, roads: { ready: false, note: availability ? 'Checking baseline geometry…' : 'Backend network unavailable' } });
    if (!availability) return () => controller.abort();
    void Promise.allSettled([api.weatherEvidence(controller.signal), api.forest(controller.signal), api.roads(controller.signal)]).then(([weather, forest, roads]) => {
      if (controller.signal.aborted) return;
      const w = weather.status === 'fulfilled' ? weather.value : null;
      const f = forest.status === 'fulfilled' ? forest.value : null;
      const r = roads.status === 'fulfilled' ? roads.value : null;
      const fReady = !!f && f.features.some(feature => treePercentage(feature.properties) !== null);
      const position = stationLocation(availability.datasets.find(d => d.dataset_id === 'fmi_weather'), w?.reading.station_id);
      setWeatherEvidence(w); setForestData(fReady ? f : null); setRoadData(r && r.features.length ? r : null);
      setOverlayAvailability({
        weather: { ready: !!w && !!position, note: w ? position ? 'FMI · verified historical station location' : 'Measurements available; verified station coordinates unavailable' : 'Historical observation artifacts unavailable' },
        forest: { ready: fReady, note: fReady ? `Copernicus 2018 · ${w ? `${w.bufferMetres} m road buffers` : 'source road-buffer geometry'}${f!.total > f!.features.length ? ' · partial page' : ''}` : 'Validated tree-cover geometry unavailable' },
        roads: { ready: !!r?.features.length, note: r?.features.length ? `OpenStreetMap · current baseline${r.total > r.features.length ? ' · partial page' : ''}` : 'Validated road geometry unavailable' },
      });
    });
    return () => controller.abort();
  }, [availability]);

  useEffect(() => () => flightTimers.current.forEach(clearTimeout), []);
  useEffect(() => {
    if (!help) return;
    const previousFocus = document.activeElement as HTMLElement | null;
    const escape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setHelp(false);
      if (e.key === 'Tab') {
        const controls = guideRef.current?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)');
        if (!controls?.length) return;
        const first = controls[0], last = controls[controls.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener('keydown', escape);
    return () => { document.removeEventListener('keydown', escape); previousFocus?.focus(); };
  }, [help]);

  function enter(skip = false) {
    flightTimers.current.forEach(clearTimeout);
    if (skip || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setPhase('workspace'); globe.current?.flyTo('finland', true); return;
    }
    setPhase('flight'); globe.current?.flyTo('europe');
    flightTimers.current = [
      setTimeout(() => globe.current?.flyTo('finland'), 2850),
      setTimeout(() => setPhase('workspace'), 6300),
    ];
  }
  function navigate(value: Destination) {
    flightTimers.current.forEach(clearTimeout);
    setPhase('workspace'); globe.current?.flyTo(value);
  }
  async function fullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch { setNotice('Fullscreen is unavailable in this window.'); }
  }
  function inspect(id: string | null) {
    setOverlaySelection(null);
    setSelected(id); setInfoOpen(true);
    if (window.innerWidth < 900) setLayersOpen(false);
  }
  function changeMode(value: VisualMode) {
    setMode(value);
    if (value === 'terrain') changeTerrain(tokenAvailable);
    const kind = value === 'weather' ? 'weather' : value === 'environmental' ? 'forest' : null;
    if (kind && overlayAvailability[kind].ready) setOverlays(current => ({ ...current, [kind]: { ...current[kind], visible: true } }));
  }
  function changeOverlay(kind: OverlayId, value: Partial<OverlayControls[OverlayId]>) {
    setOverlays(current => ({ ...current, [kind]: { ...current[kind], ...value } }));
  }
  function changeTerrain(enabled: boolean) { setTerrain(enabled); setTerrainError(false); if (!enabled || !terrain) setTerrainReady(false); }

  return <main className={`app phase-${phase}`}>
    <Suspense fallback={<div className="globe-loading" role="status">Preparing Earth…</div>}><Globe ref={globe} intro={phase === 'intro'} imagery={imagery} terrain={terrain} mode={mode} overlays={overlays} overlayData={overlayData}
      onReady={() => setReady(true)} onError={setRenderError} onImagery={setImageryName}
      onTerrain={ok => { setTerrainReady(ok); if (!ok) { setTerrain(false); setTerrainError(true); } }}
      onPick={() => inspect(null)} onLocation={setLocation}
      onOverlayPick={selection => { setOverlaySelection(selection); setInfoOpen(true); if (innerWidth < 900) setLayersOpen(false); }}
      onOverlayError={kind => setOverlayAvailability(current => ({ ...current, [kind]: { ready: false, note: 'Geographic layer could not be rendered' } }))} /></Suspense>
    <div className="map-vignette" aria-hidden="true" />

    <header className="topbar">
      <button className="brand" onClick={() => { flightTimers.current.forEach(clearTimeout); setPhase('intro'); globe.current?.flyTo('opening'); }} aria-label="Return to the Earth introduction">
        <img className="brand-logo" src={workspace ? '/branding/nsi-logo-silver-blue.png' : '/branding/nsi-logo-transparent.png'} alt="Team NSI" width="80" height="42" />
        <span>CutOff<span className="brand-light"> Rehearse</span><small>NSI / CASSINI</small></span>
      </button>
      {workspace ? <>
        <nav className="geo-nav" aria-label="Geographic navigation">
          <button onClick={() => navigate('earth')}>Earth</button><ChevronRight size={13} />
          <button onClick={() => navigate('europe')}>Europe</button><ChevronRight size={13} />
          <button className="active" onClick={() => navigate('finland')}>Finland</button>
          <button className="region-button" onClick={() => navigate('pirkkala')}><LocateFixed size={14} /> Pirkkala</button>
        </nav>
        <div className="header-actions"><span className={`connection ${apiState}`}><i />{apiState === 'online' ? 'API connected' : apiState === 'loading' ? 'Connecting' : 'API offline'}</span>
          <button className="icon-button" onClick={() => void fullscreen()} aria-label="Toggle fullscreen"><Maximize size={17} /></button>
        </div>
      </> : <div className="intro-header-right"><span>SPACE-ENABLED CRISIS RESPONSE</span><button onClick={() => enter(true)} disabled={!ready}>Enter the Rehearsal <span aria-hidden="true">→</span></button></div>}
    </header>

    {phase === 'intro' && <section className="intro-copy">
      <div className="eyebrow"><span /> SPACE-ENABLED CRISIS RESPONSE</div>
      <h1>CutOff<br /><em>Rehearse.</em></h1>
      <p className="intro-tagline">Rehearse the crisis<br />before it happens.</p>
      <p className="intro-description">Understand what happens when<br />critical infrastructure fails.<br />Explore how space data can strengthen<br className="desktop-break" /> crisis preparedness and protect communities.</p>
      <button className="primary" disabled={!ready} onClick={() => enter()}>{ready ? 'Explore Rehearsal' : 'Preparing Earth…'}<span className="button-mark" aria-hidden="true">→</span></button>
      <span className="intro-note">Real evidence. Clear limitations. Human decisions.</span>
    </section>}

    {phase === 'intro' && <footer className="intro-footer"><span>TEAM NSI <span className="divider">/</span> 12TH CASSINI HACKATHON</span><span className="orbit-hint"><span className="orbit-line" /> ONE PLANET. A SHARED RESPONSIBILITY.</span><span className="drag-hint">DRAG TO EXPLORE <Compass size={15} /></span></footer>}

    {workspace && <div className="workspace-ui">
      <div className="workspace-title"><span className="eyebrow">FINLAND / ENVIRONMENTAL EVIDENCE</span><h1>A rehearsal starts<br />with understanding.</h1><p>Hannes · 26–28 December 2025 · historical context</p></div>
      <div className="panel-toggles"><button className={layersOpen ? 'selected' : ''} onClick={() => { setLayersOpen(!layersOpen); if (innerWidth < 900) setInfoOpen(false); }}><Layers3 size={16} /> Layers</button><button className={infoOpen ? 'selected' : ''} onClick={() => { setInfoOpen(!infoOpen); if (innerWidth < 900) setLayersOpen(false); }}><Info size={16} /> Evidence</button></div>

      {layersOpen && <aside className="layer-panel panel" aria-label="Map layers">
        <div className="panel-heading"><h2>Layers</h2><button className="icon-button" onClick={() => setLayersOpen(false)} aria-label="Collapse layers"><ChevronLeft size={16} /></button></div>
        <VisualLayerControls mode={mode} onMode={changeMode} terrainAvailable={tokenAvailable && !terrainError} overlays={overlays} onOverlay={changeOverlay} availability={overlayAvailability} weather={weatherEvidence} />
        <div className="section-label">BASEMAP</div>
        <div className="basemap-row"><Satellite size={17} /><span><strong>Earth imagery</strong><small>{imageryName}</small></span><button className="icon-button" onClick={() => setImagery(!imagery)} aria-label={imagery ? 'Hide Earth imagery' : 'Show Earth imagery'} aria-pressed={imagery}>{imagery ? <Eye size={16} /> : <EyeOff size={16} />}</button></div>
        <div className="basemap-row"><Mountain size={17} /><span><strong>World terrain</strong><small>{terrainError ? 'Provider unavailable' : tokenAvailable ? terrain ? terrainReady ? 'Cesium ion · enabled' : 'Loading elevation…' : 'Cesium ion · optional' : 'Requires a public ion token'}</small></span><button className="switch" aria-label="Toggle world terrain" role="switch" aria-checked={terrain} disabled={!tokenAvailable} onClick={() => changeTerrain(!terrain)}><span /></button></div>
        <OverlayLayerControls overlays={overlays} onOverlay={changeOverlay} availability={overlayAvailability} weather={weatherEvidence} />
        <div className="section-label section-divider">ENVIRONMENTAL DATA <span>METADATA</span></div>
        {catalog.map(item => {
          const d = realDatasets.find(d => d.dataset_id === item.id);
          return <button key={item.id} className={`dataset-row ${selected === item.id ? 'selected' : ''}`} onClick={() => inspect(item.id)}>
            <item.icon size={16} /><span><strong>{item.name}</strong><small>{d ? `${d.status} · ${d.local_file_exists ? 'local file' : 'no local file'}` : item.note}</small></span><ChevronRight size={14} />
          </button>;
        })}
        <p className="panel-footnote">Basemap styling and lighting are visual presentation. Scientific overlays require verified backend data. Provider credits remain on the map.</p>
        <button className="text-button retry" disabled={apiState === 'loading'} onClick={() => setRefresh(x => x + 1)}><RotateCcw size={13} />{apiState === 'loading' ? 'Checking registry…' : 'Refresh availability'}</button>
      </aside>}

      {infoOpen && <aside className="info-panel panel" aria-label="Selected evidence">
        <div className="panel-heading"><h2>{overlaySelection ? 'Map evidence' : selected ? 'Dataset evidence' : 'Scenario Overview'}</h2><button className="icon-button" onClick={() => setInfoOpen(false)} aria-label="Close evidence panel"><X size={16} /></button></div>
        {overlaySelection ? <MapEvidence selection={overlaySelection} datasets={realDatasets} /> : selected ? <DatasetDetails dataset={dataset?.data_category === 'real' ? dataset : undefined} name={catalog.find(d => d.id === selected)?.name ?? selected} registryError={registryError} loading={apiState === 'loading'} /> : <>
          <div className="context-kicker">PIRKANMAA / FINLAND</div><h3>Pirkkala</h3><p className="panel-description">A local perspective on civil resilience.</p>
          <button className="area-link" title="Focus the documented scenario area; affected locations have not been established." onClick={() => navigate('pirkkala')}><LocateFixed size={15} /> Locate affected area <ArrowUpRight size={14} /></button>
          <dl className="metadata"><div><dt>Study centre</dt><dd>61.465° N, 23.645° E</dd></div><div><dt>Development radius</dt><dd>1 km · documented area</dd></div><div><dt>Weather window</dt><dd>26–28 Dec 2025 · Finland</dd></div><div><dt>Display coordinates</dt><dd>WGS 84 · EPSG:4326</dd></div></dl>
          <div className="evidence-note"><Info size={15} /><p>Historical evidence, not a forecast. The development area is not the entire municipality. Affected locations have not been established.</p></div>
          <div className="section-label section-divider">DATA CONNECTION</div>
          <p className="panel-description">{registryError || (availability ? `${realDatasets.length} real dataset entries reported by the backend.` : 'Checking the local dataset registry…')}</p>
          {apiError && <p className="muted-note">{apiError}</p>}
          {availability?.limitations.map(l => <p className="muted-note" key={l}>{l}</p>)}
          <div className="future-note"><span>REHEARSAL & AI</span><p>Simulation and AI explanations are not connected to this interface.</p></div>
        </>}
      </aside>}

      <div className="map-controls" aria-label="Map controls">
        <button onClick={() => globe.current?.north()} aria-label="Orient map north"><Compass size={20} /><small>N</small></button>
        <span /><button onClick={() => globe.current?.zoom(1)} aria-label="Zoom in"><Plus size={19} /></button><button onClick={() => globe.current?.zoom(-1)} aria-label="Zoom out"><Minus size={19} /></button>
        <span /><button onClick={() => navigate('finland')} aria-label="Reset camera to Finland"><Globe2 size={18} /></button>
      </div>

      <section className="timeline panel" aria-label="Historical observation timeline">
        <div className="timeline-top"><div><span className="timeline-title">HANNES <span>/</span> HISTORICAL OBSERVATIONS</span><p>26–28 Dec 2025 <span>Europe/Helsinki · UTC+02:00</span></p></div><span className="timeline-status">Timeline not connected</span></div>
        <div className="timeline-track"><div className="playback-controls"><button disabled aria-label="Play observations — requires observation series"><Play size={17} /></button><button disabled aria-label="Pause observations — requires observation series"><Pause size={15} /></button><button disabled aria-label="Reset observations — requires observation series"><RotateCcw size={15} /></button></div><div className="scrubber"><input type="range" min="0" max="1" value="0" disabled aria-label="Observation time — no series available" readOnly /><div className="timeline-labels"><span>26 DEC</span><span>27 DEC</span><span>28 DEC</span></div></div></div>
        <p className="timeline-footnote">Playback controls are not connected to a time series. Available station evidence can be inspected in Weather mode.</p>
      </section>
      <footer className="map-footer"><span><i /> {location} <span className="divider">/</span> {imagery ? 'IMAGERY' : 'ELLIPSOID'}</span><button onClick={() => setHelp(true)}><Keyboard size={14} /> Map guide</button><span>NSI / CASSINI</span></footer>
    </div>}

    {phase === 'flight' && <div className="flight-label"><span className="eyebrow">A CLOSER PERSPECTIVE</span><span>Earth / Europe / Finland</span><button onClick={() => enter(true)}>Finish flight <ChevronRight size={14} /></button></div>}
    {renderError && <div role="alert" className="render-error"><Globe2 size={24} /><h2>Earth could not be displayed</h2><p>{renderError}</p><button className="primary" onClick={() => window.location.reload()}>Reload</button>{!workspace && <button className="text-button" onClick={() => enter(true)}>Open evidence workspace</button>}</div>}
    {notice && <div className="toast" role="status">{notice}<button className="icon-button" onClick={() => setNotice('')} aria-label="Dismiss notification"><X size={16} /></button></div>}
    {help && <div className="dialog-backdrop" onClick={() => setHelp(false)}><section ref={guideRef} className="guide panel" role="dialog" aria-modal="true" aria-labelledby="guide-title" onClick={e => e.stopPropagation()}><div className="panel-heading"><h2 id="guide-title">Explore the map</h2><button autoFocus className="icon-button" onClick={() => setHelp(false)} aria-label="Close map guide"><X size={18} /></button></div><p>Drag to orbit. Scroll or use + / − to zoom. Right-drag to tilt. Use the compass to orient north.</p><p>Select the Pirkkala marker to inspect the documented study context. Select a dataset to inspect its source, units, timestamps and limitations.</p><p>Basemap imagery is geographic context, not historical Hannes imagery. No hazards, impacts or live observations are inferred from it.</p><button className="primary" onClick={() => setHelp(false)}><Check size={16} /> Got it</button></section></div>}
  </main>;
}

function MapEvidence({ selection, datasets }: { selection: OverlaySelection; datasets: Dataset[] }) {
  const p = selection.properties;
  const sourceId = selection.kind === 'forest' ? 'tree_cover_density' : selection.kind === 'weather' ? 'fmi_weather' : 'osm_roads';
  const source = datasets.find(d => d.dataset_id === sourceId);
  const rows: [string, string][] = selection.kind === 'forest'
    ? [['Mean tree cover', treePercentage(p) === null ? 'Unavailable' : `${treePercentage(p)!.toFixed(2)} %`], ['Reference year', String(p.tree_reference_year ?? source?.reference_year ?? 'Not documented')], ['Buffer width', typeof p.buffer_metres === 'number' ? `${p.buffer_metres} m` : 'See source metadata']]
    : selection.kind === 'weather'
      ? [['Station ID', String(p.station_id)], ['Gust', typeof p.wind_gust_mps === 'number' ? `${p.wind_gust_mps} m/s` : 'Unavailable'], ['Mean wind', typeof p.ordinary_wind_speed_mps === 'number' ? `${p.ordinary_wind_speed_mps} m/s` : 'Unavailable'], ['Observation', displayTime(typeof p.timestamp_utc === 'string' ? p.timestamp_utc : null)]]
      : [['Edge ID', String(p.edge_id ?? 'Not documented')], ['Metric length', typeof p.metric_length_m === 'number' ? `${p.metric_length_m.toFixed(1)} m` : 'Not documented']];
  const link = safeSourceUrl(source?.source_url ?? null);
  return <>
    <div className="context-kicker">{source?.provider ?? sourceId}</div><h3>{selection.title}</h3>
    <dl className="metadata">{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <div className="evidence-note"><Info size={15} /><p>{selection.kind === 'forest' ? 'Mean tree cover in source road buffers. This is not continuous forest coverage or a storm damage map. Grey means unavailable, not zero.' : selection.kind === 'weather' ? 'Historical station observation. Gust and mean wind are distinct. No heatmap or road-level wind field is inferred.' : 'Current OSM baseline geometry, not observed historical closures or verified accessibility.'}</p></div>
    {source?.limitations.map((value, i) => <p className="limitation" key={i}>{value}</p>)}
    <p className="attribution">{source?.attribution ?? source?.provider ?? sourceId}</p>
    <p className="muted-note">License: {source?.license ?? 'Not documented'}</p>
    {link && <a href={link} target="_blank" rel="noreferrer" className="source-link">Open provider source <ArrowUpRight size={14} /></a>}
  </>;
}

function DatasetDetails({ dataset: d, name, registryError, loading }: { dataset?: Dataset; name: string; registryError: string; loading: boolean }) {
  if (!d) return <><div className="context-kicker">ENVIRONMENTAL EVIDENCE</div><h3>{name}</h3><div className="empty-state"><Layers3 size={23} /><h4>{loading ? 'Checking availability' : 'Metadata unavailable'}</h4><p>{registryError || 'This dataset is not reported by the connected registry. No geographic observations are being displayed.'}</p></div><p className="muted-note">No placeholder observations or estimated values are used.</p></>;
  const source = safeSourceUrl(d.source_url);
  return <>
    <div className="context-kicker">{d.provider ?? 'PROVIDER NOT DOCUMENTED'}</div><h3>{d.name}</h3><p className="panel-description">{d.description ?? 'No description documented.'}</p>
    <div className={`dataset-status status-${d.status}`}><span />{d.status}<small>{d.validation_current ? 'Validation current' : 'Not currently validated'}</small></div>
    <dl className="metadata"><div><dt>Local file</dt><dd>{d.local_file_exists ? 'Present on backend' : 'Unavailable on backend'}</dd></div><div><dt>Map layer</dt><dd>Data endpoint pending</dd></div><div><dt>Reference year</dt><dd>{d.reference_year ?? 'Not documented'}</dd></div><div><dt>Source CRS</dt><dd>{d.crs ?? 'Not documented'}</dd></div><div><dt>Resolution</dt><dd>{d.spatial_resolution ?? 'Not documented'}</dd></div><div><dt>Units</dt><dd>{d.units ? Object.entries(d.units).map(([k, v]) => `${k}: ${v ?? 'unknown'}`).join(' · ') : 'Not documented'}</dd></div><div><dt>Observations from</dt><dd>{displayTime(d.observation_start)}</dd></div><div><dt>Observations to</dt><dd>{displayTime(d.observation_end)}</dd></div><div><dt>Retrieved</dt><dd>{displayTime(d.acquisition_timestamp)}</dd></div><div><dt>License</dt><dd>{d.license ?? 'Not documented'}</dd></div></dl>
    <div className="section-label section-divider">LIMITATIONS</div>
    {[...d.validation_errors, ...d.limitations].map((l, i) => <p className="limitation" key={i}>{l}</p>)}
    {d.limitations.length === 0 && d.validation_errors.length === 0 && <p className="muted-note">No limitations documented. Availability does not establish scientific suitability.</p>}
    {d.attribution && <p className="attribution">{d.attribution}</p>}
    {source && <a className="source-link" href={source} target="_blank" rel="noreferrer">Open provider source <ArrowUpRight size={14} /></a>}
  </>;
}
