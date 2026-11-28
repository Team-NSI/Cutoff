"""Explicit defensive rehearsal assumptions and documented API contracts."""
from datetime import timezone
from typing import Literal
from pydantic import AwareDatetime,BaseModel,ConfigDict,Field,field_validator,model_validator
from backend.app.schemas.dataset import Dataset
from backend.app.schemas.network import RouteRequest

ENGINE_VERSION='1.0.0'
SCENARIO_TYPES=('baseline','storm_rehearsal','infrastructure_outage_exercise')
LIMITATIONS=[
    'Hypothetical road availability changes are user-supplied exercise assumptions, not observed closures or historical storm damage.',
    'Exposure is calculated contextual evidence, not a calibrated failure probability or a rule for selecting unavailable roads.',
    'Connectivity and routes apply within this small modelled extract; external connectivity is unverified even where no boundary candidate is present.',
    'A disconnected model component is not proof of an isolated community. No affected-population or facility-access calculation is performed.',
    'Routes describe directed distance connectivity, not guaranteed safe evacuation routes, actual passability or travel times.',
    'Published source years differ; station weather is historical contextual measurement, not a forecast or spatial road wind field. Gust direction is unknown.',
    'Physical segment references and endpoint-derived geometries are approximate, not a surveyed asset inventory. Missing heights remain null supporting evidence.',
]


class RouteSelection(RouteRequest):
    model_config=ConfigDict(extra='forbid')


class RoadAvailabilityChange(BaseModel):
    model_config=ConfigDict(extra='forbid')
    physical_segment_id:str=Field(min_length=1,max_length=100,pattern=r'^[a-zA-Z0-9_-]+$')
    availability:Literal['unavailable']
    hypothetical:Literal[True]
    reason:str=Field(min_length=10,max_length=1000)

    @field_validator('reason',mode='before')
    @classmethod
    def trim_reason(cls,value):
        return value.strip() if isinstance(value,str) else value

    @field_validator('hypothetical',mode='before')
    @classmethod
    def explicit_hypothetical(cls,value):
        if value is not True:
            raise ValueError('Each change must explicitly set hypothetical to true')
        return value


class SimulationRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    scenario_id:str=Field(min_length=1,max_length=100,pattern=r'^[a-zA-Z0-9_-]+$')
    scenario_type:Literal['baseline','storm_rehearsal','infrastructure_outage_exercise']
    weather_timestamp:AwareDatetime
    hypothetical_disruptions:list[RoadAvailabilityChange]=Field(default_factory=list,max_length=1000)
    model_configuration_version:Literal['1.0.0']
    route:RouteSelection|None=None
    description:str=Field(min_length=10,max_length=1500)

    @field_validator('description',mode='before')
    @classmethod
    def trim_description(cls,value):
        return value.strip() if isinstance(value,str) else value

    @field_validator('weather_timestamp')
    @classmethod
    def utc_timestamp(cls,value):
        return value.astimezone(timezone.utc)

    @model_validator(mode='after')
    def explicit_assumptions(self):
        ids=[c.physical_segment_id for c in self.hypothetical_disruptions]
        if len(ids)!=len(set(ids)):
            raise ValueError('Specify each physical segment at most once')
        if self.scenario_type=='baseline' and ids:
            raise ValueError('Baseline mode cannot contain hypothetical disruptions')
        if self.scenario_type!='baseline' and not ids:
            raise ValueError('Exercise modes require explicit hypothetical road availability changes')
        self.hypothetical_disruptions.sort(key=lambda c:c.physical_segment_id)
        return self


class SourceRecord(BaseModel):
    local_path:str
    sha256_checksum:str=Field(pattern=r'^[a-f0-9]{64}$')
    data_category:Literal['real']
    generation_id:str|None=None
    @field_validator('local_path')
    @classmethod
    def safe_path(cls,value):
        return Dataset.relative_path(value)


class PhysicalAvailability(BaseModel):
    total_physical_segments:int
    available_physical_segments:int
    unavailable_physical_segments:int
    total_physical_length_m:float
    available_physical_length_m:float
    unavailable_physical_length_m:float


