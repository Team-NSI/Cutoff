import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { realPowerContext } from '../src/dev/powerContext.ts';

test('power context preserves the cached OSM asset and leaves absent networks and outage state unknown', () => {
  for (const city of ['helsinki', 'espoo', 'rovaniemi']) {
    const raw = JSON.parse(fs.readFileSync(new URL(`../src/dev/fixtures/${city}-map-source.json`, import.meta.url), 'utf8'));
    const page = realPowerContext(raw);
    assert.equal(page.features.length, city === 'helsinki' ? 1 : 0);
    for (const feature of page.features) {
      const node = raw.elements.find((item: { type: string; id: number }) => `${item.type}/${item.id}` === feature.id);
      assert.deepEqual(feature.geometry.coordinates, [node.lon, node.lat]);
      assert.equal(feature.properties.name, node.tags.name);
      assert.equal(feature.properties.power, node.tags.power);
      assert.equal(feature.properties.operating_state, null);
      assert.equal(feature.properties.outage_status, null);
      assert.equal(feature.properties.exposure_index, undefined);
    }
  }
});
test('missing source nodes and projected coordinates cannot create a substitute power line', () => {
  // Synthetic fixtures are isolated to this unit test.
  assert.equal(realPowerContext({ elements: [{ type: 'way', id: 1, nodes: [1, 2], tags: { power: 'line' } }] }).features.length, 0);
  assert.throws(() => realPowerContext({ elements: [{ type: 'node', id: 1, lon: 320000, lat: 6800000, tags: { power: 'substation' } }] }));
});
