"""Integration capability summary; no single operational success flag."""
from fastapi import APIRouter,Request
from backend.app.schemas.application_status import ApplicationStatus
from backend.app.services.application_status_service import application_status
router=APIRouter(tags=['application integration'])

@router.get('/status',response_model=ApplicationStatus,summary='Separate software, data, demo and unavailable operational capabilities')
def status(request:Request): return application_status(request.app.state.settings)
