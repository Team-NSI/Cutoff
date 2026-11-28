"""Shared acquisition CLI workflow for verified real raster products."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import textwrap
import zipfile

import rasterio

from backend.app.config import get_settings
from backend.app.geospatial.raster_io import (
    RangeCache, RasterProduct, acquisition_extent, extract_window, sha256, value_mask,
)
from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.validation import validate_file
from backend.app.schemas.dataset import Dataset
from backend.app.services.acquisition import copy_preserving, download_binary
from backend.app.services.dataset_service import DatasetService


STORAGE = {"tree_cover_density": "copernicus", "ghsl_population": "ghsl", "luke_forest": "luke"}


def preview(path, output, product, area, roads, root):
    # All plotting/font caches stay in the project unless explicitly configured.
    os.environ.setdefault("MPLCONFIGDIR", str(root / ".cache/matplotlib"))
    os.environ.setdefault("XDG_CACHE_HOME", str(root / ".cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from rasterio.plot import plotting_extent
    import numpy as np
    with rasterio.open(path) as src:
        values = src.read(1, masked=True)
        masked = np.ma.array(values.data, mask=value_mask(values, product))
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.set_facecolor("#dddddd")
        cmap = {"tree_cover_density": "Greens", "ghsl_population": "magma", "luke_forest": "YlGn"}[product.dataset_id]
        image = ax.imshow(masked, extent=plotting_extent(src), origin="upper", cmap=cmap,
                          interpolation="nearest", vmin=product.minimum,
                          vmax=product.maximum)
        xlim, ylim = ax.get_xlim(), ax.get_ylim()
        roads.to_crs(src.crs).plot(ax=ax, color="#31b5e5", linewidth=0.7, label="OSM roads (2026 snapshot)")
        import geopandas as gpd
        gpd.GeoSeries([area.geometry(str(src.crs))], crs=src.crs).boundary.plot(
            ax=ax, color="#dc2d6a", linewidth=1.5, linestyle="--", label="1 km study boundary")
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_xlabel(f"Easting ({src.crs})")
        ax.set_ylabel("Northing (m)")
        ax.set_title(f"{product.dataset_id.replace('_', ' ').title()} — reference year {product.reference_year}\nActual native raster values; gray = excluded / missing", fontsize=11)
        fig.colorbar(image, ax=ax, label=product.units, shrink=0.7)
        ax.legend(loc="upper right", fontsize=7)
        fig.text(0.08, 0.025, textwrap.fill(product.attribution, 100), fontsize=7)
        fig.subplots_adjust(bottom=0.16, top=0.9, left=0.14, right=0.95)
        output.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output, dpi=160)
        plt.close(fig)


def acquire(product, service, *, local_import=None, margin=500):
    root = service.root
    area = load_scenario(root / "data/scenarios/hannes_2025.json").study_area
    os.environ.setdefault("MPLCONFIGDIR", str(root / ".cache/matplotlib"))
    os.environ.setdefault("XDG_CACHE_HOME", str(root / ".cache"))
    import osmnx as ox
    road_entry = service.get("osm_roads")
    if road_entry is None or service.public_entry(road_entry)["status"] != "validated":
        raise ValueError("Verified local road geometry is required to compute the acquisition extent")
    roads = ox.graph_to_gdfs(ox.load_graphml(service.resolve_path(road_entry.local_path)), nodes=False)
    required, extent = acquisition_extent(area, roads, margin)
    (root / "data/scenarios/hannes_2025_raster_extent.config.json").write_text(json.dumps(extent, indent=2) + "\n")
    folder = STORAGE[product.dataset_id]
    raw = root / "data/raw" / folder / product.dataset_id
    output = root / "data/processed" / folder / f"hannes_2025_{product.dataset_id}_{product.reference_year}.tif"
    raw.mkdir(parents=True, exist_ok=True)
    source_provenance = {"raster_product": product.model_dump(), "acquisition_extent": extent}
    if local_import:
        source = raw / "imports" / local_import.name
        copy_preserving(local_import, source)
        with rasterio.open(source) as src:
            extraction = extract_window(src, output, required, area.metric_crs)
        evidence = source
        source_provenance["local_import_identity"] = "Operator selects the documented product; CRS/resolution checks do not establish its reference year independently"
    elif product.source_url.endswith(".zip"):
        source = raw / Path(product.source_url).name
        # Reuse any already acquired exact regional archive from Phase 4A inspection.
        inspected = root / "data/raw/ghsl/population_2020" / source.name
        if inspected.exists() and not source.exists():
            copy_preserving(inspected, source)
        download_binary(product.source_url, source)
        with zipfile.ZipFile(source) as archive:
            names = archive.namelist()
            member = Path(source.stem).with_suffix(".tif").name
            if member not in names or archive.testzip() is not None:
                raise ValueError("Regional provider archive is corrupt or lacks the exact advertised TIFF")
            source_provenance["archive_member"] = member
        with rasterio.open(f"zip://{source.resolve()}!{member}") as src:
            extraction = extract_window(src, output, required, area.metric_crs)
        evidence = source
    else:
        # Reuse the first verified TCD range cache without another provider request.
        inspected_cache = root / "data/raw/copernicus/tree_cover_2018/ranges"
        cache_path = inspected_cache if product.dataset_id == "tree_cover_density" and inspected_cache.exists() else raw / "ranges"
        cache = RangeCache(product.source_url, cache_path)
        with cache.open() as src:
            extraction = extract_window(src, output, required, area.metric_crs)
        evidence = cache.index_path
        source_provenance["range_cache"] = evidence.relative_to(root).as_posix()
        source_provenance["source_object_bytes"] = cache.index["size"]
        source_provenance["preserved_range_bytes"] = sum(b["end"] - b["start"] + 1 for b in cache.index["blocks"].values())
        source_provenance["range_cache_limitation"] = "Original provider byte ranges and headers are preserved, not a full original raster download"
    (raw / "product_metadata.json").write_text(product.model_dump_json(indent=2) + "\n")
    now = datetime.now(timezone.utc)
    source_entry = Dataset(dataset_id=product.dataset_id + "_source", name=product.name + " — retained source evidence",
        provider=product.provider, source_url=product.source_url, product_version=product.version,
        reference_year=product.reference_year, data_category="real", status="downloaded",
        local_path=evidence.relative_to(root).as_posix(), file_format=evidence.suffix.lstrip("."),
        representation="source", acquisition_timestamp=now,
        acquisition_method="Preserved local import, regional provider archive or byte-range response cache index",
        license=product.license, attribution=product.attribution,
        provenance={"raster_product": product.model_dump()},
        limitations=["Source evidence is retained; this entry is not an analysis-ready raster.",
                     "Timestamp records local acquisition/verification; individual network retrieval times are retained in cache metadata when available."])
    source_entry = source_entry.model_copy(update=service.fingerprint(source_entry))
    service.register(source_entry)
    entry = Dataset(dataset_id=product.dataset_id, name=product.name, provider=product.provider,
        description=product.quantity, source_url=product.source_url, product_version=product.version,
        reference_year=product.reference_year, data_category="real", status="downloaded",
        local_path=output.relative_to(root).as_posix(), file_format="geotiff", representation="derived",
        acquisition_timestamp=now, acquisition_method="CRS-aware native-grid window from verified real source; no resampling",
        spatial_coverage="Study area plus actual road geometry bounds and documented 500 m acquisition margin",
        spatial_resolution=f"{product.resolution:g} m (native source grid)", units={"band_1": product.units},
        license=product.license, attribution=product.attribution, required=product.dataset_id != "luke_forest",
        limitations=product.limitations, provenance={**source_provenance, **extraction,
            "source_dataset_id": source_entry.dataset_id, "scale_to_metres": 0.1 if product.dataset_id == "luke_forest" else None})
    service.register(entry)
    report = validate_file(output, "raster", area, product=product, required_geometry=required)
    entry = service.record_validation(entry.dataset_id, report)
    if not report.valid:
        raise ValueError("Acquired raster failed validation: " + "; ".join(report.errors))
    png = root / "data/results/previews" / f"{product.dataset_id}.png"
    preview(output, png, product, area, roads, root)
    result = {"dataset": entry.model_dump(mode="json"), "preview": png.relative_to(root).as_posix(),
              "preview_sha256": sha256(png)}
    result_path = root / "data/results" / f"{product.dataset_id}_validation.json"
    result_path.write_text(json.dumps(result, indent=2) + "\n")
    return result


def run_acquisition(dataset_id):
    parser = argparse.ArgumentParser(description="Acquire a verified real product; never creates synthetic application data")
    parser.add_argument("--import-raster", type=Path)
    parser.add_argument("--product-metadata", type=Path, help="Verified RasterProduct JSON for a deliberately selected alternative")
    args = parser.parse_args()
    service = DatasetService(get_settings())
    catalog = json.loads((service.root / "docs/raster_products.json").read_text())
    product = RasterProduct.model_validate_json(args.product_metadata.read_text()) if args.product_metadata else RasterProduct.model_validate(catalog[dataset_id])
    if product.dataset_id != dataset_id:
        parser.error("Product metadata ID does not match this acquisition command")
    try:
        result = acquire(product, service, local_import=args.import_raster)
    except Exception as exc:
        existing = service.get(dataset_id)
        if existing and service.public_entry(existing)["status"] != "validated":
            service.update(dataset_id, status="unavailable", validation_errors=[f"Bounded raster acquisition failed ({type(exc).__name__}); see manual fallback"])
        raise SystemExit(f"Acquisition stopped ({type(exc).__name__}): {exc}") from exc
    print(json.dumps(result, indent=2))
