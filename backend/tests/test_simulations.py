"""Synthetic geometry stays in isolated tests; real integration uses baseline only."""
from copy import deepcopy
import json
from pathlib import Path
import networkx as nx
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from pyproj import Transformer
from shapely import transform
from shapely.geometry import LineString,mapping as geometry_mapping,shape
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.main import create_app
from backend.app.schemas.simulation import (SimulationRequest,RoadAvailabilityChange,RouteSelection,
    SourceRecord,SimulationResult,SimulationSummary,SimulationLayers,LIMITATIONS)
from backend.app.geospatial.road_preprocessing import stable_id,identifier
from backend.app.geospatial.study_area import Scenario,StudyArea
from backend.app.simulation.network_model import physical_mapping
from backend.app.simulation.scenario_model import apply_hypothetical_changes,InvalidScenario
from backend.app.simulation.crisis_engine import run_analysis,compare_routes,logical_graph_fingerprint,build_layers
from backend.app.services.dataset_service import DatasetService
from backend.app.services.simulation_service import (create_simulation,read_simulation,saved_layers,replay_route,
    simulation_fingerprint,simulation_status,verified_inputs,InputsUnavailable,SnapshotConflict,UnknownSimulation,
    UnknownScenario,UnknownObservation,summary_of,code_hashes,ROOT)


@pytest.fixture
def graph():
    g=nx.MultiDiGraph(crs='EPSG:3067')
    for node,x,y in [(1,320000,6820000),(2,320100,6820000),(3,320200,6820000),(4,320100,6820100),(5,320600,6820000)]:
        g.add_node(node,x=x,y=y)
    for u,v,key,segment,osmid,coords in [
        (1,2,0,'unit-main',10,[(320000,6820000),(320100,6820000)]),
        (1,2,7,'unit-parallel',11,[(320000,6820000),(320050,6820020),(320100,6820000)]),
        (2,3,0,'unit-last',20,[(320100,6820000),(320200,6820000)]),
        (2,4,0,'unit-detour-a',30,[(320100,6820000),(320100,6820100)]),
        (4,3,0,'unit-detour-b',40,[(320100,6820100),(320200,6820000)])]:
        for a,b,points in [(u,v,coords),(v,u,list(reversed(coords)))]:
            geom=LineString(points)
            g.add_edge(a,b,key=key,edge_id=stable_id('edge',[identifier(a),identifier(b),identifier(key)]),
                physical_segment_id=segment,geometry=geom,metric_length_m=geom.length,
                osmid=osmid,oneway=False,geometry_origin='source_geometry',tags=['isolated-unit-fixture'])
    return g


@pytest.fixture
def boundary():
    return {'potential_boundary_adjacent_nodes':[{'node_id':'3'}],
        'engineering_boundary_band_m':100,'method':'Isolated synthetic unit boundary fixture; not application data.'}


def request_for(segments=(),mode=None,route=True,**updates):
    body={'scenario_id':'hannes_2025','scenario_type':mode or ('storm_rehearsal' if segments else 'baseline'),
        'weather_timestamp':'2025-12-27T22:00:00Z','model_configuration_version':'1.0.0',
        'description':'Isolated automated defensive rehearsal fixture only.',
        'hypothetical_disruptions':[{'physical_segment_id':p,'availability':'unavailable','hypothetical':True,
            'reason':'Explicit hypothetical availability assumption for isolated unit testing.'} for p in segments],
        'route':route if isinstance(route,dict) else {'origin':'1','destination':'3'} if route else None}
    body.update(updates)
    return SimulationRequest.model_validate(body)


def source_features(graph):
    mapping=physical_mapping(graph)
    project=Transformer.from_crs(3067,4326,always_xy=True).transform
    features=[]
    for segment,entry in sorted(mapping.items()):
        edge=entry['edges'][0]
        d=graph.edges[int(edge['u']),int(edge['v']),int(edge['key'])]
        features.append({'type':'Feature','geometry':geometry_mapping(transform(d['geometry'],project,interleaved=False)),
            'properties':{'physical_segment_id':segment,'directed_edges':deepcopy(entry['edges']),
                'model_version':'1.0.0','height_mean':None,'tree_mean':10.,
                'timestamp_utc':'2025-12-27T22:00:00Z','exposure_index':1.,'metric_length_m':d['metric_length_m']}})
    return features


