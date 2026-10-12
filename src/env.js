const FALLBACK_PRODUCT_VERSION = '0.2.0';
const FALLBACK_BUILD_COMMIT = 'dev';

export function readRuntimeEnv() {
  try {
    return import.meta.env || {};
  } catch {
    return {};
  }
}

export function readProductVersion(env = readRuntimeEnv()) {
  const value = String(env?.VITE_APP_VERSION ?? '').trim();
  return value || FALLBACK_PRODUCT_VERSION;
}

export function readBuildCommit(env = readRuntimeEnv()) {
  const value = String(env?.VITE_BUILD_COMMIT ?? '').trim();
  return value || FALLBACK_BUILD_COMMIT;
}
