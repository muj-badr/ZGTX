import {readRuntimeEnv} from './env.js';

export const HAL_AUTHORITY = 'HAL';
export const HAL_STATUS_TARGET = 'zigguratx.ca';
export const HAL_STATUS_EVENT = 'hal.website.status';

export const ENV_ENDPOINT = 'VITE_HAL_WEBSITE_STATUS_URL';
export const ENV_EVENT = 'VITE_HAL_WEBSITE_STATUS_EVENT';
export const ENV_TIMEOUT_MS = 'VITE_HAL_WEBSITE_STATUS_TIMEOUT_MS';
export const ENV_STALE_MS = 'VITE_HAL_WEBSITE_STATUS_STALE_MS';

export const HAL_STATE = {
  UP: 'up',
  DEGRADED: 'degraded',
  DOWN: 'down',
  UNKNOWN: 'unknown',
  UNAVAILABLE: 'unavailable',
};

export const HAL_STATE_LABELS = {
  [HAL_STATE.UP]: 'Operational',
  [HAL_STATE.DEGRADED]: 'Degraded',
  [HAL_STATE.DOWN]: 'Down',
  [HAL_STATE.UNKNOWN]: 'Unrecognized HAL status',
  [HAL_STATE.UNAVAILABLE]: 'HAL signal unavailable',
};

const DEFAULT_TIMEOUT_MS = 6000;
const DEFAULT_STALE_MS = 900000;

const STATE_ALIASES = new Map(
  Object.entries({
    operational: HAL_STATE.UP,
    operate: HAL_STATE.UP,
    operating: HAL_STATE.UP,
    up: HAL_STATE.UP,
    online: HAL_STATE.UP,
    ok: HAL_STATE.UP,
    healthy: HAL_STATE.UP,
    healthy_ok: HAL_STATE.UP,
    pass: HAL_STATE.UP,
    passing: HAL_STATE.UP,
    green: HAL_STATE.UP,
    degraded: HAL_STATE.DEGRADED,
    partially_degraded: HAL_STATE.DEGRADED,
    partial: HAL_STATE.DEGRADED,
    unstable: HAL_STATE.DEGRADED,
    warn: HAL_STATE.DEGRADED,
    warning: HAL_STATE.DEGRADED,
    amber: HAL_STATE.DEGRADED,
    yellow: HAL_STATE.DEGRADED,
    down: HAL_STATE.DOWN,
    offline: HAL_STATE.DOWN,
    outage: HAL_STATE.DOWN,
    major_outage: HAL_STATE.DOWN,
    failed: HAL_STATE.DOWN,
    failing: HAL_STATE.DOWN,
    red: HAL_STATE.DOWN,
  }),
);

const STATE_KEYS = ['status', 'state', 'health', 'result', 'condition', 'verdict', 'outcome'];
const TARGET_KEYS = ['target', 'host', 'hostname', 'site', 'url', 'name', 'check', 'check_name', 'id'];
const OBSERVED_KEYS = [
  'observed_at',
  'observedAt',
  'checked_at',
  'checkedAt',
  'last_checked',
  'lastChecked',
  'timestamp',
  'updated_at',
  'as_of',
];
const DETAIL_KEYS = ['detail', 'message', 'reason', 'summary', 'note', 'description', 'status_message'];
const REPORTER_KEYS = ['source', 'monitor', 'monitor_id', 'monitorId', 'provider', 'agent', 'checked_by', 'checkedBy'];
const LATENCY_KEYS = ['latency_ms', 'latencyMs', 'response_time_ms', 'responseTimeMs', 'duration_ms', 'ttfb_ms'];
const NESTED_KEYS = ['data', 'result', 'payload', 'checks', 'targets', 'websites', 'monitors'];

function runtimeEnv() {
  return readRuntimeEnv();
}

function text(value) {
  if (value == null) return '';
  if (typeof value === 'string') return value.trim();
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return '';
}

function token(value) {
  return text(value)
    .toLowerCase()
    .replaceAll(/[^a-z0-9]+/g, '_')
    .replaceAll(/^_+|_+$/g, '');
}

