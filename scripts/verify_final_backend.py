"""Final loopback HTTP workflow, contract checks and repeated persisted-result timings.

Requires an operator-started server; never starts acquisition, changes reviews or selects disruptions.
"""
import argparse,hashlib,json,platform,statistics,time
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from shapely.geometry import shape
from scripts.verify_backend_integration import run_baseline_workflow


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',default='http://127.0.0.1:8000')
    parser.add_argument('--output-root',default='data/results/integration')
    args=parser.parse_args();url=urlparse(args.base_url)
    if url.scheme!='http' or url.hostname not in ['127.0.0.1','localhost'] or url.username or url.password:raise ValueError('Loopback HTTP only')
    session=requests.Session();session.trust_env=False
    examples=[];timings=[];geometry_count=0
    def request(method,path,**kwargs):
        nonlocal geometry_count
        headers={'Origin':'http://localhost:5173',**kwargs.pop('headers',{})}
        started=time.perf_counter();response=session.request(method,args.base_url+path,headers=headers,timeout=(5,90),**kwargs)
        elapsed=time.perf_counter()-started
        media=response.headers.get('content-type','')
        value=None
        if 'json' in media:
            value=response.json();text=json.dumps(value,allow_nan=False)
            assert '/Users/' not in text and '/opt/anaconda' not in text
            if isinstance(value,dict) and value.get('type')=='FeatureCollection':
                for feature in value['features']:
                    if feature.get('geometry') is None:continue
                    geometry=shape(feature['geometry']);assert geometry.is_valid and not geometry.is_empty
                    west,south,east,north=geometry.bounds;assert -180<=west<=east<=180 and -90<=south<=north<=90
                    geometry_count+=1
        elif media.startswith('image/'):
            assert response.content.startswith(b'\x89PNG\r\n\x1a\n')
            value={'binary_bytes':len(response.content),'sha256':hashlib.sha256(response.content).hexdigest()}
        elif response.content:value=response.text
        examples.append({'method':method,'path':path,'query':kwargs.get('params',{}),'request_body':kwargs.get('json'),
            'origin':headers['Origin'],'status_code':response.status_code,'content_type':media,
            'allow_origin':response.headers.get('access-control-allow-origin'),'response':value,'http_seconds':elapsed})
        timings.append({'method':method,'path':path,'query':kwargs.get('params',{}),'seconds':elapsed,'bytes':len(response.content)})
        return response
    def call(method,path,expected=200,**kwargs):
        response=request(method,path,**kwargs)
        assert response.status_code==expected,(method,path,response.status_code)
        return response.json() if 'json' in response.headers.get('content-type','') else response
    result=run_baseline_workflow(request)
    sid=result['simulation_id'];iid=result['impact_id'];pid=result['plan_id'];fid=result['facility_id']
    for path in ['/api/v1/health','/api/v1/datasets','/api/v1/datasets/osm_roads','/api/v1/preprocessing/report',
                 '/api/v1/network/edges?limit=5000','/api/v1/network/population-associations?limit=5000',
                 '/api/v1/exposure/layers?limit=5000','/api/v1/satellite/status','/api/v1/satellite/acquisitions',
                 '/api/v1/simulations/'+sid,'/api/v1/impact/'+iid,'/api/v1/preparedness/plans/'+pid]:call('GET',path)
    satellite=call('GET','/api/v1/satellite/summary')
    acquired=next(e['response']['acquisitions'] for e in examples if e['path']=='/api/v1/satellite/acquisitions')
    assert satellite['scenario_id']==result['scenario_id']
    assert satellite['acquisition_ids']==[scene['product_id'] for scene in acquired]
    assert all(scene['relative_orbit']==153 and scene['orbit_direction']=='descending' for scene in acquired)
    layer=call('GET','/api/v1/satellite/layers?limit=5000')
    assert len(layer['features'])==layer['total']==satellite['roads']['total']
    for feature in layer['features']:assert feature['properties']['source_acquisition_ids']==satellite['acquisition_ids']
    for preview in satellite['previews']:call('GET',preview['url'])
    route_body={'simulation_id':sid,'origin_node_id':result['origin_node_id'],'facility_id':fid,'purpose':'authority_assessment'}
    call('POST','/api/v1/safehaven/accessibility',json=route_body)
    call('GET','/api/v1/satellite/layers?limit=0',expected=422)
    call('GET','/api/v1/satellite/previews/unknown.png',expected=422)
    call('GET','/api/v1/safehaven/facilities/facility_'+'0'*24,expected=404)
    call('POST','/api/v1/safehaven/alerts/preview',expected=404,json={'simulation_id':sid,'plan_id':'plan_'+'0'*32})
    origins=['http://localhost:5173','http://127.0.0.1:5173','http://localhost:3000','http://127.0.0.1:3000']
    for origin in origins:
        preflight=request('OPTIONS','/api/v1/simulations',headers={'Origin':origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
        assert preflight.status_code==200 and preflight.headers['access-control-allow-origin']==origin
        assert 'access-control-allow-credentials' not in preflight.headers
    denied=request('OPTIONS','/api/v1/simulations',headers={'Origin':'https://unapproved.example','Access-Control-Request-Method':'POST'})
    assert denied.status_code==400 and 'access-control-allow-origin' not in denied.headers
    spec=call('GET','/openapi.json')
    assert spec==json.loads(Path('docs/openapi.json').read_text()),'Exported OpenAPI differs from actual server'
    def previous_body(path):return next(e['request_body'] for e in examples if e['method']=='POST' and e['path']==path and e['status_code']==200)
    operations=[('health','GET','/health',None),('aggregate_status','GET','/api/v1/status',None),('scenarios','GET','/api/v1/scenarios',None),
        ('exposure_summary','GET','/api/v1/exposure/summary',None),('exposure_layers_2','GET','/api/v1/exposure/layers?limit=2',None),
        ('satellite_summary','GET','/api/v1/satellite/summary',None),('satellite_preview','GET',satellite['previews'][0]['url'],None),
        ('satellite_roads_2','GET','/api/v1/satellite/layers?limit=2',None),('simulation_persisted_POST','POST','/api/v1/simulations',previous_body('/api/v1/simulations')),
        ('impact_persisted_POST','POST','/api/v1/impact',previous_body('/api/v1/impact')),('preparedness_persisted_POST','POST','/api/v1/preparedness/plans',previous_body('/api/v1/preparedness/plans')),
        ('public_facilities','GET','/api/v1/safehaven/facilities',None),('conditional_route','POST','/api/v1/safehaven/route',route_body),
        ('exercise_preview','POST','/api/v1/safehaven/alerts/preview',previous_body('/api/v1/safehaven/alerts/preview'))]
    performance=[]
    for name,method,path,body in operations:
        first=next((t['seconds'] for t in timings if t['method']==method and t['path']==path),None)
        samples=[]
        for _ in range(3):
            call(method,path,**({'json':body} if body else {}));samples.append(timings[-1]['seconds'])
        performance.append({'operation':name,'first_observed_http_seconds':first,'repeated_http_seconds':samples,
            'repeated_median_seconds':statistics.median(samples),'repeated_min_seconds':min(samples),'repeated_max_seconds':max(samples)})
    output=Path(args.output_root)/('phase12_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));output.mkdir(parents=True,exist_ok=False)
    result={k:v for k,v in result.items() if k!='api_examples'}
    result.update(satellite=satellite,actual_http_request_count=len(examples),geometries_checked=geometry_count,
        verification_transport='actual_uvicorn_loopback_http',frontend_rendering_verified=False,
        performance_context={'python':platform.python_version(),'platform':platform.platform(),'base_url':args.base_url,
            'client':'requests Session, trust_env=False; perf_counter around request; includes transfer but not subsequent JSON parsing',
            'repeats':3,'post_semantics':'Identical persisted deterministic requests; not fresh cold analytical generation'})
    for name,value in [('api_examples.json',examples),('readiness.json',result),('performance.json',performance),('openapi.json',spec)]:
        (output/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'output_directory':str(output),'actual_http_requests':len(examples),'geometries_checked':geometry_count,
        'scenario_id':result['scenario_id'],'simulation_id':sid,'impact_id':iid,'plan_id':pid,'satellite_run_id':satellite['run_id']},indent=2))

if __name__=='__main__':main()
