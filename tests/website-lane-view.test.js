import assert from 'node:assert/strict';
import test from 'node:test';

import {
  halWebsiteStatusPending,
  normalizeHalWebsiteStatus,
  readHalWebsiteStatusConfig,
  halWebsiteStatusUnavailable,
  HAL_STATE,
} from '../src/hal-website-status.js';
import {websiteLane, websiteProvenance, websiteStatusBanner, websiteStatusCard} from '../src/website-lane.js';

const NOW = Date.parse('2026-09-28T15:00:00.000Z');
const ENDPOINT = 'https://hal.example.test/api/website-status';

function config(overrides = {}) {
  return readHalWebsiteStatusConfig({
    VITE_HAL_WEBSITE_STATUS_URL: ENDPOINT,
    VITE_HAL_WEBSITE_STATUS_STALE_MS: '600000',
    ...overrides,
  });
}

function fromHal(payload) {
  return normalizeHalWebsiteStatus(payload, { config: config(), clock: () => NOW });
}

test('unconfigured seam renders an unavailable lane that names HAL and the env seam', () => {
  const projection = halWebsiteStatusPending({ config: config({ VITE_HAL_WEBSITE_STATUS_URL: '' }), clock: () => NOW });
  const html = websiteLane(projection, config({ VITE_HAL_WEBSITE_STATUS_URL: '' }), {pending: false});

  assert.equal(projection.state, HAL_STATE.UNAVAILABLE);
  assert.match(html, /HAL signal unavailable/);
  assert.match(html, /VITE_HAL_WEBSITE_STATUS_URL/);
  assert.match(html, /Not configured/);
  assert.doesNotMatch(html, /Operational/);
  assert.doesNotMatch(html, /status-dot up/);
});

test('a failed HAL read renders a degraded truth rather than a healthy one', () => {
  const projection = halWebsiteStatusUnavailable('HAL answered with 503. ZGTX shows no health claim.', {
    config: config(),
    clock: () => NOW,
  });
  const html = websiteStatusBanner(projection);

  assert.match(html, /HAL signal unavailable/);
  assert.match(html, /503/);
  assert.doesNotMatch(html, /status-dot up/);
});

test('an unrecognised HAL label is never dressed up as healthy', () => {
  const projection = fromHal({target: 'zigguratx.ca', status: 'weird-word'});
  const html = websiteStatusBanner(projection);

  assert.equal(projection.state, HAL_STATE.UNKNOWN);
  assert.match(html, /Unrecognized HAL status/);
  assert.doesNotMatch(html, /status-dot up/);
});

test('a HAL operational report is labelled in text, not only by colour', () => {
  const projection = fromHal({
    target: 'zigguratx.ca',
    status: 'operational',
    observed_at: '2026-09-28T14:58:00.000Z',
    monitor: 'hal-edge-probe',
  });
  const html = websiteStatusBanner(projection);

  assert.match(html, /Operational/);
  assert.match(html, /status-dot up/);
  assert.match(html, /HAL last reported up for zigguratx\.ca/);
  assert.match(html, /ZGTX did not check this/);
});

test('a stale HAL report is not presented as current health', () => {
  const projection = fromHal({
    target: 'zigguratx.ca',
    status: 'operational',
    observed_at: '2026-09-28T06:00:00.000Z',
  });
  const html = websiteStatusBanner(projection);

  assert.equal(projection.stale, true);
  assert.match(html, /not current/);
  assert.match(html, /status-dot stale/);
  assert.doesNotMatch(html, /status-dot up/);
});

test('HAL authority and provenance are visible on the Website lane', () => {
  const projection = fromHal({
    target: 'zigguratx.ca',
    status: 'degraded',
    observed_at: '2026-09-28T14:59:00.000Z',
    monitor: 'hal-edge-probe',
    latency_ms: 210,
  });
  const html = websiteLane(projection, config(), {pending: false});

  assert.match(html, /Read-only HAL projection/);
  assert.match(html, /Health authority/);
  assert.match(html, /hal\.website\.status/);
  assert.match(html, /Forge Events topic/);
  assert.match(html, /hal-edge-probe/);
  assert.match(html, /210 ms/);
  assert.match(html, new RegExp(ENDPOINT.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')));
  assert.match(html, /Nothing — this projection is not persisted/);
});

test('the lane states the monitoring boundary instead of offering monitoring controls', () => {
  const html = websiteLane(halWebsiteStatusPending({config: config(), clock: () => NOW}), config(), {pending: false});

  assert.match(html, /ZGTX runs no probe, scheduler, or uptime polling/);
  assert.match(html, /keeps no website-health history/);
  assert.match(html, /HAL owns probes, schedulers, and website-health truth/);
  assert.equal(/data-hal-auto|snmp|agent-install|uptime-monitor/i.test(html), false);
});

test('the read control is an explicit single on-demand HAL read', () => {
  const html = websiteLane(halWebsiteStatusPending({config: config(), clock: () => NOW}), config(), {pending: false});

  assert.match(html, /data-hal-refresh/);
  assert.match(html, /Refresh from HAL/);
  assert.match(html, /ZGTX does not schedule or repeat it/);
});

test('the pending read is announced instead of silently showing a cached claim', () => {
  const html = websiteLane(halWebsiteStatusPending({config: config(), clock: () => NOW}), config(), {pending: true});

  assert.match(html, /Reading HAL/);
  assert.match(html, /One on-demand HAL read in flight/);
  assert.doesNotMatch(html, /Operational/);
});
test('provenance never invents an observation or a reporter', () => {
  const html = websiteProvenance(fromHal({target: 'zigguratx.ca', status: 'up'}), config());

  assert.match(html, /No HAL observation timestamp in the response/);
  assert.match(html, /Observation currency<\/dt><dd>Unknown/);
  assert.match(html, /HAL reported by<\/dt><dd>Not reported/);
});

test('the overview website card keeps HAL authority and pending truth visible', () => {
  const projection = halWebsiteStatusPending({config: config(), clock: () => NOW});
  const html = websiteStatusCard(projection, config(), {pending: false});

  assert.match(html, /Authority: HAL/);
  assert.match(html, /HAL signal unavailable/);
  assert.match(html, /last HAL observation Not available/);
  assert.match(html, /data-lane-jump="Website"/);
});
