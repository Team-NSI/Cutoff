"""Preserve graph identities; identify conservative geometry-supported segments."""
import hashlib
import json
import math

import geopandas as gpd
import networkx as nx
from pyproj import Transformer
from shapely import normalize, transform
from shapely.geometry import LineString, Point
from shapely.geometry.base import BaseGeometry


def stable_id(prefix, values):
    content = json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return prefix + "_" + hashlib.sha256(content.encode()).hexdigest()[:24]


def identifier(value):
    return {"type": type(value).__name__, "value": str(value)}


def attribute(value):
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (list, dict, tuple)) else str(value)


def preprocess_nodes(graph, metric_crs="EPSG:3067"):
    project = Transformer.from_crs(graph.graph["crs"], metric_crs, always_xy=True).transform
    records = []
    for node_id, source in graph.nodes(data=True):
        x, y = float(source["x"]), float(source["y"])
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("Node coordinates must be finite")
        easting, northing = project(x, y)
        records.append({"node_id": str(node_id), "node_id_type": type(node_id).__name__,
            "source_x": x, "source_y": y, "source_crs": str(graph.graph["crs"]),
            "easting": easting, "northing": northing, "source_dataset_id": "osm_roads",
            "geometry": Point(easting, northing)})
    return gpd.GeoDataFrame(records, crs=metric_crs).sort_values(["node_id_type", "node_id"]).reset_index(drop=True)


def preprocess_roads(graph, area):
    if not isinstance(graph, nx.MultiDiGraph) or not graph.graph.get("crs"):
        raise ValueError("A directed MultiDiGraph with declared CRS is required")
    project = Transformer.from_crs(graph.graph["crs"], area.metric_crs, always_xy=True).transform
    study = area.geometry(area.metric_crs)
    records = []
    for u, v, key, source in graph.edges(keys=True, data=True):
        first, last = graph.nodes[u], graph.nodes[v]
        endpoints = [(float(first["x"]), float(first["y"])), (float(last["x"]), float(last["y"]))]
        if not all(math.isfinite(c) for point in endpoints for c in point):
            raise ValueError("Road endpoint coordinates are non-finite")
        geometry = source.get("geometry")
        missing = geometry is None
        usable = isinstance(geometry, BaseGeometry) and geometry.geom_type == "LineString" and not geometry.is_empty and geometry.is_valid and geometry.length > 0
        origin = "source_geometry"
        if not usable:
            geometry = LineString(endpoints)
            origin = "endpoint_line_missing_geometry" if missing else "endpoint_line_invalid_geometry"
        geometry = transform(geometry, project, interleaved=False)
        a, b = Point(*project(*endpoints[0])), Point(*project(*endpoints[1]))
        if geometry.is_empty or not geometry.is_valid or geometry.length <= 0:
            raise ValueError("An edge has no usable source or endpoint-derived geometry")
        # Orient from u toward v without changing the underlying line.
        reversed_geometry = Point(geometry.coords[-1]).distance(a) < Point(geometry.coords[0]).distance(a)
        if reversed_geometry:
            geometry = LineString(list(geometry.coords)[::-1])
        endpoint_error = max(Point(geometry.coords[0]).distance(a), Point(geometry.coords[-1]).distance(b))
        if endpoint_error > 1:
            raise ValueError("Stored road geometry endpoints do not match its graph nodes within one metre")
        edge_id = stable_id("edge", [identifier(u), identifier(v), identifier(key)])
        osmid = source.get("osmid")
        osm_identity = sorted(str(x) for x in osmid) if isinstance(osmid, list) else [str(osmid)]
        # Exact normalized metric geometry + endpoint identities + OSM identity.
        # Opposite graph directions can share a physical reference; edges remain intact.
        physical = stable_id("segment", [sorted([identifier(u), identifier(v)], key=lambda x: json.dumps(x)),
                            osm_identity, normalize(geometry).wkb_hex]) if osmid is not None else edge_id
        dx, dy = b.x - a.x, b.y - a.y
        bearing = math.degrees(math.atan2(dx, dy)) % 360 if math.hypot(dx, dy) > 1e-6 else None
        record = {"edge_id": edge_id, "physical_segment_id": physical,
            "u": str(u), "v": str(v), "key": str(key), "u_type": type(u).__name__,
            "v_type": type(v).__name__, "key_type": type(key).__name__,
            "source_osmid": attribute(osmid), "geometry_origin": origin,
            "source_geometry_missing": missing, "source_geometry_invalid": not missing and not usable,
            "geometry_reversed_to_match_nodes": reversed_geometry, "endpoint_error_m": endpoint_error,
            "metric_length_m": float(geometry.length), "source_length_m": float(source["length"]) if source.get("length") is not None else None,
            "bearing_deg_from_north": bearing, "axis_orientation_deg": bearing % 180 if bearing is not None else None,
            "intersects_study_area": geometry.intersects(study), "length_in_study_m": geometry.intersection(study).length,
            "source_dataset_id": "osm_roads", "geometry": geometry}
        for field in ("highway", "name", "bridge", "tunnel", "access", "oneway"):
            record[field] = attribute(source.get(field))
        records.append(record)
    edges = gpd.GeoDataFrame(records, crs=area.metric_crs).sort_values("edge_id").reset_index(drop=True)
    if len(edges) != graph.number_of_edges() or not edges.edge_id.is_unique:
        raise ValueError("Directed edge identities were lost or duplicated")
    segments = edges.drop_duplicates("physical_segment_id").copy()
    counts = edges.groupby("physical_segment_id").size()
    segments["directed_edge_count"] = segments.physical_segment_id.map(counts)
    segments = segments[["physical_segment_id", "directed_edge_count", "metric_length_m", "length_in_study_m", "geometry"]].reset_index(drop=True)
    report = {"nodes": graph.number_of_nodes(), "directed_edges": len(edges), "physical_segments": len(segments),
        "weakly_connected_components": nx.number_weakly_connected_components(graph),
        "source_geometry_missing_edges": int(edges.source_geometry_missing.sum()),
        "source_geometry_invalid_edges": int(edges.source_geometry_invalid.sum()),
        "endpoint_derived_edges": int((edges.geometry_origin != "source_geometry").sum()),
        "directed_geometry_length_m": float(edges.metric_length_m.sum()),
        "physical_geometry_length_m": float(segments.metric_length_m.sum()),
        "physical_length_within_study_m": float(segments.length_in_study_m.sum()),
        "limitation": "Physical references merge only matching OSM identities, endpoints and exact normalized geometry; they are not a complete surveyed asset inventory. Bearings are endpoint-chord directions; closed loops have null bearing."}
    return edges, segments, report
