"""Historical FMI observations with discovery, cached source XML, and CSV import."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import xml.etree.ElementTree as ET

import pandas as pd
from pyproj import Transformer

from backend.app.config import get_settings
from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.validation import CORE_WEATHER, validate_file
from backend.app.schemas.dataset import Dataset
from backend.app.services.acquisition import CachedHTTP
from backend.app.services.dataset_service import DatasetService

WFS = "https://opendata.fmi.fi/wfs"
QUERY = "fmi::observations::weather::timevaluepair"
NS = {"wfs": "http://www.opengis.net/wfs/2.0", "om": "http://www.opengis.net/om/2.0",
      "omso": "http://inspire.ec.europa.eu/schemas/omso/3.0", "gml": "http://www.opengis.net/gml/3.2",
      "wml": "http://www.opengis.net/waterml/2.0", "xlink": "http://www.w3.org/1999/xlink"}
HREF = "{" + NS["xlink"] + "}href"


def observations(content: bytes, units: dict) -> list[dict]:
    """Read WaterML point series and provider station metadata, not forecast data."""
    root = ET.fromstring(content)
    rows = []
    for obs in root.findall(".//omso:PointTimeSeriesObservation", NS):
        prop = obs.find("om:observedProperty", NS)
        if prop is None:
            continue
        parameter = parse_qs(urlparse(prop.attrib[HREF]).query)["param"][0]
        identifiers = obs.findall(".//gml:identifier", NS)
        station = next((i.text for i in identifiers if i.attrib.get("codeSpace", "").endswith("/fmisid")), None)
        point = obs.find(".//gml:Point", NS)
        latitude = longitude = None
        source_crs = None
        if point is not None:
            pos = point.find("gml:pos", NS)
            source_crs = point.attrib.get("srsName")
            if pos is not None and source_crs:
                first, second = map(float, pos.text.split())
                # FMI GML uses authority axis order (lat/lon for 4258/4326).
                transformer = Transformer.from_crs(source_crs, "EPSG:4326", always_xy=False)
                latitude, longitude = transformer.transform(first, second)
        for pair in obs.findall(".//wml:MeasurementTVP", NS):
            rows.append({"timestamp": pair.findtext("wml:time", namespaces=NS),
                         "station_id": station, "parameter": parameter,
                         "value": pair.findtext("wml:value", namespaces=NS),
                         "unit": units.get(parameter), "latitude": latitude,
                         "longitude": longitude, "source_coordinate_crs": source_crs})
    return rows


def parameter_units(content: bytes) -> dict:
    root = ET.fromstring(content)
    units = {}
    for item in root.iter():
        if item.tag.rsplit("}", 1)[-1] == "ObservableProperty":
            # FMI SWE property definitions contain a local parameter id and uom.
            pid = item.attrib.get("{" + NS["gml"] + "}id")
            for element in item.iter():
                if element.tag.endswith("uom"):
                    units[pid] = element.attrib.get("uom") or element.attrib.get("code")
    return units


def preserve_csv(source: Path, destination: Path):
    content = source.read_bytes()
    if destination.exists() and destination.read_bytes() != content:
        raise ValueError("Raw import destination differs; refusing to overwrite")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        destination.write_bytes(content)


def normalize_csv(frame: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    """Explicit user mapping for wide FMI exports; no guessing of units or timezones."""
    zone = mapping["timezone"]
    dates = pd.to_datetime(dict(year=frame[mapping["year"]], month=frame[mapping["month"]],
                                day=frame[mapping["day"]]), errors="raise")
    times = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + frame[mapping["time"]].astype(str), errors="raise")
    timestamps = times.dt.tz_localize(zone, ambiguous="raise", nonexistent="raise").dt.tz_convert("UTC")
    tables = []
    for measurement in mapping["measurements"]:
        tables.append(pd.DataFrame({"timestamp": timestamps.map(lambda t: t.isoformat()),
            "station_id": str(mapping["station_id"]), "parameter": measurement["parameter"],
            "unit": measurement["unit"], "value": frame[measurement["column"]]}))
    return pd.concat(tables, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-csv", type=Path, help="Canonical long CSV with explicit timezone offsets and units")
    parser.add_argument("--column-map", type=Path, help="Explicit JSON mapping for wide FMI CSV exports")
    args = parser.parse_args()
    service = DatasetService(get_settings())
    scenario = load_scenario(service.root / "data/scenarios/hannes_2025.json")
    raw = service.root / "data/raw/fmi"
    processed = service.root / "data/processed/weather"
    raw.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    output = processed / "hannes_2025_observations.csv"
    units = {}
    provenance = {}
    try:
        if args.import_csv:
            imported = raw / "imports" / args.import_csv.name
            preserve_csv(args.import_csv, imported)
            frame = pd.read_csv(imported)
            if args.column_map:
                mapping_path = raw / "imports" / args.column_map.name
                preserve_csv(args.column_map, mapping_path)
                frame = normalize_csv(frame, json.loads(mapping_path.read_text()))
            # Preserve explicit source values and units, no inference or interpolation.
            provenance = {"raw_import": imported.relative_to(service.root).as_posix(),
                          "provider_station_metadata_verified": False}
        else:
            client = CachedHTTP(raw / "metadata")
            base = {"service": "WFS", "version": "2.0.0"}
            listed = client.get(WFS, {**base, "request": "ListStoredQueries"}, filename="stored_queries.xml")
            if QUERY not in {e.attrib.get("id") for e in ET.fromstring(listed).iter()}:
                raise ValueError("Required observation query is not advertised")
            description = client.get(WFS, {**base, "request": "DescribeStoredQueries", "storedquery_id": QUERY},
                                     filename="weather_query.xml")
            names = {e.attrib.get("name") for e in ET.fromstring(description).iter() if e.tag.endswith("Parameter")}
            if not {"fmisid", "bbox", "starttime", "endtime", "parameters", "timestep"} <= names:
                raise ValueError("Required query parameters are not advertised")
            # Discover station IDs and parameters in the historical period without assuming an ID.
            discovery = client.get(WFS, {**base, "request": "GetFeature", "storedquery_id": QUERY,
                "bbox": "23.55,61.38,23.72,61.48", "starttime": "2025-12-26T00:00:00Z",
                "endtime": "2025-12-26T00:00:00Z"}, filename="station_discovery.xml")
            root = ET.fromstring(discovery)
            station_ids = set()
            for obs in root.findall(".//omso:PointTimeSeriesObservation", NS):
                if any("Tampere-Pirkkala" in (e.text or "") for e in obs.findall(".//gml:name", NS)):
                    station_ids.update(e.text for e in obs.findall(".//gml:identifier", NS)
                                       if e.attrib.get("codeSpace", "").endswith("/fmisid"))
            if len(station_ids) != 1:
                raise ValueError("Could not uniquely verify the preferred historical airport station")
            station = next(iter(station_ids))
            available = {parse_qs(urlparse(e.attrib[HREF]).query)["param"][0]
                         for e in root.findall(".//om:observedProperty", NS)}
            selected = sorted((CORE_WEATHER | {"snow_aws"}) & available)
            metadata = client.get("https://opendata.fmi.fi/meta", {
                "observableProperty": "observation", "param": "t2m,ws_10min,wg_10min,wd_10min,snow_aws",
                "language": "eng"}, filename="weather_parameters.xml")
            units = parameter_units(metadata)
            if not selected or any(not units.get(p) for p in selected):
                raise ValueError("Parameter measurement units could not be verified")
            start, end = scenario.weather_window_utc()
            chunks = CachedHTTP(raw / "responses")
            rows = []
            current = start
            while current < end:
                stop = min(current + timedelta(days=1), end)
                content = chunks.get(WFS, {**base, "request": "GetFeature", "storedquery_id": QUERY,
                    "fmisid": station, "parameters": ",".join(selected), "timestep": 10,
                    "starttime": current.isoformat(), "endtime": (stop - timedelta(minutes=10)).isoformat()})
                rows.extend(observations(content, units))
                current = stop
            frame = pd.DataFrame(rows)
            provenance = {"stored_query": QUERY, "station_id": station, "requested_timestep_minutes": 10,
                          "parameter_metadata": "data/raw/fmi/metadata/weather_parameters.xml",
                          "station_metadata": "data/raw/fmi/metadata/station_discovery.xml",
                          "station_coordinate_axis_order": "FMI GML authority order; transformed to EPSG:4326",
                          "selected_parameters": selected}
        frame.to_csv(output, index=False)
        entry = service.get("fmi_weather")
        base_entry = entry.model_dump() if entry else {"dataset_id": "fmi_weather", "name": "Historical FMI observations", "data_category": "real"}
        service.register(Dataset.model_validate({**base_entry, "status": "downloaded",
            "local_path": output.relative_to(service.root).as_posix(), "file_format": "csv",
            "provider": "Finnish Meteorological Institute", "source_url": WFS,
            "acquisition_method": "Local CSV import" if args.import_csv else "Verified WFS historical observations",
            "representation": "derived", "acquisition_timestamp": datetime.now(timezone.utc),
            "observation_start": None, "observation_end": None,
            "units": units or None, "license": "CC-BY-4.0", "attribution": "Finnish Meteorological Institute",
            "provenance": provenance}))
        report = validate_file(output, "weather", scenario=scenario)
        # Only timestamps with explicit source offsets contribute to these bounds.
        service.update("fmi_weather",
            observation_start=report.details.get("observation_start"),
            observation_end=report.details.get("observation_end"))
        if report.details.get("station_ids"):
            service.update("fmi_weather", spatial_coverage="Observation station(s): " + ", ".join(report.details["station_ids"]))
        entry = service.record_validation("fmi_weather", report)
        for path in sorted(raw.rglob("*")):
            if not path.is_file() or path.name == ".gitkeep" or path.name.endswith(".request.json"):
                continue
            relative = path.relative_to(service.root).as_posix()
            sidecar = path.with_suffix(path.suffix + ".request.json")
            request_metadata = json.loads(sidecar.read_text()) if sidecar.exists() else {}
            source_url = request_metadata.get("url", WFS)
            if path.name == "weather_parameters.xml":
                source_url = "https://opendata.fmi.fi/meta?observableProperty=observation&param=t2m,ws_10min,wg_10min,wd_10min,snow_aws&language=eng"
            import hashlib
            identifier = "fmi_source_" + hashlib.sha256(relative.encode()).hexdigest()[:12]
            raw_entry = Dataset(dataset_id=identifier, name="FMI original response or CSV import",
                provider="Finnish Meteorological Institute", source_url=source_url,
                acquisition_method="Provider response cache or preserved local import",
                local_path=relative, file_format=path.suffix.lstrip("."), data_category="real",
                status="downloaded", representation="source", license="CC-BY-4.0",
                attribution="Finnish Meteorological Institute",
                acquisition_timestamp=request_metadata.get("retrieved_at"),
                provenance={"parent_dataset_id": "fmi_weather"},
                limitations=["Source evidence is retained; downloaded does not mean analysis-ready."])
            service.register(raw_entry.model_copy(update=service.fingerprint(raw_entry)))
        print(json.dumps(entry.model_dump(mode="json"), indent=2))
        if entry.status != "validated":
            raise SystemExit(1)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, ET.ParseError) as exc:
        # Includes requests errors (IOError); no invented observations or endless retries.
        existing = service.get("fmi_weather")
        if existing and existing.status != "validated":
            service.update("fmi_weather", status="unavailable",
                           validation_errors=[f"Weather acquisition failed ({type(exc).__name__}); use documented manual import"])
        raise SystemExit(f"Weather acquisition stopped ({type(exc).__name__}); see docs/DATA_SOURCES.md") from exc


if __name__ == "__main__":
    main()
