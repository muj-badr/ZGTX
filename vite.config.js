import {defineConfig} from 'vite';

import {buildIdentity} from './scripts/build-identity.mjs';

const identity = buildIdentity();

process.env.VITE_APP_VERSION = identity.version;
process.env.VITE_BUILD_COMMIT = identity.commit;

export default defineConfig({
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
});
