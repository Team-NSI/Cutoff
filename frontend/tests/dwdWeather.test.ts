import { test } from 'node:test';
import assert from 'node:assert/strict';
import { forecastProduct, weatherImageUrl } from '../src/geospatial/dwdWeather.ts';

// Isolated metadata fixtures; no dates or values are registered as application data.
const run = '2025-01-01T00:00:00.000Z';
test('forecast requests pin both the provider run and an explicitly advertised valid time', () => {
  const product = forecastProduct(run, run, '2025-01-01T00:00:00.000Z/2025-01-02T00:00:00.000Z/PT3H');
  assert.equal(product.initialTime, '2025-01-01T12:00:00.000Z');
  assert.equal(product.times.length, 8);
  const url = new URL(weatherImageUrl(product, product.initialTime));
  assert.equal(url.searchParams.get('DIM_REFERENCE_TIME'), run);
  assert.equal(url.searchParams.get('time'), product.initialTime);
  assert.equal(url.searchParams.get('bbox'), '-180,-90,180,90');
  assert.equal(url.searchParams.get('srs'), 'EPSG:4326');
  assert.throws(() => weatherImageUrl(product, 'current'));
});
test('missing run metadata, naive timestamps, huge ranges and unsupported cadence produce no forecast', () => {
  for (const [reference, runs, extent] of [
    [run, '', '2025-01-01T12:00:00.000Z'],
    ['2025-01-01T00:00:00', run, '2025-01-01T12:00:00.000Z'],
    [run, run, '2025-01-01T00:00:00.000Z/2027-01-01T00:00:00.000Z/PT3H'],
    [run, run, '2025-01-01T00:00:00.000Z/2025-01-02T00:00:00.000Z/PT0H'],
    [run, run, run],
  ]) assert.throws(() => forecastProduct(reference, runs, extent));
});
