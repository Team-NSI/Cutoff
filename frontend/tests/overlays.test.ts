import { test } from 'node:test';
import assert from 'node:assert/strict';
import { JulianDate, type CustomDataSource } from 'cesium';
import { OverlayManager, type OverlayControls } from '../src/geospatial/OverlayManager.ts';

test('isolated station overlay retains observations, supports opacity, and cleans up independently', async () => {
  // Synthetic fixture only. No station, observation or coordinates enter the application.
  const sources: CustomDataSource[] = [];
  const errors: string[] = [];
  const credits = new Set();
  const viewer = { scene: { requestRender() {} }, isDestroyed: () => false,
    creditDisplay: { addStaticCredit(credit: unknown) { credits.add(credit); }, removeStaticCredit(credit: unknown) { credits.delete(credit); } },
    dataSources: { add(source: CustomDataSource) { sources.push(source); return Promise.resolve(source); },
      remove(source: CustomDataSource) { const i = sources.indexOf(source); if (i >= 0) sources.splice(i, 1); } } };
  const controls: OverlayControls = { forest: { visible: false, opacity: .6 }, roads: { visible: false, opacity: .8 }, weather: { visible: true, opacity: .9 } };
  const manager = new OverlayManager(viewer as never, controls, kind => errors.push(kind));
  await manager.load('weather', { reading: { station_id: 'synthetic-test', timestamp_utc: '2025-12-27T22:00:00Z',
    wind_gust_mps: 12, ordinary_wind_speed_mps: 4, ordinary_wind_direction_deg: null }, position: [23, 61] });
  assert.deepEqual(errors, []);
  assert.equal(sources.length, 1);
  assert.equal(credits.size, 1);
  const station = sources[0].entities.values[0];
  assert.equal(station.properties?.getValue(JulianDate.now()).wind_gust_mps, 12);
  assert.equal(station.properties?.getValue(JulianDate.now()).ordinary_wind_direction_deg, null);
  manager.update({ ...controls, weather: { visible: true, opacity: .25 } });
  assert.equal(station.point?.color?.getValue(JulianDate.now()).alpha, .25);
  manager.update({ ...controls, weather: { visible: false, opacity: .25 } });
  assert.equal(sources[0].show, false);
  assert.equal(credits.size, 0);
  manager.destroy(); manager.destroy();
  assert.equal(sources.length, 0);
});
