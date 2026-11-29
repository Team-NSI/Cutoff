"""Read-only checksums and independent Sentinel-1 numerical verification. No network/writes."""
import argparse,json,time
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds
from rasterio.warp import reproject,Resampling
from shapely.geometry import mapping,shape
import geopandas as gpd

from backend.app.config import Settings
from backend.app.services.dataset_service import DatasetService
from backend.app.services.satellite_service import verified_report
from backend.app.services.sentinel1_crs_acquisition import ROOT,verify_cached
from backend.app.geospatial.study_area import load_scenario


def describe(values):
    values=np.asarray(values,dtype='float64');values=values[np.isfinite(values)]
    if not len(values):return {'valid_pixel_count':0,'minimum':None,'maximum':None,'mean':None,'median':None,'standard_deviation':None,'percentiles':None,'positive_pixel_count':0,'negative_pixel_count':0,'zero_pixel_count':0}
    return {'valid_pixel_count':len(values),'minimum':float(np.min(values)),'maximum':float(np.max(values)),
        'mean':float(np.mean(values)),'median':float(np.median(values)),'standard_deviation':float(np.std(values)),
        'percentiles':{str(q):float(np.percentile(values,q)) for q in [5,25,75,95]},
        'positive_pixel_count':int(np.count_nonzero(values>0)),'negative_pixel_count':int(np.count_nonzero(values<0)),
        'zero_pixel_count':int(np.count_nonzero(values==0))}


def close(actual,expected):
    if isinstance(expected,dict):
        assert set(actual)==set(expected)
        for key in expected:close(actual[key],expected[key])
    elif isinstance(expected,list):
        assert isinstance(actual,list) and len(actual)==len(expected)
        for item,reference in zip(actual,expected):close(item,reference)
    elif expected is None:assert actual is None
    elif isinstance(expected,(float,int)):
        assert np.isclose(actual,expected,rtol=1e-10,atol=1e-10),(actual,expected)
    else:assert actual==expected


