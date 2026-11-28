"""Validate physical inputs and serialized exposure outputs before publication."""
import json
import math
import geopandas as gpd
import numpy as np
import pandas as pd
from backend.app.simulation.exposure_model import classify


def read_exposure_series(path):
    # Python float parsing round-trips the stored 17-digit values without a
    # deprecated pandas float_precision option.
    numeric=('wind_gust_mps','ordinary_wind_speed_mps','ordinary_wind_direction_deg',
        'gust_direction_deg','wind_factor','tree_cover_factor','wind_reference_mps',
        'exposure_index','tree_cover_mean_percent')
    return pd.read_csv(path,dtype={'physical_segment_id':str,'timestamp_utc':str,'station_id':str},
        converters={name:lambda value:float(value) if value else float('nan') for name in numeric})


def validate_segment_inputs(frame):
    if frame.empty or not frame.physical_segment_id.is_unique or frame.crs.to_epsg()!=3067:
        raise ValueError('Unique metric physical segments are required')
    if frame.geometry.isna().any() or frame.geometry.is_empty.any() or not frame.geometry.is_valid.all() or not frame.geom_type.eq('LineString').all():
        raise ValueError('Invalid physical road geometry')
    if not np.isfinite(frame.metric_length_m).all() or (frame.metric_length_m<=0).any() or not np.allclose(frame.geometry.length,frame.metric_length_m,rtol=0,atol=1e-6):
        raise ValueError('Invalid physical metric lengths')
    for prefix,maximum in [('tree',100),('height',None)]:
        available=frame[prefix+'_available'].astype(bool)
        for name in ('mean','median','maximum'):
            values=frame[prefix+'_'+name]
            if not values[~available].isna().all() or values[available].isna().any():
                raise ValueError('Unavailable vegetation statistics must remain null')
            good=values.dropna()
            if not np.isfinite(good).all() or (good<0).any() or (maximum is not None and (good>maximum).any()):
                raise ValueError('Vegetation statistic outside documented bounds')
        for name in ('valid_fraction','footprint_fraction'):
            values=frame[prefix+'_'+name].dropna()
            if not np.isfinite(values).all() or ((values<0)|(values>1)).any(): raise ValueError('Invalid vegetation coverage fraction')
        counts=frame[prefix+'_valid_pixel_count']
        if counts.isna().any() or (counts<0).any() or not np.equal(counts,np.floor(counts)).all() or not (counts.gt(0)==available).all():
            raise ValueError('Vegetation counts contradict availability')
    return True


