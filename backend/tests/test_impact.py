"""Isolated synthetic impact fixtures and read-only real baseline integration."""
import json
import math
from pathlib import Path
import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from shapely.geometry import box,LineString
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.main import create_app
from backend.app.schemas.impact import ImpactRequest,CATEGORIES
from backend.app.schemas.simulation import SimulationRequest
from backend.app.simulation.network_model import physical_mapping
from backend.app.simulation.crisis_engine import run_analysis,logical_graph_fingerprint
from backend.app.impact.population_impact import compare_population,estimate_totals,validate_population
from backend.app.services.dataset_service import DatasetService
from backend.app.services.impact_service import (create_impact,read_impact,read_layer,verified_context,InvalidReference,
    fingerprint,impact_status,ROOT)
from backend.app.services.simulation_service import read_simulation,code_hashes as sim_hashes

SIM='sim_'+'0'*32


@pytest.fixture
def graph():
    g=nx.MultiDiGraph(crs='EPSG:3067')
    for n in [1,2,3,4]: g.add_node(n,x=320000+n*10,y=6820000)
    for u,v,k,p in [(1,2,0,'unit-road-a'),(2,1,0,'unit-road-a'),(2,3,0,'unit-road-b'),(3,2,0,'unit-road-b')]:
        geom=LineString([(g.nodes[u]['x'],6820000),(g.nodes[v]['x'],6820000)])
        g.add_edge(u,v,key=k,edge_id=f'unit-{u}-{v}',physical_segment_id=p,metric_length_m=geom.length,
            geometry=geom,osmid=p,geometry_origin='source_geometry')
    return g


@pytest.fixture
def cells():
    return gpd.GeoDataFrame({'cell_id':['unit-a','unit-b','unit-c','unit-zero','unit-unassociated','unit-missing'],
        'population_estimate':[1.25,2.5,3.75,0.,.125,.375],
        'area_weighted_estimate':[1.,2.,3.,0.,.1,.3], 'included':[True]*6,
        'associated_node_id':['1','2','3','3',None,'missing'],
        'association_distance_m':[10.,20.,30.,30.,400.,15.],
        'source_dataset_id':['isolated-test-fixture']*6,'reference_year':[2020]*6,
        'geometry':[box(320000+i*10,6819995,320009+i*10,6820005) for i in range(6)]},crs=3067)


def simulation_for(graph,changes=(),boundary=('3',)):
    request=SimulationRequest(scenario_id='hannes_2025',scenario_type='storm_rehearsal' if changes else 'baseline',
        weather_timestamp='2025-12-27T22:00:00Z',model_configuration_version='1.0.0',
        description='Isolated hypothetical test scenario fixture only.',hypothetical_disruptions=[{
            'physical_segment_id':c,'availability':'unavailable','hypothetical':True,'reason':'Isolated hypothetical test assumption only.'} for c in changes])
    result,scenario=run_analysis(graph,physical_mapping(graph),request,{'potential_boundary_adjacent_nodes':[{'node_id':n} for n in boundary],
        'engineering_boundary_band_m':100,'method':'isolated test only'})
    return {**result,'simulation_id':SIM,'request':request.model_dump(mode='json')},scenario


def test_conservation_fractional_counts_zero_and_missing_association(graph,cells):
    simulation,scenario=simulation_for(graph)
    before=logical_graph_fingerprint(graph)
    result,total,weighted,components=compare_population(cells,graph,scenario,simulation,ImpactRequest(simulation_id=SIM))
    assert total['included_population']==8.0
    assert total['associated_population']==7.875 and total['unassociated_population']==.125
    assert total['conservation_difference']==0 and total['association_conservation_difference']==0
    assert sum(v['cell_count'] for v in total['categories'].values())==6
    assert total['categories']['population_unassociated']['estimated_population']==.125
    assert total['categories']['other_unavailable']['estimated_population']==.375
    assert weighted['included_population']==pytest.approx(6.4)
    assert result.cell_id.tolist()==sorted(cells.cell_id)
    np.testing.assert_array_equal(result.sort_values('cell_id').population_estimate,cells.sort_values('cell_id').population_estimate)
    assert set(result.primary_impact_category)<=set(CATEGORIES)
    assert result.loc[result.cell_id=='unit-zero','population_estimate'].iloc[0]==0
    assert total['categories']['modelled_accessibility_lost']['estimated_population']==0
    assert logical_graph_fingerprint(graph)==before
    assert sum(c['associated_population_estimate'] for c in components['weak'])==7.5
    assert sum(c['associated_population_estimate'] for c in components['strong'])==7.5


