import { test } from 'node:test';
import assert from 'node:assert/strict';
import { renderResolutionScale } from '../src/geospatial/renderResolution.ts';

test('high-DPI maps render at physical display resolution without the previous subpixel downscale', () => {
  assert.equal(renderResolutionScale(900, 850, 2) * 2, 2);
  assert.equal(renderResolutionScale(900, 850, 3) * 3, 2);
  assert.equal(renderResolutionScale(900, 850, 1), 1);
});
test('large viewports keep framebuffer memory bounded and invalid device ratios are safe', () => {
  const scale = renderResolutionScale(3840, 2160, 2);
  assert.ok(3840 * 2160 * (scale * 2) ** 2 <= 4_000_001);
  assert.equal(renderResolutionScale(900, 850, NaN), 1);
});
