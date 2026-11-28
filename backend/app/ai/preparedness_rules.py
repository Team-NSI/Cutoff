"""Controlled, deterministic advisory templates. No LLM, probability or resource model."""
import hashlib
import json
import math
from backend.app.schemas.preparedness import (MODEL_VERSION,RULESET_VERSION,LIMITATIONS,
 EvidencePackage,PreparednessPlan,RuleDefinition)


def digest(prefix,value):
 return prefix+'_'+hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()[:32]


def definition(rule_id,keys,trigger,category,priority,title,description,rationale):
 return RuleDefinition(rule_id=rule_id,required_evidence=keys,trigger=trigger,category=category,priority=priority,
  recommendation_template=description,rationale_template=rationale,limitations=LIMITATIONS).model_dump(mode='json')|{'title':title}

# Stable alphabetical evaluation; presentation then sorts by priority and rule ID.
RULES=[
 definition('A',['population'],'newly_lost_population == 0','monitoring','informational','Continue preparedness review',
  'Continue monitoring and preparedness review. No additional {access_term} loss was calculated under the current scenario assumptions.',
  'The evidence reports zero newly lost modelled accessibility; this does not establish real-world safety or remove the need for professional judgement.'),
 definition('B',['population','simulation'],'newly_lost_population > 0','accessibility_verification','high','Verify hypothetical accessibility loss',
  'Verify road accessibility, assess potential civilian support needs and review alternative access arrangements for the modelled estimate of {newly_lost_population} people with newly lost {access_term}.',
  'This is a calculated hypothetical scenario consequence, not evidence of stranded residents or historical isolation.'),
 definition('C',['population'],'unassociated_cells > 0','geographic_data_review','medium','Review population associations',
  'Verify local accessibility and review road coverage and association assumptions for {unassociated_cells} unassociated cells representing an estimated {unassociated_population} people.',
  'Unassociated population is not established to be isolated, vulnerable or physically inaccessible.'),
 definition('D',['boundary'],'potential_boundary_nodes > 0 or boundary_uncertain_population > 0 or affected_component_count > 0','boundary_verification','medium','Verify possible external connectivity',
  'Verify possible external routes before drawing isolation conclusions; consider a larger contextual network. The model identifies {potential_boundary_nodes} potential boundary-adjacent nodes.',
  'External connections remain unverified; missing modelled alternatives are not confirmed unavailable roads.'),
 definition('E',['direction'],'differing_accessibility_cells > 0','directional_access_review','medium','Review inbound and outbound access separately',
  'Verify both access directions and one-way restrictions: {differing_accessibility_cells} associated cells have differing inbound/outbound model indicators.',
  'Outbound travel does not guarantee inbound assistance; these are directed-network findings, not verified service access.'),
 definition('F',['route'],'route_lost or distance_changed','route_review','high','Review the requested route comparison',
  '{route_finding} Review the requested route and existing alternatives; verify current conditions before operational use.',
  'Distances are calculated from actual selected keyed road edges. No travel time or safe evacuation guarantee is inferred.'),
 definition('G',['environment'],'upper_class_segments > 0','environmental_review','informational','Review relative environmental exposure',
  'Consider reviewing environmental evidence and supplementary observations: {upper_class_segments} physical references are in the fixed study-network relative upper exposure class.',
  'This relative class is not a failure probability, predicted closure or emergency severity class; it does not select roads for disruption.'),
 definition('H',['facilities'],'emergency_readiness_verified == false','facility_data_gap','medium','Obtain verified facility readiness information',
  'Obtain current emergency facility availability and readiness information from responsible civil authorities before making facility-dependent decisions.',
  'Verified emergency readiness information is unavailable or incomplete; no facility locations, names, capacities or opening statuses are inferred.'),
 definition('I',['limitations'],'environmental_limitations_present','environmental_data_quality','informational','Retain environmental uncertainty',
  'Retain missing-weather, forest-height, reference-year and station-representativeness limitations; seek supplementary verified information where needed.',
  'Contextual historical station measurements are not forecasts. Missing values are not imputed and ordinary wind direction is not gust direction.'),
 definition('J',['population'],'uses_ghsl_estimates','population_methodology','informational','Interpret population estimates cautiously',
  'Treat population quantities as modelled estimates. Road proximity is an analytical association and does not establish demographic or medical vulnerability.',
  'The evidence uses GHSL estimates and conserved native cells, not exact current residents, households or individual support requirements.'),
]

REQUIRED_FIELDS={
 'population':('newly_lost_population','unassociated_cells','unassociated_population','uses_ghsl_estimates','structural_only'),
 'simulation':('scenario_type','explicit_assumptions'),
 'boundary':('potential_boundary_nodes','boundary_uncertain_population','affected_component_count'),
 'direction':('differing_accessibility_cells',),
 'route':('route_lost','distance_changed'),
 'environment':('upper_class_segments',),
 'facilities':('emergency_readiness_verified',),
 'limitations':('environmental_limitations_present',),
}


