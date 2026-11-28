"""Offline verified exposure generations and inexpensive read-only artifact access."""
from datetime import datetime,time,timedelta,timezone
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from zoneinfo import ZoneInfo

from backend.app.config import PROJECT_ROOT
from backend.app.geospatial.raster_io import sha256
from backend.app.geospatial.study_area import load_scenario
from backend.app.schemas.dataset import Dataset,ValidationReport
from backend.app.schemas.exposure import ExposureConfig,LIMITATIONS
from backend.app.services.dataset_service import DatasetService
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.network_service import (verified_context as verified_network_context,
    network_status,verify_artifacts,read_network)

CONFIG_PATH='data/scenarios/hannes_2025_exposure.config.json'
REPORT_PATH='data/results/exposure_model_report.json'
CODE_FILES=('backend/app/schemas/exposure.py','backend/app/simulation/exposure_model.py',
    'backend/app/simulation/exposure_validation.py','backend/app/services/exposure_service.py',
    'backend/app/geospatial/exposure_previews.py')
SPECIFICATIONS=(('road_exposure','road_exposure.gpkg','gpkg','EPSG:3067'),
    ('road_exposure_geojson','road_exposure.geojson','geojson','EPSG:4326'),
    ('exposure_timeseries','exposure_timeseries.csv','csv',None),
    ('exposure_summary','exposure_summary.json','json',None),
    ('exposure_sensitivity','exposure_sensitivity.json','json',None))


def code_hashes():
    return {p:sha256(PROJECT_ROOT/p) for p in CODE_FILES}


def load_config(service):
    return ExposureConfig.model_validate_json(service.resolve_path(CONFIG_PATH).read_text())


def verified_context(settings):
    service,inputs,preprocessing,_,_,_=verified_network_context(settings)
    if not network_status(settings)['network_ready']:
        raise ValueError('Current validated network generation is required')
    config=load_config(service)
    scenario=load_scenario(service.resolve_path('data/scenarios/hannes_2025.json'))
    tz=ZoneInfo(scenario.timezone)
    start=datetime.combine(scenario.event_start,time.min,tz).astimezone(timezone.utc)
    end=datetime.combine(scenario.event_end+timedelta(days=1),time.min,tz).astimezone(timezone.utc)
    if config.scenario_id!=scenario.scenario_id or config.event_start_utc!=start or config.event_end_exclusive_utc!=end:
        raise ValueError('Exposure event period must match the verified historical scenario')
    for key in config.source_dataset_requirements:
        entry=service.get(key)
        if not entry or entry.data_category!='real' or entry.status!='validated' or not entry.validation or not entry.validation.valid or not entry.local_path:
            raise ValueError('Exposure requires validated real input: '+key)
        if service.fingerprint(entry)['sha256_checksum']!=entry.sha256_checksum:
            raise ValueError('Exposure input checksum mismatch: '+key)
        inputs[key]=entry
    network=json.loads(service.resolve_path(inputs['network_model_report'].local_path).read_text())
    verify_artifacts(service,network)
    if network['identity']['preprocessing_run_id']!=preprocessing['run_id']:
        raise ValueError('Network and vegetation preprocessing generations differ')
    for key in ('hannes_observations','hannes_weather_summary','road_features'):
        if inputs[key].provenance.get('run_id')!=preprocessing['run_id']:
            raise ValueError('Weather and road preprocessing generation mismatch')
    for key in ('baseline_network','physical_segment_mapping'):
        if inputs[key].provenance.get('run_id')!=network['run_id']:
            raise ValueError('Network input generation mismatch')
    weather_summary=json.loads(service.resolve_path(inputs['hannes_weather_summary'].local_path).read_text())
    if str(weather_summary['station_id'])!=config.station_id:
        raise ValueError('Configured weather station does not match provenance')
    identity={'algorithm':'phase6-v1','model_version':config.model_version,'code':code_hashes(),
        'configuration':config.model_dump(mode='json'),'configuration_checksum':sha256(service.resolve_path(CONFIG_PATH)),
        'scenario_checksum':sha256(service.resolve_path('data/scenarios/hannes_2025.json')),
        'preprocessing_run_id':preprocessing['run_id'],'network_run_id':network['run_id'],
        'source_checksums':{k:v.sha256_checksum for k,v in inputs.items()}}
    run_id=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
    return service,inputs,preprocessing,network,config,scenario,identity,run_id


