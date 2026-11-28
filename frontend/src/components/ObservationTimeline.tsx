import { useEffect, useState } from 'react';
import { Pause, Play, RotateCcw } from 'lucide-react';
import type { BackendEvidence } from '../api/useBackendEvidence';
import { displayTime } from '../api/contracts';

export default function ObservationTimeline({ backend }: { backend: BackendEvidence }) {
  const [playing, setPlaying] = useState(false);
  const times = backend.scenario?.available_weather_timestamps_utc ?? [];
  const actual = backend.time || backend.evidence.exposure?.weather.reading.timestamp_utc || '';
  const index = times.findIndex(t => Date.parse(t) === Date.parse(actual));
  const enabled = !!backend.evidence.exposure && index >= 0 && times.length > 0;
  const [draft, setDraft] = useState<number | null>(null);
  useEffect(() => { setPlaying(false); setDraft(null); }, [backend.scenario?.scenario_id]);
  useEffect(() => { if (draft === null) return; const timer = setTimeout(() => { backend.selectTime(times[draft]); setDraft(null); }, 250); return () => clearTimeout(timer); }, [draft, times, backend.selectTime]);
  useEffect(() => {
    if (!playing || backend.evidence.loading) return;
    if (!enabled || index >= times.length - 1) { setPlaying(false); return; }
    const timer = setTimeout(() => backend.selectTime(times[index + 1]), 2000);
    return () => clearTimeout(timer);
  }, [playing, index, times, backend.evidence.loading, enabled, backend.selectTime]);
  return <section className="timeline panel" aria-label="Historical observation timeline">
    <div className="timeline-top"><div><span className="timeline-title">{backend.scenario?.name ?? 'FINLAND'} <span>/</span> HISTORICAL OBSERVATIONS</span><p>{actual ? displayTime(actual) : 'Choose an available study'} <span>Stored observations · no live monitoring</span></p></div><span className="timeline-status">{backend.evidence.loading ? 'Loading observation…' : enabled ? `${index + 1} / ${times.length}` : 'Observations unavailable'}</span></div>
    <div className="timeline-track"><div className="playback-controls"><button disabled={!enabled || playing} onClick={() => { if (index === times.length - 1) backend.selectTime(times[0]); setPlaying(true); }} aria-label="Play stored observations"><Play size={17} /></button><button disabled={!playing} onClick={() => setPlaying(false)} aria-label="Pause stored observations"><Pause size={15} /></button><button disabled={!enabled} onClick={() => { setPlaying(false); backend.selectTime(times[0]); }} aria-label="Reset stored observations"><RotateCcw size={15} /></button></div><div className={`scrubber ${enabled ? 'observations-ready' : ''}`}><input type="range" min="0" max={Math.max(0,times.length - 1)} value={draft ?? Math.max(0,index)} disabled={!times.length} aria-label="Stored observation time" onChange={e => { setPlaying(false); setDraft(Number(e.target.value)); }} /><div className="timeline-labels"><span>{times.length ? displayTime(times[0]) : '—'}</span><span>{times.length ? displayTime(times[Math.floor(times.length / 2)]) : '—'}</span><span>{times.length ? displayTime(times[times.length - 1]) : '—'}</span></div></div></div>
    <p className="timeline-footnote">{backend.scenario ? 'Actual stored timestamps only; missing values are not interpolated. Rehearsal consequences are labelled separately.' : 'Choose a municipality or configured study to inspect its available historical observations.'}</p>
  </section>;
}
