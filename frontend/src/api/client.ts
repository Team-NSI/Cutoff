import { parseAvailability, parseHealth } from './contracts';
import { isObject, parseGeographicPage, parseWeatherEvidence } from '../geospatial/visualModes';
import { observationTime, parseCapabilities, parseCatalog, parseExposure, parseExercise, parseImpact, parseAdvice, parseRadar, type ExerciseRequest } from './analysis';

// Accept the origin or the /api/v1 base documented by the backend handover.
const base = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '').replace(/\/api\/v1$/, '');

export class ApiError extends Error {
  status: number;
  constructor(status: number) { super(status === 409 ? 'These saved results need to be refreshed before this step can continue.' : status === 422 ? 'Please check your selections and exercise assumptions.' : status === 404 ? 'This selection has no available result. Choose another observation or study.' : 'The requested evidence is currently unavailable. Please try again later.'); this.status = status; }
}
export async function get(path: string, signal: AbortSignal, body?: unknown): Promise<unknown> {
  const response = await fetch(`${base}${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(body === undefined ? 15000 : 60000)]),
    method: body === undefined ? 'GET' : 'POST',
    headers: { Accept: 'application/json', ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) }, credentials: 'omit',
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
const timeQuery = (timestamp?: string) => timestamp ? `&${new URLSearchParams({ timestamp })}` : '';
export const previewUrl = (url: string) => /^\/api\/v1\/satellite\/previews\/(before_vv|after_vv|before_vh|after_vh|delta_vv|delta_vh|valid_overlap)\.png$/.test(url) ? `${base}${url}` : null;
export const galileoPreviewUrl = (url: string) => /^\/api\/v1\/galileo\/previews\/(historical|recent)\/(skyplot|visibility|dop)\.png$/.test(url) ? `${base}${url}` : null;

export const api = {
  health: async (signal: AbortSignal) => parseHealth(await get('/api/v1/health', signal)),
  datasets: async (signal: AbortSignal) => parseAvailability(await get('/api/v1/datasets/status', signal)),
  capabilities: async (signal: AbortSignal) => parseCapabilities(await get('/api/v1/status', signal)),
  scenarios: async (signal: AbortSignal) => parseCatalog(await get('/api/v1/scenarios', signal)),
  exposure: async (signal: AbortSignal, timestamp?: string) => parseExposure(await get(`/api/v1/exposure/summary?${new URLSearchParams(timestamp ? { timestamp } : {})}`, signal)),
  weatherEvidence: async (signal: AbortSignal) => parseWeatherEvidence(await get('/api/v1/exposure/summary', signal)),
  forest: async (signal: AbortSignal, timestamp?: string) => {
    const value = await get(`/api/v1/exposure/layers?offset=0&limit=5000${timeQuery(timestamp)}`, signal);
    if (!isObject(value) || value.exposure_ready !== true || !observationTime(value.timestamp_utc) || (timestamp && Date.parse(timestamp) !== Date.parse(value.timestamp_utc))) throw new Error('The exposure layer does not match the selected observation.');
    return { ...parseGeographicPage(value), timestamp_utc: value.timestamp_utc };
  },
  roads: async (signal: AbortSignal) => parseGeographicPage(await get('/api/v1/network/edges?offset=0&limit=5000', signal)),
  satellite: async (signal: AbortSignal) => parseRadar(await get('/api/v1/satellite/summary', signal)),
  simulate: async (signal: AbortSignal, request: ExerciseRequest) => parseExercise(await get('/api/v1/simulations', signal, request)),
  simulationRoads: async (signal: AbortSignal, id: string) => {
    const response = await get(`/api/v1/simulations/${encodeURIComponent(id)}/layers?layer=scenario_roads`, signal);
    if (!response || typeof response !== 'object' || !('features' in response) || !Array.isArray(response.features) || !('availability_is_observed' in response) || response.availability_is_observed !== false) throw new Error('Exercise geometry could not be verified.');
    return parseGeographicPage({ ...response, total: response.features.length, offset: 0, limit: Math.max(1, response.features.length) });
  },
  impact: async (signal: AbortSignal, id: string) => parseImpact(await get('/api/v1/impact', signal, { simulation_id: id, estimation_method: 'full_cell', reference_node_ids: [], accessibility_direction: 'both', model_version: '1.0.0' })),
  advice: async (signal: AbortSignal, id: string) => parseAdvice(await get('/api/v1/preparedness/plans', signal, { impact_id: id })),
};
