import './styles.css';
import {VISION_CATEGORIES, loadState, newId, nowIso, saveState} from './store.js';

const PRODUCT_VERSION = '0.1.0';
const BUILD_COMMIT = import.meta.env.VITE_BUILD_COMMIT || 'dev';
const LANES = ['Overview', 'Projects', 'Opportunities', 'Vision', 'Website'];

let state = loadState();
let activeLane = 'Overview';

const app = document.querySelector('#app');

function esc(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function formatDate(value) {
  if (!value) return 'Not recorded yet';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
}

function empty(label) {
  return `<p class="empty">${esc(label)}</p>`;
}

function nav() {
  return `
    <nav class="lane-nav" aria-label="ZGTX lanes">
      ${LANES.map(lane => `
        <button
          class="${lane === activeLane ? 'active' : ''}"
          data-lane="${lane}"
          aria-current="${lane === activeLane ? 'page' : 'false'}"
        >${lane}</button>
      `).join('')}
    </nav>
  `;
}

function overview() {
  const projects = state.projects.filter(item => item.status !== 'archived');
  const opportunities = state.opportunities.filter(item => item.status !== 'archived');
  const priorities = state.company.priorities;

  return `
    <section class="page" aria-labelledby="overview-title">
      <div class="page-heading">
        <div>
          <p class="eyebrow">ZigguratX company lane</p>
          <h1 id="overview-title">Overview</h1>
        </div>
      </div>

      <section class="panel">
        <h2>Company state</h2>
        <p class="company-summary">${state.company.summary ? esc(state.company.summary) : 'No company state recorded yet.'}</p>
        <p class="meta">Updated: ${formatDate(state.company.updated_at)}</p>
        <form id="company-form" class="stack">
          <label>
            Company state
            <textarea name="summary" rows="4" placeholder="What is true about ZigguratX right now?">${esc(state.company.summary)}</textarea>
          </label>
          <label>
            Current priorities
            <input name="priorities" value="${esc(priorities.join(' | '))}" placeholder="Priority one | Priority two" />
          </label>
          <button type="submit">Save company state</button>
        </form>
      </section>

      <div class="overview-grid">
        <section class="panel">
          <div class="panel-head"><h2>Active projects</h2><span>${projects.length}</span></div>
          ${projects.length ? projects.slice(0, 4).map(projectCard).join('') : empty('No ZigguratX projects recorded.')}
        </section>

        <section class="panel">
          <div class="panel-head"><h2>Company opportunities</h2><span>${opportunities.length}</span></div>
          ${opportunities.length ? opportunities.slice(0, 4).map(opportunityCard).join('') : empty('No ZigguratX company opportunities recorded.')}
        </section>

        <section class="panel">
          <h2>Website health</h2>
          <div class="status-row">
            <span class="status-dot" aria-hidden="true"></span>
            <div>
              <strong>Status unavailable</strong>
              <p>HAL signal for zigguratx.ca is not connected yet.</p>
            </div>
          </div>
          <p class="meta">Source of truth: HAL · no local monitoring</p>
        </section>

        <section class="panel">
          <h2>Current priorities</h2>
          ${priorities.length ? `<ol class="priority-list">${priorities.map(item => `<li>${esc(item)}</li>`).join('')}</ol>` : empty('No priorities recorded.')}
        </section>
      </div>
    </section>
  `;
}

function projectCard(item) {
  return `
    <article class="record">
      <div>
        <strong>${esc(item.title)}</strong>
        <p>${esc(item.note || 'No note')}</p>
      </div>
      <div class="record-meta">
        <span>${esc(item.status)}</span>
        <span>${esc(item.priority)}</span>
      </div>
    </article>
  `;
}

function projects() {
  return `
    <section class="page" aria-labelledby="projects-title">
      <div class="page-heading">
        <div><p class="eyebrow">ZigguratX only</p><h1 id="projects-title">Projects</h1></div>
      </div>
      <section class="panel">
        <form id="project-form" class="form-grid">
          <label>Title<input required name="title" placeholder="Project or initiative" /></label>
          <label>Status<select name="status"><option>active</option><option>paused</option><option>complete</option></select></label>
          <label>Priority<select name="priority"><option>medium</option><option>high</option><option>low</option></select></label>
          <label class="wide">Note<textarea name="note" rows="3" placeholder="Short company note"></textarea></label>
          <button type="submit">Add project</button>
        </form>
      </section>
      <section class="panel">
        <h2>Project stream</h2>
        ${state.projects.length ? state.projects.map(projectCard).join('') : empty('No ZigguratX projects recorded yet.')}
      </section>
    </section>
  `;
}

function opportunityCard(item) {
  return `
    <article class="record">
      <div>
        <strong>${esc(item.title)}</strong>
        <p>${esc(item.organization || 'No organization')} · ${esc(item.type)}</p>
        ${item.next_action ? `<p class="next">Next: ${esc(item.next_action)}</p>` : ''}
      </div>
      <div class="record-meta">
        <span>${esc(item.status)}</span>
        <span>${esc(item.priority)}</span>
      </div>
    </article>
  `;
}

function opportunities() {
  return `
    <section class="page" aria-labelledby="opportunities-title">
      <div class="page-heading">
        <div>
          <p class="eyebrow">Company-only opportunities</p>
          <h1 id="opportunities-title">Opportunities</h1>
          <p class="boundary-note">Only ZigguratX company work belongs here. Personal jobs, gigs and side-hustles stay in VITA.</p>
        </div>
      </div>
      <section class="panel">
        <form id="opportunity-form" class="form-grid">
          <label>Title<input required name="title" placeholder="Opportunity" /></label>
          <label>Type<select name="type"><option>contract</option><option>consulting</option><option>grant</option><option>program</option><option>partnership</option><option>client_lead</option><option>company_job</option><option>company_gig</option></select></label>
          <label>Organization<input name="organization" placeholder="Organization or contact label" /></label>
          <label>Status<select name="status"><option>new</option><option>considering</option><option>active</option><option>closed</option></select></label>
          <label>Priority<select name="priority"><option>medium</option><option>high</option><option>low</option></select></label>
          <label>Next action<input name="next_action" placeholder="Next company action" /></label>
          <label class="wide">Note<textarea name="note" rows="3"></textarea></label>
          <button type="submit">Add company opportunity</button>
        </form>
      </section>
      <section class="panel">
        <h2>Opportunity stream</h2>
        ${state.opportunities.length ? state.opportunities.map(opportunityCard).join('') : empty('No ZigguratX company opportunities recorded yet.')}
      </section>
    </section>
  `;
}

function visionCard(item) {
  return `
    <article class="record vision-record">
      <div>
        <span class="tag">${esc(item.category.replaceAll('_', ' '))}</span>
        <strong>${esc(item.title)}</strong>
        <p>${esc(item.body)}</p>
      </div>
      <time>${formatDate(item.updated_at)}</time>
    </article>
  `;
}

function vision() {
  return `
    <section class="page" aria-labelledby="vision-title">
      <div class="page-heading">
        <div><p class="eyebrow">Durable strategy memory</p><h1 id="vision-title">Vision</h1></div>
      </div>
      <section class="panel">
        <form id="vision-form" class="form-grid">
          <label>Category
            <select name="category">
              ${VISION_CATEGORIES.map(item => `<option value="${item}">${item.replaceAll('_', ' ')}</option>`).join('')}
            </select>
          </label>
          <label>Title<input required name="title" placeholder="Strategy note title" /></label>
          <label class="wide">Body<textarea required name="body" rows="4" placeholder="Record the durable direction or decision"></textarea></label>
          <button type="submit">Record strategy note</button>
        </form>
      </section>
      <section class="panel">
        <h2>Strategy memory</h2>
        ${state.vision.length ? state.vision.map(visionCard).join('') : empty('No strategy memory recorded yet.')}
      </section>
    </section>
  `;
}

function website() {
  return `
    <section class="page" aria-labelledby="website-title">
      <div class="page-heading">
        <div><p class="eyebrow">Read-only projection</p><h1 id="website-title">Website</h1></div>
      </div>
      <section class="panel website-state">
        <div class="status-row">
          <span class="status-dot" aria-hidden="true"></span>
          <div>
            <strong>zigguratx.ca status unavailable</strong>
            <p>ZGTX does not run probes or uptime checks. HAL remains the website-health authority.</p>
          </div>
        </div>
        <dl>
          <div><dt>Source</dt><dd>HAL</dd></div>
          <div><dt>Last observed</dt><dd>Not available</dd></div>
          <div><dt>Provenance</dt><dd>HAL adapter seam lands in C03</dd></div>
        </dl>
      </section>
    </section>
  `;
}

function content() {
  if (activeLane === 'Projects') return projects();
  if (activeLane === 'Opportunities') return opportunities();
  if (activeLane === 'Vision') return vision();
  if (activeLane === 'Website') return website();
  return overview();
}

function render() {
  app.innerHTML = `
    <div class="shell">
      <header class="topbar">
        <div class="brand">
          <span class="brand-mark" aria-hidden="true">Z</span>
          <div><small>FORGE</small><strong>ZGTX</strong></div>
        </div>
        <div class="build-id" title="Product version and source build identity">
          <span>v${PRODUCT_VERSION}</span>
          <span>build ${esc(BUILD_COMMIT)}</span>
        </div>
      </header>
      ${nav()}
      <main>${content()}</main>
      <footer>
        <span>Forge ZGTX · ZigguratX company lane</span>
        <span>Version ${PRODUCT_VERSION} · Build ${esc(BUILD_COMMIT)}</span>
      </footer>
    </div>
  `;

  app.querySelectorAll('[data-lane]').forEach(button => {
    button.addEventListener('click', () => {
      activeLane = button.dataset.lane;
      render();
    });
  });

  app.querySelector('#company-form')?.addEventListener('submit', event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    state.company = {
      summary: String(form.get('summary') || '').trim(),
      priorities: String(form.get('priorities') || '')
        .split('|')
        .map(item => item.trim())
        .filter(Boolean),
      updated_at: nowIso(),
    };
    saveState(state);
    render();
  });

  app.querySelector('#project-form')?.addEventListener('submit', event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    state.projects.unshift({
      id: newId('project'),
      title: String(form.get('title') || '').trim(),
      status: String(form.get('status') || 'active'),
      priority: String(form.get('priority') || 'medium'),
      note: String(form.get('note') || '').trim(),
      updated_at: nowIso(),
    });
    saveState(state);
    render();
  });

  app.querySelector('#opportunity-form')?.addEventListener('submit', event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    state.opportunities.unshift({
      id: newId('opportunity'),
      title: String(form.get('title') || '').trim(),
      type: String(form.get('type') || 'contract'),
      organization: String(form.get('organization') || '').trim(),
      status: String(form.get('status') || 'new'),
      priority: String(form.get('priority') || 'medium'),
      next_action: String(form.get('next_action') || '').trim(),
      note: String(form.get('note') || '').trim(),
      company_only: true,
      updated_at: nowIso(),
    });
    saveState(state);
    render();
  });

  app.querySelector('#vision-form')?.addEventListener('submit', event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const category = String(form.get('category') || 'vision');
    if (!VISION_CATEGORIES.includes(category)) return;
    state.vision.unshift({
      id: newId('vision'),
      category,
      title: String(form.get('title') || '').trim(),
      body: String(form.get('body') || '').trim(),
      updated_at: nowIso(),
    });
    saveState(state);
    render();
  });
}

render();
