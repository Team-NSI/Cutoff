import { test } from 'node:test';
import assert from 'node:assert/strict';
import { configuredIonToken } from '../src/geospatial/mapProviders.ts';

test('a saved token cannot silently enable ion services or their required notices', () => {
  assert.equal(configuredIonToken({ VITE_CESIUM_ION_TOKEN: 'saved-token' }), undefined);
  assert.equal(configuredIonToken({ VITE_USE_CESIUM_ION: false, VITE_CESIUM_ION_TOKEN: 'saved-token' }), undefined);
  assert.equal(configuredIonToken({ VITE_USE_CESIUM_ION: 'true', VITE_CESIUM_ION_TOKEN: '  ' }), undefined);
  assert.equal(configuredIonToken({ VITE_USE_CESIUM_ION: 'true', VITE_CESIUM_ION_TOKEN: ' explicit-token ' }), 'explicit-token');
});
