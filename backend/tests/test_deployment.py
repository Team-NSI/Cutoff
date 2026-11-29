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
