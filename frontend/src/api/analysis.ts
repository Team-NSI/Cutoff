import { isObject, parseWeatherEvidence, type WeatherEvidence } from '../geospatial/visualModes.ts';
import { parseExposureClasses, type ExposureClasses } from './vulnerability.ts';

export interface Municipality { id: string; name: string; swedishName: string; bounds: [number, number, number, number] }
export interface Scenario {
  scenario_id: string; name: string;
  study_area: { country: string; region: string; development_area: string; centre_longitude: number; centre_latitude: number; radius_metres: number; geographic_crs: 'EPSG:4326'; metric_crs: 'EPSG:3067' };
  event_start: string; event_end: string; timezone: string;
  available_weather_timestamps_utc: string[]; model_configuration_version: '1.0.0'; scenario_types: ScenarioType[];
}
export type ScenarioType = 'baseline' | 'storm_rehearsal' | 'infrastructure_outage_exercise';
export interface Catalog { scenarios: Scenario[]; supported_scenario_types: ScenarioType[]; explicit_assumptions_required: true; limitations: string[] }
export interface Capability { software_implemented: boolean; data_available: boolean | null; demonstration_ready: boolean; operational_capability: string }
export interface Capabilities { capabilities: Record<string, Capability>; limitations: string[] }
export interface Exposure {
  run_id: string; configuration: { scenario_id: string }; weather: WeatherEvidence;
  classes: ExposureClasses | null;
  summary: { evaluated_physical_segments: number; available_scores: number; unavailable_scores: number; mean_exposure_index: number | null; physical_length_m: number };
  limitations: string[];
}
export interface Change { physical_segment_id: string; availability: 'unavailable'; hypothetical: true; reason: string }
export interface ExerciseRequest { scenario_id: string; scenario_type: ScenarioType; weather_timestamp: string; hypothetical_disruptions: Change[]; model_configuration_version: '1.0.0'; route: null; description: string }
export interface Totals { node_count: number; directed_edge_count: number; weak_component_count: number; strong_component_count: number; reachable_ordered_node_pairs: number; physical_availability: { unavailable_physical_segments: number; unavailable_physical_length_m: number } }
export interface Exercise { simulation_id: string; request: ExerciseRequest; result_category: 'derived_baseline_analysis' | 'simulated'; baseline: Totals; scenario: Totals; limitations: string[] }
export interface Impact { impact_id: string; simulation_id: string; scenario_id: string; full_cell: { included_population: number; categories: Record<string, { cell_count: number; estimated_population: number }> }; limitations: string[] }
export interface Advice { plan: { plan_id: string; simulation_id: string; impact_id: string; execution_mode: 'local_deterministic_rules'; situation_summary: string; recommendations: { title: string; description: string; rationale: string; evidence_ids: string[] }[]; scientific_limitations: string[] }; review: { status: string; operational_authorisation: false } }
export interface Radar { run_id: string; scenario_id: string; label: 'Sentinel-1 Observed Radar Change'; exploratory_only: true; previews: { url: string; name?: string }[]; limitations: string[] }

const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const count = (v: unknown): v is number => finite(v) && Number.isSafeInteger(v) && v >= 0;
const strings = (v: unknown): v is string[] => Array.isArray(v) && v.every(s => typeof s === 'string');
export const observationTime = (v: unknown): v is string => typeof v === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(v) && Number.isFinite(Date.parse(v));
const types = ['baseline', 'storm_rehearsal', 'infrastructure_outage_exercise'];
const fail = (): never => { throw Error('This evidence could not be verified.'); };

