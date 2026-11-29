"""Synthetic fixtures stay in temporary unit tests; real integration is read-only."""
import json
import math
from pathlib import Path
import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from shapely.geometry import LineString, Point, box
from backend.app.config import Settings, PROJECT_ROOT
from backend.app.main import create_app
from backend.app.geospatial.road_preprocessing import preprocess_roads,preprocess_nodes
from backend.app.geospatial.study_area import StudyArea
from backend.app.simulation.network_model import load_network,copy_network,physical_mapping,validate_network
from backend.app.simulation.network_validation import topology_summary,baseline_components,boundary_diagnostics
from backend.app.routing.baseline import shortest_route,nearby_node,resolve_node
from backend.app.impact.population_association import associate_population
from backend.app.schemas.network import NetworkConfig,RouteRequest
from backend.app.services.dataset_service import DatasetService
from backend.app.services.network_service import verified_context,verify_artifacts,network_status,read_network,run_network_model


@pytest.fixture
def graph():
    g = nx.MultiDiGraph(crs='EPSG:3067')
    for n,x,y in [(1,320000,6820000),(2,320100,6820000),(3,320200,6820000),(4,320300,6820000)]:
        g.add_node(n,x=x,y=y)
    for u,v,k,coords,segment in [(1,2,0,[(320000,6820000),(320050,6820100),(320100,6820000)],'long'),
        (1,2,7,[(320000,6820000),(320100,6820000)],'short'),
        (2,3,0,[(320100,6820000),(320200,6820000)],'last')]:
        geom=LineString(coords)
        g.add_edge(u,v,key=k,geometry=geom,metric_length_m=geom.length,edge_id=f'unit_{u}_{v}_{k}',
            physical_segment_id=segment,oneway=True,geometry_origin='source_geometry',osmid=k+u)
    return g


@pytest.fixture
def cells():
    return gpd.GeoDataFrame({'cell_id':['unit-a','unit-b','unit-c'], 'included':[True]*3,
        'population_estimate':[1.25,2.5,3.75],'area_weighted_estimate':[1.,2.,3.],
        'centre_easting':[320000.,320100.,321000.],'centre_northing':[6820010.]*3,
        'geometry':[box(x-5,6820005,x+5,6820015) for x in [320000,320100,321000]]},crs=3067)


def test_keyed_shortest_route_and_geometry(graph):
    result=shortest_route(graph,1,'3')
    props=result['properties']
    assert props['distance_m']==200
    assert [e['key'] for e in props['edges']]==['7','0']
    assert [e['edge_id'] for e in props['edges']]==['unit_1_2_7','unit_2_3_0']
    from pyproj import Transformer
    project=Transformer.from_crs(3067,4326,always_xy=True)
    assert result['geometry']['coordinates'][0][0]==project.transform(320000,6820000)
    assert len(result['geometry']['coordinates'][0])==2
    assert props['simulation_ready'] is False


def test_oneway_and_disconnected(graph):
    for a,b in [(3,1),(1,4)]:
        with pytest.raises(nx.NetworkXNoPath): shortest_route(graph,a,b)
    with pytest.raises(ValueError): shortest_route(graph,'missing',2)
    assert shortest_route(graph,1,1)['properties']['distance_m']==0
    assert shortest_route(graph,1,1)['geometry'] is None


def test_copy_is_independent_and_preserves_parallel(graph):
    graph[1][2][7]['tags']=['a']
    copied=copy_network(graph)
    copied[1][2][7]['tags'].append('b')
    copied.remove_edge(1,2,0)
    assert graph.number_of_edges()==3 and graph[1][2][7]['tags']==['a']


def test_mapping_parallel_and_reverse(graph):
    d=dict(graph[1][2][7]); d['edge_id']='reverse'; d['geometry']=LineString(list(d['geometry'].coords)[::-1])
    graph.add_edge(2,1,key=7,**d)
    mapping=physical_mapping(graph)
    assert len(mapping)==3 and len(mapping['short']['edges'])==2
    assert not mapping['short']['ambiguous']
    d=dict(graph[1][2][7]); d['edge_id']='duplicate-direction'
    graph.add_edge(1,2,key=9,**d)
    assert physical_mapping(graph)['short']['ambiguous']
    graph[1][2][0]['physical_segment_id']='short'
    with pytest.raises(ValueError,match='incompatible'): physical_mapping(graph)


@pytest.mark.parametrize('value',[None,0,-1,float('nan'),float('inf')])
def test_invalid_metric_lengths(graph,value):
    graph[1][2][7]['metric_length_m']=value
    with pytest.raises(ValueError): validate_network(graph)


def test_topology_and_directed_components(graph,cells):
    associated,_=associate_population(graph,cells,100)
    report=topology_summary(graph)
    assert report['nodes']==4 and report['directed_edges']==3
    assert report['weak_components']==2 and report['strong_components']==4
    assert report['additional_parallel_edges']==1 and report['isolated_nodes']==['4']
    assert report['directed_dead_ends']==['3']
    result=baseline_components(graph,associated)
    assert result['reachable_ordered_node_pairs']==3
    assert result['unreachable_ordered_node_pairs']==9
    assert sum(c['associated_population'] for c in result['weak'])==3.75
    assert result['uncertain_association_population']==7.5