class ComponentMembership(BaseModel):
    component_id:str
    node_ids:list[str]
    node_count:int
    contains_potential_boundary_nodes:bool
    potential_boundary_node_ids:list[str]
    external_connectivity:Literal['unverified']='unverified'
    limited_network_extent:Literal[True]=True


class ConnectivityTotals(BaseModel):
    node_count:int
    directed_edge_count:int
    weak_component_count:int
    strong_component_count:int
    largest_weak_component_nodes:int
    largest_strong_component_nodes:int
    reachable_ordered_node_pairs:int
    unreachable_ordered_node_pairs:int
    physical_availability:PhysicalAvailability


class ConnectivitySnapshot(ConnectivityTotals):
    weak_components:list[ComponentMembership]
    strong_components:list[ComponentMembership]
    node_membership:list[dict]
    zero_degree_node_ids_within_model:list[str]


class RouteOutcome(BaseModel):
    available:bool
    status:Literal['reachable_within_model','unreachable_within_model']
    distance_m:float|None
    route:dict|None


class RouteComparison(BaseModel):
    origin:str
    destination:str
    baseline:RouteOutcome
    scenario:RouteOutcome
    distance_difference_m:float|None
    baseline_route_lost_within_model:bool
    limitations:list[str]


class AppliedChange(BaseModel):
    physical_segment_id:str
    hypothetical:Literal[True]=True
    reason:str
    removed_directed_edges:list[dict]
    physical_length_m:float
    interpretation:Literal['user_supplied_exercise_assumption']='user_supplied_exercise_assumption'


class SimulationResult(BaseModel):
    simulation_id:str=Field(pattern=r'^sim_[a-f0-9]{32}$')
    request:SimulationRequest
    result_category:Literal['derived_baseline_analysis','simulated']
    identity:dict
    source_records:dict[str,SourceRecord]
    model_versions:dict[str,str]
    baseline:ConnectivitySnapshot
    scenario:ConnectivitySnapshot
    component_comparison:dict
    reachability_comparison:dict
    applied_hypothetical_changes:list[AppliedChange]
    route_comparison:RouteComparison|None
    boundary_uncertainty:dict
    exposure_context:dict
    evidence_separation:dict
    output_validation:dict
    limitations:list[str]
    interpretation:Literal['defensive_rehearsal_not_observed_historical_damage']='defensive_rehearsal_not_observed_historical_damage'


class SimulationSummary(BaseModel):
    simulation_id:str
    request:SimulationRequest
    result_category:Literal['derived_baseline_analysis','simulated']
    model_versions:dict[str,str]
    baseline:ConnectivityTotals
    scenario:ConnectivityTotals
    reachability_change:dict
    route_comparison:RouteComparison|None
    exposure_context:dict
    boundary_uncertainty:dict
    limitations:list[str]


class FeatureCollection(BaseModel):
    type:Literal['FeatureCollection']='FeatureCollection'
    features:list[dict]
    analysis_context:str
    availability_is_observed:Literal[False]=False


class SimulationLayers(BaseModel):
    simulation_id:str
    geographic_crs:Literal['EPSG:4326']='EPSG:4326'
    baseline_roads:FeatureCollection
    scenario_roads:FeatureCollection
    component_nodes:FeatureCollection
    baseline_route:FeatureCollection
    scenario_route:FeatureCollection
    limitations:list[str]


class SimulationStatus(BaseModel):
    status:Literal['ready','unavailable']
    network_ready:bool
    exposure_ready:bool
    simulation_ready:bool
    model_configuration_version:Literal['1.0.0']='1.0.0'
    capability:Literal['defensive_rehearsal_only']='defensive_rehearsal_only'
    reasons:list[str]
    limitations:list[str]


class ScenarioCatalog(BaseModel):
    scenarios:list[dict]
    supported_scenario_types:list[str]
    explicit_assumptions_required:bool=True
    limitations:list[str]
