/** Isolated UI tests: real OSM geometry, explicitly fictional emphasis/closures. */
import { isObject, type GeographicFeature, type GeographicPage } from '../geospatial/visualModes.ts';

export function realRoadSample(value: unknown): GeographicPage {
  if (!isObject(value) || !Array.isArray(value.elements) || value.elements.length > 30000) throw Error('Source road sample unavailable');
  const nodes = new Map<number, [number, number]>();
  for (const element of value.elements) {
    if (!isObject(element) || element.type !== 'node' || typeof element.id !== 'number') continue;
    if (typeof element.lon !== 'number' || typeof element.lat !== 'number' || !Number.isFinite(element.lon) || !Number.isFinite(element.lat) || element.lon < 19 || element.lon > 32 || element.lat < 59 || element.lat > 71) throw Error('Source coordinates unavailable');
    nodes.set(element.id, [element.lon, element.lat]);
  }
  const features: GeographicFeature[] = [];
  for (const element of value.elements) {
    if (!isObject(element) || element.type !== 'way' || !isObject(element.tags) || !['primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street'].includes(String(element.tags.highway)) || typeof element.tags.name !== 'string' || !Array.isArray(element.nodes) || element.nodes.length < 2 || element.nodes.length > 5000) continue;
    const coordinates = element.nodes.map(id => typeof id === 'number' ? nodes.get(id) : undefined);
    if (coordinates.some(point => !point)) continue;
    features.push({ type: 'Feature', id: String(element.id), properties: { physical_segment_id: `test_osm_${element.id}`, edge_id: String(element.id), name: element.tags.name, source: 'OpenStreetMap', availability_is_observed: false }, geometry: { type: 'LineString', coordinates: coordinates as [number, number][] } });
    if (features.length === 16) break;
  }
  if (!features.length) throw Error('No complete named road geometry is available');
  return { type: 'FeatureCollection', features, total: features.length, offset: 0, limit: 16 };
}

export function rehearsalRoads(source: GeographicPage, obstructed: boolean, selectedIds = source.features.slice(0, 2).map(feature => String(feature.properties.physical_segment_id))): GeographicPage {
  const selected = new Set(selectedIds);
  return { ...source, features: source.features.map(feature => ({ ...feature, properties: { ...feature.properties, synthetic_test_preview: true, hypothetical_change_applied: obstructed && selected.has(String(feature.properties.physical_segment_id)), available_in_model: !(obstructed && selected.has(String(feature.properties.physical_segment_id))), hypothetical_reason: 'Simulated exercise restriction, not an observed closure' } })) };
}

/** Decorative scores are exclusively for the standalone development inspection. */
export function visualTestLayers(source: GeographicPage, obstructed: boolean, selectedIds = source.features.slice(0, 2).map(feature => String(feature.properties.physical_segment_id))) {
  const roads = rehearsalRoads(source, obstructed, selectedIds);
  const features = source.features.slice(2, 9).map((feature, index) => ({ ...feature, properties: { ...feature.properties, synthetic_test_preview: true, exposure_index: [35, 65, 90][index % 3], interpretation: 'Scenario emphasis only; not a backend exposure result or municipal risk assessment' } }));
  return { roads, exposure: { ...source, features, total: features.length } };
}

export { roadSampleBounds } from '../geospatial/geometryBounds.ts';
