import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BasemapManager } from '../src/geospatial/BasemapManager.ts';

test('mode changes preserve camera, bound imagery caching, isolate overlay visibility and stop failed providers', async () => {
  // A fake viewer in an isolated unit test: no WebGL, provider requests or application datasets.
  const original = { matchMedia: globalThis.matchMedia, requestAnimationFrame: globalThis.requestAnimationFrame, cancelAnimationFrame: globalThis.cancelAnimationFrame };
  Object.assign(globalThis, { matchMedia: () => ({ matches: true }), requestAnimationFrame: () => 1, cancelAnimationFrame: () => {} });
  const makeLayer = (provider?: unknown) => ({ provider, alpha: 1, brightness: 1, saturation: 1, contrast: 1, show: true, dead: false, isDestroyed() { return this.dead; } });
  const fallback = makeLayer();
  const layers = [fallback];
  let cameraCalls = 0;
  const messages: string[] = [];
  const viewer = { scene: { globe: { enableLighting: false }, requestRender() {} },
    camera: { flyTo() { cameraCalls++; }, setView() { cameraCalls++; } },
    dataSources: { show: true },
    imageryLayers: { addImageryProvider(provider: unknown) { const layer = makeLayer(provider); layers.push(layer); return layer; },
      remove(layer: ReturnType<typeof makeLayer>) { layer.dead = true; layers.splice(layers.indexOf(layer), 1); } } };
  const manager = new BasemapManager(viewer as never, fallback as never, message => messages.push(message));
  try {
    await manager.loadSatellite();
    assert.equal(layers.length, 2);
    for (const mode of ['analytical', 'weather', 'environmental', 'terrain', 'satellite'] as const) manager.setMode(mode, true);
    manager.setMode('night', true);
    manager.setMode('analytical', true);
    manager.setMode('night', true);
    assert.equal(layers.length, 3, 'night provider is reused rather than recreated');
    assert.equal(cameraCalls, 0, 'mode switching never invokes camera methods');
    const night = layers[2];
    assert.equal(night.alpha, 1);
    manager.setMode('night', false);
    assert.ok(layers.every(layer => !layer.show));
    assert.equal(viewer.dataSources.show, true, 'basemap visibility does not hide independent overlays');
    manager.setMode('night', true);
    (night.provider as { errorEvent: { raiseEvent(value: object): void } }).errorEvent.raiseEvent({ message: 'Synthetic provider failure' });
    await Promise.resolve();
    assert.equal(layers.length, 2);
    assert.match(messages.at(-1)!, /Night imagery unavailable/);
    manager.setMode('night', true);
    assert.equal(layers.length, 2, 'provider failures do not trigger automatic retry loops');
  } finally { manager.destroy(); Object.assign(globalThis, original); }
});