def physical_inputs(service,inputs,config):
    import geopandas as gpd
    from backend.app.simulation.network_model import physical_mapping
    from backend.app.services.network_service import load_baseline
    from backend.app.simulation.exposure_validation import validate_segment_inputs
    source=service.resolve_path(inputs['road_features'].local_path)
    physical=gpd.read_file(source,layer='physical_segments')
    buffers=gpd.read_file(source,layer='road_buffers')
    mapping=json.loads(service.resolve_path(inputs['physical_segment_mapping'].local_path).read_text())
    graph=load_baseline(service.resolve_path(inputs['baseline_network'].local_path))
    if physical_mapping(graph)!=mapping or set(physical.physical_segment_id)!=set(mapping):
        raise ValueError('Physical mappings differ from the validated baseline')
    if buffers.duplicated(['physical_segment_id','buffer_metres']).any():
        raise ValueError('Duplicate vegetation buffer statistics')
    frames={}
    base=physical[['physical_segment_id','metric_length_m','length_in_study_m','directed_edge_count','geometry']].copy()
    base['directed_edges_json']=[json.dumps(mapping[p]['edges'],sort_keys=True) for p in base.physical_segment_id]
    base['physical_mapping_ambiguous']=[mapping[p]['ambiguous'] for p in base.physical_segment_id]
    base['geometry_origins_json']=[json.dumps(mapping[p]['geometry_origins']) for p in base.physical_segment_id]
    base['endpoint_derived_geometry']=[any(v!='source_geometry' for v in mapping[p]['geometry_origins']) for p in base.physical_segment_id]
    base['road_source_dataset_id']='osm_roads'
    for width in config.supported_buffer_metres:
        selected=buffers[buffers.buffer_metres==width].drop(columns='geometry')
        if set(selected.physical_segment_id)!=set(mapping): raise ValueError('Incomplete physical buffer coverage')
        frame=base.merge(selected,on='physical_segment_id',validate='one_to_one').sort_values('physical_segment_id').reset_index(drop=True)
        validate_segment_inputs(frame)
        frames[width]=frame
    return frames,mapping


def publish_registry(service,report):
    now=datetime.now(timezone.utc)
    records=report['outputs']+[{'dataset_id':'exposure_model_report','local_path':REPORT_PATH,'file_format':'json','crs':None}]
    registry=service.load()
    ids={r['dataset_id'] for r in records}
    entries=[e for e in registry.datasets if e.dataset_id not in ids]
    for record in records:
        if record.get('sha256_checksum') and sha256(service.resolve_path(record['local_path']))!=record['sha256_checksum']:
            raise ValueError('Exposure output changed before registration')
        entry=Dataset(dataset_id=record['dataset_id'],name=record['dataset_id'].replace('_',' ').capitalize(),
            provider='CutOff Rehearse heuristic using attributed real OSM, Copernicus, FMI and Luke sources',
            description='Derived relative wind–vegetation exposure index; not observed damage or a failure probability.',
            local_path=record['local_path'],file_format=record['file_format'],crs=record.get('crs'),
            data_category='real',representation='derived',status='validated',product_version=report['configuration']['model_version'],
            acquisition_timestamp=now,acquisition_method='Offline deterministic heuristic of verified real measurements',
            observation_start=report['configuration']['event_start_utc'],observation_end=report['temporal_overview']['last_observation_utc'],
            units={'exposure_index':'dimensionless relative index 0–100; not probability','wind_gust_mps':'m/s','height':'m','tree_mean':'%','metric_length_m':'m'},
            license='Combined source terms apply; see provenance source metadata',attribution='; '.join(report['source_attribution']),
            limitations=report['limitations'],validation=ValidationReport(valid=True,checked_at=now,kind='relative_exposure',details=report['output_validation']),
            provenance={'run_id':report['run_id'],'identity':report['identity'],'configuration':report['configuration'],
                'source_dataset_ids':list(report['identity']['source_checksums']),
                'source_metadata':report['source_metadata'],'interpretation':'Derived uncalibrated heuristic, not an observed hazard or closure'})
        entries.append(entry.model_copy(update=service.fingerprint(entry)))
    registry.datasets=entries
    service.save(registry)


