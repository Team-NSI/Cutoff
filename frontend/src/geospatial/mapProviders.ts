/** Ion is opt-in: ordinary builds use independent providers and no ion notices. */
export function configuredIonToken(env: Record<string, unknown>): string | undefined {
  return env.VITE_USE_CESIUM_ION === 'true' && typeof env.VITE_CESIUM_ION_TOKEN === 'string' ? env.VITE_CESIUM_ION_TOKEN.trim() || undefined : undefined;
}
/** Reference individual public settings so an inactive token is eliminated from builds. */
export function activeIonToken(): string | undefined {
  if (import.meta.env.VITE_USE_CESIUM_ION !== 'true') return undefined;
  return configuredIonToken({ VITE_USE_CESIUM_ION: 'true', VITE_CESIUM_ION_TOKEN: import.meta.env.VITE_CESIUM_ION_TOKEN });
}
export const PUBLIC_TERRAIN_URL = 'https://elevation3d.arcgis.com/arcgis/rest/services/WorldElevation3D/Terrain3D/ImageServer';
