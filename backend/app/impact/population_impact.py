"""Cell-conserving directed comparisons with optional explicitly analytical anchors."""
import math
import networkx as nx
import numpy as np
import pandas as pd
from backend.app.schemas.impact import CATEGORIES
from backend.app.routing.baseline import resolve_node,shortest_route
from backend.app.geospatial.road_preprocessing import stable_id

TOLERANCE=1e-9


def validate_population(cells):
    if cells.empty or not cells.cell_id.is_unique or cells.cell_id.isna().any():
        raise ValueError('Population cells must have unique non-null identities')
    if not cells.included.eq(True).all():
        raise ValueError('Impact requires the registered included-cell layer')
    if cells.geometry.isna().any() or cells.geometry.is_empty.any() or not cells.geometry.is_valid.all():
        raise ValueError('Invalid native population cell geometry')
    if cells.crs.to_epsg()!=3067: raise ValueError('Analytical cells must use EPSG:3067')
    for column in ('population_estimate','area_weighted_estimate'):
        if column not in cells and column=='area_weighted_estimate': continue
        values=cells[column]
        if values.isna().any() or not np.isfinite(values).all() or (values<0).any():
            raise ValueError('Invalid or missing included population estimate: '+column)
    if 'area_weighted_estimate' in cells and (cells.area_weighted_estimate>cells.population_estimate+TOLERANCE).any():
        raise ValueError('Area-weighted estimates exceed the full-cell counts')


def estimate_totals(cells,column):
    total=math.fsum(cells[column]); mask=cells.associated_node_id.notna()
    associated=math.fsum(cells.loc[mask,column]); unassociated=math.fsum(cells.loc[~mask,column])
    categories={label:{'cell_count':int((cells.primary_impact_category==label).sum()),
        'estimated_population':math.fsum(cells.loc[cells.primary_impact_category==label,column])} for label in CATEGORIES}
    for value in categories.values():
        value['percent_of_included_population']=100*value['estimated_population']/total if total else None
    delta=math.fsum(v['estimated_population'] for v in categories.values())-total
    association_delta=associated+unassociated-total
    if abs(delta)>TOLERANCE or abs(association_delta)>TOLERANCE or sum(v['cell_count'] for v in categories.values())!=len(cells):
        raise ValueError('Population conservation failed')
    return {'included_population':total,'associated_population':associated,'unassociated_population':unassociated,
        'categories':categories,'conservation_difference':delta,'association_conservation_difference':association_delta,
        'absolute_tolerance_people':TOLERANCE}


