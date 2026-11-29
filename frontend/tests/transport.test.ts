import { test } from 'node:test';
import assert from 'node:assert/strict';
import { requestJson, ApiError } from '../src/api/transport.ts';

test('cold-start reads have a bounded three-minute window and omit credentials', async t => {
  let timeout = 0;
  t.mock.method(AbortSignal, 'timeout', (value: number) => { timeout = value; return new AbortController().signal; });
  t.mock.method(globalThis, 'fetch', async (url: string, init: RequestInit) => {
    assert.equal(url, 'https://api.example/api/v1/scenarios');
    assert.equal(init.method, 'GET');
    assert.equal(init.credentials, 'omit');
    return Response.json({ scenarios: [] });
  });
  assert.deepEqual(await requestJson('https://api.example', '/api/v1/scenarios', new AbortController().signal), { scenarios: [] });
  assert.equal(timeout, 180_000);
});

test('caller cancellation still aborts an outstanding request', async t => {
  const controller = new AbortController();
  t.mock.method(globalThis, 'fetch', (_url: string, init: RequestInit) => new Promise((_resolve, reject) => {
    init.signal!.addEventListener('abort', () => reject(init.signal!.reason), { once: true });
  }));
  const pending = requestJson('https://api.example', '/api/v1/scenarios', controller.signal);
  controller.abort();
  await assert.rejects(pending, { name: 'AbortError' });
});

test('timeout never retries a result-writing POST', async t => {
  const deadline = new AbortController();
  t.mock.method(AbortSignal, 'timeout', () => deadline.signal);
  const mocked = t.mock.method(globalThis, 'fetch', (_url: string, init: RequestInit) => {
    assert.equal(init.method, 'POST');
    assert.equal(init.body, '{"scenario_type":"baseline"}');
    return new Promise((_resolve, reject) => init.signal!.addEventListener('abort', () => reject(init.signal!.reason), { once: true }));
  });
  const pending = requestJson('https://api.example', '/api/v1/simulations', new AbortController().signal, { scenario_type: 'baseline' });
  deadline.abort(new DOMException('Timed out', 'TimeoutError'));
  await assert.rejects(pending, { name: 'TimeoutError' });
  assert.equal(mocked.mock.callCount(), 1);
});

test('HTTP errors retain their status and reject rather than substitute data', async t => {
  t.mock.method(globalThis, 'fetch', async () => new Response('', { status: 503 }));
  await assert.rejects(requestJson('https://api.example', '/api/v1/scenarios', new AbortController().signal), error => error instanceof ApiError && error.status === 503);
});
