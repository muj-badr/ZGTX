import {createRecord, discoverLiterature, getSession, investigate, listRecords, syncZotero, zoteroStatus} from './api.js';
import {readBuildCommit, readProductVersion, readRuntimeEnv} from './env.js';
import {halWebsiteStatusPending, parseHalWebsiteStatusEvent, readHalWebsiteStatus, readHalWebsiteStatusConfig} from './hal-website-status.js';
import {legacyMigrationRecords, markMigrationComplete, migrationComplete, newId} from './store.js';
import {esc, formatDate} from './text.js';
import {websiteLane, websiteStatusCard} from './website-lane.js';

const NAV = [
  ['RESEARCH', ['Home', 'Missions', 'Library', 'Notebook', 'Agents', 'Datasets & Lab', 'Reports & Outputs']],
  ['COMPANY', ['Opportunities', 'Funding & Grants', 'Proposals', 'Services & Pipeline', 'Partners & Collaborations']],
  ['INTELLIGENCE', ['Scientific Feed', 'Market & Industry', 'Regulatory & Policy', 'AI & Compute']],
  ['OPERATIONS', ['Website', 'Mail', 'Tasks']],
];
const TYPES = {Missions: 'mission', Notebook: 'note', Library: 'reference', 'Funding & Grants': 'funding', Opportunities: 'lead', Proposals: 'proposal', 'Services & Pipeline': 'lead', 'Datasets & Lab': 'dataset', 'Reports & Outputs': 'report'};
const PRODUCT_VERSION = readProductVersion();
const BUILD_COMMIT = readBuildCommit();
const app = document.querySelector('#app');
const halConfig = readHalWebsiteStatusConfig(readRuntimeEnv());
let active = 'Home';
let records = [];
let session = null;
let notice = '';
let discovery = [];
let zotero = {configured: false, message: 'Checking Zotero configuration…'};
let hal = halWebsiteStatusPending({config: halConfig});

const byType = type => records.filter(item => item.type === type);
const field = (record, key, fallback = '') => record?.data?.[key] ?? fallback;
const empty = text => `<p class="empty">${esc(text)}</p>`;

function sidebar() {
  return `<aside class="sidebar"><div class="brand"><span class="brand-mark" aria-hidden="true">ZX</span><div><strong>ZGTX</strong><small>Research + Company</small></div></div><nav aria-label="ZGTX workbench">${NAV.map(([group, items]) => `<section><h2>${group}</h2>${items.map(item => `<button data-nav="${esc(item)}" class="${active === item ? 'active' : ''}" ${item === 'Home' ? 'aria-label="ZGTX home"' : ''}>${esc(item)}</button>`).join('')}</section>`).join('')}</nav><div class="version">v${PRODUCT_VERSION} · ${esc(BUILD_COMMIT)}</div></aside>`;
}

function topbar() {
  return `<header class="topbar"><button class="menu" data-menu aria-label="Toggle navigation">☰</button><label class="search"><span>Search</span><input data-search placeholder="Search missions, sources, funding and leads" /></label><div class="identity">${session ? `Signed in · ${esc(session.forge_user_id)}` : 'Forge ID required'}</div></header>`;
}

function hero() {
  const missions = byType('mission');
  const current = missions.find(item => field(item, 'status') === 'active') || missions[0];
  return `<section class="hero"><div><p class="eyebrow">Private scientific R&D and startup workbench</p><h1>Turn rigorous inquiry into useful capability and company momentum.</h1><p>Connect questions, sources and evidence to the grants, services, partnerships and resources that sustain the next investigation.</p><div class="hero-actions"><button data-nav="Missions">${current ? 'Continue Current Mission' : 'Create First Mission'}</button><button class="secondary" data-nav="Missions">View All Missions</button></div></div><aside><span>Current Focus</span><strong>${esc(current?.title || 'No active mission yet')}</strong><p>${esc(field(current, 'next_action', 'Define a mission and its next experiment or action.'))}</p></aside></section>`;
}