def run_exposure_model(settings):
    import pandas as pd
    from backend.app.simulation.exposure_model import (event_observations,peak_observation,evaluate_segments,
        summarize_exposure,sensitivity_analysis)
    from backend.app.simulation.exposure_validation import validate_outputs
    from backend.app.geospatial.exposure_previews import make_exposure_previews
    service,inputs,pre,network,config,scenario,identity,run_id=verified_context(settings)
    parent=service.resolve_path('data/processed/exposure/'+config.scenario_id)
    final=parent/run_id
    preview_final=service.resolve_path('data/results/previews/exposure/'+run_id)
    if final.exists():
        report=json.loads((final/'run_report.json').read_text())
        if report['identity']!=identity: raise ValueError('Existing exposure generation identity differs')
        verify_artifacts(service,report)
        canonical=service.resolve_path(REPORT_PATH)
        if not canonical.exists() or json.loads(canonical.read_text())!=report or not exposure_status(settings)['exposure_ready']:
            atomic_json(canonical,report); publish_registry(service,report)
        return report,True
    frames,mapping=physical_inputs(service,inputs,config)
    weather=pd.read_csv(service.resolve_path(inputs['hannes_observations'].local_path),dtype={'station_id':str})
    observations=event_observations(weather,config)
    peak=peak_observation(observations)
    scored,reference=evaluate_segments(frames[config.road_buffer_metres],peak,config)
    peak_summary=summarize_exposure(scored,peak)
    columns=['physical_segment_id','timestamp_utc','station_id','wind_gust_mps','ordinary_wind_speed_mps',
        'ordinary_wind_direction_deg','gust_direction_deg','wind_factor','tree_cover_factor','wind_reference_mps',
        'exposure_index','exposure_available','unavailable_reason','relative_exposure_class','model_version']
    snapshots=[]; summaries=[]
    for observation in observations:
        frame,_=evaluate_segments(frames[config.road_buffer_metres],observation,config,reference)
        snapshot=frame[columns].copy(); snapshot['tree_cover_mean_percent']=frame.tree_mean
        snapshots.append(snapshot)
        summaries.append(summarize_exposure(frame,observation))
    series=pd.concat(snapshots,ignore_index=True)
    sensitivity=sensitivity_analysis(frames,peak,config,reference,scored)
    parent.mkdir(parents=True,exist_ok=True); preview_final.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent,prefix='.exposure-') as temp:
        stage=Path(temp)/'complete'; stage.mkdir()
        scored.to_file(stage/'road_exposure.gpkg',layer='physical_exposure',driver='GPKG',index=False)
        geographic=json.loads(scored.to_crs(4326).to_json(drop_id=True,na='null'))
        for feature in geographic['features']:
            properties=feature['properties']
            properties['directed_edges']=json.loads(properties.pop('directed_edges_json'))
            properties['geometry_origins']=json.loads(properties.pop('geometry_origins_json'))
        atomic_json(stage/'road_exposure.geojson',geographic)
        series.to_csv(stage/'exposure_timeseries.csv',index=False,float_format='%.17g',na_rep='')
        summary={'run_id':run_id,'configuration':config.model_dump(mode='json'),'classification_reference':reference,
            'peak_summary':peak_summary,'temporal_summaries':summaries,'limitations':LIMITATIONS,'simulation_ready':False}
        atomic_json(stage/'exposure_summary.json',summary)
        atomic_json(stage/'exposure_sensitivity.json',{'run_id':run_id,'comparisons':sensitivity,
            'classification_reference':reference,'limitations':LIMITATIONS,'simulation_ready':False})
        validation=validate_outputs(stage,scored,series,reference,mapping,observations)
        make_exposure_previews(scored,summaries,sensitivity,reference,scenario.study_area.geometry(),config,stage/'previews')
        outputs=[{'dataset_id':key,'local_path':(final/name).relative_to(service.root).as_posix(),
            'file_format':fmt,'crs':crs,'sha256_checksum':sha256(stage/name),'file_size_bytes':(stage/name).stat().st_size}
            for key,name,fmt,crs in SPECIFICATIONS]
        previews=[{'local_path':(preview_final/p.name).relative_to(service.root).as_posix(),'sha256_checksum':sha256(p),
            'file_size_bytes':p.stat().st_size,
            'file_mtime_ns':(preview_final/p.name).stat().st_mtime_ns if (preview_final/p.name).is_file() else p.stat().st_mtime_ns}
            for p in sorted((stage/'previews').glob('*.png'))]
        report={'run_id':run_id,'processed_at':datetime.now(timezone.utc).isoformat(),'exposure_ready':True,'simulation_ready':False,
            'identity':identity,'configuration':config.model_dump(mode='json'),
            'formula':'100 * min(max(observed_gust_mps / wind_reference_mps, 0), 1) * (mean_valid_tree_cover_percent / 100); invalid negatives are rejected',
            'classification_reference':reference,'peak_summary':peak_summary,'sensitivity':sensitivity,
            'temporal_overview':{'observation_timestamps':len(observations),'physical_segment_timestamp_rows':len(series),
                'first_observation_utc':observations[0]['timestamp_utc'],'last_observation_utc':observations[-1]['timestamp_utc'],
                'missing_gust_timestamps':sum(o['wind_gust_mps'] is None for o in observations),
                'all_peak_gust_timestamps':[o['timestamp_utc'] for o in observations if o['wind_gust_mps']==peak['wind_gust_mps']],
                'minimum_temporal_mean':min((s['mean_exposure_index'] for s in summaries if s['mean_exposure_index'] is not None),default=None),
                'maximum_temporal_mean':max((s['mean_exposure_index'] for s in summaries if s['mean_exposure_index'] is not None),default=None)},
            'source_attribution':pre['source_attribution'],'source_metadata':pre['source_metadata'],
            'contextual_weather':{'station_id':config.station_id,'distance_to_study_centre_m':pre['weather']['distance_to_study_centre_m'],
                'gust_direction_known':False,'spatial_variation_modelled':False,'historical_forecast':False},
            'output_validation':validation,'outputs':outputs,'previews':previews,'limitations':LIMITATIONS}
        atomic_json(stage/'run_report.json',report)
        if verified_context(settings)[6]!=identity: raise ValueError('Inputs changed during exposure build')
        if preview_final.exists():
            for record in previews:
                if sha256(service.resolve_path(record['local_path']))!=record['sha256_checksum']:
                    raise ValueError('Existing preview generation differs')
            shutil.rmtree(stage/'previews')
        else: (stage/'previews').rename(preview_final)
        stage.rename(final)
    verify_artifacts(service,report)
    atomic_json(service.resolve_path(REPORT_PATH),report)
    publish_registry(service,report)
    return report,False


