import { Cartesian2, Cartesian3, Color, ColorMaterialProperty, ConstantProperty, Credit, CustomDataSource, GeoJsonDataSource, JulianDate, Viewer, LabelStyle, PolylineDashMaterialProperty, PolylineGlowMaterialProperty, PointGraphics, ConstantPositionProperty, DistanceDisplayCondition, HeightReference, BillboardGraphics, VerticalOrigin } from 'cesium';
import { treePercentage, type GeographicPage, type OverlayId, type WeatherReading } from './visualModes.ts';

export interface OverlaySettings { visible: boolean; opacity: number }
export type OverlayControls = Record<OverlayId, OverlaySettings>;
export interface OverlayData {
  forest: GeographicPage | null; roads: GeographicPage | null; exposure: GeographicPage | null; power?: GeographicPage | null;
  weather: { reading: WeatherReading; position: [number, number] } | null;
}
export interface OverlaySelection { kind: OverlayId; title: string; properties: Record<string, unknown> }

export class OverlayManager {
  private sources: Partial<Record<OverlayId, GeoJsonDataSource | CustomDataSource>> = {};
  private dead = false;
  private controls: OverlayControls;
  private credited = new Set<OverlayId>();
  private credits = { power: new Credit('Power infrastructure context: © OpenStreetMap contributors (ODbL). Operating state and electrical connectivity are unknown.', false), exposure: new Credit('Historical relative exposure · FMI (CC BY 4.0), Copernicus CLMS / EEA tree cover, © OpenStreetMap contributors (ODbL). Not temperature, damage or failure probability.', true), weather: new Credit('Finnish Meteorological Institute · CC BY 4.0', true), forest: new Credit('Copernicus Land Monitoring Service / EEA · Tree Cover Density', true), roads: new Credit('© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a> · ODbL', true) };
  private viewer: Viewer;
  private reportError: (kind: OverlayId) => void;
  private visualTest: boolean;
  constructor(viewer: Viewer, controls: OverlayControls, reportError: (kind: OverlayId) => void, visualTest = false) {
    this.viewer = viewer;
    this.controls = controls;
    this.reportError = reportError;
    this.visualTest = visualTest;
    if (visualTest) this.credits.exposure = new Credit('Rehearsal preview: simulated conditions on © OpenStreetMap geometry (ODbL).', false);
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
          label: { text: `FMI · gust ${w.wind_gust_mps === null ? 'unavailable' : `${w.wind_gust_mps} m/s`}`, font: '12px sans-serif', pixelOffset: new Cartesian2(0, -22), style: LabelStyle.FILL_AND_OUTLINE, outlineWidth: 3, outlineColor: Color.fromCssColorString('#10171d') },
          properties: { ...w, overlay_kind: 'weather', source: 'Finnish Meteorological Institute', interpretation: 'Historical station observation, not a spatial wind field or forecast.' },
        });
      } else if ('features' in data) {
        source = await GeoJsonDataSource.load({ type: 'FeatureCollection', features: data.features }, { clampToGround: true });
        source.name = kind === 'power' ? 'OSM power infrastructure · baseline context only' : kind === 'exposure' ? 'Backend higher relative exposure' : kind === 'forest' ? 'Copernicus road-buffer tree cover' : 'OpenStreetMap baseline roads';
        let markers = 0;
        for (const entity of source.entities.values) {
          entity.properties?.addProperty('overlay_kind', kind);
          const properties = entity.properties?.getValue(JulianDate.now()) ?? {};
          if (kind === 'power') {
            entity.name = `${properties.name ?? properties.power ?? 'Power infrastructure'} · OSM baseline`;
            entity.billboard = undefined;
            const positions = entity.polyline?.positions?.getValue(JulianDate.now());
            if (!entity.position && positions?.length) entity.position = new ConstantPositionProperty(positions[Math.floor(positions.length / 2)]);
            if (entity.position && markers < 200) {
              entity.billboard = new BillboardGraphics({ image: '/markers/power-asset.svg', width: 27, height: 35, verticalOrigin: VerticalOrigin.BOTTOM, heightReference: HeightReference.CLAMP_TO_GROUND, distanceDisplayCondition: new DistanceDisplayCondition(0, 400000) }); markers++;
            }
          }
          if (kind !== 'power') entity.name = kind === 'exposure' ? `${this.visualTest ? 'Simulated scenario emphasis' : 'Higher relative exposure'} · ${properties.physical_segment_id}` : kind === 'forest' ? `Road-buffer tree cover · ${properties.physical_segment_id ?? 'source geometry'}` : `OSM road · ${properties.edge_id ?? 'source geometry'}`;
          if (kind === 'exposure' && entity.polyline && markers < 200) {
            const positions = entity.polyline.positions?.getValue(JulianDate.now());
            if (positions?.length) {
              // A representative source vertex, not a detected damage location.
              entity.position = new ConstantPositionProperty(positions[Math.floor(positions.length / 2)]);
              entity.point = new PointGraphics({ pixelSize: 7, outlineWidth: 2, outlineColor: Color.fromCssColorString('#10171d'), heightReference: HeightReference.CLAMP_TO_GROUND, distanceDisplayCondition: new DistanceDisplayCondition(0, 400000) });
              markers++;
            }
          }
          if (kind === 'roads' && properties.hypothetical_change_applied === true && properties.available_in_model === false && entity.polyline && markers < 200) {
            const positions = entity.polyline.positions?.getValue(JulianDate.now());
            if (positions?.length) {
              entity.position = new ConstantPositionProperty(positions[Math.floor(positions.length / 2)]);
              entity.billboard = new BillboardGraphics({ image: '/markers/road-lock.svg', width: 28, height: 36, verticalOrigin: VerticalOrigin.BOTTOM, heightReference: HeightReference.CLAMP_TO_GROUND, distanceDisplayCondition: new DistanceDisplayCondition(0, 400000) });
              entity.name = `Simulated road restriction · ${properties.name ?? properties.physical_segment_id ?? properties.edge_id ?? 'source road'}`;
              markers++;
            }
          }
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
    for (const kind of ['forest', 'roads', 'weather', 'exposure', 'power'] as const) {
      const source = this.sources[kind];
      if (!source) continue;
      source.show = controls[kind].visible;
      if (source.show && !this.credited.has(kind)) { this.viewer.creditDisplay.addStaticCredit(this.credits[kind]); this.credited.add(kind); }
      if (!source.show && this.credited.has(kind)) { this.viewer.creditDisplay.removeStaticCredit(this.credits[kind]); this.credited.delete(kind); }
      const opacity = Math.max(0, Math.min(1, controls[kind].opacity));
      for (const entity of source.entities.values) {
        const p = entity.properties?.getValue(JulianDate.now()) ?? {};
        const value = treePercentage(p);
        const hypothetical = kind === 'roads' && p.hypothetical_change_applied === true && p.available_in_model === false;
        const score = typeof p.exposure_index === 'number' && Number.isFinite(p.exposure_index) ? Math.max(0, Math.min(100, p.exposure_index)) : null;
        const color = kind === 'exposure' ? score === null ? Color.fromCssColorString('#7f8a90') : Color.lerp(Color.fromCssColorString('#e9c48b'), Color.fromCssColorString('#de8b91'), score / 100, new Color()) : hypothetical ? Color.fromCssColorString('#e7a17d') : kind === 'forest'
          ? value === null ? Color.fromCssColorString('#7f8a90') : Color.lerp(Color.fromCssColorString('#d8d3a0'), Color.fromCssColorString('#2b9a72'), value / 100, new Color())
          : Color.fromCssColorString(kind === 'power' ? '#d4ba7c' : kind === 'weather' ? '#b5d7e4' : '#b6cbd7');
        color.alpha = opacity;
        if (entity.polygon) { entity.polygon.material = new ColorMaterialProperty(color); entity.polygon.outline = new ConstantProperty(false); }
        if (entity.polyline) { entity.polyline.material = kind === 'exposure' ? new PolylineGlowMaterialProperty({ color, glowPower: .2 }) : hypothetical ? new PolylineDashMaterialProperty({ color, dashLength: 12 }) : new ColorMaterialProperty(color); entity.polyline.width = new ConstantProperty(kind === 'exposure' ? 8 : kind === 'forest' || hypothetical ? 4 : 2); }
        if (entity.polygon) entity.polygon.zIndex = new ConstantProperty(hypothetical ? 30 : kind === 'exposure' ? 20 : 10);
        if (entity.polyline) entity.polyline.zIndex = new ConstantProperty(hypothetical ? 30 : kind === 'exposure' ? 20 : kind === 'forest' ? 10 : 0);
        if (entity.point) entity.point.color = new ConstantProperty(color);
        if (entity.billboard) entity.billboard.color = new ConstantProperty(Color.WHITE.withAlpha(opacity));
        if (entity.label) entity.label.fillColor = new ConstantProperty(color);
      }
    }
    this.viewer.scene.requestRender();
  }

  destroy() {
    if (this.dead) return;
    this.dead = true;
    for (const kind of this.credited) this.viewer.creditDisplay.removeStaticCredit(this.credits[kind]);
    this.credited.clear();
    for (const source of Object.values(this.sources)) this.viewer.dataSources.remove(source, true);
  }
}
