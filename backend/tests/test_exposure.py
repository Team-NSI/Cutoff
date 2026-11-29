"""Temporary synthetic unit fixtures only; actual integration is read-only/no-op."""
import json
import math
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from shapely.geometry import LineString
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.main import create_app
from backend.app.schemas.exposure import ExposureConfig
from backend.app.simulation.exposure_model import (exposure_score,classification_reference,classify,
    event_observations,peak_observation,evaluate_segments,summarize_exposure,sensitivity_analysis)
from backend.app.simulation.exposure_validation import validate_segment_inputs
from backend.app.services.exposure_service import (verified_context,physical_inputs,exposure_status,
    select_timestamp,run_exposure_model,read_artifact,REPORT_PATH)
from backend.app.services.network_service import verify_artifacts,network_status
from backend.app.services.dataset_service import DatasetService


@pytest.fixture
def config():
    return ExposureConfig(event_start_utc='2025-12-26T22:00:00Z',event_end_exclusive_utc='2025-12-28T22:00:00Z')


@pytest.fixture
def observation():
    return {'timestamp_utc':'2025-12-27T22:00:00Z','station_id':'101118','wind_gust_mps':20.4,
        'ordinary_wind_speed_mps':11.,'ordinary_wind_direction_deg':337.,'gust_direction_deg':None}


@pytest.fixture
def segments():
    frame=gpd.GeoDataFrame({'physical_segment_id':['unit-a','unit-b','unit-c','unit-d'],
        'metric_length_m':[10.,20.,30.,40.],'tree_mean':[0.,20.,80.,None],
        'tree_median':[0.,20.,80.,None],'tree_maximum':[0.,20.,80.,None],
        'tree_available':[True,True,True,False],'tree_valid_pixel_count':[10,10,10,0],
        'tree_valid_fraction':[1.,1.,1.,0.],'tree_footprint_fraction':[1.]*4,
        'tree_partial_coverage':[False,False,False,True],
        'height_available':[False,True,False,False],'height_availability':['unavailable','partial','unavailable','unavailable'],
        'height_valid_pixel_count':[0,2,0,0],'height_valid_fraction':[0.,.5,0.,0.],
        'height_footprint_fraction':[1.]*4,'height_mean':[None,10.,None,None],
        'height_maximum':[None,15.,None,None],'height_median':[None,10.,None,None],
        'geometry':[LineString([(320000,6820000+i*100),(320000+length,6820000+i*100)]) for i,length in enumerate([10,20,30,40])]},crs=3067)
    return frame


@pytest.mark.parametrize('gust,tree,expected',[(20,50,100*20/35*.5),(0,100,0),(20,0,0),(100,100,100),(35,100,100),(1,100,100/35)])
def test_formula_and_bounds(gust,tree,expected):
    result=exposure_score(gust,tree)
    assert result['exposure_index']==pytest.approx(expected)
    assert 0<=result['exposure_index']<=100 and result['exposure_available']


@pytest.mark.parametrize('gust,tree,reference',[
    (-1,50,35),(20,-1,35),(20,101,35),(float('inf'),50,35),(20,float('nan'),35),
    (20,50,0),(20,50,-1),(20,50,float('inf')),(True,50,35),(20,False,35),
    (None,-1,35),(-1,None,35),('20',50,35)])
def test_invalid_inputs_rejected(gust,tree,reference):
    with pytest.raises(ValueError): exposure_score(gust,tree,reference)


@pytest.mark.parametrize('gust,tree,reasons',[(None,30,'missing_observed_gust'),(20,None,'missing_valid_tree_cover'),(None,None,'missing_observed_gust;missing_valid_tree_cover')])
def test_missing_required_inputs_unavailable(gust,tree,reasons):
    result=exposure_score(gust,tree)
    assert result['exposure_index'] is None and not result['exposure_available']
    assert result['unavailable_reason']==reasons


