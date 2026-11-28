"""Read-only preprocessing metadata; HTTP never runs the pipeline."""
import json
from fastapi import APIRouter, HTTPException, Request

from backend.app.schemas.preprocessing import load_preprocessing_config
from backend.app.services.dataset_service import DatasetService, RegistryError
from backend.app.services.preprocessing_service import preprocessing_status

router = APIRouter(prefix="/preprocessing", tags=["preprocessing"])


@router.get("/status")
def status(request: Request):
    try:
        return preprocessing_status(request.app.state.settings)
    except (RegistryError, ValueError, OSError, KeyError, TypeError):
        raise HTTPException(503, "Preprocessing metadata is unavailable or invalid") from None


@router.get("/report")
def report(request: Request):
    current = status(request)
    if current["status"] == "not_run":
        raise HTTPException(404, "Preprocessing has not been run")
    try:
        settings = request.app.state.settings
        service = DatasetService(settings)
        config = load_preprocessing_config(settings.preprocessing_config_path)
        result = json.loads(service.resolve_path(config.report_path).read_text())
        result["preprocessing_ready"] = current["preprocessing_ready"]
        result["simulation_ready"] = False
        result["current_status"] = current["status"]
        result["current_status_reasons"] = current["reasons"]
        return result
    except (RegistryError, ValueError, OSError, KeyError, TypeError):
        raise HTTPException(503, "Preprocessing report is unavailable or invalid") from None
