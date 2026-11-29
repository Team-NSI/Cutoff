import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { viteStaticCopy } from 'vite-plugin-static-copy';

export default defineConfig(({ command, mode }) => {
  // A deployed static build must never silently point visitors at their own localhost.
  if (command === 'build' && process.env.VERCEL === '1') {
    const env = loadEnv(mode, process.cwd(), 'VITE_');
    const value = process.env.VITE_API_BASE_URL ?? env.VITE_API_BASE_URL;
    let url: URL;
    try { url = new URL(value ?? ''); }
    catch { throw new Error('Set VITE_API_BASE_URL to your Render HTTPS origin before deploying.'); }
    if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash ||
        !['', '/', '/api/v1', '/api/v1/'].includes(url.pathname) ||
        ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
      throw new Error('VITE_API_BASE_URL must be a public HTTPS API origin (optionally /api/v1).');
    }
  }
  return {
  plugins: [
    react(),
    tailwindcss(),
    viteStaticCopy({
      targets: ['Workers', 'ThirdParty', 'Assets', 'Widgets'].map((dir) => ({
        src: `node_modules/cesium/Build/Cesium/${dir}`,
        dest: 'cesium',
      })),
    }),
  ],
  define: { CESIUM_BASE_URL: JSON.stringify('/cesium/') },
  };
});
