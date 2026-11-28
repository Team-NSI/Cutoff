"""Read-only structural/coverage checks; no hazard or impact computations."""

from datetime import datetime, timezone
import math
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
from pyproj import CRS
import rasterio
from shapely.geometry import box

from backend.app.geospatial.study_area import Scenario, StudyArea, load_scenario
from backend.app.schemas.dataset import ValidationReport

CORE_WEATHER = {"wg_10min", "ws_10min", "wd_10min", "t2m"}


def _report(kind, errors, details, limitations=None):
    return ValidationReport(valid=not errors, checked_at=datetime.now(timezone.utc),
                            kind=kind, errors=errors, details=details,
                            limitations=limitations or [])


def _intersects(bounds, crs, area):
    return bool(box(*bounds).intersects(area.geometry(str(crs))))


def validate_raster(path: Path, area: StudyArea, product=None, required_geometry=None) -> ValidationReport:
    errors, details = [], {}
    with rasterio.open(path) as src:
        nodata = [v if v is None or math.isfinite(v) else str(v) for v in src.nodatavals]
        details = {"crs": str(src.crs) if src.crs else None, "bounding_box": list(src.bounds),
                   "width": src.width, "height": src.height, "bands": src.count,
                   "resolution": list(src.res), "nodata": nodata, "data_types": list(src.dtypes)}
        if not src.crs:
            errors.append("Raster CRS is missing")
        else:
            intersects = _intersects(src.bounds, src.crs, area)
            details["intersects_study_area"] = intersects
            if not intersects:
                errors.append("Raster does not intersect the study area")
        if src.width < 1 or src.height < 1 or src.count < 1:
            errors.append("Raster has no pixels/bands")
        from backend.app.geospatial.raster_io import raster_statistics
        if src.crs and src.width * src.height * src.count <= 2_000_000:
            details.update(raster_statistics(src, product, area.geometry(str(src.crs))))
            footprint = box(*src.bounds)
            study = area.geometry(str(src.crs))
            details["study_footprint_coverage_fraction"] = min(1.0, float(footprint.intersection(study).area / study.area))
            if product:
                from pyproj import Transformer
                from shapely import transform
                required = required_geometry if required_geometry is not None else area.geometry(area.metric_crs)
                projected = transform(required, Transformer.from_crs(area.metric_crs, src.crs, always_xy=True).transform,
                                      interleaved=False)
                details["covers_required_acquisition_extent"] = footprint.covers(projected)
                if not details["covers_required_acquisition_extent"]:
                    errors.append("Raster does not fully cover the required acquisition extent")
                if src.crs != rasterio.crs.CRS.from_user_input(product.crs):
                    errors.append("Raster CRS does not match verified product metadata")
                if not all(math.isclose(v, product.resolution, abs_tol=1e-6) for v in src.res):
                    errors.append("Raster resolution does not match verified product metadata")
                if src.count != 1 or not details["study_valid_pixel_count"]:
                    errors.append("Single-band product with valid study-area values required")
                if details["unexpected_value_count"]:
                    errors.append("Raster contains values outside the documented product range")
                details["product_version"] = product.version
                details["reference_year"] = product.reference_year
    limitations = [
        "Structural and extent validation only; pixel values, product-specific flags and units need separate review.",
        "NoData and provider-specific missing-value codes must not be treated as zero."]
    if details.get("study_valid_pixel_fraction", 1) < 1:
        limitations.append(f"Only {details['study_valid_pixel_fraction']:.2%} of study-area pixel centres have valid values; excluded/missing cells remain unavailable, not zero or imputed.")
    return _report("raster", errors, details, limitations)


def validate_vector(path: Path, area: StudyArea) -> ValidationReport:
    frame = gpd.read_file(path)
    errors = []
    missing = frame.geometry.isna()
    empty = frame.geometry.is_empty
    invalid = ~frame.geometry.is_valid
    details = {"crs": str(frame.crs) if frame.crs else None, "feature_count": len(frame),
               "geometry_types": sorted(frame.geom_type.dropna().unique().tolist()),
               "missing_geometries": int(missing.sum()), "empty_geometries": int(empty.sum()),
               "invalid_geometries": int(invalid.sum())}
    if not len(frame):
        errors.append("Vector has no features")
    if missing.any() or empty.any() or invalid.any():
        errors.append("Vector contains missing, empty or invalid geometries")
    bounds = frame.total_bounds
    if np.isfinite(bounds).all():
        details["bounding_box"] = bounds.tolist()
    if not frame.crs:
        errors.append("Vector CRS is missing")
    elif len(frame) and not missing.all():
        intersects = bool(frame.geometry.intersects(area.geometry(str(frame.crs))).any())
        details["intersects_study_area"] = intersects
        if not intersects:
            errors.append("Vector does not intersect the study area")
    return _report("vector", errors, details, ["Geometry validation does not establish thematic completeness or accuracy."])


