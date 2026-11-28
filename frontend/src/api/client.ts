import { parseAvailability, parseHealth } from './contracts';

const base = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '');

async function get(path: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(`${base}${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(8000)]),
    headers: { Accept: 'application/json' }, credentials: 'omit',
  });
  if (!response.ok) throw new Error(`API request failed (${response.status}).`);
  return response.json();
}

export const api = {
  health: async (signal: AbortSignal) => parseHealth(await get('/api/v1/health', signal)),
  datasets: async (signal: AbortSignal) => parseAvailability(await get('/api/v1/datasets/status', signal)),
};