def compare_population(cells,baseline,scenario,simulation,request):
    validate_population(cells)
    references=[resolve_node(baseline,n) for n in request.reference_node_ids]
    if any(n not in scenario for n in references): raise ValueError('Scenario lost a reference node')
    before_members={r['node_id']:r for r in simulation['baseline']['node_membership']}
    after_members={r['node_id']:r for r in simulation['scenario']['node_membership']}
    components={c['component_id']:c for c in simulation['scenario']['weak_components']}
    boundary_ids=set(simulation['boundary_uncertainty']['potential_boundary_node_ids'])
    before_out={n:set(nx.descendants(baseline,n)) for n in baseline}
    before_in={n:set(nx.ancestors(baseline,n)) for n in baseline}
    after_out={n:set(nx.descendants(scenario,n)) for n in scenario}
    after_in={n:set(nx.ancestors(scenario,n)) for n in scenario}
    node_lookup={str(n):n for n in baseline}; cache={}
    def indicators(node):
        out0,out1=before_out[node],after_out[node]; in0,in1=before_in[node],after_in[node]
        b=before_members[str(node)]; s=after_members[str(node)]
        component=components[s['weak_component']]
        potential=bool(set(component['node_ids'])&boundary_ids)
        if references:
            def reference_access(graph,outgoing,incoming):
                outbound=[str(r) for r in references if r==node or r in outgoing]
                inbound=[str(r) for r in references if r==node or r in incoming]
                distances_out=[shortest_route(graph,node,r)['properties']['distance_m'] for r in references if str(r) in outbound]
                distances_in=[shortest_route(graph,r,node)['properties']['distance_m'] for r in references if str(r) in inbound]
                return outbound,inbound,min(distances_out,default=None),min(distances_in,default=None)
            ob,ib,dob,dib=reference_access(baseline,out0,in0)
            os,is_,dos,dis=reference_access(scenario,out1,in1)
            base_out,base_in=bool(ob),bool(ib); scen_out,scen_in=bool(os),bool(is_)
            loss_out=base_out and not scen_out; loss_in=base_in and not scen_in
        else:
            ob,ib,os,is_=[],[],[],[]; dob,dib,dos,dis=None,None,None,None
            base_out,base_in=bool(out0),bool(in0); scen_out,scen_in=bool(out1),bool(in1)
            loss_out=bool(out0-out1); loss_in=bool(in0-in1)
        direction=request.accessibility_direction
        baseline_available=base_out if direction=='outbound' else base_in if direction=='inbound' else base_out and base_in
        loss=loss_out if direction=='outbound' else loss_in if direction=='inbound' else loss_out or loss_in
        if not baseline_available: category='baseline_accessibility_unavailable'; reason='No baseline directed access for the requested definition'
        elif loss and potential: category='boundary_uncertain_impact'; reason='Modelled directed access loss with potential boundary connectivity'
        elif loss: category='modelled_accessibility_lost'; reason='Directed access lost within model; external routes still unverified'
        else: category='modelled_accessibility_retained'; reason='No loss under the selected directed-access definition'
        return {'primary_impact_category':category,'classification_reason':reason,
            'baseline_weak_component_id':b['weak_component'],'scenario_weak_component_id':s['weak_component'],
            'baseline_strong_component_id':b['strong_component'],'scenario_strong_component_id':s['strong_component'],
            'component_membership_changed':b['weak_component']!=s['weak_component'] or b['strong_component']!=s['strong_component'],
            'baseline_outbound_reachable_nodes':len(out0),'scenario_outbound_reachable_nodes':len(out1),
            'baseline_inbound_reachable_nodes':len(in0),'scenario_inbound_reachable_nodes':len(in1),
            'outbound_lost_destination_count':len(out0-out1),'inbound_lost_origin_count':len(in0-in1),
            'baseline_outbound_reference_ids':ob,'scenario_outbound_reference_ids':os,
            'baseline_inbound_reference_ids':ib,'scenario_inbound_reference_ids':is_,
            'lost_outbound_reference_ids':sorted(set(ob)-set(os)),
            'lost_inbound_reference_ids':sorted(set(ib)-set(is_)),
            'baseline_outbound_access_available':base_out,'scenario_outbound_access_available':scen_out,
            'baseline_inbound_access_available':base_in,'scenario_inbound_access_available':scen_in,
            'newly_lost_under_selected_definition':baseline_available and loss,
            'baseline_outbound_nearest_reference_distance_m':dob,'scenario_outbound_nearest_reference_distance_m':dos,
            'baseline_inbound_nearest_reference_distance_m':dib,'scenario_inbound_nearest_reference_distance_m':dis,
            'outbound_distance_increase_m':dos-dob if dos is not None and dob is not None else None,
            'inbound_distance_increase_m':dis-dib if dis is not None and dib is not None else None,
            'contains_potential_boundary_nodes':potential,'external_connectivity_unverified':True,
            'limited_network_extent':True,'actual_access_verified':False,'association_node_missing_from_graph':False}
    rows=[]
    for row in cells.sort_values('cell_id').to_dict('records'):
        node_id=row['associated_node_id']
        if pd.isna(node_id):
            data={'primary_impact_category':'population_unassociated','classification_reason':'No association accepted by the existing distance policy'}
        elif str(node_id) not in node_lookup or node_lookup[str(node_id)] not in scenario:
            data={'primary_impact_category':'other_unavailable','classification_reason':'Associated node missing from baseline or scenario graph',
                'association_node_missing_from_graph':True}
        elif pd.isna(row.get('association_distance_m')) or not math.isfinite(row['association_distance_m']) or row['association_distance_m']<0:
            data={'primary_impact_category':'other_unavailable','classification_reason':'Accepted association has missing or invalid distance'}
        else:
            node=node_lookup[str(node_id)]
            if node not in cache: cache[node]=indicators(node)
            data=cache[node]
        rows.append({**row,'external_connectivity_unverified':True,'actual_access_verified':False,**data})
    import geopandas as gpd
    result=gpd.GeoDataFrame(rows,crs=cells.crs)
    totals=estimate_totals(result,'population_estimate')
    sensitivity=estimate_totals(result,'area_weighted_estimate') if 'area_weighted_estimate' in result else None
    partitions={}
    for kind in ('weak','strong'):
        records=[]
        for component in simulation['scenario'][kind+'_components']:
            mask=result.get('scenario_'+kind+'_component_id',pd.Series(None,index=result.index)).eq(component['component_id'])
            group=result.loc[mask]
            records.append({'scenario_component_id':component['component_id'],'node_ids':component['node_ids'],
                'associated_cell_count':len(group),'associated_population_estimate':math.fsum(group.population_estimate),
                'area_weighted_estimate':math.fsum(group.area_weighted_estimate) if sensitivity is not None else None,
                'primary_category_counts':{c:int((group.primary_impact_category==c).sum()) for c in CATEGORIES},
                'contains_potential_boundary_nodes':bool(set(component['node_ids'])&boundary_ids),
                'external_connectivity_unverified':True,'reference_access_status':'Per-cell/per-node directional reference indicators; component membership alone does not prove access.',
                'reference_reachability':[{'node_id':str(node),**{k:v for k,v in data.items() if 'reference' in k or 'access_available' in k}} for node,data in cache.items() if str(node) in component['node_ids']]})
        assigned_cells=sum(r['associated_cell_count'] for r in records)
        mapped_count=sum(pd.notna(r.get('scenario_'+kind+'_component_id')) for r in rows)
        if assigned_cells!=mapped_count: raise ValueError('Component cell accounting failed')
        partitions[kind]=records
        represented=math.fsum(r['associated_population_estimate'] for r in records)
        mapped=result['scenario_'+kind+'_component_id'].notna() if 'scenario_'+kind+'_component_id' in result else pd.Series(False,index=result.index)
        if not math.isclose(represented,math.fsum(result.loc[mapped,'population_estimate']),rel_tol=0,abs_tol=TOLERANCE):
            raise ValueError('Component population accounting failed')
    partitions['interpretation']='Weak and strong partitions are separate views of the same cells; never add their totals together. Unassociated/missing-node cells remain in summary categories.'
    return result,totals,sensitivity,partitions
