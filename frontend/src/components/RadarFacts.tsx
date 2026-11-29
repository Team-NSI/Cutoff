import { useEffect, useState } from 'react';
import { get } from '../api/client';
import { isObject } from '../geospatial/visualModes';
import { displayTime } from '../api/contracts';

export default function RadarFacts({ runId }: { runId: string }) {
  const [facts,setFacts]=useState<{dates:string[];vv:number;vh:number;coverage:number}|null>(null);
  useEffect(()=>{
    const c=new AbortController();setFacts(null);
    void Promise.all([get('/api/v1/satellite/acquisitions',c.signal),get('/api/v1/satellite/summary',c.signal)]).then(([a,s])=>{
      if(c.signal.aborted)return;
      if(!isObject(a)||!Array.isArray(a.acquisitions)||!isObject(s)||s.run_id!==runId||!isObject(s.statistics)||!isObject(s.coverage))throw Error('Radar metadata unavailable');
      const dates=a.acquisitions.map(v=>isObject(v)&&typeof v.timestamp_utc==='string'?v.timestamp_utc:'');
      const vv=isObject(s.statistics.VV)&&isObject(s.statistics.VV.signed_delta_db)?s.statistics.VV.signed_delta_db.mean:null;
      const vh=isObject(s.statistics.VH)&&isObject(s.statistics.VH.signed_delta_db)?s.statistics.VH.signed_delta_db.mean:null;
      const coverage=s.coverage.valid_fraction_of_study_area;
      if(dates.length!==2||dates.some(d=>!Number.isFinite(Date.parse(d)))||typeof vv!=='number'||!Number.isFinite(vv)||typeof vh!=='number'||!Number.isFinite(vh)||typeof coverage!=='number'||!Number.isFinite(coverage))throw Error('Unsupported radar facts');
      setFacts({dates,vv,vh,coverage});
    }).catch(()=>{});
    return()=>c.abort();
  },[runId]);
  return facts?<dl className="metadata"><div><dt>Before acquisition</dt><dd>{displayTime(facts.dates[0])}</dd></div><div><dt>After acquisition</dt><dd>{displayTime(facts.dates[1])}</dd></div><div><dt>Common study coverage</dt><dd>{(facts.coverage*100).toFixed(2)} %</dd></div><div><dt>Mean signed VV / VH change</dt><dd>{facts.vv.toFixed(3)} / {facts.vh.toFixed(3)} dB</dd></div></dl>:<p className="muted-note">Acquisition dates and radar statistics are loading or unavailable.</p>;
}
