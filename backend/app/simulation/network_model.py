"""Preserve source topology and enrich a separate metric baseline graph."""
from copy import deepcopy
import math
import geopandas as gpd
import networkx as nx
import osmnx as ox
from backend.app.geospatial.road_preprocessing import stable_id, identifier


def copy_network(graph):
    return deepcopy(graph)


def load_network(graph_path, features_path):
    source = ox.load_graphml(graph_path)
    if not isinstance(source, nx.MultiDiGraph):
        raise ValueError('A directed multigraph is required')
    graph = copy_network(source)
    nodes = gpd.read_file(features_path, layer='nodes')
    edges = gpd.read_file(features_path, layer='directed_edges')
    if nodes.crs.to_epsg() != 3067 or edges.crs.to_epsg() != 3067:
        raise ValueError('Metric preprocessing CRS must be EPSG:3067')
    lookup = {(str(u), str(v), str(k)): (u,v,k) for u,v,k in graph.edges(keys=True)}
    if len(lookup) != len(edges) or set(lookup) != set(zip(edges.u, edges.v, edges.key)):
        raise ValueError('Preprocessed keyed edges differ from the source')
    if set(nodes.node_id) != {str(n) for n in graph} or not nodes.node_id.is_unique or not edges.edge_id.is_unique:
        raise ValueError('Node or edge identity mismatch')
    ids = {str(n):n for n in graph}
    for row in nodes.to_dict('records'):
        graph.nodes[ids[row['node_id']]].update(source_x=row['source_x'], source_y=row['source_y'],
            source_crs=row['source_crs'], x=row['easting'], y=row['northing'])
    for row in edges.to_dict('records'):
        u,v,k = lookup[(row['u'],row['v'],row['key'])]
        expected = stable_id('edge', [identifier(u),identifier(v),identifier(k)])
        if row['edge_id'] != expected:
            raise ValueError('Unstable edge identity')
        # Original source attributes remain intact; analysis attributes have explicit names.
        original_geometry = source.edges[u,v,k].get('geometry')
        graph.edges[u,v,k]['source_geometry_wkt'] = original_geometry.wkt if original_geometry is not None else ''
        graph.edges[u,v,k].update({name:value for name,value in row.items()
            if name not in ('u','v','key','highway','name','bridge','tunnel','access','oneway')})
    graph.graph['source_crs'] = str(source.graph['crs'])
    graph.graph['crs'] = 'EPSG:3067'
    validate_network(graph)
    return graph


def physical_mapping(graph):
    from shapely import normalize
    mapping = {}
    evidence = {}
    for u,v,k,d in graph.edges(keys=True,data=True):
        segment = d['physical_segment_id']
        osm = d.get('osmid')
        osm_identity = tuple(sorted(map(str,osm))) if isinstance(osm,list) else (str(osm),)
        signature = (tuple(sorted((str(u),str(v)))), normalize(d['geometry']).wkb_hex,
                     osm_identity)
        if segment in evidence and evidence[segment] != signature:
            raise ValueError('Physical segment combines incompatible road evidence')
        evidence[segment] = signature
        item = mapping.setdefault(segment, {'edges':[], 'ambiguous':False,
            'mapping_basis':'OSM identity, endpoints and normalized metric geometry',
            'surveyed_asset_verified':False, 'geometry_origins':[]})
        if d.get('geometry_origin') not in item['geometry_origins']:
            item['geometry_origins'].append(d.get('geometry_origin'))
        item['edges'].append({'u':str(u),'v':str(v),'key':str(k),'edge_id':d['edge_id']})
    for item in mapping.values():
        item['edges'].sort(key=lambda e:e['edge_id'])
        directions = [(e['u'],e['v']) for e in item['edges']]
        item['ambiguous'] = len(directions) != len(set(directions))
        item['geometry_origins'].sort(key=str)
    return mapping


def validate_network(graph):
    if not isinstance(graph,nx.MultiDiGraph):
        raise ValueError('A directed multigraph is required')
    from pyproj import CRS
    if CRS.from_user_input(graph.graph.get('crs')).to_epsg() != 3067:
        raise ValueError('Analytical network CRS must be EPSG:3067')
    for n,d in graph.nodes(data=True):
        if not all(math.isfinite(float(d.get(c,float('nan')))) for c in ('x','y')):
            raise ValueError('Invalid metric node coordinates')
    identities = set()
    for u,v,k,d in graph.edges(keys=True,data=True):
        length = d.get('metric_length_m')
        geom = d.get('geometry')
        if length is None or not math.isfinite(length) or length <= 0:
            raise ValueError('Missing or invalid metric length')
        if geom is None or geom.geom_type != 'LineString' or geom.is_empty or not geom.is_valid or not math.isclose(geom.length,length,rel_tol=0,abs_tol=1e-6):
            raise ValueError('Invalid metric edge geometry')
        if not d.get('physical_segment_id') or not d.get('edge_id') or d['edge_id'] in identities:
            raise ValueError('Missing or duplicated mapping identity')
        identities.add(d['edge_id'])
    return True
