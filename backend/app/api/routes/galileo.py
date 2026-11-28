"""Read-only precomputed FINPOS navigation metadata and modelled geometry."""
from typing import Literal
from fastapi import APIRouter,HTTPException,Request,Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from backend.app.geospatial.galileo_navigation import LABEL,LIMITATIONS
from backend.app.services.galileo_analysis_service import report,analysis_status

router=APIRouter(prefix='/galileo',tags=['Galileo modelled satellite geometry'])
DatasetId=Literal['historical','recent']


class GalileoAnalysisStatus(BaseModel):
    navigation_data_available:bool
    computational_analysis_available:bool
    modelled_visibility_available:bool
    modelled_geometry_available:bool
    run_id:str|None
    reasons:list[str]
    label:str=LABEL
    receiver_observations_available:Literal[False]=False
    receiver_position_fix_available:Literal[False]=False
    measured_accuracy_available:Literal[False]=False
    live_citizen_positioning_available:Literal[False]=False
    osnma_available:Literal[False]=False
    ewss_reception_available:Literal[False]=False
    independently_validated_orbits:Literal[False]=False
    limitations:list[str]=LIMITATIONS


def read(request):
    try:return report(request.app.state.settings)
    except (OSError,ValueError,KeyError,TypeError):
        raise HTTPException(503,'Validated local Galileo artifacts are unavailable or stale; build offline') from None


@router.get('/status',response_model=GalileoAnalysisStatus)
def status(request:Request):return analysis_status(request.app.state.settings)


@router.get('/datasets')
def datasets(request:Request):
    value=read(request)
    return {'datasets':value['datasets'],'total':len(value['datasets']),'limitations':LIMITATIONS}


@router.get('/summary')
def summary(request:Request,dataset_id:DatasetId='historical'):
    value=read(request);a=value['analyses'][dataset_id]
    return {'run_id':value['run_id'],'dataset_id':dataset_id,**{k:v for k,v in a.items() if k!='epochs'},
            'numerical_validation':value['numerical_validation']}


@router.get('/visibility')
def visibility(request:Request,dataset_id:DatasetId='historical',offset:int=Query(0,ge=0),limit:int=Query(250,ge=1,le=1500)):
    value=read(request);a=value['analyses'][dataset_id]
    return {'run_id':value['run_id'],'dataset_id':dataset_id,'label':LABEL,'observer':a['observer'],
            'total':len(a['epochs']),'offset':offset,'limit':limit,'epochs':a['epochs'][offset:offset+limit],'limitations':LIMITATIONS}


@router.get('/geometry')
def geometry(request:Request,dataset_id:DatasetId='historical'):
    value=read(request);a=value['analyses'][dataset_id]
    return {'run_id':value['run_id'],'dataset_id':dataset_id,'units':'dimensionless',
            'epochs':[{k:e[k] for k in ['timestamp_utc','visible_satellites','geometry']} for e in a['epochs']],
            'summary':a['summary'],'limitations':LIMITATIONS}


@router.get('/previews')
def previews(request:Request):return {'previews':read(request)['previews'],'label':LABEL}


@router.get('/previews/{dataset_id}/{name}',response_class=FileResponse,
            responses={200:{'content':{'image/png':{'schema':{'type':'string','format':'binary'}}}}})
def preview(request:Request,dataset_id:DatasetId,name:Literal['skyplot.png','visibility.png','dop.png']):
    value=read(request)
    path=f'data/results/galileo/{value["run_id"]}/{dataset_id}/{name}'
    if path not in value['artifact_hashes']:raise HTTPException(404,'Unknown Galileo preview')
    return FileResponse(request.app.state.settings.project_root/path,media_type='image/png')
