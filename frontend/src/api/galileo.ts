import { isObject } from '../geospatial/visualModes.ts';

export interface Stats { minimum: number; maximum: number; mean: number }
export interface GalileoSummary {
  dataset_id: 'historical' | 'recent'; label: string; start_utc: string; end_utc: string;
  observer: { longitude: number; latitude: number; ellipsoidal_height_m: number; reference_frame: string };
  elevation_mask_deg: number; numerical_validation: string; limitations: string[];
  summary: { analysed_epoch_count: number; unavailable_epoch_count: number; geometry_unavailable_epoch_count: number;
    at_least_four_visible_percent: number; predicted_visible_satellites: Stats | null; PDOP: Stats | null; HDOP: Stats | null };
}
export interface NavigationDataset { dataset_id: string; provider: string; record_count: number; satellite_ids: string[]; record_start_gst: string; record_end_gst: string; license: string | null; redistribution_status: string }
export interface VisibilityEpoch { timestamp_utc: string; visible_satellites: number; geometry: Record<string, number> | null; satellites: { satellite_id: string; azimuth_deg: number; elevation_deg: number; geometric_range_m: number; predicted_visible: boolean }[] }
const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const strings = (v: unknown): v is string[] => Array.isArray(v) && v.every(x => typeof x === 'string');
function stats(v: unknown) { return v === null || (isObject(v) && ['minimum','maximum','mean'].every(k => finite(v[k]))); }
export function parseGalileoSummary(v: unknown): GalileoSummary {
  if (!isObject(v) || !['historical','recent'].includes(String(v.dataset_id)) || v.label !== 'Modelled Galileo satellite geometry from broadcast ephemerides.' || !strings(v.limitations) || typeof v.numerical_validation !== 'string' || !isObject(v.summary) || !isObject(v.observer) || !['longitude','latitude','ellipsoidal_height_m'].every(k => finite(v.observer && (v.observer as Record<string,unknown>)[k])) || !finite(v.elevation_mask_deg) || !['start_utc','end_utc'].every(k => typeof v[k] === 'string' && Number.isFinite(Date.parse(v[k] as string))) || !['analysed_epoch_count','unavailable_epoch_count','geometry_unavailable_epoch_count','at_least_four_visible_percent'].every(k => finite((v.summary as Record<string,unknown>)[k])) || !['predicted_visible_satellites','PDOP','HDOP'].every(k => stats((v.summary as Record<string,unknown>)[k]))) throw Error('Unsupported Galileo summary');
  return v as unknown as GalileoSummary;
}
export function parseNavigationDatasets(v: unknown): NavigationDataset[] {
  if (!isObject(v) || !Array.isArray(v.datasets) || !v.datasets.every(d => isObject(d) && ['historical','recent'].includes(String(d.dataset_id)) && typeof d.provider === 'string' && finite(d.record_count) && strings(d.satellite_ids) && d.satellite_ids.every(s => /^E\d{2}$/.test(s)) && typeof d.record_start_gst === 'string' && typeof d.record_end_gst === 'string' && typeof d.redistribution_status === 'string')) throw Error('Unsupported navigation metadata');
  return v.datasets as NavigationDataset[];
}
export function parseVisibility(v: unknown): VisibilityEpoch[] {
  if (!isObject(v) || !Array.isArray(v.epochs) || !v.epochs.every(e => isObject(e) && typeof e.timestamp_utc === 'string' && Number.isFinite(Date.parse(e.timestamp_utc)) && finite(e.visible_satellites) && (e.geometry === null || (isObject(e.geometry) && ['GDOP','PDOP','HDOP','VDOP','TDOP'].every(k => finite((e.geometry as Record<string,unknown>)[k])))) && Array.isArray(e.satellites) && e.satellites.every(s => isObject(s) && /^E\d{2}$/.test(String(s.satellite_id)) && ['azimuth_deg','elevation_deg','geometric_range_m'].every(k => finite(s[k])) && typeof s.predicted_visible === 'boolean'))) throw Error('Unsupported visibility data');
  return v.epochs as VisibilityEpoch[];
}
