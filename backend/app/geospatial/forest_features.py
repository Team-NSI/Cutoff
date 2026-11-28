"""Native-grid pixel-centre statistics of actual tree-cover and stand-height data."""
import math

import geopandas as gpd
import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
from shapely import transform
from shapely.geometry import box, mapping

from backend.app.geospatial.raster_io import value_mask


class NativeRaster:
    def __init__(self, path, product):
        self.product = product
        with rasterio.open(path) as src:
            if not src.crs or src.count != 1 or src.width * src.height > 2_000_000:
                raise ValueError("A small georeferenced single-band acquired subset is required")
            self.crs, self.affine = src.crs, src.transform
            self.width, self.height = src.width, src.height
            self.bounds = src.bounds
            values = src.read(1, masked=True)
            self.values = values.data.copy()
            self.mask = value_mask(values, product)

    def samples(self, metric_geometry, metric_crs):
        # Densify long edges before projection; no raster is reprojected/resampled.
        native = transform(metric_geometry.segmentize(10), Transformer.from_crs(metric_crs, self.crs, always_xy=True).transform, interleaved=False)
        w = from_bounds(*native.bounds, transform=self.affine)
        c0, r0 = math.floor(w.col_off), math.floor(w.row_off)
        c1, r1 = math.ceil(w.col_off + w.width), math.ceil(w.row_off + w.height)
        if (r1-r0) * (c1-c0) > 2_000_000:
            raise ValueError("Zonal window is larger than the preprocessing budget")
        window = Window(c0, r0, c1-c0, r1-r0)
        inside = geometry_mask([mapping(native)], out_shape=(r1-r0, c1-c0),
            transform=rasterio.windows.transform(window, self.affine), invert=True, all_touched=False)
        rr, cc = np.where(inside)
        rr, cc = rr+r0, cc+c0
        in_bounds = (rr >= 0) & (cc >= 0) & (rr < self.height) & (cc < self.width)
        values = np.full(len(rr), np.nan)
        invalid = np.ones(len(rr), dtype=bool)
        values[in_bounds] = self.values[rr[in_bounds], cc[in_bounds]]
        invalid[in_bounds] = self.mask[rr[in_bounds], cc[in_bounds]]
        xs, ys = rasterio.transform.xy(self.affine, rr, cc, offset="center")
        coverage = box(*self.bounds).intersection(native).area / native.area if native.area else 0
        return values, invalid, in_bounds, np.asarray(xs), np.asarray(ys), min(1.0, coverage)

    def sample_locations(self, xs, ys, coordinate_crs):
        x, y = Transformer.from_crs(coordinate_crs, self.crs, always_xy=True).transform(xs, ys)
        rr, cc = rasterio.transform.rowcol(self.affine, x, y)
        rr, cc = np.asarray(rr), np.asarray(cc)
        within = (rr >= 0) & (cc >= 0) & (rr < self.height) & (cc < self.width)
        result = np.full(len(rr), np.nan)
        valid = np.zeros(len(rr), dtype=bool)
        result[within] = self.values[rr[within], cc[within]]
        valid[within] = ~self.mask[rr[within], cc[within]]
        return result, valid


def zonal_statistics(raster, geometry, crs, scale=1):
    values, invalid, in_bounds, xs, ys, footprint = raster.samples(geometry, crs)
    valid = values[~invalid] * scale
    n = len(values)
    return {"mean": float(valid.mean()) if len(valid) else None,
        "maximum": float(valid.max()) if len(valid) else None,
        "median": float(np.median(valid)) if len(valid) else None,
        "valid_pixel_count": int(len(valid)), "excluded_pixel_count": int(invalid.sum()),
        "selected_pixel_count": n, "valid_fraction": float(len(valid)/n) if n else None,
        "footprint_fraction": footprint, "outside_footprint_pixel_count": int((~in_bounds).sum()),
        "available": bool(len(valid))}, (values, invalid, in_bounds, xs, ys)


def road_forest_features(segments, buffers, tree, height=None, metric_crs="EPSG:3067"):
    rows = []
    for _, segment in segments.iterrows():
        for width in sorted(buffers):
            geometry = segment.geometry.buffer(width)
            t, _ = zonal_statistics(tree, geometry, metric_crs)
            record = {"physical_segment_id": segment.physical_segment_id, "buffer_metres": width,
                "tree_source_dataset_id": tree.product.dataset_id, "tree_reference_year": tree.product.reference_year,
                "height_source_dataset_id": height.product.dataset_id if height else None,
                "height_reference_year": height.product.reference_year if height else None, "geometry": geometry}
            for name, value in t.items():
                record["tree_" + name] = value
            if height:
                if height.product.units != "dm":
                    raise ValueError("Verified Luke stand-height units must be dm before conversion to metres")
                h, (values, invalid, within, xs, ys) = zonal_statistics(height, geometry, metric_crs, scale=0.1)
                code_missing = within & (values == 32766)
                code_excluded = within & (values == 32767)
                record["height_unavailable_estimate_32766_count"] = int(code_missing.sum())
                record["height_excluded_land_or_outside_32767_count"] = int(code_excluded.sum())
                record["height_other_invalid_count"] = int((invalid & within & ~code_missing & ~code_excluded).sum())
                # Point association at height-grid centres, not a raster resampling or height imputation.
                cover, cover_valid = tree.sample_locations(xs[invalid & within], ys[invalid & within], height.crs)
                record["missing_height_centres_with_valid_tree_sample"] = int(cover_valid.sum())
                record["missing_height_centres_with_positive_tree_cover"] = int(((cover > 0) & cover_valid).sum())
            else:
                h = {"mean": None, "maximum": None, "median": None, "valid_pixel_count": 0,
                     "excluded_pixel_count": None, "selected_pixel_count": None, "valid_fraction": None,
                     "footprint_fraction": None, "outside_footprint_pixel_count": None, "available": False}
                for name in ("height_unavailable_estimate_32766_count", "height_excluded_land_or_outside_32767_count",
                             "height_other_invalid_count", "missing_height_centres_with_valid_tree_sample", "missing_height_centres_with_positive_tree_cover"):
                    record[name] = None
            for name, value in h.items():
                record["height_" + name] = value
            record["height_availability"] = "unavailable" if not h["available"] else "complete" if h["valid_fraction"] == 1 else "partial"
            record["tree_partial_coverage"] = t["footprint_fraction"] < 1-1e-9 or t["valid_fraction"] != 1
            rows.append(record)
    return gpd.GeoDataFrame(rows, crs=metric_crs).sort_values(["physical_segment_id", "buffer_metres"]).reset_index(drop=True)
