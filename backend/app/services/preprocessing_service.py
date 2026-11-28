"""Offline preprocessing, complete generation publication, and read-only status."""
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import tempfile

from backend.app.config import PROJECT_ROOT
from backend.app.schemas.dataset import Dataset, ValidationReport
from backend.app.schemas.preprocessing import PreprocessingConfig, load_preprocessing_config
from backend.app.services.dataset_service import DatasetService

ALGORITHM_VERSION = "phase4b-v1"
OUTPUT_IDS = ("road_features", "road_features_geojson", "population_cells", "population_cells_geojson",
              "hannes_observations", "hannes_weather_summary")


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, suffix=".tmp") as handle:
            temporary = Path(handle.name)
            json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def verify_inputs(service):
    inputs = {}
    for key in ("osm_roads", "tree_cover_density", "ghsl_population", "fmi_weather", "luke_forest"):
        entry = service.get(key)
        optional = key == "luke_forest"
        if entry is None or not entry.local_path or not service.resolve_path(entry.local_path).is_file() or entry.status != "validated":
            if optional:
                continue
            raise ValueError(f"Required input is unavailable or unvalidated: {key}")
        if entry.data_category != "real" or not entry.validation or not entry.validation.valid:
            raise ValueError(f"Application preprocessing requires validated real inputs: {key}")
        fingerprint = service.fingerprint(entry)
        if not entry.sha256_checksum or fingerprint["sha256_checksum"] != entry.sha256_checksum:
            raise ValueError(f"Source checksum mismatch: {key}")
        inputs[key] = entry
    return inputs


def algorithm_hashes():
    paths = ["backend/app/schemas/preprocessing.py", "backend/app/services/preprocessing_service.py",
        "backend/app/geospatial/study_area.py", "backend/app/geospatial/raster_io.py",
        "backend/app/geospatial/validation.py", "backend/app/geospatial/road_preprocessing.py",
        "backend/app/geospatial/forest_features.py", "backend/app/geospatial/population_preprocessing.py",
        "backend/app/geospatial/weather_preprocessing.py", "backend/app/geospatial/preprocessing_previews.py"]
    return {p: hashlib.sha256((PROJECT_ROOT/p).read_bytes()).hexdigest() for p in paths}


def fingerprint_run(inputs, config, scenario, extent, config_origin=None):
    identity = {"algorithm": ALGORITHM_VERSION, "code": algorithm_hashes(),
        "sources": {k: {"sha256": v.sha256_checksum, "version": v.product_version,
            "reference_year": v.reference_year, "units": v.units,
            "raster_product": v.provenance.get("raster_product"), "source_window": v.provenance.get("source_window")}
            for k, v in inputs.items()},
        "configuration": config.model_dump(mode="json"), "configuration_file": config_origin,
        "scenario": scenario.model_dump(mode="json"), "acquisition_extent": extent}
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:24], identity


def write_geojson(frame, path):
    # Python's float representation preserves native fractional cell counts.
    path.write_text(frame.to_json(drop_id=True, na="null") + "\n")


