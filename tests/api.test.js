import assert from 'node:assert/strict';
import test from 'node:test';

import {createZgtxServer} from '../server/app.js';
import {openDatabase} from '../server/database.js';

async function fixture(fetchImpl) {
  const server = createZgtxServer({db: openDatabase(':memory:'), staticDir: './dist', fetchImpl});
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  return {base, close: () => new Promise(resolve => server.close(resolve))};
}

const auth = user => ({'x-forge-user-id': user, 'content-type': 'application/json'});

test('API fails closed without verified proxy identity', async t => {
  const app = await fixture();
  t.after(app.close);
  assert.equal((await fetch(`${app.base}/api/records`)).status, 401);
  assert.equal((await fetch(`${app.base}/api/records`, {method: 'POST', body: '{}'})).status, 401);
});

test('mission and funding records are owner scoped', async t => {
  const app = await fixture();
  t.after(app.close);
  const mission = {type: 'mission', title: 'M1', data: {question: 'Does intervention X change outcome Y?'}};
  assert.equal((await fetch(`${app.base}/api/records`, {method: 'POST', headers: auth('owner-a'), body: JSON.stringify(mission)})).status, 201);
  const funding = {type: 'funding', title: 'Programme', data: {source_url: 'https://example.org/programme', status: 'researching'}};
  assert.equal((await fetch(`${app.base}/api/records`, {method: 'POST', headers: auth('owner-a'), body: JSON.stringify(funding)})).status, 201);
  const ownerA = await (await fetch(`${app.base}/api/records`, {headers: auth('owner-a')})).json();
  const ownerB = await (await fetch(`${app.base}/api/records`, {headers: auth('owner-b')})).json();
  assert.deepEqual(ownerA.records.map(item => item.type).sort(), ['funding', 'mission']);
  assert.deepEqual(ownerB.records, []);
});

test('Europe PMC discovery preserves source provenance', async t => {
  const app = await fixture(async () => ({ok: true, json: async () => ({resultList: {result: [{pmid: '123', title: 'Verified paper', authorString: 'A. Author', journalTitle: 'Journal', pubYear: '2025'}]}})}));
  t.after(app.close);
  const response = await fetch(`${app.base}/api/discovery?q=biomedical`, {headers: auth('owner-a')});
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.source, 'Europe PMC');
  assert.equal(body.results[0].url, 'https://pubmed.ncbi.nlm.nih.gov/123/');
  assert.equal(body.results[0].source, 'Europe PMC');
});

test('investigation saves retrieved references without invented synthesis', async t => {
  const app = await fixture(async () => ({ok: true, json: async () => ({resultList: {result: [{pmid: '123', title: 'Verified paper'}]}})}));
  t.after(app.close);
  const response = await fetch(`${app.base}/api/agent/investigate`, {method: 'POST', headers: auth('owner-a'), body: JSON.stringify({question: 'What evidence addresses this question?', mission_id: 'm1'})});
  const body = await response.json();
  assert.equal(body.provider, 'none');
  assert.match(body.note.data.content, /No model provider is configured/);
  assert.match(body.note.data.content, /Verified paper/);
});
