"""Small labelled synthetic fixtures; tests never call third-party APIs."""

from datetime import date
import math

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
from pydantic import ValidationError
from pyproj import Transformer
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Point, Polygon

from backend.app.geospatial.study_area import StudyArea, load_scenario
from backend.app.geospatial.validation import validate_file, validate_graph
from scripts.acquire_weather import observations, parameter_units


@pytest.fixture
def area():
    return StudyArea()


def test_study_area_metric_buffer_and_coordinate_order(area):
    metric = area.geometry()
    assert math.isclose(metric.area, math.pi * 1000 ** 2, rel_tol=0.002)
    assert math.isclose(metric.bounds[2] - metric.bounds[0], 2000)
    x, y = Transformer.from_crs(4326, 3067, always_xy=True).transform(23.645, 61.465)
    assert metric.contains(Point(x, y))
    geographic = area.geometry("EPSG:4326")
    assert geographic.contains(Point(23.645, 61.465))
    assert not geographic.contains(Point(61.465, 23.645))


def test_scenario_local_dates_to_utc():
    scenario = load_scenario()
    start, end = scenario.weather_window_utc()
    assert start.isoformat() == "2025-12-25T22:00:00+00:00"
    assert end.isoformat() == "2025-12-28T22:00:00+00:00"
    assert scenario.event_start == date(2025, 12, 27)
    assert scenario.study_area.radius_metres == 1000
    assert scenario.limitations


@pytest.mark.parametrize("change", [{"centre_latitude": 100}, {"centre_longitude": 181}, {"radius_metres": 0}])
def test_invalid_study_area(change):
    with pytest.raises(ValidationError):
        StudyArea(**change)


def write_raster(path, crs, transform):
    with rasterio.open(path, "w", driver="GTiff", width=2, height=2, count=1,
                       dtype="int16", crs=crs, transform=transform, nodata=-9999) as src:
        src.write(np.array([[1, -9999], [2, 3]], dtype="int16"), 1)


def test_raster_metadata_and_nodata(tmp_path, area):
    x, y = Transformer.from_crs(4326, 3067, always_xy=True).transform(23.645, 61.465)
    path = tmp_path / "synthetic.tif"
    write_raster(path, "EPSG:3067", from_origin(x - 100, y + 100, 100, 100))
    before = path.read_bytes()
    report = validate_file(path, "raster", area)
    assert report.valid
    assert report.details["resolution"] == [100, 100]
    assert report.details["bands"] == 1
    assert report.details["nodata"] == [-9999]
    assert report.details["data_types"] == ["int16"]
    assert path.read_bytes() == before


@pytest.mark.parametrize("crs", [None, "EPSG:3067"])
def test_raster_missing_crs_or_outside(tmp_path, area, crs):
    path = tmp_path / "synthetic.tif"
    write_raster(path, crs, from_origin(0, 100, 10, 10))
    report = validate_file(path, "raster", area)
    assert not report.valid
    assert report.errors


def test_vector_geometry_and_intersection(tmp_path, area):
    path = tmp_path / "synthetic.geojson"
    gpd.GeoDataFrame({"label": ["synthetic"]}, geometry=[Point(23.645, 61.465)], crs=4326).to_file(path)
    report = validate_file(path, "vector", area)
    assert report.valid
    assert report.details["feature_count"] == 1
    assert report.details["geometry_types"] == ["Point"]


@pytest.mark.parametrize("geometry", [Point(0, 0), Polygon([(23.64, 61.46), (23.65, 61.47), (23.64, 61.47), (23.65, 61.46), (23.64, 61.46)]), None])
def test_vector_outside_invalid_or_missing(tmp_path, area, geometry):
    path = tmp_path / "synthetic.geojson"
    gpd.GeoDataFrame(geometry=[geometry], crs=4326).to_file(path)
    assert not validate_file(path, "vector", area).valid


