"""Temporary synthetic unit fixtures only; no provider calls or real registry writes."""
import json
import math
from datetime import date, datetime, timezone
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
from pydantic import ValidationError
from pyproj import Transformer
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString, box

from backend.app.config import Settings
from backend.app.geospatial.forest_features import NativeRaster, road_forest_features, zonal_statistics
from backend.app.geospatial.population_preprocessing import preprocess_population
from backend.app.geospatial.raster_io import RasterProduct, sha256
from backend.app.geospatial.road_preprocessing import preprocess_roads
from backend.app.geospatial.study_area import Scenario, StudyArea
from backend.app.geospatial.weather_preprocessing import circular_mean_degrees, preprocess_weather
from backend.app.schemas.dataset import Dataset, DatasetRegistry, ValidationReport
from backend.app.schemas.preprocessing import PreprocessingConfig
from backend.app.services.dataset_service import DatasetService
from backend.app.services.preprocessing_service import atomic_json, fingerprint_run, run_preprocessing, algorithm_hashes


@pytest.fixture
def area():
    lon, lat = Transformer.from_crs(3067, 4326, always_xy=True).transform(320020, 6819980)
    return StudyArea(centre_latitude=lat, centre_longitude=lon, radius_metres=10)


def product(kind="tree"):
    return RasterProduct(dataset_id="synthetic_unit_"+kind, name="Synthetic unit fixture", version="test",
        reference_year=2020, provider="Unit fixture", source_url="https://example.test/fixture.tif",
        documentation_urls=["https://example.test/test-only"], units={"tree":"%", "height":"dm", "population":"people/cell"}[kind],
        quantity="Synthetic fixture for isolated unit testing only", crs="EPSG:3067", resolution=10,
        minimum=0, maximum=100 if kind=="tree" else None,
        excluded_values={"tree":[254,255], "height":[32766,32767], "population":[-200]}[kind],
        license="Isolated fixture only", attribution="Synthetic unit test")


def raster(path, values, nodata):
    with rasterio.open(path,"w",driver="GTiff",count=1,height=values.shape[0],width=values.shape[1],
        dtype=values.dtype,crs=3067,transform=from_origin(320000,6820000,10,10),nodata=nodata) as dst:
        dst.write(values,1)


def graph_fixture():
    graph=nx.MultiDiGraph(crs="EPSG:3067")
    graph.add_node(1,x=320000,y=6819980)
    graph.add_node(2,x=320040,y=6819980)
    graph.add_edge(1,2,key=0,osmid=1,length=40,highway="synthetic-test",geometry=LineString([(320000,6819980),(320040,6819980)]))
    graph.add_edge(2,1,key=0,osmid=1,length=40,highway="synthetic-test",geometry=LineString([(320040,6819980),(320000,6819980)]))
    graph.add_edge(1,2,key=1,osmid=2,length=41,highway="synthetic-test")
    return graph


def test_road_id_preservation_and_physical_deduplication(area):
    graph=graph_fixture()
    edges,physical,report=preprocess_roads(graph,area)
    assert len(edges)==3 and len(physical)==2
    assert edges.edge_id.is_unique
    assert set(zip(edges.u,edges.v,edges.key))=={("1","2","0"),("2","1","0"),("1","2","1")}
    assert set(edges.source_length_m)=={40,41}
    assert report["directed_geometry_length_m"]==pytest.approx(120)
    assert report["physical_geometry_length_m"]==pytest.approx(80)
    assert report["endpoint_derived_edges"]==1
    assert len(graph.edges)==3 and "geometry" not in graph[1][2][1]
    assert set(edges.bearing_deg_from_north)=={90,270}
    repeated=preprocess_roads(graph,area)[0]
    assert edges.edge_id.tolist()==repeated.edge_id.tolist()
    assert edges.physical_segment_id.tolist()==repeated.physical_segment_id.tolist()


