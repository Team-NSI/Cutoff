"""Offline, versioned baseline builds and lightweight validated HTTP readers."""
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from backend.app.config import PROJECT_ROOT
from backend.app.schemas.network import NetworkConfig
from backend.app.schemas.dataset import Dataset, ValidationReport
from backend.app.services.dataset_service import DatasetService
from backend.app.services.preprocessing_service import (atomic_json, verify_inputs,
    preprocessing_status, check_report_outputs, write_geojson)
from backend.app.geospatial.raster_io import sha256

REPORT_PATH = 'data/results/network_model_report.json'
CONFIG_PATH = 'data/scenarios/hannes_2025_network.config.json'
NETWORK_FILES = ('backend/app/simulation/network_model.py','backend/app/simulation/network_validation.py',
    'backend/app/routing/baseline.py','backend/app/impact/population_association.py',
    'backend/app/schemas/network.py','backend/app/services/network_service.py','backend/app/geospatial/network_previews.py')


def code_hashes():
    return {p:sha256(PROJECT_ROOT/p) for p in NETWORK_FILES}


def load_config(service):
    return NetworkConfig.model_validate_json(service.resolve_path(CONFIG_PATH).read_text())


def verified_context(settings):
    service = DatasetService(settings)
    if not preprocessing_status(settings)['preprocessing_ready']:
        raise ValueError('Current validated preprocessing is required')
    inputs = verify_inputs(service)
    report_entry = service.get('preprocessing_report')
    report = json.loads(service.resolve_path(report_entry.local_path).read_text())
    check_report_outputs(service,report)
    for key in ('road_features','population_cells','preprocessing_report'):
        entry = service.get(key)
        if entry is None or entry.status != 'validated' or entry.data_category != 'real' or not entry.validation.valid:
            raise ValueError('Validated real preprocessing inputs required')
        if entry.provenance.get('run_id') != report['run_id'] or service.fingerprint(entry)['sha256_checksum'] != entry.sha256_checksum:
            raise ValueError('Preprocessing integrity or generation mismatch')
        inputs[key] = entry
    for key,value in report['source_checksums'].items():
        if key not in inputs or inputs[key].sha256_checksum != value:
            raise ValueError('Preprocessing source provenance mismatch')
    config = load_config(service)
    scenario_path = service.resolve_path('data/scenarios/hannes_2025.json')
    identity = {'algorithm':'phase5-v1','code':code_hashes(),'configuration':config.model_dump(),
        'configuration_checksum':sha256(service.resolve_path(CONFIG_PATH)),
        'preprocessing_run_id':report['run_id'],'scenario_checksum':sha256(scenario_path),
        'source_checksums':{k:v.sha256_checksum for k,v in inputs.items()}}
    run_id = hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
    return service,inputs,report,config,identity,run_id


def verify_artifacts(service, report):
    for output in report['outputs']+report['previews']:
        path = service.resolve_path(output['local_path'])
        if not path.is_file() or sha256(path) != output['sha256_checksum']:
            raise ValueError('Network artifact checksum mismatch')


def publish(service,report):
    now = datetime.now(timezone.utc)
    registry = service.load()
    keys = {o['dataset_id'] for o in report['outputs']}|{'network_model_report'}
    entries = [e for e in registry.datasets if e.dataset_id not in keys]
    for output in report['outputs']+[{'dataset_id':'network_model_report','local_path':REPORT_PATH,'file_format':'json','crs':None}]:
        key = output['dataset_id']
        entry = Dataset(dataset_id=key,name=key.replace('_',' ').capitalize(),
            description='Validated real baseline connectivity; no disruption, hazard or safety guarantee.',
            provider='CutOff Rehearse; attributed OSM and GHSL sources',data_category='real',representation='derived',
            local_path=output['local_path'],file_format=output['file_format'],crs=output.get('crs'),
            units={'distance':'m','population':'estimated people per full native cell'},status='validated',
            acquisition_timestamp=now,acquisition_method='Offline baseline network modelling',
            license='Combined source terms; see provenance',attribution='; '.join(report['source_attribution']),
            limitations=report['limitations'],
            validation=ValidationReport(valid=True,checked_at=now,kind='network_baseline',details=report['output_validation']),
            provenance={'run_id':report['run_id'],'source_checksums':report['identity']['source_checksums'],
                'preprocessing_run_id':report['identity']['preprocessing_run_id'],'configuration':report['configuration'],
                'source_metadata':report['source_metadata'],'code_hashes':report['identity']['code']})
        entry = entry.model_copy(update=service.fingerprint(entry))
        entries.append(entry)
    registry.datasets = entries
    service.save(registry)


def load_baseline(path):
    import osmnx as ox
    from backend.app.simulation.network_model import validate_network
    graph = ox.load_graphml(path,edge_dtypes={'metric_length_m':float})
    validate_network(graph)
    return graph