def graph_fixture():
    graph = nx.MultiDiGraph(crs="EPSG:4326")
    graph.add_node(1, x=23.645, y=61.465)
    graph.add_node(2, x=23.646, y=61.466)
    graph.add_edge(1, 2, osmid=1, highway="residential", length=100)
    graph.add_edge(1, 2, osmid=2, highway="residential", length=105)
    return graph


def test_graph_directed_parallel_edges_and_components(area):
    graph = graph_fixture()
    graph.add_node(3, x=23.644, y=61.464)
    report = validate_graph(graph, area)
    assert report.valid
    assert report.details["edges"] == 2
    assert report.details["weakly_connected_components"] == 2
    assert any("not evidence of storm" in limitation for limitation in report.limitations)


@pytest.mark.parametrize("failure", ["crs", "coordinates", "length", "undirected", "empty"])
def test_invalid_graphs(area, failure):
    graph = graph_fixture()
    if failure == "crs":
        graph.graph.clear()
    elif failure == "coordinates":
        graph.nodes[1].pop("x")
    elif failure == "length":
        graph[1][2][0]["length"] = -1
    elif failure == "undirected":
        graph = graph.to_undirected()
    else:
        graph.clear()
    assert not validate_graph(graph, area).valid


def weather_fixture(path):
    # Explicitly synthetic: values are test constants, never project observations.
    times = pd.date_range("2025-12-25T22:00:00Z", "2025-12-28T21:50:00Z", freq="10min")
    rows = [{"timestamp": stamp.isoformat(), "station_id": "synthetic-test",
             "parameter": parameter, "unit": unit, "value": 1.0}
            for parameter, unit in {"wg_10min": "m/s", "ws_10min": "m/s", "wd_10min": "deg", "t2m": "degC"}.items()
            for stamp in times]
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False)
    return frame


def test_historical_weather_coverage(tmp_path):
    path = tmp_path / "synthetic.csv"
    weather_fixture(path)
    report = validate_file(path, "weather")
    assert report.valid
    assert report.details["missing_core_parameters"] == []
    assert report.details["parameter_details"]["wg_10min"]["stations"]["synthetic-test"]["modal_interval_seconds"] == 600


@pytest.mark.parametrize("failure", ["wrong_year", "naive", "missing_gust", "invalid_time", "duplicate", "missing_interval", "wrong_unit", "columns"])
def test_weather_rejects_bad_historical_data(tmp_path, failure):
    path = tmp_path / "synthetic.csv"
    frame = weather_fixture(path)
    if failure == "wrong_year":
        frame["timestamp"] = frame.timestamp.str.replace("2025", "2026")
    elif failure == "naive":
        frame["timestamp"] = frame.timestamp.str.replace("+00:00", "", regex=False)
    elif failure == "missing_gust":
        frame = frame[frame.parameter != "wg_10min"]
    elif failure == "invalid_time":
        frame.loc[0, "timestamp"] = "invalid"
    elif failure == "duplicate":
        frame = pd.concat([frame, frame.iloc[:1]])
    elif failure == "missing_interval":
        frame = frame.drop(index=1)
    elif failure == "wrong_unit":
        frame.loc[frame.parameter == "wg_10min", "unit"] = "km/h"
    else:
        frame = frame.drop(columns="station_id")
    frame.to_csv(path, index=False)
    assert not validate_file(path, "weather").valid


def test_weather_missing_values_are_explicit(tmp_path):
    path = tmp_path / "synthetic.csv"
    frame = weather_fixture(path)
    frame.loc[0, "value"] = np.nan
    frame.to_csv(path, index=False)
    report = validate_file(path, "weather")
    assert report.details["missing_or_invalid_values"] == 1
    assert any("no interpolation" in text for text in report.limitations)


def test_missing_and_malformed_files(tmp_path):
    assert not validate_file(tmp_path / "missing.tif", "raster").valid
    malformed = tmp_path / "bad.tif"
    malformed.write_text("synthetic invalid raster")
    report = validate_file(malformed, "raster")
    assert not report.valid
    assert str(tmp_path) not in str(report.errors)


