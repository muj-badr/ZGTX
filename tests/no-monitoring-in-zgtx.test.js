import assert from 'node:assert/strict';
import {readFile, readdir} from 'node:fs/promises';
import test from 'node:test';

const SRC_DIR = new URL('../src/', import.meta.url);

const FORBIDDEN = [
  ['setInterval(', 'a repeating timer would be polling owned by HAL'],
  ['clearInterval(', 'a repeating timer would be polling owned by HAL'],
  ['requestIdleCallback(', 'a repeating scheduler would be polling owned by HAL'],
  ['EventSource', 'a push stream would be monitoring owned by HAL'],
  ['WebSocket', 'a push socket would be monitoring owned by HAL'],
  ['sendBeacon', 'ZGTX must not report website health anywhere'],
  ['serviceWorker', 'ZGTX must not run background work'],
  ['registerSync', 'ZGTX must not run background work'],
  ['node-cron', 'ZGTX must not run a scheduler'],
];

async function sourceFiles(dir = SRC_DIR) {
  const entries = await readdir(dir, {withFileTypes: true});
  const files = [];
  for (const entry of entries) {
    if (entry.isDirectory()) {
      files.push(...(await sourceFiles(new URL(`${entry.name}/`, dir))));
      continue;
    }
    if (/\.(js|mjs|css|html)$/.test(entry.name)) {
      files.push(new URL(entry.name, dir));
    }
  }
  return files;
}

test('ZGTX source contains no scheduler, probe, or background monitoring primitive', async () => {
  const files = await sourceFiles();
  assert.ok(files.length > 0, 'expected source files to scan');

  for (const file of files) {
    const body = await readFile(file, 'utf8');
    for (const [needle, why] of FORBIDDEN) {
      assert.equal(body.includes(needle), false, `${file.pathname} must not use "${needle}" because ${why}`);
    }
  }
});

test('the only timer in ZGTX bounds a single HAL read', async () => {
  const files = await sourceFiles();
  let timers = 0;

  for (const file of files) {
    const body = await readFile(file, 'utf8');
    for (const match of body.matchAll(/setTimeout\(/g)) {
      timers += 1;
      const window = body.slice(match.index, match.index + 200);
      assert.match(window, /abort/, `${file.pathname} may only use setTimeout to abort a HAL read`);
    }
  }

  assert.ok(timers <= 1, `expected at most one abort timer in ZGTX, found ${timers}`);
});

test('ZGTX never persists website status locally', async () => {
  const files = await sourceFiles();
  const store = await readFile(new URL('store.js', SRC_DIR), 'utf8');

  for (const key of ['website', 'hal', 'halStatus', 'websiteStatus']) {
    assert.equal(store.includes(key), false, `store.js must not persist ${key}`);
  }

  for (const file of files) {
    const body = await readFile(file, 'utf8');
    for (const line of body.split('\n')) {
      if (!/localStorage|sessionStorage|indexedDB/.test(line)) continue;
      assert.doesNotMatch(line, /hal|website.?status/i, `${file.pathname} must not store HAL status locally`);
    }
  }
});

test('the watched domain constant is owned by the HAL seam, not scattered in the app', async () => {
  const allowed = new Set(['hal-website-status.js', 'website-lane.js']);
  const files = await sourceFiles();

  for (const file of files) {
    const body = await readFile(file, 'utf8');
    if (!body.includes('zigguratx.ca')) continue;
    assert.equal(allowed.has(file.pathname.split('/').pop()), true, `${file.pathname} should not hardcode the watched domain`);
  }
});

test('declared HAL seam configuration is documented in .env.example', async () => {
  const example = await readFile(new URL('../.env.example', import.meta.url), 'utf8');
  const required = [
    'VITE_HAL_WEBSITE_STATUS_URL',
    'VITE_HAL_WEBSITE_STATUS_EVENT',
    'VITE_HAL_WEBSITE_STATUS_TIMEOUT_MS',
    'VITE_HAL_WEBSITE_STATUS_STALE_MS',
  ];

  for (const name of required) {
    assert.match(example, new RegExp(name), `.env.example must document ${name}`);
  }
});

test('forge.app.yaml declares HAL as the website-status authority with no local storage', async () => {
  const manifest = await readFile(new URL('../forge.app.yaml', import.meta.url), 'utf8');

  assert.match(manifest, /website_status: hal/);
  assert.match(manifest, /VITE_HAL_WEBSITE_STATUS_URL/);
  assert.match(manifest, /hal\.website\.status/);
  assert.match(manifest, /scheduler_in_zgtx: forbidden/);
  assert.match(manifest, /probe_in_zgtx: forbidden/);
  assert.match(manifest, /local_status_storage: none/);
  assert.match(manifest, /missing_signal_state: unavailable/);
});
