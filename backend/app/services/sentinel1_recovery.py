"""One explicitly authorised before-only diagnostic attempt. No retry or after request."""
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
import io
import json
import math
import os
from pathlib import Path
import re
import tarfile
import time

import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds
from rasterio.features import geometry_mask
from shapely.geometry import mapping
import requests

from backend.app.geospatial.raster_io import sha256
from backend.app.geospatial.study_area import load_scenario
from backend.app.services.preprocessing_service import atomic_json
from backend.app.services.sentinel1_acquisition import (APPROVED, MAX_BYTES, PROCESS_URL,
    acquisition_request, verify_catalog, verify_scene_metadata)
from scripts.check_sentinel1_catalog import search_catalog, ProviderError

RECOVERY_DIR='data/raw/copernicus/sentinel1/before_recovery_1'
HEADER_KEYS=('content-type','content-length','retry-after','x-processingunits-spent',
             'x-request-id','x-correlation-id','request-id','correlation-id','traceparent','x-amzn-requestid')


def sanitize(value,secrets=()):
    """Redact known secrets plus bearer/JWT and credential assignments before persistence."""
    if isinstance(value,dict):
        return {str(k):'[REDACTED]' if re.search(r'authorization|token|secret|password|client.?id|credential',str(k),re.I)
                else sanitize(v,secrets) for k,v in value.items()}
    if isinstance(value,list): return [sanitize(v,secrets) for v in value]
    if not isinstance(value,str): return value
    for secret in sorted((s for s in secrets if s),key=len,reverse=True): value=value.replace(secret,'[REDACTED]')
    value=re.sub(r'(?i)Bearer\s+[^\s"\'<>;,]+','Bearer [REDACTED]',value)
    value=re.sub(r'eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+','[REDACTED_JWT]',value)
    value=re.sub(r'(?i)((?:client[_-]?(?:id|secret)|access[_-]?token|refresh[_-]?token|authorization|password)\s*[=:]\s*)[^\s,;<>]+',r'\1[REDACTED]',value)
    return value


def decode_process_response(body,content_type):
    """Return bytes and metadata without writing archive-supplied paths to disk."""
    media=content_type.split(';')[0].strip().lower()
    parts={}
    def add(name,data):
        if name not in {'default.tif','userdata.json'} or name in parts or len(data)>MAX_BYTES:
            raise ValueError('Unexpected, duplicate or oversized response part')
        parts[name]=data
    if media in {'image/tiff','image/geotiff'}:
        return body,None
    if media in {'application/tar','application/x-tar'}:
        with tarfile.open(fileobj=io.BytesIO(body),mode='r:*') as archive:
            for member in archive.getmembers():
                if not member.isfile() or member.size>MAX_BYTES:
                    raise ValueError('Unsafe archive member')
                if member.name not in {'default.tif','userdata.json'}:
                    raise ValueError('Unsafe archive path')
                add(member.name,archive.extractfile(member).read())
    elif media.startswith('multipart/'):
        message=BytesParser(policy=policy.default).parsebytes(
            ('MIME-Version: 1.0\r\nContent-Type: '+content_type+'\r\n\r\n').encode()+body)
        if not message.is_multipart() or message.defects: raise ValueError('Invalid multipart response')
        for part in message.iter_parts():
            if part.is_multipart(): raise ValueError('Nested multipart not supported')
            name=part.get_filename() or (part.get('Content-ID') or '').strip('<>')
            name={'default':'default.tif','userdata':'userdata.json'}.get(name,name)
            expected={'default.tif':{'image/tiff','image/geotiff','application/octet-stream'},
                      'userdata.json':{'application/json'}}
            if name not in expected or part.get_content_type() not in expected[name]:
                raise ValueError('Unexpected multipart name or content type')
            add(name,part.get_payload(decode=True))
    else: raise ValueError('Unsupported Process response Content-Type')
    if set(parts)!={'default.tif','userdata.json'}: raise ValueError('Missing raster or provenance response part')
    metadata=json.loads(parts['userdata.json'])
    if not isinstance(metadata,dict): raise ValueError('Acquisition metadata is not an object')
    return parts['default.tif'],metadata