def validate_graph(graph: nx.Graph, area: StudyArea) -> ValidationReport:
    errors = []
    crs = graph.graph.get("crs")
    details = {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
               "directed": graph.is_directed(), "multigraph": graph.is_multigraph(),
               "crs": str(crs) if crs else None,
               "simplified": graph.graph.get("simplified"),
               "weakly_connected_components": nx.number_weakly_connected_components(graph)
               if graph.is_directed() else None}
    if not graph.is_directed() or not graph.is_multigraph():
        errors.append("Road network must preserve directed parallel edges (MultiDiGraph)")
    if not graph.number_of_nodes() or not graph.number_of_edges():
        errors.append("Road graph must have non-empty nodes and edges")
    coords = []
    for _, node in graph.nodes(data=True):
        try:
            x, y = float(node["x"]), float(node["y"])
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError
            coords.append((x, y))
        except (KeyError, ValueError, TypeError):
            errors.append("Road node coordinates are missing or non-finite")
            break
    missing_attrs = 0
    for _, _, edge in graph.edges(data=True):
        try:
            if not all(key in edge for key in ("osmid", "highway", "length")):
                raise ValueError
            if not math.isfinite(float(edge["length"])) or float(edge["length"]) < 0:
                raise ValueError
        except (ValueError, TypeError):
            missing_attrs += 1
    details["edges_missing_required_attributes"] = missing_attrs
    details["required_edge_attributes"] = ["osmid", "highway", "length"]
    if missing_attrs:
        errors.append("Road edges have missing/invalid required attributes")
    if not crs:
        errors.append("Graph CRS is missing")
    else:
        projection = CRS.from_user_input(crs)
        if coords:
            xs, ys = zip(*coords)
            details["bounding_box"] = [min(xs), min(ys), max(xs), max(ys)]
            if projection.is_geographic and any(abs(x) > 180 or abs(y) > 90 for x, y in coords):
                errors.append("Geographic node coordinates are outside longitude/latitude ranges")
            intersects = _intersects(details["bounding_box"], projection, area)
            details["intersects_study_area"] = intersects
            if not intersects:
                errors.append("Road graph does not intersect the study area")
    limitations = ["Disconnected components, if present, are baseline topology, not evidence of storm damage.",
                   "Present-day OSM geometry is not verified as the December 2025 network."]
    if details["simplified"]:
        limitations.append("Imported graph was already simplified; original OSMnx simplification options are unknown.")
    return _report("graph", errors, details, limitations)


