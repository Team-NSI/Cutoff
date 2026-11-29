"""Synthetic fixtures stay in isolated tests; optional real local artifacts are read-only."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import io
import zipfile

import numpy as np
import pytest
from fastapi.testclient import TestClient
from scipy.optimize import brentq

from backend.app.config import Settings
from backend.app.main import create_app
from backend.app.geospatial.galileo_navigation import (parse_rinex,archive_navigation,utc_seconds,
    select_records,eligible,satellite_ecef,topocentric,geometry_dop,analyse,MU,OMEGA_E,MAX_AGE)


def fixture_bytes():
    # Explicitly synthetic circular Galileo-style record; never registered or used by the application.
    date=datetime(2025,12,27,20,tzinfo=timezone.utc)
    sec=utc_seconds(date)-18;week=int(sec//604800);tow=sec%604800
    p=[1,0,0,0,0,0,0,5440, tow,0,0,0, .96,0,0,0, 0,517,week,0, 1,0,0,0,0,None,None,None]
    first=f'E01 {date:%Y %m %d %H %M %S}'+''.join(f'{v:19.12E}' for v in [0,0,0])
    rows=['    '+''.join(f'{v:19.12E}' if v is not None else ' '*19 for v in p[i:i+4]) for i in range(0,28,4)]
    header=f'{"3.05":>9}'+11*' '+'N'+19*' '+'E'+19*' '+'RINEX VERSION / TYPE'
    return ('\n'.join([header,' '*60+'END OF HEADER',first,*rows])+'\n').encode()


def record():return parse_rinex(fixture_bytes())[0]


def test_fixed_width_parser_and_utc_week_convention():
    r=record();assert r['satellite_id']=='E01';assert r['orbit'][18]==2398
    assert utc_seconds(datetime(2025,12,27,20,tzinfo=timezone.utc))-r['toc_seconds']==18
    assert len(r['clock'])==3 and len(r['orbit'])==28 and r['orbit'][25] is None
    assert parse_rinex(fixture_bytes().replace(b'E+00',b'D+00'))==[r]


@pytest.mark.parametrize('mutation',[lambda b:b.replace(b'3.05',b'3.04'),lambda b:b[:-100],lambda b:b.replace(b'E01',b'G01')])
def test_malformed_navigation_rejected(mutation):
    with pytest.raises((ValueError,UnicodeError)):parse_rinex(mutation(fixture_bytes()))


def test_unsafe_zip_and_missing_nav_rejected(tmp_path):
    for name in ['../eph.25l','nav\\..\\eph.25l','C:\\eph.25l','observations.25o']:
        path=tmp_path/'source.zip'
        with zipfile.ZipFile(path,'w') as z:z.writestr(name,fixture_bytes())
        with pytest.raises(ValueError):archive_navigation(path)
    with zipfile.ZipFile(path,'w') as z:z.writestr('nav\\eph.25l',fixture_bytes())
    raw,members,_=archive_navigation(path)
    assert raw==fixture_bytes() and members==['nav/eph.25l']


def test_signal_specific_health_selection_and_no_stale_fallback():
    r=record();assert eligible(r)
    for health in [1,2,4,65]:
        bad=deepcopy(r);bad['orbit'][21]=health;assert not eligible(bad)
    fnav=deepcopy(r);fnav['orbit'][17]=258;assert not eligible(fnav)
    newer=deepcopy(r);newer['toc_seconds']+=60;newer['orbit'][21]=1
    assert select_records([r,newer],r['toc_seconds']+61)==[]
    assert len(select_records([r,r],r['toc_seconds']))==1
    conflict=deepcopy(r);conflict['orbit'][0]=2
    assert not select_records([r,conflict],r['toc_seconds'])


def test_validity_and_week_rollover_are_not_silently_repaired():
    r=record();assert not select_records([r],r['toc_seconds']-1)
    assert not select_records([r],r['toe_seconds']+MAX_AGE+1)
    bad=fixture_bytes().replace(f'{2398:19.12E}'.encode(),f'{1374:19.12E}'.encode())
    with pytest.raises(ValueError):parse_rinex(bad)
    with pytest.raises(ValueError):utc_seconds(datetime(2025,12,27))
    with pytest.raises(ValueError):utc_seconds(datetime(2027,1,1,tzinfo=timezone.utc))


def test_circular_orbit_reference_and_independent_kepler_root():
    r=record();p=r['orbit'];t=r['toe_seconds'];a=p[7]**2
    expected=[a*np.cos(-OMEGA_E*p[8]),a*np.sin(-OMEGA_E*p[8]),0]
    assert np.allclose(satellite_ecef(r,t),expected,atol=1e-8)
    # Independently solve Kepler with bracketed scipy, not the production Newton iteration.
    p[5]=.16;p[3]=.8;tk=500
    mean=p[3]+np.sqrt(MU/a**3)*tk;e=brentq(lambda x:x-p[5]*np.sin(x)-mean,-np.pi,np.pi,xtol=1e-14)
    expected_radius=a*(1-p[5]*np.cos(e))
    assert np.isclose(np.linalg.norm(satellite_ecef(r,t+tk)),expected_radius,atol=1e-7)


def test_topocentric_axes_and_dimensionless_dop_reference():
    angles,_=topocentric(np.array([6378137+20200000,0,0]),0,0)
    assert angles['elevation_deg']==90 and angles['geometric_range_m']==20200000
    angles,_=topocentric(np.array([6378137,20200000,0]),0,0)
    assert angles['azimuth_deg']==90 and abs(angles['elevation_deg'])<1e-12
    units=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]])/np.sqrt(3)
    d=geometry_dop(units);assert np.isclose(d['PDOP'],1.5);assert np.isclose(d['GDOP'],np.sqrt(2.5))
    assert np.isclose(d['HDOP'],np.sqrt(1.5)) and np.isclose(d['TDOP'],.5)
    assert geometry_dop([[0,0,1]]*4) is None and geometry_dop(units[:3]) is None


def test_missing_epochs_are_explicit_and_analysis_deterministic():
    start=datetime(2025,12,27,20,tzinfo=timezone.utc)
    observer={'longitude':23.645,'latitude':61.465,'ellipsoidal_height_m':0}
    a=analyse([],start,start+timedelta(minutes=1),observer)
    assert a['summary']['unavailable_epoch_count']==2 and a['summary']['PDOP'] is None
    assert analyse([record()],start,start,observer)==analyse([record()],start,start,observer)


def test_epoch_list_recomputation_uses_strict_numeric_tolerance():
    from scripts.validate_backend_artifacts import close
    # Synthetic nested epoch fixture: platform rounding is accepted, changed
    # satellites, missing epochs and meaningful angular drift are rejected.
    expected={'epochs':[{'satellite_id':'E01','azimuth_deg':123.0}]}
    close({'epochs':[{'satellite_id':'E01','azimuth_deg':123.0+1e-12}]},expected)
    for actual in [{'epochs':[]},{'epochs':[{'satellite_id':'E02','azimuth_deg':123.0}]},
                   {'epochs':[{'satellite_id':'E01','azimuth_deg':123.01}]}]:
        with pytest.raises(AssertionError):close(actual,expected)


def test_missing_galileo_api_is_unavailable_without_download(tmp_path):
    (tmp_path/'data').mkdir();(tmp_path/'data/manifest.json').write_text('{"datasets":[]}')
    client=TestClient(create_app(Settings(_env_file=None,project_root=tmp_path)))
    state=client.get('/api/v1/galileo/status').json()
    assert state['navigation_data_available'] is False and state['osnma_available'] is False
    assert client.get('/api/v1/galileo/summary').status_code==503
    assert client.get('/api/v1/galileo/summary?dataset_id=fictional').status_code==422


def test_real_local_navigation_api_when_artifacts_present():
    from backend.app.services.dataset_service import DatasetService
    settings=Settings(_env_file=None)
    if DatasetService(settings).get('galileo_analysis_report') is None:pytest.skip('Optional local FINPOS artifacts absent')
    client=TestClient(create_app(settings))
    status=client.get('/api/v1/galileo/status').json()
    assert status['navigation_data_available'] and status['modelled_geometry_available']
    assert not status['receiver_position_fix_available'] and not status['independently_validated_orbits']
    for key in ['historical','recent']:
        summary=client.get('/api/v1/galileo/summary',params={'dataset_id':key})
        assert summary.status_code==200
        assert client.get('/api/v1/galileo/visibility',params={'dataset_id':key,'limit':1}).json()['limit']==1
        assert client.get('/api/v1/galileo/geometry',params={'dataset_id':key}).status_code==200
        for name in ['skyplot','visibility','dop']:
            assert client.get(f'/api/v1/galileo/previews/{key}/{name}.png').content.startswith(b'\x89PNG')
