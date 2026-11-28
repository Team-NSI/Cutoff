import {
  ImageryLayer, Ion, IonImageryProvider, UrlTemplateImageryProvider, Viewer,
  type ImageryProvider,
} from 'cesium';
import { basemapStyle, NIGHT_IMAGERY_URL, type VisualMode } from './visualModes.ts';

/** Owns only three bounded imagery layers; never changes camera or recreates the viewer. */
export class BasemapManager {
  private satellite?: ImageryLayer;
  private night?: ImageryLayer;
  private dead = false;
  private satelliteFailed = false;
  private nightFailed = false;
  private nightRequested = false;
  private mode: VisualMode = 'satellite';
  private visible = true;
  private frame = 0;
  private cleanups: (() => void)[] = [];
  private satelliteName = 'Natural Earth · bundled global imagery';
  private viewer: Viewer;
  private fallback: ImageryLayer;
  private report: (message: string) => void;

  constructor(viewer: Viewer, fallback: ImageryLayer, report: (message: string) => void) {
    this.viewer = viewer;
    this.fallback = fallback;
    this.report = report;
  }

  async loadSatellite(token?: string) {
    try {
      if (token) Ion.defaultAccessToken = token;
      const provider = token ? await IonImageryProvider.fromAssetId(2) : new UrlTemplateImageryProvider({
        url: 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        maximumLevel: 17,
        credit: 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
      });
      if (this.dead) return;
      this.satelliteName = token ? 'Cesium ion · world imagery' : 'Esri · world imagery';
      this.satellite = this.attach(provider, 'satellite');
      this.satellite.alpha = 0;
      this.apply();
    } catch { if (!this.dead) { this.satelliteFailed = true; this.apply(); } }
  }

  setMode(mode: VisualMode, visible: boolean) {
    this.mode = mode;
    this.visible = visible;
    if (mode === 'night' && !this.nightRequested) {
      this.nightRequested = true;
      try {
        this.night = this.attach(new UrlTemplateImageryProvider({
          url: NIGHT_IMAGERY_URL, maximumLevel: 8,
          credit: 'NASA / NOAA · Suomi NPP VIIRS Earth at Night (2012), NASA GIBS. Historical composite; not outage evidence.',
        }), 'night');
        this.night.alpha = 0;
      } catch { this.nightFailed = true; }
    }
    this.apply();
  }

  private attach(provider: ImageryProvider, kind: 'satellite' | 'night') {
    // Bases remain below independent weather imagery, even when they finish loading later.
    const layer = this.viewer.imageryLayers.addImageryProvider(provider, 1);
    const remove = provider.errorEvent.addEventListener(() => {
      // Do not destroy imagery inside Cesium's tile traversal. Fail once, without retry loops.
      queueMicrotask(() => {
        if (this.dead || layer.isDestroyed()) return;
        if (kind === 'night') { this.nightFailed = true; this.night = undefined; }
        else { this.satelliteFailed = true; this.satellite = undefined; }
        this.viewer.imageryLayers.remove(layer, true);
        this.apply();
      });
    });
    this.cleanups.push(remove);
    return layer;
  }

  private apply() {
    if (this.dead) return;
    cancelAnimationFrame(this.frame);
    const night = this.mode === 'night' && !!this.night && !this.nightFailed;
    const style = basemapStyle(this.mode === 'night' && !night ? 'analytical' : this.mode);
    const layers = [this.fallback, this.satellite, this.night].filter((v): v is ImageryLayer => !!v && !v.isDestroyed());
    const target = layers.map(layer => ({
      layer, alpha: layer === this.night ? Number(night) : layer === this.fallback ? 1 : Number(!night),
      brightness: layer === this.night ? 1 : style.brightness,
      saturation: layer === this.night ? 1 : style.saturation,
      contrast: layer === this.night ? 1 : style.contrast,
    }));
    const start = target.map(({ layer }) => ({ alpha: layer.alpha, brightness: layer.brightness, saturation: layer.saturation, contrast: layer.contrast }));
    for (const layer of layers) layer.show = this.visible;
    this.viewer.scene.globe.enableLighting = ['satellite', 'terrain'].includes(this.mode);
    const status = this.mode === 'night'
      ? this.nightFailed ? 'Night imagery unavailable · dark basemap fallback' : 'NASA / NOAA VIIRS · 2012 night-light composite'
      : this.satelliteFailed ? 'Natural Earth · satellite provider unavailable' : this.satelliteName;
    this.report(status);
    const duration = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 420;
    const began = performance.now();
    const draw = (now: number) => {
      if (this.dead) return;
      const t = duration ? Math.min(1, (now - began) / duration) : 1;
      const easing = t * t * (3 - 2 * t);
      target.forEach((v, i) => {
        if (v.layer.isDestroyed()) return;
        for (const key of ['alpha', 'brightness', 'saturation', 'contrast'] as const) v.layer[key] = start[i][key] + (v[key] - start[i][key]) * easing;
      });
      this.viewer.scene.requestRender();
      if (t < 1) this.frame = requestAnimationFrame(draw);
    };
    draw(began);
  }

  destroy() {
    this.dead = true;
    cancelAnimationFrame(this.frame);
    this.cleanups.forEach(remove => remove());
  }
}
