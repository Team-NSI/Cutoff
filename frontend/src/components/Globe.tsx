import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react';
import {
  Viewer, TileMapServiceImageryProvider, buildModuleUrl,
  Cartesian3, Math as CMath, Color, createWorldTerrainAsync, EllipsoidTerrainProvider, ArcGISTiledElevationTerrainProvider, HeightReference, VerticalOrigin,
  ScreenSpaceEventType, ScreenSpaceEventHandler, Cartesian2, LabelStyle, JulianDate, CreditDisplay, Credit, Rectangle,
} from 'cesium';
import { useState } from 'react';
import { BasemapManager } from '../geospatial/BasemapManager';
import { renderResolutionScale } from '../geospatial/renderResolution';
import { activeIonToken, PUBLIC_TERRAIN_URL } from '../geospatial/mapProviders';
import { WeatherRasterManager, type WeatherRaster, type WeatherRasterStatus } from '../geospatial/WeatherRasterManager';
import { AtmosphereIllustration, atmosphereStyle, type ExerciseAtmosphere } from '../geospatial/AtmosphereIllustration';
import { OverlayManager, type OverlayControls, type OverlayData, type OverlaySelection, type OverlayFocus } from '../geospatial/OverlayManager';
import type { VisualMode, OverlayId } from '../geospatial/visualModes';
import type { Municipality, Scenario } from '../api/analysis';

export type Destination = 'opening' | 'earth' | 'europe' | 'finland';
export interface GlobeHandle {
  flyTo: (place: Destination, instant?: boolean) => void;
  zoom: (direction: 1 | -1) => void;
  north: () => void;
  flyToArea: (bounds: [number, number, number, number]) => void;
  flyToStudy: (area: Scenario['study_area']) => void;
}
interface Props {
  intro: boolean;
  imagery: boolean;
  terrain: boolean;
  mode: VisualMode;
  overlays: OverlayControls;
  overlayData: OverlayData;
  overlayFocus?: OverlayFocus | null;
  studyArea: Scenario['study_area'] | null;
  municipality: Municipality | null;
  visualTest?: boolean;
  weatherRaster?: WeatherRaster | null;
  onWeatherRaster?: (status: WeatherRasterStatus) => void;
  exerciseAtmosphere?: ExerciseAtmosphere | null;
  regionLabel: string | null;
  onReady: () => void;
  onError: (error: string) => void;
  onImagery: (name: string) => void;
  onTerrain: (available: boolean) => void;
  onPick: () => void;
  onLocation: (text: string) => void;
  onOverlayPick: (selection: OverlaySelection) => void;
  onOverlayError: (kind: OverlayId) => void;
}

const positions: Record<Destination, [number, number, number]> = {
  opening: [15, 52, 7800000],
  earth: [18, 24, 18500000], europe: [15, 49, 4200000],
  finland: [25, 64, 2300000],
};

