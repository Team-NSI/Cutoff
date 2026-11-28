"""Acquire optional real Luke stand-height data with bounded range access."""
from backend.app.services.raster_acquisition import run_acquisition

if __name__ == "__main__":
    run_acquisition("luke_forest")
