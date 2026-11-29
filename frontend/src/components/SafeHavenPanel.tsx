import { useEffect, useRef, useState } from 'react';
import { get } from '../api/client';
import { isObject } from '../geospatial/visualModes';

interface Facility { facility_id: string; name: string | null; published_category: string; emergency_designation: string; readiness: string; capacity: number | null }
export default function SafeHavenPanel({ simulationId, planId }: { simulationId: string; planId: string | null }) {
  const [facilities,setFacilities]=useState<Facility[]>([]),[nodes,setNodes]=useState<string[]>([]);
  const [facility,setFacility]=useState(''),[origin,setOrigin]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const [route,setRoute]=useState<{status:string;message:string;distance:number|null}|null>(null);
  const [warning,setWarning]=useState<{description:string;status:string}|null>(null);
  const action=useRef<AbortController|null>(null);
  useEffect(()=>{
    const c=new AbortController();setFacilities([]);setNodes([]);setRoute(null);setWarning(null);setError('');
    void Promise.all([get('/api/v1/safehaven/facilities',c.signal),get('/api/v1/network/nodes?limit=5000',c.signal)]).then(([f,n])=>{
      if(c.signal.aborted)return;
      if(!isObject(f)||!Array.isArray(f.facilities)||!f.facilities.every(v=>isObject(v)&&typeof v.facility_id==='string'&&typeof v.published_category==='string')||!isObject(n)||!Array.isArray(n.features))throw Error('Unsupported facilities');
      setFacilities(f.facilities as Facility[]);
      setNodes(n.features.flatMap(v=>isObject(v)&&isObject(v.properties)&&typeof v.properties.node_id==='string'?[v.properties.node_id]:[]));
    }).catch(()=>{if(!c.signal.aborted)setError('Public facility or road-node evidence is unavailable.');});
    return()=>{c.abort();action.current?.abort();};
  },[simulationId]);
  useEffect(()=>{action.current?.abort();setRoute(null);setWarning(null);setError('');setBusy(false);},[facility,origin,simulationId,planId]);
  async function assess(warn=false){
    action.current?.abort();const c=new AbortController();action.current=c;setBusy(true);setError('');
    try{
      if(warn){
        if(!planId)return;
        const v=await get('/api/v1/safehaven/alerts/preview',c.signal,{simulation_id:simulationId,plan_id:planId});
        if(!isObject(v)||v.transmitted!==false||v.received_from_satellite!==false||v.official_public_warning!==false||v.status!=='Exercise'||typeof v.description!=='string')throw Error('Unsupported preview');
        if(!c.signal.aborted)setWarning({description:v.description,status:v.status});
      }else{
        const v=await get('/api/v1/safehaven/route',c.signal,{simulation_id:simulationId,origin_node_id:origin,facility_id:facility,direction:'outbound',routing_mode:'existing_road_network_permissions_unverified',purpose:'authority_assessment'});
        if(!isObject(v)||v.simulation_id!==simulationId||typeof v.status!=='string'||typeof v.message!=='string')throw Error('Unsupported route');
        const scenario=isObject(v.comparison)&&isObject(v.comparison.scenario)?v.comparison.scenario:null;
        if(!c.signal.aborted)setRoute({status:v.status,message:v.message,distance:scenario&&typeof scenario.distance_m==='number'?scenario.distance_m:null});
      }
    }catch{if(!c.signal.aborted)setError('This conditional assessment is unavailable for the current selections.');}
    finally{if(!c.signal.aborted)setBusy(false);}
  }
  return <details className="radar-evidence"><summary>Public facilities and conditional routing</summary>
    <p className="limitation">Public listings are not verified emergency shelters. Opening, readiness, capacity, entrances and travel permissions remain unverified.</p>
    <label className="analysis-field">Public facility<select value={facility} onChange={e=>setFacility(e.target.value)}><option value="">Select a source-listed facility</option>{facilities.map(f=><option key={f.facility_id} value={f.facility_id}>{f.name??f.published_category}</option>)}</select></label>
    {facility&&<p className="muted-note">Published category: {facilities.find(f=>f.facility_id===facility)?.published_category}. Emergency designation: {facilities.find(f=>f.facility_id===facility)?.emergency_designation}; readiness: {facilities.find(f=>f.facility_id===facility)?.readiness}; capacity: {facilities.find(f=>f.facility_id===facility)?.capacity??'Unknown'}.</p>}
    <label className="analysis-field">Analytical origin road node<select value={origin} onChange={e=>setOrigin(e.target.value)}><option value="">Select an existing road node</option>{nodes.map(n=><option key={n} value={n}>{n}</option>)}</select></label>
    <button className="area-link" disabled={!facility||!origin||busy} onClick={()=>void assess()}>Assess conditional outbound route</button>
    {route&&<><p className="muted-note">{route.status.replaceAll('_',' ')}: {route.message}</p>{route.distance!==null&&<p className="muted-note">Modelled road distance: {route.distance.toFixed(1)} m. No safety or civilian travel recommendation is established.</p>}</>}
    {planId&&<button className="area-link" disabled={busy} onClick={()=>void assess(true)}>Generate local warning exercise preview</button>}
    {warning&&<><h4>EXERCISE ONLY · NOT TRANSMITTED</h4><p className="muted-note">{warning.description}</p><p className="limitation">Not official, not satellite-received, not an operational evacuation instruction.</p></>}
    {error&&<p role="status" className="limitation">{error}</p>}
  </details>;
}