function home() {
  const deadlines = byType('funding').filter(item => field(item, 'deadline')).sort((a, b) => field(a, 'deadline').localeCompare(field(b, 'deadline'))).slice(0, 4);
  return `<div class="home">${hero()}<section class="mission-strip"><div class="section-head"><div><p class="eyebrow">Research</p><h2>Research Missions</h2></div><button data-nav="Missions">View all</button></div><div class="cards">${byType('mission').slice(0, 3).map(missionCard).join('') || empty('No missions recorded. Start with a real scientific question.')}</div></section><div class="home-lower"><section class="panel"><h2>Recent Research Activity</h2>${byType('note').slice(0, 4).map(recordRow).join('') || empty('No notes or investigation outputs yet.')}</section><section class="panel"><h2>Intelligence Feed</h2>${byType('reference').slice(0, 4).map(recordRow).join('') || empty('Use Scientific Feed to retrieve verified literature.')}</section></div><aside class="rail"><section><h2>ZigguratX Status</h2><p>${byType('mission').length} missions · ${byType('funding').length} funding records · ${byType('lead').length} company opportunities</p></section><section><h2>Opportunities</h2>${byType('lead').slice(0, 3).map(compact).join('') || empty('No qualified company leads.')}</section><section><h2>Funding & Grants</h2>${byType('funding').slice(0, 3).map(compact).join('') || empty('No verified programmes tracked.')}</section><section><h2>AI & Compute</h2><p>Provider balances are unknown until a declared integration supplies them.</p></section><section><h2>Upcoming Deadlines</h2>${deadlines.map(item => `<p><strong>${esc(item.title)}</strong><br>${esc(field(item, 'deadline'))}</p>`).join('') || empty('No deadlines recorded.')}</section></aside></div>`;
}

function missionCard(item) {
  return `<article class="card"><span class="badge">${esc(field(item, 'status', 'planned'))}</span><h3>${esc(item.title)}</h3><p>${esc(field(item, 'question', 'No research question recorded.'))}</p><small>Next: ${esc(field(item, 'next_action', 'Not set'))}</small></article>`;
}
function recordRow(item) { return `<article class="row"><div><strong>${esc(item.title)}</strong><p>${esc(field(item, 'content', field(item, 'source', ''))).slice(0, 180)}</p></div><time>${formatDate(item.updated_at)}</time></article>`; }
function compact(item) { return `<p><strong>${esc(item.title)}</strong><br><span>${esc(field(item, 'status', 'unreviewed'))}</span></p>`; }

function missionForm() {
  return `<form id="record-form" class="form-grid"><input type="hidden" name="type" value="mission"><label>Mission title<input required name="title"></label><label>Status<select name="status"><option>planned</option><option>active</option><option>paused</option><option>complete</option></select></label><label class="wide">Research question<textarea required name="question"></textarea></label><label class="wide">Hypothesis<textarea name="hypothesis"></textarea></label><label>Next experiment/action<input name="next_action"></label><label>Priority<select name="priority"><option>medium</option><option>high</option><option>low</option></select></label><button>Create mission</button></form>`;
}

function companyForm(type) {
  const funding = type === 'funding';
  return `<form id="record-form" class="form-grid"><input type="hidden" name="type" value="${type}"><label>Title<input required name="title"></label><label>Organization<input name="organization"></label><label>Status<select name="status"><option>researching</option><option>qualified</option><option>drafting</option><option>submitted</option><option>follow-up</option><option>closed</option></select></label><label>Source URL<input name="source_url" type="url" placeholder="https://"></label>${funding ? '<label>Programme type<select name="programme_type"><option>scientific grant</option><option>startup programme</option><option>AI/API credits</option><option>cloud credits</option><option>incubator</option></select></label><label>Deadline<input name="deadline" type="date"></label><label class="wide">Eligibility evidence<textarea name="eligibility"></textarea></label><label class="wide">Application requirements / checklist<textarea name="checklist"></textarea></label>' : '<label>Proposed service<input name="service"></label><label>Next follow-up<input name="follow_up" type="date"></label><label class="wide">Qualification and proposal notes<textarea name="notes"></textarea></label>'}<button>Save record</button></form>`;
}

function noteForm(type = 'note') {
  return `<form id="record-form" class="form-grid"><input type="hidden" name="type" value="${type}"><label>Title<input required name="title"></label><label>Link to mission<select name="mission_id"><option value="">Unlinked</option>${byType('mission').map(item => `<option value="${esc(item.id)}">${esc(item.title)}</option>`).join('')}</select></label><label class="wide">${type === 'evidence' ? 'Claim / evidence detail' : 'Markdown content'}<textarea required name="content" rows="10"></textarea></label>${type === 'evidence' ? '<label>Method<input name="method"></label><label>Population<input name="population"></label><label>Findings<input name="findings"></label><label>Limitations<input name="limitations"></label><label>Contradictions<input name="contradictions"></label><label>Source reference ID<input name="reference_id"></label>' : ''}<button>Save ${type}</button></form>`;
}

