import assert from 'node:assert/strict';
import test from 'node:test';

import {readBuildCommit, readRuntimeEnv} from '../src/env.js';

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
