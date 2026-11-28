import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react';
import {
  Viewer, ImageryLayer, TileMapServiceImageryProvider, buildModuleUrl,
  Cartesian3, Math as CMath, Color, Ion, IonImageryProvider,
  UrlTemplateImageryProvider, createWorldTerrainAsync, EllipsoidTerrainProvider,
  ScreenSpaceEventType, ScreenSpaceEventHandler, Cartesian2, LabelStyle,
} from 'cesium';

export type Destination = 'opening' | 'earth' | 'europe' | 'finland' | 'pirkkala';
export interface GlobeHandle {
  flyTo: (place: Destination, instant?: boolean) => void;
  zoom: (direction: 1 | -1) => void;
  north: () => void;
}
interface Props {
  intro: boolean;
  imagery: boolean;
  terrain: boolean;
  onReady: () => void;
  onError: (error: string) => void;
  onImagery: (name: string) => void;
  onTerrain: (available: boolean) => void;
  onPick: () => void;
  onLocation: (text: string) => void;
}

const positions: Record<Destination, [number, number, number]> = {
  opening: [15, 52, 7800000],
  earth: [18, 24, 18500000], europe: [15, 49, 4200000],
  finland: [25, 63, 1500000], pirkkala: [23.645, 61.465, 13500],
};

/** Exactly one viewer owns WebGL, input handlers, imagery and camera animation. */
export default forwardRef<GlobeHandle, Props>(function Globe(props, ref) {
  const container = useRef<HTMLDivElement>(null);
  const viewer = useRef<Viewer | null>(null);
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
  }), []);

  useEffect(() => {
    let disposed = false;
    let frame = 0;
    let input: ScreenSpaceEventHandler | undefined;
    let removeCamera: (() => void) | undefined;
    let removeRenderError: (() => void) | undefined;
    let v: Viewer;
    const init = async () => {
      try {
        v = new Viewer(container.current!, {
          baseLayer: false, baseLayerPicker: false, geocoder: false,
          animation: false, timeline: false, homeButton: false,
          sceneModePicker: false, navigationHelpButton: false,
          fullscreenButton: false, infoBox: false, selectionIndicator: false,
          requestRenderMode: true, maximumRenderTimeChange: Infinity,
          contextOptions: { webgl: { alpha: false, antialias: false, powerPreference: 'low-power' } },
          useBrowserRecommendedResolution: true,
        });
        viewer.current = v;
        v.resolutionScale = Math.min(1, 1.5 / window.devicePixelRatio);
        v.scene.globe.maximumScreenSpaceError = 3;
        v.scene.globe.tileCacheSize = 80;
        v.scene.globe.baseColor = Color.fromCssColorString('#17282d');
        v.scene.backgroundColor = Color.fromCssColorString('#06090c');
        v.scene.fog.enabled = true;
        v.scene.globe.showGroundAtmosphere = true;
        v.scene.postProcessStages.fxaa.enabled = false;
        v.scene.screenSpaceCameraController.minimumZoomDistance = 200;
        v.scene.screenSpaceCameraController.maximumZoomDistance = 35000000;
        v.camera.setView({
          destination: Cartesian3.fromDegrees(...positions.opening),
          orientation: { heading: 0, pitch: -CMath.PI_OVER_TWO, roll: 0 },
        });
        // This pin identifies the documented study centre; it is not an observation.
        v.entities.add({
          id: 'study-centre', name: 'Pirkkala development area',
          position: Cartesian3.fromDegrees(23.645, 61.465),
          point: { pixelSize: 8, color: Color.fromCssColorString('#b5d7e4'),
            outlineColor: Color.fromCssColorString('#10171d'), outlineWidth: 3,
            disableDepthTestDistance: Infinity },
          label: { text: 'PIRKKALA', font: '12px sans-serif',
            fillColor: Color.fromCssColorString('#e9f1f3'),
            style: LabelStyle.FILL_AND_OUTLINE, outlineColor: Color.BLACK, outlineWidth: 3,
            pixelOffset: new Cartesian2(0, -22), disableDepthTestDistance: Infinity },
          show: false,
        });
        input = new ScreenSpaceEventHandler(v.scene.canvas);
        input.setInputAction((event: { position: Cartesian2 }) => {
          const picked = v.scene.pick(event.position);
          if (picked?.id?.id === 'study-centre') callbacks.current.onPick();
        }, ScreenSpaceEventType.LEFT_CLICK);
        removeCamera = v.camera.changed.addEventListener(() => {
          const h = v.camera.positionCartographic.height;
          const pin = v.entities.getById('study-centre');
          if (pin) pin.show = !rotating.current && h < 3500000;
          callbacks.current.onLocation(h > 5000000 ? 'Earth' : h > 2000000 ? 'Europe' : h > 150000 ? 'Finland' : 'Pirkkala');
        });
        removeRenderError = v.scene.renderError.addEventListener(() => {
          callbacks.current.onError('The 3D renderer stopped. Reload the page, or enable hardware acceleration in your browser.');
        });
        // Bundled imagery means a token or external tile outage never leaves an empty globe.
        const natural = await TileMapServiceImageryProvider.fromUrl(buildModuleUrl('Assets/Textures/NaturalEarthII'));
        if (disposed) return;
        v.imageryLayers.addImageryProvider(natural).show = callbacks.current.imagery;
        callbacks.current.onImagery('Natural Earth · bundled global imagery');
        callbacks.current.onReady();

        const token = import.meta.env.VITE_CESIUM_ION_TOKEN?.trim();
        let highResolution: ImageryLayer | undefined;
        const useFallback = () => {
          if (disposed || !highResolution) return;
          v.imageryLayers.remove(highResolution, true);
          highResolution = undefined;
          callbacks.current.onImagery('Natural Earth · external imagery unavailable');
          v.scene.requestRender();
        };
        try {
          const provider = token
            ? await (Ion.defaultAccessToken = token, IonImageryProvider.fromAssetId(2))
            : new UrlTemplateImageryProvider({
              url: 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
              maximumLevel: 17,
              credit: 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
            });
          if (disposed) return;
          highResolution = v.imageryLayers.addImageryProvider(provider);
          highResolution.show = callbacks.current.imagery;
          provider.errorEvent.addEventListener(useFallback);
          callbacks.current.onImagery(token ? 'Cesium ion · world imagery' : 'Esri · world imagery');
        } catch { callbacks.current.onImagery('Natural Earth · external imagery unavailable'); }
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
      input?.destroy(); removeCamera?.(); removeRenderError?.();
      if (viewer.current && !viewer.current.isDestroyed()) viewer.current.destroy();
      viewer.current = null;
    };
  }, []);

  useEffect(() => {
    const v = viewer.current;
    if (!v) return;
    for (let i = 0; i < v.imageryLayers.length; i++) v.imageryLayers.get(i).show = props.imagery;
    v.scene.requestRender();
  }, [props.imagery]);

  useEffect(() => {
    const v = viewer.current;
    if (!v) return;
    let cancelled = false;
    if (!props.terrain) {
      v.terrainProvider = new EllipsoidTerrainProvider();
      v.scene.requestRender();
    } else {
      void createWorldTerrainAsync().then(provider => {
        if (cancelled || v.isDestroyed()) return;
        v.terrainProvider = provider;
        callbacks.current.onTerrain(true);
        v.scene.requestRender();
      }).catch(() => { if (!cancelled) callbacks.current.onTerrain(false); });
    }
    return () => { cancelled = true; };
  }, [props.terrain]);

  return <div ref={container} className={`globe ${props.intro ? 'globe-intro' : ''}`} aria-label="Interactive 3D Earth. Drag to orbit, scroll to zoom, right-drag to tilt." />;
});
