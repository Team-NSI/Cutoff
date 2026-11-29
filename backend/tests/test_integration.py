"""Integration gaps only: composed readiness, real sequential IDs and CORS override."""
import json
from pathlib import Path
import socket
import pytest
from fastapi.testclient import TestClient
from backend.app.config import Settings,PROJECT_ROOT
from backend.app.main import create_app
from backend.app.services.application_status_service import application_status
from backend.app.services.dataset_service import DatasetService
from scripts.verify_backend_integration import run_baseline_workflow


def test_real_full_baseline_api_workflow_and_serialization(monkeypatch):
 settings=Settings(_env_file=None); service=DatasetService(settings)
 manifest=service.manifest.read_bytes()
 def no_external_connection(*args,**kwargs): raise AssertionError('No external connection allowed during baseline API integration')
 monkeypatch.setattr(socket.socket,'connect',no_external_connection)
 monkeypatch.setattr(socket,'create_connection',no_external_connection)
 with TestClient(create_app(settings)) as client:
  result=run_baseline_workflow(client.request)
 assert result['full_cell_population']['conservation_difference']==0
 assert result['capability_status']['baseline_backend_demo_ready']
 assert not result['galileo_status']['backend_cryptographic_verification']
 assert not result['frontend_rendering_verified']
 for example in result['api_examples']:
  text=json.dumps(example,allow_nan=False)
  assert f'"{PROJECT_ROOT}' not in text
  response=example.get('response') or {}
  if response.get('type')=='FeatureCollection':
   for feature in response['features']:
    geometry=feature['geometry']
    if geometry and geometry['type']=='Point':
     lon,lat=geometry['coordinates']; assert -180<=lon<=180 and -90<=lat<=90
 assert service.manifest.read_bytes()==manifest


def test_optional_safehaven_unavailable_does_not_block_core(monkeypatch):
 import backend.app.api.routes.safehaven as safehaven
 monkeypatch.setattr(safehaven,'status_value',lambda settings:{'facility_data_available':False,
  'facility_associations_ready':False,'routing_ready':False,'verified_emergency_destinations_available':False,
  'warning_exercise_preview_ready':True,'actual_ewss_delivery_available':False})
 result=application_status(Settings(_env_file=None))
 assert result.baseline_backend_demo_ready
 assert not result.capabilities['conditional_routing'].demonstration_ready
 assert not result.capabilities['verified_emergency_destinations'].data_available
 assert result.capabilities['warning_exercise_preview'].operational_capability=='exercise_only'
 assert not result.operational_readiness_verified


def test_status_with_missing_data_is_explicit_and_health_stays_alive(tmp_path):
 with TestClient(create_app(Settings(_env_file=None,project_root=tmp_path))) as client:
  assert client.get('/health').status_code==200
  response=client.get('/api/v1/status')
  assert response.status_code==200
  value=response.json()
  assert not value['baseline_backend_demo_ready'] and value['backend_health']=='healthy'
  assert not value['capabilities']['datasets']['data_available']
  assert value['capabilities']['galileo_receiver_evidence']['data_available'] is False
  assert not value['capabilities']['actual_ewss_delivery']['software_implemented']
  assert str(tmp_path) not in response.text


def test_configured_separate_frontend_origin_preflight(settings):
 configured=settings.model_copy(update={'cors_origins':['http://frontend.example.test:5173']})
 with TestClient(create_app(configured)) as client:
  headers={'Origin':'http://frontend.example.test:5173','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'Content-Type'}
  response=client.options('/api/v1/simulations',headers=headers)
  assert response.status_code==200 and response.headers['access-control-allow-origin']==headers['Origin']
  assert 'access-control-allow-credentials' not in response.headers
  denied=client.options('/api/v1/simulations',headers={**headers,'Origin':'https://unapproved.example'})
  assert denied.status_code==400 and 'access-control-allow-origin' not in denied.headers
