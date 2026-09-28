import assert from 'node:assert/strict';
import test from 'node:test';

import {buildIdentity, readPackageVersion, resolveBuildCommit} from '../scripts/build-identity.mjs';

const never = () => {
  throw new Error('git must not be consulted when the environment already names a commit');
};

test('the product version is read from package.json', () => {
  assert.match(readPackageVersion(), /^\d+\.\d+\.\d+/);
  assert.equal(readPackageVersion(), readPackageVersion());
});

test('an explicit build commit wins and git is never consulted', () => {
  assert.equal(resolveBuildCommit({env: {VITE_BUILD_COMMIT: 'abc1234'}, run: never}), 'abc1234');
  assert.equal(resolveBuildCommit({env: {BUILD_COMMIT: 'deadbee'}, run: never}), 'deadbee');
  assert.equal(resolveBuildCommit({env: {VITE_BUILD_COMMIT: '   '}, run: never}), 'source');
});

test('a CI commit is shortened and used when neither an explicit value nor git HEAD is available', () => {
  const noGit = () => {
    throw new Error('not a git repository');
  };

  assert.equal(
    resolveBuildCommit({env: {GITHUB_SHA: '0123456789abcdef0123456789abcdef01234567'}, run: noGit}),
    '0123456',
  );
});

test('the commit actually built wins over the commit the workflow was triggered on', () => {
  const env = {GITHUB_SHA: 'ffffffffffffffffffffffffffffffffffffffff'};
  const run = () => '57122ce\n';

  assert.equal(resolveBuildCommit({env, run}), '57122ce');
});

test('git HEAD is used when the environment names no commit', () => {
  const run = (command, args) => {
    assert.equal(command, 'git');
    assert.deepEqual(args, ['rev-parse', '--short', 'HEAD']);
    return '57122ce\n';
  };

  assert.equal(resolveBuildCommit({env: {}, run}), '57122ce');
});

test('a repository without git metadata reports a labelled placeholder, not a fake commit', () => {
  const broken = () => {
    throw new Error('not a git repository');
  };

  assert.equal(resolveBuildCommit({env: {}, run: broken}), 'source');
  assert.equal(resolveBuildCommit({env: {}, run: () => '   \n'}), 'source');
});

test('build identity pairs the package version with the resolved commit', () => {
  const identity = buildIdentity({env: {VITE_BUILD_COMMIT: 'c04cafe'}, run: never});

  assert.deepEqual(identity, {version: readPackageVersion(), commit: 'c04cafe'});
});
