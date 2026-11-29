"""Render entry point: seed configuration, validate artifacts, bind PORT.

Bootstrap mode exposes health only. Normal startup optionally restores the
approved bundle from a private link before offline provenance validation.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys


def seed_configuration(root=Path('/app'), seed=Path('/opt/cutoff-seed')):
    data=root/'data'
    data.mkdir(parents=True,exist_ok=True)
    for source in sorted(seed.rglob('*')):
        if not source.is_file():continue
        relative=source.relative_to(seed)
        destination=data/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists():
            # The bundle registry is authoritative; never overwrite persisted bytes.
            continue
        shutil.copy2(source,destination)


def main():
    root=Path(os.environ.get('CUTOFF_PROJECT_ROOT','/app')).resolve()
    os.chdir(root)
    seed_configuration(root)
    port=int(os.environ.get('PORT','10000'))
    if not 1<=port<=65535:raise ValueError('Invalid PORT')
    if os.environ.get('CUTOFF_BOOTSTRAP_ONLY','false').lower()=='true':
        from fastapi import FastAPI
        from fastapi.responses import JSONResponse
        import uvicorn
        bootstrap=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
        @bootstrap.get('/health')
        def health():return {'status':'bootstrap_only','application_ready':False}
        @bootstrap.api_route('/{path:path}',methods=['GET','POST','PUT','PATCH','DELETE','OPTIONS'])
        def unavailable(path:str):
            return JSONResponse(status_code=503,content={'detail':'Application artifacts have not been activated; bootstrap mode only'})
        uvicorn.run(bootstrap,host='0.0.0.0',port=port)
        return
    artifact_url=os.environ.get('CUTOFF_ARTIFACT_URL','')
    artifact_sha=os.environ.get('CUTOFF_ARTIFACT_SHA256','')
    if artifact_url or artifact_sha:
        from scripts.fetch_deployment_artifacts import fetch_and_restore
        count=fetch_and_restore(artifact_url,artifact_sha,root)
        print(f'Verified/restored {count} approved artifact files.',flush=True)
    # Fail before serving business APIs if the exact code/data generation is invalid.
    subprocess.run([sys.executable,'-m','scripts.validate_backend_artifacts'],check=True)
    os.execv(sys.executable,[sys.executable,'-m','uvicorn','backend.app.main:app',
                            '--host','0.0.0.0','--port',str(port),'--workers','1'])


if __name__=='__main__':main()