def test_population_distances_threshold_and_conservation(graph,cells):
    output,summary=associate_population(graph,cells,100)
    assert output.cell_id.tolist()==cells.cell_id.tolist()
    assert output.associated_node_id.iloc[:2].tolist()==['1','2']
    assert output.associated_node_id.isna().iloc[2]
    assert output.association_quality.iloc[2]=='unassociated_distance_or_missing_network'
    assert output.association_distance_m.iloc[0]==10
    assert output.association_distance_m.iloc[2]==pytest.approx(math.hypot(700,10))
    assert summary['associated_population']==3.75
    assert summary['unassociated_population']==3.75 and summary['conservation_delta']==0
    assert summary['area_weighted_population']==6
    np.testing.assert_array_equal(output.population_estimate,cells.population_estimate)
    assert output.geometry.equals(cells.geometry)
    assert not output.actual_access_verified.any()
    assert associate_population(graph,cells,1000)[1]['associated_cells']==3


def test_duplicate_cells_and_invalid_population(graph,cells):
    cells.loc[1,'cell_id']=cells.loc[0,'cell_id']
    with pytest.raises(ValueError): associate_population(graph,cells)
    cells.loc[1,'cell_id']='other'; cells.loc[1,'population_estimate']=float('nan')
    with pytest.raises(ValueError): associate_population(graph,cells)


def test_no_nodes_remains_unassociated(cells):
    result,report=associate_population(nx.MultiDiGraph(),cells)
    assert result.associated_node_id.isna().all()
    assert report['associated_population']==0 and report['unassociated_population']==7.5
    assert report['distance_statistics_m']=={}


def test_nearby_tie_and_invalid_coordinates(graph):
    assert nearby_node(graph,320050,6820000)==(1,50.)
    assert resolve_node(graph,'2')==2
    with pytest.raises(ValueError): nearby_node(graph,float('nan'),0)


def test_boundary_heuristic_not_external_evidence(graph):
    report=boundary_diagnostics(graph,box(319950,6819950,320150,6820050),30)
    assert report['potential_boundary_adjacent_nodes']
    assert not any(n['external_connection_verified'] for n in report['potential_boundary_adjacent_nodes'])
    assert 'proxy' in report['method'] and 'external' in report['limitation']


def test_loading_preserves_source_and_stable_ids(tmp_path):
    source=nx.MultiDiGraph(crs='EPSG:4326')
    for n,x in [(101,23.645),(102,23.646),(103,23.65)]: source.add_node(n,x=x,y=61.465)
    source.add_edge(101,102,key=0,osmid=1,length=60,highway='unit',oneway=True)
    source.add_edge(101,102,key=5,osmid=2,length=61,highway='unit',oneway=True)
    source.add_edge(102,101,key=0,osmid=1,length=60,highway='unit',oneway=False)
    path=tmp_path/'source.graphml'; ox.save_graphml(source,path)
    edges,_,_=preprocess_roads(source,StudyArea())
    nodes=preprocess_nodes(source)
    features=tmp_path/'features.gpkg'
    nodes.to_file(features,layer='nodes',driver='GPKG')
    edges.to_file(features,layer='directed_edges',driver='GPKG')
    graph=load_network(path,features)
    assert set(graph)=={101,102,103} and set(graph.edges(keys=True))==set(source.edges(keys=True))
    assert graph[101][102][5]['length']==61
    assert source.nodes[101]['x']==23.645 and graph.nodes[101]['x']>300000
    assert graph.nodes[101]['source_x']==23.645
    assert set(d['edge_id'] for *_,d in graph.edges(keys=True,data=True))==set(edges.edge_id)
    assert graph[101][102][5]['oneway'] is True
    assert len(physical_mapping(graph))==2
    assert len(list(nx.weakly_connected_components(graph)))==2
    assert load_network(path,features)[101][102][5]['edge_id']==graph[101][102][5]['edge_id']
    edges.loc[0,'edge_id']='wrong'
    edges.to_file(features,layer='directed_edges',driver='GPKG')
    with pytest.raises(ValueError,match='Unstable'): load_network(path,features)


@pytest.mark.parametrize('value',[0,-1,float('inf'),float('nan')])
def test_config_invalid_threshold(value):
    with pytest.raises(ValidationError): NetworkConfig(maximum_association_distance_m=value)


def test_request_validation():
    assert RouteRequest(origin=1,destination='2').origin=='1'
    for value in [True,{},[],None]:
        with pytest.raises(ValidationError): RouteRequest(origin=value,destination='2')


