"""Immutable local advisory plans and separate demonstration-only review records."""
from datetime import datetime,timezone
import fcntl
import json
from pathlib import Path
import re
import tempfile
from backend.app.config import PROJECT_ROOT
from backend.app.schemas.preparedness import (PlanRequest,PreparednessPlan,EvidencePackage,ReviewRequest,ReviewState,
 MODEL_VERSION,RULESET_VERSION,LIMITATIONS)
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.impact_service import read_impact,code_hashes as impact_hashes,UnknownImpact
from backend.app.services.simulation_service import UnknownSimulation,SnapshotConflict
from backend.app.services.preparedness_evidence import aggregate_evidence
from backend.app.ai.preparedness_rules import digest,make_plan,validate_plan,RULES
from backend.app.geospatial.raster_io import sha256

ROOT='data/results/preparedness'
FILES=('plan.json','evidence.json','validation.json','rules.json')
CODE_FILES=('backend/app/schemas/preparedness.py','backend/app/ai/preparedness_rules.py',
 'backend/app/services/preparedness_evidence.py','backend/app/services/preparedness_service.py')
TRANSITIONS={'draft':{'reviewed','rejected'},'reviewed':{'approved_for_exercise','rejected'},
 'approved_for_exercise':{'reviewed','rejected'},'rejected':{'reviewed'}}


class UnknownPlan(LookupError): pass
class InvalidReview(ValueError): pass


def code_hashes(): return {p:sha256(PROJECT_ROOT/p) for p in CODE_FILES}


def plan_folder(service,plan_id):
 if not re.fullmatch(r'plan_[a-f0-9]{32}',plan_id): raise UnknownPlan('Unknown plan identifier')
 path=service.resolve_path(ROOT+'/'+plan_id)
 if not path.is_dir(): raise UnknownPlan('Unknown plan identifier')
 return path


def create_plan(settings,request):
 request=PlanRequest.model_validate(request.model_dump() if isinstance(request,PlanRequest) else request)
 service=DatasetService(settings); package=aggregate_evidence(settings,request.impact_id)
 identity={'request':request.model_dump(mode='json'),'evidence_package_id':package.evidence_package_id,
  'model_version':MODEL_VERSION,'rule_set_version':RULESET_VERSION,'code':code_hashes()}
 plan=make_plan(package,identity); validation=validate_plan(plan,package,identity)
 parent=service.resolve_path(ROOT); final=parent/plan.plan_id
 if final.exists(): return read_plan(service,plan.plan_id),True
 parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=parent,prefix='.plan-') as temp:
  stage=Path(temp)/'complete'; stage.mkdir()
  atomic_json(stage/'plan.json',plan.model_dump(mode='json'))
  atomic_json(stage/'evidence.json',package.model_dump(mode='json'))
  atomic_json(stage/'validation.json',validation)
  atomic_json(stage/'rules.json',{'model_version':MODEL_VERSION,'rule_set_version':RULESET_VERSION,'rules':RULES})
  validate_plan(PreparednessPlan.model_validate_json((stage/'plan.json').read_text()),
   EvidencePackage.model_validate_json((stage/'evidence.json').read_text()),identity)
  # Re-verify the existing evidence before publishing a plan; never rerun upstream analysis.
  if aggregate_evidence(settings,request.impact_id).evidence_package_id!=package.evidence_package_id:
   raise ValueError('Source evidence changed during plan generation')
  atomic_json(stage/'artifacts.json',{'plan_id':plan.plan_id,'files':{name:sha256(stage/name) for name in FILES}})
  try: stage.rename(final)
  except OSError:
   if not final.exists(): raise
   return read_plan(service,plan.plan_id),True
 return read_plan(service,plan.plan_id),False


def read_content(service,plan_id):
 folder=plan_folder(service,plan_id)
 manifest=json.loads((folder/'artifacts.json').read_text())
 if manifest.get('plan_id')!=plan_id or set(manifest.get('files',{}))!=set(FILES): raise ValueError('Invalid plan artifact manifest')
 for name,checksum in manifest['files'].items():
  if sha256(service.resolve_path(ROOT+'/'+plan_id+'/'+name))!=checksum: raise ValueError('Preparedness artifact checksum mismatch')
 plan=PreparednessPlan.model_validate_json((folder/'plan.json').read_text())
 package=EvidencePackage.model_validate_json((folder/'evidence.json').read_text())
 identity=plan.generation_metadata['identity']
 if identity['code']!=code_hashes(): raise SnapshotConflict('Saved plan uses different preparedness code; generate a new plan before current-rule validation')
 if digest('plan',identity)!=plan_id or identity['evidence_package_id']!=package.evidence_package_id:
  raise ValueError('Plan identity/evidence mismatch')
 validation=validate_plan(plan,package,identity)
 if json.loads((folder/'validation.json').read_text())!=validation or json.loads((folder/'rules.json').read_text())['rules']!=RULES:
  raise ValueError('Saved rules or validation differ')
 return plan,package


