"""Export the actual application OpenAPI and an endpoint-by-endpoint frontend inventory."""
import argparse
import json
from pathlib import Path
from backend.app.main import create_app
from backend.app.config import Settings
from backend.app.services.preprocessing_service import atomic_json


def group(path):
 if path.endswith('/health') or path=='/health': return 'Health'
 if '/galileo/' in path and '/safehaven/' not in path: return 'Galileo modelled geometry'
 if path.endswith('/status') and path.count('/')==3: return 'Application integration'
 if '/satellite/' in path: return 'Satellite observations'
 if '/safehaven/galileo/' in path: return 'Galileo capability'
 if '/safehaven/alerts/' in path: return 'Warning exercise preview'
 for fragment,title in [('datasets','Datasets'),('preprocessing','Preprocessing'),('network','Network'),('exposure','Exposure'),('scenarios','Scenarios'),('simulations','Simulations'),('impact','Population impact'),('preparedness','Preparedness'),('safehaven','SafeHaven')]:
  if '/'+fragment in path: return title
 return 'Application integration'


def errors(path,method):
 # Document actual HTTPException/validation behavior inspected in the route implementations;
 # existing OpenAPI declares only a subset, which is reported separately below.
 if path.endswith('/health'): return []
 if path=='/health': return []
 if '/galileo/' in path and '/safehaven/' not in path:
  return [] if path.endswith('/status') else [422,503]
 if '/satellite/' in path:
  if path.endswith('/status'): return []
  return [422,503] if '/previews/' in path or path.endswith('/layers') else [503]
 if path.endswith('/datasets'): return [503]
 if '/datasets/' in path: return [503] if path.endswith('/status') else [404,503]
 if '/preprocessing/' in path: return [404,503] if path.endswith('/report') else [503]
 if '/network/' in path:
  if path.endswith('/route'): return [404,409,422,503]
  return [422,503] if any(path.endswith('/'+s) for s in ('nodes','edges','population-associations')) else [503]
 if '/exposure/' in path:
  if path.endswith('/status') or path.endswith('/sensitivity'): return [503]
  return [404,422,503]
 if path.endswith('/scenarios'): return [503]
 if path.endswith('/simulations/status') or path.endswith('/impact/status'): return []
 if '/simulations' in path:
  return [404,409,422,503] if method=='post' else [404,422,503]
 if '/impact' in path: return [404,409,422,503] if method=='post' else [404,422,503]
 if '/preparedness/' in path:
  if path.endswith('/status'): return [503]
  return [404,409,422,503]
 if '/safehaven/' in path:
  if path.endswith('/galileo/status'): return []
  if path.endswith('/status') or path.endswith('/facilities') or path.endswith('/layers'): return [503]
  return [404,409,422,503] if method=='post' else [404,422,503]
 return []

CONTEXT={
 'Health':('None; liveness only','Does not establish data/scientific/operational readiness.'),
 'Application integration':('Existing status services and validated local artifacts','Read capabilities independently; no operational all-clear or frontend rendering claim.'),
 'Satellite observations':('Validated local Sentinel-1 before/after pair and offline analysis generation','Exploratory observed radar change; no damage/closure attribution. GeoJSON longitude/latitude; PNG previews are labeled engineering images, not georeferenced map tiles. No HTTP acquisition/build.'),
 'Datasets':('Local manifest','Required-source validation checklist; optional pending sources remain unavailable. Legacy simulation_ready=false is conservative.'),
 'Preprocessing':('Current preprocessing config/report and registered inputs','Read-only; does not run acquisition/preprocessing. Analysis geometry EPSG:3067.'),
 'Network':('Current validated baseline network','Directed metric distances; no travel times or safe passage; geographic outputs EPSG:4326.'),
 'Exposure':('Registered stored exposure generation and actual event observations','Uncalibrated relative index, not failure probability; fixed peak class boundaries. Timestamp must have an offset and exist.'),
 'Scenarios':('Local scenario plus stored exposure timestamps','Historical weather context; no historical closure evidence.'),
 'Simulations':('Scenario, stored exposure, baseline, physical mapping; explicit assumptions for exercise modes','Baseline may contain no changes. Disruptions must be supplied, never inferred; bounded-network consequences only.'),
 'Population impact':('Existing saved compatible simulation plus registered population associations','Fractional GHSL estimates, proximity-only association, exclusive conserved categories; no verified isolation or facility access.'),
 'Preparedness':('Existing impact and matching simulation; local deterministic evidence','Generated draft is immutable; current review state is separate. Review is unauthenticated demo-only, never operational authority.'),
 'SafeHaven':('Approved validated public facilities; routes also need an existing saved simulation and node ID','Public facility is not a verified shelter. Existing-road mode permissions/physical access/safety unverified. No coordinate input/history.'),
 'Galileo capability':('No receiver inputs supported in this version','Unknown Galileo participation, unavailable OSNMA; capability reporting is not signal processing.'),
 'Galileo modelled geometry':('Validated local FINPOS navigation files and precomputed geometry generation','Modelled E1 visibility and dimensionless DOP; no receiver fix, measured accuracy, OSNMA or EWSS reception; no independent full-orbit validation.'),
 'Warning exercise preview':('Matching existing preparedness plan and simulation','CAP-style local Exercise preview; not official, not transmitted/satellite-received, no affected-area invention.'),
}


