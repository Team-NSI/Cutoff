"""Capability-by-capability readiness, without an operational all-clear flag."""
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field

class CapabilityReadiness(BaseModel):
 model_config=ConfigDict(extra='forbid')
 software_implemented:bool
 data_available:bool|None
 demonstration_ready:bool
 operational_capability:Literal['not_assessed','analysis_only','exercise_only','unverified','not_implemented']
 reasons:list[str]=Field(default_factory=list)
 details:dict=Field(default_factory=dict)

class ApplicationStatus(BaseModel):
 model_config=ConfigDict(extra='forbid')
 backend_health:Literal['healthy']='healthy'
 capabilities:dict[str,CapabilityReadiness]
 baseline_backend_demo_ready:bool
 frontend_rendering_verified:Literal[False]=False
 operational_readiness_verified:Literal[False]=False
 limitations:list[str]
