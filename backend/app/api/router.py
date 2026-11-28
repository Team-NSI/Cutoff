"""Versioned API route aggregation."""

from fastapi import APIRouter
from backend.app.api.routes import health
from backend.app.api.routes.datasets import router as datasets_router

router = APIRouter()
router.include_router(health.router)

router.include_router(datasets_router)
