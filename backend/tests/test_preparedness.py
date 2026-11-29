"""Isolated rule fixtures only; real baseline integration verifies offline generation."""
from copy import deepcopy
import json
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.main import create_app
from backend.app.schemas.preparedness import (EvidencePackage,EvidenceRecord,PlanRequest,PreparednessPlan,
 ReviewRequest,LIMITATIONS)
from backend.app.ai.preparedness_rules import digest,evaluate,make_plan,validate_plan,validate_package
from backend.app.services.dataset_service import DatasetService
from backend.app.services.preparedness_evidence import aggregate_evidence
from backend.app.services.preparedness_service import (create_plan,read_plan,read_content,review_plan,
 compatible_impacts,preparedness_status,InvalidReview,UnknownPlan,code_hashes,ROOT)
from backend.app.services.impact_service import read_impact
from backend.app.services.simulation_service import read_simulation

IMPACT='impact_'+'0'*32
SIM='sim_'+'0'*32


def seal(package):
 data=package.model_dump(mode='json') if isinstance(package,EvidencePackage) else deepcopy(package)
 for row in data['records']: row['evidence_id']=digest('finding',{k:v for k,v in row.items() if k!='evidence_id'})
 data['evidence_package_id']=digest('evidence',{k:data[k] for k in ('identity','records','limitations')})
 return EvidencePackage.model_validate(data)


@pytest.fixture
def package():
 categories={k:{'cell_count':0,'estimated_population':0.,'percent_of_included_population':0.} for k in [
  'modelled_accessibility_retained','modelled_accessibility_lost','baseline_accessibility_unavailable',
  'boundary_uncertain_impact','population_unassociated','other_unavailable']}
 categories['modelled_accessibility_retained'].update(cell_count=3,estimated_population=8.)
 categories['population_unassociated'].update(cell_count=1,estimated_population=2.)
 values={
 'population':('population','calculated_consequence',{'included_population':10.,'associated_population':8.,
  'unassociated_population':2.,'newly_lost_population':0.,'unassociated_cells':1,'included_cells':4,
  'uses_ghsl_estimates':True,'structural_only':True,'categories':categories}),
 'simulation':('simulation','hypothetical_assumptions',{'scenario_type':'baseline','explicit_assumptions':[]}),
 'boundary':('boundary','calculated_consequence',{'potential_boundary_nodes':2,'boundary_uncertain_population':0.,'affected_component_count':0}),
 'direction':('direction','calculated_consequence',{'differing_accessibility_cells':0}),
 'route':('route','unknown_information',None),
 'environment':('environment','computed_exposure',{'upper_class_segments':2}),
 'facilities':('facilities','unknown_information',{'emergency_readiness_verified':False,'data_gap':'Verified readiness information missing.'}),
 'limitations':('limitations','published_source',{'environmental_limitations_present':True}),
 'weather':('weather','observed_measurement',{'temperature_degC':None,'missing_parameters':['t2m']})}
 records=[]
 for key,(category,kind,value) in values.items():
  records.append(EvidenceRecord(evidence_id='temporary',metric=key,category=category,evidence_kind=kind,
   scenario_id='isolated-test-fixture',simulation_id=SIM,impact_id=IMPACT,source='isolated synthetic test only',
   value=value,unit='test unit',provenance={'isolated_test_only':True},assumptions=[],limitations=LIMITATIONS,
   availability='unavailable' if value is None else 'partial' if key in ('facilities','weather') else 'available'))
 return seal({'evidence_package_id':'evidence_'+'0'*32,'scenario_id':'isolated-test-fixture','simulation_id':SIM,
  'impact_id':IMPACT,'identity':{'isolated_test_only':True},'records':[r.model_dump(mode='json') for r in records],'limitations':LIMITATIONS})


def changed(package,key,value=None,**updates):
 data=package.model_dump(mode='json')
 row=next(r for r in data['records'] if r['metric']==key)
 if value is not None: row['value']={**(row['value'] or {}),**value}
 row.update(updates)
 return seal(data)


def by_rule(result): return {r['rule_id']:r for r in result['recommendations']}


