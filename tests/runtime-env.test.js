import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';

import {readBuildCommit, readProductVersion, readRuntimeEnv} from '../src/env.js';

test('runtime env access never throws outside a bundler', () => {
  const env = readRuntimeEnv();
  assert.equal(typeof env, 'object');
  assert.equal(env === null, false);
});

test('build identity falls back to dev when no commit is supplied', () => {
  assert.equal(readBuildCommit({}), 'dev');
  assert.equal(readBuildCommit({VITE_BUILD_COMMIT: '   '}), 'dev');
  assert.equal(readBuildCommit({VITE_BUILD_COMMIT: 'abc1234'}), 'abc1234');
  assert.equal(readBuildCommit(), 'dev');
});

test('the product version is injected at build time and degrades honestly without it', () => {
  assert.equal(readProductVersion({VITE_APP_VERSION: '0.1.0'}), '0.1.0');
  assert.equal(readProductVersion({VITE_APP_VERSION: ' 9.9.9 '}), '9.9.9');
  assert.equal(readProductVersion({}), readProductVersion());
});

test('the build injects one product version and one build commit, and they stay separate', async () => {
  const [config, main, pkgText] = await Promise.all([
    readFile(new URL('../vite.config.js', import.meta.url), 'utf8'),
    readFile(new URL('../src/main.js', import.meta.url), 'utf8'),
    readFile(new URL('../package.json', import.meta.url), 'utf8'),
  ]);
  const pkg = JSON.parse(pkgText);

  assert.match(config, /buildIdentity/);
  assert.match(config, /process\.env\.VITE_APP_VERSION = identity\.version/);
  assert.match(config, /process\.env\.VITE_BUILD_COMMIT = identity\.commit/);

  assert.match(main, /const PRODUCT_VERSION = readProductVersion\(\)/);
  assert.match(main, /const BUILD_COMMIT = readBuildCommit\(\)/);
  assert.equal(
    /const PRODUCT_VERSION = '\d/.test(main),
    false,
    'the shell must not hardcode the product version; the build injects it',
  );

  assert.equal(
    readProductVersion({VITE_APP_VERSION: pkg.version}),
    pkg.version,
    'the injected product version must match package.json',
  );
});
