"""Acquire the verified pre-storm Copernicus Tree Cover Density product."""
from backend.app.services.raster_acquisition import run_acquisition

if __name__ == "__main__":
    run_acquisition("tree_cover_density")
