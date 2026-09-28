import assert from 'node:assert/strict';
import test from 'node:test';

import {
  ENV_ENDPOINT,
  ENV_EVENT,
  HAL_AUTHORITY,
  HAL_STATE,
  HAL_STATUS_EVENT,
  HAL_STATUS_TARGET,
  halWebsiteStatusPending,
  normalizeHalWebsiteStatus,
  parseHalWebsiteStatusEvent,
  readHalWebsiteStatus,
  readHalWebsiteStatusConfig,
} from '../src/hal-website-status.js';

const ENDPOINT = 'https://hal.example.test/api/website-status';
const NOW = Date.parse('2026-09-28T15:00:00.000Z');

function config(overrides = {}) {
  return readHalWebsiteStatusConfig({
    [ENV_ENDPOINT]: ENDPOINT,
    [ENV_EVENT]: HAL_STATUS_EVENT,
    VITE_HAL_WEBSITE_STATUS_TIMEOUT_MS: '2000',
    VITE_HAL_WEBSITE_STATUS_STALE_MS: '600000',
    ...overrides,
  });
}

function okResponse(body) {
  return {
    ok: true,
    status: 200,
    json: async () => body,
  };
}

test('config identifies HAL as the source and is read from the environment', () => {
  const resolved = config();
  assert.equal(resolved.authority, HAL_AUTHORITY);
  assert.equal(resolved.source, HAL_AUTHORITY);
  assert.equal(resolved.target, HAL_STATUS_TARGET);
  assert.equal(resolved.event, HAL_STATUS_EVENT);
  assert.equal(resolved.endpoint, ENDPOINT);
  assert.equal(resolved.configured, true);
  assert.equal(resolved.valid, true);
});

test('config falls back to the declared event topic and bounded defaults', () => {
  const resolved = readHalWebsiteStatusConfig({ [ENV_ENDPOINT]: ENDPOINT });
  assert.equal(resolved.event, HAL_STATUS_EVENT);
  assert.equal(resolved.timeoutMs, 6000);
  assert.equal(resolved.staleAfterMs, 900000);
});

test('missing endpoint config is unavailable and names the seam variable', () => {
  const resolved = readHalWebsiteStatusConfig({});
  assert.equal(resolved.configured, false);
  assert.equal(resolved.valid, false);
});

test('no configured endpoint never yields a healthy claim', async () => {
  const projection = await readHalWebsiteStatus({ config: readHalWebsiteStatusConfig({}) });
  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.notEqual(projection.state, HAL_STATE.UP);
  assert.match(projection.reason, new RegExp(ENV_ENDPOINT));
  assert.equal(projection.authority, HAL_AUTHORITY);
});

test('pending projection makes no health claim before any read', () => {
  const projection = halWebsiteStatusPending({ config: config(), clock: () => NOW });
  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.equal(projection.receivedVia, 'none');
  assert.equal(projection.observedAt, null);
  assert.equal(projection.observedAtMs, null);
});

test('invalid endpoint url is unavailable rather than fabricated', async () => {
  const projection = await readHalWebsiteStatus({
    config: config({ [ENV_ENDPOINT]: 'not-a-url' }),
    fetchImpl: async () => {
      throw new Error('fetch must not be called');
    },
  });
  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(projection.reason, /http\(s\) URL/);
});

test('operational HAL report maps to up with HAL provenance retained', async () => {
  const projection = await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async () => okResponse({
      target: 'zigguratx.ca',
      status: 'operational',
      observed_at: '2026-09-28T14:58:00.000Z',
      monitor: 'hal-edge-probe',
      latency_ms: 184,
      detail: 'all checks passing',
    }),
  });

  assert.equal(projection.state, HAL_STATE.UP);
  assert.equal(projection.authority, HAL_AUTHORITY);
  assert.equal(projection.source, HAL_AUTHORITY);
  assert.equal(projection.reportedState, 'operational');
  assert.equal(projection.reportedBy, 'hal-edge-probe');
  assert.equal(projection.latencyMs, 184);
  assert.equal(projection.observedAtMs, Date.parse('2026-09-28T14:58:00.000Z'));
  assert.equal(projection.ageMs, 120000);
  assert.equal(projection.stale, false);
  assert.equal(projection.receivedVia, 'read');
  assert.equal(projection.endpoint, ENDPOINT);
  assert.equal(projection.stateLabel, 'Operational');
});

test('degraded and down HAL reports are never flattened into healthy', async () => {
  const degraded = normalizeHalWebsiteStatus(
    { target: 'zigguratx.ca', status: 'degraded' },
    { config: config(), clock: () => NOW },
  );
  const down = normalizeHalWebsiteStatus(
    { target: 'zigguratx.ca', status: 'major_outage' },
    { config: config(), clock: () => NOW },
  );

  assert.equal(degraded.state, HAL_STATE.DEGRADED);
  assert.equal(down.state, HAL_STATE.DOWN);
  assert.notEqual(degraded.state, HAL_STATE.UP);
  assert.notEqual(down.state, HAL_STATE.UP);
});

test('unrecognised HAL status label becomes unknown, never up', () => {
  const projection = normalizeHalWebsiteStatus(
    { target: 'zigguratx.ca', status: 'cosmic-rays' },
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.state, HAL_STATE.UNKNOWN);
  assert.equal(projection.reportedState, 'cosmic-rays');
  assert.match(projection.reason, /does not recognize/);
});

