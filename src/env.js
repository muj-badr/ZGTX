export function readRuntimeEnv() {
  try {
    return import.meta.env || {};
  } catch {
    return {};
  }
}

export function readBuildCommit(env = readRuntimeEnv()) {
  const value = String(env?.VITE_BUILD_COMMIT ?? '').trim();
  return value || 'dev';
}
