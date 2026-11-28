"""Explainable wind–vegetation heuristic. Never a road-failure probability."""
import math
import numpy as np
import pandas as pd


def optional_number(value):
    return None if value is None or pd.isna(value) else float(value)


def exposure_score(wind_gust_mps, tree_cover_mean_percent, wind_reference_mps=35):
    def valid(value,name,maximum=None):
        if isinstance(value,bool) or not isinstance(value,(int,float,np.number)) or not math.isfinite(value) or value<0 or (maximum is not None and value>maximum):
            raise ValueError(f'Invalid {name}')
    valid(wind_reference_mps,'wind normalization reference')
    if wind_reference_mps==0:
        raise ValueError('Wind normalization reference must be positive')
    if wind_gust_mps is not None: valid(wind_gust_mps,'wind gust')
    if tree_cover_mean_percent is not None: valid(tree_cover_mean_percent,'tree-cover percentage',100)
    reasons=[]
    if wind_gust_mps is None: reasons.append('missing_observed_gust')
    if tree_cover_mean_percent is None: reasons.append('missing_valid_tree_cover')
    wind = min(wind_gust_mps/wind_reference_mps,1.) if wind_gust_mps is not None else None
    tree = tree_cover_mean_percent/100 if tree_cover_mean_percent is not None else None
    return {'wind_factor':wind,'tree_cover_factor':tree,
        'exposure_index':100*wind*tree if not reasons else None,
        'exposure_available':not reasons,'unavailable_reason':';'.join(reasons) or None}


def classification_reference(scores,timestamp_utc):
    values=np.array([v for v in scores if v is not None and math.isfinite(v)],dtype=float)
    if len(values) and ((values<0)|(values>100)).any():
        raise ValueError('Exposure scores must be bounded')
    positive=values[values>0]
    mode='no_available_reference' if not len(values) else 'all_zero' if not len(positive) else 'constant_positive' if np.ptp(positive)==0 else 'positive_tertiles'
    boundaries=list(map(float,np.quantile(positive,[1/3,2/3],method='linear'))) if mode=='positive_tertiles' else []
    return {'policy':'fixed_peak_positive_tertiles_zero_separate','reference_timestamp_utc':timestamp_utc,
        'mode':mode,'positive_quantiles':[1/3,2/3],'boundaries':boundaries,
        'available_reference_segments':len(values),'positive_reference_segments':len(positive),
        'tie_policy':'Values at either boundary stay in the lower class; identical values never split.',
        'label':'Relative exposure within this study network; not failure probability.',
        'temporal_policy':'Peak-event default-model boundaries remain fixed across all timestamps and sensitivity comparisons.'}


def classify(value,reference):
    if value is None or pd.isna(value): return 'unavailable'
    if not math.isfinite(value) or value<0 or value>100: raise ValueError('Exposure score outside 0–100')
    if value==0: return 'valid_zero'
    if reference['mode']=='constant_positive': return 'relative_uniform_positive'
    if reference['mode'] in ('all_zero','no_available_reference'): return 'positive_without_positive_reference'
    low,high=reference['boundaries']
    return 'relative_lower' if value<=low else 'relative_middle' if value<=high else 'relative_upper'


def event_observations(frame,config):
    frame=frame.copy()
    if set(frame.station_id.astype(str))!={config.station_id}:
        raise ValueError('Weather station differs from configuration')
    timestamps=frame.timestamp.map(pd.Timestamp)
    if any(t.tzinfo is None for t in timestamps): raise ValueError('Weather timestamps require an offset')
    frame['time']=pd.to_datetime(frame.timestamp,utc=True)
    if frame.duplicated(['station_id','time','parameter']).any(): raise ValueError('Duplicate weather observations')
    units={'wg_10min':'m/s','ws_10min':'m/s','wd_10min':'deg'}
    for param,unit in units.items():
        rows=frame[frame.parameter==param]
        if rows.empty or set(rows.unit)!={unit}: raise ValueError('Required weather parameter or documented unit missing')
        values=rows.value.dropna()
        if not np.isfinite(values).all() or (values<0).any() or (param=='wd_10min' and (values>360).any()):
            raise ValueError('Invalid measured wind input')
    selected=frame[(frame.time>=config.event_start_utc)&(frame.time<config.event_end_exclusive_utc)]
    gust=selected[selected.parameter=='wg_10min'].sort_values('time')
    if gust.empty: raise ValueError('No observed gust timestamps in the event window')
    def contextual(timestamp,param):
        rows=selected[(selected.time==timestamp)&(selected.parameter==param)]
        return optional_number(rows.value.iloc[0]) if len(rows) else None
    observations=[]
    for row in gust.itertuples():
        observations.append({'timestamp_utc':row.time.isoformat().replace('+00:00','Z'),
            'station_id':config.station_id,'wind_gust_mps':optional_number(row.value),
            'ordinary_wind_speed_mps':contextual(row.time,'ws_10min'),
            'ordinary_wind_direction_deg':contextual(row.time,'wd_10min'),'gust_direction_deg':None})
    return observations