def validate_outputs(folder,peak_frame,series,reference,mapping,expected_observations):
    from backend.app.simulation.exposure_model import optional_number,exposure_score
    ids=set(peak_frame.physical_segment_id)
    expected=peak_frame.sort_values('physical_segment_id')
    for name,crs in [('road_exposure.gpkg',3067),('road_exposure.geojson',4326)]:
        actual=gpd.read_file(folder/name).sort_values('physical_segment_id')
        if not actual.physical_segment_id.is_unique or set(actual.physical_segment_id)!=ids or actual.crs.to_epsg()!=crs or not actual.geometry.is_valid.all():
            raise ValueError('Exposure export geometry or identity failed validation')
        projected_expected=expected.to_crs(crs)
        if not all(a.equals_exact(b,1e-8 if crs==3067 else 1e-10) for a,b in zip(actual.geometry,projected_expected.geometry)):
            raise ValueError('Exposure geometry differs from the real physical roads')
        np.testing.assert_allclose(actual.exposure_index,expected.exposure_index,rtol=0,atol=1e-12,equal_nan=True)
        if actual.relative_exposure_class.tolist()!=expected.relative_exposure_class.tolist():
            raise ValueError('Exposure export classes changed')
        for col in ('height_mean','height_maximum','height_median'):
            np.testing.assert_allclose(actual[col],expected[col],rtol=0,atol=1e-12,equal_nan=True)
        if name.endswith('gpkg'):
            for row in actual.itertuples():
                if json.loads(row.directed_edges_json)!=mapping[row.physical_segment_id]['edges']:
                    raise ValueError('Directed edge mapping changed in exposure export')
    geographic=json.loads((folder/'road_exposure.geojson').read_text())
    for feature in geographic['features']:
        properties=feature['properties']
        if properties['directed_edges']!=mapping[properties['physical_segment_id']]['edges']:
            raise ValueError('Geographic directed-edge references changed')
    actual=read_exposure_series(folder/'exposure_timeseries.csv')
    if len(actual)!=len(ids)*len(expected_observations) or actual.duplicated(['physical_segment_id','timestamp_utc']).any():
        raise ValueError('Temporal exposure rows are missing or duplicated')
    timestamps={o['timestamp_utc'] for o in expected_observations}
    if set(actual.timestamp_utc)!=timestamps:
        raise ValueError('Temporal timestamps differ from actual observations')
    observation_lookup={o['timestamp_utc']:o for o in expected_observations}
    tree_lookup=peak_frame.set_index('physical_segment_id').tree_mean
    for timestamp,group in actual.groupby('timestamp_utc'):
        if set(group.physical_segment_id)!=ids: raise ValueError('A temporal snapshot lost physical segments')
        observation=observation_lookup[timestamp]
        for name in ('wind_gust_mps','ordinary_wind_speed_mps','ordinary_wind_direction_deg','gust_direction_deg'):
            expected_value=observation[name]
            if expected_value is None:
                if not group[name].isna().all(): raise ValueError('Missing weather was replaced')
            elif not np.allclose(group[name],expected_value,rtol=0,atol=1e-12):
                raise ValueError('Temporal export does not match measured weather')
        np.testing.assert_allclose(group.tree_cover_mean_percent,tree_lookup.loc[group.physical_segment_id],rtol=0,atol=1e-12,equal_nan=True)
    for row in actual.itertuples():
        score=exposure_score(optional_number(row.wind_gust_mps),optional_number(row.tree_cover_mean_percent),row.wind_reference_mps)
        observed=optional_number(row.exposure_index)
        if (observed is None)!=(score['exposure_index'] is None) or (observed is not None and not math.isclose(observed,score['exposure_index'],rel_tol=0,abs_tol=1e-12)):
            raise ValueError('Serialized temporal exposure formula mismatch')
        if row.relative_exposure_class!=classify(observed,reference): raise ValueError('Temporal class boundaries were changed')
        reason=None if pd.isna(row.unavailable_reason) else row.unavailable_reason
        if row.exposure_available!=score['exposure_available'] or reason!=score['unavailable_reason']:
            raise ValueError('Serialized exposure availability or missing reasons changed')
    peak_csv=actual[actual.timestamp_utc==reference['reference_timestamp_utc']].sort_values('physical_segment_id')
    np.testing.assert_allclose(peak_csv.exposure_index,expected.exposure_index,rtol=0,atol=1e-12,equal_nan=True)
    summary=json.loads((folder/'exposure_summary.json').read_text())
    if summary['classification_reference']!=reference or len(summary['temporal_summaries'])!=len(expected_observations):
        raise ValueError('Invalid serialized exposure summaries')
    if not math.isclose(sum(c['physical_length_m'] for c in summary['peak_summary']['relative_classes'].values()),math.fsum(peak_frame.metric_length_m),rel_tol=0,abs_tol=1e-6):
        raise ValueError('Physical class lengths do not conserve total road length')
    sensitivity=json.loads((folder/'exposure_sensitivity.json').read_text())
    comparisons=sensitivity['comparisons']
    expected_pairs={(w,r) for w in summary['configuration']['supported_buffer_metres'] for r in summary['configuration']['sensitivity_references_mps']}
    if len(comparisons)!=len(expected_pairs) or {(c['buffer_metres'],c['wind_reference_mps']) for c in comparisons}!=expected_pairs or sensitivity['classification_reference']!=reference:
        raise ValueError('Sensitivity outputs lost configured comparisons or fixed boundaries')
    for comparison in comparisons:
        if comparison['evaluated_physical_segments']!=len(ids) or not math.isclose(sum(c['physical_length_m'] for c in comparison['relative_classes'].values()),math.fsum(peak_frame.metric_length_m),rel_tol=0,abs_tol=1e-6):
            raise ValueError('Sensitivity outputs changed physical inventory or lengths')
    return {'physical_segments_unique':True,'physical_segment_count':len(ids),
        'temporal_rows':len(actual),'actual_observation_timestamps':len(timestamps),
        'formula_recalculated_after_export':True,'fixed_classification_valid':True,
        'geometries_valid':True,'height_nulls_preserved':True,'directed_mapping_preserved':True,
        'physical_lengths_conserved':True}
