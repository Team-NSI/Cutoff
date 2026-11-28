import { test } from 'node:test';
import assert from 'node:assert/strict';
import { areaNotices, featureBounds } from '../src/geospatial/areaNotices.ts';
import type { GeographicPage } from '../src/geospatial/visualModes.ts';

// Synthetic unit-test fixtures only; no application observations or closures.
const feature = { type: 'Feature' as const, properties: { physical_segment_id: 'isolated-test', name: 'Test road' }, geometry: { type: 'LineString' as const, coordinates: [[23, 61], [23.01, 61.02]] } };
const page = (features: typeof feature[]): GeographicPage => ({ type: 'FeatureCollection', features, total: features.length, offset: 0, limit: 5000 });
test('area cards deduplicate physical roads and require explicit modelled obstruction flags', () => {
  assert.equal(areaNotices(null, page([feature])).length, 0);
  const closed = { ...feature, properties: { ...feature.properties, hypothetical_change_applied: true, available_in_model: false } };
  const notices = areaNotices(page([feature]), page([closed, closed]));
  assert.equal(notices.length, 2);
  assert.equal(notices[0].simulated, false);
  assert.equal(notices[1].kind, 'obstruction'); assert.equal(notices[1].simulated, true);
  const preview = { ...closed, properties: { ...closed.properties, synthetic_test_preview: true } };
  assert.equal(areaNotices(page([preview]), page([preview])).length, 0);
  assert.ok(areaNotices(page([preview]), page([preview]), true).every(notice => notice.simulated));
});
test('map actions frame unchanged source geometry and reject invalid coordinates', () => {
  assert.deepEqual(featureBounds(feature), [22.998, 60.998, 23.012, 61.022000000000006]);
  assert.equal(featureBounds({ ...feature, geometry: { type: 'Point', coordinates: [320000, 6800000] } }), null);
  assert.equal(featureBounds({ ...feature, geometry: { type: 'LineString', coordinates: [] } }), null);
});
