"""CRS correction and approved before/after request parity, entirely offline."""
from copy import deepcopy
import json
import pytest
from pyproj import Transformer
from shapely import transform
from shapely.geometry import shape,box
from backend.app.geospatial.study_area import load_scenario
from backend.app.services.sentinel1_acquisition import APPROVED
from backend.app.services.sentinel1_crs_acquisition import corrected_request,acquire_utm_pair,ROOT
from backend.app.services.sentinel1_crs_acquisition import cached_request_matches
from backend.app.config import Settings
from scripts.check_sentinel1_catalog import ProviderError


def test_transformed_bounds_preserve_actual_approved_area():
    area=load_scenario().study_area
    request=corrected_request('before',area)
    bounds=request['input']['bounds'];assert bounds['properties']['crs'].endswith('/32634')
    assert bounds['bbox']!=list(area.geometry().bounds)
    transformed=shape(bounds['geometry'])
    restored=transform(transformed,Transformer.from_crs(32634,3067,always_xy=True).transform,interleaved=False)
    approved=box(*area.geometry().bounds)
    assert restored.symmetric_difference(approved).area/approved.area<1e-8
    assert box(*bounds['bbox']).buffer(.001).covers(transformed)
    assert request['output']['width']==request['output']['height']==200
    lon,lat=Transformer.from_crs(32634,4326,always_xy=True).transform(transformed.centroid.x,transformed.centroid.y)
    assert abs(lon-23.645)<.001 and abs(lat-61.465)<.001
    assert request==json.loads(json.dumps(request))


def test_before_after_requests_have_identical_grid_and_processing():
    area=load_scenario().study_area
    before=corrected_request('before',area);after=corrected_request('after',area)
    assert before['input']['data'][0]['dataFilter']['timeRange']['from']==APPROVED['before'][0]
    assert after['input']['data'][0]['dataFilter']['timeRange']['from']==APPROVED['after'][0]
    before['input']['data'][0]['dataFilter'].pop('timeRange');after['input']['data'][0]['dataFilter'].pop('timeRange')
    assert before==after


def test_incomplete_utm_attempt_prevents_network_and_after(tmp_path):
    settings=Settings(_env_file=None,project_root=tmp_path)
    scenario=tmp_path/'data/scenarios/hannes_2025.json';scenario.parent.mkdir(parents=True);scenario.write_text(load_scenario().model_dump_json())
    ledger=tmp_path/ROOT/'before/attempt.json';ledger.parent.mkdir(parents=True);ledger.write_text('{}')
    with pytest.raises(ProviderError,match='no retry'):
        acquire_utm_pair(settings,None)
    assert not (tmp_path/ROOT/'after/attempt.json').exists()


def test_cached_request_allows_only_tiny_projected_coordinate_rounding():
    expected=corrected_request('before',load_scenario().study_area)
    actual=deepcopy(expected)
    actual['input']['bounds']['bbox'][0]+=1e-9
    actual['input']['bounds']['geometry']['coordinates'][0][0][0]+=1e-9
    original=deepcopy(actual)
    assert cached_request_matches(actual,expected)
    assert actual==original
    actual['input']['bounds']['bbox'][0]+=.001
    assert not cached_request_matches(actual,expected)
    actual=deepcopy(expected);actual['output']['width']=201
    assert not cached_request_matches(actual,expected)
    actual=deepcopy(expected);actual['evalscript']+=' '
    assert not cached_request_matches(actual,expected)
    actual=deepcopy(expected);actual['input']['bounds']['bbox'][0]=float('nan')
    assert not cached_request_matches(actual,expected)
    actual=deepcopy(expected);actual['input']['bounds']['geometry']['coordinates'][0].pop()
    assert not cached_request_matches(actual,expected)
