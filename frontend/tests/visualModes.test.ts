import { test } from 'node:test';
import assert from 'node:assert/strict';
import { basemapStyle, parseGeographicPage, parseWeatherEvidence, stationLocation, treePercentage, visualModes } from '../src/geospatial/visualModes.ts';

// All geometry and observation values below are synthetic, isolated test fixtures.
const page = () => ({ type: 'FeatureCollection', total: 1, offset: 0, limit: 5000,
  features: [{ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [[23, 61], [23.1, 61.1]] } }] });
const weather = () => ({ exposure_ready: true, configuration: { road_buffer_metres: 50, station_id: 'test-station',
  event_start_utc: '2025-12-26T22:00:00Z', event_end_exclusive_utc: '2025-12-28T22:00:00Z' },
  summary: { weather: { timestamp_utc: '2025-12-27T22:00:00Z', station_id: 'test-station', wind_gust_mps: 12,
    ordinary_wind_speed_mps: 4, ordinary_wind_direction_deg: null } }, limitations: ['Synthetic test fixture'] });
const station = () => ({ dataset_id: 'fmi_weather', data_category: 'real', status: 'validated',
  local_file_exists: true, validation_current: true, crs: 'EPSG:4326', bounding_box: [23, 61, 23, 61], provenance: { station_id: 'test-station' } });

test('all six modes are present; dark modes change styling without claiming scientific values', () => {
  assert.equal(visualModes.length, 6);
  assert.equal(new Set(visualModes.map(mode => mode.id)).size, 6);
  assert.ok(basemapStyle('analytical').brightness < basemapStyle('satellite').brightness);
  assert.ok(basemapStyle('analytical').saturation < 1);
  assert.notDeepEqual(basemapStyle('weather'), basemapStyle('environmental'));
  assert.notDeepEqual(basemapStyle('terrain'), basemapStyle('satellite'));
});
test('geographic pages retain coordinates and explicitly report partial pages', () => {
  const data = { ...page(), total: 2 };
  assert.deepEqual(parseGeographicPage(data).features[0].geometry.coordinates, [[23, 61], [23.1, 61.1]]);
  assert.equal(parseGeographicPage(data).total, 2);
});
test('rejects projected coordinates, unsupported geometry, malformed nesting and unbounded pages', () => {
  for (const data of [
    { ...page(), limit: 5001 }, { ...page(), total: 0 }, { ...page(), offset: -1 },
    { ...page(), features: [{ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [[320000, 6819000], [321000, 6820000]] } }] },
    { ...page(), features: [{ type: 'Feature', properties: {}, geometry: { type: 'GeometryCollection', coordinates: [] } }] },
    { ...page(), features: [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [[23, 61]] } }] },
    { ...page(), features: [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [23, Infinity] } }] },
  ]) assert.throws(() => parseGeographicPage(data));
});
test('observed gust and mean wind stay distinct and missing direction remains null', () => {
  const result = parseWeatherEvidence(weather());
  assert.equal(result.reading.wind_gust_mps, 12);
  assert.equal(result.reading.ordinary_wind_speed_mps, 4);
  assert.equal(result.reading.ordinary_wind_direction_deg, null);
});
test('rejects naive dates, wrong event windows, station mismatch and invalid weather', () => {
  for (const patch of [ { timestamp_utc: '2025-12-27T22:00:00' }, { timestamp_utc: '2026-11-27T22:00:00Z' },
    { station_id: 'wrong-station' }, { wind_gust_mps: -1 }, { ordinary_wind_direction_deg: 361 } ]) {
    const data = weather();
    Object.assign(data.summary.weather, patch);
    assert.throws(() => parseWeatherEvidence(data));
  }
});
test('station markers require a real current file, matching identity and point extent in WGS84', () => {
  assert.deepEqual(stationLocation(station(), 'test-station'), [23, 61]);
  assert.equal(stationLocation(station(), 'another-station'), null);
  for (const patch of [{ data_category: 'synthetic' }, { status: 'pending' }, { local_file_exists: false },
    { validation_current: false }, { crs: 'EPSG:3067' }, { bounding_box: [23, 61, 24, 62] }]) {
    assert.equal(stationLocation({ ...station(), ...patch }, 'test-station'), null);
  }
});
test('zero tree cover is valid; missing, undocumented and out-of-range values never become zero', () => {
  assert.equal(treePercentage({ tree_source_dataset_id: 'tree_cover_density', tree_mean: 0 }), 0);
  assert.equal(treePercentage({ tree_source_dataset_id: 'tree_cover_density', tree_cover_mean_percent: 50 }), 50);
  for (const value of [null, undefined, 240, -1, '50', NaN]) assert.equal(treePercentage({ tree_source_dataset_id: 'tree_cover_density', tree_mean: value }), null);
  assert.equal(treePercentage({ tree_source_dataset_id: 'unknown', tree_mean: 50 }), null);
  assert.equal(treePercentage({ tree_source_dataset_id: 'tree_cover_density', tree_cover_mean_percent: null, tree_mean: 50 }), null);
});
