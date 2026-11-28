"""Population impact on verified saved simulations, with immutable output generations."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import math
import pandas as pd
from backend.app.config import PROJECT_ROOT
from backend.app.geospatial.raster_io import sha256
from backend.app.schemas.impact import ImpactRequest,ImpactResult,ImpactSummary,VERSION,LIMITATIONS
from backend.app.schemas.simulation import SimulationRequest
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.network_service import load_baseline
from backend.app.services.simulation_service import (read_simulation,snapshot_folder,verify_recorded_sources,
    code_hashes as simulation_code_hashes,simulation_status,UnknownSimulation,SnapshotConflict)
from backend.app.simulation.scenario_model import apply_hypothetical_changes
from backend.app.simulation.crisis_engine import logical_graph_fingerprint,run_analysis
from backend.app.impact.population_impact import compare_population,validate_population

ROOT='data/results/impact'
FILES=('request.json','result.json','summary.json','population_impact.geojson','components.json','evidence.json','population_impact_map.png')
CODE_FILES=('backend/app/schemas/impact.py','backend/app/impact/population_impact.py',
    'backend/app/services/impact_service.py','backend/app/geospatial/impact_previews.py')


class InvalidReference(ValueError): pass
class UnknownImpact(LookupError): pass


def code_hashes(): return {p:sha256(PROJECT_ROOT/p) for p in CODE_FILES}


def fingerprint(identity):
    return 'impact_'+hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:32]


def population_entry(service):
    entry=service.get('population_associations')
    if not entry or entry.data_category!='real' or entry.status!='validated' or not entry.validation or not entry.validation.valid or service.public_entry(entry)['status']!='validated':
        raise ValueError('Validated real population associations unavailable')
    if service.fingerprint(entry)['sha256_checksum']!=entry.sha256_checksum:
        raise ValueError('Population association checksum mismatch')
    return entry


def impact_status(settings):
    ready=False; reasons=[]
    sim=simulation_status(settings)['simulation_ready']
    try:
        population_entry(DatasetService(settings)); ready=True
    except (OSError,ValueError,KeyError,TypeError,RegistryError): reasons.append('Validated population associations unavailable')
    if not sim: reasons.append('Current defensive rehearsal inputs unavailable')
    return {'status':'ready' if ready and sim else 'unavailable','impact_ready':ready and sim,
        'population_ready':ready,'simulation_ready':sim,'model_version':VERSION,'reasons':reasons,'limitations':LIMITATIONS}


def verified_context(settings,request):
    import geopandas as gpd
    from backend.app.routing.baseline import resolve_node
    service=DatasetService(settings)
    simulation=read_simulation(service,request.simulation_id)
    if simulation['identity']['code']!=simulation_code_hashes():
        raise SnapshotConflict('Saved simulation engine differs; use a simulation with the current engine before computing population impact')
    verify_recorded_sources(service,simulation['source_records'])
    entry=population_entry(service)
    if entry.provenance.get('run_id')!=simulation['identity']['network_run_id']:
        raise ValueError('Population associations and saved simulation use different network generations')
    # The network generation links these associations to the exact recorded GHSL source.
    recorded=simulation['source_records']['ghsl_population']
    parents=entry.provenance.get('source_checksums',{})
    if parents.get('ghsl_population')!=recorded['sha256_checksum']:
        raise ValueError('GHSL provenance differs from the saved simulation')
    graph_record=simulation['source_records']['baseline_network']
    baseline=load_baseline(service.resolve_path(graph_record['local_path']))
    mapping_record=simulation['source_records']['physical_segment_mapping']
    mapping=json.loads(service.resolve_path(mapping_record['local_path']).read_text())
    before=logical_graph_fingerprint(baseline)
    scenario,_=apply_hypothetical_changes(baseline,mapping,SimulationRequest.model_validate(simulation['request']))
    try:
        for node in request.reference_node_ids: resolve_node(baseline,node)
    except ValueError:
        raise InvalidReference('Reference IDs must be valid original road nodes; no facility status is implied') from None
    # Reproduce the saved partitions/reachability before joining population.
    boundary={'potential_boundary_adjacent_nodes':[{'node_id':n} for n in simulation['boundary_uncertainty']['potential_boundary_node_ids']],
        'engineering_boundary_band_m':simulation['boundary_uncertainty']['engineering_boundary_band_m'],
        'method':simulation['boundary_uncertainty']['method']}
    analysis,_=run_analysis(baseline,mapping,SimulationRequest.model_validate(simulation['request']),boundary)
    for key in ('baseline','scenario','component_comparison','reachability_comparison'):
        if analysis[key]!=simulation[key]: raise ValueError('Saved simulation cannot be reproduced consistently')
    if before!=logical_graph_fingerprint(baseline): raise ValueError('Baseline graph was modified')
    cells=gpd.read_file(service.resolve_path(entry.local_path),layer='population_associations')
    validate_population(cells)
    folder=snapshot_folder(service,request.simulation_id)
    identity={'algorithm':'population-impact-v1','model_version':VERSION,'code':code_hashes(),
        'request':request.model_dump(mode='json'),'simulation_identity':simulation['identity'],
        'simulation_result_checksum':sha256(folder/'result.json'),
        'population_artifact':{'dataset_id':entry.dataset_id,'local_path':entry.local_path,
            'sha256_checksum':entry.sha256_checksum,'network_run_id':entry.provenance['run_id'],
            'provenance':entry.provenance},'simulation_artifact_manifest_checksum':sha256(folder/'artifacts.json')}
    return service,simulation,baseline,scenario,cells,identity


def create_impact(settings,request):
    request=ImpactRequest.model_validate(request.model_dump() if isinstance(request,ImpactRequest) else request)
    service,simulation,baseline,scenario,cells,identity=verified_context(settings,request)
    impact_id=fingerprint(identity); parent=service.resolve_path(ROOT); final=parent/impact_id
    if final.exists(): return read_impact(service,impact_id),True
    original=logical_graph_fingerprint(baseline)
    frame,totals,sensitivity,components=compare_population(cells,baseline,scenario,simulation,request)
    evidence=[]
    for kind in ('weak','strong'):
        for component in components[kind]:
            component['evidence_id']=impact_id+':'+kind+':'+component['scenario_component_id']
            component['limitations']=[LIMITATIONS[3],LIMITATIONS[4],LIMITATIONS[6]]
    for row in frame.itertuples():
        evidence.append({'evidence_id':impact_id+':'+row.cell_id,'simulation_id':request.simulation_id,'impact_id':impact_id,
            'cell_id':row.cell_id,'finding':row.primary_impact_category,'estimated_population':row.population_estimate,
            'reference_year':int(row.reference_year),'source_dataset_id':row.source_dataset_id,
            'associated_node_id':None if pd.isna(row.associated_node_id) else str(row.associated_node_id),
            'external_connectivity_unverified':True,'actual_access_verified':False,
            'missing_data_reason':row.classification_reason if row.primary_impact_category in ('population_unassociated','other_unavailable') else None,
            'geographic_reference':'population_impact.geojson feature with matching cell_id',
            'scenario_assumptions':simulation['applied_hypothetical_changes'],
            'source_dataset_ids':['ghsl_population','population_associations'],
            'source_checksum':identity['population_artifact']['sha256_checksum'],
            'uncertainty_indicators':['nearest_node_proximity_only','external_connectivity_unverified','modelled_2020_population'],
            'limitations':LIMITATIONS,
            'interpretation':'Python-calculated model estimate; no historical isolation or demographic inference.'})
    frame['evidence_id']=[impact_id+':'+c for c in frame.cell_id]
    frame['impact_id']=impact_id; frame['simulation_id']=request.simulation_id
    references=[{'node_id':n,'role':'analytical_accessibility_anchor','verified_emergency_facility':False} for n in request.reference_node_ids]
    summary={'impact_id':impact_id,'simulation_id':request.simulation_id,'scenario_id':simulation['request']['scenario_id'],
        'request':request.model_dump(mode='json'),'interpretation':'Estimated accessibility under the saved scenario assumptions; not observed historical isolation.',
        'active_artifact_versions':{'population_network_generation':identity['population_artifact']['network_run_id'],
            'simulation_model_versions':simulation['model_versions'],'impact_model_version':VERSION},
        'included_cell_count':len(frame),'associated_cell_count':int(frame.associated_node_id.notna().sum()),
        'unassociated_cell_count':int(frame.associated_node_id.isna().sum()),'full_cell':totals,'area_weighted_sensitivity':sensitivity,
        'methodology':{'primary_population_estimate':'full_cell','sensitivity':'area_weighted_uniform_within_cell' if sensitivity else None,
            'accessibility_definition':'any_analytical_reference_per_direction' if references else 'structural_directed_reachability_changes',
            'direction':request.accessibility_direction,'both_directions_policy':'Require each direction separately; the reachable anchor may differ by direction.',
            'reference_loss_policy':'With anchors: complete loss of all reachable anchors in a requested direction. Partial anchor loss is a separate indicator.',
            'structural_loss_policy':'Without anchors: any loss of reachable road nodes in a requested direction, not access to emergency services.',
            'boundary_category_policy':'A newly lost result with potential boundary nodes in its scenario weak component is boundary_uncertain_impact; other modelled losses still retain external uncertainty.',
            'category_precedence':['unassociated','missing_graph_node','baseline_unavailable','boundary_uncertain_new_loss','modelled_new_loss','retained'],
            'percent_denominator':'total included full-cell population (or total area-weighted population for the sensitivity table)'},
        'reference_nodes':references,'scenario_assumptions':simulation['applied_hypothetical_changes'],
        'indicators':{'newly_lost_including_boundary_uncertain_population':math.fsum(frame.loc[frame.get('newly_lost_under_selected_definition',pd.Series(False,index=frame.index)).fillna(False),'population_estimate']),
            'component_membership_changed_cells':int(frame.get('component_membership_changed',pd.Series(False,index=frame.index)).fillna(False).sum()),
            'note':'Indicators can overlap primary categories; do not add indicator totals to the category conservation sum.'},
        'source_provenance':{'population_artifact':identity['population_artifact'],'simulation_source_records':simulation['source_records'],
            'summary_evidence_id':impact_id+':population-summary',
            'simulation_result_checksum':identity['simulation_result_checksum']},'limitations':LIMITATIONS}
    if original!=logical_graph_fingerprint(baseline): raise ValueError('Baseline graph changed during impact analysis')
    result=ImpactResult.model_validate({'impact_id':impact_id,'identity':identity,'summary':summary,'components':components,
        'evidence':evidence,'output_validation':{'population_conserved':True,'associations_conserved':True,
            'unique_cells':True,'baseline_immutable':True,'real_geometry_preserved':True}}).model_dump(mode='json')
    geographic=json.loads(frame.to_crs(4326).to_json(drop_id=True,na='null'))
    geographic.update(impact_id=impact_id,total=len(frame),offset=0,limit=len(frame),limitations=LIMITATIONS)
    parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent,prefix='.impact-') as temp:
        stage=Path(temp)/'complete'; stage.mkdir()
        for name,value in [('request.json',request.model_dump(mode='json')),('result.json',result),('summary.json',result['summary']),
            ('population_impact.geojson',geographic),('components.json',components),('evidence.json',evidence)]: atomic_json(stage/name,value)
        from backend.app.geospatial.impact_previews import make_impact_preview
        from backend.app.services.simulation_service import saved_layers
        layers=saved_layers(service,request.simulation_id)
        make_impact_preview(geographic,layers,simulation,stage/'population_impact_map.png')
        validate_serialized(stage,cells,result)
        if sha256(service.resolve_path(identity['population_artifact']['local_path']))!=identity['population_artifact']['sha256_checksum']:
            raise ValueError('Population artifact changed during analysis')
        read_simulation(service,request.simulation_id)
        recorded_folder=snapshot_folder(service,request.simulation_id)
        if sha256(recorded_folder/'result.json')!=identity['simulation_result_checksum'] or sha256(recorded_folder/'artifacts.json')!=identity['simulation_artifact_manifest_checksum']:
            raise ValueError('Simulation snapshot changed during impact analysis')
        atomic_json(stage/'artifacts.json',{'impact_id':impact_id,'result_category':'simulated' if simulation['result_category']=='simulated' else 'derived_baseline_analysis',
            'files':{name:sha256(stage/name) for name in FILES}})
        try: stage.rename(final)
        except OSError:
            if not final.exists(): raise
            return read_impact(service,impact_id),True
    return read_impact(service,impact_id),False


def validate_serialized(folder,cells,result):
    import geopandas as gpd
    import numpy as np
    actual=gpd.read_file(folder/'population_impact.geojson').sort_values('cell_id')
    expected=cells.sort_values('cell_id')
    if list(actual.cell_id)!=list(expected.cell_id) or not actual.cell_id.is_unique or actual.crs.to_epsg()!=4326 or not actual.geometry.is_valid.all():
        raise ValueError('Impact export lost cell identity or valid geometry')
    for col in ('population_estimate','area_weighted_estimate'):
        if col in expected: np.testing.assert_array_equal(actual[col],expected[col])
    if not all(a.equals_exact(b,1e-12) for a,b in zip(actual.geometry,expected.to_crs(4326).geometry)):
        raise ValueError('Impact export changed actual population geometry')
    from backend.app.impact.population_impact import estimate_totals
    if estimate_totals(actual,'population_estimate')!=result['summary']['full_cell']:
        raise ValueError('Serialized population category totals differ')
    ImpactResult.model_validate_json((folder/'result.json').read_text())


def folder_for(service,impact_id):
    if not re.fullmatch(r'impact_[a-f0-9]{32}',impact_id): raise UnknownImpact('Unknown impact identifier')
    folder=service.resolve_path(ROOT+'/'+impact_id)
    if not folder.is_dir(): raise UnknownImpact('Unknown impact identifier')
    return folder


def read_impact(service,impact_id):
    folder=folder_for(service,impact_id)
    manifest=json.loads((folder/'artifacts.json').read_text())
    if manifest['impact_id']!=impact_id or set(manifest['files'])!=set(FILES): raise ValueError('Invalid impact manifest')
    for name,checksum in manifest['files'].items():
        if sha256(service.resolve_path(ROOT+'/'+impact_id+'/'+name))!=checksum: raise ValueError('Impact artifact checksum mismatch')
    result=ImpactResult.model_validate_json((folder/'result.json').read_text()).model_dump(mode='json')
    if result['impact_id']!=impact_id or fingerprint(result['identity'])!=impact_id: raise ValueError('Impact identity mismatch')
    if result['identity']['request']!=result['summary']['request'] or result['summary']['impact_id']!=impact_id:
        raise ValueError('Impact request or summary identity differs')
    return result


def read_layer(service,impact_id,offset=0,limit=500):
    read_impact(service,impact_id)
    layer=json.loads((folder_for(service,impact_id)/'population_impact.geojson').read_text())
    layer.update(features=layer['features'][offset:offset+limit],offset=offset,limit=limit)
    return layer
