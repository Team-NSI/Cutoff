"""Isolated synthetic facility fixtures; application integration uses approved real LIPAS only."""
from datetime import datetime,timedelta,timezone
from copy import deepcopy
import json
import socket
import geopandas as gpd
import networkx as nx
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from pyproj import Transformer
from shapely.geometry import LineString
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.main import create_app
from backend.app.geospatial.road_preprocessing import stable_id
from backend.app.schemas.safehaven import (Facility,FactEvidence,FacilityCatalog,SafeHavenRouteRequest,
 GalileoStatus,AlertPreviewRequest,AlertPreview,MODE)
from backend.app.safehaven.facility_model import destination_status,associate_facility
from backend.app.services.safehaven_service import (load_facilities,facility_data_status,route_to_facility,
 build_facility_outputs,UnknownFacility,InvalidOrigin,DestinationUnverified,FacilitiesUnavailable)
from backend.app.services.galileo_service import galileo_status
from backend.app.services.alert_preview_service import preview_alert
from backend.app.services.dataset_service import DatasetService
from backend.app.services.simulation_service import read_simulation,code_hashes as sim_hashes
from backend.app.services.preparedness_service import read_content,ROOT as PLAN_ROOT
from backend.app.simulation.network_model import physical_mapping
from backend.app.simulation.crisis_engine import logical_graph_fingerprint
from backend.app.schemas.simulation import SimulationRequest
from scripts.import_lipas_facilities import normalize_records,import_source

SIM='sim_'+'0'*32


@pytest.fixture
def facility():
 now=datetime(2026,1,1,tzinfo=timezone.utc)
 lon,lat=Transformer.from_crs(3067,4326,always_xy=True).transform(320050,6820000)
 return Facility(facility_id=stable_id('facility',['isolated_unit','one']),original_source_id='one',
  name='Synthetic fixture only',published_category='School',longitude=lon,latitude=lat,
  source_dataset_id='isolated_unit',source_url='https://example.test/unit',license='Isolated fixture only',
  attribution='Synthetic unit test',existence_evidence=FactEvidence(source_url='https://example.test/unit',
   source_record_id='one',checked_at=now,statement='Synthetic fixture evidence confined to automated tests.'))


@pytest.fixture
def graph():
 g=nx.MultiDiGraph(crs='EPSG:3067')
 for n,x,y in [(1,320000,6820000),(2,320100,6820000),(3,320200,6820100)]: g.add_node(n,x=x,y=y)
 for u,v,k,points in [(1,2,0,[(320000,6820000),(320050,6820030),(320100,6820000)]),
   (1,2,7,[(320000,6820000),(320100,6820000)]),(2,3,0,[(320100,6820000),(320200,6820100)])]:
  geom=LineString(points)
  g.add_edge(u,v,key=k,geometry=geom,metric_length_m=geom.length,edge_id=f'unit-{u}-{v}-{k}',
   physical_segment_id=f'unit-{u}-{v}-{k}',osmid=f'unit-{u}-{v}-{k}',oneway=True,geometry_origin='source_geometry')
 return g


def test_public_school_does_not_establish_shelter_or_capacity(facility):
 result=destination_status(facility,datetime(2026,1,2,tzinfo=timezone.utc))
 assert result['classification']=='verified_public_facility' and not result['verified_emergency_destination']
 assert result['official_emergency_designation']=='unknown' and result['current_availability']=='unknown'
 assert result['current_readiness']=='unknown' and result['capacity'] is None


@pytest.mark.parametrize('field,value',[('emergency_designation','official_shelter'),('availability','open'),('readiness','ready'),('capacity',100)])
def test_unsupported_published_facts_rejected(facility,field,value):
 data=facility.model_dump(mode='json'); data[field]=value
 with pytest.raises(ValidationError): Facility.model_validate(data)


