import { useEffect, useState } from 'react';
import { get, galileoPreviewUrl } from '../api/client';
import { parseGalileoSummary, parseNavigationDatasets, parseVisibility, type GalileoSummary, type NavigationDataset, type VisibilityEpoch } from '../api/galileo';
import { displayTime } from '../api/contracts';

export default function GalileoPanel() {
  const [dataset, setDataset] = useState<'historical'|'recent'>('historical');
  const [result, setResult] = useState<{ dataset: string; summary: GalileoSummary; source: NavigationDataset; epochs: VisibilityEpoch[] } | null>(null);
  const [epoch, setEpoch] = useState(0), [error, setError] = useState('');
  useEffect(() => {
    const controller = new AbortController(); setResult(null); setError(''); setEpoch(0);
    void Promise.all([get(`/api/v1/galileo/summary?dataset_id=${dataset}`,controller.signal),get('/api/v1/galileo/datasets',controller.signal),get(`/api/v1/galileo/visibility?dataset_id=${dataset}`,controller.signal)]).then(([s,d,v]) => {
      if (controller.signal.aborted) return;
      const summary=parseGalileoSummary(s),source=parseNavigationDatasets(d).find(d => d.dataset_id===dataset),epochs=parseVisibility(v);
      if (!source || summary.dataset_id!==dataset) throw Error('Navigation identity mismatch');
      setResult({dataset,summary,source,epochs});
    }).catch(() => {if (!controller.signal.aborted) setError('Validated local Galileo analysis is unavailable. No modelled values are substituted.');});
    return () => controller.abort();
  },[dataset]);
  const current=result?.dataset===dataset?result:null;
  const selected=current?.epochs[epoch];
  const n=(v: number | undefined) => v===undefined?'Unavailable':v.toFixed(2);
  return <details className="radar-evidence"><summary>Galileo Satellite Availability</summary>
    <p className="muted-note">Predicted satellite visibility and positioning geometry calculated from genuine Galileo broadcast navigation data.</p>
    <label className="analysis-field">Navigation dataset<select value={dataset} onChange={e=>setDataset(e.target.value as 'historical'|'recent')}><option value="historical">27 December 2025 · Hannes</option><option value="recent">27 November 2026 · reference period</option></select></label>
    {error?<p role="status" className="limitation">{error}</p>:!current?<p role="status">Loading Galileo analysis…</p>:<>
      <p className="attribution">{current.source.provider} · {current.source.record_count} navigation records · {current.source.satellite_ids.length} distinct satellite IDs</p>
      <p className="muted-note">{current.source.satellite_ids.join(', ')}</p>
      <p className="muted-note">Observer: {current.summary.observer.latitude}° N, {current.summary.observer.longitude}° E; assumed ellipsoidal height {current.summary.observer.ellipsoidal_height_m} m. Elevation mask {current.summary.elevation_mask_deg}°.</p>
      <dl className="metadata"><div><dt>Predicted count min / mean / max</dt><dd>{n(current.summary.summary.predicted_visible_satellites?.minimum)} / {n(current.summary.summary.predicted_visible_satellites?.mean)} / {n(current.summary.summary.predicted_visible_satellites?.maximum)}</dd></div><div><dt>Epochs / unavailable</dt><dd>{current.summary.summary.analysed_epoch_count} / {current.summary.summary.unavailable_epoch_count}</dd></div><div><dt>Epochs with ≥4 eligible visible</dt><dd>{n(current.summary.summary.at_least_four_visible_percent)} %</dd></div><div><dt>Mean PDOP / HDOP</dt><dd>{n(current.summary.summary.PDOP?.mean)} / {n(current.summary.summary.HDOP?.mean)} (dimensionless)</dd></div></dl>
      <label className="analysis-field">Modelled epoch<select value={epoch} onChange={e=>setEpoch(Number(e.target.value))}>{current.epochs.map((e,i)=><option key={e.timestamp_utc} value={i}>{displayTime(e.timestamp_utc)}</option>)}</select></label>
      {selected && <><p className="muted-note">Predicted above mask: {selected.visible_satellites}. PDOP: {n(selected.geometry?.PDOP)}; HDOP: {n(selected.geometry?.HDOP)}.</p><table className="analysis-comparison"><caption>Eligible satellites at the selected modelled epoch</caption><thead><tr><th>ID</th><th>Azimuth °</th><th>Elevation °</th></tr></thead><tbody>{selected.satellites.map(s=><tr key={s.satellite_id}><td>{s.satellite_id}{s.predicted_visible?' ↑':''}</td><td>{n(s.azimuth_deg)}</td><td>{n(s.elevation_deg)}</td></tr>)}</tbody></table></>}
      {['skyplot','visibility','dop'].map(name=><img key={`${dataset}/${name}`} src={galileoPreviewUrl(`/api/v1/galileo/previews/${dataset}/${name}.png`)!} alt={`Modelled Galileo ${name}; broadcast ephemerides, not receiver measurements`} loading="lazy" style={{width:'100%'}} />)}
      <p className="muted-note">{current.summary.numerical_validation}</p>
      {current.summary.limitations.map((l,i)=><p key={i} className="limitation">{l}</p>)}
      <p className="muted-note">Data reuse: {current.source.redistribution_status}</p>
    </>}
    <p className="limitation">Unavailable: live receiver positioning, measured positioning accuracy, OSNMA authentication and actual EWSS reception.</p>
  </details>;
}