def test_invalid_geometry_explicitly_derived(area):
    graph=graph_fixture()
    graph[1][2][0]["geometry"]=LineString()
    edges,_,report=preprocess_roads(graph,area)
    assert report["source_geometry_invalid_edges"]==1
    assert "endpoint_line_invalid_geometry" in set(edges.geometry_origin)


def test_road_crs_and_disconnected_components_preserved():
    area=StudyArea()
    graph=nx.MultiDiGraph(crs="EPSG:4326")
    graph.add_node(1,x=23.645,y=61.465)
    graph.add_node(2,x=23.646,y=61.465)
    graph.add_node(3,x=23.644,y=61.464)
    graph.add_edge(1,2,key=3,osmid=10,length=53,highway="synthetic-test")
    edges,_,report=preprocess_roads(graph,area)
    assert edges.crs.to_epsg()==3067
    assert 50 < edges.metric_length_m.iloc[0] < 60
    assert report["nodes"]==3 and report["weakly_connected_components"]==2
    assert edges.to_crs(4326).total_bounds[0]==pytest.approx(23.645)


def test_native_zonal_zero_nodata_and_height_conversion(tmp_path):
    tree_path,height_path=tmp_path/"tree.tif",tmp_path/"height.tif"
    raster(tree_path,np.array([[0,40],[254,240]],dtype="uint16"),240)
    raster(height_path,np.array([[0,200],[32766,32767]],dtype="uint16"),32767)
    tree,height=NativeRaster(tree_path,product()),NativeRaster(height_path,product("height"))
    geometry=box(320000,6819980,320020,6820000)
    stats,_=zonal_statistics(tree,geometry,3067)
    assert stats["valid_pixel_count"]==2 and stats["excluded_pixel_count"]==2
    assert stats["mean"]==20 and stats["maximum"]==40 and stats["median"]==20
    assert stats["valid_fraction"]==.5
    heights,_=zonal_statistics(height,geometry,3067,scale=.1)
    assert heights["mean"]==10 and heights["maximum"]==20
    empty,_=zonal_statistics(height,box(320000,6819980,320020,6819990),3067,scale=.1)
    assert not empty["available"] and empty["mean"] is None
    partial,_=zonal_statistics(tree,box(319990,6819980,320020,6820000),3067)
    assert partial["outside_footprint_pixel_count"]==2
    assert partial["footprint_fraction"]==pytest.approx(2/3)


def test_metric_buffers_and_optional_height_are_explicit(tmp_path):
    path=tmp_path/"tree.tif"
    raster(path,np.zeros((4,4),dtype="uint8"),240)
    tree=NativeRaster(path,product())
    segments=gpd.GeoDataFrame({"physical_segment_id":["synthetic"]},geometry=[LineString([(320010,6819980),(320030,6819980)])],crs=3067)
    features=road_forest_features(segments,[25,50,100],tree,None)
    assert features.buffer_metres.tolist()==[25,50,100]
    assert features.height_availability.tolist()==["unavailable"]*3
    assert features.height_mean.isna().all()
    assert features.geometry.iloc[0].area==pytest.approx(20*50+math.pi*25**2,rel=.002)
    assert features.tree_mean.tolist()==[0,0,0]


def test_height_exclusions_remain_distinct(tmp_path):
    tree_path,height_path=tmp_path/"tree.tif",tmp_path/"height.tif"
    raster(tree_path,np.full((4,4),40,dtype="uint16"),240)
    data=np.full((4,4),32767,dtype="uint16");data[0,0]=32766
    raster(height_path,data,32767)
    segments=gpd.GeoDataFrame({"physical_segment_id":["synthetic"]},geometry=[LineString([(320010,6819980),(320030,6819980)])],crs=3067)
    row=road_forest_features(segments,[25],NativeRaster(tree_path,product()),NativeRaster(height_path,product("height"))).iloc[0]
    assert row.height_unavailable_estimate_32766_count==1
    assert row.height_excluded_land_or_outside_32767_count==15
    assert row.height_mean is None and row.height_availability=="unavailable"
    assert row.missing_height_centres_with_positive_tree_cover==16


