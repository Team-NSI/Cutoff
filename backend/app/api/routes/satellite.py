"""Local validated satellite artifacts; no API endpoint initiates acquisition or analysis."""
import json
from fastapi import APIRouter,Request,HTTPException,Query,Path
from fastapi.responses import FileResponse
from backend.app.schemas.satellite import SatelliteStatus,SatelliteAcquisitions,SatelliteSummary,SatelliteLayer
from backend.app.services.satellite_service import satellite_status,acquisitions,verified_report
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.geospatial.sentinel1_change import LIMITATIONS

router=APIRouter(prefix='/satellite',tags=['Sentinel-1 exploratory observations'])


def invoke(operation):
    try:return operation()
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Validated local satellite artifacts are unavailable, stale or invalid; rebuild offline') from None


@router.get('/status',response_model=SatelliteStatus)
def status(request:Request):return satellite_status(request.app.state.settings)


@router.get('/acquisitions',response_model=SatelliteAcquisitions)
def scene_list(request:Request):
    def read():
        values=acquisitions(request.app.state.settings)
        return {'acquisitions':values,'total':len(values),'limitations':LIMITATIONS}
    return invoke(read)


@router.get('/summary',response_model=SatelliteSummary)
def summary(request:Request):
    def read():
        report=verified_report(request.app.state.settings)
        return {k:report[k] for k in SatelliteSummary.model_fields}
    return invoke(read)


@router.get('/layers',response_model=SatelliteLayer)
def layers(request:Request,offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    def read():
        settings=request.app.state.settings;report=verified_report(settings);service=DatasetService(settings)
        path=next(p for p in report['artifacts'] if p.endswith('/road_observations.geojson'))
        value=json.loads(service.resolve_path(path).read_text())
        return {**value,'features':value['features'][offset:offset+limit],'offset':offset,'limit':limit}
    return invoke(read)


@router.get('/previews/{name}',response_class=FileResponse,responses={200:{'content':{'image/png':{'schema':{'type':'string','format':'binary'}}}}})
def preview(request:Request,name:str=Path(pattern=r'^(before_vv|after_vv|before_vh|after_vh|delta_vv|delta_vh|valid_overlap)\.png$')):
    def read():
        settings=request.app.state.settings;report=verified_report(settings);service=DatasetService(settings)
        path=next(p for p in report['artifacts'] if p.endswith('/'+name))
        return FileResponse(service.resolve_path(path),media_type='image/png',filename=name)
    return invoke(read)
