"""Quantitative masking, local reproducibility and read-only real-artifact API contracts."""
import json,socket
from pathlib import Path
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box
from fastapi.testclient import TestClient

from backend.app.geospatial.sentinel1_change import decibels,differences,corridor_observation,reproject_scene
from backend.app.geospatial.study_area import load_scenario
from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.services.satellite_service import build_satellite,verified_report,satellite_status


def test_linear_db_units_nonpositive_and_missing_values():
    values=np.array([1.,10.,0.,-1.,np.nan,np.inf]);valid=np.ones(6,dtype=bool)
    db,mask=decibels(values,valid,'LINEAR_POWER')
    assert np.allclose(db[:2],[0,10]) and mask.tolist()==[True,True,False,False,False,False]
    db,mask=decibels(np.array([-20.,0.,5.]),np.ones(3,dtype=bool),'DB')
    assert db.tolist()==[-20,0,5] and mask.all()
    with pytest.raises(ValueError,match='units'):decibels(values,valid,'UNKNOWN')


def test_joint_overlap_and_signed_and_absolute_change():
    before=np.ones((2,2,2));after=before*10
    after[1,0,1]=0
    b,a,delta,overlap=differences(before,after,np.array([[True,True],[False,True]]),np.ones((2,2),dtype=bool))
    assert overlap.tolist()==[[True,False],[False,True]]
    assert np.allclose(delta[:,overlap],10) and np.isnan(delta[:,~overlap]).all()
    _,_,reverse,_=differences(after,before,np.ones((2,2),dtype=bool),np.ones((2,2),dtype=bool))
    assert np.allclose(reverse[:,overlap],-10)
    with pytest.raises(ValueError,match='grid'):differences(before,after[:,:1],True,True)


def test_corridor_keeps_unavailable_and_coverage_denominator():
    delta=np.array([[[1.,2.],[3.,4.]],[[2.,4.],[6.,8.]]]);valid=np.array([[True,False],[True,True]])
    value=corridor_observation(box(0,0,2,2),0,delta,valid,from_origin(0,2,1,1),np.ones((2,2),bool))
    assert value['sampled_corridor_pixels']==4 and value['valid_overlap_pixels']==3
    assert value['valid_coverage_fraction']==.75 and value['VV_delta_db']['mean']==pytest.approx(8/3)
    empty=corridor_observation(box(10,10,11,11),0,delta,valid,from_origin(0,2,1,1),np.ones((2,2),bool))
    assert not empty['data_available'] and empty['valid_coverage_fraction'] is None
    assert empty['VV_delta_db']['mean'] is None


def test_reprojection_invalid_source_does_not_become_zero(tmp_path):
    from backend.app.services.sentinel1_crs_acquisition import corrected_request
    from rasterio.transform import from_bounds
    area=load_scenario().study_area;bounds=corrected_request('before',area)['input']['bounds']['bbox']
    path=tmp_path/'isolated_test_raster.tif';data=np.ones((3,200,200),dtype='float32')
    data[0]=2;data[1]=4;data[:,95:105,95:105]=0
    with rasterio.open(path,'w',driver='GTiff',width=200,height=200,count=3,dtype='float32',crs=32634,transform=from_bounds(*bounds,200,200)) as out:out.write(data)
    result,valid,transform,aoi=reproject_scene(path,area)
    assert np.allclose(result[0][valid],2) and np.allclose(result[1][valid],4)
    assert np.isnan(result[:,~valid]).all() and (aoi&~valid).any()


def test_real_pipeline_reuses_files_and_makes_no_network_requests(monkeypatch):
    def blocked(*args,**kwargs):raise AssertionError('Local analysis must not connect to a network')
    monkeypatch.setattr(socket.socket,'connect',blocked);monkeypatch.setattr(socket,'create_connection',blocked)
    report,reused=build_satellite(Settings(_env_file=None))
    # First execution during development can publish a new code generation; the second must reuse it.
    paths=[Path(Settings(_env_file=None).project_root/p) for p in report['artifacts']]
    snapshots={p:(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}
    second,reused=build_satellite(Settings(_env_file=None))
    assert reused and second==report
    assert all((p.read_bytes(),p.stat().st_mtime_ns)==snapshots[p] for p in paths)
    assert report['coverage']['valid_overlap_pixels']>0 and report['roads']['total']==209
    assert report['roads']['with_valid_radar']+report['roads']['without_valid_radar']==209


def test_actual_satellite_api_serialization_layers_and_optional_status():
    settings=Settings(_env_file=None)
    with TestClient(create_app(settings)) as client:
        for path in ['status','acquisitions','summary','layers?limit=2']:
            response=client.get('/api/v1/satellite/'+path)
            assert response.status_code==200
            text=json.dumps(response.json(),allow_nan=False)
            assert f'"{settings.project_root}' not in text
        summary=client.get('/api/v1/satellite/summary').json()
        for preview in summary['previews']:
            response=client.get(preview['url']);assert response.status_code==200 and response.headers['content-type']=='image/png'
        layer=client.get('/api/v1/satellite/layers?limit=2').json()
        assert len(layer['features'])==2 and layer['coordinate_convention'].startswith('EPSG:4326')
        assert layer['total']==209 and summary['exploratory_only']
        assert client.get('/api/v1/satellite/layers?limit=0').status_code==422
        assert client.get('/api/v1/satellite/previews/unknown.png').status_code==422
        status=client.get('/api/v1/status').json()
        assert status['capabilities']['satellite_observations']['demonstration_ready']
        assert not status['capabilities']['galileo_receiver_evidence']['data_available']


def test_missing_satellite_data_does_not_break_core_health(tmp_path):
    settings=Settings(_env_file=None,project_root=tmp_path)
    with TestClient(create_app(settings)) as client:
        assert client.get('/health').status_code==200
        value=client.get('/api/v1/satellite/status').json()
        assert value['software_implemented'] and not value['analysis_ready']
        assert client.get('/api/v1/satellite/summary').status_code==503
