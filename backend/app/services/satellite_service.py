"""Offline satellite analysis publication and read-only verified artifacts."""
from datetime import datetime,timezone
import hashlib,json,shutil,tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import mapping
from shapely import transform as spatial_transform
from pyproj import Transformer

from backend.app.config import PROJECT_ROOT
from backend.app.geospatial.raster_io import sha256
from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.sentinel1_change import (LIMITATIONS,reproject_scene,differences,statistics,
    write_raster,corridor_observation)
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.dataset_service import DatasetService
from backend.app.services.sentinel1_crs_acquisition import ROOT,verify_cached
from backend.app.services.sentinel1_acquisition import APPROVED

REPORT_ID='sentinel1_analysis_report'
CODE_FILES=('backend/app/geospatial/sentinel1_change.py','backend/app/geospatial/sentinel1_previews.py','backend/app/services/satellite_service.py')


def code_hashes():return {name:sha256(PROJECT_ROOT/name) for name in CODE_FILES}


def acquisitions(settings):
    area=load_scenario(settings.project_root/'data/scenarios/hannes_2025.json').study_area
    root=settings.project_root/ROOT;items=[]
    for label in ['before','after']:
        meta,validation=verify_cached(root,label,area)
        request=meta['request'];catalog=meta['catalog']
        items.append({'role':label,'product_id':catalog['id'],'timestamp_utc':catalog['properties']['datetime'],
            'platform':catalog['properties']['platform'],'mode':catalog['properties']['sar:instrument_mode'],
            'relative_orbit':catalog['properties']['sat:relative_orbit'],'orbit_direction':catalog['properties']['sat:orbit_state'],
            'polarizations':catalog['properties']['sar:polarizations'],'processing':request['input']['data'][0]['processing'],
            'grid':validation,'raster_size_bytes':(root/label/'scene.tif').stat().st_size,
            'raster_sha256':meta['checksums']['scene.tif'],'response_size_bytes':(root/label/'response.bin').stat().st_size,
            'reported_processing_units':meta['reported_processing_units'],'source_resolution_note':'IW nominal range/azimuth resolution 20/22 m; output spacing differs.'})
    return items


def verified_report(settings):
    service=DatasetService(settings);entry=service.get(REPORT_ID)
    if not entry:raise ValueError('Satellite analysis has not been published offline')
    if service.fingerprint(entry)['sha256_checksum']!=entry.sha256_checksum:raise ValueError('Satellite report integrity failed')
    report=json.loads(service.resolve_path(entry.local_path).read_text())
    if report['identity']['code']!=code_hashes():raise ValueError('Satellite analysis code changed; rebuild locally')
    if sha256(settings.project_root/'data/scenarios/hannes_2025.json')!=report['identity']['scenario_sha256'] or sha256(settings.project_root/'data/scenarios/hannes_2025_exposure.config.json')!=report['identity']['exposure_config_sha256']:
        raise ValueError('Satellite configuration changed; rebuild offline')
    for name,digest in report['identity']['sources'].items():
        source=service.get(name)
        if not source or source.sha256_checksum!=digest or service.fingerprint(source)['sha256_checksum']!=digest:
            raise ValueError('Satellite input integrity failed')
    for name,digest in report['artifacts'].items():
        if sha256(service.resolve_path(name))!=digest:raise ValueError('Satellite artifact integrity failed')
    return report


def satellite_status(settings):
    state={'software_implemented':True,'acquisitions_available':False,'analysis_ready':False,
        'operational_capability':'analysis_only','exploratory_only':True,'reasons':[],'run_id':None,'limitations':LIMITATIONS}
    try:acquisitions(settings);state['acquisitions_available']=True
    except (OSError,ValueError,KeyError,TypeError):state['reasons'].append('Validated local satellite pair is missing or invalid')
    try:
        if not state['acquisitions_available']:raise ValueError('Source pair unavailable')
        report=verified_report(settings);state.update(analysis_ready=True,run_id=report['run_id'])
    except (OSError,ValueError,KeyError,TypeError):state['reasons'].append('Current local satellite analysis is unavailable or invalid; rebuild offline')
    return state


