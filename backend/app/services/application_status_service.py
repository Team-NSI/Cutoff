"""Compose existing readiness helpers; never run acquisition or analytical builds."""
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.preprocessing_service import preprocessing_status
from backend.app.services.network_service import network_status
from backend.app.services.exposure_service import exposure_status
from backend.app.services.simulation_service import simulation_status,read_simulation,code_hashes as simulation_hashes
from backend.app.services.impact_service import impact_status
from backend.app.services.preparedness_service import preparedness_status
from backend.app.services.galileo_service import galileo_status
from backend.app.schemas.application_status import ApplicationStatus,CapabilityReadiness


def collect(function):
 try: return function(),None
 except (OSError,ValueError,KeyError,TypeError,RegistryError): return {},'Required local metadata is unavailable or invalid'


def simulation_inventory(service):
 root=service.resolve_path('data/results/simulations'); baseline=[]; exercises=[]
 if not root.exists(): return {'baseline_simulation_ids':baseline,'documented_hypothetical_simulation_ids':exercises}
 for folder in sorted(root.glob('sim_*')):
  try:
   simulation=read_simulation(service,folder.name)
   if simulation['identity']['code']!=simulation_hashes(): continue
   if simulation['request']['scenario_type']=='baseline': baseline.append(simulation['simulation_id'])
   elif simulation['request']['hypothetical_disruptions']: exercises.append(simulation['simulation_id'])
  except (OSError,ValueError,KeyError,TypeError): continue
 return {'baseline_simulation_ids':baseline,'documented_hypothetical_simulation_ids':exercises,
  'interpretation':'Saved explicit exercise assumptions over real sources; not historical closures or official operational approval.'}