def test_missing_api_and_post_cors(tmp_path):
    with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
        assert client.get('/api/v1/network/status').json()['status']=='not_run'
        for path in ['summary','nodes','edges','population-associations']:
            response=client.get('/api/v1/network/'+path)
            assert response.status_code==503
            assert str(tmp_path) not in response.text
        assert client.post('/api/v1/network/route',json={'origin':1,'destination':2}).status_code==503
        assert client.post('/api/v1/network/route',json={'origin':True,'destination':2}).status_code==422
        response=client.options('/api/v1/network/route',headers={'Origin':'http://localhost:5173','Access-Control-Request-Method':'POST'})
        assert response.status_code==200 and 'POST' in response.headers['access-control-allow-methods']


def test_route_api_errors_synthetic_only(graph,monkeypatch):
    import backend.app.api.routes.network as routes
    monkeypatch.setattr(routes,'available',lambda request:Settings(_env_file=None))
    monkeypatch.setattr(routes,'read_network',lambda settings:graph)
    with TestClient(create_app()) as client:
        assert client.post('/api/v1/network/route',json={'origin':1,'destination':3}).json()['properties']['distance_m']==200
        assert client.post('/api/v1/network/route',json={'origin':3,'destination':1}).status_code==409
        assert client.post('/api/v1/network/route',json={'origin':'unknown','destination':1}).status_code==404


def test_real_registered_integrity_and_api():
    settings=Settings(_env_file=None)
    service,inputs,preprocessing,config,identity,run_id=verified_context(settings)
    for entry in service.load().datasets:
        if entry.local_path and service.resolve_path(entry.local_path).is_file() and entry.sha256_checksum:
            assert service.fingerprint(entry)['sha256_checksum']==entry.sha256_checksum,entry.dataset_id
    canonical=service.resolve_path('data/results/network_model_report.json')
    if not canonical.exists(): pytest.skip('Run offline Phase 5 build before actual-artifact integration')
    report=json.loads(canonical.read_text())
    assert network_status(settings)['network_ready']
    verify_artifacts(service,report)
    graph=read_network(settings)
    assert graph.number_of_nodes()==183 and graph.number_of_edges()==368
    assert report['topology']['physical_segments']==209
    assert report['population']['included_population']==pytest.approx(3035.0606924612075)
    with TestClient(create_app(settings)) as client:
        assert client.get('/api/v1/network/status').json()['simulation_ready'] is False
        assert client.get('/api/v1/network/summary').status_code==200
        for endpoint,count in [('nodes',183),('edges',368),('population-associations',355)]:
            response=client.get('/api/v1/network/'+endpoint)
            assert response.status_code==200 and response.json()['total']==count
            assert len(response.json()['features'])==count
            assert f'"{PROJECT_ROOT}' not in response.text
        assert client.get('/api/v1/network/edges?offset=1&limit=2').json()['limit']==2
        origin,destination=min(graph),max(graph)
        response=client.post('/api/v1/network/route',json={'origin':origin,'destination':destination})
        assert response.status_code==200
        assert response.json()['properties']['distance_m']>0
        assert 'travel_time' not in response.text


def test_real_unchanged_build_preserves_bytes():
    settings=Settings(_env_file=None)
    service=DatasetService(settings)
    path=service.resolve_path('data/results/network_model_report.json')
    if not path.exists(): pytest.skip('Run Phase 5 build first')
    report=json.loads(path.read_text())
    paths=[service.resolve_path(o['local_path']) for o in report['outputs']+report['previews']]+[path,service.manifest]
    before={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}
    repeated,reused=run_network_model(settings)
    assert reused and repeated==report
    assert before=={str(p):(p.read_bytes(),p.stat().st_mtime_ns) for p in paths}


def test_artifact_integrity_failure_is_rejected(tmp_path):
    from backend.app.geospatial.raster_io import sha256
    service=DatasetService(Settings(_env_file=None,project_root=tmp_path))
    path=tmp_path/'isolated.txt'; path.write_text('synthetic integrity fixture')
    report={'outputs':[{'local_path':'isolated.txt','sha256_checksum':sha256(path)}],'previews':[]}
    verify_artifacts(service,report)
    path.write_text('changed fixture')
    with pytest.raises(ValueError,match='checksum'): verify_artifacts(service,report)


def test_changed_source_checksum_blocks_build(monkeypatch):
    original=DatasetService.fingerprint
    def changed(service,entry):
        result=original(service,entry)
        if entry.dataset_id=='osm_roads': result['sha256_checksum']='0'*64
        return result
    monkeypatch.setattr(DatasetService,'fingerprint',changed)
    with pytest.raises(ValueError,match='checksum'): verified_context(Settings(_env_file=None))


def test_changed_code_reports_stale_without_mutating_data(monkeypatch):
    import backend.app.services.network_service as module
    monkeypatch.setattr(module,'code_hashes',lambda:{})
    result=network_status(Settings(_env_file=None))
    assert result['status']=='stale' and result['simulation_ready'] is False
    with pytest.raises(ValueError): read_network(Settings(_env_file=None))
