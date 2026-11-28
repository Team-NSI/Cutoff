import { Eye, EyeOff } from 'lucide-react';
import { visualModes, type OverlayId, type VisualMode, type WeatherEvidence } from '../geospatial/visualModes';
import type { OverlayControls } from '../geospatial/OverlayManager';
import { displayTime } from '../api/contracts';

export const overlayLabels: Record<OverlayId, string> = { forest: 'Tree cover by road buffer', weather: 'FMI station observations', roads: 'OSM baseline roads' };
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
    <p className="visual-mode-note" role="status">{visualModes.find(mode => mode.id === p.mode)?.description}{p.mode === 'terrain' && !p.terrainAvailable ? ' Elevation unavailable; showing the ellipsoid.' : ''}{p.mode === 'weather' && !p.availability.weather.ready ? ' No verified station observation is available for this selection; only basemap styling is shown.' : ''}{p.mode === 'environmental' && !p.availability.forest.ready ? ' No verified environmental overlay is available for this selection; only basemap styling is shown.' : ''}</p>
  </>;
}

export function OverlayLayerControls(p: Pick<Props, 'overlays' | 'onOverlay' | 'availability' | 'weather'>) {
  return <>
    <div className="section-label section-divider">OBSERVATION OVERLAYS</div>
    {(['weather', 'forest', 'roads'] as const).map(kind => <div className="overlay-control" key={kind}>
      <div className="overlay-heading"><span>{overlayLabels[kind]}</span><button className="icon-button" aria-label={`${p.overlays[kind].visible && p.availability[kind].ready ? 'Hide' : 'Show'} ${overlayLabels[kind]}`} aria-pressed={p.overlays[kind].visible && p.availability[kind].ready} disabled={!p.availability[kind].ready} onClick={() => p.onOverlay(kind, { visible: !p.overlays[kind].visible })}>{p.overlays[kind].visible && p.availability[kind].ready ? <Eye size={16} /> : <EyeOff size={16} />}</button></div>
      <small>{p.availability[kind].note}</small>
      <label className="overlay-opacity"><span>Opacity</span><input type="range" min="0" max="100" value={Math.round(p.overlays[kind].opacity * 100)} disabled={!p.availability[kind].ready || !p.overlays[kind].visible} aria-label={`${overlayLabels[kind]} opacity`} onChange={e => p.onOverlay(kind, { opacity: Number(e.target.value) / 100 })} /><output>{Math.round(p.overlays[kind].opacity * 100)}%</output></label>
    </div>)}
    {p.overlays.forest.visible && p.availability.forest.ready && <div className="overlay-legend"><span>Mean tree cover · %</span><div className="tree-cover-ramp" /><div><span>0</span><span>100</span></div><small>Copernicus 2018 · real road-buffer statistics. Grey = unavailable. Not continuous forest coverage.</small></div>}
    {p.overlays.weather.visible && p.weather && <div className="weather-reading"><span>FMI · historical station {p.weather.reading.station_id}</span><strong>Gust {p.weather.reading.wind_gust_mps ?? 'unavailable'}{p.weather.reading.wind_gust_mps === null ? '' : ' m/s'}</strong><span>Mean wind {p.weather.reading.ordinary_wind_speed_mps ?? 'unavailable'}{p.weather.reading.ordinary_wind_speed_mps === null ? '' : ' m/s'}</span><small>{displayTime(p.weather.reading.timestamp_utc)}</small><small>Single-station evidence. No spatial heatmap.</small></div>}
  </>;
}