def test_baseline_rule_order_priority_deduplication_and_context(package):
 a=evaluate(package); b=evaluate(package)
 assert a==b
 rules=by_rule(a)
 assert set(rules)=={'A','C','D','G','H','I','J'}
 assert len(rules)==len(a['recommendations'])
 assert not any(r['priority']=='high' for r in a['recommendations'])
 assert all(r['human_verification_required'] for r in a['recommendations'])
 assert [r['rule_id'] for r in a['recommendations']]==['C','D','H','A','G','I','J']
 assert 'structural directed connectivity' in rules['A']['description']
 assert '2.00' in rules['C']['description'] and 'isolated' not in rules['C']['description']
 assert 'No additional' in rules['A']['description']
 assert a['scientific_limitations']==LIMITATIONS


def test_hypothetical_loss_dynamic_rule_and_priority(package):
 data=package.model_dump(mode='json')
 p=next(r['value'] for r in data['records'] if r['metric']=='population')
 p['newly_lost_population']=3.25
 p['categories']['modelled_accessibility_retained']['estimated_population']=4.75
 p['categories']['modelled_accessibility_lost']['estimated_population']=3.25
 data['records'][0]['assumptions']=[{'hypothetical':True,'reason':'isolated exercise only'}]
 result=evaluate(seal(data)); rules=by_rule(result)
 assert 'A' not in rules and rules['B']['priority']=='high'
 assert '3.25' in rules['B']['description'] and 'hypothetical scenario consequence' in rules['B']['rationale']
 assert 'stranded' not in rules['B']['description']


def test_zero_population_unassociated_cells_still_trigger_data_review(package):
 data=package.model_dump(mode='json')
 p=next(r['value'] for r in data['records'] if r['metric']=='population')
 p['unassociated_population']=0.; p['associated_population']=10.
 p['categories']['population_unassociated']['estimated_population']=0.
 p['categories']['modelled_accessibility_retained']['estimated_population']=10.
 assert 'C' in by_rule(evaluate(seal(data)))


@pytest.mark.parametrize('key,field,value,rule',[
 ('boundary','potential_boundary_nodes',0,'D'),('environment','upper_class_segments',0,'G'),
 ('limitations','environmental_limitations_present',False,'I'),('facilities','emergency_readiness_verified',True,'H')])
def test_changed_evidence_removes_rule(package,key,field,value,rule):
 assert rule not in by_rule(evaluate(changed(package,key,{field:value})))


def test_directional_difference_template(package):
 result=evaluate(changed(package,'direction',{'differing_accessibility_cells':3}))
 rule=by_rule(result)['E']
 assert rule['priority']=='medium' and '3 associated cells' in rule['description']
 assert 'inbound assistance' in rule['rationale']


@pytest.mark.parametrize('lost,delta,priority',[(True,None,'high'),(False,25.,'medium')])
def test_route_availability_and_distance_rules(package,lost,delta,priority):
 value={'route_lost':lost,'distance_changed':delta is not None,'baseline_distance_m':100.,
  'scenario_distance_m':None if lost else 125.,'distance_difference_m':delta}
 result=evaluate(changed(package,'route',value=value,evidence_kind='calculated_consequence',availability='available'))
 rule=by_rule(result)['F']; assert rule['priority']==priority
 if lost: assert 'unreachable within' in rule['description']
 else: assert '100.00 m to 125.00 m' in rule['description'] and '25.00 m' in rule['description']
 assert 'travel time' in rule['rationale'] and 'safe' not in rule['description']


def test_missing_rule_prerequisite_produces_gap(package):
 data=package.model_dump(mode='json'); data['records']=[r for r in data['records'] if r['metric']!='environment']
 result=evaluate(seal(data)); assert 'G' not in by_rule(result)
 assert any(g['rule_id']=='G' and 'environment' in g['finding'] for g in result['data_gaps'])
 incomplete=changed(package,'boundary',{'potential_boundary_nodes':None})
 assert 'D' not in by_rule(evaluate(incomplete))
 assert any(g['rule_id']=='D' for g in evaluate(incomplete)['data_gaps'])


def test_missing_essential_evidence_is_rejected(package):
 data=package.model_dump(mode='json'); data['records']=[r for r in data['records'] if r['metric']!='population']
 with pytest.raises(ValueError,match='Essential'): evaluate(seal(data))


