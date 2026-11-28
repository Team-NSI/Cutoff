"""Actual historical station observations and descriptive temporal summaries."""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Point

from backend.app.geospatial.validation import validate_weather


def circular_mean_degrees(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if not len(values):
        return None
    radians = np.deg2rad(values)
    sine, cosine = np.sin(radians).mean(), np.cos(radians).mean()
    if np.hypot(sine, cosine) < 1e-12:
        return None
    answer = float(np.rad2deg(np.arctan2(sine, cosine)) % 360)
    return 0.0 if np.isclose(answer, 360, rtol=0, atol=1e-10) else answer


def summarize_period(frame, start, end, local_timezone):
    subset = frame[(frame.timestamp >= start) & (frame.timestamp < end)]
    expected = int((end-start).total_seconds() // 600)
    params = {}
    for parameter, group in subset.groupby("parameter", sort=True):
        good = group[np.isfinite(group.value)]
        params[parameter] = {"expected_observations": expected, "returned_observations": len(group),
            "valid_observations": len(good), "missing_observations": expected-len(good),
            "completeness_fraction": len(good)/expected if expected else None,
            "unit": str(group.unit.iloc[0])}
    def values(parameter):
        s = subset[subset.parameter == parameter].value
        return s[np.isfinite(s)]
    gust = subset[(subset.parameter == "wg_10min") & np.isfinite(subset.value)]
    peaks = gust[gust.value == gust.value.max()] if len(gust) else gust
    peak_rows = []
    for _, row in peaks.iterrows():
        direction = subset[(subset.parameter == "wd_10min") & (subset.timestamp == row.timestamp)]
        direction_value = float(direction.value.iloc[0]) if len(direction) and np.isfinite(direction.value.iloc[0]) else None
        peak_rows.append({"timestamp_utc": row.timestamp.isoformat(),
            "timestamp_local": row.timestamp.tz_convert(local_timezone).isoformat(),
            "gust_m_s": float(row.value), "ordinary_wind_direction_same_timestamp_deg": direction_value,
            "gust_direction_deg": None})
    speed, temp = values("ws_10min"), values("t2m")
    return {"start_utc": start.isoformat(), "end_exclusive_utc": end.isoformat(),
        "maximum_gust_m_s": float(gust.value.max()) if len(gust) else None,
        "peak_gust_observations": peak_rows,
        "mean_wind_speed_m_s": float(speed.mean()) if len(speed) else None,
        "maximum_wind_speed_m_s": float(speed.max()) if len(speed) else None,
        "minimum_temperature_degC": float(temp.min()) if len(temp) else None,
        "maximum_temperature_degC": float(temp.max()) if len(temp) else None,
        "circular_mean_ordinary_wind_direction_deg": circular_mean_degrees(values("wd_10min")),
        "completeness": params}


def preprocess_weather(path, scenario, expected_station_id="101118"):
    validation = validate_weather(path, scenario)
    if not validation.valid:
        raise ValueError("Historical weather validation failed: " + "; ".join(validation.errors))
    frame = pd.read_csv(path, dtype={"station_id": str})
    if set(frame.station_id) != {str(expected_station_id)}:
        raise ValueError("Weather station does not match its verified provenance")
    if not {"latitude", "longitude"} <= set(frame.columns):
        raise ValueError("Verified station coordinates are required")
    points = frame[["latitude", "longitude"]].drop_duplicates()
    if len(points) != 1 or points.isna().any().any():
        raise ValueError("Station coordinates are missing or inconsistent")
    lat, lon = float(points.latitude.iloc[0]), float(points.longitude.iloc[0])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Station coordinates are outside geographic ranges")
    frame.timestamp = pd.to_datetime(frame.timestamp, utc=True)
    # validate_weather checks offsets; this conversion never silently accepts naive input.
    grid = pd.date_range(*scenario.weather_window_utc(), freq="10min", inclusive="left")
    for _, group in frame.groupby("parameter"):
        if set(group.timestamp) != set(grid):
            raise ValueError("The complete requested ten-minute time grid must be preserved")
    frame = frame.sort_values(["timestamp", "parameter"]).reset_index(drop=True)
    start, end = scenario.weather_window_utc()
    tz = ZoneInfo(scenario.timezone)
    event_start = datetime.combine(scenario.event_start, time.min, tz).astimezone(timezone.utc)
    event_end = datetime.combine(scenario.event_end+timedelta(days=1), time.min, tz).astimezone(timezone.utc)
    area = scenario.study_area
    x, y = Transformer.from_crs(4326, area.metric_crs, always_xy=True).transform(lon, lat)
    station = Point(x, y)
    study = area.geometry(area.metric_crs)
    summary = {"station_id": str(expected_station_id), "latitude": lat, "longitude": lon,
        "coordinate_crs": "EPSG:4326", "metric_crs": area.metric_crs,
        "distance_to_study_area_m": station.distance(study),
        "distance_to_study_centre_m": station.distance(study.centroid),
        "timezone": scenario.timezone, "rows": len(frame),
        "acquisition_period": summarize_period(frame, start, end, scenario.timezone),
        "event_period": summarize_period(frame, event_start, event_end, scenario.timezone),
        "parameter_definitions": {"wg_10min": "Maximum gust over preceding ten minutes, m/s",
            "ws_10min": "Ten-minute mean wind speed, m/s", "wd_10min": "Ten-minute ordinary wind direction, degrees",
            "t2m": "Air temperature, provider one-minute mean, degC", "snow_aws": "Snow depth, cm; missing values retained"},
        "limitations": ["Historical station observations are not forecasts or validated pre-event predictions.",
            "One station does not establish spatially uniform weather across roads or fabricated local variations.",
            "Ordinary wind direction at the same timestamp is not measured gust direction; gust direction remains null.",
            "Snow-depth NaN stays missing, not zero. Circular direction means are descriptive, not gust bearings."]}
    frame["timestamp_local"] = frame.timestamp.dt.tz_convert(scenario.timezone).map(lambda t: t.isoformat())
    frame.timestamp = frame.timestamp.map(lambda t: t.isoformat().replace("+00:00", "Z"))
    return frame, summary
