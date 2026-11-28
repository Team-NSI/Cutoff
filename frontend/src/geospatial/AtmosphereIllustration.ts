import { Cartesian3, EllipsoidalOccluder, SceneTransforms, type Viewer } from 'cesium';
import type { OverlayData } from './OverlayManager.ts';

export interface ExerciseAtmosphere { bounds: [number, number, number, number]; paused: boolean }
export interface AtmosphereStyle { centre: [number, number]; bounds?: [number, number, number, number]; directionTo: number; speed: number; snow: boolean; paused: boolean; label: string }
export function cameraInsideAtmosphere(bounds: AtmosphereStyle['bounds'], longitude: number, latitude: number) {
  return !!bounds && longitude >= bounds[0] && longitude <= bounds[2] && latitude >= bounds[1] && latitude <= bounds[3];
}
export function visibleAtmosphereArea(points: { x: number; y: number }[], width: number, height: number) {
  const valid = points.filter(point => Number.isFinite(point.x) && Number.isFinite(point.y));
  if (!valid.length) return null;
  const left = Math.max(0, Math.min(...valid.map(point => point.x)) - 50), right = Math.min(width, Math.max(...valid.map(point => point.x)) + 50);
  const top = Math.max(0, Math.min(...valid.map(point => point.y)) - 50), bottom = Math.min(height, Math.max(...valid.map(point => point.y)) + 50);
  return right <= left || bottom <= top ? null : { left, top, width: right - left, height: bottom - top };
}
export function atmosphereStyle(station: OverlayData['weather'], exercise: ExerciseAtmosphere | null, allowExercise: boolean): AtmosphereStyle | null {
  if (exercise && allowExercise) {
    const [w, s, e, n] = exercise.bounds;
    if (![w, s, e, n].every(Number.isFinite) || w > e || s > n || w < -180 || e > 180 || s < -90 || n > 90) return null;
    // Decorative exercise parameters; these are not observations or model predictions.
    return { centre: [(w + e) / 2, (s + n) / 2], bounds: exercise.bounds, directionTo: 110, speed: 8, snow: true, paused: exercise.paused, label: 'Simulated snow and gusts · exercise atmosphere' };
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
    if (v.camera.positionCartographic.height > 500000) return;
    const camera = v.camera.positionCartographic;
    const inside = cameraInsideAtmosphere(this.style.bounds, camera.longitude * 180 / Math.PI, camera.latitude * 180 / Math.PI);
    if (!inside && !new EllipsoidalOccluder(v.scene.globe.ellipsoid, v.camera.positionWC).isPointVisible(this.anchor)) return;
    const centre = SceneTransforms.worldToWindowCoordinates(v.scene, this.anchor), direction = SceneTransforms.worldToWindowCoordinates(v.scene, this.directionPoint);
    if ((!centre || !direction) && !inside) return;
    const radius = Math.min(240, Math.max(120, width * .28));
    const projected = this.style.bounds && !inside ? (() => {
      const [w, s, e, n] = this.style.bounds!;
      return [[w, s], [w, n], [e, s], [e, n]].map(([lon, lat]) => SceneTransforms.worldToWindowCoordinates(v.scene, Cartesian3.fromDegrees(lon, lat))).filter((point): point is NonNullable<typeof point> => !!point);
    })() : centre ? [{ x: centre.x - radius, y: centre.y - radius }, { x: centre.x + radius, y: centre.y + radius }] : [];
    const area = inside ? { left: 0, top: 0, width, height } : visibleAtmosphereArea(projected, width, height);
    if (!area) return;
    const originX = area.left + area.width / 2, originY = area.top + area.height / 2;
    const span = Math.hypot(area.width, area.height);
    const angle = centre && direction ? Math.atan2(direction.y - centre.y, direction.x - centre.x) : this.style.directionTo * Math.PI / 180 - Math.PI / 2 - v.camera.heading;
    ctx.save(); ctx.beginPath(); ctx.rect(area.left, area.top, area.width, area.height); ctx.clip(); ctx.translate(originX, originY);
    ctx.globalAlpha = Math.min(1, (500000 - v.camera.positionCartographic.height) / 150000);
    if (this.style.snow) {
      const haze = ctx.createRadialGradient(0, 0, 20, 0, 0, span / 2);
      haze.addColorStop(0, '#bdd4e11b'); haze.addColorStop(1, '#bdd4e100'); ctx.fillStyle = haze; ctx.fillRect(-span, -span, span * 2, span * 2);
    }
    ctx.save(); ctx.rotate(angle);
    const drift = time * Math.min(38, this.style.speed * 2 + 6);
    for (let i = 0; i < 42; i++) {
      const x = ((i * 89.3 + drift * 2) % span) - span / 2, y = Math.sin(i * 13.7) * span / 2;
      ctx.strokeStyle = `rgba(204,229,240,${.16 + .25 * (1 - Math.abs(x) / span)})`; ctx.lineWidth = i % 3 ? .8 : 1.4;
      const bend = Math.sin(time * .7 + i) * 6;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + 25, y + bend, x + 45 + i % 32, y); ctx.stroke();
    }
    ctx.restore();
    if (this.style.snow) for (let i = 0; i < 160; i++) {
      const x = ((i * 79.7 + time * (19 + i % 8) + Math.sin(time + i) * 8) % area.width) - area.width / 2;
      const y = ((i * 47.3 + time * (18 + i % 19)) % area.height) - area.height / 2;
      ctx.fillStyle = `rgba(224,238,244,${.25 + (i % 4) * .15})`; ctx.beginPath(); ctx.arc(x, y, .6 + (i % 4) * .4, 0, Math.PI * 2); ctx.fill();
    }
    ctx.restore();
    ctx.fillStyle = '#c9dbe0dd'; ctx.font = '10px sans-serif'; ctx.textAlign = 'center'; ctx.fillText(this.style.label, width / 2, height - 70);
  }
  destroy() { this.dead = true; cancelAnimationFrame(this.frame); this.removeRender?.(); this.canvas.remove(); }
}