def publish_registry(settings,report):
    from backend.app.schemas.dataset import Dataset,ValidationReport
    service=DatasetService(settings);registry=service.load();existing={d.dataset_id:d for d in registry.datasets}
    files={REPORT_ID:report['report_path']}
    for name in report['artifacts']:
        stem=Path(name).stem
        files['sentinel1_'+stem]=name
    for dataset_id,relative in files.items():
        path=service.resolve_path(relative);digest=sha256(path)
        if dataset_id in existing and existing[dataset_id].sha256_checksum==digest and existing[dataset_id].local_path==relative:continue
        now=datetime.now(timezone.utc)
        entry=Dataset(dataset_id=dataset_id,name='Sentinel-1 exploratory '+Path(relative).name,
            provider='CutOff Rehearse derived from Copernicus Sentinel data',local_path=relative,
            file_format=path.suffix.lstrip('.'),data_category='real',status='validated',representation='derived',
            license='Copernicus Sentinel Data Legal Notice',attribution='Contains modified Copernicus Sentinel data (2025)',
            crs='EPSG:4326' if path.suffix=='.geojson' else 'EPSG:3067' if path.suffix=='.tif' else None,
            validation=ValidationReport(valid=True,checked_at=now,kind='sentinel1_exploratory_analysis',details={'run_id':report['run_id']}),
            provenance={'run_id':report['run_id'],'source_checksums':report['identity']['sources'],'acquisition_ids':report['acquisition_ids']},limitations=LIMITATIONS)
        entry=Dataset.model_validate({**entry.model_dump(),**service.fingerprint(entry)})
        registry.datasets=[d for d in registry.datasets if d.dataset_id!=dataset_id];registry.datasets.append(entry)
    if registry.model_dump()!=service.load().model_dump():service.save(registry)


