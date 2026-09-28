import {ENV_ENDPOINT, HAL_AUTHORITY, HAL_STATUS_EVENT, HAL_STATUS_TARGET, HAL_STATE} from './hal-website-status.js';
import {esc, formatAge, formatDate, formatDuration} from './text.js';

const RECEIVED_VIA_LABELS = {
  read: 'HAL read on demand',
  'forge-event': 'Forge Events push',
  none: 'Not read in this session',
};

function dotClass(projection) {
  if (projection.stale && projection.state !== HAL_STATE.UNAVAILABLE) return 'stale';
  return projection.state;
}

function dotLabel(projection) {
  if (projection.stale && projection.state !== HAL_STATE.UNAVAILABLE) {
    return `HAL last reported ${projection.state}, but that observation is not current`;
  }
  return `HAL last reported ${projection.state} for ${projection.target}`;
}

function explanation(projection) {
  if (projection.reason) return projection.reason;
  if (projection.state === HAL_STATE.UP) {
    return `HAL reports ${projection.target} operational. ZGTX did not check this; it is repeating HAL's report.`;
  }
  if (projection.state === HAL_STATE.DEGRADED) {
    return `HAL reports ${projection.target} degraded. ZGTX did not check this; it is repeating HAL's report.`;
  }
  if (projection.state === HAL_STATE.DOWN) {
    return `HAL reports ${projection.target} down. ZGTX did not check this; it is repeating HAL's report.`;
  }
  return `No health claim is being made for ${projection.target}.`;
}

function row(label, value) {
  return `<div><dt>${esc(label)}</dt><dd>${value}</dd></div>`;
}

function plain(value) {
  return esc(value || 'Not reported');
}

export function websiteStatusBanner(projection) {
  return `
    <div class="status-row">
      <span class="status-dot ${esc(dotClass(projection))}" aria-hidden="true"></span>
      <div>
        <strong>${esc(projection.stateLabel)}</strong>
        <p>${esc(explanation(projection))}</p>
        <p class="status-sr-note">${esc(dotLabel(projection))}</p>
      </div>
    </div>
  `;
}

export function websiteProvenance(projection, config) {
  const via = RECEIVED_VIA_LABELS[projection.receivedVia] || projection.receivedVia;
  return `
    <dl class="provenance">
      ${row('Health authority', `<strong>${esc(HAL_AUTHORITY)}</strong>`)}
      ${row('Watched target', plain(projection.target))}
      ${row('HAL read endpoint', config?.configured
        ? `<code>${esc(config.endpoint)}</code>`
        : `<span class="missing">Not configured — set <code>${esc(ENV_ENDPOINT)}</code></span>`)}
      ${row('Forge Events topic', `<code>${esc(projection.event || HAL_STATUS_EVENT)}</code>`)}
      ${row('Delivered to ZGTX via', esc(via))}
      ${row('HAL status label', plain(projection.reportedState))}
      ${row('HAL reported by', plain(projection.reportedBy))}
      ${row('HAL observation', projection.observedAt
        ? `${esc(formatDate(projection.observedAt))} <span class="meta">(${esc(formatAge(projection.ageMs))})</span>`
        : '<span class="missing">No HAL observation timestamp in the response</span>')}
      ${row('Observation currency', projection.observedAt
        ? (projection.stale
          ? `<span class="missing">Stale — older than ${esc(formatDuration(config?.staleAfterMs))}. ZGTX does not re-check; HAL owns freshness.</span>`
          : `<span class="ok-text">Within ${esc(formatDuration(config?.staleAfterMs))} of this read</span>`)
        : 'Unknown')}
      ${row('HAL response latency', projection.latencyMs != null ? `${esc(projection.latencyMs)} ms (as reported by HAL)` : 'Not reported')}
      ${row('ZGTX read at', `${esc(formatDate(projection.readAt))} <span class="meta">(session read only)</span>`)}
      ${row('Stored in ZGTX', 'Nothing — this projection is not persisted')}
    </dl>
  `;
}

const BOUNDARY_POINTS = [
  'ZGTX runs no probe, scheduler, or uptime polling for zigguratx.ca.',
  'ZGTX keeps no website-health history; it renders the last HAL report and forgets it on reload.',
  'ZGTX makes no health claim of its own when HAL is silent, unreachable, or unrecognised.',
];

export function websiteLane(projection, config, options = {}) {
  return `
    <section class="page" aria-labelledby="website-title">
      <div class="page-heading">
        <div>
          <p class="eyebrow">Read-only ${esc(HAL_AUTHORITY)} projection</p>
          <h1 id="website-title">Website</h1>
          <p class="boundary-note">
            ${esc(HAL_STATUS_TARGET)} health is owned by ${esc(HAL_AUTHORITY)}. This lane displays what ${esc(HAL_AUTHORITY)} reports and nothing else.
          </p>
        </div>
        <div class="lane-actions">
          <button type="button" data-hal-refresh ${options.pending ? 'disabled' : ''}>
            ${options.pending ? 'Reading HAL…' : 'Refresh from HAL'}
          </button>
          <p class="meta">One on-demand HAL read. ZGTX does not schedule or repeat it.</p>
        </div>
      </div>

      <section class="panel website-state" aria-label="HAL website status">
        <h2>Current status</h2>
        ${websiteStatusBanner(projection)}
        ${options.pending ? '<p class="meta">One on-demand HAL read in flight. ZGTX does not repeat it on a schedule.</p>' : ''}
      </section>

      <section class="panel website-state" aria-label="HAL provenance">
        <h2>Provenance</h2>
        ${websiteProvenance(projection, config)}
      </section>

      <section class="panel website-state" aria-label="Monitoring boundary">
        <h2>Where the boundary sits</h2>
        <ul class="boundary-list">
          ${BOUNDARY_POINTS.map(point => `<li>${esc(point)}</li>`).join('')}
        </ul>
        <p class="meta">HAL owns probes, schedulers, and website-health truth. ZGTX consumes the projection only.</p>
      </section>
    </section>
  `;
}

export function websiteStatusCard(projection, config, options = {}) {
  return `
    <section class="panel">
      <div class="panel-head">
        <h2>Website health</h2>
        <button type="button" class="link-button" data-lane-jump="Website">Open lane</button>
      </div>
      ${websiteStatusBanner(projection)}
      <p class="meta">
        Authority: ${esc(HAL_AUTHORITY)} ·
        ${config?.configured ? 'HAL read endpoint configured' : `no HAL endpoint configured (${esc(ENV_ENDPOINT)})`} ·
        ${options.pending ? 'reading HAL now' : `last HAL observation ${esc(formatAge(projection.ageMs))}`}
      </p>
    </section>
  `;
}
