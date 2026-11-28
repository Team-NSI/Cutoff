"""Defensive rehearsal creation and validated local snapshot retrieval."""
from typing import Literal
from fastapi import APIRouter,HTTPException,Path,Query,Request
from backend.app.schemas.simulation import (SimulationRequest,SimulationResult,SimulationSummary,
    SimulationLayers,FeatureCollection,SimulationStatus,ScenarioCatalog,RouteSelection,RouteComparison)
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.simulation_service import (scenario_catalog,simulation_status,create_simulation,
    read_simulation,summary_of,saved_layers,replay_route,UnknownScenario,UnknownSimulation,
    UnknownObservation,InvalidScenario,InputsUnavailable,SnapshotConflict)

router=APIRouter(tags=['simulations'])
SimulationId=Path(pattern=r'^sim_[a-f0-9]{32}$',max_length=36)
LayerName=Literal['baseline_roads','scenario_roads','component_nodes','baseline_route','scenario_route']


def invoke(operation):
    try: return operation()
    except (UnknownScenario,UnknownSimulation,UnknownObservation) as exc:
        raise HTTPException(404,str(exc)) from None
    except InvalidScenario as exc:
        raise HTTPException(422,str(exc)) from None
    except SnapshotConflict as exc:
        raise HTTPException(409,str(exc)) from None
    except (InputsUnavailable,OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Required inputs or simulation artifacts are unavailable or invalid') from None


@router.get('/scenarios',response_model=ScenarioCatalog,summary='List configured real study scenarios and supported defensive exercise modes')
def scenarios(request:Request):
    return invoke(lambda:scenario_catalog(request.app.state.settings))


@router.get('/simulations/status',response_model=SimulationStatus,summary='Report defensive rehearsal input readiness, not operational safety')
def status(request:Request):
    return simulation_status(request.app.state.settings)


@router.post('/simulations',response_model=SimulationResult,summary='Persist an explicit defensive rehearsal; never infer disruptions from exposure')
def create(body:SimulationRequest,request:Request):
    result,_=invoke(lambda:create_simulation(request.app.state.settings,body))
    return result


@router.get('/simulations/{simulation_id}',response_model=SimulationResult)
def get_simulation(request:Request,simulation_id:str=SimulationId):
    return invoke(lambda:read_simulation(DatasetService(request.app.state.settings),simulation_id))


@router.get('/simulations/{simulation_id}/summary',response_model=SimulationSummary)
def summary(request:Request,simulation_id:str=SimulationId):
    return invoke(lambda:summary_of(read_simulation(DatasetService(request.app.state.settings),simulation_id)))


@router.get('/simulations/{simulation_id}/layers',response_model=SimulationLayers|FeatureCollection)
def layers(request:Request,simulation_id:str=SimulationId,layer:LayerName|None=Query(None)):
    bundle=invoke(lambda:saved_layers(DatasetService(request.app.state.settings),simulation_id))
    return bundle[layer] if layer else bundle


@router.post('/simulations/{simulation_id}/route',response_model=RouteComparison,
    summary='Compare an explicitly selected route using the saved rehearsal source snapshot')
def route(body:RouteSelection,request:Request,simulation_id:str=SimulationId):
    return invoke(lambda:replay_route(request.app.state.settings,simulation_id,body))