def validate_outputs(folder, area, expected_edges, expected_segments, expected_cells, expected_buffers,
                     expected_edge_ids=None, expected_population=None, expected_node_ids=None):
    import geopandas as gpd
    import numpy as np
    directed = gpd.read_file(folder/"roads/road_features.gpkg", layer="directed_edges")
    nodes = gpd.read_file(folder/"roads/road_features.gpkg", layer="nodes")
    physical = gpd.read_file(folder/"roads/road_features.gpkg", layer="physical_segments")
    buffers = gpd.read_file(folder/"roads/road_features.gpkg", layer="road_buffers")
    population = gpd.read_file(folder/"population/population_cells.gpkg", layer="population_cells")
    geo_roads = gpd.read_file(folder/"roads/road_features.geojson")
    geo_pop = gpd.read_file(folder/"population/population_cells.geojson")
    for frame, count, crs in ((directed, expected_edges, 3067), (physical, expected_segments, 3067),
                            (buffers, expected_segments*expected_buffers, 3067), (population, expected_cells, 3067),
                            (geo_roads, expected_edges, 4326), (geo_pop, expected_cells, 4326)):
        if len(frame) != count or frame.crs.to_epsg() != crs or frame.geometry.isna().any() or frame.geometry.is_empty.any() or not frame.geometry.is_valid.all():
            raise ValueError("An exported geographical layer failed count/CRS/geometry validation")
    if not directed.edge_id.is_unique or not population.cell_id.is_unique or not geo_pop.cell_id.is_unique:
        raise ValueError("Exported identities were duplicated")
    if directed[["u", "v", "key"]].duplicated().any():
        raise ValueError("Exported directed edge identities were duplicated")
    if expected_edge_ids is not None and set(directed.edge_id) != set(expected_edge_ids):
        raise ValueError("Exported edge identifiers differ from the source graph")
    if expected_node_ids is not None and (set(nodes.node_id) != set(expected_node_ids) or not nodes.node_id.is_unique):
        raise ValueError("Exported node identifiers were lost or duplicated")
    if nodes.crs.to_epsg() != 3067 or not nodes.geometry.is_valid.all() or nodes.geometry.is_empty.any():
        raise ValueError("Exported node geometry is invalid")
    if not (set(directed.u) | set(directed.v)) <= set(nodes.node_id):
        raise ValueError("Exported edges reference missing nodes")
    if buffers[["physical_segment_id", "buffer_metres"]].duplicated().any():
        raise ValueError("Exported sensitivity buffers were duplicated")
    for column in ("tree_mean", "tree_maximum", "tree_median"):
        values = directed[column].dropna()
        if not np.isfinite(values).all() or ((values < 0) | (values > 100)).any():
            raise ValueError("Exported tree-cover statistics are outside documented percentages")
    if directed.loc[~directed.height_available, ["height_mean", "height_maximum", "height_median"]].notna().any().any():
        raise ValueError("Unavailable height was filled instead of remaining null")
    for column in ("height_mean", "height_maximum", "height_median"):
        values = directed[column].dropna()
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Invalid exported height statistics")
    gpkg_values = population.sort_values("cell_id").population_estimate.to_numpy()
    geo_values = geo_pop.sort_values("cell_id").population_estimate.to_numpy()
    if expected_population is not None:
        if set(population.cell_id) != set(expected_population.cell_id):
            raise ValueError("Exported native cell identities changed")
        np.testing.assert_allclose(gpkg_values, expected_population.sort_values("cell_id").population_estimate.to_numpy(),
                                   rtol=0, atol=0, equal_nan=True)
    np.testing.assert_allclose(gpkg_values, geo_values, rtol=1e-14, atol=1e-12, equal_nan=True)
    return {"nodes": len(nodes), "directed_edges": len(directed), "physical_segments": len(physical), "buffer_features": len(buffers),
        "population_cells": len(population), "geojson_context_population_estimate": math.fsum(geo_pop.population_estimate.dropna().tolist()),
        "gpkg_context_population_estimate": math.fsum(population.population_estimate.dropna().tolist()),
        "geojson_population_delta": math.fsum(geo_pop.population_estimate.dropna().tolist())-math.fsum(population.population_estimate.dropna().tolist()),
        "all_geometries_valid": True, "identities_unique": True}


