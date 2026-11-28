"""Baseline topology, directed reachability and extract-boundary diagnostics."""
from collections import Counter
import math
import networkx as nx
from shapely.geometry import Point, box
from backend.app.geospatial.road_preprocessing import stable_id
from backend.app.simulation.network_model import physical_mapping, validate_network


def topology_summary(graph):
    validate_network(graph)
    physical = physical_mapping(graph)
    weak = list(nx.weakly_connected_components(graph))
    strong = list(nx.strongly_connected_components(graph))
    pairs = Counter((u,v) for u,v,k in graph.edges(keys=True))
    one_way = [d.get('oneway') for *_,d in graph.edges(data=True,keys=True)]
    return {'nodes':len(graph),'directed_edges':graph.number_of_edges(),'physical_segments':len(physical),
        'weak_components':len(weak),'strong_components':len(strong),
        'largest_weak_component_nodes':max(map(len,weak),default=0),
        'largest_strong_component_nodes':max(map(len,strong),default=0),
        'degree_distribution':dict(sorted(Counter(d for n,d in graph.degree()).items())),
        'isolated_nodes':[str(n) for n in nx.isolates(graph)],
        'directed_dead_ends':[str(n) for n in graph if graph.out_degree(n)==0 and graph.in_degree(n)>0],
        'physical_neighbour_terminals':[str(n) for n in graph if len((set(graph.predecessors(n))|set(graph.successors(n)))-{n})==1],
        'self_loops':nx.number_of_selfloops(graph),
        'parallel_directed_pairs':sum(c>1 for c in pairs.values()),
        'additional_parallel_edges':sum(c-1 for c in pairs.values()),
        'identifiable_oneway_edges':sum(v is True or str(v).lower()=='true' for v in one_way),
        'unknown_oneway_edges':sum(v not in (True,False,'True','False','true','false') for v in one_way),
        'invalid_metric_lengths':0,'mapping_complete':sum(len(v['edges']) for v in physical.values())==graph.number_of_edges(),
        'ambiguous_physical_segments':[p for p,v in physical.items() if v['ambiguous']],
        'endpoint_derived_geometries':sum(d.get('geometry_origin')!='source_geometry' for *_,d in graph.edges(keys=True,data=True)),
        'directed_length_m':math.fsum(d['metric_length_m'] for *_,d in graph.edges(keys=True,data=True)),
        'physical_length_m':math.fsum(next(d['metric_length_m'] for *_,d in graph.edges(keys=True,data=True) if d['physical_segment_id']==p) for p in physical),
        'limitation':'Physical references use source OSM identity and geometry, not a surveyed asset inventory. Baseline components and terminals are not storm damage.'}


def baseline_components(graph, associations):
    result = {'weak':[],'strong':[],'nodes':[], 'simulation_ready':False}
    memberships = {}
    for kind,groups in [('weak',nx.weakly_connected_components(graph)),('strong',nx.strongly_connected_components(graph))]:
        memberships[kind] = {}
        for group in sorted(groups,key=lambda g:sorted(map(str,g))):
            members = sorted(map(str,group))
            identity = stable_id(kind,members)
            for node in members:
                memberships[kind][node] = identity
            mask = associations.associated_node_id.isin(members)
            result[kind].append({'component_id':identity,'node_ids':members,'node_count':len(members),
                'associated_cells':int(mask.sum()),'associated_population':math.fsum(associations.loc[mask,'population_estimate']),
                'area_weighted_population':math.fsum(associations.loc[mask,'area_weighted_estimate'])})
    for node in sorted(graph,key=str):
        result['nodes'].append({'node_id':str(node),'weak_component':memberships['weak'][str(node)],
            'strong_component':memberships['strong'][str(node)],
            'reachable_other_nodes':len(nx.descendants(graph,node))})
    result['reachable_ordered_node_pairs'] = sum(n['reachable_other_nodes'] for n in result['nodes'])
    result['unreachable_ordered_node_pairs'] = len(graph)*(len(graph)-1)-result['reachable_ordered_node_pairs']
    result['uncertain_association_population'] = math.fsum(associations.population_estimate)
    result['unassociated_population'] = math.fsum(associations.loc[associations.associated_node_id.isna(),'population_estimate'])
    result['limitation'] = 'Weak connectivity does not establish directed access. No verified facilities or actual access paths are available.'
    return result


def boundary_diagnostics(graph, study_geometry, band_m=100):
    geometries = [d['geometry'] for *_,d in graph.edges(keys=True,data=True)]
    if not geometries:
        raise ValueError('Boundary assessment requires actual road geometries')
    bounds = (min(g.bounds[0] for g in geometries),min(g.bounds[1] for g in geometries),
              max(g.bounds[2] for g in geometries),max(g.bounds[3] for g in geometries))
    boundary = box(*bounds).boundary
    adjacent = []
    for n,d in graph.nodes(data=True):
        point = Point(d['x'],d['y'])
        if point.distance(boundary)<=band_m or point.distance(study_geometry.boundary)<=band_m:
            adjacent.append({'node_id':str(n),'distance_to_geometry_extent_boundary_m':point.distance(boundary),
                'distance_to_study_boundary_m':point.distance(study_geometry.boundary),
                'outside_study':not study_geometry.covers(point),'external_connection_verified':False})
    return {'metric_crs':'EPSG:3067','graph_geometry_bounds':list(bounds),'study_bounds':list(study_geometry.bounds),
        'engineering_boundary_band_m':band_m,'potential_boundary_adjacent_nodes':adjacent,
        'roads_extending_outside_study':sum(not study_geometry.covers(g) for g in geometries),
        'method':'Distance to road-geometry envelope boundary OR circular study boundary; the envelope is a proxy, not a verified original acquisition polygon.',
        'adequacy':'Adequate for prototype connectivity and routing within this extract only.',
        'limitation':'Missing external alternatives can bias routes and component interpretation. Potential boundary nodes are not verified external connections; no community isolation can be inferred.',
        'recommendation':'Acquire a larger contextual road network in a separately authorized phase.'}
