"""Local deterministic preparedness advice; review is demonstration-only."""
from fastapi import APIRouter,Request,Path,HTTPException
from backend.app.schemas.preparedness import (PlanRequest,PlanResponse,EvidencePackage,ReviewRequest,ReviewState,PreparednessStatus)
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.impact_service import UnknownImpact
from backend.app.services.simulation_service import UnknownSimulation,SnapshotConflict
from backend.app.services.preparedness_service import (create_plan,read_plan,read_content,review_plan,
 preparedness_status,UnknownPlan,InvalidReview)
router=APIRouter(prefix='/preparedness',tags=['local preparedness advisory'])
ID=Path(pattern=r'^plan_[a-f0-9]{32}$')


def invoke(operation):
 try: return operation()
 except (UnknownPlan,UnknownImpact,UnknownSimulation) as exc: raise HTTPException(404,str(exc)) from None
 except (InvalidReview,SnapshotConflict) as exc: raise HTTPException(409,str(exc)) from None
 except (OSError,ValueError,KeyError,TypeError,RegistryError):
  raise HTTPException(503,'Preparedness evidence or saved artifacts are unavailable, inconsistent or invalid') from None


@router.get('/status',response_model=PreparednessStatus)
def status(request:Request): return invoke(lambda:preparedness_status(request.app.state.settings))


@router.post('/plans',response_model=PlanResponse,summary='Generate local deterministic advisory recommendations; draft only, no operational commands')
def create(body:PlanRequest,request:Request):
 result,_=invoke(lambda:create_plan(request.app.state.settings,body)); return result


@router.get('/plans/{plan_id}',response_model=PlanResponse)
def plan(request:Request,plan_id:str=ID): return invoke(lambda:read_plan(DatasetService(request.app.state.settings),plan_id))


@router.get('/plans/{plan_id}/evidence',response_model=EvidencePackage)
def evidence(request:Request,plan_id:str=ID):
 return invoke(lambda:read_content(DatasetService(request.app.state.settings),plan_id)[1])


@router.post('/plans/{plan_id}/review',response_model=ReviewState,summary='Explicit unauthenticated demo review; exercise approval never authorises real operations')
def review(body:ReviewRequest,request:Request,plan_id:str=ID):
 return invoke(lambda:review_plan(request.app.state.settings,plan_id,body))