@pytest.mark.parametrize('updates',[
    {'scenario_type':'other'}, {'model_configuration_version':'2.0.0'},
    {'weather_timestamp':'2025-12-27T22:00:00'}, {'description':'   '},
    {'scenario_id':'../../secrets'}, {'automatic_exposure_threshold':10},
    {'scenario_type':'storm_rehearsal','hypothetical_disruptions':[]},
    {'scenario_type':'infrastructure_outage_exercise','hypothetical_disruptions':[]},
])
def test_invalid_scenario_schema(updates):
    with pytest.raises(ValidationError): request_for(**updates)


@pytest.mark.parametrize('updates',[{'hypothetical':False},{'hypothetical':1},{'availability':'observed_closed'},
    {'availability':'available'},{'reason':' '},{'edge_id':'unit-edge'}])
def test_explicit_change_contract(updates):
    data={'physical_segment_id':'unit-main','availability':'unavailable','hypothetical':True,
        'reason':'Explicit defensive exercise assumption.',**updates}
    with pytest.raises(ValidationError): RoadAvailabilityChange.model_validate(data)


def test_baseline_rejects_changes_and_duplicates():
    with pytest.raises(ValidationError): request_for(['unit-main'],mode='baseline')
    with pytest.raises(ValidationError): request_for(['unit-main','unit-main'])


def test_request_normalization_is_deterministic():
    a=request_for(['unit-last','unit-main'])
    b=request_for(['unit-main','unit-last'],weather_timestamp='2025-12-28T00:00:00+02:00')
    assert a.model_dump(mode='json')==b.model_dump(mode='json')
    assert simulation_fingerprint({'request':a.model_dump(mode='json')})==simulation_fingerprint({'request':b.model_dump(mode='json')})


def test_baseline_equivalence_and_immutability(graph,boundary):
    before=logical_graph_fingerprint(graph)
    result,scenario=run_analysis(graph,physical_mapping(graph),request_for(),boundary)
    assert result['baseline']==result['scenario']
    assert not result['applied_hypothetical_changes']
    assert result['reachability_comparison']['lost_ordered_node_pairs']==0
    assert result['route_comparison']['distance_difference_m']==0
    assert result['component_comparison']['nodes_with_changed_component_membership']==0
    assert result['baseline']['weak_component_count']==2 and result['baseline']['strong_component_count']==2
    assert scenario is not graph and logical_graph_fingerprint(graph)==before
    scenario[1][2][0]['tags'].append('scenario-local-change')
    assert graph[1][2][0]['tags']==['isolated-unit-fixture']


def test_physical_removal_preserves_parallel_and_two_directions(graph,boundary):
    mapping=physical_mapping(graph)
    scenario,changes=apply_hypothetical_changes(graph,mapping,request_for(['unit-main']))
    assert not scenario.has_edge(1,2,0) and not scenario.has_edge(2,1,0)
    assert scenario.has_edge(1,2,7) and scenario.has_edge(2,1,7)
    assert scenario.number_of_edges()==graph.number_of_edges()-2
    assert len(changes)==1 and len(changes[0]['removed_directed_edges'])==2
    assert set(scenario)==set(graph)
    changes[0]['removed_directed_edges'][0]['edge_id']='mutated-result'
    assert mapping==physical_mapping(graph)


def test_route_uses_retained_parallel_edge(graph,boundary):
    result,_=run_analysis(graph,physical_mapping(graph),request_for(['unit-main']),boundary)
    comparison=result['route_comparison']
    assert comparison['baseline']['distance_m']==200
    assert comparison['scenario']['distance_m']>200
    assert comparison['scenario']['route']['properties']['edges'][0]['key']=='7'
    assert comparison['distance_difference_m']>0
    assert not comparison['baseline_route_lost_within_model']


