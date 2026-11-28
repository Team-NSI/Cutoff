"""Read-only local dataset metadata; never downloads provider data."""

from fastapi import APIRouter, Depends, HTTPException, Request
from backend.app.services.dataset_service import DatasetService, RegistryError

router = APIRouter(prefix="/datasets", tags=["datasets"])


def dataset_service(request: Request) -> DatasetService:
    try:
        return DatasetService(request.app.state.settings)
    except RegistryError:
        raise HTTPException(503, "Dataset registry is unavailable") from None


@router.get("")
def list_datasets(service: DatasetService = Depends(dataset_service)):
    try:
        return service.availability()
    except (RegistryError, OSError):
        raise HTTPException(503, "Dataset registry is unavailable or invalid") from None


@router.get("/status")
def dataset_status(service: DatasetService = Depends(dataset_service)):
    return list_datasets(service)


@router.get("/{dataset_id}")
def get_dataset(dataset_id: str, service: DatasetService = Depends(dataset_service)):
    try:
        entry = service.get(dataset_id)
        if entry is None:
            raise HTTPException(404, "Unknown dataset ID")
        return service.public_entry(entry)
    except (RegistryError, OSError):
        raise HTTPException(503, "Dataset registry is unavailable or invalid") from None