function lane(title, body, type) {
  return `<section class="page"><div class="page-title"><p class="eyebrow">${esc(NAV.find(([, items]) => items.includes(title))?.[0] || 'ZGTX')}</p><h1>${esc(title)}</h1></div>${body}<section class="panel"><h2>Saved records</h2>${byType(type).map(recordRow).join('') || empty('No records yet.')}</section></section>`;
}

function library() {
  return lane('Library', `<section class="panel"><div class="section-head"><div><h2>Zotero reference library</h2><p>${esc(zotero.message)}</p></div><button data-zotero ${zotero.configured ? '' : 'disabled'}>Sync on demand</button></div></section>`, 'reference');
}
function scientificFeed() {
  return `<section class="page"><div class="page-title"><p class="eyebrow">Verified free source</p><h1>Scientific Feed</h1></div><section class="panel"><form id="discovery-form" class="inline-form"><label>Europe PMC search<input required name="query" minlength="3"></label><button>Search literature</button></form>${discovery.map(item => `<article class="source-result"><div><strong>${esc(item.title)}</strong><p>${esc(item.authors)} · ${esc(item.journal)} · ${esc(item.published)}</p><small>Source: Europe PMC ${item.doi ? `· DOI ${esc(item.doi)}` : ''}</small></div><button data-import-reference='${esc(JSON.stringify(item))}'>Import</button></article>`).join('') || empty('Search Europe PMC. Results are not stored until you import them.')}</section></section>`;
}
function agents() {
  return `<section class="page"><div class="page-title"><p class="eyebrow">User-invoked and source-grounded</p><h1>Scientific Agent Bench</h1></div><section class="panel"><form id="agent-form" class="form-grid"><label class="wide">Investigation question<textarea required name="question"></textarea></label><label>Mission<select name="mission_id"><option value="">Unlinked</option>${byType('mission').map(item => `<option value="${esc(item.id)}">${esc(item.title)}</option>`).join('')}</select></label><button>Retrieve references and save note</button></form><p class="boundary-note">No agents run in the background. Without a configured model provider, ZGTX saves real references and a review-ready note without inventing conclusions.</p></section></section>`;
}
function operations(name) {
  if (name === 'Website') return websiteLane(hal, halConfig, {pending: false});
  return `<section class="page"><div class="page-title"><p class="eyebrow">Declared Forge interface</p><h1>${name}</h1></div><section class="panel disconnected"><h2>Disconnected</h2><p>${name === 'Mail' ? 'VOX important/unread mail' : 'FLOW ZGTX-scoped tasks'} is unavailable because no declared same-origin interface is configured. No counts are fabricated and no private database is read.</p></section></section>`;
}

function content() {
  if (active === 'Home') return home();
  if (active === 'Missions') return lane(active, `<section class="panel"><h2>Create research mission</h2>${missionForm()}</section>`, 'mission');
  if (active === 'Library') return library();
  if (active === 'Notebook') return lane(active, `<section class="panel"><h2>New scoped Markdown note</h2>${noteForm()}</section>`, 'note');
  if (active === 'Agents') return agents();
  if (active === 'Scientific Feed') return scientificFeed();
  if (active === 'Funding & Grants') return lane(active, `<section class="panel"><h2>Track a verified programme</h2><p class="boundary-note">Research programmes such as AWS, NVIDIA, Google, Microsoft, Anthropic and Canadian/scientific grants from their official sources; do not assert eligibility until verified.</p>${companyForm('funding')}</section>`, 'funding');
  if (active === 'Opportunities' || active === 'Services & Pipeline') return lane(active, `<section class="panel"><h2>Qualified ZigguratX service opportunity</h2>${companyForm('lead')}</section>`, 'lead');
  if (active === 'Proposals') return lane(active, `<section class="panel"><h2>Proposal draft</h2>${noteForm('proposal')}</section>`, 'proposal');
  if (active === 'Datasets & Lab') return lane(active, `<section class="panel"><h2>Dataset register</h2>${noteForm('dataset')}<p class="boundary-note">Metadata and small-file registration only. This build does not claim a computational lab or large-data pipeline.</p></section>`, 'dataset');
  if (active === 'Reports & Outputs') return lane(active, `<section class="panel"><h2>Source-grounded output draft</h2>${noteForm('report')}</section>`, 'report');
  if (['Website', 'Mail', 'Tasks'].includes(active)) return operations(active);
  return `<section class="page"><div class="page-title"><p class="eyebrow">${esc(active)}</p><h1>${esc(active)}</h1></div><section class="panel disconnected"><h2>Honest integration state</h2><p>No declared source is configured for this view. Add records through the connected research and company flows; ZGTX will not invent signals, balances, traffic, messages or tasks.</p></section></section>`;
}

