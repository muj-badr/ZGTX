import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';

const ROOT = new URL('../', import.meta.url);

test('v0.2 identity and approved product scope are consistent', async () => {
  const pkg = JSON.parse(await readFile(new URL('package.json', ROOT), 'utf8'));
  const manifest = await readFile(new URL('forge.app.yaml', ROOT), 'utf8');
  const app = await readFile(new URL('FORGE_APP.md', ROOT), 'utf8');
  const identity = await readFile(new URL('APP_IDENTITY.md', ROOT), 'utf8');
  assert.equal(pkg.version, '0.2.0');
  assert.match(manifest, /app_id: zgtx/);
  assert.match(manifest, /version: 0\.2\.0/);
  assert.match(manifest, /deployment: none/);
  assert.match(app, /private scientific R&D and startup execution workbench/i);
  assert.match(identity, /OWNER APPROVED DIRECTION/);
  assert.match(identity, /warm editorial light/i);
});

test('navigation implements the approved Research, Company, Intelligence and Operations groups', async () => {
  const main = await readFile(new URL('src/main.js', ROOT), 'utf8');
  for (const group of ['RESEARCH', 'COMPANY', 'INTELLIGENCE', 'OPERATIONS']) assert.match(main, new RegExp(`'${group}'`));
  for (const lane of ['Missions', 'Library', 'Notebook', 'Agents', 'Datasets & Lab', 'Reports & Outputs', 'Funding & Grants', 'Services & Pipeline', 'Scientific Feed', 'AI & Compute', 'Website', 'Mail', 'Tasks']) assert.match(main, new RegExp(`'${lane.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}'`));
});

test('security, authority and migration boundaries are documented', async () => {
  const agents = await readFile(new URL('AGENTS.md', ROOT), 'utf8');
  const deployment = await readFile(new URL('DEPLOYMENT_PLAN.md', ROOT), 'utf8');
  const store = await readFile(new URL('src/store.js', ROOT), 'utf8');
  assert.match(agents, /Never trust a browser-submitted `forge_user_id`/);
  assert.match(agents, /HAL owns website monitoring/);
  assert.match(deployment, /strip client identity headers/);
  assert.match(store, /forge\.zgtx\.v0\.1/);
});
