"""Isolated deployment restore fixtures; no actual application data are changed."""
import hashlib
import io
import json
from pathlib import Path
import tarfile

import pytest

from scripts.restore_deployment_artifacts import restore
from scripts.start_render import seed_configuration


def bundle(tmp_path,name='data/raw/test.txt'):
    payload=b'SYNTHETIC DEPLOYMENT TEST ONLY\n'
    record={'path':name,'size_bytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest(),
            'mtime_ns':1760000000123456789}
    archive=tmp_path/'fixture.tar.gz'
    with tarfile.open(archive,'w:gz') as t:
        for path,content in [(name,payload),('HANDOVER_BUNDLE_MANIFEST.json',json.dumps({'files':[record]}).encode())]:
            m=tarfile.TarInfo(path);m.size=len(content);t.addfile(m,io.BytesIO(content))
    return archive,hashlib.sha256(archive.read_bytes()).hexdigest(),record


def test_restore_preserves_nanoseconds_and_refuses_conflicts(tmp_path):
    archive,sha,r=bundle(tmp_path);root=tmp_path/'target'
    assert restore(archive,sha,root)==1
    p=root/r['path'];assert p.stat().st_mtime_ns==r['mtime_ns']
    assert restore(archive,sha,root)==1
    p.write_text('Existing local work')
    with pytest.raises(ValueError,match='Conflicting'):restore(archive,sha,root)
    assert p.read_text()=='Existing local work'


@pytest.mark.parametrize('path',['../outside','data/raw/../../outside','backend/app/main.py'])
def test_restore_refuses_unsafe_or_unexpected_members(tmp_path,path):
    archive,sha,_=bundle(tmp_path,path)
    with pytest.raises(ValueError):restore(archive,sha,tmp_path/'target')
    assert not (tmp_path/'outside').exists()


def test_bad_archive_checksum_changes_nothing(tmp_path):
    archive,_,_=bundle(tmp_path);root=tmp_path/'target'
    with pytest.raises(ValueError,match='checksum'):restore(archive,'0'*64,root)
    assert not root.exists()


def test_configuration_seed_never_overwrites_persistent_registry(tmp_path):
    seed=tmp_path/'seed';(seed/'scenarios').mkdir(parents=True)
    (seed/'manifest.json').write_text('new template')
    (seed/'scenarios/config.json').write_text('source config')
    root=tmp_path/'app';(root/'data').mkdir(parents=True)
    (root/'data/manifest.json').write_text('preserved registry')
    seed_configuration(root,seed)
    assert (root/'data/manifest.json').read_text()=='preserved registry'
    assert (root/'data/scenarios/config.json').read_text()=='source config'


def download_session(monkeypatch, payload, status=200, headers=None, failure=None):
    from scripts import fetch_deployment_artifacts as fetch
    calls=[]
    class Response:
        status_code=status
        def __init__(self): self.headers=headers or {}
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def iter_content(self,chunk_size): yield payload
    class Session:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def get(self,url,**kwargs):
            calls.append((self.trust_env,kwargs))
            if failure: raise failure
            return Response()
    monkeypatch.setattr(fetch.requests,'Session',Session)
    return calls


def test_private_download_restores_exact_bundle_without_logging_link(tmp_path,monkeypatch,capsys):
    from scripts.fetch_deployment_artifacts import fetch_and_restore
    archive,sha,r=bundle(tmp_path)
    calls=download_session(monkeypatch,archive.read_bytes())
    root=tmp_path/'restored'
    assert fetch_and_restore('https://storage.example/bundle?signature=PRIVATE_TEST_ONLY',sha,root)==1
    assert (root/r['path']).stat().st_mtime_ns==r['mtime_ns']
    assert calls==[(False,{'stream':True,'allow_redirects':False,'timeout':(10,30)})]
    captured=capsys.readouterr()
    assert 'PRIVATE_TEST_ONLY' not in captured.out+captured.err


