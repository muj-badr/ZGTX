import assert from 'node:assert/strict';
import {readFile, readdir} from 'node:fs/promises';
import test from 'node:test';

const ROOT = new URL('../', import.meta.url);
const SRC_DIR = new URL('src/', ROOT);
const V01_LANES = ['Overview', 'Projects', 'Opportunities', 'Vision', 'Website'];

const REQUIRED_ARTIFACTS = [
  'README.md',
  'AGENTS.md',
  'FORGE_APP.md',
  'forge.app.yaml',
  'APP_IDENTITY.md',
  'DEPLOYMENT_PLAN.md',
  'docs/development/ACTIVE_CAMPAIGN.md',
];

const DEPLOYMENT_ARTIFACT = /^(caddyfile|dockerfile|docker-compose.*|compose\.ya?ml|.*\.service|.*\.socket|.*\.tf|.*\.tfvars|vite?nginx.*|.*\.k8s\.ya?ml)$/i;

const OUT_OF_SCOPE_TERMS = [
  'crm',
  'invoic',
  'accounting',
  'forecast',
  'lead scor',
  'email autom',
  'side-hustle',
  '9-to-5',
];

const BOUNDARY_COPY = /vita|hal|boundary|never|\bnot\b|\bno\b|must not|stay in|out of scope|does not|is not/i;

const SKIP_DIRS = new Set(['.git', 'node_modules', 'dist', 'coverage']);

async function treeFiles(dir = ROOT, prefix = '') {
  const entries = await readdir(dir, {withFileTypes: true});
  const files = [];
  for (const entry of entries) {
    if (entry.isDirectory()) {
      if (SKIP_DIRS.has(entry.name)) continue;
      files.push(...(await treeFiles(new URL(`${entry.name}/`, dir), `${prefix}${entry.name}/`)));
      continue;
    }
    files.push({path: `${prefix}${entry.name}`, url: new URL(entry.name, dir)});
  }
  return files;
}

async function sourceFiles() {
  return (await treeFiles(SRC_DIR)).filter(file => /\.(js|mjs|css|html)$/.test(file.path));
}

test('every required Forge App artifact is present at the repository root', async () => {
  for (const artifact of REQUIRED_ARTIFACTS) {
    const body = await readFile(new URL(artifact, ROOT), 'utf8');
    assert.ok(body.trim().length > 0, `${artifact} must not be empty`);
  }
});

test('v0.1 navigation is exactly Overview, Projects, Opportunities, Vision, Website', async () => {
  const main = await readFile(new URL('main.js', SRC_DIR), 'utf8');
  const lanes = main.match(/const LANES = \[([^\]]*)\]/);

  assert.ok(lanes, 'src/main.js must declare the navigation lanes in one place');
  assert.deepEqual(
    [...lanes[1].matchAll(/'([^']+)'/g)].map(match => match[1]),
    V01_LANES,
  );
});

test('the product boundary is durable in README, AGENTS, and FORGE_APP', async () => {
  for (const doc of ['README.md', 'AGENTS.md', 'FORGE_APP.md']) {
    const body = await readFile(new URL(doc, ROOT), 'utf8');
    assert.match(body, /VITA/, `${doc} must keep the VITA boundary explicit`);
    assert.match(body, /zigguratx\.ca/i, `${doc} must keep the HAL website projection explicit`);
    assert.match(body, /Overview \| Projects \| Opportunities \| Vision \| Website/, `${doc} must pin the v0.1 navigation`);
  }
});

test('forge.app.yaml declares the zgtx identity and the v0.1 data authority', async () => {
  const manifest = await readFile(new URL('forge.app.yaml', ROOT), 'utf8');

  assert.match(manifest, /app_id: zgtx/);
  assert.match(manifest, /name: Forge ZGTX/);
  assert.match(manifest, /deployment: none/);
  for (const concern of ['company_state', 'projects', 'opportunities', 'vision']) {
    assert.match(manifest, new RegExp(`${concern}: zgtx`), `${concern} must be ZGTX-owned`);
  }
  assert.match(manifest, /website_status: hal/, 'HAL stays the website-status authority');
});

test('product version is one value across package.json, forge.app.yaml, and the shell', async () => {
  const pkg = JSON.parse(await readFile(new URL('package.json', ROOT), 'utf8'));
  const manifest = await readFile(new URL('forge.app.yaml', ROOT), 'utf8');
  const env = await readFile(new URL('env.js', SRC_DIR), 'utf8');
  const version = pkg.version;

  assert.match(version, /^0\.1\.0$/, 'v0.1.0 is the campaign target version');
  assert.match(manifest, new RegExp(`version: ${version.replaceAll('.', '\\.')}\\b`));
  assert.match(env, new RegExp(`FALLBACK_PRODUCT_VERSION = '${version.replaceAll('.', '\\.')}'`));
  assert.match(await readFile(new URL('FORGE_APP.md', ROOT), 'utf8'), new RegExp(`current app version: \`${version}\``));
  assert.match(await readFile(new URL('README.md', ROOT), 'utf8'), new RegExp(`current version: \`${version}\``));
});

test('the repository carries no deployment, host, registry, or monitoring artifact', async () => {
  const files = await treeFiles();

  for (const file of files) {
    assert.equal(DEPLOYMENT_ARTIFACT.test(file.path), false, `${file.path} is a deployment artifact; this campaign is source-only`);
  }
});

test('out-of-scope product vocabulary only ever appears as boundary copy in source', async () => {
  const files = await sourceFiles();

  for (const file of files) {
    const body = await readFile(file.url, 'utf8');
    for (const [index, line] of body.split('\n').entries()) {
      for (const term of OUT_OF_SCOPE_TERMS) {
        if (!line.toLowerCase().includes(term)) continue;
        assert.match(
          line,
          BOUNDARY_COPY,
          `${file.path}:${index + 1} mentions "${term}" outside an explicit boundary statement`,
        );
      }
    }
  }
});

test('the campaign ledger records every v0.1 requirement as satisfied', async () => {
  const campaign = await readFile(new URL('docs/development/ACTIVE_CAMPAIGN.md', ROOT), 'utf8');

  for (let index = 1; index <= 17; index += 1) {
    const id = `R${String(index).padStart(2, '0')}`;
    const line = campaign.split('\n').find(row => row.startsWith(`- [x] ${id} —`));
    assert.ok(line, `${id} must be recorded as satisfied in the requirement ledger`);
  }

  assert.match(campaign, /- \[x\] C04 —/, 'C04 must be recorded as complete');
});

test('the campaign manifest stays worker-unmodified', async () => {
  const campaign = await readFile(new URL('docs/development/ACTIVE_CAMPAIGN.md', ROOT), 'utf8');
  const manifest = campaign.match(/<!-- FORGE_FACTORY_CAMPAIGN_V1\n([\s\S]*?)\nFORGE_FACTORY_CAMPAIGN_V1 -->/);

  assert.ok(manifest, 'the Factory campaign manifest must stay present');
  assert.match(manifest[1], /campaign_id: zgtx-v010/);
  assert.match(manifest[1], /- \[npm, run, build\]/);
  assert.match(manifest[1], /id: C04/);
});