def validate_raster(body,request,area,expected_crs=3067):
    with MemoryFile(body) as memory:
        with memory.open() as src:
            if src.count!=3 or src.width!=200 or src.height!=200 or src.crs is None or src.crs.to_epsg()!=expected_crs or any(t!='float32' for t in src.dtypes):
                raise ValueError('Raster count, dimensions, CRS or dtype differs from approval')
            bounds=request['input']['bounds']['bbox']
            if not src.transform.almost_equals(from_bounds(*bounds,200,200),precision=1e-7):
                raise ValueError('Raster grid differs from approved bounds')
            data=src.read()
            if not np.isfinite(data[2]).all() or not np.isin(data[2],[0,1]).all(): raise ValueError('Invalid dataMask')
            valid=(data[2]==1)&(src.read_masks()>0).all(axis=0)&np.isfinite(data[:2]).all(axis=0)&(data[:2]>0).all(axis=0)
            aoi=geometry_mask([mapping(area.geometry(f'EPSG:{expected_crs}'))],out_shape=valid.shape,transform=src.transform,invert=True,all_touched=False)
            if not (valid&aoi).any(): raise ValueError('Raster is empty or all invalid within the study area')
            return {'width':src.width,'height':src.height,'count':src.count,'bands':['VV','VH','dataMask'],
                'units':['LINEAR_POWER','LINEAR_POWER','DN'],'dtypes':list(src.dtypes),'crs':src.crs.to_string(),
                'bounds':list(src.bounds),'transform':list(src.transform),'pixel_spacing_m':list(src.res),
                'nodata':src.nodata,'valid_positive_finite_pixels':int(valid.sum()),'invalid_pixels':int((~valid).sum()),
                'study_area_pixels':int(aoi.sum()),'valid_study_area_pixels':int((valid&aoi).sum()),
                'study_area_valid_fraction':float((valid&aoi).sum()/aoi.sum()),
                'measurement_nonfinite_pixels':int((~np.isfinite(data[:2])).any(axis=0).sum()),
                'band_identity_basis':'approved evalscript output ordering; raster structural validation'}


def controlled_process(session,token,request,directory,secrets=(),label='before',max_bytes=MAX_BYTES):
    """At most one POST per exclusive recovery ledger, including after failures/interruption."""
    directory.mkdir(parents=True,exist_ok=True)
    sensitive=(*secrets,token)
    ledger=directory/'attempt.json'
    with ledger.open('x') as handle:
        os.chmod(ledger,0o600)
        json.dump({'attempted_at':datetime.now(timezone.utc).isoformat(),'product_id':APPROVED[label][1],
                   'endpoint':PROCESS_URL,'method':'POST','request':request,'maximum_process_calls':1,
                   'after_scene_authorized':label=='after'},handle,indent=2)
        handle.flush();os.fsync(handle.fileno())
    diagnostic={'http_status':None,'headers':{},'response_bytes_received':0,'response_complete':False,
                'reported_processing_units':None,'error_body':None,'provider_error_code':None,
                'provider_error_message':None,'exception_type':None,'exception_detail':None}
    body=bytearray()
    try:
        with session.post(PROCESS_URL,json=request,headers={'Authorization':f'Bearer {token}',
                'Content-Type':'application/json','Accept':'application/x-tar'},
                timeout=(10,90),allow_redirects=False,stream=True) as response:
            diagnostic['http_status']=response.status_code
            headers={k.lower():v for k,v in response.headers.items()}
            diagnostic['headers']=sanitize({k:headers[k] for k in HEADER_KEYS if k in headers},sensitive)
            pu=headers.get('x-processingunits-spent')
            try:
                number=float(pu)
                if math.isfinite(number): diagnostic['reported_processing_units']=number
            except (TypeError,ValueError): pass
            # Persist status/IDs before reading response content in case streaming fails.
            atomic_json(directory/'diagnostics.json',diagnostic)
            started=time.monotonic()
            for chunk in response.iter_content(65536):
                diagnostic['response_bytes_received']+=len(chunk)
                if diagnostic['response_bytes_received']>max_bytes or time.monotonic()-started>120:
                    raise ValueError('Response transfer/time budget exceeded; no retry')
                body.extend(chunk)
            diagnostic['response_complete']=True
            media=headers.get('content-type','').split(';')[0].lower().strip()
            if response.status_code!=200:
                text=bytes(body[:32768]).decode('utf-8',errors='replace')
                try: error=json.loads(text)
                except ValueError: error=text
                error=sanitize(error,sensitive);diagnostic['error_body']=error
                diagnostic['error_body_truncated']=len(body)>32768
                if isinstance(error,dict):
                    info=error.get('error',error)
                    if isinstance(info,dict):
                        diagnostic['provider_error_code']=info.get('code') or info.get('status')
                        diagnostic['provider_error_message']=info.get('message') or info.get('description')
                    else: diagnostic['provider_error_message']=str(info)
                else: diagnostic['provider_error_message']=str(error)
                raise ProviderError(f'Process HTTP {response.status_code}; see sanitized diagnostics; no retry')
            if not (media in {'image/tiff','image/geotiff','application/tar','application/x-tar'} or media.startswith('multipart/')):
                diagnostic['error_body']=sanitize(bytes(body[:32768]).decode('utf-8',errors='replace'),sensitive)
                raise ValueError('Successful response has unexpected content type')
            if any(secret and secret.encode() in body for secret in sensitive):
                raise ValueError('Response contains a sensitive value; original not persisted')
            with (directory/'response.bin').open('xb') as handle:
                os.chmod(directory/'response.bin',0o600);handle.write(body)
            diagnostic['response_sha256']=sha256(directory/'response.bin')
            return bytes(body),headers.get('content-type',''),diagnostic
    except (requests.RequestException,ValueError,OSError,ProviderError) as exc:
        diagnostic['exception_type']=type(exc).__name__
        diagnostic['exception_detail']=sanitize(str(exc),sensitive)
        raise ProviderError('Controlled attempt stopped; inspect sanitized diagnostics; no retry') from None
    finally:
        atomic_json(directory/'diagnostics.json',sanitize(diagnostic,sensitive))
        os.chmod(directory/'diagnostics.json',0o600)


