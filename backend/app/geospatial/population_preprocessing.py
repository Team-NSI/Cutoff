"""Preserve original cell identities and counts; project geometry, never counts."""
import math

import geopandas as gpd
import numpy as np
from pyproj import Transformer
import rasterio
from shapely import transform
from shapely.geometry import Point, box

from backend.app.geospatial.raster_io import value_mask
from backend.app.geospatial.road_preprocessing import stable_id


def preprocess_population(path, product, area, source_window, native_raster_id, compare_area_weighting=True):
    rows = []
    with rasterio.open(path) as src:
        if product.units != "people/cell" or not src.crs or src.count != 1:
            raise ValueError("Population must be documented people per native raster cell")
        if src.width * src.height > 2_000_000:
            raise ValueError("Population preprocessing requires a geographically limited acquired subset")
        values = src.read(1, masked=True)
        invalid = value_mask(values, product)
        study = area.geometry(str(src.crs)).segmentize(10)
        project = Transformer.from_crs(src.crs, area.metric_crs, always_xy=True).transform
        to_geo = Transformer.from_crs(src.crs, 4326, always_xy=True).transform
        col_offset, row_offset = int(source_window[0]), int(source_window[1])
        for row in range(src.height):
            for col in range(src.width):
                x1, y2 = src.transform @ (col, row)
                x2, y1 = src.transform @ (col+1, row+1)
                native = box(x1, y1, x2, y2)
                overlap = native.intersection(study).area
                fraction = min(1.0, max(0.0, overlap / native.area))
                intersects = overlap > 1e-9
                valid = not invalid[row, col]
                count = float(values.data[row, col]) if valid else None
                x, y = native.centroid.coords[0]
                mx, my = project(x, y)
                lon, lat = to_geo(x, y)
                cell_id = stable_id("cell", [product.dataset_id, product.version, product.reference_year,
                                            native_raster_id, row+row_offset, col+col_offset])
                rows.append({"cell_id": cell_id, "source_row": row+row_offset, "source_col": col+col_offset,
                    "subset_row": row, "subset_col": col, "population_estimate": count,
                    "native_minx": x1, "native_miny": y1, "native_maxx": x2, "native_maxy": y2,
                    "native_centre_x": x, "native_centre_y": y, "centre_easting": mx, "centre_northing": my,
                    "centre_longitude": lon, "centre_latitude": lat, "native_crs": str(src.crs),
                    "study_intersects": intersects, "study_intersection_fraction": fraction,
                    "centre_in_study": study.covers(Point(x, y)), "included": intersects and valid,
                    "inclusion_status": "missing_value" if not valid else "included_full_cell" if intersects else "outside_study",
                    "validity_status": "missing_or_excluded" if not valid else "valid_zero" if count == 0 else "valid",
                    "area_weighted_estimate": count * fraction if valid and compare_area_weighting else None,
                    "source_dataset_id": product.dataset_id, "reference_year": product.reference_year,
                    "geometry": transform(native.segmentize(product.resolution/4), project, interleaved=False)})
    frame = gpd.GeoDataFrame(rows, crs=area.metric_crs).sort_values(["source_row", "source_col"]).reset_index(drop=True)
    if not frame.cell_id.is_unique or frame[["source_row", "source_col"]].duplicated().any():
        raise ValueError("Population cell identity was duplicated")
    source_sum = math.fsum(values.data[~invalid].astype(float).tolist())
    output_sum = math.fsum(frame.population_estimate.dropna().tolist())
    if not math.isclose(source_sum, output_sum, abs_tol=1e-10, rel_tol=1e-12):
        raise ValueError("Native population count conservation failed")
    full = math.fsum(frame.loc[frame.included, "population_estimate"].tolist())
    weighted = math.fsum(frame.area_weighted_estimate.dropna().tolist()) if compare_area_weighting else None
    report = {"context_cell_count": len(frame), "valid_context_cells": int((~invalid).sum()),
        "missing_context_cells": int(invalid.sum()), "included_full_cells": int(frame.included.sum()),
        "boundary_intersecting_cells": int(((frame.study_intersection_fraction > 0) & (frame.study_intersection_fraction < 1-1e-9)).sum()),
        "zero_population_cells": int((frame.population_estimate == 0).sum()),
        "source_context_population_estimate": source_sum, "metric_context_population_estimate": output_sum,
        "crs_transformation_population_delta": output_sum-source_sum,
        "full_intersecting_cell_population_estimate": full,
        "centre_in_study_population_estimate": math.fsum(frame.loc[frame.centre_in_study, "population_estimate"].dropna().tolist()),
        "uniform_area_weighted_population_estimate": weighted,
        "full_cell_minus_uniform_area_weighted_estimate": full-weighted if weighted is not None else None,
        "inclusion_policy": "Include valid full cells with strictly positive study-area intersection; retain all acquired context cells with explicit inclusion flags",
        "area_weighting_assumption": "Uniform population within each native cell; comparison only, not exact observed allocation" if compare_area_weighting else None,
        "native_raster_id": native_raster_id, "source_window": list(source_window),
        "limitation": "Counts are modelled residential estimates for 2020. Geometry transformations leave original counts unchanged; selection changes the domain, not the values. No road-node assignment or isolated-population computation."}
    return frame, report
