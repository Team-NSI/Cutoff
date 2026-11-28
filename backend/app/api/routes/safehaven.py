"""Public facilities, conditional model routes and local warning exercises only."""
import json
from fastapi import APIRouter,Request,HTTPException,Path
from backend.app.schemas.safehaven import (FacilityList,FacilityLayer,FacilityDetail,SafeHavenRouteRequest,
 SafeHavenRouteResult,SafeHavenStatus,GalileoStatus,AlertPreviewRequest,AlertPreview,LIMITATIONS)
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.safehaven_service import (facility_data_status,load_facilities,get_facility,route_to_facility,
 destination_status,UnknownFacility,FacilitiesUnavailable,InvalidOrigin,DestinationUnverified,REPORT_ID)
from backend.app.services.galileo_service import galileo_status
from backend.app.services.alert_preview_service import preview_alert
from backend.app.services.simulation_service import simulation_status,UnknownSimulation,SnapshotConflict
from backend.app.services.preparedness_service import preparedness_status,UnknownPlan

router=APIRouter(prefix='/safehaven',tags=['SafeHaven conditional authority assessment'])
FID=Path(pattern=r'^facility_[a-f0-9]{24}$')


def invoke(operation):
 try: return operation()
 except (UnknownFacility,UnknownSimulation,UnknownPlan) as exc: raise HTTPException(404,str(exc)) from None
 except InvalidOrigin as exc: raise HTTPException(422,str(exc)) from None
 except (DestinationUnverified,SnapshotConflict) as exc: raise HTTPException(409,str(exc)) from None
 except (FacilitiesUnavailable,OSError,ValueError,KeyError,TypeError,RegistryError):
  raise HTTPException(503,'SafeHaven source, scenario or preparedness artifacts are unavailable or invalid') from None


def status_value(settings):
 service=DatasetService(settings)
 state=facility_data_status(settings); sim=simulation_status(settings)['simulation_ready']
 preview=preparedness_status(settings)['preparedness_ready']
 associated=False; emergency=False
 if state['ready']:
  facilities,associations,_=load_facilities(settings)
  associated=any(a['association_valid'] for a in associations.values())
  emergency=any(destination_status(f)['verified_emergency_destination'] and associations[f.facility_id]['association_valid'] for f in facilities.facilities)
 return {'facility_schema_ready':True,'facility_data_available':state['data_available'],
  'facility_associations_ready':state['ready'],'scenario_accessibility_ready':state['ready'] and associated and sim,
  'routing_ready':state['ready'] and associated and sim,'verified_emergency_destinations_available':emergency,
  'warning_exercise_preview_ready':preview,'phase10_fully_ready':False,
  'acquisition_status':'validated_public_listing_only' if state['ready'] else 'missing_or_pending_validated_public_facility_data',
  'reasons':([state.get('reason','Facility association data unavailable')] if not state['ready'] else [])+
   ([] if emergency else ['No verified current emergency destination evidence'])+
   ['No supplied compatible Galileo receiver evidence; no independent OSNMA verification; no EWSS delivery'],
  'limitations':LIMITATIONS}


@router.get('/status',response_model=SafeHavenStatus)
def status(request:Request): return invoke(lambda:status_value(request.app.state.settings))


@router.get('/facilities',response_model=FacilityList)
def facilities(request:Request):
 def read():
  settings=request.app.state.settings; service=DatasetService(settings)
  if service.get(REPORT_ID) is None: return {'facilities':[],'total':0,'data_available':False,'limitations':LIMITATIONS}
  catalog,_,_=load_facilities(settings)
  return {'facilities':catalog.facilities,'total':len(catalog.facilities),'data_available':bool(catalog.facilities),'limitations':LIMITATIONS}
 return invoke(read)


@router.get('/facilities/{facility_id}',response_model=FacilityDetail)
def facility(request:Request,facility_id:str=FID):
 def read():
  f,a,_=get_facility(request.app.state.settings,facility_id)
  return {'facility':f,'association':a,'destination_status':destination_status(f),'limitations':LIMITATIONS}
 return invoke(read)


@router.get('/layers',response_model=FacilityLayer)
def layers(request:Request):
 def read():
  settings=request.app.state.settings; service=DatasetService(settings)
  if service.get(REPORT_ID) is None: return {'type':'FeatureCollection','features':[],'data_available':False,'limitations':LIMITATIONS}
  catalog,_,_=load_facilities(settings)
  output=json.loads(service.resolve_path(service.get('safehaven_facility_geojson').local_path).read_text())
  lookup={f.facility_id:f for f in catalog.facilities}
  for feature in output['features']:
   feature['properties']['destination_status']=destination_status(lookup[feature['properties']['facility_id']])
  return {**output,'data_available':bool(output['features']),'limitations':LIMITATIONS}
 return invoke(read)


@router.post('/accessibility',response_model=SafeHavenRouteResult,summary='Authority-facing baseline/scenario accessibility to a public facility; no shelter suitability claim')
def accessibility(body:SafeHavenRouteRequest,request:Request): return invoke(lambda:route_to_facility(request.app.state.settings,body))


@router.post('/route',response_model=SafeHavenRouteResult,summary='Conditional existing-network route comparison, not guaranteed safe civilian guidance')
def route(body:SafeHavenRouteRequest,request:Request): return invoke(lambda:route_to_facility(request.app.state.settings,body))


@router.get('/galileo/status',response_model=GalileoStatus)
def galileo(): return galileo_status()


@router.post('/alerts/preview',response_model=AlertPreview,summary='Local CAP-style exercise JSON only; no authority approval, satellite receipt or transmission')
def alert(body:AlertPreviewRequest,request:Request): return invoke(lambda:preview_alert(request.app.state.settings,body))