def recover_before(settings,session,token,secrets=()):
    directory=settings.project_root/RECOVERY_DIR
    if (directory/'attempt.json').exists(): raise ProviderError('Recovery already attempted; no further Process request permitted')
    area=load_scenario(settings.project_root/'data/scenarios/hannes_2025.json').study_area
    request=acquisition_request('before',area)
    interval='/'.join(request['input']['data'][0]['dataFilter']['timeRange'].values())
    items,_=search_catalog(session,token,mapping(area.geometry('EPSG:4326')),interval)
    if len(items)!=1: raise ProviderError('Approved before acquisition is not uniquely selectable; no Process call')
    verify_catalog(items[0],'before',area)
    directory.mkdir(parents=True,exist_ok=True);atomic_json(directory/'catalog.json',items[0])
    body,content_type,diagnostic=controlled_process(session,token,request,directory,secrets)
    try:
        raster,metadata=decode_process_response(body,content_type)
        if metadata is None: raise ValueError('Standalone TIFF has no returned acquisition provenance; not registered')
        verify_scene_metadata(metadata,'before')
        validation=validate_raster(raster,request,area)
        with (directory/'before.tif').open('xb') as handle: handle.write(raster)
        atomic_json(directory/'userdata.json',metadata)
        atomic_json(directory/'validation.json',validation)
        register_before(settings,directory,items[0],request,validation,diagnostic)
    except (ValueError,OSError,KeyError,tarfile.TarError,rasterio.errors.RasterioError) as exc:
        atomic_json(directory/'validation_failure.json',{'error_type':type(exc).__name__,
            'detail':sanitize(str(exc),(*secrets,token)),'registered':False})
        raise ProviderError('Response preserved but raster/provenance validation failed; no retry') from None
    return {'acquired':True,'directory':str(directory.relative_to(settings.project_root)),
            'validation':validation,'http_status':diagnostic['http_status']}


def register_before(settings,directory,catalog,request,validation,diagnostic):
    from backend.app.schemas.dataset import Dataset,ValidationReport
    from backend.app.services.dataset_service import DatasetService
    service=DatasetService(settings);now=datetime.now(timezone.utc)
    response_format=diagnostic['headers'].get('content-type','').split(';')[0]
    names=[('sentinel1_before_radar','before.tif','geotiff'),('sentinel1_before_response','response.bin',response_format),
           ('sentinel1_before_catalog','catalog.json','json'),('sentinel1_before_userdata','userdata.json','json'),
           ('sentinel1_before_validation','validation.json','json'),('sentinel1_before_request','attempt.json','json')]
    for dataset_id,name,fmt in names:
        path=directory/name;relative=str(path.relative_to(settings.project_root))
        if service.get(dataset_id): raise ValueError('Acquisition registry ID already exists; refusing overwrite')
        entry=Dataset(dataset_id=dataset_id,name='Approved Sentinel-1A before-scene '+name,
            provider='Copernicus Data Space Ecosystem / Sentinel Hub',source_url=PROCESS_URL,
            acquisition_method='Single approved authenticated Process POST; no retry',local_path=relative,
            file_format=fmt,data_category='real',status='validated',acquisition_timestamp=now,
            observation_start=APPROVED['before'][0],observation_end='2025-12-17T04:42:23Z',
            crs='EPSG:3067' if fmt=='geotiff' else None,spatial_resolution='10 m processed pixel spacing; not native resolution' if fmt=='geotiff' else None,
            units={'VV':'linear power gamma0 terrain','VH':'linear power gamma0 terrain','dataMask':'unitless'} if fmt=='geotiff' else None,
            license='Copernicus Sentinel Data Legal Notice; https://dataspace.copernicus.eu/terms-and-conditions',
            attribution='Contains modified Copernicus Sentinel data (2025), processed via CDSE Sentinel Hub',
            representation='derived' if fmt=='geotiff' else 'source',
            validation=ValidationReport(valid=True,checked_at=now,kind='sentinel1_recovery',details=validation if fmt=='geotiff' else {'source_product_id':catalog['id']}),
            provenance={'source_product_id':catalog['id'],'processing_request':request,'recovery':True},
            limitations=['Before scene only; no after scene or change analysis. Not damage or closure evidence.'])
        entry=Dataset.model_validate({**entry.model_dump(),**service.fingerprint(entry)})
        service.register(entry)