def peak_observation(observations):
    valid=[o for o in observations if o['wind_gust_mps'] is not None]
    if not valid: raise ValueError('No valid observed event gust exists for the peak reference')
    return min(valid,key=lambda o:(-o['wind_gust_mps'],o['timestamp_utc']))


def evaluate_segments(segments,observation,config,reference=None,wind_reference_mps=None):
    result=segments.copy()
    if not result.physical_segment_id.is_unique: raise ValueError('Physical segments must be unique')
    if not result.tree_available.fillna(False).eq(result.tree_mean.notna()).all():
        raise ValueError('Tree availability contradicts measured means')
    records=[exposure_score(observation['wind_gust_mps'],optional_number(v),
        config.wind_reference_mps if wind_reference_mps is None else wind_reference_mps) for v in result.tree_mean]
    for name in ('wind_factor','tree_cover_factor','exposure_index','exposure_available','unavailable_reason'):
        result[name]=[r[name] for r in records]
    for name,value in observation.items(): result[name]=value
    if reference is None: reference=classification_reference([r['exposure_index'] for r in records],observation['timestamp_utc'])
    result['relative_exposure_class']=[classify(r['exposure_index'],reference) for r in records]
    result['model_id']=config.model_id; result['model_version']=config.model_version
    result['weather_source_dataset_id']='fmi_weather'
    result['weather_series_dataset_id']='hannes_observations'
    result['weather_is_contextual']=True
    result['height_used_in_primary_score']=False
    result['exposure_interpretation']='Relative wind–vegetation index; not failure probability or observed damage'
    result['wind_reference_mps']=config.wind_reference_mps if wind_reference_mps is None else wind_reference_mps
    return result,reference


def summarize_exposure(frame,observation):
    values=frame.exposure_index.dropna().to_numpy(dtype=float)
    classes={}
    for label,group in frame.groupby('relative_exposure_class',sort=True):
        classes[label]={'segments':len(group),'physical_length_m':math.fsum(group.metric_length_m)}
    return {'weather':observation,'evaluated_physical_segments':len(frame),'available_scores':len(values),
        'unavailable_scores':len(frame)-len(values),
        'score_distribution':dict(zip(('minimum','p10','p25','median','p75','p90','p95','maximum'),map(float,np.percentile(values,[0,10,25,50,75,90,95,100])))) if len(values) else {},
        'mean_exposure_index':float(values.mean()) if len(values) else None,
        'physical_length_m':math.fsum(frame.metric_length_m),'relative_classes':classes,
        'tree_available_segments':int(frame.tree_available.sum()),
        'tree_partial_coverage_segments':int(frame.tree_partial_coverage.sum()),
        'minimum_tree_valid_fraction':optional_number(frame.tree_valid_fraction.min()),
        'height_available_segments':int(frame.height_available.sum()),
        'height_unavailable_segments':int((~frame.height_available.astype(bool)).sum()),
        'height_availability':{str(k):int(v) for k,v in frame.height_availability.value_counts().items()}}


def sensitivity_analysis(segments_by_buffer,peak,config,reference,baseline):
    comparisons=[]
    baseline=baseline.sort_values('physical_segment_id').reset_index(drop=True)
    for width,segments in sorted(segments_by_buffer.items()):
        for wind_ref in sorted(config.sensitivity_references_mps):
            scored,_=evaluate_segments(segments.sort_values('physical_segment_id').reset_index(drop=True),peak,config,reference,wind_ref)
            if scored.physical_segment_id.tolist()!=baseline.physical_segment_id.tolist():
                raise ValueError('Sensitivity inputs must retain identical physical segments')
            summary=summarize_exposure(scored,peak)
            pair=pd.DataFrame({'baseline':baseline.exposure_index,'comparison':scored.exposure_index}).dropna()
            correlation=pair.baseline.corr(pair.comparison,method='spearman') if len(pair)>1 and pair.baseline.nunique()>1 and pair.comparison.nunique()>1 else None
            comparisons.append({'buffer_metres':width,'wind_reference_mps':wind_ref,**summary,
                'class_changes_vs_default':int((scored.relative_exposure_class!=baseline.relative_exposure_class).sum()),
                'mean_absolute_score_delta':optional_number((pair.baseline-pair.comparison).abs().mean()),
                'spearman_rank_correlation_vs_default':optional_number(correlation)})
    return comparisons
