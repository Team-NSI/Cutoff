"""Masked reprojection and exploratory radar intensity differences; no damage labels."""
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds
from rasterio.warp import reproject,Resampling
from shapely.geometry import mapping

LIMITATIONS=[
 'Sentinel-1 Observed Radar Change: exploratory observations, not confirmed storm damage or historical road closures.',
 '17 to 29 December 2025 changes cannot be attributed uniquely to Storm Hannes; matching geometry does not establish causation.',
 'Snow, moisture, freeze-thaw, vegetation, surface properties, incidence geometry and speckle can change radar intensity.',
 'GRD intensity is not SLC interferometric coherence or evidence of individual fallen trees or damaged roads.',
 '10 m analytical spacing and ~10.875 m retrieval spacing are not native resolution; nominal IW resolution is about 20 by 22 m.',
 'Post-event imagery is retrospective evidence only; it is excluded from exposure and pre-event preparedness inputs.',
 'No verified historical road-closure dataset exists. Existing wind–vegetation exposure is an uncalibrated relative indicator.'
]


def statistics(values):
    values=np.asarray(values,dtype='float64');values=values[np.isfinite(values)]
    if not values.size:return {'valid_pixel_count':0,'minimum':None,'maximum':None,'mean':None,'median':None,
        'standard_deviation':None,'percentiles':None,'positive_pixel_count':0,'negative_pixel_count':0,'zero_pixel_count':0}
    return {'valid_pixel_count':int(values.size),'minimum':float(values.min()),'maximum':float(values.max()),
        'mean':float(values.mean()),'median':float(np.median(values)),'standard_deviation':float(values.std(ddof=0)),
        'percentiles':{str(p):float(np.percentile(values,p)) for p in [5,25,75,95]},
        'positive_pixel_count':int((values>0).sum()),'negative_pixel_count':int((values<0).sum()),'zero_pixel_count':int((values==0).sum())}


def decibels(values,valid,units):
    values=np.asarray(values,dtype='float64');mask=np.broadcast_to(valid,values.shape)&np.isfinite(values)
    if units=='LINEAR_POWER':mask &= values>0
    elif units!='DB':raise ValueError('Unsupported radar units')
    output=np.full(values.shape,np.nan)
    output[mask]=10*np.log10(values[mask]) if units=='LINEAR_POWER' else values[mask]
    return output,mask


def differences(before,after,before_valid,after_valid,units='LINEAR_POWER'):
    if before.shape!=after.shape or before.shape[0]!=2:raise ValueError('VV/VH arrays must share one grid')
    b,bm=decibels(before,before_valid,units);a,am=decibels(after,after_valid,units)
    overlap=(bm&am).all(axis=0)
    delta=np.where(overlap[None,:,:],a-b,np.nan)
    return b,a,delta,overlap


def reproject_scene(path,area):
    target=from_bounds(*area.geometry().bounds,200,200)
    aoi=geometry_mask([mapping(area.geometry())],out_shape=(200,200),transform=target,invert=True,all_touched=False)
    with rasterio.open(path) as src:
        if src.crs.to_epsg()!=32634 or src.count!=3:raise ValueError('Unexpected source CRS/bands')
        data=src.read();valid=(data[2]==1)&(src.read_masks()>0).all(axis=0)&np.isfinite(data[:2]).all(axis=0)&(data[:2]>0).all(axis=0)
        destination=np.full((2,200,200),np.nan,dtype='float32')
        for band in range(2):
            source=np.where(valid,data[band],np.nan).astype('float32')
            reproject(source,destination[band],src_transform=src.transform,src_crs=src.crs,src_nodata=np.nan,
                dst_transform=target,dst_crs='EPSG:3067',dst_nodata=np.nan,resampling=Resampling.bilinear,
                init_dest_nodata=True,num_threads=1)
        mask=np.zeros((200,200),dtype='uint8')
        reproject(valid.astype('uint8'),mask,src_transform=src.transform,src_crs=src.crs,src_nodata=0,
            dst_transform=target,dst_crs='EPSG:3067',dst_nodata=0,resampling=Resampling.nearest,num_threads=1)
        accepted=(mask==1)&aoi&np.isfinite(destination).all(axis=0)&(destination>0).all(axis=0)
        destination[:,~accepted]=np.nan
    return destination,accepted,target,aoi


def write_raster(path,values,transform,descriptions,nodata=-9999):
    data=np.asarray(values)
    if data.ndim==2:data=data[None,:,:]
    with rasterio.open(path,'w',driver='GTiff',width=data.shape[2],height=data.shape[1],count=data.shape[0],
        crs='EPSG:3067',transform=transform,dtype='float32',nodata=nodata,compress='deflate') as out:
        out.write(np.where(np.isfinite(data),data,nodata).astype('float32'))
        for band,description in enumerate(descriptions,1):out.set_band_description(band,description)


def corridor_observation(geometry,width,delta,valid,transform,aoi):
    selected=geometry_mask([mapping(geometry.buffer(width))],out_shape=valid.shape,transform=transform,invert=True,all_touched=False)&aoi
    overlap=selected&valid;total=int(selected.sum());count=int(overlap.sum())
    return {'buffer_metres':width,'pixel_inclusion':'native_target_pixel_centres_within_buffer_and_circular_study_area',
        'sampled_corridor_pixels':total,'valid_overlap_pixels':count,'valid_coverage_fraction':count/total if total else None,
        'data_available':bool(count),'VV_delta_db':statistics(delta[0][overlap]),'VH_delta_db':statistics(delta[1][overlap]),
        'VV_absolute_delta_db':statistics(np.abs(delta[0][overlap])),'VH_absolute_delta_db':statistics(np.abs(delta[1][overlap]))}