def test_detour_and_unreachable_are_modelled_results(graph,boundary):
    detour,_=run_analysis(graph,physical_mapping(graph),request_for(['unit-last']),boundary)
    assert detour['route_comparison']['scenario']['available']
    assert detour['route_comparison']['distance_difference_m']>0
    disconnected,_=run_analysis(graph,physical_mapping(graph),request_for(['unit-last','unit-detour-b']),boundary)
    route=disconnected['route_comparison']
    assert route['baseline']['available'] and not route['scenario']['available']
    assert route['scenario']['status']=='unreachable_within_model' and route['scenario']['route'] is None
    assert route['distance_difference_m'] is None and route['baseline_route_lost_within_model']
    assert disconnected['scenario']['node_count']==5 and disconnected['scenario']['weak_component_count']==3
    assert disconnected['reachability_comparison']['lost_ordered_node_pairs']==6
    assert disconnected['reachability_comparison']['gained_ordered_node_pairs']==0
    assert disconnected['component_comparison']['nodes_with_changed_component_membership']>0


def test_directed_reachability_differs_from_weak_connectivity(graph,boundary):
    for u,v,key in list(graph.edges(keys=True)):
        if u>v: graph.remove_edge(u,v,key)
    before,scenario=run_analysis(graph,physical_mapping(graph),request_for(),boundary)
    assert before['baseline']['weak_component_count']<before['baseline']['strong_component_count']
    route=compare_routes(graph,scenario,'3','1')
    assert not route['baseline']['available'] and not route['scenario']['available']
    assert not route['baseline_route_lost_within_model']
    assert compare_routes(graph,scenario,'1','1')['baseline']['distance_m']==0


def test_invalid_references_and_ambiguous_mapping(graph,boundary):
    with pytest.raises(InvalidScenario,match='Unknown physical'): run_analysis(graph,physical_mapping(graph),request_for(['missing']),boundary)
    with pytest.raises(InvalidScenario,match='Origin'): run_analysis(graph,physical_mapping(graph),request_for(route={'origin':'unknown','destination':'3'}),boundary)
    mapping=physical_mapping(graph); mapping['unit-main']['edges'][0]['key']='wrong'
    with pytest.raises(InvalidScenario,match='mapping'): apply_hypothetical_changes(graph,mapping,request_for(['unit-main']))
    data=deepcopy(graph[1][2][0]); data['edge_id']='unit-ambiguous-edge'
    graph.add_edge(1,2,key=10,**data)
    with pytest.raises(InvalidScenario,match='ambiguous'): apply_hypothetical_changes(graph,physical_mapping(graph),request_for(['unit-main']))


def test_boundary_uncertainty_applies_without_external_connection_claims(graph,boundary):
    result,_=run_analysis(graph,physical_mapping(graph),request_for(['unit-last','unit-detour-b']),boundary)
    affected=result['boundary_uncertainty']['affected_components']
    assert affected and any(c['contains_potential_boundary_nodes'] for c in affected)
    assert all(c['external_connectivity']=='unverified' and c['limited_network_extent'] for c in affected)
    assert any(not c['contains_potential_boundary_nodes'] for c in affected)
    assert result['boundary_uncertainty']['absence_of_boundary_candidates_proves_no_external_route'] is False
    assert 'unverified' in result['boundary_uncertainty']['wording']


def test_physical_availability_counted_once(graph,boundary):
    result,_=run_analysis(graph,physical_mapping(graph),request_for(['unit-main']),boundary)
    before=result['baseline']['physical_availability']; after=result['scenario']['physical_availability']
    assert before['total_physical_segments']==5 and after['unavailable_physical_segments']==1
    assert after['unavailable_physical_length_m']==100
    assert after['available_physical_length_m']+after['unavailable_physical_length_m']==pytest.approx(before['total_physical_length_m'])


def test_all_segments_can_be_explicitly_unavailable_without_removing_nodes(graph,boundary):
    mapping=physical_mapping(graph)
    result,scenario=run_analysis(graph,mapping,request_for(list(mapping)),boundary)
    assert not scenario.edges and len(scenario)==5
    assert result['scenario']['weak_component_count']==5 and result['scenario']['strong_component_count']==5
    assert result['scenario']['physical_availability']['available_physical_segments']==0