def test_fragmentation_and_boundary_precedence(graph,cells):
    simulation,scenario=simulation_for(graph,['unit-road-b'])
    result,total,_,_=compare_population(cells,graph,scenario,simulation,ImpactRequest(simulation_id=SIM))
    category=result.set_index('cell_id').primary_impact_category
    assert category['unit-a']=='modelled_accessibility_lost'
    assert category['unit-c']=='boundary_uncertain_impact'
    assert result.set_index('cell_id').component_membership_changed['unit-c']
    assert result.external_connectivity_unverified.all()
    assert total['categories']['boundary_uncertain_impact']['estimated_population']==3.75
    assert total['conservation_difference']==0


def test_reference_nodes_and_no_baseline_access(graph,cells):
    simulation,scenario=simulation_for(graph,['unit-road-b'],boundary=())
    request=ImpactRequest(simulation_id=SIM,reference_node_ids=['1'])
    result,total,_,_=compare_population(cells,graph,scenario,simulation,request)
    assert result.set_index('cell_id').primary_impact_category['unit-c']=='modelled_accessibility_lost'
    assert result.set_index('cell_id').primary_impact_category['unit-a']=='modelled_accessibility_retained'
    isolate=cells.iloc[:1].copy(); isolate['associated_node_id']='4'
    result,total,_,_=compare_population(isolate,graph,scenario,simulation,request)
    assert result.primary_impact_category.iloc[0]=='baseline_accessibility_unavailable'


def test_directed_inbound_outbound_differ(graph,cells):
    graph.remove_edge(3,2,0)
    simulation,scenario=simulation_for(graph,['unit-road-b'],boundary=())
    one=cells[cells.cell_id=='unit-a'].copy()
    outbound=ImpactRequest(simulation_id=SIM,reference_node_ids=['3'],accessibility_direction='outbound')
    inbound=ImpactRequest(simulation_id=SIM,reference_node_ids=['3'],accessibility_direction='inbound')
    a,_,_,_=compare_population(one,graph,scenario,simulation,outbound)
    b,_,_,_=compare_population(one,graph,scenario,simulation,inbound)
    assert a.primary_impact_category.iloc[0]=='modelled_accessibility_lost'
    assert b.primary_impact_category.iloc[0]=='baseline_accessibility_unavailable'
    assert a.baseline_outbound_nearest_reference_distance_m.iloc[0]==20
    assert pd.isna(a.scenario_outbound_nearest_reference_distance_m.iloc[0])


def test_no_disruption_retains_access_and_distances(graph,cells):
    simulation,scenario=simulation_for(graph)
    request=ImpactRequest(simulation_id=SIM,reference_node_ids=['1'])
    result,_,_,_=compare_population(cells,graph,scenario,simulation,request)
    good=result[result.associated_node_id.isin(['1','2','3'])]
    assert good.primary_impact_category.eq('modelled_accessibility_retained').all()
    assert good.outbound_distance_increase_m.eq(0).all() and good.inbound_distance_increase_m.eq(0).all()


@pytest.mark.parametrize('bad',[None,-1,float('nan'),float('inf')])
def test_invalid_population_values_rejected(cells,bad):
    cells.loc[0,'population_estimate']=bad
    with pytest.raises(ValueError): validate_population(cells)


def test_duplicate_ids_and_invalid_area_weighting(cells):
    duplicate=pd.concat([cells,cells.iloc[:1]],ignore_index=True)
    with pytest.raises(ValueError): validate_population(duplicate)
    cells.loc[0,'area_weighted_estimate']=100
    with pytest.raises(ValueError): validate_population(cells)


def test_zero_total_denominator_is_null(graph,cells):
    cells['population_estimate']=0.; cells['area_weighted_estimate']=0.
    simulation,scenario=simulation_for(graph)
    result,total,weighted,_=compare_population(cells,graph,scenario,simulation,ImpactRequest(simulation_id=SIM))
    assert total['included_population']==0 and all(c['percent_of_included_population'] is None for c in total['categories'].values())
    assert sum(c['cell_count'] for c in total['categories'].values())==len(cells)


@pytest.mark.parametrize('update',[{'simulation_id':'../secret'},{'estimation_method':'density'},
    {'population':123},{'reference_node_ids':['1','1']},{'reference_node_ids':[True]},
    {'accessibility_direction':'undirected'},{'model_version':'2.0.0'}])
def test_request_validation(update):
    with pytest.raises(ValidationError): ImpactRequest.model_validate({'simulation_id':SIM,**update})


def test_reference_normalization():
    assert ImpactRequest(simulation_id=SIM,reference_node_ids=[3,'1']).reference_node_ids==['1','3']