def validate_package(package):
 package=EvidencePackage.model_validate(package)
 content=package.model_dump(mode='json')
 if digest('evidence',{'identity':content['identity'],'records':content['records'],'limitations':content['limitations']})!=package.evidence_package_id:
  raise ValueError('Evidence package fingerprint differs')
 by_key={r.metric:r for r in package.records}
 if len(by_key)!=len(package.records): raise ValueError('Duplicate evidence metrics')
 for record in package.records:
  if digest('finding',record.model_dump(mode='json',exclude={'evidence_id'}))!=record.evidence_id:
   raise ValueError('Evidence finding fingerprint differs')
 # Essential population totals must reconcile before any advisory is generated.
 p=by_key.get('population')
 if not p or p.availability=='unavailable' or p.value is None: raise ValueError('Essential population impact evidence is missing')
 values=p.value
 required=('included_population','associated_population','unassociated_population','newly_lost_population','unassociated_cells','included_cells')
 for key in required:
  if key not in values or isinstance(values[key],bool) or not isinstance(values[key],(int,float)) or not math.isfinite(values[key]) or values[key]<0:
   raise ValueError('Invalid essential population metric: '+key)
 if not math.isclose(values['associated_population']+values['unassociated_population'],values['included_population'],rel_tol=0,abs_tol=1e-9):
  raise ValueError('Population evidence does not conserve associations')
 if not math.isclose(sum(v['estimated_population'] for v in values['categories'].values()),values['included_population'],rel_tol=0,abs_tol=1e-9):
  raise ValueError('Population evidence categories do not conserve population')
 for category in values['categories'].values():
  count=category['cell_count']; estimate=category['estimated_population']
  if isinstance(count,bool) or not isinstance(count,int) or count<0 or not isinstance(estimate,(int,float)) or not math.isfinite(estimate) or estimate<0:
   raise ValueError('Invalid population category values')
 if sum(c['cell_count'] for c in values['categories'].values())!=values['included_cells']:
  raise ValueError('Population category cell counts differ')
 if values['newly_lost_population']>values['included_population']+1e-9: raise ValueError('Lost estimate exceeds included population')
 lost=sum(values['categories'][key]['estimated_population'] for key in ('modelled_accessibility_lost','boundary_uncertain_impact'))
 if not math.isclose(lost,values['newly_lost_population'],rel_tol=0,abs_tol=1e-9):
  raise ValueError('Newly lost population disagrees with categories')
 expected_kinds={'population':'calculated_consequence','simulation':'hypothetical_assumptions',
  'boundary':'calculated_consequence','direction':'calculated_consequence','route':'calculated_consequence',
  'environment':'computed_exposure','weather':'observed_measurement','facilities':'unknown_information','limitations':'published_source'}
 for record in package.records:
  if record.availability!='unavailable' and record.evidence_kind!=expected_kinds.get(record.metric):
   raise ValueError('Observed, computed, hypothetical or unknown evidence kinds are inconsistent')
 route=by_key.get('route')
 if route and route.value and route.availability!='unavailable' and route.value.get('distance_changed'):
  for key in ('baseline_distance_m','scenario_distance_m','distance_difference_m'):
   v=route.value.get(key)
   if v is None or not isinstance(v,(int,float)) or not math.isfinite(v): raise ValueError('Route comparison distance unavailable or invalid')
  if route.value['baseline_distance_m']<0 or route.value['scenario_distance_m']<0 or not math.isclose(route.value['scenario_distance_m']-route.value['baseline_distance_m'],route.value['distance_difference_m'],rel_tol=0,abs_tol=1e-6):
   raise ValueError('Inconsistent route distances')
 # Strict JSON rejects nested NaN/Infinity that flexible metric dictionaries could conceal.
 json.dumps(content,allow_nan=False)
 return package


