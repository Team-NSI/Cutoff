"""Population estimates under hypothetical network assumptions, never observed isolation."""
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator
VERSION='1.0.0'
CATEGORIES=('modelled_accessibility_retained','modelled_accessibility_lost','baseline_accessibility_unavailable',
    'boundary_uncertain_impact','population_unassociated','other_unavailable')
LIMITATIONS=[
    'Calculated population accessibility estimates under explicit hypothetical scenario assumptions, not historically isolated people.',
    'GHSL represents modelled 2020 residential population, not a live census or demographic vulnerability.',
    'Full included native-cell counts are primary; area weighting is a separate uniform-within-cell sensitivity assumption.',
    'Nearest-node association at the configured engineering distance does not verify pedestrian or vehicle access.',
    'Analytical reference road nodes are not verified emergency facilities. Without references, results describe structural directed connectivity only.',
    'Inbound assistance and outbound travel differ on directed roads. Routes are modelled distances, not safe passage or travel times.',
    'External roads may exist beyond this small extract. No boundary candidate does not prove absence of an external route.',
    'No household, age, disability, medical, staffing, generator or evacuation-resource requirements are inferred. No AI operator is implemented.',
]


class ImpactRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    simulation_id:str=Field(pattern=r'^sim_[a-f0-9]{32}$')
    estimation_method:Literal['full_cell']='full_cell'
    reference_node_ids:list[str]=Field(default_factory=list,max_length=100)
    accessibility_direction:Literal['outbound','inbound','both']='both'
    model_version:Literal['1.0.0']='1.0.0'

    @field_validator('reference_node_ids',mode='before')
    @classmethod
    def references(cls,values):
        if not isinstance(values,list) or any(isinstance(v,bool) or not isinstance(v,(str,int)) for v in values):
            raise ValueError('References must be existing string or integer node IDs')
        result=list(map(str,values))
        if any(not v or len(v)>100 for v in result) or len(result)!=len(set(result)):
            raise ValueError('Reference IDs must be nonempty and unique')
        return sorted(result)


class CategoryTotal(BaseModel):
    cell_count:int=Field(ge=0)
    estimated_population:float=Field(ge=0,allow_inf_nan=False)
    percent_of_included_population:float|None


class EstimateTotals(BaseModel):
    included_population:float
    associated_population:float
    unassociated_population:float
    categories:dict[str,CategoryTotal]
    conservation_difference:float
    association_conservation_difference:float
    absolute_tolerance_people:float


class ImpactSummary(BaseModel):
    impact_id:str=Field(pattern=r'^impact_[a-f0-9]{32}$')
    simulation_id:str
    scenario_id:str
    request:ImpactRequest
    interpretation:str
    active_artifact_versions:dict
    included_cell_count:int
    associated_cell_count:int
    unassociated_cell_count:int
    full_cell:EstimateTotals
    area_weighted_sensitivity:EstimateTotals|None
    methodology:dict
    reference_nodes:list[dict]
    scenario_assumptions:list[dict]
    indicators:dict
    source_provenance:dict
    limitations:list[str]


class ImpactResult(BaseModel):
    impact_id:str
    identity:dict
    summary:ImpactSummary
    components:dict
    evidence:list[dict]
    output_validation:dict


class ImpactLayer(BaseModel):
    type:Literal['FeatureCollection']='FeatureCollection'
    impact_id:str
    features:list[dict]
    total:int
    offset:int
    limit:int
    limitations:list[str]


class ImpactStatus(BaseModel):
    status:Literal['ready','unavailable']
    impact_ready:bool
    population_ready:bool
    simulation_ready:bool
    model_version:Literal['1.0.0']='1.0.0'
    reasons:list[str]
    limitations:list[str]