def read_review(service,plan_id):
 folder=plan_folder(service,plan_id); path=folder/'review.json'
 if not path.exists(): return ReviewState(plan_id=plan_id)
 review=ReviewState.model_validate_json(path.read_text())
 if review.plan_id!=plan_id or review.revision!=len(review.events): raise ValueError('Invalid review identity/revision')
 state='draft'; previous=None
 for revision,event in enumerate(review.events,1):
  payload={k:v for k,v in event.items() if k!='event_checksum'}
  if event['revision']!=revision or event['previous_checksum']!=previous or event['from_status']!=state or event['to_status'] not in TRANSITIONS[state] or digest('review_event',payload)!=event['event_checksum']:
   raise ValueError('Review history is inconsistent')
  if event['to_status']=='approved_for_exercise' and event.get('acknowledge_exercise_only') is not True:
   raise ValueError('Exercise approval acknowledgement missing')
  if datetime.fromisoformat(event['timestamp_utc'].replace('Z','+00:00')).tzinfo is None: raise ValueError('Review event timestamp is naive')
  state=event['to_status']; previous=event['event_checksum']
 if state!=review.status: raise ValueError('Review status differs from recorded events')
 return review


def read_plan(service,plan_id):
 plan,_=read_content(service,plan_id)
 return {'plan':plan.model_dump(mode='json'),'review':read_review(service,plan_id).model_dump(mode='json')}


def review_plan(settings,plan_id,request):
 request=ReviewRequest.model_validate(request.model_dump() if isinstance(request,ReviewRequest) else request)
 service=DatasetService(settings); read_content(service,plan_id); folder=plan_folder(service,plan_id)
 # A local OS advisory lock serializes writers across threads/processes; no database or identity collection.
 with (folder/'.review.lock').open('a') as lock:
  fcntl.flock(lock.fileno(),fcntl.LOCK_EX)
  try:
   current=read_review(service,plan_id)
   if request.expected_revision!=current.revision: raise InvalidReview('Review revision changed; fetch the latest plan before retrying')
   if request.status not in TRANSITIONS[current.status]: raise InvalidReview('Invalid review status transition')
   if request.status=='approved_for_exercise' and not request.acknowledge_exercise_only:
    raise InvalidReview('Exercise approval requires explicit acknowledgement; it authorises no operational action')
   event={'revision':current.revision+1,'from_status':current.status,'to_status':request.status,
    'timestamp_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),
    'acknowledge_exercise_only':request.acknowledge_exercise_only,
    'previous_checksum':current.events[-1]['event_checksum'] if current.events else None}
   event['event_checksum']=digest('review_event',event)
   result=ReviewState(plan_id=plan_id,status=request.status,revision=current.revision+1,events=current.events+[event])
   atomic_json(folder/'review.json',result.model_dump(mode='json'))
  finally: fcntl.flock(lock.fileno(),fcntl.LOCK_UN)
 return read_review(service,plan_id).model_dump(mode='json')


def compatible_impacts(service):
 root=service.resolve_path('data/results/impact')
 result=[]
 if not root.exists(): return result
 for folder in sorted(root.glob('impact_*')):
  try:
   impact=read_impact(service,folder.name)
   if impact['identity']['code']==impact_hashes(): result.append(folder.name)
  except (OSError,ValueError,KeyError,TypeError): continue
 return result


def preparedness_status(settings):
 service=DatasetService(settings); ids=compatible_impacts(service); valid=[]; completed=False
 for impact_id in ids:
  try:
   aggregate_evidence(settings,impact_id); valid.append(impact_id)
  except (OSError,ValueError,KeyError,TypeError,UnknownImpact,UnknownSimulation): continue
 root=service.resolve_path(ROOT)
 for folder in sorted(root.glob('plan_*')) if root.exists() else []:
  try:
   plan,_=read_content(service,folder.name)
   if plan.impact_id in valid: completed=True; break
  except (OSError,ValueError,KeyError,TypeError,UnknownPlan): continue
 reasons=[]
 if not valid: reasons.append('No compatible checksum-verified impact/simulation evidence is available')
 if valid and not completed: reasons.append('Generate and validate a local plan to complete the real-artifact integration check')
 return {'status':'ready' if completed else 'unavailable','preparedness_ready':completed,
  'execution_mode':'local_deterministic_rules','model_version':MODEL_VERSION,'rule_set_version':RULESET_VERSION,
  'external_inference_required':False,'credentials_required':False,'compatible_impact_ids':valid,
  'evidence_prerequisites':['Checksum-verified existing impact','Matching saved simulation and source snapshots','Conserved population categories','Successful local plan validation'],
  'reasons':reasons,'limitations':LIMITATIONS}
