"""Evidence-backed public facilities and explicit unavailable capability contracts."""
from datetime import datetime,timezone
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,HttpUrl,AwareDatetime,model_validator
from backend.app.schemas.simulation import RouteSelection

VERSION='1.0.0'
MODE='existing_road_network_permissions_unverified'
LIMITATIONS=[
 'Public facility existence/type does not establish emergency designation, opening, readiness, capacity or available space.',
 'Nearest-node proximity does not verify physical entrance, pedestrian access, vehicle access or usable connecting paths.',
 'The imported source graph travel filter is unknown; routes use existing directed road topology, not verified walking routes or travel permissions.',
 'Modelled route availability under exercise assumptions is not guaranteed safe passage or operational evacuation guidance; no travel times are inferred.',
 'External connections beyond the small network are unverified. No modelled route does not prove real-world inaccessibility.',
 'Galileo participation requires genuine supported receiver evidence. Coordinates/browser geolocation alone establish neither Galileo nor OSNMA authentication.',
 'No backend OSNMA cryptographic verification or satellite warning delivery is implemented. Exercise previews are not official alerts.',
 'Local processing does not by itself establish GDPR compliance; no citizen coordinate history or new location telemetry is collected.',
]

class Strict(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)

class FactEvidence(Strict):
 source_url:HttpUrl
 source_record_id:str=Field(min_length=1,max_length=200)
 checked_at:AwareDatetime
 observation_at:AwareDatetime|None=None
 valid_until:AwareDatetime|None=None
 authority:Literal['public_source','official_public_authority']='public_source'
 statement:str=Field(min_length=10,max_length=2000)
 @model_validator(mode='after')
 def dates(self):
  if self.valid_until and self.valid_until<=self.checked_at: raise ValueError('Evidence validity must follow checking time')
  if self.observation_at and self.observation_at>self.checked_at: raise ValueError('Evidence observation cannot follow checking time')
  return self

class Facility(Strict):
 facility_id:str=Field(pattern=r'^facility_[a-f0-9]{24}$')
 original_source_id:str=Field(min_length=1,max_length=200)
 name:str|None=None
 published_category:str=Field(min_length=1,max_length=200)
 longitude:float=Field(ge=-180,le=180)
 latitude:float=Field(ge=-90,le=90)
 source_dataset_id:str=Field(pattern=r'^[a-z0-9_-]+$')
 source_url:HttpUrl
 source_reference_timestamp:AwareDatetime|None=None
 license:str=Field(min_length=1)
 attribution:str=Field(min_length=1)
 public_information_only:Literal[True]=True
 existence_evidence:FactEvidence
 emergency_designation:Literal['unknown','official_shelter','official_warming_point']='unknown'
 designation_evidence:FactEvidence|None=None
 availability:Literal['unknown','open','closed']='unknown'
 availability_evidence:FactEvidence|None=None
 readiness:Literal['unknown','ready','not_ready']='unknown'
 readiness_evidence:FactEvidence|None=None
 capacity:int|None=Field(default=None,ge=0,strict=True)
 capacity_evidence:FactEvidence|None=None
 supporting_source_records:list[dict]=Field(default_factory=list)
 limitations:list[str]=Field(default_factory=lambda:LIMITATIONS.copy())
 @model_validator(mode='after')
 def evidence_requirements(self):
  from backend.app.geospatial.road_preprocessing import stable_id
  if self.facility_id!=stable_id('facility',[self.source_dataset_id,self.original_source_id]): raise ValueError('Facility ID must preserve source identity')
  if self.existence_evidence.source_record_id!=self.original_source_id: raise ValueError('Existence evidence must identify the original source record')
  for value,unknown,evidence in [(self.emergency_designation,'unknown',self.designation_evidence),
    (self.availability,'unknown',self.availability_evidence),(self.readiness,'unknown',self.readiness_evidence),(self.capacity,None,self.capacity_evidence)]:
   if value!=unknown and evidence is None: raise ValueError('Published facts require explicit supporting evidence')
  if self.emergency_designation!='unknown' and self.designation_evidence.authority!='official_public_authority':
   raise ValueError('Emergency designation requires official public authority evidence')
  for evidence,value in [(self.availability_evidence,self.availability),(self.readiness_evidence,self.readiness)]:
   if value!='unknown' and (evidence.observation_at is None or evidence.valid_until is None):
    raise ValueError('Current availability/readiness requires a stated observation and validity period')
  return self