def publish_registry(service, report):
    from backend.app.geospatial.raster_io import sha256
    now = datetime.now(timezone.utc)
    registry = service.load()
    entries = []
    report_record = {"dataset_id": "preprocessing_report", "name": "Actual preprocessing report",
        "local_path": report["configuration"]["report_path"], "file_format": "json"}
    for output in report["outputs"] + [report_record]:
        path = service.resolve_path(output["local_path"])
        if not path.is_file() or (output.get("sha256_checksum") and sha256(path) != output["sha256_checksum"]):
            raise ValueError("Completed preprocessing output failed integrity verification")
        details = {"run_id": report["run_id"], "checks": report["output_validation"]}
        validation = ValidationReport(valid=True, checked_at=now, kind="preprocessing", details=details)
        key = output["dataset_id"]
        parents = (["osm_roads", "tree_cover_density"] + (["luke_forest"] if "luke_forest" in report["source_checksums"] else [])
            if key.startswith("road_features") else ["ghsl_population"] if key.startswith("population_cells")
            else ["fmi_weather"] if key in ("hannes_observations", "hannes_weather_summary") else list(report["source_checksums"]))
        licenses = list(dict.fromkeys(report["source_licenses"][k] for k in parents))
        entry = Dataset(dataset_id=output["dataset_id"], name=output["name"],
            description="Real-data preprocessing output; no hazard, disruption or isolated-population results",
            provider="CutOff Rehearse preprocessing of attributed real sources", local_path=output["local_path"],
            file_format=output["file_format"], crs=output.get("crs"), units=output.get("units"),
            data_category="real", representation="derived", status="validated", acquisition_timestamp=now,
            acquisition_method="Offline geospatial preprocessing", validation=validation,
            attribution="; ".join(dict.fromkeys(report["source_metadata"][k]["attribution"] for k in parents if report["source_metadata"][k]["attribution"])),
            license=licenses[0] if len(licenses) == 1 else "Combined source terms apply; see source licenses in provenance",
            limitations=report["limitations"], spatial_coverage="Original Pirkkala development study and explicit retained context",
            provenance={"run_id": report["run_id"], "source_dataset_ids": parents,
                "source_checksums": {k: report["source_checksums"][k] for k in parents},
                "pipeline_source_checksums": report["source_checksums"],
                "source_licenses": {k: report["source_licenses"][k] for k in parents},
                "source_metadata": {k: report["source_metadata"][k] for k in parents},
                "height_scale_dm_to_m": 0.1 if "luke_forest" in parents else None,
                "configuration": report["configuration"], "processed_at": report["processed_at"],
                "scenario_id": report["scenario_id"], "missing_data": report["missing_data"]})
        entries.append(entry.model_copy(update=service.fingerprint(entry)))
    # One atomic manifest replacement: no incomplete output is marked validated.
    ids = {entry.dataset_id for entry in entries}
    registry.datasets = [e for e in registry.datasets if e.dataset_id not in ids] + entries
    service.save(registry)


