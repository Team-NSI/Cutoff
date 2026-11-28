"""Distance-only directed routing; proximity does not establish actual access."""
import math
import networkx as nx
from pyproj import Transformer
from shapely.geometry import MultiLineString, mapping
from shapely import transform


def resolve_node(graph, value):
    candidates = [n for n in graph if str(n) == str(value)]
    if len(candidates) != 1:
        raise ValueError('Unknown or ambiguous network node identifier')
    return candidates[0]


def nearby_node(graph, x, y):
    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError('Coordinates must be finite EPSG:3067 metres')
    if not graph:
        return None, None
    node = min(graph, key=lambda n:(math.hypot(graph.nodes[n]['x']-x,graph.nodes[n]['y']-y),str(n)))
    return node, math.hypot(graph.nodes[node]['x']-x,graph.nodes[node]['y']-y)


def shortest_route(graph, origin, destination):
    origin,destination = resolve_node(graph,origin),resolve_node(graph,destination)
    path = nx.shortest_path(graph,origin,destination,weight='metric_length_m')
    selected = []
    geometries = []
    for u,v in zip(path,path[1:]):
        key,data = min(graph[u][v].items(),key=lambda item:(item[1]['metric_length_m'],item[1]['edge_id']))
        selected.append({'u':str(u),'v':str(v),'key':str(key),'edge_id':data['edge_id'],
                         'distance_m':data['metric_length_m']})
        geometries.append(data['geometry'])
    geometry = transform(MultiLineString(geometries),Transformer.from_crs(3067,4326,always_xy=True).transform,interleaved=False) if geometries else None
    return {'type':'Feature','geometry':mapping(geometry) if geometry else None,
            'properties':{'origin':str(origin),'destination':str(destination),
                'node_ids':[str(n) for n in path], 'edges':selected,
                'distance_m':math.fsum(e['distance_m'] for e in selected),
                'limitation':'Modelled directed connectivity; safe passage and actual access are not verified.',
                'simulation_ready':False}}
