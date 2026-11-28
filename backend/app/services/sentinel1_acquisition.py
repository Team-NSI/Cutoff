"""Offline-only, two explicitly approved Sentinel-1 Process requests; no retries."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tarfile
import time

import requests
from shapely.geometry import shape

from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.raster_io import sha256
from backend.app.services.preprocessing_service import atomic_json
from scripts.check_sentinel1_catalog import search_catalog, ProviderError

PROCESS_URL = 'https://sh.dataspace.copernicus.eu/process/v1'
APPROVED = {
 'before': ('2025-12-17T04:41:58Z', 'S1A_IW_GRDH_1SDV_20251217T044158_20251217T044223_062350_07CF10_7874_COG.SAFE'),
 'after': ('2025-12-29T04:41:56Z', 'S1A_IW_GRDH_1SDV_20251229T044156_20251229T044221_062525_07D5DB_0D84_COG.SAFE')}
MAX_BYTES = 4 * 1024 * 1024
EVALSCRIPT = '''//VERSION=3
function setup() {
 return {input:[{bands:["VV","VH","dataMask"],units:["LINEAR_POWER","LINEAR_POWER","DN"]}],
 output:{id:"default",bands:3,sampleType:"FLOAT32"},mosaicking:"ORBIT"};
}
function evaluatePixel(samples) {
 if(samples.length===0) return [0,0,0];
 if(samples.length!==1) throw new Error("Expected one acquisition orbit");
 return [samples[0].VV,samples[0].VH,samples[0].dataMask];
}
function updateOutputMetadata(scenes,inputMetadata,outputMetadata) {
 outputMetadata.userData={orbits:scenes.orbits};
}
'''


def acquisition_request(label, study_area):
    stamp, product = APPROVED[label]
    if (study_area.centre_longitude,study_area.centre_latitude,study_area.radius_metres,study_area.metric_crs)!=(23.645,61.465,1000.0,'EPSG:3067'):
        raise ValueError('Study area differs from explicit pair approval')
    until=(datetime.fromisoformat(stamp.replace('Z','+00:00'))+timedelta(seconds=1)).isoformat().replace('+00:00','Z')
    return {'input':{'bounds':{'bbox':list(study_area.geometry().bounds),
               'properties':{'crs':'http://www.opengis.net/def/crs/EPSG/0/3067'}},
            'data':[{'type':'sentinel-1-grd','dataFilter':{'timeRange':{'from':stamp,'to':until},
                 'acquisitionMode':'IW','polarization':'DV','resolution':'HIGH','orbitDirection':'DESCENDING'},
             'processing':{'backCoeff':'GAMMA0_TERRAIN','orthorectify':True,'demInstance':'COPERNICUS_30',
                 'radiometricTerrainOversampling':2,'speckleFilter':{'type':'NONE'},'upsampling':'NEAREST'}}]},
            'output':{'width':200,'height':200,'responses':[{'identifier':'default','format':{'type':'image/tiff'}},
                 {'identifier':'userdata','format':{'type':'application/json'}}]},'evalscript':EVALSCRIPT}


def verify_catalog(feature, label, study_area):
    stamp, product=APPROVED[label]; p=feature['properties']
    if feature['id']!=product or p['datetime']!=stamp or p['platform']!='sentinel-1a' or p['sar:instrument_mode']!='IW' or p['sat:orbit_state']!='descending' or p['sat:relative_orbit']!=153 or set(p['sar:polarizations'])!={'VV','VH'} or p['sar:product_type']!='GRD':
        raise ValueError('Catalog metadata differs from approved acquisition')
    if not shape(feature['geometry']).covers(study_area.geometry('EPSG:4326')):
        raise ValueError('Selected product does not cover the approved study area')


def verify_scene_metadata(metadata, label):
    ids=[]
    def walk(value):
        if isinstance(value,dict):
            if 'sentinel1ProductId' in value: ids.append(value['sentinel1ProductId'])
            for child in value.values(): walk(child)
        elif isinstance(value,list):
            for child in value: walk(child)
    walk(metadata)
    # Exact source-product identifier required; no name inference or date-only acceptance.
    if not ids or set(ids)!={APPROVED[label][1]}:
        raise ValueError('Returned scene identity is absent, mixed or not the approved product')
    return sorted(set(ids))


def unpack_response(path, label):
    with tarfile.open(path,mode='r:*') as archive:
        members={m.name:m for m in archive.getmembers()}
        if set(members)!={'default.tif','userdata.json'} or any(not m.isfile() or m.size>MAX_BYTES for m in members.values()):
            raise ValueError('Unexpected or oversized Process response members')
        raster=archive.extractfile(members['default.tif']).read()
        metadata=json.load(archive.extractfile(members['userdata.json']))
    verify_scene_metadata(metadata,label)
    return raster,metadata


def acquire_pair(settings, token, session):
    from shapely.geometry import mapping
    service_root=settings.project_root
    area=load_scenario(service_root/'data/scenarios/hannes_2025.json').study_area
    root=service_root/'data/raw/copernicus/sentinel1/approved_descending_153_20251217_20251229'
    root.mkdir(parents=True,exist_ok=True)
    for label in APPROVED:
        if (root/f'{label}.attempt.json').exists() and not (root/f'{label}.metadata.json').exists():
            raise ProviderError('Prior Process attempt has no validated acquisition; automatic retry forbidden')
    # No paid request is issued until both catalogue items are independently reconfirmed.
    catalogs={}
    for label in APPROVED:
        request=acquisition_request(label,area)
        cache=root/f'{label}.metadata.json'
        if cache.exists():
            old=json.loads(cache.read_text());verify_catalog(old['catalog'],label,area)
            if old['request']!=request or sha256(root/f'{label}.tif')!=old['raster_sha256']:
                raise ValueError('Cached acquisition differs; refusing overwrite or another paid request')
            verify_scene_metadata(old['response_metadata'],label)
            continue
        interval='/'.join(request['input']['data'][0]['dataFilter']['timeRange'].values())
        features,_=search_catalog(session,token,mapping(area.geometry('EPSG:4326')),interval)
        if len(features)!=1: raise ValueError('Exact acquisition cannot be selected uniquely')
        verify_catalog(features[0],label,area);catalogs[label]=features[0]
        atomic_json(root/f'{label}.catalog.json',features[0])
    total=sum(p.stat().st_size for p in root.glob('*.response.tar'))
    for label in APPROVED:
        if (root/f'{label}.metadata.json').exists(): continue
        request=acquisition_request(label,area)
        attempt=root/f'{label}.attempt.json'
        # Exclusive durable attempt record prevents accidental charged retries after interruption.
        with attempt.open('x') as handle:
            json.dump({'attempted_at':datetime.now(timezone.utc).isoformat(),'product_id':APPROVED[label][1],
                       'request':request,'retry_authorized':False},handle,indent=2)
        response_path=root/f'{label}.response.tar'
        try:
            with session.post(PROCESS_URL,json=request,headers={'Authorization':f'Bearer {token}',
                    'Accept':'application/x-tar'},timeout=(10,90),allow_redirects=False,stream=True) as response:
                atomic_json(root/f'{label}.outcome.json',{'http_status':response.status_code,'reported_processing_units':response.headers.get('x-processingunits-spent'),'response_body_recorded':False})
                if response.status_code!=200: raise ProviderError(f'Process returned HTTP {response.status_code}; body suppressed; no retry')
                temporary=response_path.with_suffix('.part');start=time.monotonic()
                with temporary.open('xb') as handle:
                    for chunk in response.iter_content(65536):
                        total+=len(chunk)
                        if total>MAX_BYTES or time.monotonic()-start>120:
                            raise ProviderError('Approved transfer/time budget exceeded; no retry')
                        handle.write(chunk)
                temporary.replace(response_path)
                pu=response.headers.get('x-processingunits-spent')
                safe_headers={k:response.headers[k] for k in ['Content-Type','Content-Length','x-processingunits-spent'] if k in response.headers}
        except requests.RequestException:
            atomic_json(root/f'{label}.outcome.json',{'error':'connection_failed','retry_authorized':False})
            raise ProviderError('Process connection failed; request may have been charged; no retry') from None
        raster,metadata=unpack_response(response_path,label)
        destination=root/f'{label}.tif'
        with destination.open('xb') as handle: handle.write(raster)
        atomic_json(root/f'{label}.metadata.json',{'catalog':catalogs[label],'request':request,
            'response_metadata':metadata,'source_product_ids':verify_scene_metadata(metadata,label),
            'retrieved_at':datetime.now(timezone.utc).isoformat(),'response_headers':safe_headers,
            'reported_processing_units':float(pu) if pu is not None else None,
            'raster_sha256':sha256(destination),'raster_size_bytes':len(raster),
            'response_sha256':sha256(response_path),'response_size_bytes':response_path.stat().st_size,
            'bands':['VV','VH','dataMask'],'units':['LINEAR_POWER','LINEAR_POWER','DN'],
            'interpretation':'Processed subset of genuine Sentinel-1 GRD, not original full GRD product'})
    return root
