"""Population accessibility estimates under saved hypothetical scenario assumptions."""
from fastapi import APIRouter,Request,HTTPException,Path,Query
from backend.app.schemas.impact import ImpactRequest,ImpactResult,ImpactSummary,ImpactLayer,ImpactStatus
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.simulation_service import UnknownSimulation,SnapshotConflict
from backend.app.services.impact_service import create_impact,read_impact,read_layer,impact_status,InvalidReference,UnknownImpact
router=APIRouter(prefix='/impact',tags=['population impact'])
ID=Path(pattern=r'^impact_[a-f0-9]{32}$')


def invoke(operation):
    try: return operation()
    except (UnknownSimulation,UnknownImpact) as exc: raise HTTPException(404,str(exc)) from None
    except InvalidReference as exc: raise HTTPException(422,str(exc)) from None
    except SnapshotConflict as exc: raise HTTPException(409,str(exc)) from None
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Population or simulation artifacts are unavailable or inconsistent') from None


@router.get('/status',response_model=ImpactStatus)
def status(request:Request): return impact_status(request.app.state.settings)


@router.post('',response_model=ImpactResult,summary='Calculate estimated population accessibility under saved scenario assumptions, not historical isolation')
def create(body:ImpactRequest,request:Request):
    result,_=invoke(lambda:create_impact(request.app.state.settings,body)); return result


@router.get('/{impact_id}',response_model=ImpactResult)
def result(request:Request,impact_id:str=ID):
    return invoke(lambda:read_impact(DatasetService(request.app.state.settings),impact_id))


@router.get('/{impact_id}/summary',response_model=ImpactSummary)
def summary(request:Request,impact_id:str=ID):
    return invoke(lambda:read_impact(DatasetService(request.app.state.settings),impact_id)['summary'])


@router.get('/{impact_id}/layers',response_model=ImpactLayer)
def layers(request:Request,impact_id:str=ID,offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    return invoke(lambda:read_layer(DatasetService(request.app.state.settings),impact_id,offset,limit))
