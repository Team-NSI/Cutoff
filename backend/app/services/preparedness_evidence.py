"""Minimized aggregate evidence from local checksum-verified impact/simulation snapshots."""
import json
import math
import pandas as pd
from backend.app.schemas.preparedness import EvidenceRecord,EvidencePackage,LIMITATIONS
from backend.app.services.dataset_service import DatasetService
from backend.app.services.impact_service import read_impact,folder_for,code_hashes as impact_hashes
from backend.app.services.simulation_service import (read_simulation,snapshot_folder,saved_layers,verify_recorded_sources,SnapshotConflict)
from backend.app.geospatial.raster_io import sha256
from backend.app.ai.preparedness_rules import digest,validate_package


def aggregate_evidence(settings,impact_id):
 service=DatasetService(settings)
 impact=read_impact(service,impact_id); summary=impact['summary']
 if impact['identity']['code']!=impact_hashes():
  raise SnapshotConflict('Impact model version differs from current implementation; use a compatible saved impact')
 simulation=read_simulation(service,summary['simulation_id'])
 if simulation['request']['scenario_id']!=summary['scenario_id'] or simulation['simulation_id']!=impact['identity']['request']['simulation_id']:
  raise ValueError('Impact and scenario/simulation identities differ')
 sim_folder=snapshot_folder(service,simulation['simulation_id'])
 if sha256(sim_folder/'result.json')!=impact['identity']['simulation_result_checksum'] or sha256(sim_folder/'artifacts.json')!=impact['identity']['simulation_artifact_manifest_checksum']:
  raise ValueError('Impact references a different simulation snapshot')
 verify_recorded_sources(service,simulation['source_records'])
 pop=impact['identity']['population_artifact']
 if sha256(service.resolve_path(pop['local_path']))!=pop['sha256_checksum']:
  raise ValueError('Recorded population artifact changed')
 impact_folder=folder_for(service,impact_id)
 records=[]; inputs={'impact_result':sha256(impact_folder/'result.json'),
  'impact_manifest':sha256(impact_folder/'artifacts.json'),'simulation_result':sha256(sim_folder/'result.json'),
  'simulation_manifest':sha256(sim_folder/'artifacts.json'),'population_associations':pop['sha256_checksum']}
 base={'scenario_id':summary['scenario_id'],'simulation_id':summary['simulation_id'],'impact_id':impact_id}
 assumptions=simulation['applied_hypothetical_changes']
 timestamp=simulation['exposure_context']['weather']['timestamp_utc']
 def add(key,category,kind,value,unit,source,availability='available',limitations=None,geographic=None,observed=None,provenance=None):
  identity={**base,'metric':key,'source':source,'value':value,'availability':availability,
   'kind':kind,'provenance':provenance or {}}
  records.append(EvidenceRecord(evidence_id=digest('finding',identity),metric=key,category=category,
   evidence_kind=kind,**base,value=value,unit=unit,source=source,availability=availability,
   geographic_reference=geographic,observation_timestamp=observed,
   provenance=provenance or {},assumptions=assumptions,limitations=limitations or LIMITATIONS))
 total=summary['full_cell']; categories=total['categories']
 cell_evidence=impact['evidence']
 if len(cell_evidence)!=summary['included_cell_count'] or len({r['cell_id'] for r in cell_evidence})!=len(cell_evidence):
  raise ValueError('Phase 8 cell evidence is incomplete or duplicated')
 for row in cell_evidence:
  if row['impact_id']!=impact_id or row['simulation_id']!=simulation['simulation_id'] or row['finding'] not in categories:
   raise ValueError('Cell evidence belongs to inconsistent impact/simulation/categories')
 for key,value in categories.items():
  rows=[r for r in cell_evidence if r['finding']==key]
  if len(rows)!=value['cell_count'] or not math.isclose(math.fsum(r['estimated_population'] for r in rows),value['estimated_population'],rel_tol=0,abs_tol=1e-9):
   raise ValueError('Phase 8 evidence and summary metrics differ')
 newly_lost=math.fsum(categories[k]['estimated_population'] for k in ('modelled_accessibility_lost','boundary_uncertain_impact'))
 if not math.isclose(newly_lost,summary['indicators']['newly_lost_including_boundary_uncertain_population'],rel_tol=0,abs_tol=1e-9):
  raise ValueError('Population loss indicators disagree with exclusive categories')
 if sum(c['cell_count'] for c in categories.values())!=summary['included_cell_count'] or abs(total['conservation_difference'])>1e-9 or abs(total['association_conservation_difference'])>1e-9:
  raise ValueError('Population conservation evidence is inconsistent')
 if summary['scenario_assumptions']!=assumptions: raise ValueError('Impact/simulation hypothetical assumptions differ')
 population={'included_population':total['included_population'],'associated_population':total['associated_population'],
  'unassociated_population':total['unassociated_population'],'newly_lost_population':newly_lost,
  'unassociated_cells':summary['unassociated_cell_count'],'included_cells':summary['included_cell_count'],
  'associated_cells':summary['associated_cell_count'],'boundary_uncertain_population':categories['boundary_uncertain_impact']['estimated_population'],
  'categories':categories,'conservation_difference':total['conservation_difference'],
  'association_conservation_difference':total['association_conservation_difference'],
  'area_weighted_sensitivity':summary['area_weighted_sensitivity'],
  'structural_only':summary['methodology']['accessibility_definition']=='structural_directed_reachability_changes',
  'methodology':summary['methodology'],'uses_ghsl_estimates':True,'reference_nodes':summary['reference_nodes'],
  'component_population':{kind:[{k:c[k] for k in ('scenario_component_id','associated_cell_count','associated_population_estimate','contains_potential_boundary_nodes')}
    for c in impact['components'][kind]] for kind in ('weak','strong')}}
 add('population','population','calculated_consequence',population,'estimated people / native cells',
  'impact:'+impact_id,geographic=f'/api/v1/impact/{impact_id}/layers',provenance={'source_ids':['ghsl_population','population_associations'],
   'population_reference_year':None,'checksum':pop['sha256_checksum'],
   'upstream_evidence_reference':summary['source_provenance'].get('summary_evidence_id',f'/api/v1/impact/{impact_id}/summary')})
 counts=('node_count','directed_edge_count','weak_component_count','strong_component_count','reachable_ordered_node_pairs','physical_availability')
 add('simulation','simulation','hypothetical_assumptions',{'scenario_type':simulation['request']['scenario_type'],
  'explicit_assumptions':assumptions,'baseline':{k:simulation['baseline'][k] for k in counts},
  'scenario':{k:simulation['scenario'][k] for k in counts},
  'component_count_changes':{k:simulation['component_comparison'][k] for k in ('weak_component_count_change','strong_component_count_change','nodes_with_changed_component_membership')},
  'lost_directed_pairs':simulation['reachability_comparison']['lost_ordered_node_pairs']},'nodes / keyed edges / modelled pairs',
  'simulation:'+simulation['simulation_id'],geographic=f"/api/v1/simulations/{simulation['simulation_id']}/layers",provenance={'checksum':inputs['simulation_result']})
 boundary=simulation['boundary_uncertainty']
 add('boundary','boundary','calculated_consequence',{'potential_boundary_nodes':len(boundary['potential_boundary_node_ids']),
  'boundary_uncertain_population':population['boundary_uncertain_population'],'affected_component_count':len(boundary['affected_components']),
  'external_connectivity_unverified':True,'limited_network_extent':True,
  'boundary_method':boundary['method'],'engineering_boundary_band_m':boundary['engineering_boundary_band_m']},
  'potential road nodes / estimated people','simulation:'+simulation['simulation_id'],geographic=f"/api/v1/simulations/{simulation['simulation_id']}/layers?layer=component_nodes")
 # Only aggregate per-cell direction indicators; do not copy cell geometry or individual rows into the plan.
 layer=json.loads((impact_folder/'population_impact.geojson').read_text()); rows=[f['properties'] for f in layer['features']]
 associated=[r for r in rows if r.get('associated_node_id') is not None]
 keys=('baseline_outbound_access_available','baseline_inbound_access_available','scenario_outbound_access_available',
  'scenario_inbound_access_available','baseline_outbound_reachable_nodes','baseline_inbound_reachable_nodes',
  'scenario_outbound_reachable_nodes','scenario_inbound_reachable_nodes')
 usable=[r for r in associated if all(r.get(k) is not None for k in keys)]
 if usable:
  differing=[r for r in usable if any(r[a]!=r[b] for a,b in zip(keys[::2],keys[1::2]))]
  value={'differing_accessibility_cells':len(differing),'represented_estimated_population':math.fsum(r['population_estimate'] for r in differing),
   'evaluated_associated_cells':len(usable),'unavailable_associated_cells':len(associated)-len(usable),
   'definition':'Difference in inbound/outbound availability or reachable-node count at baseline or scenario; not actual assistance access.'}
  add('direction','direction','calculated_consequence',value,'cells / estimated people','impact:'+impact_id,
   availability='partial' if len(usable)!=len(associated) else 'available')
 else: add('direction','direction','unknown_information',None,'cells','impact:'+impact_id,availability='unavailable')
 route=simulation['route_comparison']
 if route is None:
  add('route','route','unknown_information',{'data_gap':'No route origin/destination was requested in the saved simulation; no route comparison is available.'},
   'm','simulation:'+simulation['simulation_id'],availability='unavailable')
 else:
  value={'route_lost':route['baseline_route_lost_within_model'],'baseline_available':route['baseline']['available'],
   'scenario_available':route['scenario']['available'],'baseline_distance_m':route['baseline']['distance_m'],
   'scenario_distance_m':route['scenario']['distance_m'],'distance_difference_m':route['distance_difference_m'],
   'distance_changed':route['distance_difference_m'] is not None and route['distance_difference_m']!=0,
   'origin':route['origin'],'destination':route['destination']}
  add('route','route','calculated_consequence',value,'m','simulation:'+simulation['simulation_id'],
   geographic=f"/api/v1/simulations/{simulation['simulation_id']}/layers?layer=scenario_route")
 roads=saved_layers(service,simulation['simulation_id'])['scenario_roads']['features']
 classes={}; upper=[]
 for feature in roads:
  props=feature['properties']; label=props['relative_exposure_class']
  classes[label]=classes.get(label,0)+1
  if label=='relative_upper': upper.append(props['physical_segment_id'])
 heights=sum(f['properties'].get('height_available') is False for f in roads)
 context=simulation['exposure_context']
 add('environment','environment','computed_exposure',{'upper_class_segments':len(upper),'relative_class_counts':classes,
  'physical_reference_ids':sorted(upper),'reference_order':'lexical identity only; no targeting or disruption optimisation',
  'selected_summary':context['selected_exposure_summary'],'configuration':{'model_version':context['exposure_model_version'],
   'road_buffer_metres':context['road_buffer_metres'],'wind_reference_mps':context['wind_reference_mps']},
  'classification_reference':context['classification_reference'],'forest_height_unavailable_segments':heights,
  'tree_cover_summary':{'mean_of_segment_means_percent':sum(f['properties']['tree_mean'] for f in roads if f['properties']['tree_mean'] is not None)/sum(f['properties']['tree_mean'] is not None for f in roads) if any(f['properties']['tree_mean'] is not None for f in roads) else None}},
  'relative index / physical references','simulation exposure snapshot',observed=timestamp,
  geographic=f"/api/v1/simulations/{simulation['simulation_id']}/layers?layer=scenario_roads",
  provenance={'source_ids':['tree_cover_density','luke_forest','fmi_weather'],'exposure_generation':simulation['identity']['exposure_run_id']})
 # The recorded series is already checksum-verified; retain exact station/time and missing parameters.
 weather_record=simulation['source_records'].get('hannes_observations')
 if weather_record:
  weather=pd.read_csv(service.resolve_path(weather_record['local_path']),dtype={'station_id':str})
  chosen=weather[pd.to_datetime(weather.timestamp,utc=True)==pd.Timestamp(timestamp)]
  if chosen.duplicated(['station_id','parameter']).any(): raise ValueError('Duplicate weather evidence')
  observed={r.parameter:None if pd.isna(r.value) else float(r.value) for r in chosen.itertuples()}
  actual=context['weather']
  if observed.get('wg_10min')!=actual['wind_gust_mps']: raise ValueError('Observed weather differs from simulation context')
  missing=[k for k,v in observed.items() if v is None]
  for k in ('wg_10min','ws_10min','wd_10min','t2m','snow_aws'):
   if k not in observed: missing.append(k)
  add('weather','weather','observed_measurement',{'station_id':actual['station_id'],'observations':observed,
   'gust_mps':actual['wind_gust_mps'],'ordinary_speed_mps':actual['ordinary_wind_speed_mps'],
   'ordinary_direction_deg':actual['ordinary_wind_direction_deg'],'gust_direction_deg':None,
   'temperature_degC':observed.get('t2m'),'missing_parameters':sorted(set(missing)),
   'data_gap':'Missing weather parameters: '+(', '.join(sorted(set(missing))) if missing else 'none in the recorded core series')+'. Gust direction is unmeasured; no values are imputed.',
   'distance_to_study_centre_m':context['station_distance_to_study_centre_m'],
   'forecast':False,'station_representativeness':'Contextual station; road-level spatial wind is not measured.'},
   'm/s; degrees; degC; cm; m','hannes_observations',availability='partial' if missing else 'available',observed=timestamp,
   provenance={'checksum':weather_record['sha256_checksum'],'units':{'wg_10min':'m/s','ws_10min':'m/s','wd_10min':'degrees','t2m':'degC','snow_aws':'cm'}})
 else:
  missing=['recorded_weather_series']
  add('weather','weather','unknown_information',None,'station observations','simulation source records',availability='unavailable')
 # Facility source existence is not current emergency readiness. No unsupported inventory parser/claims.
 facility=service.get('osm_facilities'); facility_provenance={'source_dataset_id':'osm_facilities','registered_status':facility.status if facility else 'unregistered'}
 inventory=False
 if facility and facility.status=='validated' and facility.validation and facility.validation.valid and facility.data_category=='real' and facility.local_path:
  if service.fingerprint(facility)['sha256_checksum']!=facility.sha256_checksum: raise ValueError('Facility checksum mismatch')
  inventory=True; inputs['osm_facilities']=facility.sha256_checksum; facility_provenance['checksum']=facility.sha256_checksum
 add('facilities','facilities','unknown_information',{'verified_published_inventory_present':inventory,
  'emergency_readiness_verified':False,'operational_availability':None,
  'data_gap':'No verified current emergency facility readiness/availability evidence is supported by the existing artifacts.'},
  'availability unknown','dataset registry facility metadata',availability='partial',provenance=facility_provenance)
 add('limitations','limitations','published_source',{'environmental_limitations_present':True,
  'missing_weather_parameters':missing,'unavailable_height_segments':heights,
  'mixed_reference_years':True,'station_representativeness_limited':True,
  'reference_years':{},
  'data_gap':'Environmental evidence has missing parameters/height and mixed-year/contextual-station limitations.'},
  'source reference years / missing indicators','recorded source provenance',availability='partial')
 # Source years above are replaced by recorded metadata, not assumed contemporary values.
 exposure_record=simulation['source_records'].get('exposure_model_report')
 if exposure_record:
  metadata=json.loads(service.resolve_path(exposure_record['local_path']).read_text())['source_metadata']
  records[-1].value['reference_years']={k:v.get('reference_year') for k,v in metadata.items()}
  known_years={v.get('reference_year') for v in metadata.values() if v.get('reference_year') is not None}
  records[-1].value['mixed_reference_years']=len(known_years)>1
  records[0].provenance['population_reference_year']=metadata.get('ghsl_population',{}).get('reference_year')
 for record in records:
  record.evidence_id=digest('finding',record.model_dump(mode='json',exclude={'evidence_id'}))
 identity={'impact_id':impact_id,'simulation_id':simulation['simulation_id'],'input_checksums':inputs,
  'impact_model_version':summary['request']['model_version'],'simulation_model_versions':simulation['model_versions']}
 content={'identity':identity,'records':[r.model_dump(mode='json') for r in records],'limitations':LIMITATIONS}
 package=EvidencePackage(evidence_package_id=digest('evidence',content),**base,**content)
 return validate_package(package)
