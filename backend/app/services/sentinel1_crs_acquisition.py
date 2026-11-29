"""Two newly approved requests in supported UTM34; second gated on validated first."""
from datetime import datetime,timezone
import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path

from pyproj import Transformer
from shapely import segmentize,transform
from shapely.geometry import box,mapping

from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.raster_io import sha256
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.sentinel1_acquisition import APPROVED,acquisition_request,verify_catalog,verify_scene_metadata
from backend.app.services.sentinel1_recovery import controlled_process,decode_process_response,validate_raster
from scripts.check_sentinel1_catalog import search_catalog,ProviderError

ROOT='data/raw/copernicus/sentinel1/utm34_pair_v1'


def corrected_request(label,area):
    request=acquisition_request(label,area)
    original=request['input']['bounds']['bbox']
    converter=Transformer.from_crs(3067,32634,always_xy=True)
    bounds=converter.transform_bounds(*original,densify_pts=100)
    polygon=transform(segmentize(box(*original),20),converter.transform,interleaved=False)
    # Envelope contains rotated original square. Geometry clips it, preventing wider data coverage.
    request['input']['bounds']={'bbox':list(bounds),'geometry':mapping(polygon),
        'properties':{'crs':'http://www.opengis.net/def/crs/EPSG/0/32634'}}
    if not box(*bounds).buffer(.001).covers(polygon) or not polygon.contains(transform(area.geometry(),converter.transform,interleaved=False)):
        raise ValueError('Transformed retrieval bounds do not cover the approved area')
    return json.loads(json.dumps(request))


def cached_request_matches(actual,expected):
    """Only tolerate sub-micrometre platform rounding in projected coordinates.

    PROJ's Linux/macOS output can differ by a few nanometres. Preserve exact
    comparison of every other request field; never change stored request bytes.
    """
    def coordinates_match(a,b):
        if isinstance(a,list) and isinstance(b,list):
            return len(a)==len(b) and all(coordinates_match(x,y) for x,y in zip(a,b))
        if type(a) not in (float,int) or type(b) not in (float,int):return False
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=0,abs_tol=1e-7)
    try:
        normalized=deepcopy(actual)
        bounds=normalized['input']['bounds'];target=expected['input']['bounds']
        if not coordinates_match(bounds['bbox'],target['bbox']):return False
        if not coordinates_match(bounds['geometry']['coordinates'],target['geometry']['coordinates']):return False
        bounds['bbox']=target['bbox']
        bounds['geometry']['coordinates']=target['geometry']['coordinates']
        return normalized==expected
    except (KeyError,TypeError):return False


def verify_cached(root,label,area):
    metadata=json.loads((root/label/'metadata.json').read_text())
    if not cached_request_matches(metadata['request'],corrected_request(label,area)):raise ValueError('Cached processing request differs')
    verify_catalog(metadata['catalog'],label,area);verify_scene_metadata(metadata['response_metadata'],label)
    for name,digest in metadata['checksums'].items():
        if sha256(root/label/name)!=digest:raise ValueError('Cached source checksum mismatch')
    validation=validate_raster((root/label/'scene.tif').read_bytes(),metadata['request'],area,expected_crs=32634)
    return metadata,validation


