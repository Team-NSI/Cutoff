"""Versioned public facility associations and local saved-scenario route comparisons."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import tempfile
from backend.app.config import PROJECT_ROOT
from backend.app.geospatial.raster_io import sha256
from backend.app.geospatial.road_preprocessing import stable_id
from backend.app.schemas.safehaven import (Facility,FacilityCatalog,FacilityAssociation,SafeHavenRouteRequest,
 SafeHavenRouteResult,LIMITATIONS,MODE,VERSION)
from backend.app.schemas.dataset import Dataset,ValidationReport
from backend.app.schemas.simulation import SimulationRequest
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.network_service import read_network,network_status,load_baseline
from backend.app.services.simulation_service import (read_simulation,verify_recorded_sources,code_hashes as simulation_hashes,
 SnapshotConflict,simulation_status)
from backend.app.simulation.scenario_model import apply_hypothetical_changes
from backend.app.simulation.crisis_engine import compare_routes,logical_graph_fingerprint
from backend.app.safehaven.facility_model import associate_facility,destination_status

SOURCE_ID='safehaven_facility_source'
REPORT_ID='safehaven_facility_report'
OUTPUT_IDS=('safehaven_facilities','safehaven_facility_associations','safehaven_facility_geojson')
CODE_FILES=('backend/app/schemas/safehaven.py','backend/app/safehaven/facility_model.py','backend/app/services/safehaven_service.py')

class UnknownFacility(LookupError): pass
class FacilitiesUnavailable(ValueError): pass
class InvalidOrigin(ValueError): pass
class DestinationUnverified(ValueError): pass


def code_hashes(): return {p:sha256(PROJECT_ROOT/p) for p in CODE_FILES}


def verified_entry(service,key):
 entry=service.get(key)
 if not entry or entry.data_category!='real' or entry.status!='validated' or not entry.validation or not entry.validation.valid or not entry.local_path or service.public_entry(entry)['status']!='validated':
  raise FacilitiesUnavailable('Validated public facility artifacts unavailable')
 if service.fingerprint(entry)['sha256_checksum']!=entry.sha256_checksum: raise FacilitiesUnavailable('Facility artifact checksum mismatch')
 return entry


def build_facility_outputs(settings,maximum_distance_m=250):
 service=DatasetService(settings); source=verified_entry(service,SOURCE_ID)
 if not network_status(settings)['network_ready']: raise ValueError('Validated existing road graph required')
 graph=read_network(settings); graph_record=service.get('baseline_network')
 # Verify network report and geometry bytes before publishing derived facility associations.
 if service.fingerprint(graph_record)['sha256_checksum']!=graph_record.sha256_checksum: raise ValueError('Network checksum mismatch')
 network_report_entry=service.get('network_model_report')
 if service.fingerprint(network_report_entry)['sha256_checksum']!=network_report_entry.sha256_checksum: raise ValueError('Network report checksum mismatch')
 network=json.loads(service.resolve_path(network_report_entry.local_path).read_text())
 catalog=FacilityCatalog.model_validate_json(service.resolve_path(source.local_path).read_text())
 boundary={r['node_id'] for r in network['boundary']['potential_boundary_adjacent_nodes']}
 identity={'model_version':VERSION,'code':code_hashes(),'source_checksum':source.sha256_checksum,
  'source_dataset_id':source.dataset_id,'network_checksum':graph_record.sha256_checksum,
  'network_run_id':graph_record.provenance['run_id'],'boundary_report_checksum':network_report_entry.sha256_checksum,
  'maximum_distance_m':maximum_distance_m}
 run_id=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
 parent=service.resolve_path('data/processed/facilities/hannes_2025'); final=parent/run_id
 if final.exists():
  report=json.loads((final/'report.json').read_text()); verify_outputs(service,report)
  if not facility_data_status(settings)['ready']: publish(service,report)
  return report,True
 associations=[associate_facility(graph,f,boundary,maximum_distance_m).model_dump(mode='json') for f in catalog.facilities]
 features=[{'type':'Feature','geometry':{'type':'Point','coordinates':[f.longitude,f.latitude]},
  'properties':{**f.model_dump(mode='json'),'association':a,'existence_type_only':True,
   'emergency_readiness_not_inferred':True}} for f,a in zip(catalog.facilities,associations)]
 records=[('safehaven_facilities','facilities.json','json',None),('safehaven_facility_associations','associations.json','json',None),
  ('safehaven_facility_geojson','facilities.geojson','geojson','EPSG:4326')]
 parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=parent,prefix='.facilities-') as tmp:
  stage=Path(tmp)/'complete'; stage.mkdir()
  atomic_json(stage/'facilities.json',catalog.model_dump(mode='json')); atomic_json(stage/'associations.json',{'associations':associations})
  atomic_json(stage/'facilities.geojson',{'type':'FeatureCollection','features':features})
  restored=FacilityCatalog.model_validate_json((stage/'facilities.json').read_text())
  if restored!=catalog or len({a['facility_id'] for a in associations})!=len(catalog.facilities): raise ValueError('Facility output identity mismatch')
  for a in associations: FacilityAssociation.model_validate(a)
  outputs=[{'dataset_id':key,'local_path':(final/name).relative_to(service.root).as_posix(),'sha256_checksum':sha256(stage/name),
   'file_format':fmt,'crs':crs} for key,name,fmt,crs in records]
  report={'run_id':run_id,'identity':identity,'facility_count':len(catalog.facilities),
   'associated_count':sum(a['association_valid'] for a in associations),
   'unassociated_count':sum(not a['association_valid'] for a in associations),'outputs':outputs,
   'source_metadata':{'dataset_id':source.dataset_id,'license':source.license,'attribution':source.attribution,
    'source_url':str(source.source_url) if source.source_url else None,'provenance':source.provenance},
   'validation':{'valid':True,'unique_source_ids':True,'coordinates_valid':True,'unmatched_preserved':True,
    'no_emergency_readiness_inferred':True,'metric_associations':True},'limitations':LIMITATIONS}
  atomic_json(stage/'report.json',report)
  if service.fingerprint(source)['sha256_checksum']!=identity['source_checksum']: raise ValueError('Facility source changed during build')
  stage.rename(final)
 publish(service,report)
 return report,False


def verify_outputs(service,report):
 for record in report['outputs']:
  if sha256(service.resolve_path(record['local_path']))!=record['sha256_checksum']: raise ValueError('Facility derived output checksum mismatch')


def publish(service,report):
 now=datetime.now(timezone.utc); registry=service.load()
 ids=set(OUTPUT_IDS)|{REPORT_ID}; entries=[e for e in registry.datasets if e.dataset_id not in ids]
 final=Path(report['outputs'][0]['local_path']).parent.as_posix()
 for output in report['outputs']+[{'dataset_id':REPORT_ID,'local_path':final+'/report.json','file_format':'json','crs':None}]:
  path=service.resolve_path(output['local_path'])
  if output.get('sha256_checksum') and sha256(path)!=output['sha256_checksum']: raise ValueError('Facility publication checksum mismatch')
  entry=Dataset(dataset_id=output['dataset_id'],name=output['dataset_id'].replace('_',' ').capitalize(),
   provider='CutOff Rehearse public source derivation',data_category='real',representation='derived',status='validated',
   local_path=output['local_path'],file_format=output['file_format'],crs=output.get('crs'),acquisition_timestamp=now,
   license=report['source_metadata']['license'],attribution=report['source_metadata']['attribution'],
   validation=ValidationReport(valid=True,checked_at=now,kind='public_facility_association',details=report['validation']),
   provenance={'run_id':report['run_id'],'identity':report['identity'],'source_metadata':report['source_metadata']},limitations=LIMITATIONS)
  entries.append(entry.model_copy(update=service.fingerprint(entry)))
 replacements={e.dataset_id:e for e in entries if e.dataset_id in ids}
 original_ids={e.dataset_id for e in registry.datasets}
 registry.datasets=[replacements.get(e.dataset_id,e) for e in registry.datasets]+[e for key,e in replacements.items() if key not in original_ids]
 service.save(registry)


def facility_data_status(settings):
 service=DatasetService(settings)
 if service.get(REPORT_ID) is None: return {'ready':False,'data_available':False,'reason':'No validated public facility generation; acquisition/build pending'}
 try:
  entry=verified_entry(service,REPORT_ID); report=json.loads(service.resolve_path(entry.local_path).read_text())
  if report['identity']['code']!=code_hashes(): raise ValueError('Facility model changed')
  source=verified_entry(service,SOURCE_ID)
  graph=service.get('baseline_network')
  if source.sha256_checksum!=report['identity']['source_checksum'] or not graph or graph.sha256_checksum!=report['identity']['network_checksum'] or not network_status(settings)['network_ready']:
   raise ValueError('Facility source/network generation changed')
  verify_outputs(service,report)
  for key in OUTPUT_IDS:
   derived=verified_entry(service,key)
   if derived.provenance.get('run_id')!=report['run_id']: raise ValueError('Facility generation mismatch')
  return {'ready':True,'data_available':report['facility_count']>0,'report':report}
 except (OSError,ValueError,KeyError,TypeError): return {'ready':False,'data_available':False,'reason':'Facility artifacts are stale, missing or invalid'}


def load_facilities(settings):
 state=facility_data_status(settings)
 if not state['ready']: raise FacilitiesUnavailable(state['reason'])
 service=DatasetService(settings)
 catalog=FacilityCatalog.model_validate_json(service.resolve_path(service.get('safehaven_facilities').local_path).read_text())
 associations=json.loads(service.resolve_path(service.get('safehaven_facility_associations').local_path).read_text())['associations']
 return catalog,{a['facility_id']:a for a in associations},state['report']


def get_facility(settings,facility_id):
 catalog,associations,report=load_facilities(settings)
 for f in catalog.facilities:
  if f.facility_id==facility_id: return f,associations[f.facility_id],report
 raise UnknownFacility('Unknown public facility ID')


def route_to_facility(settings,request):
 request=SafeHavenRouteRequest.model_validate(request.model_dump() if isinstance(request,SafeHavenRouteRequest) else request)
 service=DatasetService(settings); simulation=read_simulation(service,request.simulation_id)
 if simulation['identity']['code']!=simulation_hashes(): raise SnapshotConflict('Saved simulation code differs; create a compatible simulation')
 verify_recorded_sources(service,simulation['source_records'])
 facility,association,report=get_facility(settings,request.facility_id)
 if report['identity']['network_run_id']!=simulation['identity']['network_run_id']: raise ValueError('Facility and simulation network generations differ')
 baseline=load_baseline(service.resolve_path(simulation['source_records']['baseline_network']['local_path']))
 mapping=json.loads(service.resolve_path(simulation['source_records']['physical_segment_mapping']['local_path']).read_text())
 from backend.app.routing.baseline import resolve_node
 try: resolve_node(baseline,request.origin_node_id)
 except ValueError: raise InvalidOrigin('Origin must be an existing analytical road node') from None
 original=logical_graph_fingerprint(baseline)
 scenario,_=apply_hypothetical_changes(baseline,mapping,SimulationRequest.model_validate(simulation['request']))
 status=destination_status(facility)
 if request.purpose=='conditional_emergency_destination' and not status['verified_emergency_destination']:
  raise DestinationUnverified('No verified current emergency designation/open/readiness evidence for this facility; authority assessment remains available')
 comparison=None
 if association['association_valid']:
  origin,destination=(request.origin_node_id,association['associated_node_id']) if request.direction=='outbound' else (association['associated_node_id'],request.origin_node_id)
  comparison=compare_routes(baseline,scenario,origin,destination)
  outcome='modelled_route_available' if comparison['scenario']['available'] else 'unreachable_within_model'
 else: outcome='network_association_unavailable'
 if original!=logical_graph_fingerprint(baseline): raise ValueError('SafeHaven routing changed baseline')
 return SafeHavenRouteResult(simulation_id=request.simulation_id,facility=facility,destination_status=status,
  association=association,origin_node_id=request.origin_node_id,origin_association={'method':'explicit_existing_analytical_road_node',
   'physical_access_verified':False,'citizen_coordinates_supplied_or_persisted':False},direction=request.direction,
  comparison=comparison,assumptions=simulation['applied_hypothetical_changes'],boundary_uncertainty=simulation['boundary_uncertainty'],
  status=outcome,message='Modelled route available under the specified exercise assumptions.' if outcome=='modelled_route_available' else
  'No route or association available within this model; real-world inaccessibility is not established.',limitations=LIMITATIONS)