def run_preprocessing(settings, config):
    service = DatasetService(settings)
    for value in (config.output_dir, config.preview_dir, config.report_path, config.acquisition_extent_path):
        service.resolve_path(value)
    os.environ.setdefault("MPLCONFIGDIR", str(service.root/".cache/matplotlib"))
    os.environ.setdefault("XDG_CACHE_HOME", str(service.root/".cache"))
    from backend.app.geospatial.study_area import load_scenario
    scenario = load_scenario(service.root/f"data/scenarios/{config.scenario_id}.json")
    if scenario.scenario_id != config.scenario_id or scenario.study_area.metric_crs != config.metric_crs:
        raise ValueError("Preprocessing configuration does not match the scenario")
    extent = json.loads(service.resolve_path(config.acquisition_extent_path).read_text())
    if extent["margin_metres"] != config.acquisition_margin_metres or extent["crs"] != config.metric_crs:
        raise ValueError("Acquisition extent configuration mismatch")
    inputs = verify_inputs(service)
    config_file = service.resolve_path(settings.preprocessing_config_path.relative_to(service.root).as_posix())
    origin = {"local_path": config_file.relative_to(service.root).as_posix(),
              "sha256_checksum": hashlib.sha256(config_file.read_bytes()).hexdigest()}
    run_id, identity = fingerprint_run(inputs, config, scenario, extent, origin)
    parent = service.resolve_path(config.output_dir)/config.scenario_id
    final = parent/run_id
    parent.mkdir(parents=True, exist_ok=True)
    if (final/"run_report.json").exists():
        report = json.loads((final/"run_report.json").read_text())
        if report["run_id"] != run_id:
            raise ValueError("Existing generation does not match its input fingerprint")
        check_report_outputs(service, report)
        # Identical valid reruns are a no-op, preserving bytes and processing time.
        if preprocessing_status(settings).get("run_id") != run_id or not preprocessing_status(settings)["preprocessing_ready"]:
            atomic_json(service.resolve_path(config.report_path), report)
            publish_registry(service, report)
        return report, True
    if final.exists():
        raise ValueError("Incomplete generation exists; refusing to overwrite it")
    with tempfile.TemporaryDirectory(dir=parent, prefix=".staging-") as temporary:
        stage = Path(temporary)
        report = build_generation(service, inputs, scenario, config, extent, run_id, identity, stage, final)
        verify_again = verify_inputs(service)
        if {k: v.sha256_checksum for k, v in verify_again.items()} != report["source_checksums"]:
            raise ValueError("Sources changed during preprocessing")
        atomic_json(stage/"run_report.json", report)
        stage.rename(final)
    atomic_json(service.resolve_path(config.report_path), report)
    publish_registry(service, report)
    return report, False


def check_report_outputs(service, report):
    from backend.app.geospatial.raster_io import sha256
    for record in report["outputs"] + report["previews"]:
        path = service.resolve_path(record["local_path"])
        if not path.is_file() or sha256(path) != record["sha256_checksum"]:
            raise ValueError("A published preprocessing file is missing or changed")


def preprocessing_status(settings):
    service = DatasetService(settings)
    path = service.resolve_path(settings.preprocessing_config_path.relative_to(service.root).as_posix())
    if not path.is_file():
        return {"status": "not_run", "preprocessing_ready": False, "simulation_ready": False}
    config = load_preprocessing_config(path)
    report_path = service.resolve_path(config.report_path)
    if not report_path.is_file():
        return {"status": "not_run", "preprocessing_ready": False, "simulation_ready": False}
    report = json.loads(report_path.read_text())
    reasons = []
    if report["identity"]["configuration_file"]["sha256_checksum"] != hashlib.sha256(path.read_bytes()).hexdigest():
        reasons.append("Preprocessing configuration file differs from the published run")
    if report["identity"]["code"] != algorithm_hashes():
        reasons.append("Preprocessing implementation differs from the published run")
    if report["identity"]["scenario"] != json.loads((service.root/f"data/scenarios/{report['scenario_id']}.json").read_text()):
        reasons.append("Scenario differs from the published run")
    if report["identity"]["acquisition_extent"] != json.loads(service.resolve_path(config.acquisition_extent_path).read_text()):
        reasons.append("Acquisition extent differs from the published run")
    for key, checksum in report["source_checksums"].items():
        entry = service.get(key)
        if entry is None or entry.sha256_checksum != checksum or service.public_entry(entry)["status"] != "validated":
            reasons.append(f"Source is missing, changed or not currently validated: {key}")
    for record in report["outputs"]:
        entry = service.get(record["dataset_id"])
        if (entry is None or entry.provenance.get("run_id") != report["run_id"]
                or entry.local_path != record["local_path"] or entry.sha256_checksum != record["sha256_checksum"]
                or service.public_entry(entry)["status"] != "validated"):
            reasons.append(f"Derived output is missing, changed or not currently validated: {record['dataset_id']}")
    for record in report["previews"]:
        preview_path = service.resolve_path(record["local_path"])
        if not preview_path.is_file() or preview_path.stat().st_size != record["file_size_bytes"] or preview_path.stat().st_mtime_ns != record["file_mtime_ns"]:
            reasons.append("A preprocessing preview is missing or changed")
    report_entry = service.get("preprocessing_report")
    if report_entry is None or report_entry.provenance.get("run_id") != report["run_id"] or service.public_entry(report_entry)["status"] != "validated":
        reasons.append("The preprocessing report is not currently validated")
    return {"status": "stale" if reasons else "validated", "scenario_id": report["scenario_id"],
        "run_id": report["run_id"], "processed_at": report["processed_at"],
        "configuration": report["configuration"],
        "preprocessing_ready": not reasons, "simulation_ready": False,
        "report_path": config.report_path, "source_checksums": report["source_checksums"],
        "outputs": report["outputs"], "missing_data": report["missing_data"],
        "limitations": report["limitations"], "reasons": reasons}