def test_api_missing_sources_and_unknown_ids(tmp_path):
    with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
        assert not client.get('/api/v1/impact/status').json()['impact_ready']
        assert client.post('/api/v1/impact',json={'simulation_id':SIM}).status_code==404
        assert client.get('/api/v1/impact/impact_'+'0'*32).status_code==404
        assert client.get('/api/v1/impact/bad-id').status_code==422
        assert client.post('/api/v1/impact',json={'simulation_id':SIM,'population':2}).status_code==422
        assert str(tmp_path) not in client.get('/api/v1/impact/status').text


def existing_baseline():
    service=DatasetService(Settings(_env_file=None))
    for folder in sorted(service.resolve_path('data/results/simulations').glob('sim_*')):
        result=read_simulation(service,folder.name)
        if result['request']['scenario_type']=='baseline' and result['identity']['code']==sim_hashes(): return result
    pytest.fail('Phase 7 readiness requires a current saved baseline simulation')


def test_real_baseline_conservation_provenance_api_and_repeat():
    settings=Settings(_env_file=None); simulation=existing_baseline()
    request=ImpactRequest(simulation_id=simulation['simulation_id'])
    service=DatasetService(settings); manifest=service.manifest.read_bytes()
    result,reused=create_impact(settings,request)
    s=result['summary']; total=s['full_cell']
    assert s['included_cell_count']==355 and s['associated_cell_count']==320 and s['unassociated_cell_count']==35
    assert total['included_population']==pytest.approx(3035.0606924612075)
    assert total['associated_population']==pytest.approx(2912.451371051371)
    assert total['unassociated_population']==pytest.approx(122.60932140983641)
    assert total['conservation_difference']==0
    assert total['categories']['modelled_accessibility_lost']['estimated_population']==0
    assert total['categories']['boundary_uncertain_impact']['estimated_population']==0
    assert s['area_weighted_sensitivity']['included_population']==pytest.approx(2757.9847194246795)
    assert s['methodology']['accessibility_definition']=='structural_directed_reachability_changes'
    assert s['source_provenance']['population_artifact']['sha256_checksum']==service.get('population_associations').sha256_checksum
    identifier=result['impact_id']; folder=service.resolve_path(ROOT+'/'+identifier)
    before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    repeat,reused=create_impact(settings,request)
    assert reused and repeat==result
    assert before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    assert manifest==service.manifest.read_bytes()
    layer=read_layer(service,identifier)
    assert layer['total']==355 and len({f['properties']['cell_id'] for f in layer['features']})==355
    assert all(f['geometry']['type']=='Polygon' for f in layer['features'])
    assert len(result['evidence'])==355 and len({e['evidence_id'] for e in result['evidence']})==355
    with TestClient(create_app(settings)) as client:
        assert client.get('/api/v1/impact/status').json()['impact_ready']
        response=client.post('/api/v1/impact',json=request.model_dump(mode='json'))
        # Match an absolute JSON path, not the relative provenance path backend/app/ on Docker.
        assert response.status_code==200 and response.json()==result and f'"{PROJECT_ROOT}' not in response.text
        assert client.get('/api/v1/impact/'+identifier).json()==result
        assert client.get('/api/v1/impact/'+identifier+'/summary').json()==s
        assert len(client.get('/api/v1/impact/'+identifier+'/layers?limit=2').json()['features'])==2
        assert client.post('/api/v1/impact',json={**request.model_dump(),'reference_node_ids':['missing']}).status_code==422
        assert client.get('/api/v1/impact/'+identifier+'/layers?limit=0').status_code==422
        schema=client.get('/openapi.json').json()
        assert schema['paths']['/api/v1/impact']['post']['requestBody']['content']['application/json']['schema']['$ref'].endswith('/ImpactRequest')


def test_real_invalid_reference_and_population_corruption_rejected(monkeypatch):
    simulation=existing_baseline(); settings=Settings(_env_file=None)
    with pytest.raises(InvalidReference): verified_context(settings,ImpactRequest(simulation_id=simulation['simulation_id'],reference_node_ids=['missing']))
    original=DatasetService.fingerprint
    def changed(service,entry):
        data=original(service,entry)
        if entry.dataset_id=='population_associations': data['sha256_checksum']='0'*64
        return data
    monkeypatch.setattr(DatasetService,'fingerprint',changed)
    with pytest.raises(ValueError,match='checksum'): verified_context(settings,ImpactRequest(simulation_id=simulation['simulation_id']))


def test_missing_association_distance_preserves_population_as_unavailable(graph,cells):
    simulation,scenario=simulation_for(graph)
    cells.loc[0,'association_distance_m']=None
    result,total,_,_=compare_population(cells,graph,scenario,simulation,ImpactRequest(simulation_id=SIM))
    assert result.set_index('cell_id').primary_impact_category['unit-a']=='other_unavailable'
    assert total['categories']['other_unavailable']['estimated_population']==1.625
    assert total['conservation_difference']==0