def test_current_status_requires_official_designation_and_fresh_evidence(facility):
 checked=datetime(2026,1,2,tzinfo=timezone.utc)
 evidence=FactEvidence(source_url='https://example.test/official',source_record_id='unit',checked_at=checked,
  observation_at=checked,valid_until=checked+timedelta(days=1),authority='official_public_authority',
  statement='Isolated unit fixture of explicitly recorded authority evidence.')
 data=facility.model_dump(); data.update(emergency_designation='official_shelter',designation_evidence=evidence,
  availability='open',availability_evidence=evidence,readiness='ready',readiness_evidence=evidence)
 published=Facility.model_validate(data)
 assert destination_status(published,checked)['verified_emergency_destination']
 assert not destination_status(published,checked+timedelta(days=2))['verified_emergency_destination']
 assert not destination_status(published,checked)['space_guaranteed']
 data['designation_evidence']=evidence.model_copy(update={'authority':'public_source'})
 with pytest.raises(ValidationError,match='official'): Facility.model_validate(data)
 data=facility.model_dump(); data.update(availability='open',availability_evidence=facility.existence_evidence)
 with pytest.raises(ValidationError,match='validity'): Facility.model_validate(data)


@pytest.mark.parametrize('field,value',[('longitude',181),('latitude',-91),('longitude',float('nan')),('latitude',float('inf')),
 ('facility_id','facility_'+'0'*24),('capacity',-1),('public_information_only',False)])
def test_invalid_facility_coordinates_and_identity(facility,field,value):
 data=facility.model_dump(); data[field]=value
 with pytest.raises(ValidationError): Facility.model_validate(data)


def test_duplicate_source_ids_rejected_but_colocated_distinct_ids_preserved(facility):
 with pytest.raises(ValidationError): FacilityCatalog(facilities=[facility,facility])
 other=facility.model_copy(update={'original_source_id':'two','facility_id':stable_id('facility',['isolated_unit','two']),
  'existence_evidence':facility.existence_evidence.model_copy(update={'source_record_id':'two'})})
 assert len(FacilityCatalog(facilities=[facility,other]).facilities)==2


def test_metric_association_threshold_and_boundary_flags(graph,facility):
 association=associate_facility(graph,facility,{'1'},maximum_distance_m=50.1)
 assert association.association_valid and association.distance_m==pytest.approx(50,abs=1e-6)
 assert association.potential_boundary_node and not association.physical_access_verified
 assert not associate_facility(graph,facility,set(),49).association_valid
 outside=facility.model_copy(update={'longitude':facility.longitude+.1})
 unmatched=associate_facility(graph,outside,set(),1e6)
 assert not unmatched.association_valid and not unmatched.within_road_geometry_envelope
 assert unmatched.distance_m is not None


def test_normalizer_preserves_raw_facts_and_unknown_timestamp_zone():
 raw=[{'sportsPlaceId':1,'name':'Isolated fixture','type':{'name':'Gym','typeCode':2120},
  'owner':'Municipality','lastModified':'2025-01-01 12:00:00','location':{'coordinates':{'wgs84':{'lon':23.64,'lat':61.46}}}},
  {'sportsPlaceId':2,'type':{'name':'Walking route/outdoor route'},'owner':'Municipality'}]
 meta={'retrieved_at':'2026-01-01T00:00:00Z','url':'https://example.test/unit','sha256':'0'*64}
 catalog,excluded=normalize_records(raw,meta)
 assert len(catalog.facilities)==1 and len(excluded)==1
 f=catalog.facilities[0]
 assert f.longitude==23.64 and f.source_reference_timestamp is None
 assert f.supporting_source_records[0]['last_modified_as_published']=='2025-01-01 12:00:00'
 assert f.capacity is None and f.emergency_designation=='unknown'
 assert normalize_records(raw,meta)[0]==catalog