def test_identity_and_observed_hypothetical_distinction(package):
 data=package.model_dump(mode='json'); data['records'][0]['simulation_id']='sim_'+'1'*32
 with pytest.raises(ValidationError): seal(data)
 data=package.model_dump(mode='json'); data['records'][0]['evidence_kind']='observed_measurement'
 with pytest.raises(ValueError,match='kinds'): evaluate(seal(data))


@pytest.mark.parametrize('change',['unsupported_number','unknown_evidence','priority','title','limitations','summary'])
def test_controlled_templates_prevent_unsupported_claims(package,change):
 identity={'evidence_package_id':package.evidence_package_id,'unit_fixture':True}
 plan=make_plan(package,identity); data=plan.model_dump(mode='json')
 if change=='unsupported_number': data['recommendations'][0]['description']+=' Deploy 500 generators.'
 if change=='unknown_evidence': data['recommendations'][0]['evidence_ids']=['missing-evidence']
 if change=='priority': data['recommendations'][0]['priority']='high'
 if change=='title': data['recommendations'][0]['title']='Verified hospital open'
 if change=='limitations': data['scientific_limitations']=[]
 if change=='summary': data['situation_summary']='All residents are safe.'
 with pytest.raises(ValueError): validate_plan(data,package,identity)
 assert validate_plan(plan,package,identity)['valid']


def test_evidence_digest_conservation_and_numerical_integrity(package):
 data=package.model_dump(mode='json'); data['records'][0]['value']['included_population']=999
 with pytest.raises(ValueError,match='fingerprint'): evaluate(data)
 with pytest.raises(ValueError,match='conserve'): evaluate(changed(package,'population',{'included_population':12}))
 with pytest.raises(ValueError): evaluate(changed(package,'population',{'newly_lost_population':float('nan')}))
 with pytest.raises(ValueError,match='categories'): evaluate(changed(package,'population',{'newly_lost_population':1.}))


def test_plan_ids_deterministic_evidence_ids_and_default_draft(package):
 identity={'evidence_package_id':package.evidence_package_id,'model_version':'1.0.0','code':{}}
 a=make_plan(package,identity); b=make_plan(package,identity)
 assert a==b and a.human_review_status=='draft' and a.execution_mode=='local_deterministic_rules'
 assert len({r.evidence_id for r in package.records})==len(package.records)
 assert all(set(r.evidence_ids)<={e.evidence_id for e in package.records} for r in a.recommendations)
 assert make_plan(package,{**identity,'model_version':'different-fixture'}).plan_id!=a.plan_id
 with pytest.raises(ValidationError): PreparednessPlan.model_validate({**a.model_dump(),'human_review_status':'approved_for_exercise'})


@pytest.mark.parametrize('update',[{'impact_id':'../private'},{'population':100},{'model_version':'2'},
 {'api_key':'not-accepted'},{'reviewer_name':'not-accepted'}])
def test_request_rejects_arbitrary_evidence_or_personal_data(update):
 with pytest.raises(ValidationError): PlanRequest.model_validate({'impact_id':IMPACT,**update})


@pytest.fixture
def isolated_plan(tmp_path,package,monkeypatch):
 import backend.app.services.preparedness_service as module
 monkeypatch.setattr(module,'aggregate_evidence',lambda *args:package)
 settings=Settings(_env_file=None,project_root=tmp_path)
 response,reused=create_plan(settings,PlanRequest(impact_id=IMPACT))
 assert not reused
 return settings,response


def test_atomic_repeat_preserves_immutable_content(isolated_plan):
 settings,response=isolated_plan; service=DatasetService(settings); pid=response['plan']['plan_id']
 folder=service.resolve_path(ROOT+'/'+pid)
 before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
 repeated,reused=create_plan(settings,PlanRequest(impact_id=IMPACT))
 assert reused and repeated==response
 assert before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
 assert not service.manifest.exists()  # Synthetic fixture is never registered as application data.
 (folder/'validation.json').write_text('{}')
 with pytest.raises(ValueError,match='checksum'): read_plan(service,pid)


def test_atomic_failure_does_not_publish(tmp_path,package,monkeypatch):
 import backend.app.services.preparedness_service as module
 calls=[]
 def change(*args):
  calls.append(1)
  return package if len(calls)==1 else changed(package,'boundary',{'potential_boundary_nodes':7})
 monkeypatch.setattr(module,'aggregate_evidence',change)
 with pytest.raises(ValueError,match='changed'): create_plan(Settings(_env_file=None,project_root=tmp_path),PlanRequest(impact_id=IMPACT))
 assert not list((tmp_path/ROOT).iterdir())