def test_partial_reference_loss_remains_separate_from_primary_category(graph,cells):
    simulation,scenario=simulation_for(graph,['unit-road-b'],boundary=())
    request=ImpactRequest(simulation_id=SIM,reference_node_ids=['1','3'])
    result,_,_,_=compare_population(cells,graph,scenario,simulation,request)
    row=result.set_index('cell_id').loc['unit-a']
    assert row.primary_impact_category=='modelled_accessibility_retained'
    assert row.lost_outbound_reference_ids==['3'] and row.lost_inbound_reference_ids==['3']


def fixture_persistence_context(tmp_path,graph,cells):
    service=DatasetService(Settings(_env_file=None,project_root=tmp_path))
    simulation,scenario=simulation_for(graph,['unit-road-b'])
    simulation['identity']={'unit_fixture_only':True}; simulation['source_records']={}
    simulation['result_category']='simulated'
    simulation['model_versions']={'rehearsal':'isolated-test-fixture'}
    simulation['applied_hypothetical_changes']=simulation['applied_hypothetical_changes']
    cells.to_file(tmp_path/'cells.gpkg',layer='population_associations',driver='GPKG',index=False)
    from backend.app.geospatial.raster_io import sha256
    saved=tmp_path/'data/results/simulations'/SIM
    saved.mkdir(parents=True)
    (saved/'result.json').write_text('{"isolated_fixture":true}')
    (saved/'artifacts.json').write_text('{"isolated_fixture":true}')
    identity={'request':ImpactRequest(simulation_id=SIM).model_dump(mode='json'),'code':{},
        'population_artifact':{'dataset_id':'isolated-test-fixture','local_path':'cells.gpkg',
            'sha256_checksum':sha256(tmp_path/'cells.gpkg'),'network_run_id':'isolated-test-fixture'},
        'simulation_result_checksum':sha256(saved/'result.json'),
        'simulation_artifact_manifest_checksum':sha256(saved/'artifacts.json')}
    return service,simulation,graph,scenario,cells,identity


def test_atomic_persistence_corruption_and_repeat(tmp_path,graph,cells,monkeypatch):
    import backend.app.services.impact_service as module
    import backend.app.services.simulation_service as simulations
    import backend.app.geospatial.impact_previews as previews
    context=fixture_persistence_context(tmp_path,graph,cells)
    monkeypatch.setattr(module,'verified_context',lambda *args:context)
    monkeypatch.setattr(module,'read_simulation',lambda *args:context[1])
    monkeypatch.setattr(simulations,'saved_layers',lambda *args:{})
    monkeypatch.setattr(previews,'make_impact_preview',lambda layer,layers,simulation,path:path.write_bytes(b'isolated-test-preview'))
    settings=Settings(_env_file=None,project_root=tmp_path)
    result,reused=create_impact(settings,ImpactRequest(simulation_id=SIM))
    assert not reused
    folder=tmp_path/ROOT/result['impact_id']
    before={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    repeat,reused=create_impact(settings,ImpactRequest(simulation_id=SIM))
    assert reused and repeat==result and before=={p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in folder.iterdir()}
    assert not context[0].manifest.exists()  # Synthetic fixtures never registered.
    (folder/'summary.json').write_text('{}')
    with pytest.raises(ValueError,match='checksum'): read_impact(context[0],result['impact_id'])


def test_failed_validation_publishes_no_partial_impact(tmp_path,graph,cells,monkeypatch):
    import backend.app.services.impact_service as module
    import backend.app.services.simulation_service as simulations
    import backend.app.geospatial.impact_previews as previews
    context=fixture_persistence_context(tmp_path,graph,cells)
    monkeypatch.setattr(module,'verified_context',lambda *args:context)
    monkeypatch.setattr(simulations,'saved_layers',lambda *args:{})
    monkeypatch.setattr(previews,'make_impact_preview',lambda layer,layers,simulation,path:path.write_bytes(b'isolated-test-preview'))
    def fail(*args): raise ValueError('isolated fixture validation failure')
    monkeypatch.setattr(module,'validate_serialized',fail)
    with pytest.raises(ValueError,match='validation failure'): create_impact(Settings(_env_file=None,project_root=tmp_path),ImpactRequest(simulation_id=SIM))
    assert not list((tmp_path/ROOT).iterdir())


def test_corrupt_or_missing_simulation_is_not_silently_replaced(tmp_path,monkeypatch):
    import backend.app.services.impact_service as module
    def corrupt(*args): raise ValueError('corrupted saved simulation')
    monkeypatch.setattr(module,'read_simulation',corrupt)
    with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
        response=client.post('/api/v1/impact',json={'simulation_id':SIM})
        assert response.status_code==503 and str(tmp_path) not in response.text