function render() {
  app.innerHTML = `<div class="app-shell">${sidebar()}<div class="workspace">${topbar()}${notice ? `<div class="notice" role="status">${esc(notice)}</div>` : ''}<main>${content()}</main></div></div>`;
  bind();
}

function bind() {
  app.querySelectorAll('[data-nav]').forEach(button => button.addEventListener('click', () => { active = button.dataset.nav; app.querySelector('.app-shell').classList.remove('nav-open'); render(); if (active === 'Website') refreshHal(); }));
  app.querySelector('[data-menu]')?.addEventListener('click', () => app.querySelector('.app-shell').classList.toggle('nav-open'));
  app.querySelector('#record-form')?.addEventListener('submit', saveForm);
  app.querySelector('#discovery-form')?.addEventListener('submit', searchLiterature);
  app.querySelector('#agent-form')?.addEventListener('submit', runInvestigation);
  app.querySelector('[data-hal-refresh]')?.addEventListener('click', refreshHal);
  app.querySelectorAll('[data-lane-jump]').forEach(button => button.addEventListener('click', () => { active = 'Website'; refreshHal(); }));
  app.querySelector('[data-zotero]')?.addEventListener('click', async () => { await syncZotero(); await reload('Zotero sync complete.'); });
  app.querySelectorAll('[data-import-reference]').forEach(button => button.addEventListener('click', async () => { const item = JSON.parse(button.dataset.importReference); await createRecord({type: 'reference', title: item.title, data: item}); await reload('Reference imported with Europe PMC provenance.'); }));
}

async function saveForm(event) {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const type = String(form.get('type'));
  const title = String(form.get('title') || '').trim();
  const data = Object.fromEntries([...form.entries()].filter(([key]) => !['type', 'title'].includes(key)).map(([key, value]) => [key, String(value).trim()]));
  await createRecord({id: newId(type), type, title, data});
  await reload(`${title} saved.`);
}
async function searchLiterature(event) { event.preventDefault(); const result = await discoverLiterature(String(new FormData(event.currentTarget).get('query'))); discovery = result.results; render(); }
async function runInvestigation(event) { event.preventDefault(); const form = new FormData(event.currentTarget); const result = await investigate({question: form.get('question'), mission_id: form.get('mission_id')}); await reload(result.message); active = 'Notebook'; render(); }
async function refreshHal() { hal = await readHalWebsiteStatus({config: halConfig}); render(); }
async function reload(message = '') { records = (await listRecords()).records; notice = message; render(); }

function bindHalForgeEvents() {
  const bus = globalThis.ForgeEvents || globalThis.forge?.events;
  if (!bus || typeof bus.on !== 'function') return;
  bus.on(halConfig.event, event => {
    hal = parseHalWebsiteStatusEvent(event, {config: halConfig});
    if (active === 'Website') render();
  });
}

async function boot() {
  try {
    session = await getSession();
    records = (await listRecords()).records;
    zotero = await zoteroStatus();
    const legacy = legacyMigrationRecords();
    if (!migrationComplete() && legacy.length) {
      for (const record of legacy) await createRecord(record);
      markMigrationComplete();
      records = (await listRecords()).records;
      notice = `${legacy.length} browser-local v0.1 records migrated to owner-scoped storage.`;
    }
  } catch (error) {
    notice = error.status === 401 ? 'Forge ID authentication is required. The API fails closed until the trusted proxy supplies identity.' : `Workbench unavailable: ${error.message}`;
  }
  bindHalForgeEvents();
  render();
}

boot();