def test_height_does_not_change_score_and_missing_is_not_zero(segments,observation,config):
    scored,reference=evaluate_segments(segments,observation,config)
    assert scored.exposure_index.iloc[0]==0 and scored.relative_exposure_class.iloc[0]=='valid_zero'
    assert pd.isna(scored.exposure_index.iloc[3]) and scored.relative_exposure_class.iloc[3]=='unavailable'
    assert scored.height_mean.isna().sum()==3 and not scored.height_used_in_primary_score.any()
    changed=segments.copy(); changed.loc[1,'height_mean']=1000
    np.testing.assert_allclose(evaluate_segments(changed,observation,config)[0].exposure_index.to_numpy(),
        scored.exposure_index.to_numpy(),rtol=0,atol=0,equal_nan=True)
    assert scored.gust_direction_deg.isna().all() and scored.weather_is_contextual.all()


def test_physical_uniqueness_and_length_aggregation(segments,observation,config):
    result,_=evaluate_segments(segments,observation,config)
    summary=summarize_exposure(result,observation)
    assert summary['evaluated_physical_segments']==4 and summary['available_scores']==3 and summary['unavailable_scores']==1
    assert summary['physical_length_m']==100
    assert sum(v['physical_length_m'] for v in summary['relative_classes'].values())==100
    duplicated=pd.concat([segments,segments.iloc[:1]],ignore_index=True)
    with pytest.raises(ValueError,match='unique'): evaluate_segments(duplicated,observation,config)


def test_relative_ties_and_fixed_temporal_boundaries(segments,observation,config):
    reference=classification_reference([0,1,1,1,2,3,4,4,None],observation['timestamp_utc'])
    assert classify(None,reference)=='unavailable' and classify(0,reference)=='valid_zero'
    low,high=reference['boundaries']
    assert classify(low,reference)=='relative_lower'
    assert classify(high,reference) in ('relative_lower','relative_middle')
    assert classify(4,reference)=='relative_upper'
    peak,reference=evaluate_segments(segments,observation,config)
    calm={**observation,'wind_gust_mps':1.,'timestamp_utc':'2025-12-27T23:00:00Z'}
    scored,returned=evaluate_segments(segments,calm,config,reference)
    assert returned is reference and reference['reference_timestamp_utc']==observation['timestamp_utc']
    assert scored.relative_exposure_class.iloc[2]=='relative_lower'
    assert peak.relative_exposure_class.iloc[2]=='relative_upper'


@pytest.mark.parametrize('values,mode,label',[([0,0,0],'all_zero','valid_zero'),([5,5,5],'constant_positive','relative_uniform_positive'),([None,None],'no_available_reference','unavailable')])
def test_constant_and_all_zero_distributions(values,mode,label):
    ref=classification_reference(values,'unit-reference')
    assert ref['mode']==mode and ref['boundaries']==[]
    assert {classify(v,ref) for v in values}=={label}
    assert 'relative_upper' not in {classify(v,ref) for v in values}


def test_tied_quantiles_are_not_artificially_separated():
    ref=classification_reference([1]*9+[2],'unit')
    assert ref['boundaries']==[1,1]
    assert classify(1,ref)=='relative_lower' and classify(2,ref)=='relative_upper'
    assert classify(1,classification_reference([0,0],'unit'))=='positive_without_positive_reference'


def weather_fixture():
    records=[]
    for timestamp,gust in [('2025-12-26T21:50:00Z',30.),('2025-12-26T22:00:00Z',0.),('2025-12-26T22:10:00Z',20.),('2025-12-26T22:20:00Z',None)]:
        for parameter,value,unit in [('wg_10min',gust,'m/s'),('ws_10min',5.,'m/s'),('wd_10min',350.,'deg'),('snow_aws',None,'cm')]:
            records.append({'timestamp':timestamp,'station_id':'101118','parameter':parameter,'value':value,'unit':unit})
    return pd.DataFrame(records)