def schema_label(schema):
 if '$ref' in schema: return schema['$ref'].split('/')[-1]
 if 'anyOf' in schema: return ' | '.join(schema_label(s) for s in schema['anyOf'])
 if schema.get('type')=='array': return 'array of '+schema_label(schema.get('items',{}))
 return schema.get('type','untyped JSON object (current contract)')


def export(spec,output_root):
 root=Path(output_root); root.mkdir(parents=True,exist_ok=True)
 atomic_json(root/'openapi.json',spec)
 lines=['# Actual backend API inventory','',
  'Generated from the current executed OpenAPI contract. Source-inspected HTTP errors supplement OpenAPI-declared responses; not every runtime HTTPException is declared by older routes. An untyped response is documented honestly rather than assigned an invented schema.',
  '',f"OpenAPI version: `{spec['openapi']}`. API application version: `{spec['info']['version']}`.",
  '', 'Interactive documentation: `/docs`, `/redoc`; schema: `/openapi.json`. These documentation routes are not business operations in the OpenAPI paths.', '']
 records=[]; grouped={}
 for path,item in spec['paths'].items():
  for method,operation in item.items():
   if method not in ('get','post','put','patch','delete'): continue
   parameters=item.get('parameters',[])+operation.get('parameters',[])
   body=operation.get('requestBody'); response=operation.get('responses',{}).get('200',{})
   request_schema=(body or {}).get('content',{}).get('application/json',{}).get('schema',{})
   response_schema=response.get('content',{}).get('application/json',{}).get('schema',{})
   response_media='application/json'
   if '/satellite/previews/' in path or '/galileo/previews/' in path:
    response_schema=response.get('content',{}).get('image/png',{}).get('schema',{}); response_media='image/png'
   title=group(path); dependencies,limits=CONTEXT[title]
   record={'method':method.upper(),'path':path,'group':title,'purpose':operation.get('summary') or operation.get('description'),
    'parameters':parameters,'required_path_parameters':[p['name'] for p in parameters if p['in']=='path' and p.get('required')],
    'required_query_parameters':[p['name'] for p in parameters if p['in']=='query' and p.get('required')],
    'request_body_required':bool(body and body.get('required')),'request_body_schema':request_schema,
    'response_schema':response_schema,'response_media_type':response_media,'openapi_declared_responses':list(operation.get('responses',{})),
    'expected_runtime_errors':errors(path,method),'dependencies':dependencies,'limitations':limits}
   records.append(record); grouped.setdefault(title,[]).append(record)
 for title,items in grouped.items():
  lines+=['## '+title,'',CONTEXT[title][0]+'. '+CONTEXT[title][1],'']
  for item in items:
   lines+=['### '+item['method']+' '+item['path'],'',item['purpose'] or 'Current implemented operation.','',
    '- Required path parameters: '+(', '.join('`'+s+'`' for s in item['required_path_parameters']) or 'none')+'.',
    '- Required query parameters: '+(', '.join('`'+s+'`' for s in item['required_query_parameters']) or 'none')+'.']
   if item['parameters']:
    lines+=['- All parameters (actual defaults/constraints are retained in OpenAPI):']
    for p in item['parameters']:
     lines+=['  - `'+p['name']+'` ('+p['in']+'): `'+json.dumps(p.get('schema',{}),separators=(',',':'))+'`'+(' required' if p.get('required') else ' optional')+'.']
   label=schema_label(item['request_body_schema']) if item['request_body_schema'] else 'none'
   required='required' if item['request_body_required'] else 'optional / absent'
   lines+=['- JSON body: **'+label+'**, '+required+'.',
    '- HTTP 200 response ('+item['response_media_type']+'): **'+schema_label(item['response_schema'])+(' (binary PNG)' if item['response_media_type']=='image/png' else '')+'**.',
    '- Expected errors: '+(', '.join(map(str,item['expected_runtime_errors'])) or 'none expected for ordinary valid service execution')+'.',
    '- OpenAPI-declared statuses: '+', '.join(item['openapi_declared_responses'])+'.',
    '- Workflow dependencies: '+item['dependencies']+'.','- Limitations: '+item['limitations'],'']
 lines+=['## Error interpretation','',
  'Validation errors are FastAPI `HTTPValidationError` (`detail` list); application errors generally use `{"detail":"..."}`. A missing optional capability may instead be an explicit HTTP-200 unavailable result. Unknown IDs: 404; malformed input: 422; evidence/review conflict: 409; missing/stale/corrupt prerequisites: 503. Unreachable simulation/SafeHaven route comparisons are ordinary model outcomes with null route/distance, while the standalone network route uses 409. Health remains liveness only.','',
  'JSON schemas, required body fields, enum values and constraints are preserved verbatim in [openapi.json](openapi.json). No analytical engine or old request contract is replaced by this inventory.']
 (root/'API_INVENTORY.md').write_text('\n'.join(lines)+'\n')
 atomic_json(root/'api_inventory.json',{'operation_count':len(records),'operations':records})
 return len(records)


def main():
 parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--openapi-path',type=Path)
 parser.add_argument('--output-root',default='docs'); args=parser.parse_args()
 spec=json.loads(args.openapi_path.read_text()) if args.openapi_path else create_app(Settings()).openapi()
 print(json.dumps({'operations':export(spec,args.output_root),'output_root':args.output_root}))


if __name__=='__main__': main()
