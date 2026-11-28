import { Cartesian3, EllipsoidalOccluder, SceneTransforms, type Viewer } from 'cesium';
import type { OverlayData } from './OverlayManager.ts';

export interface ExerciseAtmosphere { bounds: [number, number, number, number]; paused: boolean }
export interface AtmosphereStyle { centre: [number, number]; directionTo: number; speed: number; snow: boolean; paused: boolean; label: string }
export function atmosphereStyle(station: OverlayData['weather'], exercise: ExerciseAtmosphere | null, allowExercise: boolean): AtmosphereStyle | null {
  if (exercise && allowExercise) {
    const [w, s, e, n] = exercise.bounds;
    if (![w, s, e, n].every(Number.isFinite) || w > e || s > n || w < -180 || e > 180 || s < -90 || n > 90) return null;
    // Decorative exercise parameters; these are not observations or model predictions.
    return { centre: [(w + e) / 2, (s + n) / 2], directionTo: 110, speed: 8, snow: true, paused: exercise.paused, label: 'Rehearsal atmosphere · simulated snow and gusts' };
  }
  const w = station?.reading, position = station?.position;
  if (!w || !position || !position.every(Number.isFinite) || Math.abs(position[0]) > 180 || Math.abs(position[1]) > 90 || w.ordinary_wind_speed_mps === null || !Number.isFinite(w.ordinary_wind_speed_mps) || w.ordinary_wind_speed_mps <= 0 || w.ordinary_wind_direction_deg === null || !Number.isFinite(w.ordinary_wind_direction_deg) || w.ordinary_wind_direction_deg < 0 || w.ordinary_wind_direction_deg > 360) return null;
  return { centre: position, directionTo: (w.ordinary_wind_direction_deg + 180) % 360, speed: w.ordinary_wind_speed_mps, snow: false, paused: false, label: 'Station mean wind · illustrative, not a spatial field' };
}

/** A small 2D illustration anchored to Earth. No second WebGL context or weather interpolation. */
export class AtmosphereIllustration {
  private canvas = document.createElement('canvas');
  private context: CanvasRenderingContext2D | null;
  private frame = 0;
  private dead = false;
  private removeRender?: () => void;
  private viewer: Viewer;
  private style: AtmosphereStyle;
  private anchor: Cartesian3;
  private directionPoint: Cartesian3;
  constructor(viewer: Viewer, style: AtmosphereStyle) {
    this.viewer = viewer; this.style = style;
    this.canvas.className = 'atmosphere-illustration'; this.canvas.setAttribute('aria-hidden', 'true');
    viewer.container.appendChild(this.canvas); this.context = this.canvas.getContext('2d');
    const [lon, lat] = style.centre, radians = style.directionTo * Math.PI / 180;
    this.anchor = Cartesian3.fromDegrees(lon, lat);
    this.directionPoint = Cartesian3.fromDegrees(lon + Math.sin(radians) * .002 / Math.max(.15, Math.cos(lat * Math.PI / 180)), lat + Math.cos(radians) * .002);
    const still = style.paused || matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (still) { this.removeRender = viewer.scene.postRender.addEventListener(() => this.draw(0)); this.draw(0); }
    else {
      let last = 0;
      const tick = (now: number) => {
        if (this.dead) return;
        if (!document.hidden && now - last >= 50) { this.draw(now / 1000); last = now; }
        this.frame = requestAnimationFrame(tick);
      };
      this.frame = requestAnimationFrame(tick);
    }
  }
  private draw(time: number) {
    if (this.dead || this.viewer.isDestroyed() || !this.context) return;
    const v = this.viewer, ctx = this.context, width = v.container.clientWidth, height = v.container.clientHeight;
    const scale = Math.min(window.devicePixelRatio || 1, 1.25);
    if (this.canvas.width !== Math.round(width * scale) || this.canvas.height !== Math.round(height * scale)) {
      this.canvas.width = Math.round(width * scale); this.canvas.height = Math.round(height * scale);
    }
    ctx.setTransform(scale, 0, 0, scale, 0, 0); ctx.clearRect(0, 0, width, height);
    if (v.camera.positionCartographic.height > 200000 || !new EllipsoidalOccluder(v.scene.globe.ellipsoid, v.camera.positionWC).isPointVisible(this.anchor)) return;
    const centre = SceneTransforms.worldToWindowCoordinates(v.scene, this.anchor), direction = SceneTransforms.worldToWindowCoordinates(v.scene, this.directionPoint);
    if (!centre || !direction || centre.x < -200 || centre.x > width + 200 || centre.y < -200 || centre.y > height + 200) return;
    const radius = Math.min(240, Math.max(120, width * .28));
    const angle = Math.atan2(direction.y - centre.y, direction.x - centre.x);
    ctx.save(); ctx.translate(centre.x, centre.y);
    ctx.beginPath(); ctx.ellipse(0, 0, radius, radius * .75, 0, 0, Math.PI * 2); ctx.clip();
    if (this.style.snow) {
      const haze = ctx.createRadialGradient(0, 0, 20, 0, 0, radius);
      haze.addColorStop(0, '#bdd4e119'); haze.addColorStop(1, '#bdd4e100'); ctx.fillStyle = haze; ctx.fillRect(-radius, -radius, radius * 2, radius * 2);
    }
    ctx.save(); ctx.rotate(angle);
    const drift = time * Math.min(38, this.style.speed * 2 + 6);
    for (let i = 0; i < 28; i++) {
      const x = ((i * 59.3 + drift) % (radius * 2)) - radius, y = Math.sin(i * 13.7) * radius * .68;
      ctx.strokeStyle = `rgba(204,229,240,${.12 + .3 * (1 - Math.abs(x) / radius)})`; ctx.lineWidth = i % 3 ? 1 : 1.5;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 12 + i % 17, y); ctx.stroke();
    }
    ctx.restore();
    if (this.style.snow) for (let i = 0; i < 70; i++) {
      const x = ((i * 79.7 + time * 19 + Math.sin(time + i) * 8) % (radius * 2)) - radius;
      const y = ((i * 47.3 + time * (13 + i % 11)) % (radius * 1.5)) - radius * .75;
      ctx.fillStyle = `rgba(224,238,244,${.25 + (i % 4) * .12})`; ctx.beginPath(); ctx.arc(x, y, .7 + (i % 3) * .45, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
    ctx.fillStyle = '#c9dbe0bb'; ctx.font = '10px sans-serif'; ctx.textAlign = 'center'; ctx.fillText(this.style.label, Math.max(150, Math.min(width - 150, centre.x)), Math.max(100, Math.min(height - 60, centre.y + radius * .8)));
  }
  destroy() { this.dead = true; cancelAnimationFrame(this.frame); this.removeRender?.(); this.canvas.remove(); }
}
