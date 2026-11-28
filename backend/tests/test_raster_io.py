"""Synthetic rasters live only in tmp_path; no real registry or provider access."""

from contextlib import nullcontext
import io
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
from pydantic import ValidationError
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString, box

from backend.app.geospatial.raster_io import (
    RangeCache, RasterProduct, acquisition_extent, extract_window, raster_statistics, sha256,
)
from backend.app.geospatial.study_area import StudyArea
from backend.app.geospatial.validation import validate_raster
from backend.app.services.acquisition import download_binary


@pytest.fixture
def product():
    return RasterProduct(dataset_id="synthetic_unit_fixture", name="Synthetic test-only percentages", version="test",
        reference_year=2020, provider="Test fixture, not a data provider", source_url="https://example.test/fixture.tif",
        documentation_urls=["https://example.test/test-only"], units="%", quantity="Synthetic test-only values",
        crs="EPSG:3067", resolution=10, excluded_values=[254, 255], minimum=0, maximum=100,
        license="Test fixture only", attribution="Synthetic isolated unit fixture")


def write_fixture(path, data, nodata=240):
    with rasterio.open(path, "w", driver="GTiff", height=data.shape[0], width=data.shape[1], count=1,
                       dtype=data.dtype, crs=3067, transform=from_origin(320000, 6820000, 10, 10), nodata=nodata) as dst:
        dst.write(data, 1)


class FakeResponse:
    def __init__(self, data, status=206, headers=None):
        self.raw = io.BytesIO(data)
        self.data = data
        self.status_code = status
        self.headers = headers or {"Content-Range": f"bytes 0-{len(data)-1}/{len(data)}", "ETag": "fixture"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, chunk_size):
        yield self.data