function firstText(source, keys) {
  if (!source || typeof source !== 'object') return '';
  for (const key of keys) {
    const found = text(source[key]);
    if (found) return found;
  }
  return '';
}

function firstNumber(source, keys) {
  if (!source || typeof source !== 'object') return null;
  for (const key of keys) {
    const raw = source[key];
    const parsed = typeof raw === 'string' ? Number(raw) : raw;
    if (typeof parsed === 'number' && Number.isFinite(parsed) && parsed >= 0) return parsed;
  }
  return null;
}

function firstTimestampMs(source, keys) {
  if (!source || typeof source !== 'object') return null;
  for (const key of keys) {
    const raw = source[key];
    if (raw == null || raw === '') continue;
    if (typeof raw === 'number' && Number.isFinite(raw)) {
      const ms = raw > 1e11 ? raw : raw * 1000;
      if (ms > 0) return ms;
      continue;
    }
    const parsed = Date.parse(String(raw));
    if (!Number.isNaN(parsed)) return parsed;
  }
  return null;
}

function envNumber(env, key, fallback, min, max) {
  const parsed = Number(text(env?.[key]));
  if (!Number.isFinite(parsed) || parsed <= 0) return fallback;
  return Math.min(Math.max(parsed, min), max);
}

export function isHttpEndpoint(value) {
  try {
    const parsed = new URL(text(value));
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

export function readHalWebsiteStatusConfig(env = runtimeEnv()) {
  const endpoint = text(env?.[ENV_ENDPOINT]);
  return {
    authority: HAL_AUTHORITY,
    source: HAL_AUTHORITY,
    target: HAL_STATUS_TARGET,
    endpoint,
    configured: endpoint.length > 0,
    valid: isHttpEndpoint(endpoint),
    event: text(env?.[ENV_EVENT]) || HAL_STATUS_EVENT,
    timeoutMs: envNumber(env, ENV_TIMEOUT_MS, DEFAULT_TIMEOUT_MS, 1000, 30000),
    staleAfterMs: envNumber(env, ENV_STALE_MS, DEFAULT_STALE_MS, 60000, 86400000),
  };
}

function hasAnyKey(source, keys) {
  if (!source || typeof source !== 'object') return false;
  return keys.some(key => text(source[key]) !== '');
}

function candidateReports(payload, depth = 0) {
  if (Array.isArray(payload)) return payload;
  if (!payload || typeof payload !== 'object') return [];
  if (hasAnyKey(payload, STATE_KEYS)) return [payload];
  if (depth < 4) {
    for (const key of NESTED_KEYS) {
      const nested = payload[key];
      if (!nested || typeof nested !== 'object') continue;
      const reports = candidateReports(nested, depth + 1);
      if (reports.length) return reports;
    }
  }
  return [payload];
}

function matchesTarget(report, target) {
  if (!report || typeof report !== 'object') return false;
  const label = firstText(report, TARGET_KEYS);
  if (!label) return true;
  const host = label.toLowerCase().replace(/^[a-z]+:\/\//, '').replace(/\/.*$/, '');
  return host === target.toLowerCase();
}

function selectTargetReport(payload, target) {
  return candidateReports(payload).find(report => matchesTarget(report, target)) || null;
}

function baseProjection() {
  return {
    authority: HAL_AUTHORITY,
    source: HAL_AUTHORITY,
    target: HAL_STATUS_TARGET,
    event: HAL_STATUS_EVENT,
    endpoint: null,
    state: HAL_STATE.UNAVAILABLE,
    reportedState: null,
    reportedBy: null,
    detail: '',
    reason: null,
    observedAt: null,
    observedAtMs: null,
    ageMs: null,
    stale: false,
    latencyMs: null,
    receivedVia: 'none',
    readAt: null,
    readAtMs: null,
    staleAfterMs: DEFAULT_STALE_MS,
  };
}

function finalize(projection, nowMs) {
  const ageMs = projection.observedAtMs ? Math.max(0, nowMs - projection.observedAtMs) : null;
  const resolved = {
    ...projection,
    readAtMs: nowMs,
    readAt: new Date(nowMs).toISOString(),
    ageMs,
    stale: ageMs != null && ageMs > projection.staleAfterMs,
  };
  resolved.stateLabel = resolved.stale && resolved.state !== HAL_STATE.UNAVAILABLE
    ? `${HAL_STATE_LABELS[resolved.state]} — last HAL observation is not current`
    : HAL_STATE_LABELS[resolved.state];
  return resolved;
}

function nowMsFrom(clock) {
  const value = typeof clock === 'function' ? clock() : Date.now();
  return Number.isFinite(value) ? value : Date.now();
}

export function halWebsiteStatusPending(options = {}) {
  const config = options.config || readHalWebsiteStatusConfig(options.env);
  return finalize(
    {
      ...baseProjection(),
      endpoint: config.endpoint || null,
      event: config.event,
      staleAfterMs: config.staleAfterMs,
      reason: config.configured
        ? 'HAL status has not been read yet in this session. ZGTX reads HAL on demand only.'
        : `No HAL status endpoint is configured. Set ${ENV_ENDPOINT} to the read endpoint HAL already exposes.`,
    },
    nowMsFrom(options.clock),
  );
}

export function halWebsiteStatusUnavailable(reason, options = {}) {
  const config = options.config || readHalWebsiteStatusConfig(options.env);
  return finalize(
    {
      ...baseProjection(),
      endpoint: config.endpoint || null,
      event: config.event,
      staleAfterMs: config.staleAfterMs,
      reason,
    },
    nowMsFrom(options.clock),
  );
}

export function normalizeHalWebsiteStatus(payload, options = {}) {
  const config = options.config || readHalWebsiteStatusConfig(options.env);
  const endpoint = options.endpoint ?? config.endpoint ?? null;
  const receivedVia = options.receivedVia || 'read';
  const nowMs = nowMsFrom(options.clock);

  const report = selectTargetReport(payload, config.target);
  if (!report) {
    return finalize(
      {
        ...baseProjection(),
        endpoint,
        event: config.event,
        staleAfterMs: config.staleAfterMs,
        receivedVia,
        state: HAL_STATE.UNKNOWN,
        reason: `HAL answered, but the response carried no status for ${config.target}.`,
      },
      nowMs,
    );
  }

  const envelope = payload && typeof payload === 'object' && !Array.isArray(payload) ? payload : {};
  const observedAtMs = firstTimestampMs(report, OBSERVED_KEYS) ?? firstTimestampMs(envelope, OBSERVED_KEYS);
  const reportedState = firstText(report, STATE_KEYS) || firstText(envelope, STATE_KEYS);
  const state = STATE_ALIASES.get(token(reportedState)) ?? HAL_STATE.UNKNOWN;
  const detail = firstText(report, DETAIL_KEYS) || firstText(envelope, DETAIL_KEYS);

  return finalize(
    {
      ...baseProjection(),
      endpoint,
      event: config.event,
      staleAfterMs: config.staleAfterMs,
      receivedVia,
      state,
      reportedState: reportedState || null,
      reportedBy: firstText(report, REPORTER_KEYS) || firstText(envelope, REPORTER_KEYS) || null,
      detail,
      observedAt: observedAtMs ? new Date(observedAtMs).toISOString() : null,
      observedAtMs,
      latencyMs: firstNumber(report, LATENCY_KEYS) ?? firstNumber(envelope, LATENCY_KEYS),
      reason: state === HAL_STATE.UNKNOWN
        ? reportedState
          ? `HAL reported "${reportedState}", which ZGTX does not recognize. Showing no health claim.`
          : 'HAL returned no recognizable status field. Showing no health claim.'
        : null,
    },
    nowMs,
  );
}

export function parseHalWebsiteStatusEvent(raw, options = {}) {
  let payload = raw;
  if (typeof payload === 'string') {
    try {
      payload = JSON.parse(payload);
    } catch {
      return halWebsiteStatusUnavailable('A HAL website-status event arrived that was not valid JSON.', options);
    }
  }
  if (!payload || typeof payload !== 'object') {
    return halWebsiteStatusUnavailable('A HAL website-status event arrived without a readable payload.', options);
  }
  const config = options.config || readHalWebsiteStatusConfig(options.env);
  const body = payload.data && typeof payload.data === 'object' ? payload.data : payload;
  return normalizeHalWebsiteStatus(body, {
    ...options,
    config,
    endpoint: options.endpoint ?? config.endpoint ?? null,
    receivedVia: 'forge-event',
  });
}

function describeFailure(error, config) {
  if (error && error.name === 'AbortError') {
    return `HAL did not answer within ${config.timeoutMs} ms. ZGTX shows no health claim.`;
  }
  const message = text(error?.message) || 'unknown error';
  return `ZGTX could not read HAL status: ${message}. ZGTX shows no health claim.`;
}

export async function readHalWebsiteStatus(options = {}) {
  const config = options.config || readHalWebsiteStatusConfig(options.env);
  const nowMs = nowMsFrom(options.clock);
  const readVia = options.receivedVia || 'read';

  if (!config.configured) {
    return finalize(
      {
        ...baseProjection(),
        event: config.event,
        staleAfterMs: config.staleAfterMs,
        receivedVia: readVia,
        reason: `No HAL status endpoint is configured. Set ${ENV_ENDPOINT} to the read endpoint HAL already exposes.`,
      },
      nowMs,
    );
  }

  if (!config.valid) {
    return finalize(
      {
        ...baseProjection(),
        endpoint: config.endpoint,
        event: config.event,
        staleAfterMs: config.staleAfterMs,
        receivedVia: readVia,
        reason: `${ENV_ENDPOINT} is not an absolute http(s) URL, so ZGTX has no HAL source to read.`,
      },
      nowMs,
    );
  }

  const fetchImpl = options.fetchImpl || globalThis.fetch?.bind(globalThis);
  if (typeof fetchImpl !== 'function') {
    return finalize(
      {
        ...baseProjection(),
        endpoint: config.endpoint,
        event: config.event,
        staleAfterMs: config.staleAfterMs,
        receivedVia: readVia,
        reason: 'This runtime offers no fetch, so ZGTX cannot read HAL. ZGTX shows no health claim.',
      },
      nowMs,
    );
  }

  const controller = typeof AbortController === 'function' ? new AbortController() : null;
  const timer = controller
    ? setTimeout(() => controller.abort(), config.timeoutMs)
    : null;

  try {
    const response = await fetchImpl(config.endpoint, {
      method: 'GET',
      headers: { accept: 'application/json' },
      credentials: 'omit',
      cache: 'no-store',
      signal: controller ? controller.signal : undefined,
    });

    if (!response || response.ok !== true) {
      const status = text(response?.status) || 'no HTTP status';
      return finalize(
        {
          ...baseProjection(),
          endpoint: config.endpoint,
          event: config.event,
          staleAfterMs: config.staleAfterMs,
          receivedVia: readVia,
          reason: `HAL answered with ${status}. ZGTX shows no health claim.`,
        },
        nowMs,
      );
    }

    let body;
    try {
      body = await response.json();
    } catch {
      return finalize(
        {
          ...baseProjection(),
          endpoint: config.endpoint,
          event: config.event,
          staleAfterMs: config.staleAfterMs,
          receivedVia: readVia,
          reason: 'HAL answered with a body ZGTX could not read as JSON. ZGTX shows no health claim.',
        },
        nowMs,
      );
    }

    return normalizeHalWebsiteStatus(body, { config, endpoint: config.endpoint, receivedVia: readVia, clock: () => nowMs });
  } catch (error) {
    return finalize(
      {
        ...baseProjection(),
        endpoint: config.endpoint,
        event: config.event,
        staleAfterMs: config.staleAfterMs,
        receivedVia: readVia,
        reason: describeFailure(error, config),
      },
      nowMs,
    );
  } finally {
    if (timer) clearTimeout(timer);
  }
}
