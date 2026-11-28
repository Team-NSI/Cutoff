"""Approved-pair request validation and durable paid-request safeguards, offline."""
import io
import json
import tarfile
from unittest.mock import Mock

import pytest
import requests
from shapely.geometry import mapping

from backend.app.config import Settings
from backend.app.geospatial.study_area import load_scenario
from backend.app.services.sentinel1_acquisition import (APPROVED, acquire_pair, acquisition_request,
    unpack_response, verify_catalog, verify_scene_metadata)
from scripts.check_sentinel1_catalog import ProviderError


def feature(label,area):
    stamp,product=APPROVED[label]
    return {'id':product,'geometry':mapping(area.geometry('EPSG:4326')),'properties':{
        'datetime':stamp,'platform':'sentinel-1a','sar:instrument_mode':'IW','sat:orbit_state':'descending',
        'sat:relative_orbit':153,'sar:polarizations':['VV','VH'],'sar:product_type':'GRD'}}


def isolated_settings(tmp_path):
    settings=Settings(_env_file=None,project_root=tmp_path)
    path=tmp_path/'data/scenarios/hannes_2025.json';path.parent.mkdir(parents=True)
    path.write_text(load_scenario().model_dump_json())
    return settings


def test_request_stays_within_approved_pair_and_grid():
    area=load_scenario().study_area
    for label in APPROVED:
        value=acquisition_request(label,area)
        assert value['output']['width']==value['output']['height']==200
        data=value['input']['data'][0]
        assert data['dataFilter']['orbitDirection']=='DESCENDING'
        assert data['dataFilter']['polarization']=='DV'
        assert data['processing']['backCoeff']=='GAMMA0_TERRAIN'
        assert data['processing']['speckleFilter']=={'type':'NONE'}
        assert 'FLOAT32' in value['evalscript']
        assert 'dataMask' in value['evalscript']
        assert data['dataFilter']['timeRange']['from']==APPROVED[label][0]
    with pytest.raises(ValueError,match='Study area'):
        acquisition_request('before',area.model_copy(update={'radius_metres':1500}))


@pytest.mark.parametrize('field,value',[('sat:relative_orbit',160),('sat:orbit_state','ascending'),('sar:polarizations',['HH','HV'])])
def test_catalog_mismatch_is_rejected(field,value):
    area=load_scenario().study_area;item=feature('before',area);item['properties'][field]=value
    with pytest.raises(ValueError,match='Catalog metadata'):
        verify_catalog(item,'before',area)


def test_returned_scene_identity_must_be_exact_and_unmixed():
    correct={'orbits':[{'tiles':[{'sentinel1ProductId':APPROVED['before'][1]}]}]}
    assert verify_scene_metadata(correct,'before')==[APPROVED['before'][1]]
    with pytest.raises(ValueError,match='scene identity'):
        verify_scene_metadata(correct,'after')
    with pytest.raises(ValueError,match='scene identity'):
        verify_scene_metadata({'orbits':[]},'before')
    correct['orbits'][0]['tiles'].append({'sentinel1ProductId':APPROVED['after'][1]})
    with pytest.raises(ValueError,match='mixed'):
        verify_scene_metadata(correct,'before')


def test_tar_members_are_not_extracted_or_allowed_to_escape(tmp_path):
    path=tmp_path/'untrusted.tar'
    with tarfile.open(path,'w') as archive:
        member=tarfile.TarInfo('../outside.txt');member.size=1;archive.addfile(member,io.BytesIO(b'x'))
    with pytest.raises(ValueError,match='Unexpected'):
        unpack_response(path,'before')
    assert not (tmp_path.parent/'outside.txt').exists()


def test_failed_paid_request_records_status_then_forbids_retry(tmp_path,monkeypatch):
    from backend.app.services import sentinel1_acquisition as module
    settings=isolated_settings(tmp_path);area=load_scenario().study_area
    monkeypatch.setattr(module,'search_catalog',lambda session,token,geometry,interval:
        ([feature('before' if interval.startswith(APPROVED['before'][0]) else 'after',area)],1))
    session=Mock();response=Mock(status_code=403,headers={})
    response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
    session.post.return_value=response
    with pytest.raises(ProviderError,match='HTTP 403'):
        acquire_pair(settings,'isolated-test-token',session)
    assert session.post.call_count==1
    root=tmp_path/'data/raw/copernicus/sentinel1/approved_descending_153_20251217_20251229'
    assert json.loads((root/'before.outcome.json').read_text())['http_status']==403
    assert not (root/'after.attempt.json').exists()
    assert 'isolated-test-token' not in ''.join(p.read_text() for p in root.glob('*.json'))
    session.reset_mock()
    with pytest.raises(ProviderError,match='automatic retry forbidden'):
        acquire_pair(settings,'isolated-test-token',session)
    session.post.assert_not_called()
