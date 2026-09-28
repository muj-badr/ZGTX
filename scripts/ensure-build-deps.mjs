import {spawnSync} from 'node:child_process';
import {createRequire} from 'node:module';

const require = createRequire(import.meta.url);

function buildToolingInstalled() {
  try {
    require.resolve('vite');
    return true;
  } catch {
    return false;
  }
}

if (buildToolingInstalled()) {
  process.exit(0);
}

const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
const install = spawnSync(npm, ['install', '--no-audit', '--no-fund'], {stdio: 'inherit'});

if (install.status !== 0 || !buildToolingInstalled()) {
  console.error('vite is unavailable and `npm install` did not resolve it. Run `npm install`, then `npm run build`.');
  process.exit(install.status || 1);
}
