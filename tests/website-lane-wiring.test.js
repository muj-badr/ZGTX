import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';

import {websiteLane, websiteStatusCard} from '../src/website-lane.js';

const main = await readFile(new URL('../src/main.js', import.meta.url), 'utf8');
const config = {configured: false, endpoint: '', event: 'hal.website.status', staleAfterMs: 900000, target: 'zigguratx.ca'};
const projection = {
  state: 'unavailable',
  stateLabel: 'HAL signal unavailable',
  target: 'zigguratx.ca',
  event: 'hal.website.status',
  reason: 'No HAL status endpoint is configured.',
  reportedState: null,
  reportedBy: null,
  observedAt: null,
  ageMs: null,
  stale: false,
  latencyMs: null,
  receivedVia: 'none',
  readAt: '2026-09-28T15:00:00.000Z',
};

test('the shell binds every control hook the Website lane renders', () => {
  const hooks = new Set(['data-hal-refresh', 'data-lane-jump']);
  const rendered = `${websiteLane(projection, config, {pending: false})}${websiteStatusCard(projection, config, {})}`;

  for (const hook of hooks) {
    assert.ok(rendered.includes(hook), `the lane should render ${hook}`);
    assert.ok(main.includes(hook), `main.js should bind ${hook}`);
  }
});

test('the shell reads HAL through the seam only', () => {
  assert.match(main, /readHalWebsiteStatus\(\{/);
  assert.match(main, /readHalWebsiteStatusConfig\(/);
  assert.equal(/\bfetch\(/.test(main), false, 'main.js must not call fetch directly; the seam owns the HAL read');
  assert.equal(/zigguratx\.ca/.test(main), false, 'main.js must not hardcode the watched domain');
  assert.equal(/import\.meta\.env/.test(main), false, 'runtime env access belongs to src/env.js');
});

test('a HAL Forge Events push is normalised through the same seam', () => {
  assert.match(main, /parseHalWebsiteStatusEvent\(/);
  assert.match(main, /ForgeEvents/);
  assert.match(main, /halConfig\.event/);
});

test('the HAL projection is never written into ZGTX state', () => {
  const store = main.match(/saveState\([^\n]*\)/g) || [];
  assert.ok(store.length > 0, 'expected ZGTX-owned records to be saved');
  for (const call of store) {
    assert.equal(/hal/i.test(call), false, `HAL status must not be persisted: ${call}`);
  }
});
