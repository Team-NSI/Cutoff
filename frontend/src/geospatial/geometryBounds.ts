import type { GeographicPage } from './visualModes.ts';

/** Bounds of a verified LineString sample, used only to frame its original geometry. */
export function roadSampleBounds(source: GeographicPage): [number, number, number, number] {
  const positions = source.features.flatMap(feature => feature.geometry.coordinates as [number, number][]);
  return [Math.min(...positions.map(p => p[0])), Math.min(...positions.map(p => p[1])), Math.max(...positions.map(p => p[0])), Math.max(...positions.map(p => p[1]))];
}
