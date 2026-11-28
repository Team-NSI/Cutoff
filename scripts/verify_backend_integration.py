"""Verify the existing sequential frontend workflow over real HTTP or an injected test client.

Does not choose disruptive roads, acquire data, review/approve plans or modify frontend code.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path


def run_baseline_workflow(request,api_prefix='/api/v1',cors_origin='http://localhost:5173'):
 examples=[]
 def call(method,path,body=None,params=None,headers=None,expected=200):
  kwargs={}
  if body is not None: kwargs['json']=body
  if params: kwargs['params']=params
  if headers: kwargs['headers']=headers
  response=request(method,path,**kwargs)
  if response.status_code!=expected:
   raise RuntimeError(f'{method} {path}: expected {expected}, received {response.status_code}')
  data=response.json() if response.content else None
  json.dumps(data,allow_nan=False)
  examples.append({'method':method,'path':path,'request_body':body,'query':params or {},'request_headers':headers or {},
   'status_code':response.status_code,'response':data,'response_headers':{k:v for k,v in response.headers.items() if k.lower().startswith('access-control-')}})
  return data
 health=call('GET','/health',headers={'Origin':cors_origin})
 status=call('GET',api_prefix+'/status')
 datasets=call('GET',api_prefix+'/datasets/status')
 assert health['status']=='healthy' and datasets['ready_for_analysis']
 scenarios=call('GET',api_prefix+'/scenarios')['scenarios']
 assert scenarios,'No configured scenario available'
 scenario=scenarios[0]
 exposure=call('GET',api_prefix+'/exposure/summary')
 timestamp=exposure['summary']['weather']['timestamp_utc']
 assert timestamp in scenario['available_weather_timestamps_utc']
 exposure_layer=call('GET',api_prefix+'/exposure/layers',params={'timestamp':timestamp,'limit':2})
 assert exposure_layer['timestamp_utc']==timestamp
 call('GET',api_prefix+'/exposure/timeseries',params={'limit':2})
 call('GET',api_prefix+'/preprocessing/status')
 call('GET',api_prefix+'/network/status')
 nodes=call('GET',api_prefix+'/network/nodes')
 assert nodes['features']
 origin=nodes['features'][0]['properties']['node_id']
 simulation_request={'scenario_id':scenario['scenario_id'],'scenario_type':'baseline','weather_timestamp':timestamp,
  'hypothetical_disruptions':[],'model_configuration_version':'1.0.0','route':None,
  'description':'Frontend integration baseline verification; no hypothetical road availability changes.'}
 simulation=call('POST',api_prefix+'/simulations',body=simulation_request)
 sid=simulation['simulation_id']
 assert simulation['request']['scenario_id']==scenario['scenario_id'] and simulation['baseline']==simulation['scenario']
 assert simulation['reachability_comparison']['lost_ordered_node_pairs']==0
 call('GET',api_prefix+'/simulations/'+sid+'/summary')
 roads=call('GET',api_prefix+'/simulations/'+sid+'/layers',params={'layer':'scenario_roads'})
 assert roads['type']=='FeatureCollection' and all(f['properties']['available_in_model'] for f in roads['features'])
 impact=call('POST',api_prefix+'/impact',body={'simulation_id':sid,'estimation_method':'full_cell','reference_node_ids':[],'accessibility_direction':'both','model_version':'1.0.0'})
 iid=impact['impact_id']; summary=impact['summary']
 assert summary['simulation_id']==sid and summary['scenario_id']==scenario['scenario_id']
 assert summary['full_cell']['conservation_difference']==0 and summary['indicators']['newly_lost_including_boundary_uncertain_population']==0
 call('GET',api_prefix+'/impact/'+iid+'/summary')
 cells=call('GET',api_prefix+'/impact/'+iid+'/layers',params={'limit':2})
 assert cells['impact_id']==iid
 preparedness=call('POST',api_prefix+'/preparedness/plans',body={'impact_id':iid})
 plan=preparedness['plan']; pid=plan['plan_id']
 assert plan['simulation_id']==sid and plan['impact_id']==iid and plan['scenario_id']==scenario['scenario_id']
 assert plan['human_review_status']=='draft' and preparedness['review']['status']=='draft'
 assert not any(r['priority']=='high' for r in plan['recommendations'])
 evidence=call('GET',api_prefix+'/preparedness/plans/'+pid+'/evidence')
 assert plan['evidence_package_id']==evidence['evidence_package_id']
 assert all(set(r['evidence_ids'])<={e['evidence_id'] for e in evidence['records']} for r in plan['recommendations'])
 safe=call('GET',api_prefix+'/safehaven/status')
 facilities=call('GET',api_prefix+'/safehaven/facilities')
 facility_layer=call('GET',api_prefix+'/safehaven/layers')
 route=None; facility_id=None
 if safe['routing_ready']:
  candidates=[f for f in facility_layer['features'] if f['properties']['association']['association_valid']]
  assert candidates
  facility_id=candidates[0]['properties']['facility_id']
  call('GET',api_prefix+'/safehaven/facilities/'+facility_id)
  route=call('POST',api_prefix+'/safehaven/route',body={'simulation_id':sid,'origin_node_id':origin,'facility_id':facility_id,
   'direction':'outbound','routing_mode':safe['routing_mode'],'purpose':'authority_assessment'})
  assert route['simulation_id']==sid and route['facility']['facility_id']==facility_id
  assert not route['destination_status']['verified_emergency_destination']
  assert route['destination_status']['current_readiness']=='unknown'
  assert route['comparison']['distance_difference_m']==0
 galileo=call('GET',api_prefix+'/safehaven/galileo/status')
 assert galileo['galileo_participation']=='unknown' and galileo['osnma_status']=='unavailable' and not galileo['backend_cryptographic_verification']
 preview=call('POST',api_prefix+'/safehaven/alerts/preview',body={'plan_id':pid,'simulation_id':sid})
 assert preview['plan_id']==pid and preview['simulation_id']==sid and preview['status']=='Exercise'
 assert not preview['transmitted'] and not preview['received_from_satellite'] and not preview['official_public_warning']
 # Verify explicitly documented unavailable capabilities and representative stage errors.
 call('GET',api_prefix+'/exposure/summary',params={'timestamp':'not-a-timestamp'},expected=422)
 call('GET',api_prefix+'/simulations/sim_'+'0'*32,expected=404)
 call('POST',api_prefix+'/impact',body={'simulation_id':sid,'reference_node_ids':['unknown-node']},expected=422)
 if facility_id:
  call('POST',api_prefix+'/safehaven/route',body={'simulation_id':sid,'origin_node_id':origin,'facility_id':facility_id,
   'purpose':'conditional_emergency_destination'},expected=409)
 preflight=request('OPTIONS',api_prefix+'/simulations',headers={'Origin':cors_origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
 assert preflight.status_code==200 and preflight.headers.get('access-control-allow-origin')==cors_origin
 assert 'POST' in preflight.headers.get('access-control-allow-methods','')
 examples.append({'method':'OPTIONS','path':api_prefix+'/simulations','request_headers':{'Origin':cors_origin,'Access-Control-Request-Method':'POST'},
  'status_code':preflight.status_code,'response_headers':dict(preflight.headers),'response':None})
 return {'scenario_id':scenario['scenario_id'],'timestamp_utc':timestamp,'simulation_id':sid,'impact_id':iid,'plan_id':pid,
  'facility_id':facility_id,'origin_node_id':origin,'route':route,'warning_preview_id':preview['preview_id'],
  'full_cell_population':summary['full_cell'],'area_weighted_sensitivity':summary['area_weighted_sensitivity'],
  'capability_status':status,'safehaven_status':safe,'galileo_status':galileo,'frontend_rendering_verified':False,
  'cors_origin_verified':cors_origin,'api_examples':examples}


def main():
 import requests
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--base-url',default='http://127.0.0.1:8000')
 parser.add_argument('--origin',default='http://localhost:5173')
 parser.add_argument('--output-root',default='data/results/integration')
 args=parser.parse_args()
 # This verifier deliberately talks only to an operator-started local backend.
 from urllib.parse import urlparse
 endpoint=urlparse(args.base_url)
 if endpoint.hostname not in ('127.0.0.1','localhost') or endpoint.scheme!='http' or endpoint.username or endpoint.password:
  raise ValueError('Actual server verification is restricted to loopback HTTP')
 def request(method,path,**kwargs): return requests.request(method,args.base_url.rstrip('/')+path,timeout=(5,60),**kwargs)
 result=run_baseline_workflow(request,cors_origin=args.origin)
 spec=request('GET','/openapi.json'); spec.raise_for_status()
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
 output=Path(args.output_root)/stamp; output.mkdir(parents=True,exist_ok=False)
 from backend.app.services.preprocessing_service import atomic_json
 atomic_json(output/'api_examples.json',result['api_examples'])
 atomic_json(output/'readiness.json',{k:v for k,v in result.items() if k!='api_examples'}|{
  'verification_transport':'actual_uvicorn_loopback_http','base_url':args.base_url,'frontend_rendering_verified':False})
 atomic_json(output/'openapi.json',spec.json())
 print(json.dumps({'output_directory':str(output),'verification_transport':'actual_uvicorn_loopback_http',
  'scenario_id':result['scenario_id'],'simulation_id':result['simulation_id'],'impact_id':result['impact_id'],
  'plan_id':result['plan_id'],'facility_id':result['facility_id'],'route_distance_m':result['route']['comparison']['scenario']['distance_m'] if result['route'] else None,
  'preview_id':result['warning_preview_id'],'requests_verified':len(result['api_examples'])},indent=2))


if __name__=='__main__': main()
