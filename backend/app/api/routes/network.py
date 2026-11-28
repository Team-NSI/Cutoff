"""Read existing baseline artifacts; never run preprocessing over HTTP."""
import json
from fastapi import APIRouter, HTTPException, Query, Request
import networkx as nx
from backend.app.schemas.network import (RouteRequest,NetworkStatus,NetworkSummary,
    NetworkFeature,NetworkFeatureCollection)
from backend.app.services.dataset_service import DatasetService, RegistryError
from backend.app.services.network_service import network_status,read_network,REPORT_PATH
from backend.app.routing.baseline import shortest_route

router = APIRouter(prefix='/network',tags=['network'])


def available(request):
    try:
        settings = request.app.state.settings
        if not network_status(settings)['network_ready']:
            raise ValueError('Network is not current')
        return settings
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Validated baseline network is unavailable; run the offline build') from None


@router.get('/status',response_model=NetworkStatus)
def status(request:Request):
    try:
        return network_status(request.app.state.settings)
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Network metadata is unavailable or invalid') from None


@router.get('/summary',response_model=NetworkSummary)
def summary(request:Request):
    settings = available(request)
    try:
        service = DatasetService(settings)
        report = json.loads(service.resolve_path(REPORT_PATH).read_text())
        return {k:report[k] for k in ('run_id','configuration','topology','population','boundary','baseline_connectivity','limitations','network_ready','simulation_ready')}
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Network summary is unavailable or invalid') from None


def feature_page(request,kind,offset,limit):
    settings = available(request)
    try:
        import geopandas as gpd
        from shapely.geometry import Point
        if kind == 'population-associations':
            service = DatasetService(settings)
            entry = service.get('population_associations_geojson')
            # Read the already exported geographic file, not a new spatial analysis.
            features = json.loads(service.resolve_path(entry.local_path).read_text())['features']
        else:
            graph = read_network(settings)
            if kind == 'nodes':
                records = [{'node_id':str(n),'geometry':Point(d['x'],d['y'])} for n,d in sorted(graph.nodes(data=True),key=lambda item:str(item[0]))]
            else:
                records = [{'u':str(u),'v':str(v),'key':str(k),'edge_id':d['edge_id'],
                    'physical_segment_id':d['physical_segment_id'],'metric_length_m':d['metric_length_m'],
                    'oneway':d.get('oneway'),'geometry_origin':d.get('geometry_origin'),'geometry':d['geometry']}
                    for u,v,k,d in sorted(graph.edges(keys=True,data=True),key=lambda item:item[3]['edge_id'])]
            features = json.loads(gpd.GeoDataFrame(records,crs=3067).to_crs(4326).to_json(drop_id=True,na='null'))['features']
        return {'type':'FeatureCollection','features':features[offset:offset+limit],
            'total':len(features),'offset':offset,'limit':limit,'simulation_ready':False}
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Network features are unavailable or invalid') from None


@router.get('/nodes',response_model=NetworkFeatureCollection)
def nodes(request:Request,offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    return feature_page(request,'nodes',offset,limit)


@router.get('/edges',response_model=NetworkFeatureCollection)
def edges(request:Request,offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    return feature_page(request,'edges',offset,limit)


@router.get('/population-associations',response_model=NetworkFeatureCollection)
def associations(request:Request,offset:int=Query(0,ge=0),limit:int=Query(500,ge=1,le=5000)):
    return feature_page(request,'population-associations',offset,limit)


@router.post('/route',response_model=NetworkFeature)
def route(body:RouteRequest,request:Request):
    settings = available(request)
    try:
        graph = read_network(settings)
    except (OSError,ValueError,KeyError,TypeError,RegistryError):
        raise HTTPException(503,'Baseline graph is unavailable or invalid') from None
    try:
        return shortest_route(graph,body.origin,body.destination)
    except ValueError:
        raise HTTPException(404,'Unknown network node identifier') from None
    except nx.NetworkXNoPath:
        raise HTTPException(409,'Destination is unreachable in the directed baseline extract') from None
