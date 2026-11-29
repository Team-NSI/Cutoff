// Render Free cold starts include bundle restore and provenance validation.
export const API_TIMEOUT_MS = 180_000;

export class ApiError extends Error {
  status: number;
  constructor(status: number) { super(status === 409 ? 'These saved results need to be refreshed before this step can continue.' : status === 422 ? 'Please check your selections and exercise assumptions.' : status === 404 ? 'This selection has no available result. Choose another observation or study.' : 'The requested evidence is currently unavailable. Please try again later.'); this.status = status; }
}

export async function requestJson(base: string, path: string, signal: AbortSignal, body?: unknown): Promise<unknown> {
  const response = await fetch(`${base}${path}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(API_TIMEOUT_MS)]),
    method: body === undefined ? 'GET' : 'POST',
    headers: { Accept: 'application/json', ...(body === undefined ? {} : { 'Content-Type': 'application/json' }) },
    credentials: 'omit',
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  // Never retry writes automatically: a timeout does not mean the write failed.
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