def test_galileo_unavailable_cannot_be_promoted_to_authenticated():
 status=galileo_status()
 assert not status.receiver_evidence_available and status.galileo_participation=='unknown'
 assert status.osnma_status=='unavailable' and not status.backend_cryptographic_verification
 assert status.authentication_method is None and status.observation_timestamp is None
 assert status.supported_positioning_inputs==[] and not status.live_ewss_delivery
 with pytest.raises(ValidationError): GalileoStatus.model_validate({**status.model_dump(),'receiver_evidence_available':True})
 with pytest.raises(ValidationError): GalileoStatus.model_validate({**status.model_dump(),'osnma_status':'authenticated'})


def test_no_coordinate_history_or_unsupported_walk_mode_accepted(facility):
 base={'simulation_id':SIM,'origin_node_id':'1','facility_id':facility.facility_id}
 with pytest.raises(ValidationError): SafeHavenRouteRequest(**base,latitude=61.4,longitude=23.6)
 with pytest.raises(ValidationError): SafeHavenRouteRequest(**{**base,'routing_mode':'walking'})
 assert SafeHavenRouteRequest(**base).routing_mode==MODE


def unit_routing_context(monkeypatch,graph,facility):
 import backend.app.services.safehaven_service as module
 request=SimulationRequest(scenario_id='hannes_2025',scenario_type='baseline',weather_timestamp='2025-12-27T22:00:00Z',
  description='Synthetic unit rehearsal only',model_configuration_version='1.0.0')
 sim={'identity':{'code':sim_hashes(),'network_run_id':'isolated-unit'},'request':request.model_dump(mode='json'),
  'source_records':{'baseline_network':{'local_path':'unit.graphml'},'physical_segment_mapping':{'local_path':'unit-map.json'}},
  'applied_hypothetical_changes':[],'boundary_uncertainty':{'external_connectivity':'unverified'}}
 association=associate_facility(graph,facility,{'1'},100).model_dump(mode='json')
 association['associated_node_id']='3'  # Explicit isolated directed routing fixture, not application association.
 monkeypatch.setattr(module,'read_simulation',lambda *args:sim)
 monkeypatch.setattr(module,'verify_recorded_sources',lambda *args:None)
 monkeypatch.setattr(module,'get_facility',lambda *args:(facility,association,{'identity':{'network_run_id':'isolated-unit'}}))
 monkeypatch.setattr(module,'load_baseline',lambda *args:graph)
 return module,sim,association


def test_local_directed_facility_routes_unreachable_and_immutable(tmp_path,monkeypatch,graph,facility):
 module,sim,association=unit_routing_context(monkeypatch,graph,facility)
 (tmp_path/'unit-map.json').write_text(json.dumps(physical_mapping(graph)))
 settings=Settings(_env_file=None,project_root=tmp_path); original=logical_graph_fingerprint(graph)
 body=SafeHavenRouteRequest(simulation_id=SIM,origin_node_id='1',facility_id=facility.facility_id)
 result=route_to_facility(settings,body)
 assert result.status=='modelled_route_available'
 assert result.comparison['baseline']['route']['properties']['edges'][0]['key']=='7'
 assert result.comparison['baseline']['distance_m']==pytest.approx(100+2**.5*100)
 assert not result.destination_status['verified_emergency_destination']
 assert logical_graph_fingerprint(graph)==original
 inbound=route_to_facility(settings,body.model_copy(update={'direction':'inbound'}))
 assert inbound.status=='unreachable_within_model' and inbound.comparison['scenario']['distance_m'] is None
 with pytest.raises(DestinationUnverified): route_to_facility(settings,body.model_copy(update={'purpose':'conditional_emergency_destination'}))
 with pytest.raises(InvalidOrigin): route_to_facility(settings,body.model_copy(update={'origin_node_id':'missing'}))
 association['association_valid']=False; association['associated_node_id']=None
 assert route_to_facility(settings,body).status=='network_association_unavailable'
 assert not list(tmp_path.glob('data/results/safehaven/routes/*'))


