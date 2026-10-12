import assert from 'node:assert/strict';
import test from 'node:test';
import {parseHTML} from 'linkedom';

async function boot(records = []) {
  const {window, document} = parseHTML('<html><body><div id="app"></div></body></html>');
  const storage = new Map();
  globalThis.window = window;
  globalThis.document = document;
  globalThis.localStorage = {getItem: key => storage.get(key) || null, setItem: (key, value) => storage.set(key, value)};
  globalThis.fetch = async url => {
    const path = String(url);
    if (path === '/api/session') return response({authenticated: true, forge_user_id: 'owner-1'});
    if (path === '/api/records') return response({records});
    if (path === '/api/zotero/status') return response({configured: false, message: 'Zotero is disconnected.'});
    throw new Error(`unexpected request ${path}`);
  };
  await import(`../src/main.js?smoke=${Math.random()}`);
  return {window, document};
}

function response(body, status = 200) {
  return {ok: status < 400, status, json: async () => body};
}

test('approved home composition renders without invented records', async () => {
  const app = await boot();
  await new Promise(resolve => setTimeout(resolve, 0));
  const text = app.document.body.textContent;
  assert.match(text, /Turn rigorous inquiry/);
  assert.match(text, /Research Missions/);
  assert.match(text, /ZigguratX Status/);
  assert.match(text, /Funding & Grants/);
  assert.match(text, /Provider balances are unknown/);
  assert.match(text, /No missions recorded/);
});

test('grouped full navigation is keyboard-operable buttons and mobile menu exists', async () => {
  const app = await boot();
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.ok(app.document.querySelector('[data-menu]'));
  assert.ok(app.document.querySelector('[data-nav="Missions"]'));
  assert.ok(app.document.querySelector('[data-nav="Funding & Grants"]'));
  assert.ok(app.document.querySelector('[data-nav="Website"]'));
  assert.equal(app.document.querySelectorAll('nav button').length >= 19, true);
});
