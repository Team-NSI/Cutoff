"""Defensive, explicit before/after graph analysis; no failure inference."""
from copy import deepcopy
import hashlib
import json
import math
import networkx as nx
from pyproj import Transformer
from shapely.geometry import Point,mapping as geometry_mapping
from backend.app.routing.baseline import resolve_node,shortest_route
from backend.app.schemas.simulation import LIMITATIONS
from backend.app.simulation.scenario_model import apply_hypothetical_changes,InvalidScenario
from backend.app.simulation.connectivity_analysis import connectivity_snapshot,compare_connectivity


def logical_graph_fingerprint(graph):
    def encode(value):
        return value.wkb_hex if hasattr(value,'wkb_hex') else str(value)
    content={'graph':graph.graph,
        'nodes':[(str(n),type(n).__name__,d) for n,d in sorted(graph.nodes(data=True),key=lambda r:str(r[0]))],
        'edges':[(str(u),str(v),str(k),type(k).__name__,d) for u,v,k,d in sorted(graph.edges(keys=True,data=True),key=lambda r:tuple(map(str,r[:3])))]}
    return hashlib.sha256(json.dumps(content,sort_keys=True,default=encode).encode()).hexdigest()


def compare_routes(baseline,scenario,origin,destination):
    try:
        resolve_node(baseline,origin); resolve_node(baseline,destination)
    except ValueError:
        raise InvalidScenario('Origin and destination must be valid existing baseline node IDs') from None
    def outcome(graph,context):
        try:
            feature=shortest_route(graph,origin,destination)
        except nx.NetworkXNoPath:
            return {'available':False,'status':'unreachable_within_model','distance_m':None,'route':None}
        feature['properties'].pop('simulation_ready',None)
        feature['properties'].update(analysis_context=context,availability_is_observed=False)
        return {'available':True,'status':'reachable_within_model','distance_m':feature['properties']['distance_m'],'route':feature}
    before=outcome(baseline,'baseline'); after=outcome(scenario,'scenario')
    difference=after['distance_m']-before['distance_m'] if before['available'] and after['available'] else None
    return {'origin':str(origin),'destination':str(destination),'baseline':before,'scenario':after,
        'distance_difference_m':difference,'baseline_route_lost_within_model':before['available'] and not after['available'],
        'limitations':[LIMITATIONS[2],LIMITATIONS[4]]}


def run_analysis(baseline,mapping,request,boundary_diagnostic):
    original=logical_graph_fingerprint(baseline)
    scenario,changes=apply_hypothetical_changes(baseline,mapping,request)
    boundary_ids={n['node_id'] for n in boundary_diagnostic['potential_boundary_adjacent_nodes']}
    before,before_reach=connectivity_snapshot(baseline,baseline,mapping,boundary_ids)
    after,after_reach=connectivity_snapshot(scenario,baseline,mapping,boundary_ids)
    components,reachability,affected=compare_connectivity(before,after,before_reach,after_reach,changes)
    route=compare_routes(baseline,scenario,request.route.origin,request.route.destination) if request.route else None
    removed={e['edge_id'] for change in changes for e in change['removed_directed_edges']}
    actual_removed={d['edge_id'] for *_,d in baseline.edges(keys=True,data=True)}-{d['edge_id'] for *_,d in scenario.edges(keys=True,data=True)}
    if original!=logical_graph_fingerprint(baseline) or set(baseline)!=set(scenario) or removed!=actual_removed:
        raise ValueError('Scenario application failed baseline immutability or keyed-edge validation')
    if reachability['gained_ordered_node_pairs'] or before['reachable_ordered_node_pairs']-after['reachable_ordered_node_pairs']!=reachability['lost_ordered_node_pairs']:
        raise ValueError('Removal-only reachability comparison is inconsistent')
    for snapshot in (before,after):
        physical=snapshot['physical_availability']
        if physical['available_physical_segments']+physical['unavailable_physical_segments']!=physical['total_physical_segments'] or not math.isclose(physical['available_physical_length_m']+physical['unavailable_physical_length_m'],physical['total_physical_length_m'],rel_tol=0,abs_tol=1e-6):
            raise ValueError('Physical availability conservation failed')
    if not changes and before!=after:
        raise ValueError('A no-disruption scenario must equal the baseline')
    return {'baseline':before,'scenario':after,'component_comparison':components,'reachability_comparison':reachability,
        'applied_hypothetical_changes':changes,'route_comparison':route,
        'boundary_uncertainty':{'method':boundary_diagnostic['method'],
            'potential_boundary_node_ids':sorted(boundary_ids),'engineering_boundary_band_m':boundary_diagnostic['engineering_boundary_band_m'],
            'affected_components':affected,'external_connectivity':'unverified','limited_network_extent':True,
            'absence_of_boundary_candidates_proves_no_external_route':False,
            'wording':'Disconnected within the modelled network; external connectivity unverified. No real-world isolation inference.'},
        'output_validation':{'baseline_unchanged':True,'original_nodes_preserved':True,'exact_keyed_edges_removed':True,
            'unrelated_parallel_edges_preserved':True,'physical_availability_conserved':True,
            'directed_reachability_consistent':True,'no_disruption_equivalent':not changes}},scenario


def build_layers(baseline,features,analysis,simulation_id):
    changes={c['physical_segment_id']:c for c in analysis['applied_hypothetical_changes']}
    transitions={r['node_id']:r for r in analysis['component_comparison']['node_transitions']}
    collections={}
    for context in ('baseline','scenario'):
        rows=deepcopy(features)
        for feature in rows:
            p=feature['properties']; change=changes.get(p['physical_segment_id']) if context=='scenario' else None
            p.update(simulation_id=simulation_id,analysis_context=context,
                availability='hypothetically_unavailable' if change else 'available_in_model',
                available_in_model=change is None,availability_is_observed=False,
                hypothetical_change_applied=change is not None,
                hypothetical_reason=change['reason'] if change else None,
                exposure_does_not_establish_unavailability=True)
            p['exposure_model_version']=p.pop('model_version')
            edge=p['directed_edges'][0]
            for endpoint in ('u','v'):
                transition=transitions[edge[endpoint]]
                p['weak_component_'+endpoint]=transition[context+'_weak_component']
                p['strong_component_'+endpoint]=transition[context+'_strong_component']
        collections[context+'_roads']={'type':'FeatureCollection','features':rows,'analysis_context':context,'availability_is_observed':False}
    project=Transformer.from_crs(3067,4326,always_xy=True).transform
    nodes=[]
    for node,attrs in sorted(baseline.nodes(data=True),key=lambda row:str(row[0])):
        x,y=project(attrs['x'],attrs['y'])
        nodes.append({'type':'Feature','geometry':geometry_mapping(Point(x,y)),
            'properties':{**transitions[str(node)],'simulation_id':simulation_id,
                'interpretation':'Original road node component membership; no community boundary or damage area.'}})
    collections['component_nodes']={'type':'FeatureCollection','features':nodes,'analysis_context':'before_after_component_membership','availability_is_observed':False}
    route=analysis['route_comparison']
    for context in ('baseline','scenario'):
        features=[deepcopy(route[context]['route'])] if route and route[context]['route'] else []
        collections[context+'_route']={'type':'FeatureCollection','features':features,'analysis_context':context,'availability_is_observed':False}
    return {'simulation_id':simulation_id,'geographic_crs':'EPSG:4326',**collections,'limitations':LIMITATIONS}