def validate(settings=None):
    started=time.perf_counter();settings=settings or Settings(_env_file=None);service=DatasetService(settings)
    entries=service.load().datasets;verified=[]
    for entry in entries:
        if entry.local_path:
            fingerprint=service.fingerprint(entry)
            assert fingerprint['sha256_checksum']==entry.sha256_checksum,entry.dataset_id
            verified.append(entry.dataset_id)
    checksum_seconds=time.perf_counter()-started
    report=verified_report(settings);area=load_scenario(settings.project_root/'data/scenarios/hannes_2025.json').study_area
    root=settings.project_root/ROOT;expected_target=from_bounds(*area.geometry().bounds,200,200)
    def artifact(name):return service.resolve_path(next(p for p in report['artifacts'] if p.endswith('/'+name)))
    # Validate intended grid within 0.1 micrometre, then recompute on its exact
    # serialized affine. PROJ can round the AOI bounds differently across OSes.
    # The registered source/output checksums remain exact and unchanged.
    with rasterio.open(artifact('before_aligned.tif')) as saved_grid:
        assert saved_grid.crs.to_epsg()==3067 and saved_grid.shape==(200,200)
        assert np.allclose(tuple(saved_grid.transform),tuple(expected_target),rtol=0,atol=1e-7)
        target=saved_grid.transform
    aoi=geometry_mask([mapping(area.geometry())],out_shape=(200,200),transform=target,invert=True)
    linear=[];masks=[];source_records=[];linear_max_abs_error=0.0;linear_max_relative_error=0.0
    for label in ['before','after']:
        meta,source_validation=verify_cached(root,label,area);source_records.append({'role':label,'product_id':meta['catalog']['id'],'validation':source_validation})
        with rasterio.open(root/label/'scene.tif') as src:
            source=src.read();valid=(source[2]==1)&(src.read_masks()>0).all(axis=0)&np.isfinite(source[:2]).all(axis=0)&(source[:2]>0).all(axis=0)
            out=np.full((2,200,200),np.nan,dtype='float32')
            for band in range(2):
                reproject(np.where(valid,source[band],np.nan).astype('float32'),out[band],src_transform=src.transform,src_crs=src.crs,src_nodata=np.nan,
                    dst_transform=target,dst_crs=3067,dst_nodata=np.nan,resampling=Resampling.bilinear,num_threads=1)
            nearest=np.zeros((200,200),dtype='uint8')
            reproject(valid.astype('uint8'),nearest,src_transform=src.transform,src_crs=src.crs,src_nodata=0,
                dst_transform=target,dst_crs=3067,dst_nodata=0,resampling=Resampling.nearest,num_threads=1)
        mask=(nearest==1)&aoi&np.isfinite(out).all(axis=0)&(out>0).all(axis=0);out[:,~mask]=np.nan
        with rasterio.open(artifact(label+'_aligned.tif')) as src:
            assert src.crs.to_epsg()==3067 and src.transform==target and src.shape==(200,200)
            saved=src.read(masked=True).filled(np.nan)
            # Linux/macOS GDAL/PROJ arithmetic can differ by Float32 rounding.
            # Validity masks must be exact; power may differ by at most 2 eps
            # relative (no absolute floor that could hide small positive power).
            assert np.array_equal(np.isnan(saved[:2]),np.isnan(out))
            assert np.allclose(saved[:2],out,rtol=2*np.finfo('float32').eps,atol=0,equal_nan=True)
            linear_max_abs_error=max(linear_max_abs_error,float(np.nanmax(np.abs(saved[:2]-out))))
            linear_max_relative_error=max(linear_max_relative_error,float(np.nanmax(np.abs((saved[:2]-out)/out))))
            assert np.array_equal(saved[2],mask.astype('float32'))
        # After independently validating the warp, use the exact serialized
        # power to verify its derived dB/statistics, without accumulating drift.
        linear.append(saved[:2].astype('float64'));masks.append(mask)
    overlap=masks[0]&masks[1];bdb=np.full((2,200,200),np.nan);adb=bdb.copy()
    for dst,values,mask in [(bdb,linear[0],masks[0]),(adb,linear[1],masks[1])]:dst[:,mask]=10*np.log10(values[:,mask])
    delta=adb-bdb;delta[:,~overlap]=np.nan
    with rasterio.open(artifact('change.tif')) as src:
        assert src.crs.to_epsg()==3067 and src.transform==target
        saved=src.read(masked=True).filled(np.nan)
        assert np.array_equal(saved,np.concatenate([delta,np.abs(delta)]).astype('float32'),equal_nan=True)
    with rasterio.open(artifact('overlap.tif')) as src:assert np.array_equal(src.read(1),overlap.astype('float32'))
    coverage={'total_grid_pixels':40000,'study_area_pixels':int(aoi.sum()),'before_valid_pixels':int(masks[0].sum()),'after_valid_pixels':int(masks[1].sum()),
        'valid_overlap_pixels':int(overlap.sum()),'invalid_or_outside_overlap_pixels':int((~overlap).sum()),'valid_fraction_of_study_area':float(overlap.sum()/aoi.sum())}
    close(report['coverage'],coverage)
    for index,pol in enumerate(['VV','VH']):
        actual={'before_db':describe(bdb[index][overlap]),'after_db':describe(adb[index][overlap]),'signed_delta_db':describe(delta[index][overlap]),'absolute_delta_db':describe(np.abs(delta[index][overlap]))}
        close(report['statistics'][pol],actual)
        values=np.r_[bdb[index].ravel(),adb[index].ravel()];values=values[np.isfinite(values)]
        low,high=np.percentile(values,[2,98]);assert np.allclose(report['display_ranges'][pol]['before_after_db_range'],[low,max(high,low+1e-6)])
        limit=max(float(np.nanpercentile(np.abs(delta[index]),98)),1e-6);assert np.allclose(report['display_ranges'][pol]['delta_db_range'],[-limit,limit])
    layer=json.loads(artifact('road_observations.geojson').read_text());lookup={f['properties']['physical_segment_id']:f for f in layer['features']}
    roads=gpd.read_file(service.resolve_path(service.get('road_features').local_path),layer='physical_segments');assert set(lookup)==set(roads.physical_segment_id)
    for row in roads.itertuples():
        props=lookup[row.physical_segment_id]['properties'];selected=geometry_mask([mapping(row.geometry.buffer(props['buffer_metres']))],out_shape=overlap.shape,transform=target,invert=True)&aoi
        valid=selected&overlap;assert props['sampled_corridor_pixels']==int(selected.sum()) and props['valid_overlap_pixels']==int(valid.sum())
        for index,pol in enumerate(['VV','VH']):
            close(props[pol+'_delta_db'],describe(delta[index][valid]));close(props[pol+'_absolute_delta_db'],describe(np.abs(delta[index][valid])))
        geom=shape(lookup[row.physical_segment_id]['geometry']);assert geom.is_valid and not geom.is_empty
        west,south,east,north=geom.bounds;assert -180<=west<=east<=180 and -90<=south<=north<=90
    from PIL import Image
    previews=[]
    for preview in report['previews']:
        path=artifact(preview['name'])
        with Image.open(path) as im:im.verify()
        previews.append(preview['name'])
    return {'registered_local_files_verified':len(verified),'registered_entries':len(entries),'checksum_seconds':checksum_seconds,
        'satellite_run_id':report['run_id'],'satellite_numeric_recompute_verified':True,'coverage':coverage,
        'source_records':source_records,'statistics':report['statistics'],'roads':report['roads'],'previews_verified':previews,
        'source_warp_validation':{'relative_tolerance':float(2*np.finfo('float32').eps),'absolute_tolerance':0,
            'maximum_absolute_power_difference':linear_max_abs_error,'maximum_relative_power_difference':linear_max_relative_error,
            'validity_masks_exact':True,'grid_coordinate_tolerance_metres':1e-7},
        'total_validation_seconds':time.perf_counter()-started,'network_requests':0,'registry_written':False}


def main():
    result=validate()
    settings=Settings(_env_file=None)
    service=DatasetService(settings)
    if service.get('galileo_analysis_report') is not None:
        from backend.app.services.galileo_analysis_service import report as galileo_report
        from backend.app.geospatial.galileo_navigation import archive_navigation,parse_rinex,analyse
        from datetime import datetime
        galileo=galileo_report(settings);epochs=0
        for dataset in galileo['datasets']:
            raw,_,_=archive_navigation(service.resolve_path(dataset['archive_path']))
            records=parse_rinex(raw);saved=galileo['analyses'][dataset['dataset_id']]
            assert len(records)==dataset['record_count']
            recomputed=analyse(records,datetime.fromisoformat(saved['start_utc'].replace('Z','+00:00')),
                datetime.fromisoformat(saved['end_utc'].replace('Z','+00:00')),saved['observer'],saved['elevation_mask_deg'],saved['step_seconds'])
            close(saved,recomputed);epochs+=len(saved['epochs'])
        result.update(galileo_run_id=galileo['run_id'],galileo_recomputed_epochs=epochs,
                      galileo_independent_full_orbit_validation=False)
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__':main()
