"""Response fixtures stay isolated; no external calls or invented application observations."""
import io
import json
import tarfile
from unittest.mock import Mock
from email.message import EmailMessage

import numpy as np
import pytest
import requests
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds

from backend.app.services.sentinel1_recovery import (decode_process_response, sanitize,
    controlled_process,validate_raster)
from backend.app.services.sentinel1_acquisition import acquisition_request
from backend.app.geospatial.study_area import load_scenario
from scripts.check_sentinel1_catalog import ProviderError


def archive(parts):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w') as tar:
        for name,data in parts:
            member=tarfile.TarInfo(name);member.size=len(data);tar.addfile(member,io.BytesIO(data))
    return out.getvalue()


def response(status,headers,body):
    value=Mock(status_code=status,headers=headers)
    value.__enter__=Mock(return_value=value);value.__exit__=Mock(return_value=False)
    value.iter_content.return_value=iter([body]);return value


@pytest.mark.parametrize('kind',['application/tar','application/x-tar','multipart/mixed','image/tiff'])
def test_response_dispatch(kind):
    raster=b'isolated-placeholder-bytes';metadata={'orbits':[]}
    if kind in ['application/tar','application/x-tar']:
        body=archive([('default.tif',raster),('userdata.json',json.dumps(metadata).encode())]);content_type=kind
    elif kind.startswith('multipart'):
        message=EmailMessage();message.make_mixed()
        for name,mtype,subtype,data in [('default.tif','image','tiff',raster),('userdata.json','application','json',json.dumps(metadata).encode())]:
            part=EmailMessage();part.set_content(data,maintype=mtype,subtype=subtype)
            part.add_header('Content-Disposition','attachment',filename=name);message.attach(part)
        encoded=message.as_bytes();content_type=str(message['Content-Type']);body=encoded.split(b'\n\n',1)[1]
    else: body=raster;content_type=kind
    actual,returned=decode_process_response(body,content_type)
    assert actual==raster and returned==(None if kind=='image/tiff' else metadata)


@pytest.mark.parametrize('parts',[[('../default.tif',b'x')],[('default.tif',b'x'),('default.tif',b'y')],[('default.tif',b'x')]])
def test_archive_rejects_unsafe_duplicate_or_missing_members(parts):
    with pytest.raises(ValueError):decode_process_response(archive(parts),'application/tar')


def test_error_diagnostics_retained_and_redacted_before_raising(tmp_path):
    token='isolated-sensitive-token';secret='isolated-sensitive-secret'
    body=json.dumps({'error':{'code':'BAD_REQUEST','message':f'bad Bearer {token}; client_secret={secret}',
        'access_token':token}}).encode()
    session=Mock();session.post.return_value=response(400,{'Content-Type':'application/json','Content-Length':str(len(body)),
        'X-Request-Id':'isolated-id','Retry-After':'20','X-ProcessingUnits-Spent':'0.1','Authorization':token},body)
    with pytest.raises(ProviderError):controlled_process(session,token,{},tmp_path,[secret])
    diagnostic=json.loads((tmp_path/'diagnostics.json').read_text())
    assert diagnostic['http_status']==400 and diagnostic['response_bytes_received']==len(body)
    assert diagnostic['provider_error_code']=='BAD_REQUEST'
    assert diagnostic['headers']['x-request-id']=='isolated-id'
    assert diagnostic['headers']['retry-after']=='20' and diagnostic['reported_processing_units']==0.1
    assert 'authorization' not in diagnostic['headers']
    for path in tmp_path.iterdir():
        assert token not in path.read_text() and secret not in path.read_text()
    with pytest.raises(FileExistsError):controlled_process(session,token,{},tmp_path,[secret])
    assert session.post.call_count==1


def test_connection_exception_diagnostic_and_no_retry(tmp_path):
    session=Mock();session.post.side_effect=requests.Timeout('connection timeout Bearer sensitive-test-token')
    with pytest.raises(ProviderError):controlled_process(session,'sensitive-test-token',{},tmp_path)
    diagnostic=json.loads((tmp_path/'diagnostics.json').read_text())
    assert diagnostic['http_status'] is None and diagnostic['exception_type']=='Timeout'
    assert 'sensitive-test-token' not in (tmp_path/'diagnostics.json').read_text()
    assert session.post.call_count==1


def raster_bytes(valid=True,shift=False):
    area=load_scenario().study_area;request=acquisition_request('before',area)
    bounds=request['input']['bounds']['bbox'];transform=from_bounds(*bounds,200,200)
    if shift:transform=transform.translation(1,0) @ transform
    data=np.ones((3,200,200),dtype='float32')
    if not valid:data[2]=0
    with MemoryFile() as memory:
        with memory.open(driver='GTiff',height=200,width=200,count=3,dtype='float32',crs=3067,transform=transform) as src:src.write(data)
        return memory.read(),request,area


def test_raster_validation_checks_actual_grid_and_validity():
    body,request,area=raster_bytes()
    result=validate_raster(body,request,area)
    assert result['valid_positive_finite_pixels']==40000 and result['study_area_valid_fraction']==1
    body,request,area=raster_bytes(valid=False)
    with pytest.raises(ValueError,match='empty'):validate_raster(body,request,area)
    body,request,area=raster_bytes(shift=True)
    with pytest.raises(ValueError,match='grid'):validate_raster(body,request,area)