def test_hypothetical_analysis_and_geometries_are_deterministic(graph,boundary):
    request=request_for(['unit-main'])
    a,_=run_analysis(graph,physical_mapping(graph),request,boundary)
    b,_=run_analysis(graph,physical_mapping(graph),request,boundary)
    assert a==b
    features=source_features(graph)
    layers=build_layers(graph,features,a,'sim_'+'0'*32)
    assert len(layers['component_nodes']['features'])==5
    assert len(layers['baseline_roads']['features'])==len(layers['scenario_roads']['features'])==5
    for old,new in zip(features,layers['scenario_roads']['features']):
        assert shape(old['geometry']).equals_exact(shape(new['geometry']),0)
        p=new['properties']
        assert p['available_in_model']==(p['physical_segment_id']!='unit-main')
        assert p['availability_is_observed'] is False and p['height_mean'] is None
    SimulationLayers.model_validate(layers)


def fixture_context(tmp_path,graph,boundary,request):
    service=DatasetService(Settings(_env_file=None,project_root=tmp_path))
    scenario=Scenario.model_validate_json((PROJECT_ROOT/'data/scenarios/hannes_2025.json').read_text())
    # No synthetic source is registered, labelled real, or exposed outside this temporary app.
    identity={'algorithm':'isolated-unit-fixture','engine_version':'1.0.0','code':code_hashes(),
        'request':request.model_dump(mode='json'),'source_records':{},
        'model_versions':{'rehearsal':'1.0.0','exposure':'1.0.0','network':'isolated-unit-fixture','preprocessing':'isolated-unit-fixture'}}
    weather={'timestamp_utc':'2025-12-27T22:00:00Z','station_id':'unit-fixture','wind_gust_mps':1.,
        'ordinary_wind_speed_mps':None,'ordinary_wind_direction_deg':None,'gust_direction_deg':None}
    context={'weather':weather,'exposure_model_version':'1.0.0','road_buffer_metres':50,
        'wind_reference_mps':35,'automatic_disruption_selection':False,'unit_fixture_only':True}
    return service,scenario,graph,physical_mapping(graph),source_features(graph),identity,context,boundary


def test_temporary_persistence_and_unchanged_rerun(tmp_path,graph,boundary,monkeypatch):
    import backend.app.services.simulation_service as module
    monkeypatch.setattr(module,'verified_inputs',lambda settings,request:fixture_context(tmp_path,graph,boundary,request))
    settings=Settings(_env_file=None,project_root=tmp_path)
    request=request_for(['unit-main'])
    result,reused=create_simulation(settings,request)
    assert not reused and result['result_category']=='simulated'
    SimulationResult.model_validate(result); SimulationSummary.model_validate(summary_of(result))
    folder=tmp_path/ROOT/result['simulation_id']
    before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    repeat,reused=create_simulation(settings,request)
    assert reused and repeat==result
    assert before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    service=DatasetService(settings)
    assert read_simulation(service,result['simulation_id'])==result
    assert saved_layers(service,result['simulation_id'])['scenario_roads']['features']
    assert not service.manifest.exists()
    (folder/'summary.json').write_text('{}')
    with pytest.raises(ValueError,match='checksum'): read_simulation(service,result['simulation_id'])


def test_no_partial_snapshot_after_validation_failure(tmp_path,graph,boundary,monkeypatch):
    import backend.app.services.simulation_service as module
    monkeypatch.setattr(module,'verified_inputs',lambda settings,request:fixture_context(tmp_path,graph,boundary,request))
    monkeypatch.setattr(module,'verify_recorded_sources',lambda *a,**k:(_ for _ in ()).throw(InputsUnavailable('fixture change')))
    settings=Settings(_env_file=None,project_root=tmp_path)
    with pytest.raises(InputsUnavailable): create_simulation(settings,request_for(['unit-main']))
    parent=tmp_path/ROOT
    assert not list(parent.iterdir())


def test_simulation_paths_reject_traversal(tmp_path):
    service=DatasetService(Settings(_env_file=None,project_root=tmp_path))
    for identifier in ['../../secret','sim_bad','sim_'+'0'*32]:
        with pytest.raises(UnknownSimulation): read_simulation(service,identifier)
    with pytest.raises(ValidationError): SourceRecord(local_path='../secret',sha256_checksum='0'*64,data_category='real')


