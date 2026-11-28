import { test } from 'node:test';
import assert from 'node:assert/strict';
import { atmosphereStyle } from '../src/geospatial/AtmosphereIllustration.ts';

// Synthetic fixtures only; no measurements are inserted into the application.
const station = { position: [23, 61] as [number, number], reading: { station_id: 'isolated-test', timestamp_utc: '2025-01-01T00:00:00Z', ordinary_wind_speed_mps: 5, wind_gust_mps: 12, ordinary_wind_direction_deg: 270 } };
test('wind illustrations use mean wind direction; gust-only readings never invent a direction or snow', () => {
  const style = atmosphereStyle(station, null, false)!;
  assert.equal(style.directionTo, 90); assert.equal(style.speed, 5); assert.equal(style.snow, false);
  assert.equal(atmosphereStyle({ ...station, reading: { ...station.reading, ordinary_wind_direction_deg: null } }, null, false), null);
  assert.equal(atmosphereStyle({ ...station, reading: { ...station.reading, ordinary_wind_speed_mps: null } }, null, false), null);
  assert.equal(atmosphereStyle({ ...station, reading: { ...station.reading, ordinary_wind_speed_mps: 0 } }, null, false), null);
});
test('assumed snow and gust effects require the isolated exercise boundary', () => {
  const exercise = { bounds: [23, 61, 23.01, 61.01] as [number, number, number, number], paused: true };
  assert.equal(atmosphereStyle(null, exercise, false), null);
  assert.equal(atmosphereStyle(null, exercise, true)?.snow, true);
  assert.equal(atmosphereStyle(null, exercise, true)?.paused, true);
  assert.equal(atmosphereStyle(null, { ...exercise, bounds: [320000, 6800000, 330000, 6810000] }, true), null);
});
