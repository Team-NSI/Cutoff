import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import crypto from 'node:crypto';
import { exerciseRequest, municipalScenarios, parseCapabilities, parseCatalog, parseExposure, parseMunicipalities, parseRadar, parseExercise, parseImpact, parseAdvice, searchMunicipalities, type Municipality } from '../src/api/analysis.ts';

// Synthetic API fixtures are isolated to this test file, never served by the application.
const scenario = () => ({ scenario_id: 'synthetic_study', name: 'Synthetic test only', study_area: { country: 'Finland', region: 'Synthetic', development_area: 'Synthetic', centre_longitude: 24, centre_latitude: 61, radius_metres: 500, geographic_crs: 'EPSG:4326', metric_crs: 'EPSG:3067' }, event_start: '2025-12-27', event_end: '2025-12-28', timezone: 'Europe/Helsinki', available_weather_timestamps_utc: ['2025-12-27T00:00:00Z','2025-12-27T00:10:00Z'], model_configuration_version: '1.0.0', scenario_types: ['baseline','storm_rehearsal','infrastructure_outage_exercise'] });
const catalog = () => ({ scenarios: [scenario()], supported_scenario_types: ['baseline','storm_rehearsal','infrastructure_outage_exercise'], explicit_assumptions_required: true, limitations: ['Synthetic test only'] });
test('backend catalog retains actual coverage; navigation never extends analytical coverage', () => {
  const data = parseCatalog(catalog());
  assert.equal(data.scenarios[0].study_area.radius_metres, 500);
  const place: Municipality = { id: '000', name: 'Synthetic', swedishName: 'Syntetisk', bounds: [23,60,25,62] };
  assert.equal(municipalScenarios(place, data.scenarios).length, 1);
  assert.equal(municipalScenarios({ ...place, name: 'Elsewhere' }, data.scenarios).length, 0);
  assert.equal(municipalScenarios(null, data.scenarios).length, 0);
  assert.equal(searchMunicipalities([place], 'syntetisk').length, 1);
  for (const modify of [(v: ReturnType<typeof catalog>) => { v.scenarios[0].available_weather_timestamps_utc.reverse(); }, (v: ReturnType<typeof catalog>) => { v.scenarios[0].study_area.geographic_crs = 'EPSG:3067'; }, (v: ReturnType<typeof catalog>) => { v.scenarios[0].available_weather_timestamps_utc[0] = '2025-12-27T00:00:00'; }]) { const v = catalog(); modify(v); assert.throws(() => parseCatalog(v)); }
});
test('capability readiness can be unavailable despite implemented software', () => {
  const c = parseCapabilities({ capabilities: { simulation: { software_implemented: true, data_available: null, demonstration_ready: false, operational_capability: 'exercise_only' } }, limitations: [] });
  assert.equal(c.capabilities.simulation.demonstration_ready, false);
  assert.equal(c.capabilities.simulation.data_available, null);
  assert.throws(() => parseCapabilities({ capabilities: { simulation: true }, limitations: [] }));
});
test('rehearsal requires real catalog timestamps, existing selected references and explicit assumptions', () => {
  const s = parseCatalog(catalog()).scenarios[0], ids = new Set(['synthetic_road']);
  const request = exerciseRequest(s,'storm_rehearsal',s.available_weather_timestamps_utc[0],['synthetic_road'],'Synthetic defensive assumption','Synthetic exercise description',true,ids);
  assert.deepEqual(request.hypothetical_disruptions,[{ physical_segment_id:'synthetic_road', availability:'unavailable', hypothetical:true, reason:'Synthetic defensive assumption' }]);
  assert.equal(request.route,null);
  const run = (type: 'baseline' | 'storm_rehearsal', selected: string[], time: string, acknowledged: boolean) => exerciseRequest(s,type,time,selected,'Synthetic defensive assumption','Synthetic exercise description',acknowledged,ids);
  assert.throws(() => run('storm_rehearsal',[],s.available_weather_timestamps_utc[0],true));
  assert.throws(() => run('storm_rehearsal',['unknown'],s.available_weather_timestamps_utc[0],true));
  assert.throws(() => run('storm_rehearsal',['synthetic_road'],s.available_weather_timestamps_utc[0],false));
  assert.throws(() => run('baseline',['synthetic_road'],s.available_weather_timestamps_utc[0],true));
  assert.throws(() => run('baseline',[],'2025-12-27T00:05:00Z',true));
  assert.deepEqual(run('baseline',[],s.available_weather_timestamps_utc[0],true).hypothetical_disruptions,[]);
});
test('historical summary preserves missing values and rejects inconsistent analytical totals', () => {
  const e = { run_id: 'synthetic', exposure_ready: true, configuration: { scenario_id: 'synthetic_study', road_buffer_metres: 50, station_id: 'synthetic', event_start_utc:'2025-12-26T22:00:00Z',event_end_exclusive_utc:'2025-12-28T22:00:00Z' }, summary: { weather: { timestamp_utc:'2025-12-27T00:00:00Z',station_id:'synthetic', wind_gust_mps:0,ordinary_wind_speed_mps:null,ordinary_wind_direction_deg:null }, evaluated_physical_segments:2,available_scores:1,unavailable_scores:1,mean_exposure_index:0,physical_length_m:100 }, limitations:[] };
  const parsed = parseExposure(e);
  assert.equal(parsed.weather.reading.wind_gust_mps,0);
  assert.equal(parsed.weather.reading.ordinary_wind_speed_mps,null);
  assert.equal(parsed.summary.mean_exposure_index,0);
  assert.throws(() => parseExposure({ ...e, summary: { ...e.summary, available_scores:2 } }));
});
test('radar engineering plots must be allowlisted backend previews, not arbitrary imagery URLs', () => {
  const radar = { run_id:'synthetic',scenario_id:'synthetic_study',label:'Sentinel-1 Observed Radar Change',exploratory_only:true,previews:[{url:'/api/v1/satellite/previews/delta_vv.png'}],limitations:['Synthetic'] };
  assert.equal(parseRadar(radar).previews.length,1);
  for(const url of ['https://example.com/plot.png','/api/v1/satellite/previews/../../secrets','/api/v1/satellite/previews/live.png']) assert.throws(() => parseRadar({ ...radar,previews:[{url}] }));
  assert.throws(() => parseRadar({ ...radar,exploratory_only:false }));
});
test('result boundaries reject missing summaries, invented prediction categories and operational approval', () => {
  assert.throws(() => parseExercise({ simulation_id:`sim_${'a'.repeat(32)}`,request:{},result_category:'prediction',limitations:[] }));
  assert.throws(() => parseImpact({ summary: { full_cell:{ included_population:NaN } } }));
  assert.throws(() => parseAdvice({ plan:{},review:{operational_authorisation:true} }));
});
test('official municipality navigation matches preserved source identities and verified source bytes', () => {
  const raw = fs.readFileSync(new URL('../public/navigation/municipalities-2026-source.json',import.meta.url));
  const source = JSON.parse(raw.toString());
  const pack = JSON.parse(fs.readFileSync(new URL('../public/navigation/municipalities.json',import.meta.url),'utf8'));
  const municipalities = parseMunicipalities(pack);
  assert.equal(pack.sourceSha256,crypto.createHash('sha256').update(raw).digest('hex'));
  assert.equal(municipalities.length,source.numberMatched);
  for(const m of municipalities) {
    const original = source.features.find((f: {properties:{kunta:string}}) => f.properties.kunta === m.id);
    assert.equal(m.name,original.properties.nimi);
    assert.equal(m.swedishName,original.properties.namn);
    const visit = (c: unknown[]) => { if(typeof c[0] === 'number') { assert.ok(c[0]>=m.bounds[0] && c[0]<=m.bounds[2]); assert.ok(Number(c[1])>=m.bounds[1] && Number(c[1])<=m.bounds[3]); } else for(const child of c) visit(child as unknown[]); };
    visit(original.geometry.coordinates);
  }
  assert.ok(searchMunicipalities(municipalities,'helsinki').some(m=>m.name==='Helsinki'));
  assert.ok(searchMunicipalities(municipalities,'helsingfors').some(m=>m.name==='Helsinki'));
  assert.ok(searchMunicipalities(municipalities,'jyvaskyla').some(m=>m.name==='Jyväskylä'));
});
