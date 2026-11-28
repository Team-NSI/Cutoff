export type VisualMode = 'satellite' | 'night' | 'analytical' | 'weather' | 'environmental' | 'terrain';
export type OverlayId = 'weather' | 'forest' | 'roads' | 'exposure' | 'power';
export const visualModes: { id: VisualMode; label: string; description: string }[] = [
  { id: 'satellite', label: 'Satellite', description: 'Geographic imagery; not historical Hannes evidence.' },
  { id: 'night', label: 'Night', description: 'NASA / NOAA VIIRS · 2012 night-light composite. Not live lighting or outage evidence.' },
  { id: 'analytical', label: 'Analytical', description: 'Dark, desaturated imagery styling. Colours are not measured analytical values.' },
  { id: 'weather', label: 'Weather', description: 'Global DWD temperature forecast, with separate historical FMI station observations where available.' },
  { id: 'environmental', label: 'Environmental', description: 'Real road-buffer tree-cover statistics where available; not a continuous forest raster.' },
  { id: 'terrain', label: 'Terrain', description: 'Detailed 3D elevation from Esri by default. Provider attribution is preserved; ellipsoid fallback when unavailable.' },
];

export const NIGHT_IMAGERY_URL = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_CityLights_2012/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg';
export function basemapStyle(mode: VisualMode) {
  const styles = {
    satellite: { brightness: 1, saturation: 1, contrast: 1.04, gamma: 1 },
    night: { brightness: 1, saturation: 1, contrast: 1, gamma: 1 },
    analytical: { brightness: 0.38, saturation: 0.08, contrast: 1.12, gamma: 1 },
    weather: { brightness: 0.48, saturation: 0.16, contrast: 1.08, gamma: 1 },
    environmental: { brightness: 0.62, saturation: 0.55, contrast: 1.08, gamma: 1 },
    terrain: { brightness: 0.95, saturation: 0.82, contrast: 1.14, gamma: 1 },
  };
  return styles[mode];
}

export interface GeographicFeature {
  type: 'Feature';
  id?: string | number;
  properties: Record<string, unknown>;
  geometry: { type: 'Point' | 'LineString' | 'MultiLineString' | 'Polygon' | 'MultiPolygon'; coordinates: unknown[] };
}
export interface GeographicPage {
  type: 'FeatureCollection'; features: GeographicFeature[]; total: number; offset: number; limit: number;
}
export interface WeatherReading {
  timestamp_utc: string; station_id: string; wind_gust_mps: number | null;
  ordinary_wind_speed_mps: number | null; ordinary_wind_direction_deg: number | null;
}
export interface WeatherEvidence { reading: WeatherReading; bufferMetres: number; limitations: string[] }

export const isObject = (v: unknown): v is Record<string, unknown> => !!v && typeof v === 'object' && !Array.isArray(v);
const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const nullableNumber = (v: unknown, max = Infinity) => v === null || (finite(v) && v >= 0 && v <= max);
const dateWithOffset = (v: unknown): v is string => typeof v === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(v) && Number.isFinite(Date.parse(v));

export function parseGeographicPage(value: unknown): GeographicPage {
  if (!isObject(value) || value.type !== 'FeatureCollection' || !Array.isArray(value.features) ||
      !Number.isInteger(value.total) || Number(value.total) < 0 || !Number.isInteger(value.offset) || Number(value.offset) < 0 ||
      !Number.isInteger(value.limit) || Number(value.limit) < 1 || Number(value.limit) > 5000 ||
      value.features.length > Number(value.limit) || Number(value.offset) + value.features.length > Number(value.total)) {
    throw new Error('Unsupported geographic layer response.');
  }
  let positions = 0;
  function coordinate(value: unknown, depth: number): boolean {
    if (!Array.isArray(value) || !value.length) return false;
    if (depth === 0) {
      positions++;
      return positions <= 250000 && value.length >= 2 && value.length <= 3 && value.every(finite) &&
        Math.abs(value[0]) <= 180 && Math.abs(value[1]) <= 90;
    }
    return value.every(v => coordinate(v, depth - 1));
  }
  const depths: Record<string, number> = { Point: 0, LineString: 1, MultiLineString: 2, Polygon: 2, MultiPolygon: 3 };
  for (const feature of value.features) {
    if (!isObject(feature) || feature.type !== 'Feature' || !isObject(feature.properties) || !isObject(feature.geometry) ||
        !['Point', 'LineString', 'MultiLineString', 'Polygon', 'MultiPolygon'].includes(String(feature.geometry.type)) ||
        !coordinate(feature.geometry.coordinates, depths[String(feature.geometry.type)])) throw new Error('Layer geometry is not supported EPSG:4326 longitude/latitude.');
  }
  return value as unknown as GeographicPage;
}

export function parseWeatherEvidence(value: unknown): WeatherEvidence {
  if (!isObject(value) || value.exposure_ready !== true || !isObject(value.summary) ||
      !isObject(value.summary.weather) || !isObject(value.configuration) ||
      ![25, 50, 100].includes(value.configuration.road_buffer_metres as number) ||
      !Array.isArray(value.limitations) || !value.limitations.every(v => typeof v === 'string')) {
    throw new Error('Verified weather context is unavailable.');
  }
  const w = value.summary.weather;
  if (!dateWithOffset(w.timestamp_utc) || typeof w.station_id !== 'string' || value.configuration.station_id !== w.station_id ||
      !dateWithOffset(value.configuration.event_start_utc) || !dateWithOffset(value.configuration.event_end_exclusive_utc) ||
      Date.parse(w.timestamp_utc) < Date.parse(value.configuration.event_start_utc) || Date.parse(w.timestamp_utc) >= Date.parse(value.configuration.event_end_exclusive_utc) ||
      !nullableNumber(w.wind_gust_mps) || !nullableNumber(w.ordinary_wind_speed_mps) ||
      !nullableNumber(w.ordinary_wind_direction_deg, 360)) throw new Error('Weather observations failed validation.');
  return { reading: w as unknown as WeatherReading, bufferMetres: Number(value.configuration.road_buffer_metres), limitations: value.limitations as string[] };
}

/** Only a current, real, single-point weather dataset can supply a station location. */
export function stationLocation(dataset: unknown, expectedStationId?: string): [number, number] | null {
  if (!isObject(dataset) || dataset.dataset_id !== 'fmi_weather' || dataset.data_category !== 'real' ||
      dataset.status !== 'validated' || dataset.local_file_exists !== true || dataset.validation_current !== true || dataset.crs !== 'EPSG:4326') return null;
  if (expectedStationId && (!isObject(dataset.provenance) || dataset.provenance.station_id !== expectedStationId)) return null;
  const b = dataset.bounding_box;
  if (!Array.isArray(b) || b.length !== 4 || !b.every(finite) || b[0] !== b[2] || b[1] !== b[3] || Math.abs(b[0]) > 180 || Math.abs(b[1]) > 90) return null;
  return [b[0], b[1]];
}

/** No missing-value-to-zero conversion; colour only documented percentages. */
export function treePercentage(properties: Record<string, unknown>): number | null {
  const v = Object.hasOwn(properties, 'tree_cover_mean_percent') ? properties.tree_cover_mean_percent : properties.tree_mean;
  return properties.tree_source_dataset_id === 'tree_cover_density' && finite(v) && v >= 0 && v <= 100 ? v : null;
}
