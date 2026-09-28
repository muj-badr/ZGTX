import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';

const REPO_ROOT = new URL('..', import.meta.url);
const COMMIT_LENGTH = 7;

function defaultRun(command, args, options) {
  return execFileSync(command, args, {...options, encoding: 'utf8'});
}

export function readPackageVersion(root = REPO_ROOT) {
  const pkg = JSON.parse(readFileSync(new URL('package.json', root), 'utf8'));
  const version = String(pkg?.version || '').trim();
  if (!version) throw new Error('package.json has no version; ZGTX must not ship an unidentified version.');
  return version;
}

export function resolveBuildCommit({env = {}, run = defaultRun, root = REPO_ROOT} = {}) {
  const explicit = String(env.VITE_BUILD_COMMIT ?? env.BUILD_COMMIT ?? '').trim();
  if (explicit) return explicit;

  try {
    const head = String(run('git', ['rev-parse', '--short', 'HEAD'], {cwd: new URL('.', root)}) ?? '').trim();
    if (head) return head;
  } catch {
    // No git metadata (source export, vendored copy). Fall through.
  }

  const ciCommit = String(env.GITHUB_SHA ?? '').trim();
  if (ciCommit) return ciCommit.slice(0, COMMIT_LENGTH);

  return 'source';
}

export function buildIdentity(options = {}) {
  return {
    version: readPackageVersion(options.root ?? REPO_ROOT),
    commit: resolveBuildCommit(options),
  };
}
