"""Local deterministic advisory plans; no inference provider or personal reviewer data."""
from typing import Any,Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator

MODEL_VERSION='1.0.0'
RULESET_VERSION='1.0.0'
MODE='local_deterministic_rules'
LIMITATIONS=[
 'Advisory exercise review only; recommendations are not authorised emergency response commands.',
 'Hypothetical availability changes and calculated consequences are not observed historical road damage or isolated residents.',
 'GHSL contains modelled population estimates, not exact current individuals or demographic/medical vulnerability. Road proximity does not verify physical access.',
 'Without analytical reference nodes, accessibility findings describe structural directed connectivity, not emergency-service access.',
 'Relative environmental exposure is not calibrated failure probability, predicted road closure or official emergency severity.',
 'External connectivity is unverified in this limited extract. Outbound travel does not establish inbound assistance; route geometry does not guarantee safe passage.',
 'Historical station measurements are contextual observations, not forecasts. Gust direction is unknown; missing measurements and forest heights remain missing.',
 'Facility availability/readiness is unknown without verified current evidence; no facility names, capacities or resource requirements are invented.',
 'Priorities order exercise review only; they are not medical triage, official rescue priorities or operational deployment authority.',
 'Local processing makes no claim of GDPR compliance, universal anonymity or suitability for unrestricted publication; production privacy/security assessment is still required.',
 'Review actions have no production authentication and are demonstration functionality, not secure operational authorisation. Real emergency decisions require authorised human professionals.',
]


class StrictModel(BaseModel):
 model_config=ConfigDict(extra='forbid',allow_inf_nan=False)


class PlanRequest(StrictModel):
 impact_id:str=Field(pattern=r'^impact_[a-f0-9]{32}$')
 model_version:Literal['1.0.0']='1.0.0'
 rule_set_version:Literal['1.0.0']='1.0.0'


class EvidenceRecord(StrictModel):
 evidence_id:str
 category:Literal['weather','environment','simulation','population','boundary','direction','route','facilities','limitations']
 evidence_kind:Literal['observed_measurement','published_source','computed_exposure','hypothetical_assumptions','calculated_consequence','unknown_information']
 scenario_id:str
 simulation_id:str
 impact_id:str
 source:str
 metric:str
 value:dict[str,Any]|None
 unit:str
 geographic_reference:str|None=None
 observation_timestamp:str|None=None
 provenance:dict
 assumptions:list[dict]
 limitations:list[str]
 availability:Literal['available','partial','unavailable']


class EvidencePackage(StrictModel):
 evidence_package_id:str=Field(pattern=r'^evidence_[a-f0-9]{32}$')
 scenario_id:str
 simulation_id:str
 impact_id:str
 identity:dict
 records:list[EvidenceRecord]
 limitations:list[str]

 @model_validator(mode='after')
 def unique_evidence(self):
  ids=[r.evidence_id for r in self.records]
  if len(ids)!=len(set(ids)): raise ValueError('Evidence IDs must be unique')
  for r in self.records:
   if (r.scenario_id,r.simulation_id,r.impact_id)!=(self.scenario_id,self.simulation_id,self.impact_id):
    raise ValueError('Evidence belongs to different scenario/simulation/impact')
   if r.availability=='unavailable' and r.evidence_kind!='unknown_information':
    raise ValueError('Unavailable evidence must be explicitly unknown')
  return self


class RuleDefinition(StrictModel):
 rule_id:str
 rule_version:str='1.0.0'
 required_evidence:list[str]
 trigger:str
 category:str
 priority:Literal['high','medium','informational']
 recommendation_template:str
 rationale_template:str
 limitations:list[str]
 human_verification_required:Literal[True]=True


class Recommendation(StrictModel):
 recommendation_id:str
 rule_id:str
 rule_version:str
 category:str
 priority:Literal['high','medium','informational']
 title:str
 description:str
 rationale:str
 evidence_ids:list[str]=Field(min_length=1)
 assumptions:list[dict]
 limitations:list[str]
 human_verification_required:Literal[True]=True
 suggested_authority_type:str


class DataGap(StrictModel):
 finding_id:str
 rule_id:str|None=None
 evidence_ids:list[str]
 finding:str
 consequence:str


class PreparednessPlan(StrictModel):
 plan_id:str=Field(pattern=r'^plan_[a-f0-9]{32}$')
 scenario_id:str
 simulation_id:str
 impact_id:str
 preparedness_model_version:Literal['1.0.0']='1.0.0'
 rule_set_version:Literal['1.0.0']='1.0.0'
 execution_mode:Literal['local_deterministic_rules']='local_deterministic_rules'
 evidence_package_id:str
 situation_summary:str
 situation_metrics:dict
 recommendations:list[Recommendation]
 data_gaps:list[DataGap]
 scientific_limitations:list[str]
 human_review_status:Literal['draft']='draft'
 generation_metadata:dict


ReviewStatus=Literal['draft','reviewed','approved_for_exercise','rejected']
class ReviewRequest(StrictModel):
 status:Literal['reviewed','approved_for_exercise','rejected']
 expected_revision:int=Field(ge=0)
 acknowledge_exercise_only:bool=False

class ReviewState(StrictModel):
 plan_id:str
 status:ReviewStatus='draft'
 revision:int=Field(default=0,ge=0)
 events:list[dict]=Field(default_factory=list)
 operational_authorisation:Literal[False]=False
 authentication:Literal['absent_demo_only']='absent_demo_only'

class PlanResponse(StrictModel):
 plan:PreparednessPlan
 review:ReviewState

class PreparednessStatus(StrictModel):
 status:Literal['ready','unavailable']
 preparedness_ready:bool
 execution_mode:Literal['local_deterministic_rules']='local_deterministic_rules'
 model_version:Literal['1.0.0']='1.0.0'
 rule_set_version:Literal['1.0.0']='1.0.0'
 external_inference_required:Literal[False]=False
 credentials_required:Literal[False]=False
 compatible_impact_ids:list[str]
 evidence_prerequisites:list[str]
 reasons:list[str]
 limitations:list[str]