def test_hypothetical_facility_route_lost_without_touching_parallel_baseline(tmp_path,monkeypatch,graph,facility):
 module,sim,association=unit_routing_context(monkeypatch,graph,facility)
 mapping=physical_mapping(graph); target=graph[2][3][0]['physical_segment_id']
 (tmp_path/'unit-map.json').write_text(json.dumps(mapping))
 sim['request'].update(scenario_type='storm_rehearsal',hypothetical_disruptions=[{'physical_segment_id':target,
  'availability':'unavailable','hypothetical':True,'reason':'Explicit isolated unit scenario assumption.'}])
 result=route_to_facility(Settings(_env_file=None,project_root=tmp_path),SafeHavenRouteRequest(simulation_id=SIM,origin_node_id='1',facility_id=facility.facility_id))
 assert result.comparison['baseline']['available'] and not result.comparison['scenario']['available']
 assert result.status=='unreachable_within_model' and graph.has_edge(2,3,0)


def test_missing_artifacts_report_honest_empty_catalog(tmp_path):
 from backend.app.schemas.dataset import DatasetRegistry
 service=DatasetService(Settings(_env_file=None,project_root=tmp_path)); service.save(DatasetRegistry())
 with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
  status=client.get('/api/v1/safehaven/status')
  assert status.status_code==200 and not status.json()['facility_data_available'] and not status.json()['phase10_fully_ready']
  assert client.get('/api/v1/safehaven/facilities').json()['facilities']==[]
  assert client.get('/api/v1/safehaven/layers').json()['features']==[]
  assert client.get('/api/v1/safehaven/facilities/bad').status_code==422
  assert client.get('/api/v1/safehaven/galileo/status').json()['osnma_status']=='unavailable'
  assert str(tmp_path) not in status.text


def real_artifacts():
 settings=Settings(_env_file=None); service=DatasetService(settings)
 catalog,associations,report=load_facilities(settings)
 current=[]
 for folder in service.resolve_path(PLAN_ROOT).glob('plan_*'):
  try:
   plan,_=read_content(service,folder.name)
   sim=read_simulation(service,plan.simulation_id)
   if sim['request']['scenario_type']=='baseline': current.append(plan)
  except ValueError: continue
 assert current
 return settings,service,catalog,associations,report,sorted(current,key=lambda p:p.plan_id)[-1]


def test_real_facility_sources_associations_route_and_api(monkeypatch):
 settings,service,catalog,associations,report,plan=real_artifacts()
 original_registry=service.manifest.read_bytes()
 assert len(catalog.facilities)==10 and sum(a['association_valid'] for a in associations.values())==8
 for f in catalog.facilities:
  assert f.emergency_designation=='unknown' and f.readiness=='unknown' and f.availability=='unknown' and f.capacity is None
  assert f.supporting_source_records[0]['published_owner']=='Municipality'
 facility=next(f for f in catalog.facilities if associations[f.facility_id]['association_valid'])
 network=json.loads(service.resolve_path(service.get('network_model_report').local_path).read_text())
 origin=network['routing_verification']['origin']
 def blocked(*args,**kwargs): raise AssertionError('No external route or telemetry requests permitted')
 monkeypatch.setattr(socket.socket,'connect',blocked); monkeypatch.setattr(socket,'create_connection',blocked)
 response=route_to_facility(settings,SafeHavenRouteRequest(simulation_id=plan.simulation_id,origin_node_id=origin,facility_id=facility.facility_id))
 assert response.status=='modelled_route_available' and response.comparison['distance_difference_m']==0
 assert response.comparison['baseline']['distance_m']==response.comparison['scenario']['distance_m']
 assert response.routing_mode==MODE and not response.destination_status['verified_emergency_destination']
 assert service.manifest.read_bytes()==original_registry
 with TestClient(create_app(settings)) as client:
  assert client.get('/api/v1/safehaven/status').json()['routing_ready']
  assert not client.get('/api/v1/safehaven/status').json()['verified_emergency_destinations_available']
  assert len(client.get('/api/v1/safehaven/facilities').json()['facilities'])==10
  assert client.get('/api/v1/safehaven/facilities/'+facility.facility_id).json()['association']['association_valid']
  layers=client.get('/api/v1/safehaven/layers')
  assert layers.status_code==200 and len(layers.json()['features'])==10 and f'"{PROJECT_ROOT}' not in layers.text
  body={'simulation_id':plan.simulation_id,'origin_node_id':origin,'facility_id':facility.facility_id}
  assert client.post('/api/v1/safehaven/route',json=body).status_code==200
  assert client.post('/api/v1/safehaven/accessibility',json=body).status_code==200
  assert client.post('/api/v1/safehaven/route',json={**body,'purpose':'conditional_emergency_destination'}).status_code==409
  assert client.post('/api/v1/safehaven/route',json={**body,'routing_mode':'walking'}).status_code==422
  assert client.post('/api/v1/safehaven/route',json={**body,'origin_node_id':'missing'}).status_code==422
  assert client.post('/api/v1/safehaven/route',json={**body,'facility_id':'facility_'+'0'*24}).status_code==404
  assert client.post('/api/v1/safehaven/route',json={**body,'simulation_id':SIM}).status_code==404
  assert client.post('/api/v1/safehaven/route',json={**body,'latitude':61.4}).status_code==422
  assert 'SafeHavenRouteResult' in client.get('/openapi.json').json()['components']['schemas']


