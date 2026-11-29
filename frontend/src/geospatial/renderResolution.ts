/** Cesium multiplies this by devicePixelRatio when recommended-resolution mode is off. */
export function renderResolutionScale(width: number, height: number, devicePixelRatio: number) {
  const ratio = Number.isFinite(devicePixelRatio) && devicePixelRatio > 0 ? devicePixelRatio : 1;
  const pixels = Math.max(1, width) * Math.max(1, height);
  const targetRatio = Math.min(ratio, 2, Math.sqrt(4_000_000 / pixels));
  return targetRatio / ratio;
}