def validate_weather(path: Path, scenario: Scenario) -> ValidationReport:
    """Canonical long CSV; explicit UTC offsets, units and station IDs are required."""
    table = pd.read_csv(path)
    errors, limitations = [], []
    required = {"timestamp", "station_id", "parameter", "value", "unit"}
    missing_cols = sorted(required - set(table.columns))
    details = {"rows": len(table), "missing_columns": missing_cols}
    if missing_cols:
        return _report("weather", ["Weather table is missing required columns: " + ", ".join(missing_cols)], details)
    # pandas utc=True would silently assume UTC for naive strings, so check first.
    parsed = []
    naive = 0
    for value in table.timestamp:
        try:
            stamp = pd.Timestamp(value)
            if stamp.tzinfo is None:
                naive += 1
                parsed.append(pd.NaT)
            else:
                parsed.append(stamp.tz_convert("UTC"))
        except (ValueError, TypeError):
            parsed.append(pd.NaT)
    timestamps = pd.Series(parsed, dtype="datetime64[ns, UTC]")
    values = pd.to_numeric(table.value, errors="coerce")
    invalid_values = ~np.isfinite(values)
    parameters = sorted(table.parameter.dropna().unique().tolist())
    available = sorted(table.loc[~invalid_values, "parameter"].dropna().unique().tolist())
    start, end = scenario.weather_window_utc()
    outside = timestamps.notna() & ((timestamps < start) | (timestamps >= end))
    details.update({"parameters": parameters, "parameters_with_values": available,
                    "missing_core_parameters": sorted(CORE_WEATHER - set(available)),
                    "invalid_timestamps": int(timestamps.isna().sum()), "naive_timestamps": naive,
                    "outside_requested_window": int(outside.sum()),
                    "missing_or_invalid_values": int(invalid_values.sum()),
                    "station_ids": sorted(table.station_id.dropna().astype(str).unique().tolist()),
                    "requested_start_utc": start.isoformat(), "requested_end_exclusive_utc": end.isoformat()})
    if timestamps.notna().any():
        details["observation_start"] = timestamps.min().isoformat()
        details["observation_end"] = timestamps.max().isoformat()
    if not len(table):
        errors.append("Weather table is empty")
    if timestamps.isna().any() or outside.any():
        errors.append("Weather timestamps are invalid, lack timezone offsets, or fall outside the historical window")
    if table.station_id.isna().any() or table.parameter.isna().any():
        errors.append("Weather station identifier or parameter is missing")
    if CORE_WEATHER - set(available):
        errors.append("Required weather parameters lack valid observations: " + ", ".join(sorted(CORE_WEATHER - set(available))))
    if table.assign(timestamp=timestamps).duplicated(["timestamp", "station_id", "parameter"]).any():
        errors.append("Duplicate station/parameter/timestamp observations")
    expected_units = {"wg_10min": "m/s", "ws_10min": "m/s", "wd_10min": "deg", "t2m": "degC"}
    parameter_details = {}
    for parameter in parameters:
        subset = table[table.parameter == parameter]
        units = sorted(subset.unit.dropna().astype(str).unique().tolist())
        mask = table.parameter == parameter
        missing_count = int(invalid_values[mask].sum())
        parameter_details[parameter] = {"rows": len(subset), "units": units, "missing_values": missing_count}
        if parameter in expected_units and (units != [expected_units[parameter]] or subset.unit.isna().any()):
            errors.append(f"Missing or unexpected documented units for {parameter}")
        if missing_count:
            limitations.append(f"{parameter}: {missing_count} missing/invalid values; no interpolation performed")
        for station, group in subset.groupby("station_id"):
            stamps = timestamps.loc[group.index].dropna().sort_values().drop_duplicates()
            deltas = stamps.diff().dropna().dt.total_seconds()
            if len(deltas):
                cadence = float(deltas.mode().iloc[0])
                parameter_details[parameter].setdefault("stations", {})[str(station)] = {
                    "modal_interval_seconds": cadence,
                    "irregular_intervals": int((deltas != cadence).sum()),
                    "start": stamps.min().isoformat(), "end": stamps.max().isoformat()}
                if (deltas != cadence).any():
                    errors.append(f"Irregular or missing observation intervals for {parameter}")
                if stamps.min() > pd.Timestamp(start) or stamps.max() < pd.Timestamp(end) - pd.Timedelta(seconds=cadence):
                    errors.append(f"Incomplete historical date coverage for {parameter}")
            elif parameter in CORE_WEATHER:
                errors.append(f"Insufficient observations to establish coverage for {parameter}")
    details["parameter_details"] = parameter_details
    for parameter in ("wg_10min", "ws_10min"):
        if ((table.parameter == parameter) & (values < 0)).any():
            errors.append(f"Negative wind measurement for {parameter}")
    if ((table.parameter == "wd_10min") & ((values < 0) | (values > 360))).any():
        errors.append("Wind direction is outside 0–360 degrees")
    for col in ("latitude", "longitude"):
        if col in table:
            numeric = pd.to_numeric(table[col], errors="coerce")
            details[col] = sorted(numeric.dropna().unique().tolist())
    if details.get("latitude") and details.get("longitude"):
        latitudes, longitudes = details["latitude"], details["longitude"]
        if any(not math.isfinite(v) or abs(v) > 90 for v in latitudes) or any(
                not math.isfinite(v) or abs(v) > 180 for v in longitudes):
            errors.append("Weather station coordinates are outside geographic ranges")
        else:
            details["crs"] = "EPSG:4326"
            details["bounding_box"] = [min(longitudes), min(latitudes), max(longitudes), max(latitudes)]
    if "snow_aws" not in available:
        limitations.append("Snow depth has no valid observations in this table")
    limitations.extend(["Observations are a retrospective replay, not forecasts or validated pre-event predictions.",
                        "Station measurements are not spatially uniform conditions throughout the study area."])
    return _report("weather", list(dict.fromkeys(errors)), details, limitations)


def validate_file(path: Path, kind: str, area: StudyArea | None = None,
                  scenario: Scenario | None = None, product=None, required_geometry=None) -> ValidationReport:
    area = area or StudyArea()
    if not path.is_file():
        return _report(kind, ["Registered local file is missing"], {})
    try:
        if kind == "raster":
            return validate_raster(path, area, product, required_geometry)
        if kind == "vector":
            return validate_vector(path, area)
        if kind == "graph":
            import osmnx as ox
            return validate_graph(ox.load_graphml(path), area)
        if kind == "weather":
            return validate_weather(path, scenario or load_scenario())
        return _report(kind, ["No content validator is available for this representation"], {},
                       ["File existence and checksum alone do not establish validation."])
    except Exception as exc:
        # Provider/library exception text can contain absolute filesystem paths.
        return _report(kind, [f"Dataset could not be inspected ({type(exc).__name__})"], {})
