import { isObject, type GeographicFeature, type GeographicPage } from '../geospatial/visualModes.ts';

/** OSM baseline geometry only. No electrical topology, operating state or outage assumptions. */
export function realPowerContext(value: unknown): GeographicPage {
  if (!isObject(value) || !Array.isArray(value.elements) || value.elements.length > 30000) throw Error('Power context source unavailable');
  const nodes = new Map<number, [number, number]>();
  for (const element of value.elements) {
    if (!isObject(element) || element.type !== 'node' || typeof element.id !== 'number') continue;
    if (typeof element.lon !== 'number' || typeof element.lat !== 'number' || !Number.isFinite(element.lon) || !Number.isFinite(element.lat) || element.lon < 19 || element.lon > 32 || element.lat < 59 || element.lat > 71) throw Error('Power context coordinates unavailable');
    nodes.set(element.id, [element.lon, element.lat]);
  }
  const features: GeographicFeature[] = [];
  for (const element of value.elements) {
    if (!isObject(element) || !isObject(element.tags) || !['line', 'minor_line', 'cable', 'substation', 'transformer'].includes(String(element.tags.power)) || typeof element.id !== 'number') continue;
    let geometry: GeographicFeature['geometry'] | null = null;
    if (element.type === 'node' && ['substation', 'transformer'].includes(String(element.tags.power))) {
      const position = nodes.get(element.id); if (position) geometry = { type: 'Point', coordinates: position };
    } else if (element.type === 'way' && Array.isArray(element.nodes) && element.nodes.length >= 2 && element.nodes.length <= 5000) {
      const coordinates = element.nodes.map(id => typeof id === 'number' ? nodes.get(id) : undefined);
      if (coordinates.every(point => point !== undefined)) geometry = { type: 'LineString', coordinates: coordinates as [number, number][] };
    }
    if (geometry) features.push({ type: 'Feature', id: `${element.type}/${element.id}`, geometry, properties: {
      source_element: `${element.type}/${element.id}`, power: element.tags.power, name: element.tags.name ?? null,
      location: element.tags.location ?? null, operator: element.tags.operator ?? null, voltage: element.tags.voltage ?? null,
      source: 'OpenStreetMap', dataset_role: 'baseline_context', operating_state: null, outage_status: null,
    } });
    if (features.length >= 200) break;
  }
  return { type: 'FeatureCollection', features, total: features.length, offset: 0, limit: 200 };
}
