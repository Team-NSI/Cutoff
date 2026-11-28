"""Verified defensive rehearsals persisted as independent, labelled local snapshots."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import tempfile

from backend.app.config import PROJECT_ROOT
from backend.app.geospatial.raster_io import sha256
from backend.app.geospatial.study_area import load_scenario
from backend.app.schemas.simulation import (SimulationRequest,SimulationResult,SimulationSummary,
    SimulationLayers,SourceRecord,ENGINE_VERSION,SCENARIO_TYPES,LIMITATIONS)
from backend.app.services.dataset_service import DatasetService,RegistryError
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.network_service import network_status,verify_artifacts,read_network,load_baseline
from backend.app.services.exposure_service import (exposure_status,verified_context as verified_exposure_context,
    read_artifact,select_timestamp)
from backend.app.simulation.scenario_model import InvalidScenario,apply_hypothetical_changes
from backend.app.simulation.crisis_engine import run_analysis,build_layers,compare_routes

ROOT='data/results/simulations'
LAYER_NAMES=('baseline_roads','scenario_roads','component_nodes','baseline_route','scenario_route')
ARTIFACT_NAMES=('request.json','result.json','summary.json','component_comparison.json',
    'baseline_roads.geojson','scenario_roads.geojson','component_nodes.geojson',
    'baseline_route.geojson','scenario_route.geojson','network_comparison.png')
CODE_FILES=('backend/app/schemas/simulation.py','backend/app/simulation/scenario_model.py',
    'backend/app/simulation/crisis_engine.py','backend/app/simulation/connectivity_analysis.py',
    'backend/app/services/simulation_service.py','backend/app/geospatial/simulation_previews.py',
    'backend/app/routing/baseline.py','backend/app/simulation/network_model.py',
    'backend/app/geospatial/road_preprocessing.py')


class UnknownScenario(LookupError):
    pass


class UnknownSimulation(LookupError):
    pass


class UnknownObservation(LookupError):
    pass


class SnapshotConflict(ValueError):
    pass


class InputsUnavailable(ValueError):
    pass


def code_hashes():
    return {p:sha256(PROJECT_ROOT/p) for p in CODE_FILES}


def simulation_fingerprint(identity):
    return 'sim_'+hashlib.sha256(json.dumps(identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:32]


def scenario_catalog(settings):
    service=DatasetService(settings)
    scenario=load_scenario(service.resolve_path('data/scenarios/hannes_2025.json'))
    timestamps=[]
    if exposure_status(settings)['exposure_ready']:
        summary=read_artifact(settings,'exposure_summary')
        timestamps=[s['weather']['timestamp_utc'] for s in summary['temporal_summaries']]
    return {'scenarios':[{'scenario_id':scenario.scenario_id,'name':scenario.name,
        'study_area':scenario.study_area.model_dump(),'event_start':scenario.event_start.isoformat(),
        'event_end':scenario.event_end.isoformat(),'timezone':scenario.timezone,
        'available_weather_timestamps_utc':timestamps,'model_configuration_version':ENGINE_VERSION,
        'scenario_types':list(SCENARIO_TYPES),'weather_context':'Actual historical observations; not historical closure evidence.'}],
        'supported_scenario_types':list(SCENARIO_TYPES),'explicit_assumptions_required':True,'limitations':LIMITATIONS}


def simulation_status(settings):
    reasons=[]; network_ready=False; exposure_ready=False
    try:
        network_ready=network_status(settings)['network_ready']
        exposure_ready=exposure_status(settings)['exposure_ready']
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        reasons.append('Required input metadata is unavailable or invalid')
    if not network_ready: reasons.append('Validated baseline network inputs are not ready')
    if not exposure_ready: reasons.append('Validated actual exposure inputs are not ready')
    return {'status':'ready' if not reasons else 'unavailable','network_ready':network_ready,
        'exposure_ready':exposure_ready,'simulation_ready':not reasons,
        'model_configuration_version':ENGINE_VERSION,'capability':'defensive_rehearsal_only',
        'reasons':reasons,'limitations':LIMITATIONS}


def verified_inputs(settings,request):
    service=DatasetService(settings)
    scenario=load_scenario(service.resolve_path('data/scenarios/hannes_2025.json'))
    if request.scenario_id!=scenario.scenario_id:
        raise UnknownScenario('Unknown configured scenario')
    try:
        service,inputs,preprocessing,network,config,scenario,_,_=verified_exposure_context(settings)
        if not exposure_status(settings)['exposure_ready']:
            raise InputsUnavailable('Current validated exposure inputs are required')
        for key in ('road_exposure_geojson','exposure_timeseries','exposure_summary','exposure_model_report'):
            entry=service.get(key)
            if not entry or entry.data_category!='real' or entry.status!='validated' or not entry.validation or not entry.validation.valid or not entry.local_path:
                raise InputsUnavailable('Validated real exposure artifacts are required')
            if service.fingerprint(entry)['sha256_checksum']!=entry.sha256_checksum:
                raise InputsUnavailable('Required input checksum mismatch')
            inputs[key]=entry
        exposure=json.loads(service.resolve_path(inputs['exposure_model_report'].local_path).read_text())
        verify_artifacts(service,exposure)
        if exposure['identity']['network_run_id']!=network['run_id'] or exposure['identity']['preprocessing_run_id']!=preprocessing['run_id']:
            raise InputsUnavailable('Exposure and network provenance differ')
        for key in ('road_exposure_geojson','exposure_timeseries','exposure_summary','exposure_model_report'):
            if inputs[key].provenance.get('run_id')!=exposure['run_id']:
                raise InputsUnavailable('Exposure artifact generation mismatch')
        summary=read_artifact(settings,'exposure_summary')
        try:
            timestamp=select_timestamp(summary,request.weather_timestamp.isoformat())
        except LookupError:
            raise UnknownObservation('No actual acquired event observation exists at the requested timestamp') from None
        selected_summary=next(s for s in summary['temporal_summaries'] if s['weather']['timestamp_utc']==timestamp)
        features=deepcopy(read_artifact(settings,'road_exposure_geojson')['features'])
        series=read_artifact(settings,'exposure_timeseries')
        rows=series[series.timestamp_utc==timestamp]
        if not rows.physical_segment_id.is_unique or set(rows.physical_segment_id)!={f['properties']['physical_segment_id'] for f in features}:
            raise InputsUnavailable('Selected exposure snapshot has missing or duplicate physical references')
        values={r['physical_segment_id']:r for r in json.loads(rows.to_json(orient='records',double_precision=15))}
        for feature in features: feature['properties'].update(values[feature['properties']['physical_segment_id']])
        graph=read_network(settings)
        mapping=json.loads(service.resolve_path(inputs['physical_segment_mapping'].local_path).read_text())
        records={key:SourceRecord(local_path=e.local_path,sha256_checksum=e.sha256_checksum,
            data_category='real',generation_id=e.provenance.get('run_id')).model_dump(mode='json') for key,e in inputs.items()}
        identity={'algorithm':'defensive-rehearsal-v1','engine_version':ENGINE_VERSION,'code':code_hashes(),
            'request':request.model_dump(mode='json'),'source_records':records,
            'scenario_checksum':sha256(service.resolve_path('data/scenarios/hannes_2025.json')),
            'network_run_id':network['run_id'],'exposure_run_id':exposure['run_id'],'preprocessing_run_id':preprocessing['run_id'],
            'model_versions':{'rehearsal':ENGINE_VERSION,'exposure':config.model_version,
                'network':network['identity']['algorithm'],'preprocessing':preprocessing['algorithm_version']}}
        context={'weather':selected_summary['weather'],'exposure_model_version':config.model_version,
            'road_buffer_metres':config.road_buffer_metres,'wind_reference_mps':config.wind_reference_mps,
            'classification_reference':summary['classification_reference'],'selected_exposure_summary':selected_summary,
            'station_distance_to_study_centre_m':exposure['contextual_weather']['distance_to_study_centre_m'],
            'gust_direction_known':False,'weather_is_contextual':True,'automatic_disruption_selection':False,
            'limitations':exposure['limitations']}
        return service,scenario,graph,mapping,features,identity,context,network['boundary']
    except (UnknownScenario,UnknownObservation,InvalidScenario,InputsUnavailable):
        raise
    except (OSError,ValueError,KeyError,TypeError,RegistryError) as exc:
        raise InputsUnavailable('Required baseline or exposure inputs are unavailable or invalid') from exc


def verify_recorded_sources(service,records,require_current=False):
    for key,value in records.items():
        record=SourceRecord.model_validate(value)
        path=service.resolve_path(record.local_path)
        if not path.is_file() or sha256(path)!=record.sha256_checksum:
            raise InputsUnavailable('A recorded input snapshot is missing or changed')
        if require_current:
            entry=service.get(key)
            if not entry or entry.local_path!=record.local_path or entry.sha256_checksum!=record.sha256_checksum or service.public_entry(entry)['status']!='validated':
                raise InputsUnavailable('Registered inputs changed during the rehearsal')


def summary_of(result):
    counts=('node_count','directed_edge_count','weak_component_count','strong_component_count',
        'largest_weak_component_nodes','largest_strong_component_nodes','reachable_ordered_node_pairs',
        'unreachable_ordered_node_pairs','physical_availability')
    return SimulationSummary.model_validate({'simulation_id':result['simulation_id'],'request':result['request'],
        'result_category':result['result_category'],'model_versions':result['model_versions'],
        'baseline':{k:result['baseline'][k] for k in counts},'scenario':{k:result['scenario'][k] for k in counts},
        'reachability_change':{k:v for k,v in result['reachability_comparison'].items() if k!='node_changes'},
        'route_comparison':result['route_comparison'],'exposure_context':result['exposure_context'],
        'boundary_uncertainty':result['boundary_uncertainty'],'limitations':result['limitations']}).model_dump(mode='json')


def validate_layers(layers,result,mapping,source_features):
    from shapely.geometry import shape
    expected={f['properties']['physical_segment_id']:f for f in source_features}
    changes={c['physical_segment_id'] for c in result['applied_hypothetical_changes']}
    for context in ('baseline','scenario'):
        features=layers[context+'_roads']['features']
        ids=[f['properties']['physical_segment_id'] for f in features]
        if len(ids)!=len(set(ids)) or set(ids)!=set(mapping):
            raise ValueError('Road layers lost or duplicated physical references')
        unavailable=set()
        for feature in features:
            p=feature['properties']; segment=p['physical_segment_id']
            if not shape(feature['geometry']).equals_exact(shape(expected[segment]['geometry']),1e-12):
                raise ValueError('A simulation changed actual source road geometry')
            if p['directed_edges']!=mapping[segment]['edges'] or p['availability_is_observed']:
                raise ValueError('Simulation map identity or hypothetical labels are inconsistent')
            if not p['available_in_model']: unavailable.add(segment)
        if unavailable!=(changes if context=='scenario' else set()):
            raise ValueError('Availability layer contradicts explicit assumptions')
    nodes=layers['component_nodes']['features']
    if len(nodes)!=result['baseline']['node_count'] or len({f['properties']['node_id'] for f in nodes})!=len(nodes):
        raise ValueError('Component layer lost or duplicated original nodes')
    SimulationLayers.model_validate(layers)


def persist_snapshot(service,result,layers,scenario):
    from backend.app.geospatial.simulation_previews import make_simulation_preview
    layers=SimulationLayers.model_validate(layers).model_dump(mode='json')
    identifier=result['simulation_id']; parent=service.resolve_path(ROOT); parent.mkdir(parents=True,exist_ok=True)
    final=parent/identifier
    if final.exists():
        saved=read_simulation(service,identifier)
        if saved['identity']!=result['identity']: raise SnapshotConflict('Existing simulation identity differs')
        return saved,True
    with tempfile.TemporaryDirectory(dir=parent,prefix='.simulation-') as temp:
        stage=Path(temp)/'complete'; stage.mkdir()
        atomic_json(stage/'request.json',result['request'])
        atomic_json(stage/'result.json',result)
        atomic_json(stage/'summary.json',summary_of(result))
        atomic_json(stage/'component_comparison.json',{'baseline':result['baseline'],
            'scenario':result['scenario'],'component_comparison':result['component_comparison'],
            'reachability_comparison':result['reachability_comparison'],'boundary_uncertainty':result['boundary_uncertainty']})
        for name in LAYER_NAMES: atomic_json(stage/(name+'.geojson'),layers[name])
        request=SimulationRequest.model_validate(result['request'])
        make_simulation_preview(layers,scenario.study_area.geometry(),request,result['exposure_context']['weather'],stage/'network_comparison.png')
        # Validate serialized schemas before atomic generation publication.
        SimulationResult.model_validate_json((stage/'result.json').read_text())
        SimulationSummary.model_validate_json((stage/'summary.json').read_text())
        for name in LAYER_NAMES:
            if json.loads((stage/(name+'.geojson')).read_text())!=layers[name]:
                raise ValueError('Serialized simulation layer changed')
        verify_recorded_sources(service,result['source_records'],require_current=True)
        manifest={'format_version':1,'simulation_id':identifier,'result_category':result['result_category'],
            'files':{name:sha256(stage/name) for name in ARTIFACT_NAMES}}
        atomic_json(stage/'artifacts.json',manifest)
        try: stage.rename(final)
        except OSError:
            if not final.exists(): raise
            existing=read_simulation(service,identifier)
            if existing['identity']!=result['identity']: raise SnapshotConflict('Concurrent simulation identity differs')
            return existing,True
    return read_simulation(service,identifier),False


def create_simulation(settings,request):
    request=SimulationRequest.model_validate(request.model_dump() if isinstance(request,SimulationRequest) else request)
    service,scenario,baseline,mapping,features,identity,context,boundary=verified_inputs(settings,request)
    identifier=simulation_fingerprint(identity)
    if service.resolve_path(ROOT+'/'+identifier).exists():
        saved=read_simulation(service,identifier)
        if saved['identity']!=identity: raise SnapshotConflict('Saved simulation identity differs')
        return saved,True
    analysis,_=run_analysis(baseline,mapping,request,boundary)
    result={'simulation_id':identifier,'request':request.model_dump(mode='json'),
        'result_category':'derived_baseline_analysis' if request.scenario_type=='baseline' else 'simulated',
        'identity':identity,'source_records':identity['source_records'],
        'model_versions':identity['model_versions'],**analysis,'exposure_context':context,
        'evidence_separation':{'observed_weather':'Actual FMI timestamp and measured station values.',
            'published_geography':'Real source road geometries and vegetation statistics; mixed reference years.',
            'calculated_exposure':'Stored uncalibrated relative index; not a failure probability.',
            'hypothetical_disruptions':'Only physical IDs and reasons explicitly supplied in this request.',
            'calculated_consequences':'Before/after connectivity and routing within this bounded network.'},
        'limitations':LIMITATIONS,'interpretation':'defensive_rehearsal_not_observed_historical_damage'}
    layers=build_layers(baseline,features,analysis,identifier)
    validate_layers(layers,result,mapping,features)
    result['output_validation'].update(actual_geometries_preserved=True,geojson_layers_valid=True,
        observed_and_hypothetical_evidence_distinct=True)
    result=SimulationResult.model_validate(result).model_dump(mode='json')
    return persist_snapshot(service,result,layers,scenario)


def snapshot_folder(service,identifier):
    if not re.fullmatch(r'sim_[a-f0-9]{32}',identifier): raise UnknownSimulation('Unknown simulation identifier')
    path=service.resolve_path(ROOT+'/'+identifier)
    if not path.is_dir(): raise UnknownSimulation('Unknown simulation identifier')
    return path


def read_simulation(service,identifier):
    folder=snapshot_folder(service,identifier)
    manifest=json.loads((folder/'artifacts.json').read_text())
    if manifest.get('format_version')!=1 or manifest.get('simulation_id')!=identifier or set(manifest.get('files',{}))!=set(ARTIFACT_NAMES):
        raise ValueError('Invalid simulation artifact manifest')
    for name,checksum in manifest['files'].items():
        path=service.resolve_path(ROOT+'/'+identifier+'/'+name)
        if not path.is_file() or sha256(path)!=checksum: raise ValueError('Simulation artifact checksum mismatch')
    result=SimulationResult.model_validate_json((folder/'result.json').read_text()).model_dump(mode='json')
    if simulation_fingerprint(result['identity'])!=identifier or result['simulation_id']!=identifier or result['identity']['request']!=result['request'] or result['identity']['source_records']!=result['source_records']:
        raise ValueError('Simulation fingerprint or saved request differs')
    if json.loads((folder/'request.json').read_text())!=result['request']:
        raise ValueError('Persisted request does not match the simulation')
    return result


def saved_layers(service,identifier):
    result=read_simulation(service,identifier); folder=snapshot_folder(service,identifier)
    layers={'simulation_id':identifier,'geographic_crs':'EPSG:4326','limitations':result['limitations']}
    for name in LAYER_NAMES: layers[name]=json.loads((folder/(name+'.geojson')).read_text())
    return SimulationLayers.model_validate(layers).model_dump(mode='json')


def replay_route(settings,identifier,route_request):
    service=DatasetService(settings); result=read_simulation(service,identifier)
    if result['identity']['code']!=code_hashes():
        raise SnapshotConflict('Saved simulation uses different engine code; create a new simulation before recalculating routes')
    verify_recorded_sources(service,result['source_records'])
    baseline_record=result['source_records']['baseline_network']; mapping_record=result['source_records']['physical_segment_mapping']
    baseline=load_baseline(service.resolve_path(baseline_record['local_path']))
    mapping=json.loads(service.resolve_path(mapping_record['local_path']).read_text())
    request=SimulationRequest.model_validate(result['request'])
    scenario,_=apply_hypothetical_changes(baseline,mapping,request)
    return compare_routes(baseline,scenario,route_request.origin,route_request.destination)
