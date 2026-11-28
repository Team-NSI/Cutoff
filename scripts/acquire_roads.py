"""Reuse verified local OSMnx files before attempting a small cached acquisition."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import socket

import osmnx as ox

from backend.app.config import get_settings
from backend.app.geospatial.study_area import load_scenario
from backend.app.geospatial.validation import validate_file
from backend.app.schemas.dataset import Dataset
from backend.app.services.dataset_service import DatasetService
from backend.app.services.acquisition import copy_preserving


OSM_LIMITATIONS = [
    "Present-day OSM snapshot is not necessarily identical to the December 2025 road network.",
    "Small development network, not all of Pirkkala or Pirkanmaa.",
    "Baseline disconnected components are not evidence of storm damage.",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=Path.home() / "cutoff-data-test")
    parser.add_argument("--offline", action="store_true", help="Never request a new network")
    args = parser.parse_args()
    service = DatasetService(get_settings())
    area = load_scenario(service.root / "data/scenarios/hannes_2025.json").study_area
    target = service.root / "data/processed/roads"
    graph_path = target / "roads.graphml"
    cache_dir = service.root / "data/raw/roads/cache"
    target.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    provenance = {}
    acquired_now = False
    # A valid project copy wins, followed by the previous local experiment.
    candidates = [graph_path, args.source_dir / "roads.graphml"]
    graph = None
    for candidate in candidates:
        if candidate.is_file():
            report = validate_file(candidate, "graph", area)
            if report.valid:
                graph = ox.load_graphml(candidate)
                if candidate != graph_path:
                    copy_preserving(candidate, graph_path)
                    provenance = {"origin": "previous local cutoff-data-test experiment",
                                  "original_acquisition_timestamp": None,
                                  "graph_created_date_as_stored": graph.graph.get("created_date"),
                                  "created_date_timezone": None}
                break
    if graph is not None:
        for cached in (args.source_dir / "cache").glob("*.json"):
            # Preserve actual Overpass responses, not arbitrary unrelated JSON files.
            payload = json.loads(cached.read_text())
            if "elements" in payload and "osm3s" in payload:
                copy_preserving(cached, cache_dir / cached.name)
    else:
        if args.offline:
            raise SystemExit("No valid cached network; offline acquisition stopped")
        ox.settings.use_cache = True
        ox.settings.cache_folder = cache_dir
        ox.settings.requests_timeout = 30
        # OSMnx recursively retries 429/504 responses. Bound them at the transport
        # boundary to a single attempt by converting retry statuses to exceptions.
        import requests
        from unittest.mock import patch
        original_post = requests.post
        def bounded_post(*positional, **kwargs):
            response = original_post(*positional, **kwargs)
            response.raise_for_status()
            return response
        ox.settings.overpass_rate_limit = False
        socket.setdefaulttimeout(30)
        try:
            with patch("requests.post", bounded_post):
                graph = ox.graph_from_point(
                    (area.centre_latitude, area.centre_longitude), dist=area.radius_metres,
                    dist_type="bbox", network_type="drive", simplify=False,
                    retain_all=True, truncate_by_edge=True,
                )
            ox.save_graphml(graph, graph_path)
            acquired_now = True
            provenance = {"origin": "OSMnx graph_from_point", "network_type": "drive",
                          "simplify": False, "retain_all": True, "dist_type": "bbox",
                          "radius_metres": area.radius_metres}
        except Exception as exc:
            entry = service.get("osm_roads")
            if entry:
                service.update("osm_roads", status="unavailable",
                               validation_errors=[f"Road acquisition failed ({type(exc).__name__}); retries stopped"])
            raise SystemExit("Road acquisition failed; no further network attempts") from exc
    graph_report = validate_file(graph_path, "graph", area)
    if not graph_report.valid:
        raise SystemExit("Acquired graph is invalid: " + "; ".join(graph_report.errors))
    now = datetime.now(timezone.utc)
    for cached in cache_dir.glob("*.json"):
        payload = json.loads(cached.read_text())
        entry = Dataset(dataset_id="osm_raw_" + cached.stem, name="Original cached Overpass response",
                        provider="OpenStreetMap contributors", source_url="https://www.openstreetmap.org/",
                        acquisition_method="Local cache import or cached OSMnx provider response",
                        local_path=cached.relative_to(service.root).as_posix(), file_format="json",
                        data_category="real", status="downloaded", acquisition_timestamp=None,
                        representation="source", license="ODbL-1.0", attribution="© OpenStreetMap contributors",
                        provenance={"timestamp_osm_base": payload.get("osm3s", {}).get("timestamp_osm_base"),
                                    "graph_node_ids_present_in_response": set(graph.nodes).issubset(
                                        {e["id"] for e in payload["elements"] if e["type"] == "node"}),
                                    "imported_at": now.isoformat()},
                        limitations=["Original request geometry/options and retrieval timestamp are unknown for imported cache."])
        service.register(entry.model_copy(update=service.fingerprint(entry)))
    entry = service.get("osm_roads")
    base = entry.model_dump() if entry else dict(dataset_id="osm_roads", name="OSM driving road graph", data_category="real")
    old_provenance = base.get("provenance", {})
    service.register(Dataset.model_validate({**base, "status": "downloaded",
        "provider": "OpenStreetMap contributors", "source_url": "https://osmnx.readthedocs.io/",
        "local_path": graph_path.relative_to(service.root).as_posix(), "file_format": "graphml",
        "representation": "derived", "license": "ODbL-1.0", "attribution": "© OpenStreetMap contributors",
        "acquisition_method": "Verified local import or bounded OSMnx download",
        "acquisition_timestamp": now if acquired_now else base.get("acquisition_timestamp"),
        "spatial_coverage": "Verified intersection with Pirkkala 1000 m development area; original query options unknown for imports",
        "provenance": {**old_provenance, **provenance, "imported_or_checked_at": now.isoformat()},
        "limitations": list(dict.fromkeys(OSM_LIMITATIONS + graph_report.limitations))}))
    service.record_validation("osm_roads", graph_report)
    geojson_path = target / "roads.geojson"
    previous_geojson = args.source_dir / "roads.geojson"
    if not geojson_path.exists():
        # Export from the verified graph to guarantee u/v/key and direction match.
        edges = ox.graph_to_gdfs(graph, nodes=False).reset_index()
        # OGR cannot serialize mixed lists/scalars uniformly; encode list attributes.
        for col in edges.columns:
            if col != "geometry":
                edges[col] = edges[col].map(lambda v: json.dumps(v) if isinstance(v, (list, dict)) else v)
        edges.to_crs("EPSG:4326").to_file(geojson_path, driver="GeoJSON")
    if previous_geojson.exists():
        original_dir = service.root / "data/processed/roads/imported"
        copy_preserving(previous_geojson, original_dir / "roads.geojson")
        original_path = original_dir / "roads.geojson"
        original_entry = Dataset(dataset_id="osm_roads_geojson_import", name="Previous experiment edge GeoJSON",
            provider="OpenStreetMap contributors", source_url="https://osmnx.readthedocs.io/",
            local_path=original_path.relative_to(service.root).as_posix(), file_format="geojson",
            data_category="real", status="downloaded", representation="derived",
            acquisition_method="Unmodified local experiment import", license="ODbL-1.0",
            attribution="© OpenStreetMap contributors", limitations=OSM_LIMITATIONS,
            provenance={"origin": "previous local cutoff-data-test experiment", "imported_at": now.isoformat()})
        service.register(original_entry)
        service.record_validation(original_entry.dataset_id, validate_file(original_path, "vector", area))
    exported = Dataset(dataset_id="osm_roads_geojson", name="Road graph edge map export",
                       provider="OpenStreetMap contributors", source_url="https://osmnx.readthedocs.io/",
                       description="Derived edge geometry map, not a replacement for the directed graph",
                       local_path=geojson_path.relative_to(service.root).as_posix(), file_format="geojson",
                       data_category="real", status="downloaded", representation="derived",
                       acquisition_method="Exported from verified project GraphML without further simplification",
                       license="ODbL-1.0", attribution="© OpenStreetMap contributors",
                       provenance={"parent_dataset_id": "osm_roads"}, limitations=OSM_LIMITATIONS)
    service.register(exported)
    service.record_validation(exported.dataset_id, validate_file(geojson_path, "vector", area))
    print(json.dumps(graph_report.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
