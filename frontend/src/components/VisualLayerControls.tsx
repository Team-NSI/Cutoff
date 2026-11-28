import { Eye, EyeOff } from 'lucide-react';
import { visualModes, type OverlayId, type VisualMode, type WeatherEvidence } from '../geospatial/visualModes';
import type { OverlayControls } from '../geospatial/OverlayManager';
import { displayTime } from '../api/contracts';

export const overlayLabels: Record<OverlayId, string> = { power: 'Power infrastructure context', exposure: 'Higher-exposure roads', forest: 'Tree cover by road buffer', weather: 'FMI station observations', roads: 'OSM baseline roads' };
export interface OverlayAvailability { ready: boolean; note: string }
interface Props {
  mode: VisualMode; onMode: (mode: VisualMode) => void; terrainAvailable: boolean;
  overlays: OverlayControls; onOverlay: (kind: OverlayId, value: Partial<OverlayControls[OverlayId]>) => void;
  availability: Record<OverlayId, OverlayAvailability>; weather: WeatherEvidence | null;
}

export default function VisualLayerControls(p: Props) {
  return <>
    <div className="section-label">EARTH VIEW</div>
    <div className="visual-mode-grid" role="group" aria-label="Earth visualization modes">
      {visualModes.map(mode => <button key={mode.id} aria-pressed={p.mode === mode.id} title={mode.description} onClick={() => p.onMode(mode.id)}>{mode.label}</button>)}
    </div>
    <p className="visual-mode-note" role="status">{visualModes.find(mode => mode.id === p.mode)?.description}{p.mode === 'terrain' && !p.terrainAvailable ? ' Elevation unavailable; showing the ellipsoid.' : ''}{p.mode === 'environmental' && !p.availability.forest.ready ? ' No verified environmental overlay is available for this selection; only basemap styling is shown.' : ''}</p>
  </>;
}

export function OverlayLayerControls(p: Pick<Props, 'overlays' | 'onOverlay' | 'availability' | 'weather'> & { preview?: boolean }) {
  return <>
    <div className="section-label section-divider">MAP OVERLAYS</div>
    {(['exposure', 'weather', 'forest', 'roads', 'power'] as const).map(kind => <div className="overlay-control" key={kind}>
      <div className="overlay-heading"><span>{p.preview && kind === 'exposure' ? 'Scenario emphasis' : overlayLabels[kind]}</span><button className="icon-button" aria-label={`${p.overlays[kind].visible && p.availability[kind].ready ? 'Hide' : 'Show'} ${p.preview && kind === 'exposure' ? 'Scenario emphasis' : overlayLabels[kind]}`} aria-pressed={p.overlays[kind].visible && p.availability[kind].ready} disabled={!p.availability[kind].ready} onClick={() => p.onOverlay(kind, { visible: !p.overlays[kind].visible })}>{p.overlays[kind].visible && p.availability[kind].ready ? <Eye size={16} /> : <EyeOff size={16} />}</button></div>
      <small>{p.availability[kind].note}</small>
      <label className="overlay-opacity"><span>Opacity</span><input type="range" min="0" max="100" value={Math.round(p.overlays[kind].opacity * 100)} disabled={!p.availability[kind].ready || !p.overlays[kind].visible} aria-label={`${overlayLabels[kind]} opacity`} onChange={e => p.onOverlay(kind, { opacity: Number(e.target.value) / 100 })} /><output>{Math.round(p.overlays[kind].opacity * 100)}%</output></label>
    </div>)}
    {p.preview && p.overlays.exposure.visible && p.availability.exposure.ready && <div className="overlay-legend"><small>Amber and rose highlight exercise areas on real roads. These colours are scenario assumptions, not measured exposure or temperature.</small></div>}
    {!p.preview && p.overlays.exposure.visible && p.availability.exposure.ready && <div className="overlay-legend">
      <svg width="100%" height="52" role="img" aria-label="Relative exposure legend: amber to rose shows the 0 to 100 index; markers represent backend road geometry"><defs><linearGradient id="relative-exposure-colours"><stop stopColor="#e9c48b" /><stop offset="1" stopColor="#de8b91" /></linearGradient></defs><path d="M8 12 H240" stroke="url(#relative-exposure-colours)" strokeWidth="7" /><circle cx="130" cy="12" r="5" fill="#de8b91" stroke="#10171d" strokeWidth="2" /><text x="8" y="37" fill="currentColor" fontSize="10">0</text><text x="220" y="37" fill="currentColor" fontSize="10">100</text></svg>
      <small>Relative exposure index · only the backend’s higher class is highlighted. Up to 200 markers identify representative road vertices; the loaded roads remain drawn. This is not temperature, measured damage or a continuous hazard surface.</small>
    </div>}
    {p.overlays.roads.visible && p.availability.roads.note.includes('exercise assumptions') && <div className="overlay-legend"><svg width="100%" height="28" role="img" aria-label="Dashed orange roads represent hypothetical exercise obstructions"><path d="M8 12 H70" stroke="#e7a17d" strokeWidth="4" strokeDasharray="9 6" /><text x="84" y="16" fill="currentColor" fontSize="10">Assumed obstruction</text></svg><small>Backend rehearsal result · not an observed road closure.</small></div>}
    {p.overlays.forest.visible && p.availability.forest.ready && <div className="overlay-legend"><span>Mean tree cover · %</span><div className="tree-cover-ramp" /><div><span>0</span><span>100</span></div><small>Copernicus 2018 · real road-buffer statistics. Grey = unavailable. Not continuous forest coverage.</small></div>}
    {p.overlays.weather.visible && p.weather && <div className="weather-reading"><span>FMI · historical station {p.weather.reading.station_id}</span><strong>Gust {p.weather.reading.wind_gust_mps ?? 'unavailable'}{p.weather.reading.wind_gust_mps === null ? '' : ' m/s'}</strong><span>Mean wind {p.weather.reading.ordinary_wind_speed_mps ?? 'unavailable'}{p.weather.reading.ordinary_wind_speed_mps === null ? '' : ' m/s'}</span><small>{displayTime(p.weather.reading.timestamp_utc)}</small><small>Single-station evidence. No spatial heatmap.</small></div>}
  </>;
}
