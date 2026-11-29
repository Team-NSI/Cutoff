"""Actual loopback HTTP baseline plus Galileo/frontend checks; no acquisitions or approvals."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

import requests
from scripts.verify_backend_integration import run_baseline_workflow
from backend.app.config import Settings
from backend.app.services.galileo_analysis_service import report


def main():
    session=requests.Session();session.trust_env=False;checks=[]
    base='http://127.0.0.1:8000';origin='http://127.0.0.1:5173'
    def request(method,path,**kwargs):
        headers={'Origin':origin,**kwargs.pop('headers',{})}
        r=session.request(method,base+path,headers=headers,timeout=(5,90),**kwargs)
        checks.append({'method':method,'path':path,'status':r.status_code})
        if r.headers.get('content-type','').startswith('application/json'):
            json.dumps(r.json(),allow_nan=False)
            assert '/Users/' not in r.text
        assert r.headers.get('access-control-allow-origin')==origin
        return r
    baseline=run_baseline_workflow(request,cors_origin=origin)
    for path in ['/openapi.json','/api/v1/galileo/status','/api/v1/galileo/datasets','/api/v1/galileo/previews','/api/v1/satellite/acquisitions','/api/v1/satellite/summary','/api/v1/satellite/layers?limit=5000']:
        r=request('GET',path);assert r.status_code==200
        if path=='/openapi.json':assert r.json()==json.loads(Path('docs/openapi.json').read_text())
    summaries={}
    for dataset in ['historical','recent']:
        for endpoint in ['summary','visibility','geometry']:
            r=request('GET',f'/api/v1/galileo/{endpoint}?dataset_id={dataset}');assert r.status_code==200
            if endpoint=='summary':summaries[dataset]=r.json()['summary']
        for name in ['skyplot','visibility','dop']:
            r=request('GET',f'/api/v1/galileo/previews/{dataset}/{name}.png')
            assert r.status_code==200 and r.content.startswith(b'\x89PNG')
    satellite=request('GET','/api/v1/satellite/summary').json()
    for p in satellite['previews']:
        r=request('GET',p['url']);assert r.status_code==200 and r.content.startswith(b'\x89PNG')
    assert request('GET','/api/v1/galileo/summary?dataset_id=unknown').status_code==422
    assert request('GET','/api/v1/galileo/visibility?limit=0').status_code==422
    frontend=[]
    for path in ['/','/src/main.tsx','/src/App.tsx','/src/components/GalileoPanel.tsx','/src/components/SafeHavenPanel.tsx','/navigation/municipalities.json']:
        r=session.get(origin+path,timeout=30);assert r.status_code==200
        frontend.append({'path':path,'status':r.status_code,'bytes':len(r.content)})
    root=Path('data/results/integration')/('phase14_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));root.mkdir(parents=True)
    data={'backend_http_checks':checks,'frontend_http_checks':frontend,'backend_http_check_count':len(checks),
          'frontend_http_check_count':len(frontend),'galileo_summaries':summaries,
          'workflow':{k:v for k,v in baseline.items() if k not in ['api_examples','capability_status']},
          'browser_evidence':'Native Chrome rendered globe/workspace and actual dataset availability; further AX inspection timed out. Complete browser workflow/console verification not established.'}
    (root/'http_verification.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    (root/'api_examples.json').write_text(json.dumps(baseline['api_examples'],indent=2,allow_nan=False)+'\n')
    print(json.dumps({'output_directory':str(root),'backend_checks':len(checks),'frontend_checks':len(frontend),'workflow_ids':{k:baseline[k] for k in ['simulation_id','impact_id','plan_id']}}))


if __name__=='__main__':main()