def test_population_native_ids_fractional_values_boundary_and_conservation(tmp_path,area):
    path=tmp_path/"population.tif"
    data=np.array([[0,1.25,2.5,0],[1,2,3,4],[5,6,7,8],[-200,9,10,11]],dtype="float64")
    raster(path,data,-200)
    cells,report=preprocess_population(path,product("population"),area,[100,200,4,4],"synthetic_native_tile")
    assert len(cells)==16 and cells.cell_id.is_unique
    assert cells.source_row.min()==200 and cells.source_col.min()==100
    assert report["missing_context_cells"]==1
    assert report["source_context_population_estimate"]==pytest.approx(data[data>=0].sum())
    assert report["crs_transformation_population_delta"]==0
    assert report["boundary_intersecting_cells"] > 0
    assert report["full_intersecting_cell_population_estimate"] >= report["uniform_area_weighted_population_estimate"]
    assert "Uniform" in report["area_weighting_assumption"]
    assert cells.population_estimate.iloc[1]==1.25
    assert cells.validity_status.iloc[0]=="valid_zero"
    again=preprocess_population(path,product("population"),area,[100,200,4,4],"synthetic_native_tile")[0]
    assert again.cell_id.tolist()==cells.cell_id.tolist()
    assert np.allclose(cells.population_estimate,again.population_estimate,equal_nan=True)
    assert cells.to_crs(4326).population_estimate.sum()==cells.population_estimate.sum()


def test_circular_direction_wrap_and_undefined_mean():
    assert circular_mean_degrees([350,10])==pytest.approx(0)
    assert circular_mean_degrees([359.999,359.999])==pytest.approx(359.999)
    assert circular_mean_degrees([90,270]) is None
    assert circular_mean_degrees([np.nan]) is None


def weather_fixture(path, area):
    scenario=Scenario(scenario_id="test",name="Isolated synthetic fixture",study_area=area,
        event_start=date(2025,12,26),event_end=date(2025,12,26),weather_start=date(2025,12,26),weather_end=date(2025,12,26),limitations=["Synthetic isolated test only"])
    times=pd.date_range(*scenario.weather_window_utc(),freq="10min",inclusive="left")
    records=[]
    for param,unit,value in (("wg_10min","m/s",4),("ws_10min","m/s",2),("wd_10min","deg",350),("t2m","degC",-1),("snow_aws","cm",np.nan)):
        for stamp in times:
            records.append({"timestamp":stamp.isoformat(),"station_id":"synthetic-unit", "parameter":param,
                "value":value,"unit":unit,"latitude":area.centre_latitude,"longitude":area.centre_longitude})
    frame=pd.DataFrame(records);frame.to_csv(path,index=False)
    return scenario,frame


def test_weather_series_completeness_and_peak_direction_limitation(tmp_path,area):
    path=tmp_path/"synthetic.csv"
    scenario,frame=weather_fixture(path,area)
    output,summary=preprocess_weather(path,scenario,"synthetic-unit")
    assert len(output)==720
    assert output.timestamp_local.iloc[0].endswith("+02:00")
    assert summary["event_period"]["maximum_gust_m_s"]==4
    assert summary["event_period"]["peak_gust_observations"][0]["gust_direction_deg"] is None
    assert summary["event_period"]["completeness"]["snow_aws"]["missing_observations"]==144
    assert output.loc[output.parameter=="snow_aws","value"].isna().all()
    assert summary["distance_to_study_area_m"]==0
    assert summary["distance_to_study_centre_m"] < .001
    frame.loc[0,"timestamp"]="2026-12-26T00:00:00Z";frame.to_csv(path,index=False)
    with pytest.raises(ValueError):preprocess_weather(path,scenario,"synthetic-unit")


