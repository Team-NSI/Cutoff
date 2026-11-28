"""Bounded real-raster access, preserved HTTP ranges, and native-grid subsets."""

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

import geopandas as gpd
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
from shapely import transform as transform_geometry
from shapely.geometry import box, mapping
from shapely.ops import unary_union
from pyproj import CRS, Transformer
import requests

from backend.app.geospatial.study_area import StudyArea


class RasterProduct(BaseModel):
    """Verified semantics accompany every numeric raster, not an inferred legend."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    dataset_id: str
    name: str
    version: str = Field(min_length=1)
    reference_year: int = Field(ge=1900, le=2200)
    provider: str
    source_url: str
    documentation_urls: list[str]
    units: str
    quantity: str
    crs: str
    resolution: float = Field(gt=0)
    excluded_values: list[float] = Field(default_factory=list)
    minimum: float | None = None
    maximum: float | None = None
    scale_to_units: float = Field(default=1, gt=0)
    license: str
    attribution: str
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def semantics(self):
        verify_url(self.source_url)
        CRS.from_user_input(self.crs)
        if not self.documentation_urls or not self.units or not self.quantity:
            raise ValueError("Verified product documentation, units and quantity are required")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("Invalid documented value range")
        return self


def verify_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query:
        raise ValueError("Use a verified public HTTPS product URL without credentials or query tokens")
    return url


def sha256(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def acquisition_extent(area: StudyArea, roads: gpd.GeoDataFrame, margin_metres=500):
    if margin_metres < 0 or margin_metres > 5000:
        raise ValueError("Acquisition margin must be between 0 and 5000 metres")
    if roads.crs is None or roads.empty or not roads.geometry.is_valid.all():
        raise ValueError("Valid real road geometries and CRS are required")
    road_metric = roads.to_crs(area.metric_crs)
    study = area.geometry(area.metric_crs)
    x1, y1, x2, y2 = unary_union([study, *road_metric.geometry]).bounds
    required = box(x1 - margin_metres, y1 - margin_metres, x2 + margin_metres, y2 + margin_metres)
    wgs = transform_geometry(required, Transformer.from_crs(area.metric_crs, 4326, always_xy=True).transform,
                             interleaved=False)
    metadata = {"crs": area.metric_crs, "bounding_box": list(required.bounds),
                "geographic_crs": "EPSG:4326", "geographic_bounding_box": list(wgs.bounds),
                "study_bounding_box": list(study.bounds), "road_bounding_box": road_metric.total_bounds.tolist(),
                "margin_metres": margin_metres,
                "method": "Bounding rectangle of the union of metric study buffer and actual road geometries, expanded on each side by the stated metric margin",
                "limitation": "Acquisition context only; does not expand the scenario study area or define impact coverage."}
    return required, metadata


class RangeCache:
    """Immutable-version URLs; cache unchanged provider bytes with per-range hashes.

    Never accepts a 200 response to a Range request, preventing accidental full
    downloads. Raw block files are transport evidence, not complete GeoTIFFs.
    """
    def __init__(self, url, directory: Path, max_bytes=32 * 1024 * 1024, deadline_seconds=120):
        self.url = verify_url(url)
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.index_path = directory / "ranges.json"
        self.max_bytes = max_bytes
        self.deadline = time.monotonic() + deadline_seconds
        self.block_size = 65536
        self.index = json.loads(self.index_path.read_text()) if self.index_path.exists() else {
            "url": url, "size": None, "etag": None, "blocks": {}}
        if self.index["url"] != url:
            raise ValueError("Range cache belongs to a different source")
        self.transferred_bytes = 0
        self.requests_made = 0
        if self.index["size"] is None:
            self.block(0)

    def _save(self):
        self.index_path.write_text(json.dumps(self.index, indent=2) + "\n")

    def block(self, number):
        start = number * self.block_size
        known = self.index["blocks"].get(str(number))
        path = self.directory / f"{start:012d}.bin"
        if known:
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != known["sha256"]:
                raise ValueError("Cached provider byte range failed integrity verification")
            return data
        if time.monotonic() > self.deadline or self.requests_made >= 128:
            raise TimeoutError("Bounded raster access budget exhausted")
        end = start + self.block_size - 1
        if self.index["size"] is not None:
            end = min(end, self.index["size"] - 1)
        if self.transferred_bytes + end - start + 1 > self.max_bytes:
            raise ValueError("Limited raster byte budget exceeded; full download refused")
        headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
        if self.index.get("etag"):
            headers["If-Range"] = self.index["etag"]
        for attempt in range(2):
            try:
                self.requests_made += 1
                with requests.get(self.url, headers=headers, timeout=(10, 25), stream=True) as response:
                    response.raise_for_status()
                    match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                    if response.status_code != 206 or not match or int(match[1]) != start:
                        raise ValueError("Provider did not honor bounded byte-range access")
                    expected_end, size = int(match[2]), int(match[3])
                    if expected_end != min(end, size - 1):
                        raise ValueError("Unexpected provider byte range")
                    if self.index["size"] not in (None, size):
                        raise ValueError("Remote object size changed during acquisition")
                    etag = response.headers.get("ETag")
                    if self.index.get("etag") and etag != self.index["etag"]:
                        raise ValueError("Remote object changed during acquisition")
                    data = response.raw.read(expected_end - start + 2)
                    if len(data) != expected_end - start + 1:
                        raise ValueError("Incomplete or oversized provider byte range")
                    self.index.update(size=size, etag=etag)
                    self.transferred_bytes += len(data)
                    path.write_bytes(data)
                    self.index["blocks"][str(number)] = {
                        "start": start, "end": expected_end, "sha256": hashlib.sha256(data).hexdigest(),
                        "retrieved_at": datetime.now(timezone.utc).isoformat()}
                    self._save()
                    return data
            except requests.RequestException:
                if attempt or time.monotonic() > self.deadline:
                    raise
        raise RuntimeError("Unreachable")

    def opener(self, path, mode="rb"):
        if str(path) != "source.tif" or mode not in ("r", "rb"):
            raise FileNotFoundError("Only the verified source raster is exposed")
        return RangeReader(self)

    @contextmanager
    def open(self):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_PAM_ENABLED="NO"):
            with rasterio.open("source.tif", opener=self.opener) as src:
                yield src


class RangeReader(io.RawIOBase):
    def __init__(self, cache):
        super().__init__()
        self.cache, self.position = cache, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        base = {0: 0, 1: self.position, 2: self.cache.index["size"]}[whence]
        if base + offset < 0:
            raise ValueError("Negative seek")
        self.position = base + offset
        return self.position

    def read(self, size=-1):
        remaining = max(0, self.cache.index["size"] - self.position)
        size = remaining if size is None or size < 0 else min(size, remaining)
        if size > self.cache.max_bytes:
            raise ValueError("Unbounded raster read refused")
        parts = []
        while size:
            number, within = divmod(self.position, self.cache.block_size)
            data = self.cache.block(number)
            take = min(size, len(data) - within)
            if take <= 0:
                raise IOError("Unexpected end of cached byte range")
            parts.append(data[within:within + take])
            self.position += take
            size -= take
        return b"".join(parts)


def extract_window(src, destination: Path, geometry, geometry_crs, max_pixels=2_000_000):
    if src.crs is None or src.count != 1 or src.transform.b or src.transform.d:
        raise ValueError("A single-band, north-up, georeferenced product is required")
    projected = transform_geometry(geometry, Transformer.from_crs(geometry_crs, src.crs, always_xy=True).transform,
                                   interleaved=False)
    if not box(*src.bounds).covers(projected):
        raise ValueError("Source raster does not fully cover the requested acquisition extent")
    raw = from_bounds(*projected.bounds, transform=src.transform)
    col, row = math.floor(raw.col_off), math.floor(raw.row_off)
    width = math.ceil(raw.col_off + raw.width) - col
    height = math.ceil(raw.row_off + raw.height) - row
    if width * height > max_pixels:
        raise ValueError("Requested extraction exceeds the limited-area pixel budget")
    window = Window(col, row, width, height)
    values = src.read(1, window=window, masked=False)
    profile = dict(driver="GTiff", width=width, height=height, count=1, dtype=values.dtype,
                   crs=src.crs, transform=src.window_transform(window), nodata=src.nodata,
                   compress="deflate", tiled=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp.tif")
    try:
        with rasterio.open(temporary, "w", **profile) as dst:
            dst.write(values, 1)
            # Preserve provider masks as masks, not zero-filled measurements.
            dst.write_mask(src.read_masks(1, window=window))
            dst.update_tags(**src.tags())
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return {"source_crs": str(src.crs), "source_dimensions": [src.width, src.height],
            "source_bounds": list(src.bounds), "source_window": [col, row, width, height],
            "resampling": "none; native pixel values/grid preserved", "subset_sha256": sha256(destination)}


def value_mask(values, product: RasterProduct | None = None):
    data = np.asarray(values.data)
    mask = np.ma.getmaskarray(values) | ~np.isfinite(data)
    if product:
        mask |= np.isin(data, product.excluded_values)
        if product.minimum is not None:
            mask |= data < product.minimum
        if product.maximum is not None:
            mask |= data > product.maximum
    return mask


def raster_statistics(src, product: RasterProduct | None = None, study_geometry=None):
    if src.width * src.height * src.count > 2_000_000:
        raise ValueError("Detailed statistics require a limited-area subset")
    values = src.read(1, masked=True)
    mask = value_mask(values, product)
    valid = values.data[~mask]
    result = {"valid_pixel_count": int(valid.size), "missing_pixel_count": int(mask.sum()),
              "minimum_valid_value": float(valid.min()) if valid.size else None,
              "maximum_valid_value": float(valid.max()) if valid.size else None,
              "excluded_values": product.excluded_values if product else [],
              "units": product.units if product else None}
    if product:
        documented_mask = np.ma.getmaskarray(values) | ~np.isfinite(values.data) | np.isin(values.data, product.excluded_values)
        result["unexpected_value_count"] = int((mask & ~documented_mask).sum())
    if study_geometry is not None:
        inside = geometry_mask([mapping(study_geometry)], out_shape=values.shape,
                               transform=src.transform, invert=True, all_touched=False)
        total = int(inside.sum())
        result.update(study_pixel_count=total, study_valid_pixel_count=int((inside & ~mask).sum()),
                      study_missing_pixel_count=int((inside & mask).sum()),
                      study_valid_pixel_fraction=float((inside & ~mask).sum() / total) if total else 0)
    return result
