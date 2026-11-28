"""Read-only stored exposure layers and comparisons; no HTTP model builds."""
from copy import deepcopy
import json
from fastapi import APIRouter,HTTPException,Query,Request
from backend.app.schemas.exposure import (ExposureStatus,ExposureSummaryResponse,
    ExposureCollection,ExposureSeriesResponse,ExposureSensitivityResponse)
from backend.app.services.dataset_service import RegistryError
from backend.app.services.exposure_service import exposure_status,read_artifact,select_timestamp

router=APIRouter(prefix='/exposure',tags=['exposure'])


def artifact(request,key):
    try:
        return read_artifact(request.app.state.settings,key)
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Validated exposure outputs are unavailable; run the offline exposure build') from None


def timestamp_for(summary,value):
    try: return select_timestamp(summary,value)
    except ValueError:
        raise HTTPException(422,'Use an ISO-8601 observation timestamp with an explicit timezone offset') from None
    except LookupError:
        raise HTTPException(404,'No acquired event observation exists at the requested timestamp') from None


@router.get('/status',response_model=ExposureStatus)
def status(request:Request):
    try: return exposure_status(request.app.state.settings)
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Exposure metadata is unavailable or invalid') from None


@router.get('/summary',response_model=ExposureSummaryResponse)
def summary(request:Request,timestamp:str|None=Query(None,max_length=80)):
    data=artifact(request,'exposure_summary')
    time=timestamp_for(data,timestamp)
    selected=next(s for s in data['temporal_summaries'] if s['weather']['timestamp_utc']==time)
    return {'run_id':data['run_id'],'configuration':data['configuration'],
        'classification_reference':data['classification_reference'],'summary':selected,
        'limitations':data['limitations'],'exposure_ready':True,'simulation_ready':False}


@router.get('/layers',response_model=ExposureCollection)
def layers(request:Request,timestamp:str|None=Query(None,max_length=80),offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    data=artifact(request,'exposure_summary'); time=timestamp_for(data,timestamp)
    layer=artifact(request,'road_exposure_geojson')
    features=deepcopy(layer['features'][offset:offset+limit])
    series=artifact(request,'exposure_timeseries')
    selected=series[series.timestamp_utc==time]
    values={r['physical_segment_id']:r for r in json.loads(selected.to_json(orient='records',double_precision=15))}
    for feature in features:
        feature['properties'].update(values[feature['properties']['physical_segment_id']])
    return {'type':'FeatureCollection','features':features,'total':len(layer['features']),
        'offset':offset,'limit':limit,'timestamp_utc':time,'model_version':data['configuration']['model_version'],
        'classification_reference':data['classification_reference'],'limitations':data['limitations'],
        'exposure_ready':True,'simulation_ready':False}


@router.get('/timeseries',response_model=ExposureSeriesResponse)
def timeseries(request:Request,physical_segment_id:str|None=Query(None,max_length=100),offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    data=artifact(request,'exposure_summary')
    if physical_segment_id is None:
        rows=data['temporal_summaries']
    else:
        series=artifact(request,'exposure_timeseries')
        selected=series[series.physical_segment_id==physical_segment_id]
        if selected.empty: raise HTTPException(404,'Unknown physical-segment identifier')
        rows=json.loads(selected.to_json(orient='records',double_precision=15))
    return {'run_id':data['run_id'],'physical_segment_id':physical_segment_id,'observations':rows[offset:offset+limit],
        'total':len(rows),'offset':offset,'limit':limit,'classification_reference':data['classification_reference'],
        'limitations':data['limitations'],'simulation_ready':False}


@router.get('/sensitivity',response_model=ExposureSensitivityResponse)
def sensitivity(request:Request):
    return artifact(request,'exposure_sensitivity')