@pytest.mark.parametrize("changes",[{"road_buffer_metres":40},{"output_dir":"../outside"},{"output_dir":"data/raw/unsafe"},
    {"sensitivity_buffers_metres":[25,50]},{"metric_crs":"EPSG:4326"}])
def test_configuration_rejects_unsafe_or_unsupported_assumptions(changes):
    with pytest.raises(ValidationError):PreprocessingConfig(**changes)


def test_fingerprint_reproducibility_and_configuration_change(area):
    scenario=Scenario(scenario_id="test",name="fixture",study_area=area,event_start=date(2025,12,26),event_end=date(2025,12,26),
        weather_start=date(2025,12,26),weather_end=date(2025,12,26),limitations=["test"])
    entry=Dataset(dataset_id="synthetic",name="Synthetic isolated unit fixture",data_category="synthetic",sha256_checksum="a"*64)
    config=PreprocessingConfig()
    first=fingerprint_run({"synthetic":entry},config,scenario,{})[0]
    assert first==fingerprint_run({"synthetic":entry},config,scenario,{})[0]
    assert first!=fingerprint_run({"synthetic":entry},config.model_copy(update={"road_buffer_metres":25}),scenario,{})[0]


def test_failed_generation_never_registers_outputs(tmp_path,settings,monkeypatch):
    import backend.app.services.preprocessing_service as service_module
    settings=Settings(_env_file=None,project_root=tmp_path)
    service=DatasetService(settings);service.save(DatasetRegistry())
    scenario_dir=tmp_path/"data/scenarios";scenario_dir.mkdir(parents=True)
    from backend.app.config import PROJECT_ROOT
    for name in ("hannes_2025.json","hannes_2025_raster_extent.config.json","hannes_2025_preprocessing.config.json"):
        (scenario_dir/name).write_bytes((PROJECT_ROOT/"data/scenarios"/name).read_bytes())
    monkeypatch.setattr(service_module,"verify_inputs",lambda service:{})
    def fail(*args):raise RuntimeError("Injected isolated test failure")
    monkeypatch.setattr(service_module,"build_generation",fail)
    with pytest.raises(RuntimeError):run_preprocessing(settings,PreprocessingConfig())
    assert service.load().datasets==[]
    assert not (tmp_path/"data/results/preprocessing_report.json").exists()
    assert not list((tmp_path/"data/processed/preprocessing/hannes_2025").glob(".staging-*"))


def test_api_no_preprocessing_side_effects(settings,tmp_path):
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    isolated=Settings(_env_file=None,project_root=tmp_path)
    with TestClient(create_app(isolated)) as client:
        response=client.get("/api/v1/preprocessing/status")
        assert response.status_code==200 and response.json()["status"]=="not_run"
        assert response.json()["simulation_ready"] is False
        assert client.get("/api/v1/preprocessing/report").status_code==404
    assert list(tmp_path.iterdir())==[]


def test_output_provenance_and_fingerprint_identity(area):
    scenario=Scenario(scenario_id="test",name="fixture",study_area=area,event_start=date(2025,12,26),event_end=date(2025,12,26),
        weather_start=date(2025,12,26),weather_end=date(2025,12,26),limitations=["test"])
    entry=Dataset(dataset_id="synthetic",name="Isolated synthetic unit fixture",data_category="synthetic",
                  sha256_checksum="a"*64,reference_year=2020,units={"band_1":"people/cell"})
    _,identity=fingerprint_run({"synthetic":entry},PreprocessingConfig(),scenario,{})
    assert identity["sources"]["synthetic"]["sha256"]=="a"*64
    assert identity["sources"]["synthetic"]["units"]=={"band_1":"people/cell"}
    assert identity["configuration"]["missing_data_policy"]=="null_no_imputation_no_zero_fill"
    assert identity["code"]==algorithm_hashes()