def validate_exports(stage,graph,cells,mapping):
    import geopandas as gpd
    import numpy as np
    restored = load_baseline(stage/'baseline.graphml')
    if set(restored) != set(graph) or set(restored.edges(keys=True)) != set(graph.edges(keys=True)):
        raise ValueError('GraphML topology round trip failed')
    for u,v,k,d in graph.edges(keys=True,data=True):
        actual = restored.edges[u,v,k]
        if actual['edge_id'] != d['edge_id'] or actual['physical_segment_id'] != d['physical_segment_id'] or not actual['geometry'].equals_exact(d['geometry'],1e-8) or actual['metric_length_m'] != d['metric_length_m']:
            raise ValueError('GraphML metric or identity round trip failed')
    if sum(len(v['edges']) for v in mapping.values()) != graph.number_of_edges():
        raise ValueError('Incomplete physical mapping')
    for name,crs in [('population_associations.gpkg',3067),('population_associations.geojson',4326)]:
        actual = gpd.read_file(stage/name).sort_values('cell_id')
        expected = cells.sort_values('cell_id')
        if list(actual.cell_id) != list(expected.cell_id) or not actual.cell_id.is_unique or actual.crs.to_epsg()!=crs or not actual.geometry.is_valid.all():
            raise ValueError('Exported population geometry or identity mismatch')
        np.testing.assert_array_equal(actual.population_estimate.to_numpy(),expected.population_estimate.to_numpy())
        np.testing.assert_allclose(actual.association_distance_m,expected.association_distance_m,rtol=0,atol=1e-10)
        if actual.associated_node_id.fillna('').tolist() != expected.associated_node_id.fillna('').tolist():
            raise ValueError('Exported associations changed')
    return {'graph_roundtrip':True,'keyed_identity_preserved':True,'mapping_complete':True,
            'population_values_preserved':True,'population_conserved':True,'geometry_valid':True}


def run_network_model(settings):
    import geopandas as gpd
    import osmnx as ox
    from backend.app.geospatial.study_area import load_scenario
    from backend.app.simulation.network_model import load_network,physical_mapping
    from backend.app.simulation.network_validation import topology_summary,baseline_components,boundary_diagnostics
    from backend.app.impact.population_association import associate_population
    from backend.app.geospatial.network_previews import make_network_previews
    from backend.app.routing.baseline import shortest_route
    service,inputs,preprocessing,config,identity,run_id = verified_context(settings)
    parent = service.resolve_path('data/processed/network/hannes_2025')
    final = parent/run_id
    preview_final = service.resolve_path(f'data/results/previews/network/{run_id}')
    if final.exists():
        report = json.loads((final/'run_report.json').read_text())
        if report['identity'] != identity:
            raise ValueError('Existing generation identity mismatch')
        verify_artifacts(service,report)
        canonical = service.resolve_path(REPORT_PATH)
        if not canonical.exists() or json.loads(canonical.read_text()) != report or not network_status(settings)['network_ready']:
            atomic_json(canonical,report)
            publish(service,report)
        return report,True
    graph = load_network(service.resolve_path(inputs['osm_roads'].local_path),service.resolve_path(inputs['road_features'].local_path))
    population = gpd.read_file(service.resolve_path(inputs['population_cells'].local_path),layer='population_cells')
    cells,association = associate_population(graph,population,config.maximum_association_distance_m)
    physical = physical_mapping(graph)
    topology = topology_summary(graph)
    components = baseline_components(graph,cells)
    area = load_scenario(service.resolve_path('data/scenarios/hannes_2025.json')).study_area.geometry()
    boundary = boundary_diagnostics(graph,area,config.boundary_band_m)
    routing_verification = shortest_route(graph,min(graph),max(graph))['properties']
    parent.mkdir(parents=True,exist_ok=True)
    preview_final.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent,prefix='.build-') as temporary:
        stage = Path(temporary)/'complete'; stage.mkdir()
        ox.save_graphml(graph,stage/'baseline.graphml')
        atomic_json(stage/'physical_segment_mapping.json',physical)
        cells.to_file(stage/'population_associations.gpkg',layer='population_associations',driver='GPKG',index=False)
        write_geojson(cells.to_crs(4326),stage/'population_associations.geojson')
        atomic_json(stage/'baseline_components.json',components)
        validation = validate_exports(stage,graph,cells,physical)
        make_network_previews(graph,cells,area,boundary,stage/'previews')
        specifications = [('baseline_network','baseline.graphml','graphml',3067),
            ('physical_segment_mapping','physical_segment_mapping.json','json',None),
            ('population_associations','population_associations.gpkg','gpkg',3067),
            ('population_associations_geojson','population_associations.geojson','geojson',4326),
            ('baseline_components','baseline_components.json','json',None)]
        outputs = [{'dataset_id':key,'local_path':(final/name).relative_to(service.root).as_posix(),
            'file_format':fmt,'crs':f'EPSG:{crs}' if crs else None,'sha256_checksum':sha256(stage/name),
            'file_size_bytes':(stage/name).stat().st_size} for key,name,fmt,crs in specifications]
        previews = [{'local_path':(preview_final/p.name).relative_to(service.root).as_posix(),
            'sha256_checksum':sha256(p),'file_size_bytes':p.stat().st_size} for p in sorted((stage/'previews').glob('*.png'))]
        report = {'run_id':run_id,'processed_at':datetime.now(timezone.utc).isoformat(),
            'network_ready':True,'simulation_ready':False,'identity':identity,'configuration':config.model_dump(),
            'topology':topology,'population':association,'boundary':boundary,
            'routing_verification':routing_verification,
            'baseline_connectivity':{k:v for k,v in components.items() if k!='nodes'},
            'source_attribution':preprocessing['source_attribution'],'source_metadata':preprocessing['source_metadata'],
            'output_validation':validation,'outputs':outputs,'previews':previews,
            'threshold_rationale':f"Actual nearest-node statistics are recorded in population.distance_statistics_m. Selected {config.maximum_association_distance_m:g} m engineering threshold; compare 100/250/500 m sensitivities. Not an accessibility standard. Initial 250 m was selected after observing median 83.65 m and p90 249.34 m in the Phase 5 inputs.",
            'limitations':[association['limitation'],boundary['limitation'],topology['limitation'],
                'No verified facilities, closures, access paths, travel times, hazard scores or simulations.',
                'Mixed source years: OSM 2026, GHSL 2020, TCD 2018, Luke 2023, historical weather 2025.']}
        atomic_json(stage/'run_report.json',report)
        # Recheck sources and preprocessing immediately before publication.
        if verified_context(settings)[4] != identity:
            raise ValueError('Inputs changed during network build')
        if preview_final.exists():
            for item in previews:
                if sha256(service.resolve_path(item['local_path'])) != item['sha256_checksum']:
                    raise ValueError('Existing previews differ from completed generation')
            shutil.rmtree(stage/'previews')
        else:
            (stage/'previews').rename(preview_final)
        stage.rename(final)
    verify_artifacts(service,report)
    atomic_json(service.resolve_path(REPORT_PATH),report)
    publish(service,report)
    return report,False