def application_status(settings):
 # Reuse the existing pure SafeHaven status helper where it currently lives;
 # moving it would change its fingerprinted facility service and stale validated outputs.
 from backend.app.api.routes.safehaven import status_value as safehaven_status
 service=DatasetService(settings)
 dataset,de=collect(service.availability)
 preprocessing,pe=collect(lambda:preprocessing_status(settings))
 network,ne=collect(lambda:network_status(settings))
 exposure,ee=collect(lambda:exposure_status(settings))
 simulation,se=collect(lambda:simulation_status(settings))
 impact,ie=collect(lambda:impact_status(settings))
 preparedness,pre=collect(lambda:preparedness_status(settings))
 safehaven,she=collect(lambda:safehaven_status(settings))
 galileo,ge=collect(lambda:galileo_status().model_dump(mode='json'))
 inventory,inv_error=collect(lambda:simulation_inventory(service))
 capabilities={}
 def add(name,ready,error=None,operational='analysis_only',implemented=True,data=None,details=None,reasons=None):
  capabilities[name]=CapabilityReadiness(software_implemented=implemented,
   data_available=bool(ready) if data is None else data,demonstration_ready=bool(ready) and not error,
   operational_capability=operational,reasons=([error] if error else [])+(reasons or []),details=details or {})
 add('datasets',dataset.get('ready_for_analysis',False),de,details={'missing_required_dataset_ids':dataset.get('missing_required_datasets',[])},
  reasons=dataset.get('limitations',[]))
 add('preprocessing',preprocessing.get('preprocessing_ready',False),pe,details={'status':preprocessing.get('status'),'run_id':preprocessing.get('run_id')})
 add('network',network.get('network_ready',False),ne,details={'status':network.get('status'),'run_id':network.get('run_id')})
 add('exposure',exposure.get('exposure_ready',False),ee,details={'status':exposure.get('status'),'run_id':exposure.get('run_id')})
 add('simulation',simulation.get('simulation_ready',False),se,operational='exercise_only',details=inventory,reasons=simulation.get('reasons',[]))
 add('population_impact',impact.get('impact_ready',False),ie,operational='exercise_only',reasons=impact.get('reasons',[]))
 add('preparedness',preparedness.get('preparedness_ready',False),pre,operational='exercise_only',details={
  'execution_mode':preparedness.get('execution_mode'),'compatible_impact_ids':preparedness.get('compatible_impact_ids',[]),
  'external_inference_required':False,'review_authentication':'absent_demo_only'},reasons=preparedness.get('reasons',[]))
 add('public_facility_data',safehaven.get('facility_data_available',False),she,operational='unverified')
 add('facility_association',safehaven.get('facility_associations_ready',False),she,operational='unverified')
 add('conditional_routing',safehaven.get('routing_ready',False),she,operational='unverified',details={'routing_mode':safehaven.get('routing_mode')})
 add('warning_exercise_preview',safehaven.get('warning_exercise_preview_ready',False),she,operational='exercise_only',details={'transmitted':False,'official_warning':False})
 add('verified_emergency_destinations',safehaven.get('verified_emergency_destinations_available',False),she,operational='unverified',
  reasons=['Public facility existence is not verified emergency designation/open/readiness/capacity.'])
 add('galileo_receiver_evidence',galileo.get('receiver_evidence_available',False),ge,operational='not_implemented',implemented=False,
  details={'participation':galileo.get('galileo_participation','unknown'),'capability_reporting_implemented':True})
 add('independent_osnma_verification',galileo.get('backend_cryptographic_verification',False),ge,operational='not_implemented',implemented=False,
  details={'status':galileo.get('osnma_status','unavailable')})
 add('actual_ewss_delivery',safehaven.get('actual_ewss_delivery_available',False),she,operational='not_implemented',implemented=False)
 exercises=inventory.get('documented_hypothetical_simulation_ids',[])
 add('real_data_disruptive_scenario',bool(exercises),inv_error,operational='exercise_only',details={
  'simulation_ids':exercises,'approval_scope':'Explicit saved exercise assumptions only; no official operational approval implied.'},
  reasons=[] if exercises else ['No documented disruptive real-data exercise is saved; provide explicit hypothetical physical-road changes.'])
 from backend.app.services.satellite_service import satellite_status
 satellite,satellite_error=collect(lambda:satellite_status(settings))
 add('satellite_observations',satellite.get('analysis_ready',False),satellite_error,operational='analysis_only',data=satellite.get('acquisitions_available',False),details={'run_id':satellite.get('run_id'),'exploratory_only':True},reasons=satellite.get('reasons',[]))
 from backend.app.services.galileo_analysis_service import analysis_status
 navigation,nav_error=collect(lambda:analysis_status(settings))
 for name,key in [('galileo_navigation_data','navigation_data_available'),('galileo_computational_analysis','computational_analysis_available'),('galileo_modelled_visibility','modelled_visibility_available'),('galileo_modelled_geometry','modelled_geometry_available')]:
  add(name,navigation.get(key,False),nav_error,operational='analysis_only',details={'run_id':navigation.get('run_id'),'receiver_observations':False,'independently_validated_orbits':False},reasons=navigation.get('reasons',[]))
 required=('datasets','preprocessing','network','exposure','simulation','population_impact','preparedness')
 return ApplicationStatus(capabilities=capabilities,baseline_backend_demo_ready=all(capabilities[k].demonstration_ready for k in required),limitations=[
  'Backend health is liveness only. Each capability separates software, data, demonstration and operational interpretation.',
  'Baseline demo readiness excludes optional SafeHaven/receiver/delivery capabilities; unavailable optional evidence does not block core analysis.',
  'Existing subsystem simulation_ready flags retain their original contracts; use this capability map or dedicated simulation status for defensive exercises.',
  'No frontend rendering is verified by backend HTTP tests. No operational emergency readiness or safety is certified.',
  'Human review is unauthenticated demonstration functionality. Local processing alone does not establish GDPR compliance.',
  'Facilities are not verified emergency destinations, Galileo participation is unknown, OSNMA verification and actual EWSS delivery are unavailable.'])
