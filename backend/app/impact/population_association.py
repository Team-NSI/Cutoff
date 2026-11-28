"""Native-cell population conservation and explicit nearest-node uncertainty."""
import math
import numpy as np
import pandas as pd
from backend.app.routing.baseline import nearby_node


def associate_population(graph, cells, maximum_distance_m=250):
    if not math.isfinite(maximum_distance_m) or maximum_distance_m <= 0:
        raise ValueError('Association threshold must be positive and finite')
    cells = cells.loc[cells.included].copy().sort_values('cell_id').reset_index(drop=True)
    if not cells.cell_id.is_unique or cells.crs.to_epsg() != 3067:
        raise ValueError('Duplicate cell identities or incorrect metric CRS')
    if cells.population_estimate.isna().any() or (cells.population_estimate < 0).any() or not np.isfinite(cells.population_estimate).all():
        raise ValueError('Invalid included population')
    nearest = [nearby_node(graph,r.centre_easting,r.centre_northing) for r in cells.itertuples()]
    cells['nearest_node_id'] = [str(n) if n is not None else None for n,d in nearest]
    cells['association_distance_m'] = [d for n,d in nearest]
    cells['associated_node_id'] = [str(n) if n is not None and d <= maximum_distance_m else None for n,d in nearest]
    cells['association_quality'] = ['proximity_only_access_unverified' if pd.notna(n) else 'unassociated_distance_or_missing_network' for n in cells.associated_node_id]
    cells['maximum_distance_m'] = maximum_distance_m
    cells['actual_access_verified'] = False
    return cells, association_summary(cells,maximum_distance_m)


def association_summary(cells, threshold):
    associated = cells.associated_node_id.notna()
    total = math.fsum(cells.population_estimate)
    assigned = math.fsum(cells.loc[associated,'population_estimate'])
    unassigned = math.fsum(cells.loc[~associated,'population_estimate'])
    if not math.isclose(total,assigned+unassigned,rel_tol=0,abs_tol=1e-9):
        raise ValueError('Population conservation failed')
    distances = cells.association_distance_m.dropna().to_numpy(dtype=float)
    sensitivity = []
    for t in (100,250,500):
        mask = cells.association_distance_m.notna() & (cells.association_distance_m <= t)
        sensitivity.append({'maximum_distance_m':t,'associated_cells':int(mask.sum()),
            'unassociated_cells':int((~mask).sum()),'associated_population':math.fsum(cells.loc[mask,'population_estimate']),
            'unassociated_population':math.fsum(cells.loc[~mask,'population_estimate'])})
    return {'included_cells':len(cells),'associated_cells':int(associated.sum()),'unassociated_cells':int((~associated).sum()),
        'included_population':total,'associated_population':assigned,'unassociated_population':unassigned,
        'area_weighted_population':math.fsum(cells.area_weighted_estimate),
        'conservation_delta':assigned+unassigned-total,'conservation_tolerance':1e-9,
        'maximum_distance_m':threshold,'sensitivity':sensitivity,
        'distance_statistics_m':dict(zip(('minimum','p25','median','p75','p90','p95','p99','maximum'),map(float,np.percentile(distances,[0,25,50,75,90,95,99,100])))) if len(distances) else {},
        'mean_distance_m':float(distances.mean()) if len(distances) else None,
        'distance_histogram':{'bins_m':[0,100,250,500,None], 'counts':[int(((distances>=a)&(distances<b)).sum()) for a,b in [(0,100),(100,250),(250,500),(500,float('inf'))]]},
        'limitation':'All associations are uncertain proximity proxies, without verified access paths. Full-cell counts are primary; area weighting assumes uniform within-cell population.'}