@pytest.mark.parametrize('status,headers,limit,sha_override',[
    (302,{},None,None),(403,{},None,None),
    (200,{'Content-Length':'9999999999'},None,None),
    (200,{},1,None),(200,{},None,'0'*64),
])
def test_private_download_failures_restore_nothing(tmp_path,monkeypatch,status,headers,limit,sha_override):
    from scripts import fetch_deployment_artifacts as fetch
    archive,sha,_=bundle(tmp_path)
    download_session(monkeypatch,archive.read_bytes(),status,headers)
    if limit is not None: monkeypatch.setattr(fetch,'MAX_ARCHIVE_BYTES',limit)
    root=tmp_path/'restored'
    with pytest.raises(ValueError):
        fetch.fetch_and_restore('https://storage.example/bundle',sha_override or sha,root)
    assert not root.exists()


def test_private_download_network_error_redacts_signed_link(tmp_path,monkeypatch):
    import traceback
    from scripts import fetch_deployment_artifacts as fetch
    download_session(monkeypatch,b'',failure=fetch.requests.ConnectionError('https://storage.example?secret=PRIVATE_TEST_ONLY'))
    private_url='https://storage.example?secret=PRIVATE_TEST_ONLY'
    with pytest.raises(ValueError) as error:
        fetch.fetch_and_restore(private_url,'0'*64,tmp_path/'restored')
    assert 'PRIVATE_TEST_ONLY' not in ''.join(traceback.format_exception(error.value))


def test_private_download_deadline_restores_nothing(tmp_path,monkeypatch):
    from scripts import fetch_deployment_artifacts as fetch
    archive,sha,_=bundle(tmp_path)
    download_session(monkeypatch,archive.read_bytes())
    times=iter([0,fetch.DOWNLOAD_SECONDS+1])
    monkeypatch.setattr(fetch.time,'monotonic',lambda:next(times))
    root=tmp_path/'restored'
    with pytest.raises(ValueError,match='time limit'):
        fetch.fetch_and_restore('https://storage.example/bundle',sha,root)
    assert not root.exists()


@pytest.mark.parametrize('url,sha',[
    ('http://storage.example/bundle','0'*64),
    ('https://user:password@storage.example/bundle','0'*64),
    ('https://storage.example/bundle','missing'),
])
def test_private_download_rejects_invalid_configuration(tmp_path,url,sha):
    from scripts.fetch_deployment_artifacts import fetch_and_restore
    with pytest.raises(ValueError): fetch_and_restore(url,sha,tmp_path/'restored')


def test_render_start_restores_before_validation_and_never_in_bootstrap(tmp_path,monkeypatch):
    from scripts import start_render,fetch_deployment_artifacts
    import uvicorn
    events=[]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('CUTOFF_PROJECT_ROOT',str(tmp_path))
    monkeypatch.setenv('CUTOFF_ARTIFACT_URL','https://storage.example/bundle')
    monkeypatch.setenv('CUTOFF_ARTIFACT_SHA256','0'*64)
    monkeypatch.setattr(start_render,'seed_configuration',lambda root:None)
    monkeypatch.setattr(fetch_deployment_artifacts,'fetch_and_restore',lambda *args:events.append('restore') or 1)
    monkeypatch.setattr(start_render.subprocess,'run',lambda *args,**kwargs:events.append('validate'))
    monkeypatch.setattr(start_render.os,'execv',lambda *args:events.append('serve'))
    monkeypatch.setattr(uvicorn,'run',lambda *args,**kwargs:events.append('bootstrap'))
    monkeypatch.setenv('CUTOFF_BOOTSTRAP_ONLY','true')
    start_render.main();assert events==['bootstrap']
    events.clear();monkeypatch.setenv('CUTOFF_BOOTSTRAP_ONLY','false')
    start_render.main();assert events==['restore','validate','serve']