def test_real_unchanged_facility_processing_preserves_bytes():
 settings,service,catalog,associations,report,plan=real_artifacts()
 paths=[service.resolve_path(o['local_path']) for o in report['outputs']]+[service.manifest]
 before={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}
 repeat,reused=build_facility_outputs(settings)
 assert reused and repeat==report
 assert before=={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}
 imported=import_source(settings,'data/raw/facilities/lipas/pirkkala_1500m_page_1.json')
 assert imported['selected_records']==10
 assert before=={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}


def test_real_preview_is_local_exercise_only_and_deterministic(monkeypatch):
 settings,service,catalog,associations,report,plan=real_artifacts()
 def blocked(*args,**kwargs): raise AssertionError('No alert transport permitted')
 monkeypatch.setattr(socket.socket,'connect',blocked); monkeypatch.setattr(socket,'create_connection',blocked)
 body=AlertPreviewRequest(plan_id=plan.plan_id,simulation_id=plan.simulation_id)
 preview=preview_alert(settings,body)
 assert preview.status=='Exercise' and preview.preview_only and not preview.transmitted
 assert not preview.received_from_satellite and not preview.official_public_warning and not preview.official_approval_verified
 assert preview.severity==preview.urgency==preview.certainty=='Unknown' and preview.area is None
 assert preview.review_status=='draft' and 'EXERCISE' in preview.description
 folder=service.resolve_path('data/results/safehaven/alerts/'+preview.preview_id)
 before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
 assert preview_alert(settings,body)==preview
 assert before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
 with TestClient(create_app(settings)) as client:
  response=client.post('/api/v1/safehaven/alerts/preview',json=body.model_dump(mode='json'))
  assert response.status_code==200 and not response.json()['transmitted'] and f'"{PROJECT_ROOT}' not in response.text
  assert client.post('/api/v1/safehaven/alerts/preview',json={**body.model_dump(),'severity':'Severe'}).status_code==422
  assert client.post('/api/v1/safehaven/alerts/preview',json={**body.model_dump(),'plan_id':'plan_'+'0'*32}).status_code==404
 with pytest.raises(ValidationError): AlertPreview.model_validate({**preview.model_dump(),'transmitted':True})


def test_changed_facility_source_or_output_cannot_be_used(monkeypatch):
 settings,service,catalog,associations,report,plan=real_artifacts()
 original=DatasetService.fingerprint
 def changed(service,entry):
  data=original(service,entry)
  if entry.dataset_id=='safehaven_facilities': data['sha256_checksum']='0'*64
  return data
 monkeypatch.setattr(DatasetService,'fingerprint',changed)
 assert not facility_data_status(settings)['ready']
 with pytest.raises(FacilitiesUnavailable): load_facilities(settings)