/** Exactly one viewer owns WebGL, input handlers, imagery and camera animation. */
export default forwardRef<GlobeHandle, Props>(function Globe(props, ref) {
  const container = useRef<HTMLDivElement>(null);
  const viewer = useRef<Viewer | null>(null);
  const basemap = useRef<BasemapManager | null>(null);
  const overlayManager = useRef<OverlayManager | null>(null);
  const weatherRasterManager = useRef<WeatherRasterManager | null>(null);
  const [initialized, setInitialized] = useState(false);
  const callbacks = useRef(props);
  callbacks.current = props;
  const rotating = useRef(props.intro);
  rotating.current = props.intro;

  useImperativeHandle(ref, () => ({
    flyTo(place, instant = false) {
      const v = viewer.current;
      if (!v || v.isDestroyed()) return;
      v.camera.cancelFlight();
      const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      v.camera.flyTo({
        destination: Cartesian3.fromDegrees(...positions[place]),
        orientation: { heading: 0, pitch: -CMath.PI_OVER_TWO, roll: 0 },
        duration: instant || reduced ? 0 : place === 'europe' ? 2.8 : 3.4,
        complete: () => { v.scene.requestRender(); },
      });
    },
    zoom(direction) {
      const v = viewer.current;
      if (!v) return;
      v.camera.cancelFlight();
      const amount = v.camera.positionCartographic.height * .35;
      if (direction === 1) v.camera.zoomIn(amount); else v.camera.zoomOut(amount);
      v.scene.requestRender();
    },
    north() {
      const v = viewer.current;
      if (!v) return;
      v.camera.setView({ orientation: { heading: 0, pitch: v.camera.pitch, roll: 0 } });
      v.scene.requestRender();
    },
    flyToArea(bounds) {
      const v = viewer.current;
      if (!v || v.isDestroyed()) return;
      v.camera.cancelFlight();
      v.camera.flyTo({ destination: Rectangle.fromDegrees(...bounds), duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 2.4 });
    },
    flyToStudy(area) {
      const v = viewer.current;
      if (!v || v.isDestroyed()) return;
      v.camera.cancelFlight();
      v.camera.flyTo({ destination: Cartesian3.fromDegrees(area.centre_longitude, area.centre_latitude, Math.max(5000, area.radius_metres * 13.5)), orientation: { heading: 0, pitch: -CMath.PI_OVER_TWO, roll: 0 }, duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 2.4 });
    },
  }), []);

  useEffect(() => {
    let disposed = false;
    let frame = 0;
    let input: ScreenSpaceEventHandler | undefined;
    let removeCamera: (() => void) | undefined;
    let removeRenderError: (() => void) | undefined;
    let resolutionObserver: ResizeObserver | undefined;
    let v: Viewer;
    const init = async () => {
      try {
        // Open-source-only mode makes no ion requests. Keep provider credits and an engine text credit.
        if (!activeIonToken()) CreditDisplay.cesiumCredit = new Credit('<a href="https://cesium.com/platform/cesiumjs/" target="_blank" rel="noreferrer">CesiumJS</a>', true);
        v = new Viewer(container.current!, {
          baseLayer: false, baseLayerPicker: false, geocoder: false,
          animation: false, timeline: false, homeButton: false,
          sceneModePicker: false, navigationHelpButton: false,
          fullscreenButton: false, infoBox: false, selectionIndicator: false,
          requestRenderMode: true, maximumRenderTimeChange: Infinity,
          contextOptions: { webgl: { alpha: false, antialias: false, powerPreference: 'low-power' } },
          useBrowserRecommendedResolution: false,
        });
        viewer.current = v;
        v.creditDisplay.addStaticCredit(new Credit('Municipality names and geographic bounds: Statistics Finland (2026), <a href="https://stat.fi/en/about-us/get-to-know-statistics-finland/legislation/terms-of-use" target="_blank" rel="noreferrer">CC BY 4.0</a>. Navigation extents only, not analytical coverage.', false));
        const sourcesLink = v.creditDisplay.container.querySelector<HTMLElement>('.cesium-credit-expand-link');
        if (sourcesLink) {
          sourcesLink.textContent = 'Sources';
          sourcesLink.setAttribute('aria-label', 'Map sources and attribution');
          sourcesLink.title = 'Map sources and licences';
        }
        const updateResolution = () => {
          if (v.isDestroyed()) return;
          v.resolutionScale = renderResolutionScale(v.container.clientWidth, v.container.clientHeight, window.devicePixelRatio);
          v.scene.requestRender();
        };
        updateResolution();
        resolutionObserver = new ResizeObserver(updateResolution);
        resolutionObserver.observe(v.container);
        v.scene.globe.maximumScreenSpaceError = 2.5;
        v.scene.globe.tileCacheSize = 80;
        v.scene.globe.baseColor = Color.fromCssColorString('#17282d');
        v.scene.backgroundColor = Color.fromCssColorString('#06090c');
        v.scene.fog.enabled = true;
        v.scene.globe.showGroundAtmosphere = true;
        v.scene.postProcessStages.fxaa.enabled = false;
        if (v.scene.skyAtmosphere) {
          v.scene.skyAtmosphere.perFragmentAtmosphere = navigator.hardwareConcurrency >= 8;
          v.scene.skyAtmosphere.atmosphereLightIntensity = 40;
        }
        v.scene.globe.dynamicAtmosphereLighting = true;
        v.scene.globe.dynamicAtmosphereLightingFromSun = true;
        v.scene.globe.vertexShadowDarkness = 0.22;
        v.scene.screenSpaceCameraController.minimumZoomDistance = 200;
        v.scene.screenSpaceCameraController.maximumZoomDistance = 35000000;
        v.camera.setView({
          destination: Cartesian3.fromDegrees(...positions.opening),
          orientation: { heading: 0, pitch: -CMath.PI_OVER_TWO, roll: 0 },
        });
        input = new ScreenSpaceEventHandler(v.scene.canvas);
        input.setInputAction((event: { position: Cartesian2 }) => {
          const picked = v.scene.pick(event.position);
          if (['study-centre', 'municipality-centre'].includes(picked?.id?.id)) callbacks.current.onPick();
          else if (picked?.id?.properties) {
            const properties = picked.id.properties.getValue(JulianDate.now());
            if (['forest', 'roads', 'weather', 'exposure', 'power'].includes(properties.overlay_kind)) callbacks.current.onOverlayPick({ kind: properties.overlay_kind, title: picked.id.name, properties });
          }
        }, ScreenSpaceEventType.LEFT_CLICK);
        removeCamera = v.camera.changed.addEventListener(() => {
          const h = v.camera.positionCartographic.height;
          for (const id of ['study-centre', 'municipality-centre']) {
            const pin = v.entities.getById(id);
            if (pin) pin.show = !rotating.current && h < 3500000;
          }
          callbacks.current.onLocation(h > 5000000 ? 'Earth' : h > 3000000 ? 'Europe' : h > 300000 ? 'Finland' : callbacks.current.regionLabel ?? 'Local view');
        });
        removeRenderError = v.scene.renderError.addEventListener(() => {
          callbacks.current.onError('The 3D renderer stopped. Reload the page, or enable hardware acceleration in your browser.');
        });
        // Bundled imagery means a token or external tile outage never leaves an empty globe.
        const natural = await TileMapServiceImageryProvider.fromUrl(buildModuleUrl('Assets/Textures/NaturalEarthII'));
        if (disposed) return;
        const fallback = v.imageryLayers.addImageryProvider(natural);
        basemap.current = new BasemapManager(v, fallback, message => callbacks.current.onImagery(message));
        weatherRasterManager.current = new WeatherRasterManager(v, status => callbacks.current.onWeatherRaster?.(status));
        basemap.current.setMode(callbacks.current.mode, callbacks.current.imagery);
        setInitialized(true);
        callbacks.current.onReady();
        void basemap.current.loadSatellite(activeIonToken());
        let last = performance.now();
        const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const tick = (now: number) => {
          if (disposed) return;
          if (rotating.current && !reduced && !document.hidden && now - last > 33) {
            v.camera.rotate(Cartesian3.UNIT_Z, Math.min(now - last, 100) * .000009);
            v.scene.requestRender();
          }
          last = now - last > 33 ? now : last;
          frame = requestAnimationFrame(tick);
        };
        frame = requestAnimationFrame(tick);
      } catch {
        if (!disposed) callbacks.current.onError('Unable to start the 3D Earth. Use a WebGL2-capable browser with hardware acceleration enabled.');
      }
    };
    void init();
    return () => {
      disposed = true;
      cancelAnimationFrame(frame);
      input?.destroy(); removeCamera?.(); removeRenderError?.(); resolutionObserver?.disconnect();
      basemap.current?.destroy(); basemap.current = null;
      overlayManager.current?.destroy(); overlayManager.current = null;
      weatherRasterManager.current?.destroy(); weatherRasterManager.current = null;
      if (viewer.current && !viewer.current.isDestroyed()) viewer.current.destroy();
      viewer.current = null;
    };
  }, []);

  useEffect(() => {
    basemap.current?.setMode(props.mode, props.imagery);
  }, [props.imagery, props.mode, initialized]);

  useEffect(() => {
    void weatherRasterManager.current?.update(props.mode === 'weather' && props.imagery ? props.weatherRaster ?? null : null);
  }, [props.weatherRaster, props.mode, props.imagery, initialized]);

  useEffect(() => {
    const v = viewer.current;
    if (!v || !initialized) return;
    v.entities.removeById('study-centre');
    const area = props.studyArea;
    if (area) v.entities.add({
      id: 'study-centre', name: `${area.development_area} · configured study centre`,
      position: Cartesian3.fromDegrees(area.centre_longitude, area.centre_latitude),
      billboard: { image: '/markers/municipality-pin.svg', width: 30, height: 39, verticalOrigin: VerticalOrigin.BOTTOM, heightReference: HeightReference.CLAMP_TO_GROUND },
      label: { text: area.development_area.toUpperCase(), font: '12px sans-serif', fillColor: Color.fromCssColorString('#e9f1f3'), style: LabelStyle.FILL_AND_OUTLINE, outlineColor: Color.BLACK, outlineWidth: 3, pixelOffset: new Cartesian2(0, -48), disableDepthTestDistance: Infinity },
      show: !props.intro && v.camera.positionCartographic.height < 3500000,
    });
    v.scene.requestRender();
    return () => { if (!v.isDestroyed()) { v.entities.removeById('study-centre'); v.scene.requestRender(); } };
  }, [props.studyArea, initialized, props.intro]);

  useEffect(() => {
    const v = viewer.current;
    if (!v || !initialized) return;
    v.entities.removeById('municipality-centre');
    const m = props.municipality;
    if (m) {
      const [w, s, e, n] = m.bounds;
      v.entities.add({
        id: 'municipality-centre', name: `${m.name} · municipality navigation marker`,
        position: Cartesian3.fromDegrees((w + e) / 2, (s + n) / 2),
        billboard: { image: '/markers/municipality-pin.svg', width: 34, height: 44, verticalOrigin: VerticalOrigin.BOTTOM, heightReference: HeightReference.CLAMP_TO_GROUND },
        label: { text: `${m.name.toUpperCase()} · MUNICIPALITY`, font: '12px sans-serif', fillColor: Color.fromCssColorString('#e9f1f3'), style: LabelStyle.FILL_AND_OUTLINE, outlineColor: Color.BLACK, outlineWidth: 3, pixelOffset: new Cartesian2(0, -54), disableDepthTestDistance: Infinity },
        show: !props.intro && v.camera.positionCartographic.height < 3500000,
      });
    }
    v.scene.requestRender();
    return () => { if (!v.isDestroyed()) { v.entities.removeById('municipality-centre'); v.scene.requestRender(); } };
  }, [props.municipality, props.intro, initialized]);

  useEffect(() => {
    const v = viewer.current;
    if (!v || !initialized || !props.overlayData || !props.overlays) return;
    const manager = new OverlayManager(v, callbacks.current.overlays, kind => callbacks.current.onOverlayError(kind), import.meta.env.DEV && callbacks.current.visualTest === true);
    overlayManager.current = manager;
    manager.setFocus(callbacks.current.overlayFocus ?? null);
    void manager.load('power', props.overlayData.power ?? null);
    void manager.load('forest', props.overlayData.forest);
    void manager.load('roads', props.overlayData.roads);
    void manager.load('weather', props.overlayData.weather);
    void manager.load('exposure', props.overlayData.exposure);
    return () => { manager.destroy(); if (overlayManager.current === manager) overlayManager.current = null; };
  }, [props.overlayData, initialized]);

  useEffect(() => { overlayManager.current?.update(props.overlays); }, [props.overlays]);
  useEffect(() => { overlayManager.current?.setFocus(props.overlayFocus ?? null); }, [props.overlayFocus]);

  useEffect(() => {
    const v = viewer.current;
    if (!v || !initialized || props.intro) return;
    const style = atmosphereStyle(props.overlays.weather.visible ? props.overlayData.weather : null, props.exerciseAtmosphere ?? null, import.meta.env.DEV && props.visualTest === true);
    if (!style) return;
    const illustration = new AtmosphereIllustration(v, style);
    return () => illustration.destroy();
  }, [initialized, props.intro, props.overlayData.weather, props.overlays.weather.visible, props.exerciseAtmosphere, props.visualTest]);

  useEffect(() => {
    const v = viewer.current;
    if (!v) return;
    let cancelled = false;
    if (!props.terrain) {
      v.terrainProvider = new EllipsoidTerrainProvider();
      v.scene.requestRender();
    } else {
      const providerRequest = activeIonToken() ? createWorldTerrainAsync() : ArcGISTiledElevationTerrainProvider.fromUrl(PUBLIC_TERRAIN_URL);
      void providerRequest.then(provider => {
        if (cancelled || v.isDestroyed()) return;
        v.terrainProvider = provider;
        callbacks.current.onTerrain(true);
        v.scene.requestRender();
      }).catch(() => { if (!cancelled) callbacks.current.onTerrain(false); });
    }
    return () => { cancelled = true; };
  }, [props.terrain, initialized]);

  return <div ref={container} className={`globe ${props.intro ? 'globe-intro' : ''}`} aria-label="Interactive 3D Earth. Drag to orbit, scroll to zoom, right-drag to tilt." />;
});
