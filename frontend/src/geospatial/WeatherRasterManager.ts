import { Credit, SingleTileImageryProvider, Rectangle, type ImageryLayer, type Viewer } from 'cesium';
import { weatherImageUrl, type WeatherProduct } from './dwdWeather.ts';

export interface WeatherRaster { product: WeatherProduct; time: string; opacity: number }
export type WeatherRasterStatus = 'idle' | 'loading' | 'ready' | 'unavailable';

/** One bounded global texture (~4 MB decoded), no extra viewer, terrain or camera changes. */
export class WeatherRasterManager {
  private viewer: Viewer;
  private report: (status: WeatherRasterStatus) => void;
  private layer?: ImageryLayer;
  private pending = 0;
  private frame = 0;
  private key = '';
  private opacity = .88;
  private dead = false;
  constructor(viewer: Viewer, report: (status: WeatherRasterStatus) => void) { this.viewer = viewer; this.report = report; }

  async update(value: WeatherRaster | null) {
    if (this.dead) return;
    if (!value) {
      this.pending++; this.key = ''; cancelAnimationFrame(this.frame);
      this.removeLayer(); this.report('idle'); return;
    }
    this.opacity = Math.max(0, Math.min(1, value.opacity));
    const key = `${value.product.run}:${value.time}`;
    if (key === this.key) {
      if (this.layer) { cancelAnimationFrame(this.frame); this.layer.alpha = this.opacity; this.viewer.scene.requestRender(); }
      return;
    }
    const request = ++this.pending;
    this.key = key;
    // Do not leave an old forecast visible under a new timestamp while it loads.
    this.removeLayer(); this.report('loading');
    let timeout: ReturnType<typeof setTimeout> | undefined;
    try {
      const loading = SingleTileImageryProvider.fromUrl(weatherImageUrl(value.product, value.time), {
        rectangle: Rectangle.MAX_VALUE,
        credit: new Credit('Deutscher Wetterdienst (DWD) · AICON forecast · 2 m air temperature (°C). <a href="https://www.dwd.de/copyright" target="_blank" rel="noreferrer">Source and terms</a>. Not historical Hannes evidence.', false),
      });
      const provider = await Promise.race([loading, new Promise<never>((_, reject) => { timeout = setTimeout(() => reject(Error('Weather image timeout')), 20000); })]);
      clearTimeout(timeout);
      if (this.dead || request !== this.pending || this.viewer.isDestroyed()) return;
      this.layer = this.viewer.imageryLayers.addImageryProvider(provider);
      this.layer.alpha = 0;
      this.report('ready');
      const layer = this.layer, began = performance.now();
      const duration = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 380;
      const draw = (now: number) => {
        if (this.dead || request !== this.pending || layer.isDestroyed()) return;
        const progress = duration ? Math.min(1, (now - began) / duration) : 1;
        layer.alpha = this.opacity * progress; this.viewer.scene.requestRender();
        if (progress < 1) this.frame = requestAnimationFrame(draw);
      };
      draw(began);
    } catch { if (!this.dead && request === this.pending) { this.key = ''; this.report('unavailable'); } }
    finally { clearTimeout(timeout); }
  }
  private removeLayer() {
    cancelAnimationFrame(this.frame);
    if (this.layer && !this.viewer.isDestroyed()) { this.viewer.imageryLayers.remove(this.layer, true); this.viewer.scene.requestRender(); }
    this.layer = undefined;
  }
  destroy() { this.dead = true; this.pending++; this.removeLayer(); }
}