def test_parameter_metadata_parser():
    fixture = b'<root xmlns:gml="http://www.opengis.net/gml/3.2"><ObservableProperty gml:id="wg_10min"><uom uom="m/s"/></ObservableProperty></root>'
    assert parameter_units(fixture) == {"wg_10min": "m/s"}


def test_observation_parser_preserves_station_and_axis_order():
    fixture = b'''<root xmlns:omso="http://inspire.ec.europa.eu/schemas/omso/3.0"
        xmlns:om="http://www.opengis.net/om/2.0" xmlns:gml="http://www.opengis.net/gml/3.2"
        xmlns:wml="http://www.opengis.net/waterml/2.0" xmlns:xlink="http://www.w3.org/1999/xlink">
        <omso:PointTimeSeriesObservation>
        <om:observedProperty xlink:href="https://opendata.fmi.fi/meta?param=wg_10min"/>
        <gml:identifier codeSpace="http://xml.fmi.fi/namespace/stationcode/fmisid">synthetic-test</gml:identifier>
        <gml:Point srsName="http://www.opengis.net/def/crs/EPSG/0/4258"><gml:pos>61.4194 23.62256</gml:pos></gml:Point>
        <wml:MeasurementTVP><wml:time>2025-12-26T00:00:00Z</wml:time><wml:value>NaN</wml:value></wml:MeasurementTVP>
        </omso:PointTimeSeriesObservation></root>'''
    rows = observations(fixture, {"wg_10min": "m/s"})
    assert len(rows) == 1
    assert rows[0]["latitude"] == pytest.approx(61.4194)
    assert rows[0]["longitude"] == pytest.approx(23.62256)
    assert rows[0]["station_id"] == "synthetic-test"
    assert rows[0]["value"] == "NaN"
    assert rows[0]["unit"] == "m/s"


def test_cached_http_success_is_reused(tmp_path, monkeypatch):
    from backend.app.services.acquisition import CachedHTTP
    from types import SimpleNamespace
    calls = []
    def respond(*args, **kwargs):
        calls.append(kwargs)
        return SimpleNamespace(content=b"<synthetic/>", url="https://example.test/",
                               raise_for_status=lambda: None)
    monkeypatch.setattr("backend.app.services.acquisition.requests.get", respond)
    client = CachedHTTP(tmp_path)
    assert client.get("https://example.test/") == b"<synthetic/>"
    assert client.get("https://example.test/") == b"<synthetic/>"
    assert len(calls) == 1
    assert calls[0]["timeout"] == (10, 30)
    assert len(list(tmp_path.glob("*.request.json"))) == 1


def test_cached_http_failure_is_bounded(tmp_path, monkeypatch):
    from backend.app.services.acquisition import CachedHTTP
    import requests
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise requests.Timeout("synthetic timeout")
    monkeypatch.setattr("backend.app.services.acquisition.requests.get", fail)
    monkeypatch.setattr("backend.app.services.acquisition.time.sleep", lambda seconds: None)
    with pytest.raises(requests.Timeout):
        CachedHTTP(tmp_path).get("https://example.test/")
    assert len(calls) == 2
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("change", [{"metric_crs": "EPSG:4326"}, {"geographic_crs": "EPSG:3067"}])
def test_non_metric_buffer_or_wrong_output_crs(change):
    with pytest.raises(ValidationError):
        StudyArea(**change)


def test_explicit_wide_weather_mapping():
    from scripts.acquire_weather import normalize_csv
    frame = pd.DataFrame({"Year": [2025], "Month": [12], "Day": [26],
                          "Time [UTC]": ["00:00"], "Gust [m/s]": [np.nan]})
    mapped = normalize_csv(frame, {"year": "Year", "month": "Month", "day": "Day", "time": "Time [UTC]",
        "timezone": "UTC", "station_id": "synthetic-test",
        "measurements": [{"column": "Gust [m/s]", "parameter": "wg_10min", "unit": "m/s"}]})
    assert mapped.timestamp.iloc[0] == "2025-12-26T00:00:00+00:00"
    assert mapped.parameter.iloc[0] == "wg_10min"
    assert pd.isna(mapped.value.iloc[0])
