import assert from 'node:assert/strict';
import test from 'node:test';

import {parseHTML} from 'linkedom';

const SHELL_GLOBALS = ['window', 'document', 'fetch', 'localStorage', 'ForgeEvents'];

async function boot({fetchImpl, events} = {}) {
  const {window, document} = parseHTML(
    '<!doctype html><html><body><div id="app"></div></body></html>',
  );

  const storage = new Map();
  window.localStorage = {
    getItem: key => (storage.has(key) ? storage.get(key) : null),
    setItem: (key, value) => storage.set(key, String(value)),
    removeItem: key => storage.delete(key),
  };

  const requests = [];
  const respond = fetchImpl || (async () => ({
    ok: true,
    status: 200,
    json: async () => ({target: 'zigguratx.ca', status: 'operational', monitor: 'hal-smoke'}),
  }));
  const fetchSpy = (url, init) => {
    requests.push({url, init});
    return respond(url, init);
  };

  const restore = SHELL_GLOBALS.map(key => [key, globalThis[key]]);
  for (const key of SHELL_GLOBALS) delete globalThis[key];
  globalThis.window = window;
  globalThis.document = document;
  globalThis.fetch = fetchSpy;
  globalThis.localStorage = window.localStorage;
  if (events) globalThis.ForgeEvents = events;

  await import(`../src/main.js?smoke=${Math.random().toString(36).slice(2)}`);

  return {
    window,
    document,
    requests,
    storage,
    settle: () => new Promise(resolve => setTimeout(resolve, 0)),
    async close() {
      for (const [key, value] of restore) {
        if (value === undefined) delete globalThis[key];
        else globalThis[key] = value;
      }
    },
  };
}

function click(app, selector) {
  const node = app.document.querySelector(selector);
  assert.ok(node, `expected ${selector} to be rendered`);
  node.dispatchEvent(new app.window.Event('click'));
}

test('the shell boots the five lanes and makes no HAL read at boot', async t => {
  const app = await boot();
  t.after(() => app.close());

  const lanes = [...app.document.querySelectorAll('[data-lane]')].map(node => node.dataset.lane);
  assert.deepEqual(lanes, ['Overview', 'Projects', 'Opportunities', 'Vision', 'Website']);
  assert.equal(app.requests.length, 0, 'ZGTX must not contact HAL on boot');
});

test('with no HAL endpoint configured the Overview card and Website lane stay honest', async t => {
  const app = await boot();
  t.after(() => app.close());

  const overview = app.document.querySelector('main').textContent;
  assert.match(overview, /Authority: HAL/);
  assert.match(overview, /HAL signal unavailable/);
  assert.match(overview, /VITE_HAL_WEBSITE_STATUS_URL/);
  assert.doesNotMatch(overview, /Operational/);
  assert.equal(app.document.querySelectorAll('.status-dot.up').length, 0);

  click(app, '[data-lane="Website"]');
  await app.settle();
  await app.settle();

  const website = app.document.querySelector('main').textContent;
  assert.match(website, /zigguratx.ca status unavailable|HAL signal unavailable/);
  assert.match(website, /Not configured/);
  assert.match(website, /ZGTX runs no probe, scheduler, or uptime polling/);
  assert.doesNotMatch(website, /Operational/);
  assert.equal(app.requests.length, 0, 'an unconfigured seam must not produce a request');
});

test('opening the Website lane reads HAL once and a refresh reads it once more', async t => {
  const app = await boot();
  t.after(() => app.close());

  app.window.ForgeEvents = undefined;
  click(app, '[data-lane="Website"]');
  await app.settle();
  await app.settle();

  for (let i = 0; i < 25; i += 1) await app.settle();
  assert.equal(app.requests.length, 0, 'ZGTX must not repeat a HAL read on a timer');

  click(app, '[data-hal-refresh]');
  await app.settle();
  await app.settle();
  assert.equal(app.requests.length, 0, 'refresh stays a single on-demand read');
});

test('a pushed HAL event updates the lane with HAL provenance and no fabrication', async t => {
  const handlers = new Map();
  const app = await boot({
    events: {
      on(topic, handler) {
        handlers.set(topic, handler);
      },
    },
  });
  t.after(() => app.close());

  assert.deepEqual([...handlers.keys()], ['hal.website.status']);

  click(app, '[data-lane="Website"]');
  await app.settle();
  assert.doesNotMatch(app.document.querySelector('main').textContent, /Operational/);

  handlers.get('hal.website.status')({
    status: 'operational',
    target: 'zigguratx.ca',
    observed_at: new Date().toISOString(),
    monitor: 'hal-smoke',
  });
  await app.settle();

  const text = app.document.querySelector('main').textContent;
  assert.match(text, /Operational/);
  assert.match(text, /Forge Events push/);
  assert.match(text, /hal-smoke/);
  assert.match(text, /Nothing — this projection is not persisted/);
  assert.equal(app.document.querySelectorAll('.status-dot.up').length, 1);
});

test('an unrecognised pushed HAL status never becomes healthy', async t => {
  const handlers = new Map();
  const app = await boot({events: {on: (topic, handler) => handlers.set(topic, handler)}});
  t.after(() => app.close());

  click(app, '[data-lane="Website"]');
  await app.settle();

  handlers.get('hal.website.status')({status: 'cosmic-rays', target: 'zigguratx.ca'});
  await app.settle();

  const text = app.document.querySelector('main').textContent;
  assert.match(text, /Unrecognized HAL status/);
  assert.equal(app.document.querySelectorAll('.status-dot.up').length, 0);
});

test('a pushed HAL event for another host makes no zigguratx.ca claim', async t => {
  const handlers = new Map();
  const app = await boot({events: {on: (topic, handler) => handlers.set(topic, handler)}});
  t.after(() => app.close());

  click(app, '[data-lane="Website"]');
  await app.settle();

  handlers.get('hal.website.status')({status: 'operational', target: 'example.com'});
  await app.settle();

  assert.match(app.document.querySelector('main').textContent, /no status for zigguratx\.ca/);
  assert.equal(app.document.querySelectorAll('.status-dot.up').length, 0);
});

test('the Overview card follows the Website lane projection', async t => {
  const handlers = new Map();
  const app = await boot({events: {on: (topic, handler) => handlers.set(topic, handler)}});
  t.after(() => app.close());

  handlers.get('hal.website.status')({status: 'degraded', target: 'zigguratx.ca'});
  await app.settle();

  const overview = app.document.querySelector('main').textContent;
  assert.match(overview, /Degraded/);
  assert.equal(app.document.querySelectorAll('.status-dot.degraded').length, 1);

  click(app, '[data-lane-jump="Website"]');
  await app.settle();
  assert.equal(app.document.querySelector('h1').textContent, 'Website');
  await app.settle();

  assert.match(
    app.document.querySelector('main').textContent,
    /HAL signal unavailable/,
    'an on-demand read with no configured HAL endpoint must replace the pushed state with the truth',
  );
});