def test_preprocessing_api_validated_and_stale_outputs(settings,tmp_path):
    from fastapi.testclient import TestClient
    from backend.app.main import create_app
    from backend.app.config import PROJECT_ROOT
    isolated=Settings(_env_file=None,project_root=tmp_path)
    service=DatasetService(isolated)
    source_file=tmp_path/"synthetic-source.txt";source_file.write_text("isolated synthetic fixture")
    output_file=tmp_path/"synthetic-output.txt";output_file.write_text("isolated synthetic processed fixture")
    scenarios=tmp_path/"data/scenarios";scenarios.mkdir(parents=True)
    for name in ("hannes_2025.json","hannes_2025_raster_extent.config.json","hannes_2025_preprocessing.config.json"):
        (scenarios/name).write_bytes((PROJECT_ROOT/"data/scenarios"/name).read_bytes())
    config=PreprocessingConfig()
    body={"scenario_id":"hannes_2025","run_id":"synthetic-test-only","processed_at":datetime.now(timezone.utc).isoformat(),
        "configuration":config.model_dump(mode="json"),"preprocessing_ready":True,"simulation_ready":False,
        "source_checksums":{"synthetic_source":sha256(source_file)},
        "identity":{"configuration_file":{"sha256_checksum":sha256(isolated.preprocessing_config_path)},
            "code":algorithm_hashes(),"scenario":json.loads((scenarios/"hannes_2025.json").read_text()),
            "acquisition_extent":json.loads((scenarios/"hannes_2025_raster_extent.config.json").read_text())},
        "outputs":[{"dataset_id":"synthetic_output","local_path":"synthetic-output.txt","sha256_checksum":sha256(output_file)}],
        "previews":[],"missing_data":{},"limitations":["Synthetic isolated unit test fixture only"]}
    report_path=tmp_path/config.report_path;atomic_json(report_path,body)
    datasets=[]
    for key,path in (("synthetic_source",source_file),("synthetic_output",output_file),("preprocessing_report",report_path)):
        entry=Dataset(dataset_id=key,name="Isolated synthetic unit fixture",data_category="synthetic",status="validated",
            local_path=path.relative_to(tmp_path).as_posix(),provenance={"run_id":"synthetic-test-only"},
            validation=ValidationReport(valid=True,kind="synthetic_unit_fixture",checked_at=datetime.now(timezone.utc)))
        datasets.append(entry.model_copy(update=service.fingerprint(entry)))
    service.save(DatasetRegistry(datasets=datasets))
    with TestClient(create_app(isolated)) as client:
        response=client.get("/api/v1/preprocessing/status")
        assert response.status_code==200 and response.json()["preprocessing_ready"] is True
        assert response.json()["simulation_ready"] is False
        assert str(tmp_path) not in response.text
        report=client.get("/api/v1/preprocessing/report")
        assert report.status_code==200 and report.json()["current_status"]=="validated"
        output_file.write_text("changed synthetic fixture")
        service.record_validation("synthetic_output",ValidationReport(valid=True,kind="synthetic_unit_fixture",checked_at=datetime.now(timezone.utc)))
        assert client.get("/api/v1/preprocessing/status").json()["preprocessing_ready"] is False
        output_file.unlink()
        changed=client.get("/api/v1/preprocessing/status").json()
        assert changed["status"]=="stale" and changed["preprocessing_ready"] is False
        assert client.get("/api/v1/preprocessing/report").json()["preprocessing_ready"] is False
    assert all(entry.data_category=="synthetic" for entry in service.load().datasets)


def test_isolated_node_identity_is_exportable():
    from backend.app.geospatial.road_preprocessing import preprocess_nodes
    graph=graph_fixture()
    graph.add_node(999,x=320010,y=6819970)
    nodes=preprocess_nodes(graph)
    assert len(nodes)==3
    assert set(nodes.node_id)=={"1","2","999"}
    assert nodes.crs.to_epsg()==3067
    assert graph.degree[999]==0