class FacilityCatalog(Strict):
 facilities:list[Facility]
 @model_validator(mode='after')
 def unique_ids(self):
  if len({f.facility_id for f in self.facilities})!=len(self.facilities): raise ValueError('Duplicate facility source identities')
  return self

class FacilityAssociation(Strict):
 facility_id:str
 associated_node_id:str|None
 nearest_node_id:str|None
 distance_m:float|None
 maximum_distance_m:float
 method:Literal['nearest_existing_node_epsg3067']='nearest_existing_node_epsg3067'
 association_valid:bool
 within_road_geometry_envelope:bool
 potential_boundary_node:bool
 external_connectivity_unverified:Literal[True]=True
 physical_access_verified:Literal[False]=False
 reason:str

class SafeHavenRouteRequest(Strict):
 simulation_id:str=Field(pattern=r'^sim_[a-f0-9]{32}$')
 origin_node_id:str=Field(min_length=1,max_length=100)
 facility_id:str=Field(pattern=r'^facility_[a-f0-9]{24}$')
 direction:Literal['outbound','inbound']='outbound'
 routing_mode:Literal['existing_road_network_permissions_unverified']=MODE
 purpose:Literal['authority_assessment','conditional_emergency_destination']='authority_assessment'

class SafeHavenRouteResult(Strict):
 simulation_id:str
 facility:Facility
 destination_status:dict
 association:FacilityAssociation
 origin_node_id:str
 origin_association:dict
 direction:str
 routing_mode:Literal['existing_road_network_permissions_unverified']=MODE
 comparison:dict|None
 assumptions:list[dict]
 boundary_uncertainty:dict
 status:Literal['modelled_route_available','unreachable_within_model','network_association_unavailable']
 message:str
 limitations:list[str]

class FacilityList(Strict):
 facilities:list[Facility]
 total:int
 data_available:bool
 limitations:list[str]

class FacilityLayer(Strict):
 type:Literal['FeatureCollection']='FeatureCollection'
 features:list[dict]
 data_available:bool
 limitations:list[str]

class GalileoStatus(Strict):
 supported_positioning_inputs:list[str]
 receiver_evidence_available:Literal[False]=False
 galileo_participation:Literal['unknown']='unknown'
 osnma_status:Literal['unavailable']='unavailable'
 backend_cryptographic_verification:Literal[False]=False
 authentication_method:None=None
 observation_timestamp:None=None
 provenance:list[dict]
 live_ewss_delivery:Literal[False]=False
 limitations:list[str]

class AlertPreviewRequest(Strict):
 plan_id:str=Field(pattern=r'^plan_[a-f0-9]{32}$')
 simulation_id:str=Field(pattern=r'^sim_[a-f0-9]{32}$')

class AlertPreview(Strict):
 preview_id:str
 format:Literal['CAP_style_JSON_subset_not_CAP_validated']='CAP_style_JSON_subset_not_CAP_validated'
 status:Literal['Exercise']='Exercise'
 scope:Literal['Private']='Private'
 preview_only:Literal[True]=True
 transmitted:Literal[False]=False
 received_from_satellite:Literal[False]=False
 official_public_warning:Literal[False]=False
 sender:Literal['local_exercise_preview_no_official_authority']='local_exercise_preview_no_official_authority'
 scenario_id:str
 simulation_id:str
 plan_id:str
 observed_weather_timestamp:str|None
 severity:Literal['Unknown']='Unknown'
 urgency:Literal['Unknown']='Unknown'
 certainty:Literal['Unknown']='Unknown'
 headline:Literal['EXERCISE PREVIEW ONLY — NOT TRANSMITTED']='EXERCISE PREVIEW ONLY — NOT TRANSMITTED'
 description:str
 area:None=None
 official_approval_verified:Literal[False]=False
 evidence_ids:list[str]
 review_status:str
 limitations:list[str]

class SafeHavenStatus(Strict):
 facility_schema_ready:bool
 facility_data_available:bool
 facility_associations_ready:bool
 scenario_accessibility_ready:bool
 routing_ready:bool
 verified_emergency_destinations_available:bool
 galileo_receiver_evidence_available:Literal[False]=False
 osnma_verification_available:Literal[False]=False
 warning_exercise_preview_ready:bool
 actual_ewss_delivery_available:Literal[False]=False
 phase10_fully_ready:bool
 acquisition_status:str
 reasons:list[str]
 routing_mode:Literal['existing_road_network_permissions_unverified']=MODE
 limitations:list[str]

class FacilityDetail(Strict):
 facility:Facility
 association:FacilityAssociation
 destination_status:dict
 limitations:list[str]