def test_actual_temporal_selection_no_interpolation(config):
    observations=event_observations(weather_fixture(),config)
    assert len(observations)==3 and observations[-1]['wind_gust_mps'] is None
    assert peak_observation(observations)['wind_gust_mps']==20
    assert all(o['gust_direction_deg'] is None for o in observations)
    summary={'peak_summary':{'weather':observations[1]},'temporal_summaries':[{'weather':o} for o in observations]}
    assert select_timestamp(summary,'2025-12-27T00:10:00+02:00')=='2025-12-26T22:10:00Z'
    assert select_timestamp(summary)==observations[1]['timestamp_utc']
    with pytest.raises(ValueError): select_timestamp(summary,'2025-12-26T22:10:00')
    with pytest.raises(ValueError): select_timestamp(summary,'not-a-time')
    with pytest.raises(LookupError): select_timestamp(summary,'2025-12-26T22:11:00Z')
    with pytest.raises(ValueError): peak_observation([observations[-1]])


@pytest.mark.parametrize('problem',['duplicate','naive','station','unit','negative','direction'])
def test_invalid_weather_rejected(config,problem):
    frame=weather_fixture()
    if problem=='duplicate': frame=pd.concat([frame,frame.iloc[:1]],ignore_index=True)
    if problem=='naive': frame['timestamp']=frame.timestamp.str.replace('Z','',regex=False)
    if problem=='station': frame['station_id']='other'
    if problem=='unit': frame.loc[frame.parameter=='wg_10min','unit']='km/h'
    if problem=='negative': frame.loc[frame.parameter=='wg_10min','value']=-1
    if problem=='direction': frame.loc[frame.parameter=='wd_10min','value']=361
    with pytest.raises(ValueError): event_observations(frame,config)


def test_sensitivity_uses_fixed_classes_and_all_configurations(segments,observation,config):
    baseline,reference=evaluate_segments(segments,observation,config)
    comparisons=sensitivity_analysis({25:segments,50:segments,100:segments},observation,config,reference,baseline)
    assert len(comparisons)==9
    default=next(r for r in comparisons if r['buffer_metres']==50 and r['wind_reference_mps']==35)
    assert default['class_changes_vs_default']==0 and default['mean_absolute_score_delta']==0
    assert default['spearman_rank_correlation_vs_default']==pytest.approx(1)
    means={r['wind_reference_mps']:r['mean_exposure_index'] for r in comparisons if r['buffer_metres']==50}
    assert means[25]>means[35]>means[45]


def test_segment_data_validation_and_no_height_imputation(segments):
    assert validate_segment_inputs(segments)
    segments.loc[0,'height_mean']=0
    with pytest.raises(ValueError,match='null'): validate_segment_inputs(segments)


@pytest.mark.parametrize('options',[{'wind_reference_mps':0},{'wind_reference_mps':float('inf')},{'road_buffer_metres':10},
    {'sensitivity_references_mps':[25,35]},{'source_dataset_requirements':[]},{'supported_buffer_metres':[50]},
    {'event_start_utc':'2025-12-29T00:00:00Z'},{'event_start_utc':'2025-12-27T00:00:00'},{'unknown':'typo'}])
def test_invalid_configuration(options):
    with pytest.raises(ValidationError): ExposureConfig(**options)


def test_api_missing_outputs_are_explicit(tmp_path):
    with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
        assert client.get('/api/v1/exposure/status').json()['status']=='not_run'
        for endpoint in ['summary','layers','timeseries','sensitivity']:
            response=client.get('/api/v1/exposure/'+endpoint)
            assert response.status_code==503 and str(tmp_path) not in response.text


