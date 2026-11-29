"""Versioned API route aggregation."""

from fastapi import APIRouter
from backend.app.api.routes import health
from backend.app.api.routes.datasets import router as datasets_router
from backend.app.api.routes.preprocessing import router as preprocessing_router

router = APIRouter()
router.include_router(health.router)

router.include_router(datasets_router)
router.include_router(preprocessing_router)

from backend.app.api.routes.network import router as network_router
router.include_router(network_router)

from backend.app.api.routes.exposure import router as exposure_router
router.include_router(exposure_router)

from backend.app.api.routes.simulations import router as simulations_router
router.include_router(simulations_router)

from backend.app.api.routes.impact import router as impact_router
router.include_router(impact_router)

from backend.app.api.routes.preparedness import router as preparedness_router
router.include_router(preparedness_router)

from backend.app.api.routes.safehaven import router as safehaven_router
router.include_router(safehaven_router)

from backend.app.api.routes.application_status import router as application_status_router
router.include_router(application_status_router)

from backend.app.api.routes.satellite import router as satellite_router
router.include_router(satellite_router)

from backend.app.api.routes.galileo import router as galileo_router
router.include_router(galileo_router)
