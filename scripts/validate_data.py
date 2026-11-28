"""Read-only file validation with registry updates, never raw-data rewrites."""
import argparse

from backend.app.config import get_settings
from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.validation import validate_file
from backend.app.services.dataset_service import DatasetService


def validate_registered(service, dataset):
    kinds = {"graphml": "graph", "geojson": "vector", "gpkg": "vector",
             "shp": "vector", "geotiff": "raster", "tif": "raster", "tiff": "raster", "csv": "weather"}
    kind = kinds.get((dataset.file_format or "").lower(), "source")
    scenario = load_scenario(service.root / "data/scenarios/hannes_2025.json")
    product = required = None
    if kind == "raster" and dataset.provenance.get("raster_product"):
        from backend.app.geospatial.raster_io import RasterProduct
        from shapely.geometry import box
        product = RasterProduct.model_validate(dataset.provenance["raster_product"])
        extent = dataset.provenance["acquisition_extent"]
        if extent["crs"] != scenario.study_area.metric_crs:
            raise ValueError("Acquisition extent CRS does not match the study area's metric CRS")
        required = box(*extent["bounding_box"])
    report = validate_file(service.resolve_path(dataset.local_path), kind,
                           scenario.study_area, scenario, product, required)
    return service.record_validation(dataset.dataset_id, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-id")
    args = parser.parse_args()
    service = DatasetService(get_settings())
    entries = service.load().datasets
    if args.dataset_id:
        entry = service.get(args.dataset_id)
        if entry is None:
            parser.error("Unknown dataset ID")
        entries = [entry]
    failed = False
    for entry in entries:
        if not entry.local_path:
            print(f"{entry.dataset_id}: {entry.status} (no local file)")
            continue
        # Raw XML/JSON are preserved evidence, not independently validated analysis inputs.
        if entry.representation == "source" or (entry.file_format or "").lower() in {"xml", "json"}:
            print(f"{entry.dataset_id}: retained source evidence, not an analysis-ready dataset")
            continue
        updated = validate_registered(service, entry)
        failed |= updated.status != "validated"
        print(f"{entry.dataset_id}: {updated.status}; {updated.validation_errors}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
