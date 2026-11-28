import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseAvailability, parseHealth, safeSourceUrl, displayTime } from '../src/api/contracts.ts';

// Synthetic contract fixtures are isolated to tests; never loaded by the application.
const dataset = () => ({
  dataset_id: 'test_only', name: 'Synthetic test fixture', provider: null,
  description: null, status: 'unavailable', data_category: 'synthetic', source_url: null,
  observation_start: null, observation_end: null, acquisition_timestamp: null,
  reference_year: null, crs: null, spatial_resolution: null, units: null,
  license: null, attribution: null, limitations: [], validation_errors: [],
  local_file_exists: false, validation_current: false,
});
const response = () => ({ datasets: [dataset()], missing_required_datasets: ['test_only'],
  ready_for_analysis: false, simulation_ready: false, limitations: [] });

test('preserves unknown metadata and unavailable file status without inventing observations', () => {
  const result = parseAvailability(response());
  assert.equal(result.datasets[0].reference_year, null);
  assert.equal(result.datasets[0].units, null);
  assert.equal(result.datasets[0].local_file_exists, false);
  assert.equal(result.simulation_ready, false);
});
test('rejects malformed availability envelopes and invalid dataset fields', () => {
  for (const value of [null, {}, { ...response(), ready_for_analysis: 'yes' },
    { ...response(), datasets: [{ ...dataset(), status: 'ready' }] },
    { ...response(), datasets: [{ ...dataset(), local_file_exists: 'true' }] },
    { ...response(), datasets: [{ ...dataset(), units: { speed: 4 } }] },
    { ...response(), datasets: [{ ...dataset(), data_category: 'estimated' }] }]) {
    assert.throws(() => parseAvailability(value));
  }
});
test('health liveness does not imply dataset or simulation readiness', () => {
  const health = parseHealth({ status: 'healthy', service: 'test', version: '1', environment: 'test' });
  assert.equal(health.status, 'healthy');
  assert.equal('simulation_ready' in health, false);
  assert.throws(() => parseHealth({ status: 'healthy' }));
});
test('allows provider HTTP links and rejects executable or local URLs', () => {
  assert.equal(safeSourceUrl('https://example.org/source'), 'https://example.org/source');
  for (const url of [null, 'javascript:alert(1)', 'file:///test', 'data:text/html,test', 'not a URL']) {
    assert.equal(safeSourceUrl(url), undefined);
  }
});
test('converts the documented UTC weather window to Finland-local dates', () => {
  assert.match(displayTime('2025-12-25T22:00:00Z'), /26 Dec 2025.*00:00/);
  assert.match(displayTime('2025-12-28T21:50:00Z'), /28 Dec 2025.*23:50/);
  assert.equal(displayTime(null), 'Not documented');
  assert.equal(displayTime('invalid'), 'Not documented');
});
