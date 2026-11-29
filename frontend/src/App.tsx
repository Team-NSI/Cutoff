import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowUpRight, Check, ChevronLeft, ChevronRight, Compass,
  Eye, EyeOff, Globe2, Info, Layers3, Maximize, Minus, Mountain,
  Plus, RotateCcw, Satellite, Wind, X, Keyboard, CirclePlay,
} from 'lucide-react';
import type { Destination, GlobeHandle } from './components/Globe';
import { displayTime, safeSourceUrl, type Dataset } from './api/contracts';
import VisualLayerControls, { OverlayLayerControls, type OverlayAvailability } from './components/VisualLayerControls';
import { stationLocation, treePercentage, type GeographicPage, type GeographicFeature, type OverlayId, type VisualMode } from './geospatial/visualModes';
import type { OverlayControls, OverlaySelection, OverlayFocus } from './geospatial/OverlayManager';
import { useBackendEvidence } from './api/useBackendEvidence';
import type { Municipality, Scenario } from './api/analysis';
import { activeIonToken } from './geospatial/mapProviders';
import { higherExposurePage } from './api/vulnerability';
import LocationSelector from './components/LocationSelector';
import ScenarioOverview, { type InformationPerspective } from './components/ScenarioOverview';
import StormVideoDialog from './components/StormVideoDialog';
import WeatherGlobeControls from './components/WeatherGlobeControls';
import { useWeatherGlobe } from './geospatial/useWeatherGlobe';
import { areaNotices, featureBounds, type AreaNotice } from './geospatial/areaNotices';
import type { PreviewScene } from './dev/RehearsalPreview';
import { roadSampleBounds } from './geospatial/geometryBounds';
import VulnerableAreasMenu from './components/VulnerableAreasMenu';

const Globe = lazy(() => import('./components/Globe'));
const RehearsalPreview = lazy(() => import('./dev/RehearsalPreview'));

