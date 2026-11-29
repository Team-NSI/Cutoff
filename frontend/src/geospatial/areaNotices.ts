import type { GeographicFeature, GeographicPage } from './visualModes.ts';

export interface AreaNotice { id: string; title: string; kind: 'exposure' | 'obstruction' | 'power'; feature: GeographicFeature; simulated: boolean }
export function areaNotices(exposure: GeographicPage | null, roads: GeographicPage | null, preview = false, power: GeographicPage | null = null): AreaNotice[] {
  const notices: AreaNotice[] = [], seen = new Set<string>();
  const append = (feature: GeographicFeature, kind: AreaNotice['kind']) => {
    const p = feature.properties;
    if (!preview && p.synthetic_test_preview === true) return;
    const sourceId = p.source_element ?? p.physical_segment_id ?? p.edge_id ?? feature.id;
    if (typeof sourceId !== 'string' && typeof sourceId !== 'number') return;
    const id = `${kind}:${sourceId}`;
    if (seen.has(id)) return;
    seen.add(id);
    notices.push({ id, kind, feature, title: typeof p.name === 'string' && p.name.trim() ? p.name : String(sourceId), simulated: preview || kind === 'obstruction' });
  };
  for (const feature of exposure?.features ?? []) append(feature, 'exposure');
  for (const feature of roads?.features ?? []) if (feature.properties.hypothetical_change_applied === true && feature.properties.available_in_model === false) append(feature, 'obstruction');
  if (preview) for (const feature of power?.features ?? []) if (feature.properties.exercise_power_unavailable === true) append(feature, 'power');
  return notices;
}

/** Navigation bounds from the actual source geometry, never an inferred damage area. */
export function featureBounds(feature: GeographicFeature): [number, number, number, number] | null {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity, count = 0, invalid = false;
  function visit(value: unknown, depth = 0) {
    if (!Array.isArray(value) || !value.length || depth > 5) { invalid = true; return; }
    if (typeof value[0] === 'number') {
      const [lon, lat] = value;
      if (++count > 250000 || typeof lat !== 'number' || !Number.isFinite(lon) || !Number.isFinite(lat) || Math.abs(lon) > 180 || Math.abs(lat) > 90) { invalid = true; return; }
      w = Math.min(w, lon); e = Math.max(e, lon); s = Math.min(s, lat); n = Math.max(n, lat);
    } else value.forEach(child => visit(child, depth + 1));
  }
  visit(feature.geometry.coordinates);
  return invalid || !count ? null : [Math.max(-180, w - .002), Math.max(-90, s - .002), Math.min(180, e + .002), Math.min(90, n + .002)];
}
