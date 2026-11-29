import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import crypto from 'node:crypto';
import { realRoadSample, roadSampleBounds, rehearsalRoads, visualTestLayers } from '../src/dev/visualTestData.ts';
import { higherExposurePage } from '../src/api/vulnerability.ts';

const manifest = JSON.parse(fs.readFileSync(new URL('../src/dev/fixtures/roads-provenance.json', import.meta.url), 'utf8'));
test('three real city source caches retain their hashes, licences and unmodified OSM geometry', () => {
  assert.deepEqual(manifest.entries.map((e: { municipality: string }) => e.municipality), ['Helsinki', 'Espoo', 'Rovaniemi']);
  for (const entry of manifest.entries) {
    const bytes = fs.readFileSync(new URL(`../src/dev/fixtures/${entry.file}`, import.meta.url));
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), entry.sha256);
    assert.equal(entry.crs, 'EPSG:4326'); assert.equal(entry.license, 'ODbL-1.0');
    const raw = JSON.parse(bytes.toString('utf8'));
    const page = realRoadSample(raw);
    assert.ok(page.features.length > 0 && page.features.length <= 16);
    const nodes = new Map(raw.elements.filter((e: { type: string }) => e.type === 'node').map((n: { id: number; lon: number; lat: number }) => [n.id, [n.lon, n.lat]]));
    for (const feature of page.features) {
      const way = raw.elements.find((e: { type: string; id: number }) => e.type === 'way' && String(e.id) === feature.id);
      assert.deepEqual(feature.geometry.coordinates, way.nodes.map((id: number) => nodes.get(id)));
      assert.equal(feature.properties.exposure_index, undefined, 'source geometry is not a measured risk score');
    }
    assert.ok(roadSampleBounds(page).every(Number.isFinite));
  }
});

test('visual tests label fictional assumptions separately and never mutate real source geometry', () => {
  const entry = manifest.entries[0];
  const page = realRoadSample(JSON.parse(fs.readFileSync(new URL(`../src/dev/fixtures/${entry.file}`, import.meta.url), 'utf8')));
  const before = JSON.stringify(page);
  const testScene = visualTestLayers(page, true);
  assert.equal(testScene.roads.features.filter(f => f.properties.hypothetical_change_applied === true).length, 2);
  assert.ok(testScene.exposure.features.every(f => f.properties.synthetic_test_preview === true));
  assert.equal(JSON.stringify(page), before);
  assert.equal(visualTestLayers(page, false).roads.features.filter(f => f.properties.hypothetical_change_applied === true).length, 0);
  const chosen = String(page.features[4].properties.physical_segment_id);
  assert.deepEqual(visualTestLayers(page, true, [chosen, 'absent-source-id']).roads.features.filter(f => f.properties.hypothetical_change_applied === true).map(f => f.properties.physical_segment_id), [chosen]);
  // Even a hypothetical backend payload cannot admit these explicitly fictional values.
  const source = { ...testScene.exposure, total: 1, features: [testScene.exposure.features[0]] };
  const exposure = { classes: { relative_upper: { segments: 1, physical_length_m: 1 } }, summary: { evaluated_physical_segments: 1 }, weather: { reading: { timestamp_utc: '2025-12-27T22:00:00Z' } } };
  assert.equal(higherExposurePage(source, exposure as never), null);
});

test('deployed rehearsals apply selected assumptions without generating analytical scores', () => {
  const entry = manifest.entries[2];
  const source = realRoadSample(JSON.parse(fs.readFileSync(new URL(`../src/dev/fixtures/${entry.file}`, import.meta.url), 'utf8')));
  const before = JSON.stringify(source);
  const selected = String(source.features[3].properties.physical_segment_id);
  const roads = rehearsalRoads(source, true, [selected, 'unknown']);
  assert.deepEqual(roads.features.filter(f => f.properties.hypothetical_change_applied).map(f => f.properties.physical_segment_id), [selected]);
  assert.ok(roads.features.every(f => f.properties.exposure_index === undefined && f.properties.availability_is_observed === false && f.properties.synthetic_test_preview === true));
  assert.deepEqual(roads.features.map(f => f.geometry), source.features.map(f => f.geometry));
  assert.ok(rehearsalRoads(source, false, [selected]).features.every(f => f.properties.available_in_model === true));
  assert.equal(JSON.stringify(source), before);
});

test('invalid or missing source geometry produces no invented road sample', () => {
  assert.throws(() => realRoadSample({ elements: [] }));
  assert.throws(() => realRoadSample({ elements: [{ type: 'node', id: 1, lon: 300000, lat: 6700000 }] }));
  assert.throws(() => realRoadSample({ elements: [{ type: 'way', id: 1, tags: { highway: 'primary', name: 'Isolated synthetic test' }, nodes: [1, 2] }] }));
});