const catalog = [
  { id: 'fmi_weather', name: 'Weather observations', note: 'FMI · historical measurements', icon: Wind },
  { id: 'tree_cover_density', name: 'Tree cover density', note: 'Copernicus · environmental context', icon: Layers3 },
  { id: 'ghsl_population', name: 'Residential population', note: 'GHSL · modelled baseline', icon: Layers3 },
  { id: 'luke_forest', name: 'Forest height', note: 'Luke · optional context', icon: Layers3 },
  { id: 'osm_roads', name: 'Road network', note: 'OpenStreetMap · source network', icon: Layers3 },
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
  const weatherGlobe = useWeatherGlobe(mode === 'weather' && imagery);
  const weatherRaster = useMemo(() => weatherGlobe.product && weatherGlobe.time ? { product: weatherGlobe.product, time: weatherGlobe.time, opacity: weatherGlobe.opacity } : null, [weatherGlobe.product, weatherGlobe.time, weatherGlobe.opacity]);
  const [overlays, setOverlays] = useState<OverlayControls>({ power: { visible: false, opacity: .9 }, exposure: { visible: false, opacity: .85 }, weather: { visible: false, opacity: 0.9 }, forest: { visible: false, opacity: 0.65 }, roads: { visible: false, opacity: 0.8 } });
  const [overlaySelection, setOverlaySelection] = useState<OverlaySelection | null>(null);
  const [overlayFocus, setOverlayFocus] = useState<OverlayFocus | null>(null);
  const [overlayFailures, setOverlayFailures] = useState<{ scope: string; kinds: OverlayId[] }>({ scope: '', kinds: [] });
  const [terrain, setTerrain] = useState(false);
  const [terrainReady, setTerrainReady] = useState(false);
  const [terrainError, setTerrainError] = useState(false);
  const [layersOpen, setLayersOpen] = useState(() => !matchMedia('(max-width:899px)').matches);
  const [infoOpen, setInfoOpen] = useState(true);
  const [perspective, setPerspective] = useState<InformationPerspective>('historical');
  const [help, setHelp] = useState(false);
  const [filmOpen, setFilmOpen] = useState(false);
  const filmTrigger = useRef<HTMLButtonElement>(null);
  const [location, setLocation] = useState('Earth');
  const [selected, setSelected] = useState<string | null>(null);
  const [refresh, setRefresh] = useState(0);
  const [municipality, setMunicipality] = useState<Municipality | null>(null);
  const [previewCity, setPreviewCity] = useState<Municipality | null>(null);
  const [preview, setPreview] = useState<PreviewScene | null>(null);
  const previewScene = preview?.cityId === previewCity?.id ? preview : null;
  const receivePreview = useCallback((scene: PreviewScene) => setPreview(scene), []);
  const framePreview = useCallback((bounds: [number, number, number, number]) => globe.current?.flyToArea(bounds), []);
  const exerciseAtmosphere = useMemo(() => previewScene?.atmosphere && previewCity ? { bounds: previewCity.bounds, paused: previewScene.paused } : null, [previewScene, previewCity]);
  const backend = useBackendEvidence(municipality, refresh);
  const availability = backend.availability;
  const [exerciseMap, setExerciseMap] = useState<{ scope: string; page: GeographicPage | null } | null>(null);
  const showExerciseRoads = useCallback((scope: string, page: GeographicPage | null) => setExerciseMap({ scope, page }), []);
  const forestData = previewCity ? null : backend.evidence.forest;
  const exposureData = useMemo(() => previewCity ? previewScene?.exposure ?? null : higherExposurePage(forestData, backend.evidence.exposure), [previewCity, previewScene, forestData, backend.evidence.exposure]);
  const roadData = previewCity ? previewScene?.roads ?? null : (exerciseMap?.scope === backend.scope ? exerciseMap.page : null) ?? backend.evidence.roads;
  const notices = useMemo(() => areaNotices(exposureData, roadData, !!previewCity, previewScene?.power ?? null), [exposureData, roadData, previewCity, previewScene]);
  const weatherEvidence = previewCity ? null : backend.evidence.exposure?.weather ?? null;
  const powerData = previewCity ? previewScene?.power ?? null : null;
  const registryError = 'Dataset details are currently unavailable. Please try refreshing later.';
  const [notice, setNotice] = useState('');
  const guideRef = useRef<HTMLElement>(null);
  const ionEnabled = Boolean(activeIonToken());
  const workspace = phase !== 'intro';
  const dataset = availability?.datasets.find(d => d.dataset_id === selected);
  const realDatasets = availability?.datasets.filter(d => d.data_category === 'real') ?? [];
  const weatherPosition = stationLocation(availability?.datasets.find(d => d.dataset_id === 'fmi_weather'), weatherEvidence?.reading.station_id);
  const longitude = weatherPosition?.[0], latitude = weatherPosition?.[1];
  const overlayData = useMemo(() => ({ power: powerData, exposure: exposureData, forest: forestData, roads: roadData, weather: weatherEvidence && longitude !== undefined && latitude !== undefined ? { reading: weatherEvidence.reading, position: [longitude, latitude] as [number, number] } : null }), [powerData, exposureData, forestData, roadData, weatherEvidence, longitude, latitude]);

  const overlayAvailability = useMemo<Record<OverlayId, OverlayAvailability>>(() => {
    const unavailable = backend.scenario ? 'Evidence is currently unavailable for this study' : 'Choose an available analytical study';
    const failed = (kind: OverlayId) => overlayFailures.scope === backend.scope && overlayFailures.kinds.includes(kind);
    const fReady = !!forestData?.features.some(f => treePercentage(f.properties) !== null);
    if (previewCity) return {
      power: { ready: !!powerData?.features.length && !failed('power'), note: failed('power') ? 'The source asset could not be displayed' : powerData?.features.length ? `${powerData.features.length} real OSM power asset · baseline context only` : 'No power assets in this bounded source extract' },
      exposure: { ready: !!exposureData?.features.length, note: 'Rehearsal preview · scenario emphasis, not a backend assessment' },
      roads: { ready: !!roadData?.features.length, note: 'Real OSM geometry · exercise assumptions shown' },
      weather: { ready: false, note: 'No historical station reading is attached to this preview' },
      forest: { ready: false, note: 'Tree-cover analysis is not included in this preview' },
    };
    return {
      power: { ready: false, note: 'No verified power-infrastructure layer is provided by this backend' },
      exposure: { ready: !!exposureData?.features.length && !failed('exposure'), note: failed('exposure') ? 'This exposure layer could not be displayed' : exposureData ? `${exposureData.features.length} of ${exposureData.total} higher-class road references shown${exposureData.total > exposureData.features.length ? ' · partial layer' : ''} · historical relative exposure` : unavailable },
      weather: { ready: !!weatherEvidence && !!weatherPosition && !failed('weather'), note: failed('weather') ? 'This layer could not be displayed' : weatherEvidence ? weatherPosition ? 'FMI · historical station observation' : 'Observation available; verified station location unavailable' : unavailable },
      forest: { ready: fReady && !failed('forest'), note: failed('forest') ? 'This layer could not be displayed' : fReady ? `Source tree-cover statistics · ${weatherEvidence?.bufferMetres ?? 'source'} m road buffers${forestData!.total > forestData!.features.length ? ' · partial layer' : ''}` : unavailable },
      roads: { ready: !!roadData?.features.length && !failed('roads'), note: failed('roads') ? 'This layer could not be displayed' : roadData?.features.length ? `Source road geometry${exerciseMap?.scope === backend.scope && exerciseMap.page ? ' · exercise assumptions shown' : ' · baseline'}${roadData.total > roadData.features.length ? ' · partial layer' : ''}` : unavailable },
    };
  }, [backend.scenario, backend.scope, exposureData, forestData, roadData, weatherEvidence, longitude, latitude, exerciseMap, overlayFailures, previewCity, powerData]);
  useEffect(() => {
    if (perspective !== 'rehearsal' && perspective !== 'vulnerability') return;
    if (!overlayAvailability.exposure.ready) return;
    setOverlays(current => ({ ...current, exposure: { ...current.exposure, visible: true } }));
  }, [perspective, exposureData, overlayAvailability.exposure.ready]);
  useEffect(() => {
    if (exerciseMap?.scope === backend.scope && exerciseMap.page) setOverlays(current => ({ ...current, roads: { ...current.roads, visible: true } }));
  }, [exerciseMap, backend.scope]);
  useEffect(() => { setOverlaySelection(null); setOverlayFocus(null); setSelected(null); }, [municipality?.id, backend.scenario?.scenario_id, backend.time, previewCity?.id]);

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
    setMunicipality(null); backend.setScenarioId('');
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
  function chooseMunicipality(value: Municipality | null) {
    setPreviewCity(null); setPreview(null);
    flightTimers.current.forEach(clearTimeout); setMunicipality(value); backend.setScenarioId(''); setPhase('workspace'); setOverlaySelection(null); setSelected(null); setInfoOpen(true);
    if (innerWidth < 900) setLayersOpen(false);
    if (value) globe.current?.flyToArea(value.bounds); else globe.current?.flyTo('finland');
  }
  function choosePreview(value: Municipality) {
    chooseMunicipality(value); setPreviewCity(value); setPerspective('rehearsal'); setMode('analytical');
    setOverlays(current => ({ ...current, power: { ...current.power, visible: true }, roads: { ...current.roads, visible: true }, exposure: { ...current.exposure, visible: true } }));
  }
  function chooseStudy(value: Scenario) {
    flightTimers.current.forEach(clearTimeout); backend.setScenarioId(value.scenario_id); setPhase('workspace'); setSelected(null); setOverlaySelection(null); setInfoOpen(true); globe.current?.flyToStudy(value.study_area);
    if (innerWidth < 900) setLayersOpen(false);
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
  function openVulnerability() {
    setPerspective('vulnerability'); setOverlaySelection(null); setSelected(null); setInfoOpen(true);
    if (innerWidth < 900) setLayersOpen(false);
  }
  function focusNotice(notice: AreaNotice) {
    const bounds = featureBounds(notice.feature);
    if (!bounds) return;
    setOverlayFocus({ kind: notice.kind === 'power' ? 'power' : notice.kind === 'exposure' ? 'exposure' : 'roads', id: String(notice.feature.properties.physical_segment_id ?? notice.feature.properties.edge_id ?? notice.feature.id) });
    setOverlays(current => ({ ...current, [notice.kind === 'exposure' ? 'exposure' : 'roads']: { ...current[notice.kind === 'exposure' ? 'exposure' : 'roads'], visible: true } }));
    globe.current?.flyToArea(bounds);
    if (innerWidth < 900) setInfoOpen(false);
  }
  function focusPower(feature: GeographicFeature) {
    const bounds = featureBounds(feature);
    if (!bounds) return;
    setOverlayFocus({ kind: 'power', id: String(feature.properties.source_element ?? feature.id) });
    setOverlays(current => ({ ...current, power: { ...current.power, visible: true } }));
    globe.current?.flyToArea(bounds);
    if (innerWidth < 900) setInfoOpen(false);
  }
  function changePerspective(value: InformationPerspective) {
    setPerspective(value);
    if (value === 'rehearsal') {
      flightTimers.current.forEach(clearTimeout); setPhase('workspace');
      if (previewScene) globe.current?.flyToArea(roadSampleBounds(previewScene.source));
      else if (municipality) globe.current?.flyToArea(municipality.bounds);
      else if (backend.scenario) globe.current?.flyToStudy(backend.scenario.study_area);
    }
  }
  function changeMode(value: VisualMode) {
    setMode(value);
    if (value === 'terrain') changeTerrain(true);
    if (value === 'weather') changeTerrain(false);
    const kind = value === 'weather' ? 'weather' : value === 'environmental' ? 'forest' : null;
    if (kind && overlayAvailability[kind].ready) setOverlays(current => ({ ...current, [kind]: { ...current[kind], visible: true } }));
  }
  function changeOverlay(kind: OverlayId, value: Partial<OverlayControls[OverlayId]>) {
    setOverlays(current => ({ ...current, [kind]: { ...current[kind], ...value } }));
  }
  function changeTerrain(enabled: boolean) { setTerrain(enabled); setTerrainError(false); if (!enabled || !terrain) setTerrainReady(false); }

  return <main className={`app phase-${phase}`}>
    <Suspense fallback={<div className="globe-loading" role="status">Preparing Earth…</div>}><Globe ref={globe} intro={phase === 'intro'} imagery={imagery} terrain={terrain} mode={mode} overlays={overlays} overlayData={overlayData} studyArea={previewCity ? null : backend.scenario?.study_area ?? null} municipality={municipality} regionLabel={municipality?.name ?? backend.scenario?.study_area.development_area ?? null} visualTest={!!previewCity}
      weatherRaster={weatherRaster} onWeatherRaster={weatherGlobe.setImageStatus} exerciseAtmosphere={exerciseAtmosphere} overlayFocus={overlayFocus}
      onReady={() => setReady(true)} onError={setRenderError} onImagery={setImageryName}
      onTerrain={ok => { setTerrainReady(ok); if (!ok) { setTerrain(false); setTerrainError(true); } }}
      onPick={() => inspect(null)} onLocation={setLocation}
      onOverlayPick={selection => { setOverlaySelection(selection); const p = selection.properties; const id = p.source_element ?? p.physical_segment_id ?? p.edge_id; if (typeof id === 'string' || typeof id === 'number') setOverlayFocus({ kind: selection.kind, id: String(id) }); setInfoOpen(true); if (innerWidth < 900) setLayersOpen(false); }}
      onOverlayError={kind => setOverlayFailures(current => ({ scope: backend.scope, kinds: [...new Set([...(current.scope === backend.scope ? current.kinds : []), kind])] }))} /></Suspense>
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
          <button className={!municipality && !backend.scenario ? 'active' : ''} onClick={() => chooseMunicipality(null)}>Finland</button>
          <LocationSelector selected={municipality} scenarios={backend.catalog?.scenarios ?? []} onSelect={chooseMunicipality} onPreview={choosePreview} />
          <VulnerableAreasMenu notices={notices} scope={`${backend.scope}:${previewCity?.id ?? ''}`} preview={!!previewCity} onFocus={focusNotice} onDetails={openVulnerability} />
          <button ref={filmTrigger} className="storm-film-trigger" aria-haspopup="dialog" aria-controls="storm-hannes-film" aria-expanded={filmOpen} title="Watch the Storm Hannes rehearsal film" onClick={() => setFilmOpen(true)}><CirclePlay size={16} /><span>Storm Hannes</span></button>
        </nav>
        <div className="header-actions">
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

    </section>}

    {phase === 'intro' && <footer className="intro-footer"><span>TEAM NSI <span className="divider">/</span> Niroj | Samir | Irina</span><span className="orbit-hint"><span className="orbit-line" /> ONE PLANET. A SHARED RESPONSIBILITY.</span><span className="drag-hint">DRAG TO EXPLORE <Compass size={15} /></span></footer>}

    {workspace && <div className={`workspace-ui without-timeline${layersOpen || infoOpen ? ' has-open-panel' : ''}`}>
      <div className="workspace-title"><span className="eyebrow">FINLAND / {previewCity ? 'REHEARSAL PREVIEW' : 'ENVIRONMENTAL EVIDENCE'}</span><h1>A rehearsal starts<br /> with understanding.</h1><p>{previewCity ? `${previewCity.name} test · real roads, simulated conditions` : backend.scenario ? `${backend.scenario.name} · historical evidence and explicit exercises` : municipality ? `${municipality.name} · geographic overview` : 'Choose a municipality to explore available evidence'}</p></div>
      <div className="panel-toggles"><button aria-expanded={layersOpen} aria-controls="map-layers-panel" className={layersOpen ? 'selected' : ''} onClick={() => { setLayersOpen(!layersOpen); if (innerWidth < 900) setInfoOpen(false); }}><Layers3 size={16} /> Layers</button><button aria-expanded={infoOpen} aria-controls="information-panel" className={infoOpen ? 'selected' : ''} onClick={() => { setInfoOpen(!infoOpen); if (innerWidth < 900) setLayersOpen(false); }}><Info size={16} /> Detailed information</button></div>

      {layersOpen && <aside id="map-layers-panel" className="layer-panel panel" aria-label="Map layers">
        <div className="panel-heading"><h2>Layers</h2><button className="icon-button" onClick={() => setLayersOpen(false)} aria-label="Collapse layers"><ChevronLeft size={16} /></button></div>
        <VisualLayerControls mode={mode} onMode={changeMode} terrainAvailable={!terrainError} overlays={overlays} onOverlay={changeOverlay} availability={overlayAvailability} weather={weatherEvidence} />
        {mode === 'weather' && <WeatherGlobeControls weather={weatherGlobe} />}
        <div className="section-label">BASEMAP</div>
        <div className="basemap-row"><Satellite size={17} /><span><strong>Earth imagery</strong><small>{imageryName}</small></span><button className="icon-button" onClick={() => setImagery(!imagery)} aria-label={imagery ? 'Hide Earth imagery' : 'Show Earth imagery'} aria-pressed={imagery}>{imagery ? <Eye size={16} /> : <EyeOff size={16} />}</button></div>
        <div className="basemap-row"><Mountain size={17} /><span><strong>World terrain</strong><small>{terrainError ? 'Provider unavailable' : terrain ? terrainReady ? `${ionEnabled ? 'Cesium ion' : 'Esri'} · enabled` : 'Loading elevation…' : `${ionEnabled ? 'Cesium ion' : 'Esri'} · optional`}</small></span><button className="switch" aria-label="Toggle world terrain" role="switch" aria-checked={terrain} onClick={() => changeTerrain(!terrain)}><span /></button></div>
        <OverlayLayerControls overlays={overlays} onOverlay={changeOverlay} availability={overlayAvailability} weather={weatherEvidence} preview={!!previewCity} />
        <div className="section-label section-divider">ENVIRONMENTAL DATA <span>METADATA</span></div>
        {catalog.map(item => {
          const d = realDatasets.find(d => d.dataset_id === item.id);
          return <button key={item.id} className={`dataset-row ${selected === item.id ? 'selected' : ''}`} onClick={() => inspect(item.id)}>
            <item.icon size={16} /><span><strong>{item.name}</strong><small>{d ? `${d.status} · ${d.local_file_exists ? 'local file' : 'no local file'}` : item.note}</small></span><ChevronRight size={14} />
          </button>;
        })}
        <p className="panel-footnote">Basemap styling is visual presentation. Scientific overlays apply only to their documented study coverage. Provider credits remain on the map.</p>
        <button className="text-button retry" disabled={backend.loading} onClick={() => setRefresh(x => x + 1)}><RotateCcw size={13} />{backend.loading ? 'Checking available evidence…' : 'Refresh availability'}</button>
      </aside>}

      <aside hidden={!infoOpen} id="information-panel" className="info-panel panel" aria-label="Detailed information">
        <div className="panel-heading"><h2>{overlaySelection ? 'Map evidence' : selected ? 'Dataset evidence' : perspective === 'vulnerability' ? 'Vulnerable areas' : perspective === 'response' ? 'Crisis response' : 'Scenario Overview'}</h2><button className="icon-button" onClick={() => setInfoOpen(false)} aria-label="Close evidence panel"><X size={16} /></button></div>
        {previewCity && RehearsalPreview && <div hidden={!!overlaySelection || !!selected}><Suspense fallback={<p className="muted-note">Preparing rehearsal…</p>}><RehearsalPreview key={previewCity.id} municipality={previewCity} perspective={perspective} onPerspective={changePerspective} onScene={receivePreview} onFrame={framePreview} onFocus={focusNotice} onPowerFocus={focusPower} onExit={() => chooseMunicipality(previewCity)} /></Suspense></div>}
        {!previewCity && <div hidden={!!overlaySelection || !!selected}><ScenarioOverview backend={backend} municipality={municipality} onStudy={chooseStudy} onRoads={showExerciseRoads} onDataset={inspect} notices={notices} onFocus={focusNotice} perspective={perspective} onPerspective={changePerspective} /></div>}
        {overlaySelection ? <><button className="text-button" onClick={() => setOverlaySelection(null)}>Back to Scenario Overview</button><MapEvidence selection={overlaySelection} datasets={realDatasets} /></> : selected ? <><button className="text-button" onClick={() => inspect(null)}>Back to Scenario Overview</button><DatasetDetails dataset={dataset?.data_category === 'real' ? dataset : undefined} name={catalog.find(d => d.id === selected)?.name ?? selected} registryError={registryError} loading={backend.loading} /></> : null}
      </aside>

      <div className="map-controls" aria-label="Map controls">
        <button onClick={() => globe.current?.north()} aria-label="Orient map north"><Compass size={20} /><small>N</small></button>
        <span /><button onClick={() => globe.current?.zoom(1)} aria-label="Zoom in"><Plus size={19} /></button><button onClick={() => globe.current?.zoom(-1)} aria-label="Zoom out"><Minus size={19} /></button>
        <span /><button onClick={() => chooseMunicipality(null)} aria-label="Reset camera to Finland"><Globe2 size={18} /></button>
      </div>

      <footer className="map-footer"><span><i /> {location} <span className="divider">/</span> {imagery ? 'IMAGERY' : 'ELLIPSOID'}</span><button onClick={() => setHelp(true)}><Keyboard size={14} /> Map guide</button><span>NSI / CASSINI</span></footer>
    </div>}

    {phase === 'flight' && <div className="flight-label"><span>Earth / Europe / Finland</span></div>}
    {renderError && <div role="alert" className="render-error"><Globe2 size={24} /><h2>Earth could not be displayed</h2><p>{renderError}</p><button className="primary" onClick={() => window.location.reload()}>Reload</button>{!workspace && <button className="text-button" onClick={() => enter(true)}>Open evidence workspace</button>}</div>}
    {notice && <div className="toast" role="status">{notice}<button className="icon-button" onClick={() => setNotice('')} aria-label="Dismiss notification"><X size={16} /></button></div>}
    {filmOpen && <StormVideoDialog onClose={() => setFilmOpen(false)} returnFocusRef={filmTrigger} />}
    {help && <div className="dialog-backdrop" onClick={() => setHelp(false)}><section ref={guideRef} className="guide panel" role="dialog" aria-modal="true" aria-labelledby="guide-title" onClick={e => e.stopPropagation()}><div className="panel-heading"><h2 id="guide-title">Explore the map</h2><button autoFocus className="icon-button" onClick={() => setHelp(false)} aria-label="Close map guide"><X size={18} /></button></div><p>Drag to orbit. Scroll or use + / − to zoom. Right-drag to tilt. Use the compass to orient north.</p><p>Search for a municipality to navigate. Select an available study to inspect its historical evidence, dataset dates and explicit what-if exercises.</p><p>Basemap imagery is geographic context. Historical observations, exploratory radar differences and hypothetical consequences are distinct; none establishes live monitoring or a validated storm prediction.</p><button className="primary" onClick={() => setHelp(false)}><Check size={16} /> Got it</button></section></div>}
  </main>;
}

