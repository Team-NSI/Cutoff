"""Read-only exploratory satellite observation contracts."""
from typing import Literal
from pydantic import BaseModel,ConfigDict

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)

class SatelliteStatus(Strict):
    software_implemented:bool
    acquisitions_available:bool
    analysis_ready:bool
    operational_capability:Literal['analysis_only']
    exploratory_only:Literal[True]=True
    reasons:list[str]
    run_id:str|None
    limitations:list[str]

class SatelliteAcquisitions(Strict):
    acquisitions:list[dict]
    total:int
    limitations:list[str]

class SatelliteSummary(Strict):
    run_id:str
    scenario_id:str
    label:Literal['Sentinel-1 Observed Radar Change']
    exploratory_only:Literal[True]=True
    acquisition_ids:list[str]
    target_grid:dict
    coverage:dict
    statistics:dict
    roads:dict
    previews:list[dict]
    display_ranges:dict
    limitations:list[str]

class SatelliteLayer(Strict):
    type:Literal['FeatureCollection']='FeatureCollection'
    features:list[dict]
    total:int
    offset:int
    limit:int
    coordinate_convention:Literal['EPSG:4326 longitude,latitude']='EPSG:4326 longitude,latitude'
    limitations:list[str]
