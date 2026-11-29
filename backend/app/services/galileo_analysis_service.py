"""Read-only access to fingerprinted offline Galileo geometry generations."""
import hashlib
import json
from pathlib import Path

from backend.app.services.dataset_service import DatasetService

REPORT_ID='galileo_analysis_report'


def code_hashes():
    from backend.app.config import PROJECT_ROOT
    return {name:hashlib.sha256((PROJECT_ROOT/name).read_bytes()).hexdigest() for name in [
        'backend/app/geospatial/galileo_navigation.py','scripts/build_galileo_observations.py']}


def report(settings):
    service=DatasetService(settings);entry=service.get(REPORT_ID)
    if entry is None or not entry.local_path:raise ValueError('Galileo analysis is not registered')
    if service.fingerprint(entry)['sha256_checksum']!=entry.sha256_checksum:raise ValueError('Galileo report checksum mismatch')
    data=json.loads(service.resolve_path(entry.local_path).read_text())
    if data['code_hashes']!=code_hashes():raise ValueError('Galileo analysis source code changed; rebuild offline')
    area=json.loads((settings.project_root/'data/scenarios/hannes_2025.json').read_text())['study_area']
    if data['observer']['longitude']!=area['centre_longitude'] or data['observer']['latitude']!=area['centre_latitude']:
        raise ValueError('Galileo observer configuration changed')
    for name,digest in data['artifact_hashes'].items():
        if hashlib.sha256(service.resolve_path(name).read_bytes()).hexdigest()!=digest:raise ValueError('Galileo artifact checksum mismatch')
    return data


def analysis_status(settings):
    try:
        value=report(settings)
        return {'navigation_data_available':True,'computational_analysis_available':True,
                'modelled_visibility_available':True,'modelled_geometry_available':any(d['summary']['PDOP'] for d in value['analyses'].values()),
                'run_id':value['run_id'],'reasons':[]}
    except (OSError,ValueError,KeyError,TypeError):
        return {'navigation_data_available':False,'computational_analysis_available':False,
                'modelled_visibility_available':False,'modelled_geometry_available':False,
                'run_id':None,'reasons':['Validated local Galileo source/analysis artifacts are unavailable or stale; build offline']}