def evaluate(package):
 package=validate_package(package)
 records={r.metric:r for r in package.records}
 recommendations=[]; gaps=[]
 def available(key):
  return (key in records and records[key].availability!='unavailable' and records[key].value is not None
   and all(records[key].value.get(field) is not None for field in REQUIRED_FIELDS.get(key,())))
 p=records['population'].value
 def number(value): return format(value,',.2f') if not isinstance(value,int) else format(value,',d')
 values={k:number(v) if isinstance(v,(int,float)) and not isinstance(v,bool) else v for k,v in p.items()}
 values['access_term']='structural directed connectivity' if p['structural_only'] else 'directed accessibility to analytical anchors'
 for rule in RULES:
  missing=[key for key in rule['required_evidence'] if not available(key)]
  if missing:
   gaps.append({'finding_id':package.evidence_package_id+':missing:'+rule['rule_id'],'rule_id':rule['rule_id'],
    'evidence_ids':[records[k].evidence_id for k in missing if k in records],
    'finding':'Required evidence unavailable: '+', '.join(missing),
    'consequence':'This rule was not evaluated; no replacement quantity or recommendation was invented.'})
   continue
  rid=rule['rule_id']; active=False; local=dict(values)
  if rid=='A': active=p['newly_lost_population']==0
  elif rid=='B': active=p['newly_lost_population']>0
  elif rid=='C': active=p['unassociated_cells']>0
  elif rid=='D':
   v=records['boundary'].value; active=v['potential_boundary_nodes']>0 or v['boundary_uncertain_population']>0 or v['affected_component_count']>0
   local.update(potential_boundary_nodes=number(v['potential_boundary_nodes']))
  elif rid=='E':
   v=records['direction'].value; active=v['differing_accessibility_cells']>0
   local.update(differing_accessibility_cells=number(v['differing_accessibility_cells']))
  elif rid=='F':
   v=records['route'].value
   active=v['route_lost'] or v['distance_changed']
   if v['route_lost']: local['route_finding']='The explicitly requested route is unreachable within the scenario model.'
   else: local['route_finding']=f"The requested route distance changes from {number(v['baseline_distance_m'])} m to {number(v['scenario_distance_m'])} m (difference {number(v['distance_difference_m'])} m)."
  elif rid=='G':
   v=records['environment'].value; active=v['upper_class_segments']>0
   local.update(upper_class_segments=number(v['upper_class_segments']))
  elif rid=='H': active=not records['facilities'].value['emergency_readiness_verified']
  elif rid=='I': active=records['limitations'].value['environmental_limitations_present']
  elif rid=='J': active=p['uses_ghsl_estimates']
  if not active: continue
  ids=[records[k].evidence_id for k in rule['required_evidence']]
  priority='medium' if rid=='F' and not records['route'].value['route_lost'] else rule['priority']
  recommendations.append({'recommendation_id':digest('recommendation',{'package':package.evidence_package_id,'rule':rid,'version':RULESET_VERSION}),
   'rule_id':rid,'rule_version':rule['rule_version'],'category':rule['category'],'priority':priority,
   'title':rule['title'],'description':rule['recommendation_template'].format(**local),
   'rationale':rule['rationale_template'].format(**local),'evidence_ids':ids,
   'assumptions':records['population'].assumptions,'limitations':rule['limitations'],
   'human_verification_required':True,'suggested_authority_type':'Responsible civil preparedness and road-access professionals'})
 for record in package.records:
  if record.availability!='available':
   gaps.append({'finding_id':record.evidence_id+':gap','rule_id':None,'evidence_ids':[record.evidence_id],
    'finding':record.value.get('data_gap','Evidence is incomplete or unavailable.') if record.value else 'Evidence is unavailable.',
    'consequence':'Obtain verified information before making decisions dependent on this evidence.'})
 recommendations.sort(key=lambda r:({'high':0,'medium':1,'informational':2}[r['priority']],r['rule_id']))
 if len({r['rule_id'] for r in recommendations})!=len(recommendations): raise ValueError('Duplicate rule recommendation')
 situation=(f"The scenario represents {values['included_population']} estimated people in {values['included_cells']} included population cells. "
  f"Under its assumptions, newly lost {values['access_term']} represents an estimated {values['newly_lost_population']} people; "
  f"{values['unassociated_cells']} cells representing an estimated {values['unassociated_population']} people remain unassociated with road nodes. "
  'These are model estimates, not observed isolated residents or verified emergency-service access.')
 return {'situation_summary':situation,'recommendations':recommendations,'data_gaps':gaps,
  'situation_metrics':p,'scientific_limitations':LIMITATIONS}


def make_plan(package,identity):
 package=validate_package(package)
 plan_id=digest('plan',identity)
 return PreparednessPlan(plan_id=plan_id,scenario_id=package.scenario_id,simulation_id=package.simulation_id,
  impact_id=package.impact_id,evidence_package_id=package.evidence_package_id,**evaluate(package),
  generation_metadata={'identity':identity,'method':'Controlled templates populated only from validated structured evidence.',
   'external_inference':False,'credentials_required':False,'language':'en','deterministic_content':True})


def validate_plan(plan,package,identity):
 plan=PreparednessPlan.model_validate(plan); package=validate_package(package)
 expected=make_plan(package,identity)
 if plan.model_dump(mode='json')!=expected.model_dump(mode='json'):
  raise ValueError('Plan differs from verified evidence, controlled templates or documented rule priorities')
 ids={r.evidence_id for r in package.records}
 if any(not set(r.evidence_ids)<=ids for r in plan.recommendations): raise ValueError('Unknown recommendation evidence ID')
 return {'valid':True,'evidence_references_resolve':True,'identities_match':True,
  'controlled_numerical_claims':True,'no_unsupported_resource_or_facility_claims':True,
  'priorities_follow_rules':True,'hypothetical_evidence_distinct':True,'required_limitations_visible':True,
  'human_review_default':'draft','execution_mode':'local_deterministic_rules'}