def build_satellite(settings):
    from backend.app.geospatial.sentinel1_previews import make_previews
    service=DatasetService(settings);area=load_scenario(settings.project_root/'data/scenarios/hannes_2025.json').study_area
    scenes=acquisitions(settings)
    source_ids=['sentinel1_'+label+'_'+kind for label in ['before','after'] for kind in ['radar','metadata','response']]+['road_features','physical_segment_mapping','road_exposure']
    inputs={}
    for name in source_ids:
        e=service.get(name)
        if not e or e.status!='validated' or service.fingerprint(e)['sha256_checksum']!=e.sha256_checksum:raise ValueError('Validated analysis input unavailable')
        inputs[name]=e
    config_path=settings.project_root/'data/scenarios/hannes_2025_exposure.config.json'
    config=json.loads(config_path.read_text());width=config['road_buffer_metres']
    identity={'algorithm':'sentinel1-radar-exploratory-v1','code':code_hashes(),
        'sources':{k:v.sha256_checksum for k,v in inputs.items()},'configuration':{'buffer_metres':width,
        'target_crs':'EPSG:3067','target_dimensions':[200,200],'target_bounds':list(area.geometry().bounds),
        'linear_resampling':'bilinear_with_invalid_source_as_NaN','mask_resampling':'nearest','pixel_selection':'centre',
        'target_nodata':-9999,'joint_positive_finite_VV_VH_overlap':True,'source_units':'LINEAR_POWER'},
        'scenario_sha256':sha256(settings.project_root/'data/scenarios/hannes_2025.json'),'exposure_config_sha256':sha256(config_path)}
    run_id=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
    parent=service.resolve_path('data/processed/sentinel1');final=parent/run_id
    previews=service.resolve_path('data/results/sentinel1/'+run_id)
    previews.parent.mkdir(parents=True,exist_ok=True)
    if final.exists():
        report=json.loads((final/'summary.json').read_text())
        if report['identity']!=identity:raise ValueError('Generation identity mismatch')
        for path,digest in report['artifacts'].items():
            if sha256(service.resolve_path(path))!=digest:raise ValueError('Existing generation was modified')
        publish_registry(settings,report)
        return report,True
    parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.stage-',dir=parent));preview_stage=Path(tempfile.mkdtemp(prefix='.preview-',dir=parent))
    try:
        root=settings.project_root/ROOT
        before,bvalid,target,aoi=reproject_scene(root/'before/scene.tif',area)
        after,avalid,other_target,other_aoi=reproject_scene(root/'after/scene.tif',area)
        if target!=other_target or not np.array_equal(aoi,other_aoi):raise ValueError('Target grids do not align')
        bdb,adb,delta,overlap=differences(before,after,bvalid,avalid)
        if not overlap.any():raise ValueError('No valid positive common radar coverage')
        for label,data,mask in [('before',before,bvalid),('after',after,avalid)]:
            write_raster(stage/f'{label}_aligned.tif',np.concatenate([data,mask[None,:,:].astype('float32')]),target,['VV_LINEAR_POWER','VH_LINEAR_POWER','validity_mask'])
        write_raster(stage/'change.tif',np.concatenate([delta,np.abs(delta)]),target,['VV_delta_db','VH_delta_db','VV_absolute_delta_db','VH_absolute_delta_db'])
        write_raster(stage/'overlap.tif',overlap.astype('float32'),target,['joint_valid_overlap'])
        roads=gpd.read_file(service.resolve_path(inputs['road_features'].local_path),layer='physical_segments')
        if roads.crs.to_epsg()!=3067 or not roads.physical_segment_id.is_unique:raise ValueError('Invalid physical road references')
        physical=json.loads(service.resolve_path(inputs['physical_segment_mapping'].local_path).read_text())
        if set(physical)!=set(roads.physical_segment_id):raise ValueError('Physical road identities differ')
        exposure=gpd.read_file(service.resolve_path(inputs['road_exposure'].local_path),layer='physical_exposure').set_index('physical_segment_id')
        to_geo=Transformer.from_crs(3067,4326,always_xy=True).transform;features=[]
        for road in roads.sort_values('physical_segment_id').itertuples():
            properties=corridor_observation(road.geometry,width,delta,overlap,target,aoi)
            score=exposure.loc[road.physical_segment_id]
            properties.update(physical_segment_id=road.physical_segment_id,source_acquisition_ids=[s['product_id'] for s in scenes],
                exposure_index=float(score.exposure_index) if np.isfinite(score.exposure_index) else None,
                relative_exposure_class=str(score.relative_exposure_class),exposure_timestamp_utc=str(score.timestamp_utc),
                exposure_unchanged=True,interpretation='Exploratory adjacent radar change; not observed road damage or closure',limitations=LIMITATIONS)
            features.append({'type':'Feature','geometry':mapping(spatial_transform(road.geometry,to_geo,interleaved=False)),'properties':properties})
        layer={'type':'FeatureCollection','features':features,'total':len(features),'coordinate_convention':'EPSG:4326 longitude,latitude','limitations':LIMITATIONS}
        atomic_json(stage/'road_observations.geojson',layer)
        preview_names,display=make_previews(preview_stage,bdb,adb,delta,overlap)
        report={'run_id':run_id,'scenario_id':'hannes_2025','label':'Sentinel-1 Observed Radar Change','exploratory_only':True,
            'identity':identity,'acquisition_ids':[s['product_id'] for s in scenes],'acquisitions':scenes,
            'target_grid':{'crs':'EPSG:3067','bounds':list(area.geometry().bounds),'transform':list(target),'width':200,'height':200,'pixel_spacing_m':[10,10],
                'bounds_wgs84':list(area.geometry('EPSG:4326').bounds),'nodata':-9999,'resampling':'linear power bilinear excluding invalid source; validity nearest; circular AOI pixel centres'},
            'coverage':{'total_grid_pixels':40000,'study_area_pixels':int(aoi.sum()),'before_valid_pixels':int(bvalid.sum()),'after_valid_pixels':int(avalid.sum()),
                'valid_overlap_pixels':int(overlap.sum()),'invalid_or_outside_overlap_pixels':int((~overlap).sum()),'valid_fraction_of_study_area':float(overlap.sum()/aoi.sum())},
            'statistics':{pol:{'before_db':statistics(bdb[index][overlap]),'after_db':statistics(adb[index][overlap]),'signed_delta_db':statistics(delta[index][overlap]),'absolute_delta_db':statistics(np.abs(delta[index][overlap]))} for index,pol in enumerate(['VV','VH'])},
            'roads':{'total':len(features),'with_valid_radar':sum(f['properties']['data_available'] for f in features),'without_valid_radar':sum(not f['properties']['data_available'] for f in features),'buffer_metres':width,'not_ranked_for_disruption':True},
            'previews':[{'name':name,'url':settings.api_prefix+'/satellite/previews/'+name,'type':'engineering_PNG_not_georeferenced_map_tile'} for name in preview_names],
            'display_ranges':display,'limitations':LIMITATIONS,
            'report_path':str((final/'summary.json').relative_to(settings.project_root)),'artifacts':{}}
        for path in stage.iterdir():report['artifacts'][str((final/path.name).relative_to(settings.project_root))]=sha256(path)
        for path in preview_stage.iterdir():report['artifacts'][str((previews/path.name).relative_to(settings.project_root))]=sha256(path)
        atomic_json(stage/'summary.json',report)
        if previews.exists():raise ValueError('Preview generation already exists; refusing overwrite')
        preview_stage.replace(previews);stage.replace(final)
        publish_registry(settings,report)
        return report,False
    finally:
        if stage.exists():shutil.rmtree(stage)
        if preview_stage.exists():shutil.rmtree(preview_stage)