def acquire_utm_pair(settings,session,token=None,secrets=()):
    root=settings.project_root/ROOT
    area=load_scenario(settings.project_root/'data/scenarios/hannes_2025.json').study_area
    total=0
    for label in ['before','after']:
        directory=root/label
        if (directory/'metadata.json').exists():
            verify_cached(root,label,area)
            register_scene(settings,root,label)
            total+=(directory/'response.bin').stat().st_size
            continue
        if (directory/'attempt.json').exists():raise ProviderError('Prior UTM scene attempt failed or incomplete; no retry allowed')
        if token is None:raise ProviderError('Missing validated pair; authenticated acquisition required')
        request=corrected_request(label,area)
        interval='/'.join(request['input']['data'][0]['dataFilter']['timeRange'].values())
        items,_=search_catalog(session,token,mapping(area.geometry('EPSG:4326')),interval)
        if len(items)!=1:raise ProviderError('Exact approved scene cannot be selected uniquely; no Process call')
        verify_catalog(items[0],label,area)
        directory.mkdir(parents=True,exist_ok=True);atomic_json(directory/'catalog.json',items[0])
        body,content_type,diagnostic=controlled_process(session,token,request,directory,secrets,label=label,max_bytes=4*1024*1024-total)
        total+=len(body)
        if total>4*1024*1024:raise ProviderError('Pair transfer limit exceeded; no further requests')
        try:
            raster,metadata=decode_process_response(body,content_type)
            if metadata is None:raise ValueError('Returned scene provenance missing')
            verify_scene_metadata(metadata,label)
            validation=validate_raster(raster,request,area,expected_crs=32634)
            with (directory/'scene.tif').open('xb') as handle:handle.write(raster)
            atomic_json(directory/'userdata.json',metadata);atomic_json(directory/'validation.json',validation)
            atomic_json(directory/'metadata.json',{'catalog':items[0],'request':request,'response_metadata':metadata,
                'retrieved_at':datetime.now(timezone.utc).isoformat(),'reported_processing_units':diagnostic['reported_processing_units'],
                'validation':validation,'units':['LINEAR_POWER','LINEAR_POWER','DN'],'bands':['VV','VH','dataMask'],
                'checksums':{name:sha256(directory/name) for name in ['scene.tif','response.bin','catalog.json','userdata.json','validation.json','attempt.json']}})
        except (ValueError,OSError,KeyError) as exc:
            atomic_json(directory/'validation_failure.json',{'error':type(exc).__name__,'registered':False})
            raise ProviderError('Returned raster/provenance validation failed; no second request or retry') from None
        register_scene(settings,root,label)
        # This loop advances to after only after all before validation and persistence succeed.
    return root


def register_scene(settings,root,label):
    from backend.app.services.dataset_service import DatasetService
    from backend.app.schemas.dataset import Dataset,ValidationReport
    service=DatasetService(settings);metadata=json.loads((root/label/'metadata.json').read_text())
    registry=service.load();existing={e.dataset_id:e for e in registry.datasets}
    for suffix,name,fmt in [('radar','scene.tif','geotiff'),('metadata','metadata.json','json'),('response','response.bin','application/x-tar')]:
        dataset_id=f'sentinel1_{label}_{suffix}';path=root/label/name;digest=sha256(path)
        if dataset_id in existing:
            if existing[dataset_id].sha256_checksum!=digest:raise ValueError('Refusing to replace registered acquisition')
            continue
        now=datetime.now(timezone.utc)
        entry=Dataset(dataset_id=dataset_id,name=f'Sentinel-1A {label} UTM34 processed subset {suffix}',provider='Copernicus Data Space Ecosystem / Sentinel Hub',
            source_url='https://sh.dataspace.copernicus.eu/process/v1',acquisition_method='Explicit approved Process request, no retry',
            local_path=str(path.relative_to(settings.project_root)),file_format=fmt,data_category='real',status='validated',
            acquisition_timestamp=metadata['retrieved_at'],observation_start=APPROVED[label][0],
            crs='EPSG:32634' if suffix=='radar' else None,spatial_resolution='~10.88 m output spacing; nominal IW resolution 20 by 22 m' if suffix=='radar' else None,
            units={'VV':'gamma0 terrain linear power','VH':'gamma0 terrain linear power','dataMask':'unitless'} if suffix=='radar' else None,
            license='Copernicus Sentinel Data Legal Notice; https://dataspace.copernicus.eu/terms-and-conditions',
            attribution='Contains modified Copernicus Sentinel data (2025), processed by CDSE Sentinel Hub',representation='derived' if suffix=='radar' else 'source',
            validation=ValidationReport(valid=True,checked_at=now,kind='sentinel1_acquisition',details=metadata['validation']),
            provenance={'source_product_id':APPROVED[label][1],'request_sha256':hashlib.sha256(json.dumps(metadata['request'],sort_keys=True).encode()).hexdigest(),'sidecar':str((root/label/'metadata.json').relative_to(settings.project_root))},
            limitations=['Exploratory observation, not damage or road-closure evidence.'])
        entry=Dataset.model_validate({**entry.model_dump(),**service.fingerprint(entry)});registry.datasets.append(entry)
    if registry.model_dump()!=service.load().model_dump():service.save(registry)