export function parseMunicipalities(value: unknown): Municipality[] {
  if (!isObject(value) || value.provider !== 'Statistics Finland' || value.referenceYear !== 2026 || value.crs !== 'OGC:CRS84' || !Array.isArray(value.municipalities) || value.municipalities.length > 500) return fail();
  const ids = new Set<string>();
  for (const m of value.municipalities) {
    if (!isObject(m) || typeof m.id !== 'string' || !/^\d{3}$/.test(m.id) || ids.has(m.id) || typeof m.name !== 'string' || typeof m.swedishName !== 'string' || !Array.isArray(m.bounds) || m.bounds.length !== 4 || !m.bounds.every(finite)) return fail();
    const [w,s,e,n] = m.bounds;
    if (w < 19 || e > 32 || s < 59 || n > 71 || w >= e || s >= n) return fail();
    ids.add(m.id);
  }
  return value.municipalities as Municipality[];
}
export function parseCatalog(value: unknown): Catalog {
  if (!isObject(value) || !Array.isArray(value.scenarios) || value.scenarios.length > 100 || value.explicit_assumptions_required !== true || !strings(value.supported_scenario_types) || !value.supported_scenario_types.every(v => types.includes(v)) || !strings(value.limitations)) return fail();
  const ids = new Set<string>();
  for (const s of value.scenarios) {
    if (!isObject(s) || typeof s.scenario_id !== 'string' || !/^[a-zA-Z0-9_-]{1,100}$/.test(s.scenario_id) || ids.has(s.scenario_id) || typeof s.name !== 'string' || !isObject(s.study_area) || !strings(s.scenario_types) || !s.scenario_types.every(v => types.includes(v)) || s.model_configuration_version !== '1.0.0' || typeof s.timezone !== 'string' || typeof s.event_start !== 'string' || typeof s.event_end !== 'string' || !Array.isArray(s.available_weather_timestamps_utc)) return fail();
    const a = s.study_area;
    if (!['country','region','development_area'].every(k => typeof a[k] === 'string') || a.geographic_crs !== 'EPSG:4326' || a.metric_crs !== 'EPSG:3067' || !finite(a.centre_longitude) || !finite(a.centre_latitude) || !finite(a.radius_metres) || a.radius_metres <= 0 || Math.abs(a.centre_longitude) > 180 || Math.abs(a.centre_latitude) > 90) return fail();
    let previous = -Infinity;
    for (const t of s.available_weather_timestamps_utc) { if (!observationTime(t) || Date.parse(t) <= previous) return fail(); previous = Date.parse(t); }
    ids.add(s.scenario_id);
  }
  return value as unknown as Catalog;
}
export function parseCapabilities(value: unknown): Capabilities {
  if (!isObject(value) || !isObject(value.capabilities) || !strings(value.limitations)) return fail();
  for (const v of Object.values(value.capabilities)) if (!isObject(v) || typeof v.software_implemented !== 'boolean' || !(v.data_available === null || typeof v.data_available === 'boolean') || typeof v.demonstration_ready !== 'boolean' || typeof v.operational_capability !== 'string') return fail();
  return value as unknown as Capabilities;
}
export function parseExposure(value: unknown): Exposure {
  const weather = parseWeatherEvidence(value);
  if (!isObject(value) || typeof value.run_id !== 'string' || !isObject(value.configuration) || typeof value.configuration.scenario_id !== 'string' || !isObject(value.summary)) return fail();
  const s = value.summary;
  if (!count(s.evaluated_physical_segments) || !count(s.available_scores) || !count(s.unavailable_scores) || s.available_scores + s.unavailable_scores !== s.evaluated_physical_segments || !(s.mean_exposure_index === null || (finite(s.mean_exposure_index) && s.mean_exposure_index >= 0 && s.mean_exposure_index <= 100)) || !finite(s.physical_length_m) || s.physical_length_m < 0) return fail();
  const classes = parseExposureClasses(s.relative_classes, s.evaluated_physical_segments, s.available_scores, s.unavailable_scores, s.physical_length_m);
  return { ...value, weather, classes } as unknown as Exposure;
}
export function exerciseRequest(s: Scenario, type: ScenarioType, timestamp: string, ids: string[], reason: string, description: string, acknowledged: boolean, availableIds: Set<string>): ExerciseRequest {
  if (!s.scenario_types.includes(type) || !s.available_weather_timestamps_utc.includes(timestamp) || description.trim().length < 10 || description.trim().length > 1500 || !acknowledged || new Set(ids).size !== ids.length || ids.length > 1000) return fail();
  if (type === 'baseline' ? ids.length > 0 : !ids.length || reason.trim().length < 10 || reason.trim().length > 1000) return fail();
  if (ids.some(id => !availableIds.has(id) || !/^[a-zA-Z0-9_-]{1,100}$/.test(id))) return fail();
  return { scenario_id: s.scenario_id, scenario_type: type, weather_timestamp: timestamp, hypothetical_disruptions: ids.map(id => ({ physical_segment_id: id, availability: 'unavailable', hypothetical: true, reason: reason.trim() })), model_configuration_version: s.model_configuration_version, route: null, description: description.trim() };
}
export function parseExercise(value: unknown): Exercise {
  if (!isObject(value) || typeof value.simulation_id !== 'string' || !/^sim_[a-f0-9]{32}$/.test(value.simulation_id) || !isObject(value.request) || !strings(value.limitations) || !['simulated','derived_baseline_analysis'].includes(String(value.result_category))) return fail();
  for (const v of [value.baseline, value.scenario]) {
    if (!isObject(v) || !['node_count','directed_edge_count','weak_component_count','strong_component_count','reachable_ordered_node_pairs'].every(k => count(v[k])) || !isObject(v.physical_availability) || !count(v.physical_availability.unavailable_physical_segments) || !finite(v.physical_availability.unavailable_physical_length_m) || v.physical_availability.unavailable_physical_length_m < 0) return fail();
  }
  if (typeof value.request.scenario_id !== 'string' || !observationTime(value.request.weather_timestamp) || !types.includes(String(value.request.scenario_type)) || !Array.isArray(value.request.hypothetical_disruptions) || (value.result_category === 'derived_baseline_analysis') !== (value.request.scenario_type === 'baseline')) return fail();
  return value as unknown as Exercise;
}
export function parseImpact(value: unknown): Impact {
  if (!isObject(value) || !isObject(value.summary)) return fail();
  const s = value.summary;
  if (typeof s.impact_id !== 'string' || !/^impact_[a-f0-9]{32}$/.test(s.impact_id) || typeof s.simulation_id !== 'string' || typeof s.scenario_id !== 'string' || !isObject(s.full_cell) || !finite(s.full_cell.included_population) || s.full_cell.included_population < 0 || !isObject(s.full_cell.categories) || !strings(s.limitations)) return fail();
  for (const v of Object.values(s.full_cell.categories)) if (!isObject(v) || !count(v.cell_count) || !finite(v.estimated_population) || v.estimated_population < 0) return fail();
  return s as unknown as Impact;
}
export function parseAdvice(value: unknown): Advice {
  if (!isObject(value) || !isObject(value.plan) || !isObject(value.review)) return fail();
  const p = value.plan;
  if (typeof p.plan_id !== 'string' || !/^plan_[a-f0-9]{32}$/.test(p.plan_id) || typeof p.simulation_id !== 'string' || typeof p.impact_id !== 'string' || p.execution_mode !== 'local_deterministic_rules' || typeof p.situation_summary !== 'string' || !Array.isArray(p.recommendations) || !strings(p.scientific_limitations) || typeof value.review.status !== 'string' || value.review.operational_authorisation !== false) return fail();
  for (const r of p.recommendations) if (!isObject(r) || typeof r.title !== 'string' || typeof r.description !== 'string' || typeof r.rationale !== 'string' || !strings(r.evidence_ids) || !r.evidence_ids.length) return fail();
  return value as unknown as Advice;
}
export function parseRadar(value: unknown): Radar {
  if (!isObject(value) || typeof value.run_id !== 'string' || typeof value.scenario_id !== 'string' || value.label !== 'Sentinel-1 Observed Radar Change' || value.exploratory_only !== true || !Array.isArray(value.previews) || !strings(value.limitations)) return fail();
  for (const p of value.previews) if (!isObject(p) || typeof p.url !== 'string' || !/^\/api\/v1\/satellite\/previews\/(before_vv|after_vv|before_vh|after_vh|delta_vv|delta_vh|valid_overlap)\.png$/.test(p.url)) return fail();
  return value as unknown as Radar;
}
const normalise = (v: string) => v.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase('fi').trim();
export function municipalScenarios(m: Municipality | null, scenarios: Scenario[]): Scenario[] {
  return m ? scenarios.filter(s => [m.name, m.swedishName].some(n => normalise(n) === normalise(s.study_area.development_area))) : [];
}
export function searchMunicipalities(values: Municipality[], term: string): Municipality[] {
  const q = normalise(term);
  return values.filter(m => [m.name, m.swedishName, m.id].some(n => normalise(n).includes(q)));
}
