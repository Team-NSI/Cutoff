import { Cartesian3, Color, ColorMaterialProperty, ConstantProperty, CustomDataSource, GeoJsonDataSource, JulianDate, Viewer } from 'cesium';
import { treePercentage, type GeographicPage, type OverlayId, type WeatherReading } from './visualModes.ts';

export interface OverlaySettings { visible: boolean; opacity: number }
export type OverlayControls = Record<OverlayId, OverlaySettings>;
export interface OverlayData {
  forest: GeographicPage | null; roads: GeographicPage | null;
  weather: { reading: WeatherReading; position: [number, number] } | null;
}
export interface OverlaySelection { kind: OverlayId; title: string; properties: Record<string, unknown> }

export class OverlayManager {
  private sources: Partial<Record<OverlayId, GeoJsonDataSource | CustomDataSource>> = {};
  private dead = false;
  private controls: OverlayControls;
  private viewer: Viewer;
  private reportError: (kind: OverlayId) => void;
  constructor(viewer: Viewer, controls: OverlayControls, reportError: (kind: OverlayId) => void) {
    this.viewer = viewer;
    this.controls = controls;
    this.reportError = reportError;
  }

  async load(kind: OverlayId, data: GeographicPage | OverlayData['weather']) {
    if (!data) return;
    try {
      let source: GeoJsonDataSource | CustomDataSource;
      if (kind === 'weather' && 'reading' in data) {
        source = new CustomDataSource('FMI historical station observations');
        const w = data.reading;
        source.entities.add({
          id: 'weather-station', name: `FMI station ${w.station_id}`,
          position: Cartesian3.fromDegrees(...data.position),
          point: { pixelSize: 11, color: Color.fromCssColorString('#b5d7e4'), outlineWidth: 2, outlineColor: Color.fromCssColorString('#10171d') },
          properties: { ...w, overlay_kind: 'weather', source: 'Finnish Meteorological Institute', interpretation: 'Historical station observation, not a spatial wind field or forecast.' },
        });
      } else if ('features' in data) {
        source = await GeoJsonDataSource.load({ type: 'FeatureCollection', features: data.features }, { clampToGround: true });
        source.name = kind === 'forest' ? 'Copernicus road-buffer tree cover' : 'OpenStreetMap baseline roads';
        for (const entity of source.entities.values) {
          entity.properties?.addProperty('overlay_kind', kind);
          const properties = entity.properties?.getValue(JulianDate.now()) ?? {};
          entity.name = kind === 'forest' ? `Road-buffer tree cover · ${properties.physical_segment_id ?? 'source geometry'}` : `OSM road · ${properties.edge_id ?? 'source geometry'}`;
        }
      } else return;
      if (this.dead) { if (source instanceof GeoJsonDataSource) source.entities.removeAll(); return; }
      this.sources[kind] = source;
      await this.viewer.dataSources.add(source);
      if (this.dead) { if (!this.viewer.isDestroyed()) this.viewer.dataSources.remove(source, true); return; }
      this.update(this.controls);
    } catch { if (!this.dead) this.reportError(kind); }
  }

  update(controls: OverlayControls) {
    this.controls = controls;
    for (const kind of ['forest', 'roads', 'weather'] as const) {
      const source = this.sources[kind];
      if (!source) continue;
      source.show = controls[kind].visible;
      const opacity = Math.max(0, Math.min(1, controls[kind].opacity));
      for (const entity of source.entities.values) {
        const p = entity.properties?.getValue(JulianDate.now()) ?? {};
        const value = treePercentage(p);
        const color = kind === 'forest'
          ? value === null ? Color.fromCssColorString('#7f8a90') : Color.lerp(Color.fromCssColorString('#d8d3a0'), Color.fromCssColorString('#2b9a72'), value / 100, new Color())
          : Color.fromCssColorString(kind === 'weather' ? '#b5d7e4' : '#b6cbd7');
        color.alpha = opacity;
        if (entity.polygon) { entity.polygon.material = new ColorMaterialProperty(color); entity.polygon.outline = new ConstantProperty(false); }
        if (entity.polyline) { entity.polyline.material = new ColorMaterialProperty(color); entity.polyline.width = new ConstantProperty(kind === 'forest' ? 4 : 2); }
        if (entity.point) entity.point.color = new ConstantProperty(color);
      }
    }
    this.viewer.scene.requestRender();
  }

  destroy() {
    if (this.dead) return;
    this.dead = true;
    for (const source of Object.values(this.sources)) this.viewer.dataSources.remove(source, true);
  }
}
