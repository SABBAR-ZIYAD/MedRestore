import test from 'node:test';
import assert from 'node:assert/strict';
import {api, ApiError, clearToken, setToken} from '../js/api.js';

test('API requests stay on the same origin and send the in-memory bearer token', async () => {
  const original = globalThis.fetch;
  let seen;
  globalThis.fetch = async (path, options) => {
    seen = {path, options};
    return new Response(JSON.stringify({items: []}), {
      status: 200, headers: {'Content-Type': 'application/json'}
    });
  };
  try {
    setToken('synthetic-access-token');
    assert.deepEqual(await api('/models'), {items: []});
    assert.equal(seen.path, '/api/models');
    assert.equal(seen.options.credentials, 'same-origin');
    assert.equal(seen.options.cache, 'no-store');
    assert.equal(seen.options.headers.Authorization, 'Bearer synthetic-access-token');
  } finally { clearToken(); globalThis.fetch = original; }
});

test('API errors preserve status and server problem details', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => new Response(JSON.stringify({detail: 'Model unavailable', code: 'MODEL_UNAVAILABLE'}), {
    status: 409, headers: {'Content-Type': 'application/problem+json'}
  });
  try {
    await assert.rejects(api('/restorations'), error => {
      assert.ok(error instanceof ApiError);
      assert.equal(error.status, 409);
      assert.equal(error.code, 'MODEL_UNAVAILABLE');
      assert.equal(error.message, 'Model unavailable');
      return true;
    });
  } finally { globalThis.fetch = original; }
});

test('network failures are reported without exposing request details', async () => {
  const original = globalThis.fetch;
  globalThis.fetch = async () => { throw new Error('private network detail'); };
  try {
    await assert.rejects(api('/assets'), error => {
      assert.ok(error instanceof ApiError);
      assert.equal(error.status, 0);
      assert.equal(error.message, 'Network connection failed. Please try again.');
      return true;
    });
  } finally { globalThis.fetch = original; }
});