def test_review_requires_explicit_order_and_exercise_acknowledgement(isolated_plan):
 settings,response=isolated_plan; pid=response['plan']['plan_id']; service=DatasetService(settings)
 before=(service.resolve_path(ROOT+'/'+pid)/'plan.json').read_bytes()
 with pytest.raises(InvalidReview): review_plan(settings,pid,ReviewRequest(status='approved_for_exercise',expected_revision=0,acknowledge_exercise_only=True))
 reviewed=review_plan(settings,pid,ReviewRequest(status='reviewed',expected_revision=0))
 assert reviewed['status']=='reviewed' and reviewed['revision']==1
 with pytest.raises(InvalidReview): review_plan(settings,pid,ReviewRequest(status='approved_for_exercise',expected_revision=1))
 approved=review_plan(settings,pid,ReviewRequest(status='approved_for_exercise',expected_revision=1,acknowledge_exercise_only=True))
 assert approved['revision']==2 and not approved['operational_authorisation']
 rejected=review_plan(settings,pid,ReviewRequest(status='rejected',expected_revision=2))
 assert rejected['status']=='rejected'
 assert read_plan(service,pid)['plan']['human_review_status']=='draft'  # Immutable generation, effective review separate.
 assert read_plan(service,pid)['review']['status']=='rejected'
 assert (service.resolve_path(ROOT+'/'+pid)/'plan.json').read_bytes()==before
 with pytest.raises(InvalidReview): review_plan(settings,pid,ReviewRequest(status='reviewed',expected_revision=0))
 with pytest.raises(ValidationError): ReviewRequest(status='reviewed',expected_revision=3,reviewer_name='not-collected')


def test_review_revision_race_only_one_writer_succeeds(isolated_plan):
 settings,response=isolated_plan; pid=response['plan']['plan_id']
 def review():
  try: return review_plan(settings,pid,ReviewRequest(status='reviewed',expected_revision=0))
  except InvalidReview: return None
 with ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(lambda _:review(),range(2)))
 assert sum(r is not None for r in results)==1
 assert read_plan(DatasetService(settings),pid)['review']['revision']==1


def test_review_tampering_is_detected(isolated_plan):
 settings,response=isolated_plan; pid=response['plan']['plan_id']; service=DatasetService(settings)
 review_plan(settings,pid,ReviewRequest(status='reviewed',expected_revision=0))
 path=service.resolve_path(ROOT+'/'+pid)/'review.json'
 data=json.loads(path.read_text()); data['status']='approved_for_exercise'; path.write_text(json.dumps(data))
 with pytest.raises(ValueError,match='differs'): read_plan(service,pid)


def test_api_missing_inputs_and_paths(tmp_path):
 with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
  status=client.get('/api/v1/preparedness/status')
  assert status.status_code==200 and not status.json()['preparedness_ready']
  assert status.json()['execution_mode']=='local_deterministic_rules' and not status.json()['credentials_required']
  assert client.post('/api/v1/preparedness/plans',json={'impact_id':IMPACT}).status_code==404
  assert client.get('/api/v1/preparedness/plans/plan_'+'0'*32).status_code==404
  assert client.get('/api/v1/preparedness/plans/not-valid').status_code==422
  assert client.post('/api/v1/preparedness/plans',json={'impact_id':'../secret'}).status_code==422
  assert str(tmp_path) not in status.text


