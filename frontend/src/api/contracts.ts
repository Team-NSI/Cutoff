/** Public fields inspected in backend/app/schemas/dataset.py and dataset_service.py. */
export type DatasetStatus = 'pending' | 'downloaded' | 'validated' | 'invalid' | 'unavailable';
export interface Dataset {
  dataset_id: string;
  name: string;
  provider: string | null;
  description: string | null;
  status: DatasetStatus;
  data_category: 'real' | 'synthetic' | 'simulated';
  source_url: string | null;
  observation_start: string | null;
  observation_end: string | null;
  acquisition_timestamp: string | null;
  reference_year: number | null;
  crs: string | null;
  spatial_resolution: string | null;
  units: Record<string, string | null> | null;
  license: string | null;
  attribution: string | null;
  limitations: string[];
  validation_errors: string[];
  local_file_exists: boolean;
  validation_current: boolean;
}
export interface Availability {
  datasets: Dataset[];
  missing_required_datasets: string[];
  ready_for_analysis: boolean;
  simulation_ready: boolean;
  limitations: string[];
}
export interface Health { status: 'healthy'; service: string; version: string; environment: string }

const object = (v: unknown): v is Record<string, unknown> => !!v && typeof v === 'object' && !Array.isArray(v);
const strings = (v: unknown): v is string[] => Array.isArray(v) && v.every(x => typeof x === 'string');
const nullableString = (v: unknown) => v === null || typeof v === 'string';

export function parseAvailability(value: unknown): Availability {
  if (!object(value) || !Array.isArray(value.datasets) ||
      !strings(value.missing_required_datasets) || !strings(value.limitations) ||
      typeof value.ready_for_analysis !== 'boolean' || typeof value.simulation_ready !== 'boolean') {
    throw new Error('The dataset API returned an unsupported response.');
  }
  for (const d of value.datasets) {
    if (!object(d) || typeof d.dataset_id !== 'string' || typeof d.name !== 'string' ||
        !['pending', 'downloaded', 'validated', 'invalid', 'unavailable'].includes(String(d.status)) ||
        !['real', 'synthetic', 'simulated'].includes(String(d.data_category)) ||
        !strings(d.limitations) || !strings(d.validation_errors) ||
        typeof d.local_file_exists !== 'boolean' || typeof d.validation_current !== 'boolean' ||
        !['provider', 'description', 'source_url', 'observation_start', 'observation_end',
          'acquisition_timestamp', 'crs', 'spatial_resolution', 'license', 'attribution'].every(k => nullableString(d[k])) ||
        !(d.reference_year === null || typeof d.reference_year === 'number') ||
        !(d.units === null || (object(d.units) && Object.values(d.units).every(nullableString)))) {
      throw new Error('Dataset metadata failed contract validation.');
    }
  }
  return value as unknown as Availability;
}

export function parseHealth(value: unknown): Health {
  if (!object(value) || value.status !== 'healthy' ||
      !['service', 'version', 'environment'].every(k => typeof value[k] === 'string')) {
    throw new Error('The health API returned an unsupported response.');
  }
  return value as unknown as Health;
}

export function safeSourceUrl(value: string | null): string | undefined {
  try { const url = new URL(value ?? ''); return ['https:', 'http:'].includes(url.protocol) ? url.href : undefined; }
  catch { return undefined; }
}

export function displayTime(value: string | null): string {
  if (!value || !Number.isFinite(Date.parse(value))) return 'Not documented';
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Helsinki', day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit', timeZoneName: 'short',
  }).format(new Date(value));
}