def test_api_missing_sources_and_request_validation(tmp_path):
    with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
        response=client.get('/api/v1/simulations/status')
        assert response.status_code==200 and not response.json()['simulation_ready']
        response=client.post('/api/v1/simulations',json=request_for().model_dump(mode='json'))
        assert response.status_code==503 and str(tmp_path) not in response.text
        assert client.get('/api/v1/simulations/sim_'+'0'*32).status_code==404
        assert client.get('/api/v1/simulations/not-an-id').status_code==422
        invalid=request_for().model_dump(mode='json'); invalid['weather_timestamp']='naive'
        assert client.post('/api/v1/simulations',json=invalid).status_code==422
        invalid['weather_timestamp']='2025-12-27T22:00:00'; assert client.post('/api/v1/simulations',json=invalid).status_code==422


def test_temporary_synthetic_api_responses(tmp_path,graph,boundary,monkeypatch):
    import backend.app.services.simulation_service as module
    monkeypatch.setattr(module,'verified_inputs',lambda settings,request:fixture_context(tmp_path,graph,boundary,request))
    with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
        response=client.post('/api/v1/simulations',json=request_for(['unit-last','unit-detour-b']).model_dump(mode='json'))
        assert response.status_code==200
        result=response.json(); identifier=result['simulation_id']
        assert not result['route_comparison']['scenario']['available']
        assert str(tmp_path) not in response.text
        assert client.get('/api/v1/simulations/'+identifier).json()==result
        assert client.get('/api/v1/simulations/'+identifier+'/summary').status_code==200
        layer=client.get('/api/v1/simulations/'+identifier+'/layers?layer=scenario_roads')
        assert layer.status_code==200 and layer.json()['type']=='FeatureCollection'
        assert client.get('/api/v1/simulations/'+identifier+'/layers').json()['geographic_crs']=='EPSG:4326'
        assert client.get('/api/v1/simulations/'+identifier+'/layers?layer=unknown').status_code==422
        api=client.get('/openapi.json').json()
        post=api['paths']['/api/v1/simulations']['post']
        assert post['requestBody']['content']['application/json']['schema']['$ref'].endswith('/SimulationRequest')
        assert 'SimulationResult' in api['components']['schemas'] and 'RouteComparison' in api['components']['schemas']


def real_baseline_request():
    service=DatasetService(Settings(_env_file=None))
    entry=service.get('exposure_summary')
    if not entry: pytest.skip('Requires validated local Phase 6 artifacts')
    summary=json.loads(service.resolve_path(entry.local_path).read_text())
    return SimulationRequest(scenario_id='hannes_2025',scenario_type='baseline',
        weather_timestamp=summary['peak_summary']['weather']['timestamp_utc'],model_configuration_version='1.0.0',
        description='Baseline engineering verification with no hypothetical road availability changes.')


