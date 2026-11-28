import { test } from 'node:test';
import assert from 'node:assert/strict';
import { JulianDate, Cartesian3, PolylineGlowMaterialProperty, PolylineDashMaterialProperty, type CustomDataSource } from 'cesium';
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
  const controls: OverlayControls = { power: { visible: false, opacity: .9 }, exposure: { visible: false, opacity: .8 }, forest: { visible: false, opacity: .6 }, roads: { visible: false, opacity: .8 }, weather: { visible: true, opacity: .9 } };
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

test('exposure markers use source road vertices and hypothetical obstructions draw above the glow', async () => {
  const sources: CustomDataSource[] = [];
  const errors: string[] = [];
  const viewer = { scene: { requestRender() {} }, isDestroyed: () => false,
    creditDisplay: { addStaticCredit() {}, removeStaticCredit() {} },
    dataSources: { add(source: CustomDataSource) { sources.push(source); return Promise.resolve(source); }, remove(source: CustomDataSource) { sources.splice(sources.indexOf(source), 1); } } };
  const controls: OverlayControls = { power: { visible: false, opacity: .9 }, exposure: { visible: true, opacity: .8 }, roads: { visible: true, opacity: .9 }, forest: { visible: false, opacity: .6 }, weather: { visible: false, opacity: .9 } };
  const manager = new OverlayManager(viewer as never, controls, kind => errors.push(kind));
  const page = { type: 'FeatureCollection' as const, total: 1, offset: 0, limit: 5000, features: [{ type: 'Feature' as const, properties: { physical_segment_id: 'synthetic-road', exposure_index: 70 }, geometry: { type: 'LineString' as const, coordinates: [[23, 61], [23.01, 61.01]] } }] };
  try {
    await manager.load('exposure', page);
    const exposure = sources[0].entities.values[0];
    assert.ok(exposure.polyline?.material instanceof PolylineGlowMaterialProperty);
    assert.equal(exposure.polyline.zIndex?.getValue(JulianDate.now()), 20);
    assert.ok(exposure.point);
    assert.ok(Cartesian3.distance(exposure.position!.getValue(JulianDate.now())!, Cartesian3.fromDegrees(23.01, 61.01)) < 1e-5);
    await manager.load('roads', { ...page, features: [{ ...page.features[0], properties: { hypothetical_change_applied: true, available_in_model: false } }] });
    const road = sources[1].entities.values[0];
    assert.ok(road.polyline?.material instanceof PolylineDashMaterialProperty);
    assert.equal(road.polyline.zIndex?.getValue(JulianDate.now()), 30);
    assert.ok(road.billboard, 'only explicitly unavailable exercise roads get a lock pin');
    assert.ok(Cartesian3.distance(road.position!.getValue(JulianDate.now())!, Cartesian3.fromDegrees(23.01, 61.01)) < 1e-5);
    assert.deepEqual(errors, []);
  } finally { manager.destroy(); }
  assert.equal(sources.length, 0);
});
