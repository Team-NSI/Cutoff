// Read actual local API responses through the production frontend contract parsers.
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { parseCapabilities, parseCatalog, parseExposure, parseExercise, parseImpact, parseAdvice, parseRadar } from '../src/api/analysis.ts';
import { parseAvailability } from '../src/api/contracts.ts';
import { parseGalileoSummary, parseNavigationDatasets, parseVisibility } from '../src/api/galileo.ts';
const base='http://127.0.0.1:8000';
let checks=0;
async function check(path,parse){const r=await fetch(base+path);assert.equal(r.status,200);const value=parse(await r.json());checks++;return value;}
await check('/api/v1/status',parseCapabilities);
await check('/api/v1/scenarios',parseCatalog);
await check('/api/v1/datasets/status',parseAvailability);
await check('/api/v1/exposure/summary',parseExposure);
await check('/api/v1/satellite/summary',parseRadar);
await check('/api/v1/galileo/datasets',parseNavigationDatasets);
for(const dataset of ['historical','recent']){
  await check('/api/v1/galileo/summary?dataset_id='+dataset,parseGalileoSummary);
  await check('/api/v1/galileo/visibility?dataset_id='+dataset,parseVisibility);
}
const folder='../data/results/integration/';
const phase=readdirSync(folder).filter(p=>p.startsWith('phase14_')).sort().at(-1);
assert.ok(phase,'Run scripts.verify_fullstack first');
const examples=JSON.parse(readFileSync(folder+phase+'/api_examples.json','utf8'));
for(const [path,parse] of [['/api/v1/simulations',parseExercise],['/api/v1/impact',parseImpact],['/api/v1/preparedness/plans',parseAdvice]]){
  const example=examples.find(e=>e.method==='POST'&&e.path===path&&e.status_code===200);
  assert.ok(example,path);parse(example.response);checks++;
}
console.log('Verified '+checks+' actual backend responses using frontend production parsers; browser rendering is a separate check.');
