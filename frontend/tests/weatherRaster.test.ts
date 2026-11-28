import { test, mock } from 'node:test';
import assert from 'node:assert/strict';
import { SingleTileImageryProvider } from 'cesium';
import { WeatherRasterManager } from '../src/geospatial/WeatherRasterManager.ts';
import { forecastProduct } from '../src/geospatial/dwdWeather.ts';

test('forecast switching discards stale imagery, keeps one texture, and never moves the camera', async () => {
  const original = { matchMedia: globalThis.matchMedia, cancelAnimationFrame: globalThis.cancelAnimationFrame };
  Object.assign(globalThis, { matchMedia: () => ({ matches: true }), cancelAnimationFrame() {} });
  const pending: ((value: unknown) => void)[] = [];
  const providerMock = mock.method(SingleTileImageryProvider, 'fromUrl', () => new Promise(resolve => pending.push(resolve)));
  const layers: { alpha: number; dead: boolean; isDestroyed(): boolean }[] = [];
  const states: string[] = [];
  const viewer = { isDestroyed: () => false, scene: { requestRender() {} },
    camera: { flyTo() { assert.fail('Forecast must preserve camera'); } },
    imageryLayers: { addImageryProvider() { const layer = { alpha: 0, dead: false, isDestroyed() { return this.dead; } }; layers.push(layer); return layer; },
      remove(layer: typeof layers[number]) { layer.dead = true; layers.splice(layers.indexOf(layer), 1); } } };
  const manager = new WeatherRasterManager(viewer as never, state => states.push(state));
  const run = '2025-01-01T00:00:00.000Z';
  const product = forecastProduct(run, run, '2025-01-01T03:00:00.000Z/2025-01-02T00:00:00.000Z/PT3H');
  try {
    const first = manager.update({ product, time: product.times[0], opacity: .8 });
    const second = manager.update({ product, time: product.times[1], opacity: .8 });
    pending[0]({}); await first; assert.equal(layers.length, 0);
    pending[1]({}); await second; assert.equal(layers.length, 1);
    await manager.update({ product, time: product.times[1], opacity: .4 });
    assert.equal(providerMock.mock.calls.length, 2, 'opacity does not refetch weather');
    assert.equal(layers[0].alpha, .4);
    await manager.update(null); assert.equal(layers.length, 0);
    const last = manager.update({ product, time: product.times[2], opacity: .8 });
    manager.destroy(); pending[2]({}); await last;
    assert.equal(layers.length, 0, 'late requests cannot reattach after viewer cleanup');
    assert.deepEqual(states.slice(0, 4), ['loading', 'loading', 'ready', 'idle']);
  } finally { manager.destroy(); providerMock.mock.restore(); Object.assign(globalThis, original); }
});