test('a HAL report for another host is not presented as zigguratx.ca status', () => {
  const projection = normalizeHalWebsiteStatus(
    [
      { target: 'example.com', status: 'operational', observed_at: '2026-09-28T14:59:00.000Z' },
      { target: 'zigguratx.ca', status: 'degraded', observed_at: '2026-09-28T14:59:30.000Z' },
    ],
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.state, HAL_STATE.DEGRADED);
  assert.equal(projection.observedAtMs, Date.parse('2026-09-28T14:59:30.000Z'));
});

test('a payload without the watched target reports no health claim', () => {
  const projection = normalizeHalWebsiteStatus(
    [{ target: 'example.com', status: 'operational' }],
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.state, HAL_STATE.UNKNOWN);
  assert.match(projection.reason, /zigguratx\.ca/);
});

test('nested HAL envelopes are unwrapped', () => {
  const projection = normalizeHalWebsiteStatus(
    { data: { checks: [{ target: 'zigguratx.ca', state: 'up', observedAt: '2026-09-28T14:57:00.000Z' }] } },
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.state, HAL_STATE.UP);
  assert.equal(projection.ageMs, 180000);
});

test('stale HAL observation is labelled stale instead of current health', () => {
  const projection = normalizeHalWebsiteStatus(
    { target: 'zigguratx.ca', status: 'operational', observed_at: '2026-09-28T09:00:00.000Z' },
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.stale, true);
  assert.match(projection.stateLabel, /not current/);
});

test('a HAL response without a timestamp is shown without an age claim', () => {
  const projection = normalizeHalWebsiteStatus(
    { target: 'zigguratx.ca', status: 'operational' },
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.state, HAL_STATE.UP);
  assert.equal(projection.observedAt, null);
  assert.equal(projection.ageMs, null);
  assert.equal(projection.stale, false);
});

test('non-2xx HAL response is unavailable with the HAL status code', async () => {
  const projection = await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async () => ({ ok: false, status: 503, json: async () => ({}) }),
  });

  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(projection.reason, /503/);
});

test('unreadable HAL body is unavailable, not a crash and not healthy', async () => {
  const projection = await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async () => ({
      ok: true,
      status: 200,
      json: async () => {
        throw new SyntaxError('Unexpected token <');
      },
    }),
  });

  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(projection.reason, /JSON/);
});

test('network failure is unavailable with the underlying reason', async () => {
  const projection = await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async () => {
      throw new TypeError('fetch failed');
    },
  });

  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(projection.reason, /fetch failed/);
});

test('an aborted HAL read reports a timeout instead of a status', async () => {
  const projection = await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async () => {
      const error = new Error('aborted');
      error.name = 'AbortError';
      throw error;
    },
  });

  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(projection.reason, /within 2000 ms/);
});

test('a runtime without fetch reports unavailable rather than guessing', async () => {
  const projection = await readHalWebsiteStatus({ config: config(), clock: () => NOW, fetchImpl: null });
  assert.notEqual(projection.state, HAL_STATE.UP);
});

test('forge events push uses the same normalization and records its provenance', () => {
  const projection = parseHalWebsiteStatusEvent(
    JSON.stringify({ status: 'degraded', target: 'zigguratx.ca', observed_at: '2026-09-28T14:59:00.000Z' }),
    { config: config(), clock: () => NOW },
  );

  assert.equal(projection.state, HAL_STATE.DEGRADED);
  assert.equal(projection.receivedVia, 'forge-event');
  assert.equal(projection.authority, HAL_AUTHORITY);
});

test('unreadable forge event payload makes no health claim', () => {
  const projection = parseHalWebsiteStatusEvent('not json', { config: config(), clock: () => NOW });
  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(projection.reason, /JSON/);
});

test('no payload shape can be promoted to healthy without a recognised HAL label', () => {
  const payloads = [
    null,
    undefined,
    0,
    '',
    'operational',
    {},
    [],
    [{ }],
    { status: null },
    { status: '' },
    { status: '   ' },
    { status: true },
    { status: 200 },
    { checks: [{ target: 'zigguratx.ca' }] },
  ];

  for (const payload of payloads) {
    const projection = normalizeHalWebsiteStatus(payload, { config: config(), clock: () => NOW });
    assert.notEqual(projection.state, HAL_STATE.UP, `unexpected healthy claim for ${JSON.stringify(payload)}`);
    assert.equal(projection.authority, HAL_AUTHORITY);
  }
});

test('reads are one-shot: a single call performs a single HAL request', async () => {
  let calls = 0;
  await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async () => {
      calls += 1;
      return okResponse({ target: 'zigguratx.ca', status: 'operational' });
    },
  });

  assert.equal(calls, 1);
});

test('the HAL read sends no credentials', async () => {
  let request = null;
  await readHalWebsiteStatus({
    config: config(),
    clock: () => NOW,
    fetchImpl: async (url, init) => {
      request = { url, init };
      return okResponse({ target: 'zigguratx.ca', status: 'operational' });
    },
  });

  assert.equal(request.url, ENDPOINT);
  assert.equal(request.init.credentials, 'omit');
  const headerNames = Object.keys(request.init.headers || {}).map(name => name.toLowerCase());
  assert.deepEqual(headerNames, ['accept']);
});