def test_real_opener_contract_with_synthetic_tiff(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.tif"
    data = np.arange(16, dtype="uint8").reshape(4, 4)
    write_fixture(path, data)
    content = path.read_bytes()
    calls = []
    def respond(*args, **kwargs):
        calls.append(kwargs)
        return FakeResponse(content)
    monkeypatch.setattr("backend.app.geospatial.raster_io.requests.get", respond)
    cache = RangeCache("https://example.test/fixture.tif", tmp_path / "ranges")
    destination = tmp_path / "derived.tif"
    required = box(320010, 6819970, 320030, 6819990)
    with cache.open() as src:
        result = extract_window(src, destination, required, "EPSG:3067")
    with rasterio.open(destination) as subset:
        np.testing.assert_array_equal(subset.read(1), data[1:3, 1:3])
        assert subset.transform == from_origin(320010, 6819990, 10, 10)
    assert result["subset_sha256"] == sha256(destination)
    assert len(calls) == 1
    assert calls[0]["stream"] is True
    # Entire provider response was preserved, byte-for-byte, with its digest.
    assert (tmp_path / "ranges/000000000000.bin").read_bytes() == content
    monkeypatch.setattr("backend.app.geospatial.raster_io.requests.get", lambda *a, **k: pytest.fail("Cached read requested network"))
    cached = RangeCache("https://example.test/fixture.tif", tmp_path / "ranges")
    with cached.open() as src:
        np.testing.assert_array_equal(src.read(1), data)


def test_range_refuses_full_response_without_reading(tmp_path, monkeypatch):
    class ForbiddenRead:
        def read(self, size):
            pytest.fail("A full-file response must not be read")
    response = FakeResponse(b"", status=200)
    response.raw = ForbiddenRead()
    monkeypatch.setattr("backend.app.geospatial.raster_io.requests.get", lambda *a, **k: response)
    with pytest.raises(ValueError, match="honor bounded"):
        RangeCache("https://example.test/fixture.tif", tmp_path)
    assert not list(tmp_path.glob("*.bin"))


def test_range_cache_corruption_detected(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.app.geospatial.raster_io.requests.get", lambda *a, **k: FakeResponse(b"synthetic"))
    cache = RangeCache("https://example.test/fixture.tif", tmp_path)
    (tmp_path / "000000000000.bin").write_bytes(b"modified synthetic")
    with pytest.raises(ValueError, match="integrity"):
        cache.block(0)


def test_range_budget_is_enforced_before_network(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.app.geospatial.raster_io.requests.get", lambda *a, **k: pytest.fail("Budget must prevent this call"))
    with pytest.raises(ValueError, match="budget"):
        RangeCache("https://example.test/fixture.tif", tmp_path, max_bytes=1)


def test_statistics_exclude_special_codes_and_preserve_zero(tmp_path, product):
    path = tmp_path / "synthetic.tif"
    write_fixture(path, np.array([[0, 40, 100], [240, 254, 255]], dtype="uint8"))
    before = path.read_bytes()
    with rasterio.open(path) as src:
        stats = raster_statistics(src, product, box(*src.bounds))
    assert stats["valid_pixel_count"] == 3
    assert stats["missing_pixel_count"] == 3
    assert stats["minimum_valid_value"] == 0
    assert stats["maximum_valid_value"] == 100
    assert stats["unexpected_value_count"] == 0
    assert stats["study_valid_pixel_fraction"] == .5
    assert path.read_bytes() == before


def test_population_nodata_is_not_zero(tmp_path, product):
    path = tmp_path / "synthetic.tif"
    write_fixture(path, np.array([[0, 2.5], [-200, np.nan]], dtype="float64"), nodata=-200)
    counts = product.model_copy(update={"units": "people/cell", "excluded_values": [-200], "maximum": None})
    with rasterio.open(path) as src:
        stats = raster_statistics(src, counts)
    assert stats["valid_pixel_count"] == 2
    assert stats["missing_pixel_count"] == 2
    assert stats["minimum_valid_value"] == 0
    assert stats["maximum_valid_value"] == 2.5


def test_extent_includes_actual_roads_and_exact_margin():
    area = StudyArea()
    x1, y1, x2, y2 = area.geometry().bounds
    roads = gpd.GeoDataFrame(geometry=[LineString([(x1 - 300, y1), (x2, y2)])], crs=3067)
    extent, metadata = acquisition_extent(area, roads, margin_metres=500)
    assert extent.bounds == pytest.approx((x1 - 800, y1 - 500, x2 + 500, y2 + 500))
    assert extent.covers(area.geometry())
    assert extent.covers(roads.geometry.iloc[0])
    assert metadata["margin_metres"] == 500
    assert 23 < metadata["geographic_bounding_box"][0] < 24
    assert 61 < metadata["geographic_bounding_box"][1] < 62


def test_extract_rejects_incomplete_or_oversized_coverage(tmp_path):
    path = tmp_path / "synthetic.tif"
    write_fixture(path, np.zeros((4, 4), dtype="uint8"))
    with rasterio.open(path) as src:
        with pytest.raises(ValueError, match="fully cover"):
            extract_window(src, tmp_path / "bad.tif", box(0, 0, 100, 100), 3067)
        with pytest.raises(ValueError, match="pixel budget"):
            extract_window(src, tmp_path / "bad.tif", box(*src.bounds), 3067, max_pixels=2)
    assert not (tmp_path / "bad.tif").exists()


def test_crs_aware_extraction_preserves_native_population_grid(tmp_path):
    from shapely import transform
    from pyproj import Transformer
    path = tmp_path / "synthetic.tif"
    write_fixture(path, np.arange(16, dtype="uint8").reshape(4, 4))
    metric = box(320005, 6819965, 320035, 6819995)
    geographic = transform(metric, Transformer.from_crs(3067, 4326, always_xy=True).transform, interleaved=False)
    with rasterio.open(path) as src:
        extract_window(src, tmp_path / "derived.tif", geographic, 4326)
    with rasterio.open(tmp_path / "derived.tif") as subset:
        assert subset.crs.to_epsg() == 3067
        assert subset.res == (10, 10)
        np.testing.assert_array_equal(subset.read(1), np.arange(16).reshape(4, 4))


@pytest.mark.parametrize("changes", [{"units": ""}, {"documentation_urls": []}, {"version": ""},
    {"source_url": "http://example.test/insecure.tif"}, {"source_url": "https://user:secret@example.test/file.tif"},
    {"source_url": "https://example.test/file.tif?token=secret"}, {"resolution": 0},
    {"minimum": 100, "maximum": 0}, {"minimum": float("nan")}])
def test_metadata_rejects_missing_or_unsafe_semantics(product, changes):
    with pytest.raises((ValidationError, ValueError)):
        RasterProduct.model_validate({**product.model_dump(), **changes})


def test_regional_download_budget_and_cache_integrity(tmp_path, monkeypatch):
    destination = tmp_path / "synthetic.zip"
    monkeypatch.setattr("backend.app.services.acquisition.requests.get", lambda *a, **k: FakeResponse(b"synthetic", status=200, headers={"Content-Length": "9"}))
    download_binary("https://example.test/fixture.zip", destination)
    assert destination.read_bytes() == b"synthetic"
    monkeypatch.setattr("backend.app.services.acquisition.requests.get", lambda *a, **k: pytest.fail("Cache hit requested network"))
    download_binary("https://example.test/fixture.zip", destination)
    destination.write_bytes(b"modified")
    with pytest.raises(ValueError, match="integrity"):
        download_binary("https://example.test/fixture.zip", destination)


def test_oversized_regional_download_refused(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.app.services.acquisition.requests.get", lambda *a, **k: FakeResponse(b"", status=200, headers={"Content-Length": "9999999999"}))
    with pytest.raises(ValueError, match="budget"):
        download_binary("https://example.test/fixture.zip", tmp_path / "synthetic.zip")
    assert not list(tmp_path.glob("*.part"))


def test_product_validation_requires_expected_grid_and_full_extent(tmp_path, product):
    from pyproj import Transformer
    path = tmp_path / "synthetic.tif"
    write_fixture(path, np.zeros((4, 4), dtype="uint8"))
    lon, lat = Transformer.from_crs(3067, 4326, always_xy=True).transform(320020, 6819980)
    area = StudyArea(centre_latitude=lat, centre_longitude=lon, radius_metres=10)
    assert validate_raster(path, area, product).valid
    wrong_resolution = product.model_copy(update={"resolution": 16})
    assert not validate_raster(path, area, wrong_resolution).valid
    report = validate_raster(path, area, product, required_geometry=box(319000, 6819000, 321000, 6821000))
    assert not report.valid
    assert report.details["covers_required_acquisition_extent"] is False
    write_fixture(path, np.full((4, 4), 120, dtype="uint8"))
    report = validate_raster(path, area, product)
    assert not report.valid
    assert report.details["unexpected_value_count"] == 16