function MapEvidence({ selection, datasets }: { selection: OverlaySelection; datasets: Dataset[] }) {
  const p = selection.properties;
  if (selection.kind === 'power') return <>
    <div className="context-kicker">OPENSTREETMAP / BASELINE CONTEXT</div><h3>{selection.title}</h3>
    <dl className="metadata">{(['power', 'source_element', 'location', 'operator', 'voltage'] as const).map(key => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{String(p[key] ?? 'Not documented')}</dd></div>)}</dl>
    <p className="muted-note">Source geometry only. Operating state, electricity supply connections and outage consequences are unknown. No link to nearby roads or affected population has been inferred.</p>
    <p className="attribution">© OpenStreetMap contributors · ODbL. Contemporary bounded source extract, not a historical Hannes power-network snapshot.</p>
  </>;
  if (p.synthetic_test_preview === true) return <>
    <div className="context-kicker">REHEARSAL PREVIEW / SIMULATED CONDITIONS</div><h3>{String(p.name ?? selection.title)}</h3>
    <p className="panel-description">{p.hypothetical_change_applied === true ? 'This real road is assumed unavailable in the selected exercise.' : 'Real source road geometry with illustrative scenario emphasis.'}</p>
    <p className="muted-note">This preview does not establish observed damage, actual road status or backend exposure. Map pins reference vertices of the source road.</p>
    <p className="attribution">© OpenStreetMap contributors · ODbL.</p>
  </>;
  const sourceId = selection.kind === 'forest' || selection.kind === 'exposure' ? 'tree_cover_density' : selection.kind === 'weather' ? 'fmi_weather' : 'osm_roads';
  const source = datasets.find(d => d.dataset_id === sourceId);
  const rows: [string, string][] = selection.kind === 'exposure'
    ? [['Road reference', String(p.physical_segment_id ?? 'Unavailable')], ['Relative exposure index', typeof p.exposure_index === 'number' ? `${p.exposure_index.toFixed(2)} / 100` : 'Unavailable'], ['Backend class', 'Higher relative exposure'], ['Observation', displayTime(typeof p.timestamp_utc === 'string' ? p.timestamp_utc : null)]]
    : selection.kind === 'forest'
    ? [['Mean tree cover', treePercentage(p) === null ? 'Unavailable' : `${treePercentage(p)!.toFixed(2)} %`], ['Reference year', String(p.tree_reference_year ?? source?.reference_year ?? 'Not documented')], ['Buffer width', typeof p.buffer_metres === 'number' ? `${p.buffer_metres} m` : 'See source metadata']]
    : selection.kind === 'weather'
      ? [['Station ID', String(p.station_id)], ['Gust', typeof p.wind_gust_mps === 'number' ? `${p.wind_gust_mps} m/s` : 'Unavailable'], ['Mean wind', typeof p.ordinary_wind_speed_mps === 'number' ? `${p.ordinary_wind_speed_mps} m/s` : 'Unavailable'], ['Observation', displayTime(typeof p.timestamp_utc === 'string' ? p.timestamp_utc : null)]]
      : [['Road reference', String(p.physical_segment_id ?? p.edge_id ?? 'Not documented')], ['Metric length', typeof p.metric_length_m === 'number' ? `${p.metric_length_m.toFixed(1)} m` : 'Not documented'], ...(p.hypothetical_change_applied === true ? [['Exercise assumption', String(p.hypothetical_reason ?? 'Hypothetically unavailable')]] as [string,string][] : [])];
  const link = safeSourceUrl(source?.source_url ?? null);
  return <>
    <div className="context-kicker">{source?.provider ?? sourceId}</div><h3>{selection.title}</h3>
    <dl className="metadata">{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <div className="evidence-note"><Info size={15} /><p>{selection.kind === 'exposure' ? 'Backend wind–vegetation exposure on real road geometry. The marker is a representative source vertex, not a detected obstruction. Colour is visual styling of the exposure index, not temperature or failure probability.' : selection.kind === 'forest' ? 'Mean tree cover in source road buffers. This is not continuous forest coverage or a storm damage map. Grey means unavailable, not zero.' : selection.kind === 'weather' ? 'Historical station observation. Gust and mean wind are distinct. No heatmap or road-level wind field is inferred.' : p.hypothetical_change_applied === true ? 'Explicit hypothetical road unavailability in this exercise, not observed historical damage or verified current passability.' : 'Source OSM geometry, not observed historical closures or verified accessibility.'}</p></div>
    {selection.kind === 'exposure' && <p className="attribution">FMI · Copernicus CLMS / EEA · © OpenStreetMap contributors. Source-specific terms are retained in Datasets.</p>}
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
    <dl className="metadata"><div><dt>Source file</dt><dd>{d.local_file_exists ? 'Available' : 'Unavailable'}</dd></div><div><dt>Map context</dt><dd>Limited to the source’s documented study coverage</dd></div><div><dt>Reference year</dt><dd>{d.reference_year ?? 'Not documented'}</dd></div><div><dt>Source CRS</dt><dd>{d.crs ?? 'Not documented'}</dd></div><div><dt>Resolution</dt><dd>{d.spatial_resolution ?? 'Not documented'}</dd></div><div><dt>Units</dt><dd>{d.units ? Object.entries(d.units).map(([k, v]) => `${k}: ${v ?? 'unknown'}`).join(' · ') : 'Not documented'}</dd></div><div><dt>Observations from</dt><dd>{displayTime(d.observation_start)}</dd></div><div><dt>Observations to</dt><dd>{displayTime(d.observation_end)}</dd></div><div><dt>Retrieved</dt><dd>{displayTime(d.acquisition_timestamp)}</dd></div><div><dt>License</dt><dd>{d.license ?? 'Not documented'}</dd></div></dl>
    <div className="section-label section-divider">LIMITATIONS</div>
    {d.validation_errors.length > 0 && <p className="limitation">This source has not passed the current data checks and may be unavailable for analysis.</p>}
    {d.limitations.map((l, i) => <p className="limitation" key={i}>{l}</p>)}
    {d.limitations.length === 0 && d.validation_errors.length === 0 && <p className="muted-note">No limitations documented. Availability does not establish scientific suitability.</p>}
    {d.attribution && <p className="attribution">{d.attribution}</p>}
    {source && <a className="source-link" href={source} target="_blank" rel="noreferrer">Open provider source <ArrowUpRight size={14} /></a>}
  </>;
}
