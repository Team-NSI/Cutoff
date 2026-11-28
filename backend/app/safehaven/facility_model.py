"""Metric association and conservative, time-qualified public destination labels."""
from datetime import datetime,timezone
from pyproj import Transformer
from shapely.geometry import Point,box
from backend.app.routing.baseline import nearby_node
from backend.app.schemas.safehaven import FacilityAssociation


def destination_status(facility,as_of=None):
 as_of=as_of or datetime.now(timezone.utc)
 def current(value,evidence):
  return value!='unknown' and evidence is not None and evidence.observation_at is not None and evidence.observation_at<=as_of and evidence.checked_at<=as_of and evidence.valid_until is not None and evidence.valid_until>as_of
 available=current(facility.availability,facility.availability_evidence)
 ready=current(facility.readiness,facility.readiness_evidence)
 official=facility.emergency_designation!='unknown' and facility.designation_evidence is not None and facility.designation_evidence.checked_at<=as_of and (facility.designation_evidence.valid_until is None or facility.designation_evidence.valid_until>as_of)
 verified=official and available and ready and facility.availability=='open' and facility.readiness=='ready'
 return {'existence':'public_source_supported','published_category':facility.published_category,
  'official_emergency_designation':facility.emergency_designation if official else 'unknown',
  'current_availability':facility.availability if available else 'unknown',
  'current_readiness':facility.readiness if ready else 'unknown',
  'verified_emergency_destination':verified,'classification':'verified_emergency_destination' if verified else 'verified_public_facility',
  'availability_unknown':not available,'capacity':facility.capacity if facility.capacity_evidence and facility.capacity_evidence.valid_until and facility.capacity_evidence.valid_until>as_of and facility.capacity_evidence.checked_at<=as_of else None,
  'space_guaranteed':False,'as_of_utc':as_of.isoformat(),
  'interpretation':'Source-backed designation/status evidence, not a guarantee of current suitability, space, entrance access or safe passage.'}


def associate_facility(graph,facility,boundary_ids,maximum_distance_m=250):
 import math
 if not math.isfinite(maximum_distance_m) or maximum_distance_m<=0: raise ValueError('Positive finite association threshold required')
 x,y=Transformer.from_crs(4326,3067,always_xy=True).transform(facility.longitude,facility.latitude)
 node,distance=nearby_node(graph,x,y)
 geometries=[d['geometry'] for *_,d in graph.edges(keys=True,data=True)]
 bounds=(min(g.bounds[0] for g in geometries),min(g.bounds[1] for g in geometries),max(g.bounds[2] for g in geometries),max(g.bounds[3] for g in geometries)) if geometries else None
 # Micrometre tolerance accommodates CRS round-trip noise at envelope edges;
 # it does not add geographic road coverage or invent a connection.
 within=bool(bounds and box(*bounds).buffer(1e-6).covers(Point(x,y)))
 accepted=node is not None and distance<=maximum_distance_m and within
 return FacilityAssociation(facility_id=facility.facility_id,associated_node_id=str(node) if accepted else None,
  nearest_node_id=str(node) if node is not None else None,distance_m=distance,maximum_distance_m=maximum_distance_m,
  association_valid=accepted,within_road_geometry_envelope=within,potential_boundary_node=str(node) in boundary_ids,
  reason='Proximity-only association; entrance and mode permissions unverified' if accepted else 'Outside existing geometry envelope, beyond association threshold or no network nodes')