def test_real_verified_inputs_and_baseline_snapshot():
    settings=Settings(_env_file=None); request=real_baseline_request()
    service,_,graph,mapping,features,identity,context,boundary=verified_inputs(settings,request)
    manifest_before=service.manifest.read_bytes(); graph_before=logical_graph_fingerprint(graph)
    assert graph.number_of_nodes()==183 and graph.number_of_edges()==368 and len(mapping)==209
    assert len(boundary['potential_boundary_adjacent_nodes'])==42
    assert context['weather']['wind_gust_mps']==20.4 and not context['automatic_disruption_selection']
    assert len(features)==209 and sum(f['properties']['height_mean'] is None for f in features)==116
    result,reused=create_simulation(settings,request)
    assert result['baseline']==result['scenario'] and result['result_category']=='derived_baseline_analysis'
    assert result['baseline']['reachable_ordered_node_pairs']==33306
    assert result['source_records']['baseline_network']['sha256_checksum']==service.get('baseline_network').sha256_checksum
    assert result['source_records']['road_exposure_geojson']['generation_id']==identity['exposure_run_id']
    assert result['baseline']['physical_availability']['available_physical_segments']==209
    assert result['applied_hypothetical_changes']==[] and result['boundary_uncertainty']['affected_components']==[]
    assert manifest_before==service.manifest.read_bytes() and graph_before==logical_graph_fingerprint(graph)
    assert simulation_status(settings)['simulation_ready']
    assert 'population' not in result['scenario']
    identifier=result['simulation_id']; folder=service.resolve_path(ROOT+'/'+identifier)
    before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    repeated,reused=create_simulation(settings,request)
    assert reused and result==repeated and before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    with TestClient(create_app(settings)) as client:
        assert client.get('/api/v1/scenarios').json()['scenarios'][0]['scenario_id']=='hannes_2025'
        assert len(client.get('/api/v1/scenarios').json()['scenarios'][0]['available_weather_timestamps_utc'])==288
        assert client.get('/api/v1/simulations/status').json()['simulation_ready']
        assert client.post('/api/v1/simulations',json=request.model_dump(mode='json')).json()==result
        response=client.get('/api/v1/simulations/'+identifier)
        assert response.status_code==200 and f'"{PROJECT_ROOT}' not in response.text
        assert client.get('/api/v1/simulations/'+identifier+'/summary').status_code==200
        layers=client.get('/api/v1/simulations/'+identifier+'/layers').json()
        assert len(layers['baseline_roads']['features'])==209 and len(layers['component_nodes']['features'])==183
        assert layers['scenario_route']['features']==[]
        recorded=json.loads(service.resolve_path(service.get('network_model_report').local_path).read_text())['routing_verification']
        response=client.post('/api/v1/simulations/'+identifier+'/route',json={'origin':recorded['origin'],'destination':recorded['destination']})
        assert response.status_code==200
        route=response.json(); assert route['baseline']['distance_m']==pytest.approx(1568.1906034223323)
        assert route['baseline']['distance_m']==route['scenario']['distance_m'] and route['distance_difference_m']==0
        assert client.post('/api/v1/simulations/'+identifier+'/route',json={'origin':'missing','destination':recorded['destination']}).status_code==422
        bad=request.model_dump(mode='json'); bad['scenario_id']='unknown'
        assert client.post('/api/v1/simulations',json=bad).status_code==404
        bad=request.model_dump(mode='json'); bad['weather_timestamp']='2025-12-27T22:01:00Z'
        assert client.post('/api/v1/simulations',json=bad).status_code==404
        bad=request_for(['missing'],route=False).model_dump(mode='json')
        assert client.post('/api/v1/simulations',json=bad).status_code==422


def test_real_checksum_failure_is_rejected_without_writes(monkeypatch):
    original=DatasetService.fingerprint
    def changed(service,entry):
        result=original(service,entry)
        if entry.dataset_id=='exposure_timeseries': result['sha256_checksum']='0'*64
        return result
    monkeypatch.setattr(DatasetService,'fingerprint',changed)
    with pytest.raises(InputsUnavailable): verified_inputs(Settings(_env_file=None),real_baseline_request())


def test_replay_code_conflict_preserves_saved_result(monkeypatch):
    import backend.app.services.simulation_service as module
    settings=Settings(_env_file=None); request=real_baseline_request()
    result,_=create_simulation(settings,request)
    monkeypatch.setattr(module,'code_hashes',lambda:{})
    with pytest.raises(SnapshotConflict): replay_route(settings,result['simulation_id'],RouteSelection(origin=1,destination=2))
    assert read_simulation(DatasetService(settings),result['simulation_id'])==result


def test_concurrent_identical_creation_publishes_one_complete_snapshot(tmp_path,graph,boundary,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import backend.app.services.simulation_service as module
    monkeypatch.setattr(module,'verified_inputs',lambda settings,request:fixture_context(tmp_path,graph,boundary,request))
    settings=Settings(_env_file=None,project_root=tmp_path)
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures=[executor.submit(create_simulation,settings,request_for(['unit-main'])) for _ in range(2)]
        results=[f.result() for f in futures]
    assert results[0][0]==results[1][0]
    assert sorted(reused for result,reused in results)==[False,True]
    assert len(list((tmp_path/ROOT).iterdir()))==1
    assert read_simulation(DatasetService(settings),results[0][0]['simulation_id'])==results[0][0]