def build_generation(service, inputs, scenario, config, extent, run_id, identity, stage, final):
    import geopandas as gpd
    import numpy as np
    import osmnx as ox
    import pandas as pd
    from shapely.geometry import box
    from backend.app.geospatial.raster_io import RasterProduct, sha256
    from backend.app.geospatial.road_preprocessing import preprocess_nodes, preprocess_roads
    from backend.app.geospatial.forest_features import NativeRaster, road_forest_features
    from backend.app.geospatial.population_preprocessing import preprocess_population
    from backend.app.geospatial.weather_preprocessing import preprocess_weather
    from backend.app.geospatial.preprocessing_previews import make_previews
    for folder in ("roads", "population", "weather"):
        (stage/folder).mkdir()
    area = scenario.study_area
    graph = ox.load_graphml(service.resolve_path(inputs["osm_roads"].local_path))
    edges, physical, road_report = preprocess_roads(graph, area)
    nodes = preprocess_nodes(graph, config.metric_crs)
    if not box(*extent["bounding_box"]).covers(area.geometry()) or not box(*extent["bounding_box"]).covers(physical.geometry.union_all().buffer(max(config.sensitivity_buffers_metres))):
        raise ValueError("Road sensitivity buffers exceed the documented acquisition extent")
    tree_entry = inputs["tree_cover_density"]
    tree = NativeRaster(service.resolve_path(tree_entry.local_path), RasterProduct.model_validate(tree_entry.provenance["raster_product"]))
    height = None
    if "luke_forest" in inputs:
        entry = inputs["luke_forest"]
        height = NativeRaster(service.resolve_path(entry.local_path), RasterProduct.model_validate(entry.provenance["raster_product"]))
    buffers = road_forest_features(physical, config.sensitivity_buffers_metres, tree, height)
    default = buffers[buffers.buffer_metres == config.road_buffer_metres].drop(columns="geometry")
    edges = edges.merge(default, on="physical_segment_id", how="left", validate="many_to_one")
    physical = physical.merge(default, on="physical_segment_id", how="left", validate="one_to_one")
    road_package = stage/"roads/road_features.gpkg"
    for name, frame in (("directed_edges", edges), ("nodes", nodes), ("physical_segments", physical), ("road_buffers", buffers)):
        frame.to_file(road_package, layer=name, driver="GPKG")
    write_geojson(edges.to_crs(config.geojson_crs), stage/"roads/road_features.geojson")
    population_entry = inputs["ghsl_population"]
    population, population_report = preprocess_population(service.resolve_path(population_entry.local_path),
        RasterProduct.model_validate(population_entry.provenance["raster_product"]), area,
        population_entry.provenance["source_window"], population_entry.provenance["archive_member"],
        config.compare_uniform_area_weighting)
    population.to_file(stage/"population/population_cells.gpkg", layer="population_cells", driver="GPKG")
    write_geojson(population.to_crs(config.geojson_crs), stage/"population/population_cells.geojson")
    weather_entry = inputs["fmi_weather"]
    station_id = weather_entry.provenance.get("station_id")
    if not station_id:
        raise ValueError("Verified weather station identifier is missing from provenance")
    weather, weather_report = preprocess_weather(service.resolve_path(weather_entry.local_path), scenario, station_id)
    weather.to_csv(stage/"weather/hannes_observations.csv", index=False)
    atomic_json(stage/"weather/hannes_weather_summary.json", weather_report)
    output_validation = validate_outputs(stage, area, len(edges), len(physical), len(population),
        len(config.sensitivity_buffers_metres), edges.edge_id.tolist(), population, [str(n) for n in graph.nodes])
    if output_validation["gpkg_context_population_estimate"] != population_report["source_context_population_estimate"]:
        raise ValueError("Exported population values do not conserve the source context total")
    # Reread the exported time series: validate actual bytes, not just an in-memory frame.
    _, reread_weather = preprocess_weather(stage/"weather/hannes_observations.csv", scenario, station_id)
    if reread_weather != weather_report:
        raise ValueError("Weather export changed the computed observations or summaries")
    make_previews(edges, physical, population, weather, area, config.road_buffer_metres, stage/"previews")
    preview_parent = service.resolve_path(config.preview_dir)
    preview_parent.mkdir(parents=True, exist_ok=True)
    preview_final = preview_parent/run_id
    if preview_final.exists():
        if any(not (preview_final/p.name).is_file() or sha256(preview_final/p.name) != sha256(p) for p in (stage/"previews").glob("*.png")):
            raise ValueError("Existing preview generation differs; refusing to overwrite")
    else:
        with tempfile.TemporaryDirectory(dir=preview_parent, prefix=".preview-") as temp:
            dest = Path(temp)/"complete"
            shutil.copytree(stage/"previews", dest)
            dest.rename(preview_final)
    preview_records = [{"local_path": (preview_final/p.name).relative_to(service.root).as_posix(),
        "sha256_checksum": sha256(p), "file_size_bytes": (preview_final/p.name).stat().st_size,
        "file_mtime_ns": (preview_final/p.name).stat().st_mtime_ns} for p in sorted((stage/"previews").glob("*.png"))]
    # Keep one canonical preview copy under results, not another copy in the generation.
    shutil.rmtree(stage/"previews")
    specifications = [
        ("road_features", "Integrated real road features", "roads/road_features.gpkg", "gpkg", config.metric_crs, {"metric_length_m": "m", "tree_mean": "%", "height_mean": "m"}),
        ("road_features_geojson", "Road features for map use", "roads/road_features.geojson", "geojson", config.geojson_crs, {"metric_length_m": "m", "tree_mean": "%", "height_mean": "m"}),
        ("population_cells", "Native population cells with projected geometry", "population/population_cells.gpkg", "gpkg", config.metric_crs, {"population_estimate": "people/native cell"}),
        ("population_cells_geojson", "Population cell map geometry", "population/population_cells.geojson", "geojson", config.geojson_crs, {"population_estimate": "people/native cell"}),
        ("hannes_observations", "Complete historical FMI observations", "weather/hannes_observations.csv", "csv", None, weather_entry.units),
        ("hannes_weather_summary", "Descriptive historical weather summaries", "weather/hannes_weather_summary.json", "json", None, {"wind": "m/s", "temperature": "degC", "distance": "m"})]
    outputs = [{"dataset_id": key, "name": name, "local_path": (final/path).relative_to(service.root).as_posix(),
        "file_format": format_, "crs": crs, "units": units, "sha256_checksum": sha256(stage/path),
        "file_size_bytes": (stage/path).stat().st_size} for key, name, path, format_, crs, units in specifications]
    sensitivity = {}
    for width, group in buffers.groupby("buffer_metres"):
        sensitivity[str(width)] = {"physical_segments": len(group),
            "tree_available_segments": int(group.tree_available.sum()),
            "tree_mean_of_segment_means_pct": float(group.tree_mean.mean()) if group.tree_mean.notna().any() else None,
            "tree_maximum_pct": float(group.tree_maximum.max()) if group.tree_maximum.notna().any() else None,
            "minimum_tree_valid_fraction": float(group.tree_valid_fraction.min()) if group.tree_valid_fraction.notna().any() else None,
            "tree_partial_coverage_segments": int(group.tree_partial_coverage.sum()),
            "height_available_segments": int(group.height_available.sum()),
            "height_unavailable_segments": int((~group.height_available).sum()),
            "height_mean_of_available_segment_means_m": float(group.height_mean.mean()) if group.height_mean.notna().any() else None,
            "height_maximum_m": float(group.height_maximum.max()) if group.height_maximum.notna().any() else None,
            "height_availability_categories": {str(k): int(v) for k, v in group.height_availability.value_counts().items()}}
    missing = {"height_source_available": height is not None,
        "road_segments_without_height_default_buffer": sensitivity[str(config.road_buffer_metres)]["height_unavailable_segments"],
        "height_exclusion_meanings": {"32766": "Unavailable estimate (e.g. cloud-obscured input)",
            "32767": "Outside eligible forestry land or outside Finland; no reliable separation of water, built-up or other land from this code alone"},
        "height_exclusion_counts_default_buffer": {name: int(default[name].sum()) if default[name].notna().any() else None for name in (
            "height_unavailable_estimate_32766_count", "height_excluded_land_or_outside_32767_count", "height_other_invalid_count",
            "missing_height_centres_with_valid_tree_sample", "missing_height_centres_with_positive_tree_cover")},
        "height_tree_comparison": "Tree values sampled at excluded height-cell centres. Different products/years/grids and forestry definitions prevent inferring missing heights from positive tree cover.",
        "snow_depth_missing_observations": weather_report["acquisition_period"]["completeness"].get("snow_aws", {}).get("missing_observations"),
        "population_missing_context_cells": population_report["missing_context_cells"]}
    return {"scenario_id": scenario.scenario_id, "run_id": run_id,
        "processed_at": datetime.now(timezone.utc).isoformat(), "preprocessing_ready": True, "simulation_ready": False,
        "algorithm_version": ALGORITHM_VERSION, "identity": identity, "configuration": config.model_dump(mode="json"),
        "source_checksums": {k: v.sha256_checksum for k, v in inputs.items()},
        "source_attribution": list(dict.fromkeys(v.attribution for v in inputs.values() if v.attribution)),
        "source_licenses": {k: v.license for k, v in inputs.items()},
        "source_metadata": {k: {"reference_year": v.reference_year, "product_version": v.product_version,
            "units": v.units, "provider": v.provider, "attribution": v.attribution,
            "source_url": str(v.source_url) if v.source_url else None}
            for k, v in inputs.items()},
        "roads": road_report, "forest_sensitivity": sensitivity, "population": population_report,
        "weather": weather_report, "missing_data": missing, "output_validation": output_validation,
        "outputs": outputs, "previews": preview_records,
        "limitations": [road_report["limitation"], population_report["limitation"],
            "Buffer widths 25/50/100 m are engineering assumptions, not validated failure thresholds.",
            "Native raster cell centres determine zonal inclusion; no raster resampling or fractional pixels for forest statistics.",
            "Buffer samples overlap; their counts and unweighted segment means are not unique forest-area or regional estimates.",
            "Stand-height exclusions remain null. Code 32767 cannot distinguish non-forest, water, built-up or outside-country conditions.",
            "Comparisons combine TCD 2018, GHSL 2020, Luke 2023, OSM 2026 and historical FMI 2025 observations.",
            "Population area weighting is a uniform-within-cell sensitivity assumption, not exact observed spatial allocation.",
            "Weather stays in a separate station time series; ordinary direction is not gust direction.",
            "No hazard/exposure scoring, network disruption, isolated population or AI recommendations have been implemented."]}
