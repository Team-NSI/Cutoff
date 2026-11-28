"""Acquire a verified regional GHS-POP population-count product."""
from backend.app.services.raster_acquisition import run_acquisition

if __name__ == "__main__":
    run_acquisition("ghsl_population")