def network_status(settings):
    service = DatasetService(settings)
    path = service.resolve_path(REPORT_PATH)
    if not path.exists():
        return {'status':'not_run','network_ready':False,'simulation_ready':False,'reasons':[]}
    report = json.loads(path.read_text())
    reasons = []
    if not preprocessing_status(settings)['preprocessing_ready']:
        reasons.append('Preprocessing is not current')
    identity = report['identity']
    if identity['code'] != code_hashes() or identity['configuration'] != load_config(service).model_dump() or identity['configuration_checksum'] != sha256(service.resolve_path(CONFIG_PATH)):
        reasons.append('Network code or configuration changed')
    if identity['scenario_checksum'] != sha256(service.resolve_path('data/scenarios/hannes_2025.json')):
        reasons.append('Scenario changed')
    for key,checksum in identity['source_checksums'].items():
        entry = service.get(key)
        if not entry or entry.sha256_checksum != checksum or service.public_entry(entry)['status']!='validated':
            reasons.append(f'Input changed or unavailable: {key}')
    for output in report['outputs']+[{'dataset_id':'network_model_report','local_path':REPORT_PATH}]:
        entry = service.get(output['dataset_id'])
        if not entry or entry.local_path != output['local_path'] or entry.provenance.get('run_id') != report['run_id'] or service.public_entry(entry)['status']!='validated' or (output.get('sha256_checksum') and entry.sha256_checksum != output['sha256_checksum']):
            reasons.append('Network output changed or unavailable: '+output['dataset_id'])
    return {'status':'stale' if reasons else 'validated','network_ready':not reasons,'simulation_ready':False,
        'run_id':report['run_id'],'reasons':reasons}


@lru_cache(maxsize=4)
def _cached_graph(path,checksum,size,mtime):
    if sha256(Path(path)) != checksum:
        raise ValueError('Baseline graph checksum mismatch')
    return load_baseline(path)


def read_network(settings):
    service = DatasetService(settings)
    if not network_status(settings)['network_ready']:
        raise ValueError('Validated network outputs are unavailable; run the offline build')
    entry = service.get('baseline_network')
    path = service.resolve_path(entry.local_path)
    stat = path.stat()
    return _cached_graph(str(path),entry.sha256_checksum,stat.st_size,stat.st_mtime_ns)
