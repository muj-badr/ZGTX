import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';

import {websiteLane, websiteStatusCard} from '../src/website-lane.js';

const main = await readFile(new URL('../src/main.js', import.meta.url), 'utf8');
const config = {configured: false, endpoint: '', event: 'hal.website.status', staleAfterMs: 900000, target: 'zigguratx.ca'};
const projection = {state: 'unavailable', stateLabel: 'HAL signal unavailable', target: 'zigguratx.ca', event: 'hal.website.status', reason: 'No HAL status endpoint is configured.', stale: false, receivedVia: 'none'};

test('the shell binds every control hook the Website lane renders', () => {
  const rendered = `${websiteLane(projection, config, {pending: false})}${websiteStatusCard(projection, config, {})}`;
  for (const hook of ['data-hal-refresh', 'data-lane-jump']) {
    assert.ok(rendered.includes(hook));
    assert.ok(main.includes(hook));
  }
});

test('the shell reads HAL through the seam only', () => {
  assert.match(main, /readHalWebsiteStatus\(\{/);
  assert.match(main, /readHalWebsiteStatusConfig\(readRuntimeEnv\(\)\)/);
  assert.equal(/\bfetch\(/.test(main), false);
});

test('HAL events are normalized and HAL projection is not persisted', () => {
  assert.match(main, /parseHalWebsiteStatusEvent\(/);
  assert.match(main, /ForgeEvents/);
  assert.doesNotMatch(main, /createRecord\([^\n]*hal/i);
});