def test_real_integrity_formula_mapping_and_api():
    settings=Settings(_env_file=None)
    service,inputs,pre,network,config,scenario,identity,run_id=verified_context(settings)
    report_path=service.resolve_path(REPORT_PATH)
    if not report_path.exists(): pytest.skip('Run the offline exposure build before real integration')
    report=json.loads(report_path.read_text()); verify_artifacts(service,report)
    assert exposure_status(settings)['exposure_ready'] and network_status(settings)['network_ready']
    frames,mapping=physical_inputs(service,inputs,config)
    assert len(frames[50])==209 and len(mapping)==209
    frame=gpd.read_file(service.resolve_path(service.get('road_exposure').local_path))
    np.testing.assert_allclose(frame.exposure_index,100*20.4/35*(frame.tree_mean/100),rtol=0,atol=1e-12)
    assert frame.physical_segment_id.is_unique and frame.height_mean.isna().sum()==116
    assert sum(len(json.loads(value)) for value in frame.directed_edges_json)==368
    assert set(frame.tree_source_dataset_id)=={'tree_cover_density'}
    assert report['identity']['preprocessing_run_id']==pre['run_id']
    assert report['identity']['network_run_id']==network['run_id']
    assert inputs['fmi_weather'].sha256_checksum==identity['source_checksums']['fmi_weather']
    for entry in service.load().datasets:
        if entry.local_path and service.resolve_path(entry.local_path).is_file():
            assert service.fingerprint(entry)['sha256_checksum']==entry.sha256_checksum
    with TestClient(create_app(settings)) as client:
        assert client.get('/api/v1/exposure/status').json()['exposure_ready'] is True
        peak=client.get('/api/v1/exposure/summary').json()
        assert peak['summary']['weather']['wind_gust_mps']==20.4 and peak['simulation_ready'] is False
        assert peak['summary']['weather']['ordinary_wind_direction_deg']==337
        assert peak['summary']['weather']['gust_direction_deg'] is None
        layer=client.get('/api/v1/exposure/layers').json()
        assert layer['total']==209 and len(layer['features'])==209
        assert isinstance(layer['features'][0]['properties']['directed_edges'],list)
        assert layer['features'][0]['geometry']['type']=='LineString'
        assert f'"{PROJECT_ROOT}' not in json.dumps(layer)
        for endpoint in ['summary','layers']:
            assert client.get('/api/v1/exposure/'+endpoint,params={'timestamp':'2025-12-28T00:00:00+02:00'}).status_code==200
            assert client.get('/api/v1/exposure/'+endpoint,params={'timestamp':'2025-12-27T22:01:00Z'}).status_code==404
            assert client.get('/api/v1/exposure/'+endpoint,params={'timestamp':'2025-12-27T22:00:00'}).status_code==422
        earlier=client.get('/api/v1/exposure/layers',params={'timestamp':report['temporal_overview']['first_observation_utc']}).json()
        assert earlier['classification_reference']==layer['classification_reference']
        assert earlier['features'][0]['properties']['timestamp_utc']!=layer['features'][0]['properties']['timestamp_utc']
        again=client.get('/api/v1/exposure/layers').json()
        assert again==layer  # alternate timestamp must not mutate cached peak features
        assert client.get('/api/v1/exposure/timeseries').json()['total']==288
        segment=layer['features'][0]['properties']['physical_segment_id']
        assert client.get('/api/v1/exposure/timeseries',params={'physical_segment_id':segment}).json()['total']==288
        assert client.get('/api/v1/exposure/timeseries?physical_segment_id=unknown').status_code==404
        assert len(client.get('/api/v1/exposure/sensitivity').json()['comparisons'])==9
        assert client.get('/api/v1/exposure/layers?limit=0').status_code==422


def test_real_identical_rerun_preserves_all_bytes():
    settings=Settings(_env_file=None); service=DatasetService(settings)
    path=service.resolve_path(REPORT_PATH)
    if not path.exists(): pytest.skip('Run exposure build before actual rerun verification')
    report=json.loads(path.read_text())
    paths=[service.resolve_path(o['local_path']) for o in report['outputs']+report['previews']]+[path,service.manifest]
    before={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}
    repeated,reused=run_exposure_model(settings)
    assert reused and repeated==report
    assert before=={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}


def test_changed_required_checksum_rejected(monkeypatch):
    original=DatasetService.fingerprint
    def changed(service,entry):
        result=original(service,entry)
        if entry.dataset_id=='fmi_weather': result['sha256_checksum']='0'*64
        return result
    monkeypatch.setattr(DatasetService,'fingerprint',changed)
    with pytest.raises(ValueError,match='checksum'): verified_context(Settings(_env_file=None))


def test_changed_model_reports_stale_without_writes(monkeypatch):
    import backend.app.services.exposure_service as module
    monkeypatch.setattr(module,'code_hashes',lambda:{})
    result=exposure_status(Settings(_env_file=None))
    assert result['status']=='stale' and not result['exposure_ready'] and not result['simulation_ready']
    with pytest.raises(ValueError): read_artifact(Settings(_env_file=None),'exposure_summary')