def test_isolated_api_review_contract(isolated_plan):
 settings,response=isolated_plan; pid=response['plan']['plan_id']
 with TestClient(create_app(settings)) as client:
  assert client.post('/api/v1/preparedness/plans',json={'impact_id':IMPACT}).json()==response
  assert client.get('/api/v1/preparedness/plans/'+pid).json()==response
  assert client.get('/api/v1/preparedness/plans/'+pid+'/evidence').json()['impact_id']==IMPACT
  review='/api/v1/preparedness/plans/'+pid+'/review'
  assert client.post(review,json={'status':'approved_for_exercise','expected_revision':0}).status_code==409
  assert client.post(review,json={'status':'reviewed','expected_revision':0}).json()['revision']==1
  assert client.post(review,json={'status':'approved_for_exercise','expected_revision':1,'acknowledge_exercise_only':True}).json()['status']=='approved_for_exercise'
  assert client.post(review,json={'status':'reviewed','expected_revision':2,'reviewer_name':'not-collected'}).status_code==422
  schema=client.get('/openapi.json').json()
  assert schema['paths']['/api/v1/preparedness/plans']['post']['requestBody']['content']['application/json']['schema']['$ref'].endswith('/PlanRequest')
  assert 'EvidencePackage' in schema['components']['schemas'] and 'ReviewState' in schema['components']['schemas']


def real_impact_id():
 service=DatasetService(Settings(_env_file=None))
 matches=[i for i in compatible_impacts(service) if read_simulation(service,read_impact(service,i)['summary']['simulation_id'])['request']['scenario_type']=='baseline']
 if not matches: pytest.fail('Phase 9 requires a compatible existing real baseline impact')
 return matches[-1]


def test_real_baseline_evidence_local_generation_and_integrity(monkeypatch):
 settings=Settings(_env_file=None); service=DatasetService(settings); impact_id=real_impact_id()
 def blocked(*args,**kwargs): raise AssertionError('External network access is prohibited in local preparedness generation')
 monkeypatch.setattr(socket.socket,'connect',blocked); monkeypatch.setattr(socket,'create_connection',blocked)
 for key in ('OPENAI_API_KEY','GEMINI_API_KEY','ANTHROPIC_API_KEY'): monkeypatch.delenv(key,raising=False)
 manifest=service.manifest.read_bytes()
 package=aggregate_evidence(settings,impact_id)
 assert len(package.records)==9
 records={r.metric:r for r in package.records}
 assert records['population'].value['newly_lost_population']==0
 assert records['population'].value['included_population']==pytest.approx(3035.0606924612075)
 assert records['population'].value['unassociated_cells']==35
 assert records['weather'].value['gust_mps']==20.4 and records['weather'].value['forecast'] is False
 assert 'snow_aws' in records['weather'].value['missing_parameters']
 assert records['weather'].value['gust_direction_deg'] is None
 assert records['environment'].value['upper_class_segments']==68
 assert records['environment'].value['forest_height_unavailable_segments']==116
 assert records['facilities'].value['emergency_readiness_verified'] is False
 assert records['population'].value['methodology']['primary_population_estimate']=='full_cell'
 response,reused=create_plan(settings,PlanRequest(impact_id=impact_id))
 plan=response['plan']; assert plan['human_review_status']=='draft'
 assert {r['rule_id'] for r in plan['recommendations']}=={'A','C','D','G','H','I','J'}
 assert not any(r['priority']=='high' for r in plan['recommendations'])
 assert all(set(r['evidence_ids'])<={e.evidence_id for e in package.records} for r in plan['recommendations'])
 assert '122.61' in next(r['description'] for r in plan['recommendations'] if r['rule_id']=='C')
 folder=service.resolve_path(ROOT+'/'+plan['plan_id'])
 before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
 repeat,reused=create_plan(settings,PlanRequest(impact_id=impact_id))
 assert reused and repeat==response
 assert before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
 assert manifest==service.manifest.read_bytes()
 for e in service.load().datasets:
  if e.local_path and service.resolve_path(e.local_path).is_file(): assert service.fingerprint(e)['sha256_checksum']==e.sha256_checksum
 assert preparedness_status(settings)['preparedness_ready']


def test_real_api_examples_no_absolute_paths():
 settings=Settings(_env_file=None); impact_id=real_impact_id()
 with TestClient(create_app(settings)) as client:
  response=client.post('/api/v1/preparedness/plans',json={'impact_id':impact_id})
  assert response.status_code==200 and f'"{PROJECT_ROOT}' not in response.text
  pid=response.json()['plan']['plan_id']
  assert client.get('/api/v1/preparedness/plans/'+pid).json()==response.json()
  evidence=client.get('/api/v1/preparedness/plans/'+pid+'/evidence')
  assert evidence.status_code==200 and f'"{PROJECT_ROOT}' not in evidence.text
  assert client.get('/api/v1/preparedness/status').json()['preparedness_ready']
