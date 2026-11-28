"""Validated network build configuration and API request contracts."""
from pydantic import BaseModel, Field, field_validator
from typing import Literal


class NetworkConfig(BaseModel):
    maximum_association_distance_m: float = Field(default=250,gt=0,allow_inf_nan=False)
    boundary_band_m: float = Field(default=100,gt=0,allow_inf_nan=False)


class RouteRequest(BaseModel):
    origin: str = Field(min_length=1,max_length=100)
    destination: str = Field(min_length=1,max_length=100)

    @field_validator('origin','destination',mode='before')
    @classmethod
    def node_identifier(cls,value):
        if isinstance(value,bool) or not isinstance(value,(str,int)):
            raise ValueError('Use an existing string or integer node identifier')
        return str(value)


class NetworkStatus(BaseModel):
    status: Literal['not_run','stale','validated']
    network_ready: bool
    simulation_ready: Literal[False] = False
    run_id: str | None = None
    reasons: list[str]


class NetworkFeature(BaseModel):
    type: Literal['Feature'] = 'Feature'
    geometry: dict | None
    properties: dict


class NetworkFeatureCollection(BaseModel):
    type: Literal['FeatureCollection'] = 'FeatureCollection'
    features: list[NetworkFeature]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
    simulation_ready: Literal[False] = False


class NetworkSummary(BaseModel):
    run_id: str
    configuration: NetworkConfig
    topology: dict
    population: dict
    boundary: dict
    baseline_connectivity: dict
    limitations: list[str]
    network_ready: bool
    simulation_ready: Literal[False] = False