def exposure_status(settings):
    service=DatasetService(settings); path=service.resolve_path(REPORT_PATH)
    if not path.exists(): return {'status':'not_run','exposure_ready':False,'simulation_ready':False,'reasons':[]}
    report=json.loads(path.read_text()); identity=report['identity']; reasons=[]
    if not network_status(settings)['network_ready']: reasons.append('Baseline network is not current')
    if identity['code']!=code_hashes() or identity['configuration']!=load_config(service).model_dump(mode='json') or identity['configuration_checksum']!=sha256(service.resolve_path(CONFIG_PATH)):
        reasons.append('Exposure code or configuration changed')
    if identity['scenario_checksum']!=sha256(service.resolve_path('data/scenarios/hannes_2025.json')):
        reasons.append('Scenario changed')
    for key,checksum in identity['source_checksums'].items():
        entry=service.get(key)
        if not entry or entry.sha256_checksum!=checksum or service.public_entry(entry)['status']!='validated':
            reasons.append('Exposure input changed or unavailable: '+key)
    for output in report['outputs']+[{'dataset_id':'exposure_model_report','local_path':REPORT_PATH}]:
        entry=service.get(output['dataset_id'])
        if not entry or entry.local_path!=output['local_path'] or entry.provenance.get('run_id')!=report['run_id'] or service.public_entry(entry)['status']!='validated' or (output.get('sha256_checksum') and entry.sha256_checksum!=output['sha256_checksum']):
            reasons.append('Exposure output changed or unavailable: '+output['dataset_id'])
    for preview in report['previews']:
        path=service.resolve_path(preview['local_path'])
        if not path.is_file() or path.stat().st_size!=preview['file_size_bytes'] or path.stat().st_mtime_ns!=preview['file_mtime_ns']:
            reasons.append('Exposure preview changed or unavailable')
    return {'status':'stale' if reasons else 'validated','exposure_ready':not reasons,'simulation_ready':False,'run_id':report['run_id'],'reasons':reasons}


@lru_cache(maxsize=12)
def _cached_json(path,checksum,size,mtime):
    path=Path(path)
    if sha256(path)!=checksum: raise ValueError('Exposure read checksum mismatch')
    return json.loads(path.read_text())


@lru_cache(maxsize=2)
def _cached_series(path,checksum,size,mtime):
    from backend.app.simulation.exposure_validation import read_exposure_series
    if sha256(Path(path))!=checksum: raise ValueError('Exposure time-series checksum mismatch')
    return read_exposure_series(path)


def read_artifact(settings,dataset_id):
    service=DatasetService(settings)
    if not exposure_status(settings)['exposure_ready']: raise ValueError('Validated exposure outputs unavailable')
    entry=service.get(dataset_id)
    path=service.resolve_path(entry.local_path); stat=path.stat()
    reader=_cached_series if dataset_id=='exposure_timeseries' else _cached_json
    return reader(str(path),entry.sha256_checksum,stat.st_size,stat.st_mtime_ns)


def select_timestamp(summary,timestamp=None):
    if timestamp is None: return summary['peak_summary']['weather']['timestamp_utc']
    import pandas as pd
    try:
        time=pd.Timestamp(timestamp)
        if time.tzinfo is None: raise ValueError('Timestamp requires an explicit timezone offset')
        canonical=time.tz_convert('UTC').isoformat().replace('+00:00','Z')
    except (TypeError,ValueError,OverflowError):
        raise ValueError('Use an ISO-8601 observation timestamp with timezone offset') from None
    if canonical not in {s['weather']['timestamp_utc'] for s in summary['temporal_summaries']}:
        raise LookupError('Timestamp is not an acquired observation in the configured event period')
    return canonical
