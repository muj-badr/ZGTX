/* ZGTX — Codex Client */
(() => {
  'use strict';

  const $ = s => document.querySelector(s);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const safeUrl = u => (/^https?:\/\//i.test(String(u || '').trim()) ? String(u).trim() : '');

  const IDEA_STAGES = ['Seed', 'Exploring', 'Developing', 'Proposal Ready', 'Active Research', 'Hold', 'Archived'];
  const PROJECT_STAGES = ['Active Research', 'Seed', 'Exploring', 'Developing', 'Proposal Ready', 'Hold', 'Archived'];
  const READING_SCOPES = [
    ['Abstract only', 'Abstract Only'],
    ['Targeted sections', 'Targeted Sections'],
    ['Full text', 'Full Text'],
    ['Full text + code', 'Full Text + Code'],
  ];
  const GATE_CYCLE = ['pending', 'in-progress', 'pass', 'fail', 'deferred'];
  const GATE_LABELS = { pending: 'Pending', 'in-progress': 'In Progress', pass: 'Pass', fail: 'Fail', deferred: 'Deferred' };

  let state = null;
  let activeMissionId = null;
  let activeTab = 'desk';
  let molIdx = 0;
  let receiptIdx = 0;
  let settingsPane = 'appearance';
  let theme = 'auto';
  let epmcResults = [];
  let chemblResults = [];
  const extraTabs = [];

  const SVG_MOLS = {
    CHEMBL1229517: `<svg class="mol-svg" viewBox="0 0 356 148" role="img" aria-label="Vemurafenib skeletal diagram"><g stroke="var(--ink)" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"><polygon points="94,54 120,39 146,54 146,84 120,99 94,84"/><polygon points="146,54 174,46 190,69 174,92 146,84"/><line x1="94" y1="69" x2="68" y2="69"/><polygon points="68,69 55,47 30,47 17,69 30,91 55,91"/><line x1="30" y1="47" x2="21" y2="33"/><line x1="190" y1="69" x2="216" y2="56"/><line x1="214" y1="56" x2="214" y2="34" stroke="var(--ruby)"/><line x1="218" y1="56" x2="218" y2="34" stroke="var(--ruby)"/><line x1="216" y1="56" x2="240" y2="69"/><polygon points="240,69 264,55 288,69 288,97 264,111 240,97"/><line x1="264" y1="55" x2="264" y2="41"/><line x1="264" y1="111" x2="264" y2="124"/><line x1="288" y1="83" x2="306" y2="83" stroke="var(--copper)"/><line x1="100" y1="58" x2="120" y2="47" stroke="var(--acc)"/><line x1="139" y1="58" x2="139" y2="80" stroke="var(--acc)"/><line x1="246" y1="73" x2="264" y2="62" stroke="var(--acc)"/><line x1="282" y1="73" x2="282" y2="93" stroke="var(--acc)"/></g><g font-family="IBM Plex Mono, monospace" font-size="11" font-weight="600"><text x="8" y="29" fill="var(--ok)">Cl</text><text x="212" y="28" fill="var(--ruby)">O</text><text x="260" y="36" fill="var(--acc)">F</text><text x="260" y="137" fill="var(--acc)">F</text><text x="310" y="87" fill="var(--copper)">SO2Pr</text><text x="158" y="108" fill="var(--acc)">NH</text></g></svg>`,
    CHEMBL2103875: `<svg class="mol-svg" viewBox="0 0 356 148" role="img" aria-label="Trametinib skeletal diagram"><g stroke="var(--ink)" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"><polygon points="106,48 136,34 166,48 166,82 136,96 106,82"/><polygon points="166,48 196,34 226,48 226,82 196,96 166,82"/><line x1="106" y1="65" x2="80" y2="65"/><polygon points="80,65 56,50 56,80"/><line x1="226" y1="65" x2="252" y2="65"/><polygon points="252,65 266,43 292,43 306,65 292,87 266,87"/><line x1="292" y1="43" x2="304" y2="30"/><line x1="292" y1="87" x2="304" y2="100"/><line x1="136" y1="96" x2="136" y2="120"/><line x1="136" y1="120" x2="164" y2="128"/><line x1="114" y1="53" x2="136" y2="42" stroke="var(--acc)"/><line x1="259" y1="65" x2="270" y2="49" stroke="var(--acc)"/><line x1="288" y1="49" x2="298" y2="65" stroke="var(--acc)"/></g><g font-family="IBM Plex Mono, monospace" font-size="11" font-weight="600"><text x="192" y="26" fill="var(--ruby)">O</text><text x="192" y="112" fill="var(--ruby)">O</text><text x="307" y="29" fill="var(--copper)">I</text><text x="307" y="109" fill="var(--acc)">F</text><text x="170" y="132" fill="var(--acc)">NHAc</text></g></svg>`,
    CHEMBL1232461: `<svg class="mol-svg" viewBox="0 0 356 148" role="img" aria-label="Dichloroacetate skeletal diagram"><g stroke="var(--ink)" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"><line x1="90" y1="44" x2="148" y2="76"/><line x1="90" y1="108" x2="148" y2="76"/><line x1="148" y1="76" x2="214" y2="76"/><line x1="214" y1="76" x2="246" y2="40" stroke="var(--ruby)"/><line x1="208" y1="72" x2="240" y2="36" stroke="var(--ruby)"/><line x1="214" y1="76" x2="256" y2="106"/></g><g font-family="IBM Plex Mono, monospace" font-size="14" font-weight="600"><text x="64" y="47" fill="var(--ok)">Cl</text><text x="64" y="114" fill="var(--ok)">Cl</text><text x="140" y="66" fill="var(--ink3)" font-size="11">CH</text><text x="250" y="40" fill="var(--ruby)">O</text><text x="261" y="113" fill="var(--ruby)">OH</text></g></svg>`
  };

  function genericMolSvg(item) {
    return `<svg class="mol-svg" viewBox="0 0 356 148" role="img" aria-label="${esc(item.compound)}">
      <polygon points="148,40 184,22 220,40 220,82 184,100 148,82" fill="none" stroke="var(--acc)" stroke-width="2"/>
      <text x="184" y="65" text-anchor="middle" fill="var(--ink)" font-family="IBM Plex Mono, monospace" font-size="13" font-weight="600">${esc(item.formula || item.chembl_id || item.compound)}</text>
      <text x="184" y="128" text-anchor="middle" fill="var(--ink3)" font-family="IBM Plex Mono, monospace" font-size="11">${esc(item.assay_id || 'ChEMBL')}</text>
    </svg>`;
  }

  function applyTheme(t) {
    theme = t;
    if (t === 'dark') document.documentElement.setAttribute('data-theme', 'dark');
    else if (t === 'light') document.documentElement.setAttribute('data-theme', 'light');
    else document.documentElement.removeAttribute('data-theme');
    try { localStorage.setItem('zgtx.theme', t); } catch {}
  }
  try { applyTheme(localStorage.getItem('zgtx.theme') || 'auto'); } catch {}

  const dateEl = $('#date');
  if (dateEl) dateEl.textContent = new Date().toLocaleDateString('en-CA', { weekday: 'long', month: 'long', day: 'numeric' });

  let toastTimer = null;
  function toast(msg) {
    const el = $('#toast');
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 3200);
  }

  async function api(url, opts) {
    const res = await fetch(url, Object.assign({ credentials: 'same-origin', cache: 'no-store' }, opts || {}));
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && data.login) { location.href = data.login; }
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    return data;
  }

  async function runAction(btn, fn) {
    if (btn) btn.disabled = true;
    try {
      await fn();
    } catch (err) {
      toast(err.message || 'Request failed');
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function onSubmit(formSel, fn) {
    const fm = $(formSel);
    fm?.addEventListener('submit', async e => {
      e.preventDefault();
      const btn = fm.querySelector('button[type="submit"]');
      await runAction(btn, () => fn(fm, btn));
    });
  }

  function computePkMetrics(value, units) {
    const num = Number(value);
    const u = String(units || '').trim();
    const factors = { pM: 1e-3, nM: 1, uM: 1e3, 'µM': 1e3, 'μM': 1e3, mM: 1e6, M: 1e9 };
    const factor = factors[u];
    if (!Number.isFinite(num) || num <= 0 || !factor) {
      return { pk_ceiling_ok: true, ruler_pct: 30 };
    }
    const nm = num * factor;
    const pct = Math.round(Math.max(4, Math.min(96, ((Math.log10(nm) + 1) / 8.7) * 100)));
    return { pk_ceiling_ok: nm <= 10000, ruler_pct: pct };
  }

  function registerTab(tab) {
    if (!tab || !tab.id || typeof tab.render !== 'function') return;
    const i = extraTabs.findIndex(t => t.id === tab.id);
    if (i >= 0) extraTabs[i] = tab; else extraTabs.push(tab);
    if (state) render();
  }
  window.ZGTX = { registerTab, api, esc, toast, showModal, closeModal, refresh: () => refresh() };

  async function loadMe() {
    try {
      const me = await api('/api/me');
      document.querySelectorAll('[data-zgtx-name]').forEach(el => { el.textContent = me.name || ''; });
      document.querySelectorAll('[data-zgtx-initial]').forEach(el => { el.textContent = (me.name || '?').trim().charAt(0).toUpperCase(); });
      const so = $('#miSignOut');
      if (so && me.logout) { so.href = me.logout; so.hidden = false; }
    } catch {}
  }

  async function refresh() {
    state = await api('/api/state');
    if (!activeMissionId || !state.missions.some(m => m.id === activeMissionId)) {
      activeMissionId = state.missions[0]?.id || null;
    }
    render();
  }

  const getM = () => state?.missions?.find(m => m.id === activeMissionId) || null;
  const missionPharma = m => (state?.pharmacology || []).filter(p => p.mission_id === m.id);
  const missionIntake = m => (state?.intake || []).filter(i => i.mission_id === m.id || !i.mission_id);

  function renderArtifacts(m) {
    const phList = missionPharma(m);
    const activeMol = Math.min(molIdx, Math.max(0, phList.length - 1));
    const ph = phList[activeMol];
    const revCount = m.claims.filter(c => c.review_status === 'owner_reviewed' && !c.stale).length;
    const unrevCount = m.claims.length - revCount;
    const tiltDeg = Math.max(-14, Math.min(14, (unrevCount - revCount) * 7));
    const runs = m.runs || [];
    const rec = runs[Math.min(receiptIdx, Math.max(0, runs.length - 1))];
    const recCls = !rec ? 'warn' : (rec.gate_status === 'PASS' ? 'pass' : (rec.gate_status.startsWith('FAIL') ? 'fail' : 'warn'));

    return `
      <section class="desk-stage${ph ? '' : ' desk-stage-2'}">
        ${ph ? `
        <article class="mol-slide">
          <div class="art-head">
            <h2>Pharmacology Slide</h2>
            <span class="mono" style="font-size:11.5px;color:var(--ink3)">${esc(ph.chembl_id || 'ChEMBL')}</span>
          </div>
          <div class="mol-switch" role="tablist" aria-label="Select Compound">
            ${phList.slice(0, 4).map((item, i) => `<button class="mol-btn ${i === activeMol ? 'active' : ''}" role="tab" aria-selected="${i === activeMol}" data-mol="${i}">${esc(item.compound)}</button>`).join('')}
          </div>
          <div class="mol-canvas">${SVG_MOLS[ph.chembl_id] || genericMolSvg(ph)}</div>
          <div class="ruler">
            <div style="display:flex;justify-content:space-between;font-size:12px;gap:8px;flex-wrap:wrap">
              <strong class="mono">${esc(ph.activity_type)} ${esc(ph.relation)} ${esc(ph.value)} ${esc(ph.units)}</strong>
              <span class="mono ${ph.pk_ceiling_ok ? 'st-ok' : 'st-fail'}">${ph.pk_ceiling_ok ? 'In Plasma Range' : 'Above PK Ceiling'}</span>
            </div>
            <div class="ruler-bar" aria-label="Log potency vs plasma ceiling">
              <div class="ruler-zone"></div>
              <div class="ruler-pin" style="left:${Math.max(4, Math.min(96, ph.ruler_pct || 30))}%;background:${ph.pk_ceiling_ok ? 'var(--acc)' : 'var(--ruby)'}"></div>
            </div>
            <div class="ruler-ticks mono"><span>0.1 nM</span><span>100 nM</span><span>10 µM (PK Cap)</span><span>50 mM</span></div>
            <span class="td-sub">${esc(ph.note || ph.target)}</span>
          </div>
        </article>` : ''}

        <article class="balance-card">
          <div class="art-head">
            <h2>Evidence Balance</h2>
            <span class="mono ${unrevCount === 0 ? 'st-ok' : 'st-warn'}">${revCount} Reviewed · ${unrevCount} Open</span>
          </div>
          <svg class="bal-svg" viewBox="0 0 360 154" role="img" aria-label="Analytical balance showing reviewed versus open claims">
            <line x1="180" y1="42" x2="180" y2="136" stroke="var(--ink)" stroke-width="2.5"/>
            <polygon points="154,136 206,136 196,144 164,144" fill="var(--ink)"/>
            <circle cx="180" cy="52" r="5" fill="var(--acc)"/>
            <g class="bal-beam" style="transform: rotate(${tiltDeg}deg)">
              <line x1="68" y1="52" x2="292" y2="52" stroke="var(--ink)" stroke-width="2.5" stroke-linecap="round"/>
              <line x1="78" y1="52" x2="58" y2="96" stroke="var(--ink3)" stroke-width="1.4"/>
              <line x1="78" y1="52" x2="98" y2="96" stroke="var(--ink3)" stroke-width="1.4"/>
              <path d="M 48 96 Q 78 112 108 96 Z" fill="var(--ok-soft)" stroke="var(--ok)" stroke-width="1.8"/>
              <text x="78" y="92" text-anchor="middle" fill="var(--ok)" font-size="12" font-weight="600" font-family="IBM Plex Mono, monospace">${revCount}</text>
              <text x="78" y="122" text-anchor="middle" fill="var(--ink2)" font-size="11" font-family="IBM Plex Sans, sans-serif">Reviewed</text>
              <line x1="282" y1="52" x2="262" y2="96" stroke="var(--ink3)" stroke-width="1.4"/>
              <line x1="282" y1="52" x2="302" y2="96" stroke="var(--ink3)" stroke-width="1.4"/>
              <path d="M 252 96 Q 282 112 312 96 Z" fill="var(--copper-soft)" stroke="var(--copper)" stroke-width="1.8"/>
              <text x="282" y="92" text-anchor="middle" fill="var(--copper)" font-size="12" font-weight="600" font-family="IBM Plex Mono, monospace">${unrevCount}</text>
              <text x="282" y="122" text-anchor="middle" fill="var(--ink2)" font-size="11" font-family="IBM Plex Sans, sans-serif">Unreviewed / Stale</text>
            </g>
          </svg>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button class="btn pri" id="btnAddClaimDesk">Add Claim</button>
            <button class="btn" id="btnFlagStaleDesk">Flag Source Updated</button>
          </div>
        </article>

        <article class="receipt-slip">
          <div class="rec-head mono">
            <strong>RUN RECEIPT</strong>
            <span>${rec ? esc(rec.id.toUpperCase()) : 'NONE YET'}</span>
          </div>
          ${rec ? `
            <div class="rec-lines mono">
              <div class="rec-row"><span>HOST</span><span>${esc(rec.host)}</span></div>
              <div class="rec-row"><span>SCRIPT</span><span>${esc(rec.script.split(' ')[0])}</span></div>
              <div class="rec-row"><span>COMMIT</span><span>${esc(rec.git_commit || 'local')}</span></div>
              <div class="rec-row"><span>ENV</span><span>${esc(rec.env_lock || 'py3')}</span></div>
              <div class="rec-row"><span>PEAK RAM</span><span>${esc(rec.peak_ram_mb)} MB</span></div>
              <div class="rec-row"><span>PROTO SHA</span><span>${esc((m.protocol_sha256 || '').slice(0, 10))}</span></div>
            </div>
            <div class="rec-verdict mono ${recCls}">GATE · ${esc(rec.gate_status)}</div>
            <p class="sub" style="font-size:12.5px">${esc(rec.summary)}</p>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              ${runs.length > 1 ? `<button class="btn ${recCls === 'fail' ? 'ruby' : ''}" id="btnNextReceipt">Next Receipt (${(receiptIdx % runs.length) + 1}/${runs.length})</button>` : ''}
            </div>
          ` : `<p class="sub">No runs recorded yet. Run <code>zgtx run ${esc(m.id)} -- &lt;command&gt;</code>.</p>`}
        </article>
      </section>
    `;
  }

  function reviewTag(x) {
    if (x.review_status === 'ai_suggestion') return `<span class="st-warn mono">Draft by ${esc(x.author)}</span>`;
    if (x.review_status === 'agent_entry') return `<span class="st-warn mono">Entered by ${esc(x.author)} · Not Reviewed</span>`;
    return '';
  }

  function renderTabBody(m) {
    if (activeTab === 'desk') {
      return `
        ${renderArtifacts(m)}
        <section class="two-col">
          <div>
            <div class="sec-head">
              <h2>Resume &amp; Feasibility Gates</h2>
              <button class="btn" id="btnAddDecision">Log Decision</button>
            </div>
            <div class="row-item">
              <div class="row-top"><strong>${esc(m.next_action || 'Set Next Step')}</strong><span class="st-ok mono">Next Step</span></div>
              <p class="sub">${esc(m.last_decision || 'No decision logged yet.')}</p>
            </div>
            ${m.gates.map(g => {
              const cls = g.state === 'pass' ? 'st-ok' : g.state === 'fail' ? 'st-fail' : g.state === 'in-progress' ? 'st-warn' : 'meta';
              const label = GATE_LABELS[g.state] || g.state;
              return `
              <div class="row-item">
                <div class="row-top">
                  <strong><span class="mono">${esc(g.code)}</span> · ${esc(g.name)}</strong>
                  <button class="btn gate-btn mono ${cls}" data-gate-code="${esc(g.code)}" data-gate-state="${esc(g.state)}" title="Cycle Gate Status">${esc(label)}</button>
                </div>
                <p class="sub">${esc(g.detail)}</p>
              </div>
            `;
            }).join('')}
          </div>
          <div>
            <div class="sec-head">
              <h2>Idea Incubator</h2>
              <button class="btn" id="btnAddIdea">New Idea</button>
            </div>
            ${m.ideas.length === 0 ? '<p class="sub">No ideas yet.</p>' : m.ideas.map(i => `
              <div class="row-item">
                <div class="row-top">
                  <strong>${esc(i.title)}</strong>
                  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                    <select class="mono" data-idea-stage="${esc(i.id)}" aria-label="Idea Stage" style="min-height:32px;padding:2px 8px;border-radius:7px;border:1px solid var(--edge);background:var(--sheet-2);font-size:12px">
                      ${IDEA_STAGES.map(st => `<option value="${esc(st)}" ${i.stage === st ? 'selected' : ''}>${esc(st)}</option>`).join('')}
                    </select>
                    <button class="btn" data-edit-idea="${esc(i.id)}">Edit</button>
                  </div>
                </div>
                <p class="sub">${esc(i.rationale)}${i.archive_reason ? ` — Archive Note: ${esc(i.archive_reason)}` : ''}</p>
              </div>
            `).join('')}
          </div>
        </section>
      `;
    }

    if (activeTab === 'claims') {
      const sources = m.sources || [];
      return `
        <section>
          <div class="sec-head">
            <h2>Claims, Counterpoints &amp; Provenance</h2>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button class="btn" id="btnFlagStaleTab">Flag Source Updated</button>
              <button class="btn pri" id="btnAddClaimTab">New Claim</button>
            </div>
          </div>
          ${m.claims.length === 0 ? '<p class="sub">No claims recorded yet.</p>' : m.claims.map(c => `
            <article class="row-item ${c.stale ? 'is-stale' : ''}">
              <div class="row-top">
                <strong style="font-family:var(--serif);font-size:19px;font-weight:500">${esc(c.statement)}</strong>
                <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                  ${reviewTag(c)}
                  ${c.review_status === 'ai_suggestion' || c.review_status === 'agent_entry'
                    ? `<button class="btn pri" data-promote="${esc(c.id)}">Approve</button>`
                    : '<span class="st-ok mono">Owner-Reviewed</span>'}
                  ${c.stale ? `<button class="btn" data-clear-stale="${esc(c.id)}">Mark Re-Checked</button>` : ''}
                  <button class="btn" data-edit-claim="${esc(c.id)}">Edit</button>
                </div>
              </div>
              <div class="meta">
                <span>${esc(c.category)}</span><span>·</span>
                <span>${esc(c.source_title || 'Unlinked Source')}</span><span>·</span>
                <span class="mono">${esc(c.reading_scope)}</span><span>·</span>
                <span>By ${esc(c.author)}</span>
                ${c.zotero_key ? `<a class="zlink mono" href="zotero://select/library/items/${esc(encodeURIComponent(c.zotero_key))}">Zotero:${esc(c.zotero_key)} ↗</a>` : ''}
                ${c.stale ? `<span class="st-fail mono">STALE: ${esc(c.stale_reason || 'Needs Review')}</span>` : ''}
              </div>
              <div class="two-col" style="gap:16px;padding-top:4px">
                <p class="sub"><strong>Counterpoint:</strong> ${esc(c.counterpoint || 'None recorded yet')}</p>
                <p class="sub"><strong>Limitations:</strong> ${esc(c.limitations || 'None recorded yet')}</p>
              </div>
            </article>
          `).join('')}
        </section>

        ${sources.length ? `
        <section style="margin-top:24px">
          <div class="sec-head">
            <h2>Sources (${sources.length})</h2>
          </div>
          ${sources.map(s => {
            const href = safeUrl(s.url);
            return `
            <div class="row-item">
              <div class="row-top">
                <strong>${esc(s.title)}</strong>
                <span class="mono meta">${esc(s.reading_scope || 'Abstract only')}</span>
              </div>
              <div class="meta">
                ${s.authors ? `<span>${esc(s.authors)}</span><span>·</span>` : ''}
                <span>${esc(s.venue || s.source_type || 'Source')}${s.year ? ` (${esc(s.year)})` : ''}</span>
                ${s.doi ? `<span>·</span><span class="mono">DOI: ${esc(s.doi)}</span>` : ''}
                ${s.pmid ? `<span>·</span><span class="mono">PMID: ${esc(s.pmid)}</span>` : ''}
                ${s.zotero_key ? `<a class="zlink mono" href="zotero://select/library/items/${esc(encodeURIComponent(s.zotero_key))}">Zotero:${esc(s.zotero_key)} ↗</a>` : ''}
                ${href ? `<a class="zlink" href="${esc(href)}" target="_blank" rel="noreferrer">Open ↗</a>` : ''}
              </div>
            </div>
          `;
          }).join('')}
        </section>` : ''}

        <section style="margin-top:24px">
          <div class="sec-head">
            <h2>Decision Log</h2>
            <button class="btn" id="btnAddDecision2">Log Decision</button>
          </div>
          ${m.decisions.length === 0 ? '<p class="sub">No decisions yet.</p>' : m.decisions.map(d => `
            <div class="row-item">
              <div class="row-top"><strong>${esc(d.title)}</strong>
                <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                  ${reviewTag(d)}
                  ${d.review_status === 'ai_suggestion' || d.review_status === 'agent_entry' ? `<button class="btn pri" data-approve-decision="${esc(d.id)}">Approve</button>` : ''}
                  <span class="mono meta">${esc(d.date)} · ${esc(d.author)}</span>
                </div>
              </div>
              <p class="sub">${esc(d.rationale)}</p>
              ${d.alternatives ? `<span class="td-sub">Alternatives: ${esc(d.alternatives)}</span>` : ''}
            </div>
          `).join('')}
        </section>

        <section style="margin-top:24px">
          <div class="sec-head"><h2>Europe PMC Live Lookup</h2><span class="mono meta">On-Demand Metadata</span></div>
          <form class="search-bar" id="epmcForm">
            <input id="epmcQ" placeholder="Search PMID, DOI, or Topic" aria-label="Search Europe PMC">
            <button class="btn pri" type="submit">Search Europe PMC</button>
          </form>
          ${epmcResults.map((r, i) => {
            const href = safeUrl(r.url);
            return `
            <div class="row-item">
              <div class="row-top">
                <strong>${esc(r.title)}</strong>
                <button class="btn" data-add-epmc="${i}">Add to Intake</button>
              </div>
              <div class="meta"><span>${esc(r.source_type)}</span><span>·</span><span>${esc(r.venue)} (${esc(r.year)})</span><span>·</span><span class="mono">${esc(r.doi || r.pmid)}</span>${href ? `<a class="zlink" href="${esc(href)}" target="_blank" rel="noreferrer">Open ↗</a>` : ''}</div>
            </div>
          `;
          }).join('')}
        </section>
      `;
    }

    if (activeTab === 'compute') {
      return `
        <section>
          <div class="sec-head"><h2>Run Receipts</h2><span class="mono meta">Recorded with <code>zgtx run</code></span></div>
          ${m.runs.length === 0 ? '<p class="sub">No runs recorded yet.</p>' : `
            <div class="tbl-wrap">
              <table class="data">
                <thead><tr><th>Run</th><th>Script</th><th>Commit / Env</th><th>Gate</th><th>Summary</th></tr></thead>
                <tbody>
                  ${m.runs.map(r => `
                    <tr>
                      <td class="mono">${esc(r.id)}<span class="td-sub">${esc((r.ran_at || '').replace('T', ' ').slice(0, 16))}</span></td>
                      <td class="mono">${esc(r.script)}<span class="td-sub">${esc(r.tool)} · ${esc(r.peak_ram_mb)} MB</span></td>
                      <td class="mono">${esc(r.git_commit)}<span class="td-sub">${esc(r.env_lock)}</span></td>
                      <td class="mono ${r.gate_status === 'PASS' ? 'st-ok' : r.gate_status.startsWith('FAIL') ? 'st-fail' : 'st-warn'}">${esc(r.gate_status)}</td>
                      <td>${esc(r.summary)}${(r.inputs || []).length ? `<span class="td-sub mono">In: ${r.inputs.map(esc).join(' · ')}</span>` : ''}<span class="td-sub mono">${(r.outputs || []).length ? 'Out: ' : ''}${(r.outputs || []).map(esc).join(' · ')}</span></td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          `}
        </section>

        <section style="margin-top:22px">
          <div class="sec-head"><h2>Datasets</h2><span class="mono meta">Raw files stay where they are; only hashes are stored</span></div>
          ${m.datasets.length === 0 ? '<p class="sub">No datasets registered.</p>' : `
            <div class="tbl-wrap">
              <table class="data">
                <thead><tr><th>Dataset</th><th>Hash / Commit</th><th>Biological Unit</th><th>License &amp; Boundary</th></tr></thead>
                <tbody>
                  ${m.datasets.map(ds => `
                    <tr>
                      <td><strong>${esc(ds.name)}</strong><span class="td-sub mono">${esc(ds.location)}</span></td>
                      <td class="mono">${esc(ds.sha256)}<span class="td-sub">${esc(ds.commit_ref)}</span></td>
                      <td>${esc(ds.biological_unit)}</td>
                      <td>${esc(ds.license_note)}<span class="td-sub">${esc(ds.warning)}</span></td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          `}
        </section>

        <section style="margin-top:22px">
          <div class="sec-head"><h2>ChEMBL Pharmacology Assays</h2><span class="mono meta">Units, assay ID &amp; organism preserved</span></div>
          <form class="search-bar" id="chemblForm">
            <input id="chemblQ" placeholder="Search Compound on Live ChEMBL" aria-label="Search ChEMBL">
            <button class="btn pri" type="submit">Query ChEMBL</button>
          </form>
          ${chemblResults.length ? `
            <div class="tbl-wrap" style="margin-bottom:16px">
              <table class="data">
                <thead><tr><th>Compound</th><th>Target &amp; Organism</th><th>Assay</th><th>Measurement</th><th></th></tr></thead>
                <tbody>
                  ${chemblResults.map((a, i) => `
                    <tr>
                      <td><strong>${esc(a.compound)}</strong><span class="td-sub mono">${esc(a.chembl_id)}</span></td>
                      <td>${esc(a.target)}<span class="td-sub">${esc(a.organism)}</span></td>
                      <td class="mono">${esc(a.assay_id)}</td>
                      <td class="mono st-ok">${esc(a.activity_type)} ${esc(a.relation)} ${esc(a.value)} ${esc(a.units)}</td>
                      <td><button class="btn" data-save-chembl="${i}">Save</button></td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          ` : ''}
          <div class="tbl-wrap">
            <table class="data">
              <thead><tr><th>Compound</th><th>Target &amp; Organism</th><th>Assay</th><th>Measurement</th><th>Note</th></tr></thead>
              <tbody>
                ${missionPharma(m).length ? missionPharma(m).map(p => `
                  <tr>
                    <td><strong>${esc(p.compound)}</strong><span class="td-sub mono">${esc(p.chembl_id)}</span></td>
                    <td>${esc(p.target)}<span class="td-sub">${esc(p.organism)}</span></td>
                    <td class="mono">${esc(p.assay_id)}<span class="td-sub">${esc(p.source_doc)}</span></td>
                    <td class="mono ${p.pk_ceiling_ok ? 'st-ok' : 'st-fail'}">${esc(p.activity_type)} ${esc(p.relation)} ${esc(p.value)} ${esc(p.units)}</td>
                    <td>${esc(p.note)}</td>
                  </tr>
                `).join('') : `<tr><td colspan="5" class="sub">No assays saved for this project yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </section>
      `;
    }

    if (activeTab === 'intake') {
      const visible = missionIntake(m).filter(i => i.state !== 'dismissed');
      return `
        <section>
          <div class="sec-head">
            <h2>Curated Intelligence</h2>
            <span class="mono meta">${visible.length} signals · ${(state.zotero?.count || 0)} Zotero items indexed</span>
          </div>
          ${visible.length === 0 ? '<p class="sub">Inbox clear.</p>' : visible.map(s => `
            <article class="row-item">
              <div class="row-top">
                <strong style="font-family:var(--serif);font-size:19px;font-weight:500">${esc(s.title)}</strong>
                <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
                  ${s.state === 'attached' ? '<span class="st-ok mono">Attached</span>' : `<button class="btn pri" data-sig-act="attached" data-sig-id="${esc(s.id)}">Attach</button>`}
                  <button class="btn" data-sig-act="held" data-sig-id="${esc(s.id)}">${s.state === 'held' ? 'Held' : 'Hold'}</button>
                  <button class="btn" data-sig-act="dismissed" data-sig-id="${esc(s.id)}">Dismiss</button>
                </div>
              </div>
              <div class="meta"><span>${s.mission_id ? esc(m.code) : 'Unassigned'}</span><span>·</span><span>${esc(s.kind)}</span><span>·</span><span>${esc(s.source)}</span><span>·</span><span>${esc(s.authors)}</span><span>·</span><span class="mono">${esc(s.id_ref)}</span>${s.zotero_key ? `<a class="zlink mono" href="zotero://select/library/items/${esc(encodeURIComponent(s.zotero_key))}">Zotero ↗</a>` : ''}</div>
              <p class="sub">${esc(s.summary)}</p>
            </article>
          `).join('')}
        </section>
      `;
    }

    const x = extraTabs.find(t => t.id === activeTab);
    return x ? x.render(state, m) : '';
  }

  function render() {
    const app = $('#app');
    if (!state || !state.missions || state.missions.length === 0) {
      app.innerHTML = `
        <div class="dossier" style="border-radius:16px">
          <header class="dos-head">
            <div><h1>ZGTX</h1><p>No research missions yet.</p></div>
            <button class="btn pri" id="btnFirstMission">New Mission</button>
          </header>
        </div>
      `;
      $('#btnFirstMission')?.addEventListener('click', openNewMissionModal);
      return;
    }

    const m = getM();
    const intakeNew = missionIntake(m).filter(i => i.state === 'new').length;
    const zCount = state.zotero?.count || 0;
    const syncAt = state.sync?.last_sync_at;
    const proLabel = `CLI Sync · ${syncAt ? String(syncAt).replace('T', ' ').slice(0, 16) : 'Not Yet'} · Zotero ${zCount}`;

    app.innerHTML = `
      <div class="folder-bar">
        <div class="folder-tabs">
          <div role="tablist" aria-label="Mission Folders" style="display:contents">
            ${state.missions.map(item => `
              <button class="ftab ${item.id === activeMissionId ? 'active' : ''}" role="tab" aria-selected="${item.id === activeMissionId}" data-mid="${esc(item.id)}">
                <span class="mono" style="font-size:11.5px;color:var(--ink3)">${esc(item.code)}</span>${esc(item.title)}
              </button>
            `).join('')}
          </div>
          <button class="ftab" id="btnAddMissionTab" aria-label="New Mission">+ Mission</button>
        </div>
        <div style="display:flex;gap:8px;align-items:center;padding-bottom:6px;flex-wrap:wrap">
          <span class="lock-clip mono">SHA ${esc((m.protocol_sha256 || '').slice(0, 10))}</span>
          <a class="btn" href="/api/missions/${esc(encodeURIComponent(m.id))}/export" download>Export RO-Crate</a>
          <button class="btn" id="btnOpenSettingsTop">Settings</button>
        </div>
      </div>

      <div class="dossier">
        <header class="dos-head">
          <div>
            <h1>${esc(m.title)}</h1>
            <p>${esc(m.question)}</p>
          </div>
          <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
            ${m.stage === 'Archived' ? '<span class="mono st-warn">Archived</span>' : ''}
            <span class="mono meta">${esc(proLabel)}</span>
            <button class="btn" id="btnEditProject">Edit Project</button>
          </div>
        </header>

        <nav class="sub-tabs" aria-label="Bench Sections">
          <div class="tabs" role="tablist" aria-label="Bench Sections">
            <button class="tab ${activeTab === 'desk' ? 'active' : ''}" role="tab" aria-selected="${activeTab === 'desk'}" data-tab="desk">Codex Desk</button>
            <button class="tab ${activeTab === 'claims' ? 'active' : ''}" role="tab" aria-selected="${activeTab === 'claims'}" data-tab="claims">Claims (${m.claims.length})</button>
            <button class="tab ${activeTab === 'compute' ? 'active' : ''}" role="tab" aria-selected="${activeTab === 'compute'}" data-tab="compute">Runs &amp; Data</button>
            <button class="tab ${activeTab === 'intake' ? 'active' : ''}" role="tab" aria-selected="${activeTab === 'intake'}" data-tab="intake">Intake (${intakeNew})</button>
            ${extraTabs.map(t => `<button class="tab ${activeTab === t.id ? 'active' : ''}" role="tab" aria-selected="${activeTab === t.id}" data-tab="${esc(t.id)}">${esc(t.label || t.id)}</button>`).join('')}
          </div>
        </nav>

        ${renderTabBody(m)}
      </div>
    `;

    wireEvents(m);
    const x = extraTabs.find(t => t.id === activeTab);
    if (x && typeof x.wire === 'function') { try { x.wire(state, m); } catch (e) { console.error(e); } }
  }

  function wireEvents(m) {
    document.querySelectorAll('[data-mid]').forEach(b => b.addEventListener('click', () => {
      activeMissionId = b.dataset.mid;
      molIdx = 0;
      receiptIdx = 0;
      epmcResults = [];
      chemblResults = [];
      render();
    }));
    document.querySelectorAll('[data-tab]').forEach(b => b.addEventListener('click', () => {
      activeTab = b.dataset.tab;
      render();
    }));
    document.querySelectorAll('[data-mol]').forEach(b => b.addEventListener('click', () => {
      molIdx = Number(b.dataset.mol);
      render();
    }));
    $('#btnAddMissionTab')?.addEventListener('click', openNewMissionModal);
    $('#btnEditProject')?.addEventListener('click', () => openEditProjectModal(m));
    $('#btnOpenSettingsTop')?.addEventListener('click', () => openSettings('appearance'));
    $('#btnNextReceipt')?.addEventListener('click', () => {
      receiptIdx = (receiptIdx + 1) % Math.max(1, m.runs.length);
      render();
    });
    $('#btnAddIdea')?.addEventListener('click', () => openNewIdeaModal(m));
    $('#btnAddClaimDesk')?.addEventListener('click', () => openNewClaimModal(m));
    $('#btnAddClaimTab')?.addEventListener('click', () => openNewClaimModal(m));
    $('#btnAddDecision')?.addEventListener('click', () => openNewDecisionModal(m));
    $('#btnAddDecision2')?.addEventListener('click', () => openNewDecisionModal(m));

    const flagStale = b => runAction(b, async () => {
      await api(`/api/missions/${encodeURIComponent(m.id)}/flag-stale`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: 'Source or dataset updated — re-verify dependent claims' }),
      });
      toast('Dependent claims flagged Needs Review');
      await refresh();
    });
    $('#btnFlagStaleDesk')?.addEventListener('click', e => flagStale(e.currentTarget));
    $('#btnFlagStaleTab')?.addEventListener('click', e => flagStale(e.currentTarget));

    document.querySelectorAll('[data-gate-code]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      const idx = GATE_CYCLE.indexOf(b.dataset.gateState);
      const next = GATE_CYCLE[(idx + 1) % GATE_CYCLE.length];
      await api(`/api/missions/${encodeURIComponent(m.id)}/gates/${encodeURIComponent(b.dataset.gateCode)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ state: next }),
      });
      toast(`Gate ${b.dataset.gateCode}: ${GATE_LABELS[next] || next}`);
      await refresh();
    })));

    document.querySelectorAll('[data-idea-stage]').forEach(sel => sel.addEventListener('change', () => runAction(sel, async () => {
      await api(`/api/ideas/${encodeURIComponent(sel.dataset.ideaStage)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ stage: sel.value }),
      });
      toast(`Idea moved to ${sel.value}`);
      await refresh();
    })));

    document.querySelectorAll('[data-edit-idea]').forEach(b => b.addEventListener('click', () => {
      const idea = (m.ideas || []).find(i => i.id === b.dataset.editIdea);
      if (idea) openEditIdeaModal(idea);
    }));

    document.querySelectorAll('[data-edit-claim]').forEach(b => b.addEventListener('click', () => {
      const claim = (m.claims || []).find(c => c.id === b.dataset.editClaim);
      if (claim) openEditClaimModal(claim);
    }));

    document.querySelectorAll('[data-promote]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      await api(`/api/claims/${encodeURIComponent(b.dataset.promote)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ review_status: 'owner_reviewed' }),
      });
      toast('Claim approved');
      await refresh();
    })));

    document.querySelectorAll('[data-approve-decision]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      await api(`/api/decisions/${encodeURIComponent(b.dataset.approveDecision)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ review_status: 'owner_reviewed' }),
      });
      toast('Decision approved');
      await refresh();
    })));

    document.querySelectorAll('[data-clear-stale]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      await api(`/api/claims/${encodeURIComponent(b.dataset.clearStale)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ stale: false, stale_reason: '' }),
      });
      toast('Claim marked re-checked');
      await refresh();
    })));

    document.querySelectorAll('[data-sig-act]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      const sig = (state.intake || []).find(i => i.id === b.dataset.sigId);
      const act = b.dataset.sigAct;
      const body = act === 'attached' || sig?.mission_id ? { state: act, mission_id: m.id } : { state: act };
      await api(`/api/intake/${encodeURIComponent(b.dataset.sigId)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      toast(`Signal ${act}`);
      await refresh();
    })));

    onSubmit('#epmcForm', async fm => {
      const q = $('#epmcQ').value.trim();
      if (!q) return;
      const res = await api(`/api/lookup/europepmc?q=${encodeURIComponent(q)}`);
      epmcResults = res.results || [];
      render();
    });
    document.querySelectorAll('[data-add-epmc]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      const r = epmcResults[Number(b.dataset.addEpmc)];
      if (!r) return;
      await api('/api/intake', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mission_id: m.id, kind: r.source_type === 'preprint' ? 'Preprint' : 'Paper',
          source: `${r.venue || 'Europe PMC'} · ${r.year}`, title: r.title, authors: r.authors,
          id_ref: r.doi ? `DOI: ${r.doi}` : `PMID: ${r.pmid}`, summary: r.url || 'Imported from Europe PMC',
        }),
      });
      toast('Added to Intake');
      await refresh();
    })));

    onSubmit('#chemblForm', async fm => {
      const q = $('#chemblQ').value.trim();
      if (!q) return;
      const res = await api(`/api/lookup/chembl?q=${encodeURIComponent(q)}`);
      chemblResults = res.activities || [];
      render();
    });
    document.querySelectorAll('[data-save-chembl]').forEach(b => b.addEventListener('click', () => runAction(b, async () => {
      const a = chemblResults[Number(b.dataset.saveChembl)];
      if (!a) return;
      const pk = computePkMetrics(a.value, a.units);
      await api('/api/pharmacology', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mission_id: m.id, compound: a.compound, formula: a.formula, chembl_id: a.chembl_id,
          target: a.target, organism: a.organism, assay_id: a.assay_id, activity_type: a.activity_type,
          relation: a.relation, value: a.value, units: a.units, source_doc: a.source_doc,
          pk_ceiling_ok: pk.pk_ceiling_ok, ruler_pct: pk.ruler_pct,
          note: a.assay_description || 'Saved from live ChEMBL lookup',
        }),
      });
      toast('Assay saved to bench');
      await refresh();
    })));
  }

  /* Centered Modals */
  function showModal(title, html, narrow = false) {
    $('#modalTitle').textContent = title;
    $('#modalBox').classList.toggle('narrow', narrow);
    $('#modalContent').innerHTML = html;
    $('#modalBackdrop').hidden = false;
  }
  function closeModal() { $('#modalBackdrop').hidden = true; }

  async function openSettings(pane = 'appearance') {
    settingsPane = pane;
    const m = getM();
    let manifestText = '';
    if (pane === 'export' && m) {
      try { manifestText = JSON.stringify(await api(`/api/missions/${encodeURIComponent(m.id)}/rocrate-manifest`), null, 2); }
      catch { manifestText = '{}'; }
    }
    const bodyHtml = settingsPane === 'appearance' ? `
      <div class="set-row">
        <span>Theme</span>
        <div class="seg" role="radiogroup" aria-label="Theme">
          ${['auto', 'light', 'dark'].map(t => `<button class="${theme === t ? 'active' : ''}" role="radio" aria-checked="${theme === t}" data-set-theme="${t}">${t[0].toUpperCase() + t.slice(1)}</button>`).join('')}
        </div>
      </div>
      <div class="set-row"><span>Version</span><span class="mono">v${esc(state?.version || '')} (${esc(state?.commit || 'source')})</span></div>
      ${m ? `<div class="set-row"><div><strong>Agent Entries</strong><span class="td-sub mono">${esc(m.code)}</span></div>
        <select id="setAgentEntries" aria-label="Agent Entries" style="min-height:32px;padding:2px 8px;border-radius:7px;border:1px solid var(--edge);background:var(--sheet-2);font-size:12px">
          ${m.agent_entries ? '' : '<option value="" selected disabled>Not Set</option>'}
          <option value="review" ${m.agent_entries === 'review' ? 'selected' : ''}>Review First</option>
          <option value="direct" ${m.agent_entries === 'direct' ? 'selected' : ''}>Go Straight In</option>
        </select></div>` : ''}
    ` : settingsPane === 'connections' ? `
      <div class="set-row"><div><strong>CLI Sync</strong><span class="td-sub mono">${esc(state?.sync?.last_sync_at || 'Not Synced Yet')}</span></div><span class="mono ${state?.sync?.last_sync_at ? 'st-ok' : 'meta'}">${state?.sync?.last_sync_at ? 'Connected' : 'Waiting'}</span></div>
      <div class="set-row"><div><strong>Zotero (Read-Only Index)</strong><span class="td-sub mono">${state?.zotero?.count || 0} items in the Zotero index</span></div><span class="mono ${(state?.zotero?.count || 0) > 0 ? 'st-ok' : 'meta'}">${(state?.zotero?.count || 0) > 0 ? 'Synced' : 'Empty'}</span></div>
      <div class="set-row"><div><strong>Europe PMC &amp; ChEMBL</strong><span class="td-sub mono">On-Demand Public REST</span></div><span class="mono st-ok">Ready</span></div>
    ` : `
      <div class="set-row"><strong>${m ? esc(m.code) : 'Mission'} RO-Crate 1.1</strong>${m ? `<a class="btn pri" href="/api/missions/${esc(encodeURIComponent(m.id))}/export" download>Download ZIP</a>` : ''}</div>
      <pre class="code-box mono">${esc(manifestText)}</pre>
    `;

    showModal('Settings', `
      <div class="modal-body">
        <div class="modal-nav" role="tablist" aria-label="Settings Sections">
          <button class="${settingsPane === 'appearance' ? 'active' : ''}" role="tab" aria-selected="${settingsPane === 'appearance'}" data-spane="appearance">Appearance</button>
          <button class="${settingsPane === 'connections' ? 'active' : ''}" role="tab" aria-selected="${settingsPane === 'connections'}" data-spane="connections">Connections</button>
          <button class="${settingsPane === 'export' ? 'active' : ''}" role="tab" aria-selected="${settingsPane === 'export'}" data-spane="export">RO-Crate Export</button>
        </div>
        <div class="modal-pane">${bodyHtml}</div>
      </div>
    `, false);

    $('#setAgentEntries')?.addEventListener('change', e => runAction(e.target, async () => {
      await api(`/api/missions/${encodeURIComponent(m.id)}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_entries: e.target.value }),
      });
      toast('Agent entries updated');
      await refresh();
    }));
    document.querySelectorAll('[data-spane]').forEach(b => b.addEventListener('click', () => openSettings(b.dataset.spane)));
    document.querySelectorAll('[data-set-theme]').forEach(b => b.addEventListener('click', () => {
      applyTheme(b.dataset.setTheme);
      openSettings('appearance');
    }));
  }

  function openNewMissionModal() {
    showModal('New Mission', `
      <form class="form-pad" id="fmMission">
        <div class="field"><label for="mTitle">Title</label><input id="mTitle" required></div>
        <div class="field"><label for="mQ">Research Question</label><textarea id="mQ" required></textarea></div>
        <div class="field"><label for="mNext">Next Action</label><input id="mNext"></div>
        <div class="field"><label for="mAgent">Agent Entries</label>
          <select id="mAgent"><option value="" selected disabled>Choose…</option>
            <option value="review">Review first (agents' entries wait as drafts)</option>
            <option value="direct">Go straight in (marked with the agent's name)</option></select>
          <p class="sub st-fail" id="mAgentErr" hidden>Choose how agent entries are handled.</p></div>
        <div class="form-foot"><button class="btn pri" type="submit">Create Mission</button></div>
      </form>
    `, true);
    onSubmit('#fmMission', async () => {
      if (!$('#mAgent').value) { $('#mAgentErr').hidden = false; return; }
      const created = await api('/api/missions', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: $('#mTitle').value, question: $('#mQ').value, next_action: $('#mNext').value, agent_entries: $('#mAgent').value }),
      });
      activeMissionId = created.id;
      molIdx = 0;
      receiptIdx = 0;
      epmcResults = [];
      chemblResults = [];
      closeModal();
      toast('Mission created');
      await refresh();
    });
  }

  function openEditProjectModal(m) {
    const stages = PROJECT_STAGES.includes(m.stage) ? PROJECT_STAGES : [m.stage, ...PROJECT_STAGES];
    showModal('Edit Project', `
      <form class="form-pad" id="fmEditProject">
        <div class="field"><label for="epTitle">Title</label><input id="epTitle" value="${esc(m.title)}" required></div>
        <div class="field"><label for="epQuestion">Question</label><textarea id="epQuestion">${esc(m.question)}</textarea></div>
        <div class="field"><label for="epStage">Stage</label>
          <select id="epStage">${stages.map(st => `<option value="${esc(st)}" ${m.stage === st ? 'selected' : ''}>${esc(st)}</option>`).join('')}</select></div>
        <div class="field"><label for="epNext">Next Action</label><input id="epNext" value="${esc(m.next_action)}"></div>
        <div class="field"><label for="epProtoNote">Protocol Note</label><textarea id="epProtoNote">${esc(m.protocol_note)}</textarea></div>
        <div class="form-foot"><button class="btn pri" type="submit">Save Project</button></div>
      </form>
    `, true);
    onSubmit('#fmEditProject', async () => {
      await api(`/api/missions/${encodeURIComponent(m.id)}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: $('#epTitle').value, question: $('#epQuestion').value, stage: $('#epStage').value,
          next_action: $('#epNext').value, protocol_note: $('#epProtoNote').value,
        }),
      });
      closeModal();
      toast('Project updated');
      await refresh();
    });
  }

  function openNewIdeaModal(m) {
    showModal('New Idea', `
      <form class="form-pad" id="fmIdea">
        <div class="field"><label for="iTitle">Idea Statement</label><input id="iTitle" required></div>
        <div class="field"><label for="iStage">Stage</label><select id="iStage">${IDEA_STAGES.slice(0, 5).map(st => `<option>${esc(st)}</option>`).join('')}</select></div>
        <div class="field"><label for="iRat">Rationale</label><textarea id="iRat"></textarea></div>
        <div class="form-foot"><button class="btn pri" type="submit">Save Idea</button></div>
      </form>
    `, true);
    onSubmit('#fmIdea', async () => {
      await api(`/api/missions/${encodeURIComponent(m.id)}/ideas`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: $('#iTitle').value, stage: $('#iStage').value, rationale: $('#iRat').value }),
      });
      closeModal();
      toast('Idea saved');
      await refresh();
    });
  }

  function openEditIdeaModal(idea) {
    const stages = IDEA_STAGES.includes(idea.stage) ? IDEA_STAGES : [idea.stage, ...IDEA_STAGES];
    showModal('Edit Idea', `
      <form class="form-pad" id="fmEditIdea">
        <div class="field"><label for="eiTitle">Idea Statement</label><input id="eiTitle" value="${esc(idea.title)}" required></div>
        <div class="field"><label for="eiStage">Stage</label><select id="eiStage">${stages.map(st => `<option value="${esc(st)}" ${idea.stage === st ? 'selected' : ''}>${esc(st)}</option>`).join('')}</select></div>
        <div class="field"><label for="eiRat">Rationale</label><textarea id="eiRat">${esc(idea.rationale)}</textarea></div>
        <div class="field"><label for="eiArch">Archive Note</label><input id="eiArch" value="${esc(idea.archive_reason)}"></div>
        <div class="form-foot"><button class="btn pri" type="submit">Save Idea</button></div>
      </form>
    `, true);
    onSubmit('#fmEditIdea', async () => {
      await api(`/api/ideas/${encodeURIComponent(idea.id)}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: $('#eiTitle').value, stage: $('#eiStage').value,
          rationale: $('#eiRat').value, archive_reason: $('#eiArch').value,
        }),
      });
      closeModal();
      toast('Idea updated');
      await refresh();
    });
  }

  function openNewClaimModal(m) {
    showModal('New Claim', `
      <form class="form-pad" id="fmClaim">
        <div class="field"><label for="cStmt">Claim Statement</label><textarea id="cStmt" required></textarea></div>
        <div class="field"><label for="cSrc">Source Title / URL / DOI</label><input id="cSrc" required></div>
        <div class="field"><label for="cZot">Zotero Item Key</label><input id="cZot" placeholder="e.g. ABCD1234"></div>
        <div class="field"><label for="cScope">Reading Scope</label><select id="cScope">${READING_SCOPES.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join('')}</select></div>
        <div class="field"><label for="cCtr">Counterpoint</label><textarea id="cCtr" required></textarea></div>
        <div class="field"><label for="cLim">Limitations</label><textarea id="cLim"></textarea></div>
        <div class="form-foot"><button class="btn pri" type="submit">Record Claim</button></div>
      </form>
    `, true);
    onSubmit('#fmClaim', async () => {
      await api(`/api/missions/${encodeURIComponent(m.id)}/claims`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          statement: $('#cStmt').value, source_title: $('#cSrc').value, zotero_key: $('#cZot').value,
          reading_scope: $('#cScope').value, counterpoint: $('#cCtr').value, limitations: $('#cLim').value,
        }),
      });
      closeModal();
      toast('Claim recorded');
      await refresh();
    });
  }

  function openEditClaimModal(c) {
    const hasScope = READING_SCOPES.some(([v]) => v === c.reading_scope);
    const scopes = hasScope ? READING_SCOPES : [[c.reading_scope, c.reading_scope], ...READING_SCOPES];
    showModal('Edit Claim', `
      <form class="form-pad" id="fmEditClaim">
        <div class="field"><label for="ecStmt">Claim Statement</label><textarea id="ecStmt" required>${esc(c.statement)}</textarea></div>
        <div class="field"><label for="ecCat">Category</label><input id="ecCat" value="${esc(c.category)}"></div>
        <div class="field"><label for="ecSrc">Source Title / URL / DOI</label><input id="ecSrc" value="${esc(c.source_title)}"></div>
        <div class="field"><label for="ecZot">Zotero Item Key</label><input id="ecZot" value="${esc(c.zotero_key)}" placeholder="e.g. ABCD1234"></div>
        <div class="field"><label for="ecScope">Reading Scope</label><select id="ecScope">${scopes.map(([v, l]) => `<option value="${esc(v)}" ${c.reading_scope === v ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></div>
        <div class="field"><label for="ecCtr">Counterpoint</label><textarea id="ecCtr">${esc(c.counterpoint)}</textarea></div>
        <div class="field"><label for="ecLim">Limitations</label><textarea id="ecLim">${esc(c.limitations)}</textarea></div>
        <div class="form-foot"><button class="btn pri" type="submit">Save Claim</button></div>
      </form>
    `, true);
    onSubmit('#fmEditClaim', async () => {
      await api(`/api/claims/${encodeURIComponent(c.id)}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          statement: $('#ecStmt').value, category: $('#ecCat').value, source_title: $('#ecSrc').value,
          zotero_key: $('#ecZot').value, reading_scope: $('#ecScope').value,
          counterpoint: $('#ecCtr').value, limitations: $('#ecLim').value,
        }),
      });
      closeModal();
      toast('Claim updated');
      await refresh();
    });
  }

  function openNewDecisionModal(m) {
    showModal('Log Decision', `
      <form class="form-pad" id="fmDec">
        <div class="field"><label for="dTitle">Decision</label><input id="dTitle" required></div>
        <div class="field"><label for="dAlt">Alternatives Considered</label><input id="dAlt"></div>
        <div class="field"><label for="dRat">Rationale</label><textarea id="dRat" required></textarea></div>
        <div class="field"><label for="dNext">Next Step</label><input id="dNext"></div>
        <div class="form-foot"><button class="btn pri" type="submit">Record Decision</button></div>
      </form>
    `, true);
    onSubmit('#fmDec', async () => {
      await api(`/api/missions/${encodeURIComponent(m.id)}/decisions`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: $('#dTitle').value, alternatives: $('#dAlt').value, rationale: $('#dRat').value, next_step: $('#dNext').value }),
      });
      closeModal();
      toast('Decision recorded');
      await refresh();
    });
  }

  /* Header & Account Menu wiring (never intercepts sigil SVG for Lens!) */
  $('#appHomeLink').addEventListener('click', e => {
    if (e.target.closest('svg')) return;
    e.preventDefault();
    activeTab = 'desk';
    render();
  });
  const accMenu = $('#accMenu');
  function closeAccMenu() {
    accMenu.hidden = true;
    $('#meBtn').setAttribute('aria-expanded', 'false');
  }
  $('#meBtn').addEventListener('click', () => {
    const open = accMenu.hidden;
    accMenu.hidden = !open;
    $('#meBtn').setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('click', e => {
    if (!accMenu.hidden && !e.target.closest('#accMenu') && !e.target.closest('#meBtn')) {
      closeAccMenu();
    }
  });
  $('#miNewMission').addEventListener('click', () => { closeAccMenu(); openNewMissionModal(); });
  $('#miExport').addEventListener('click', () => { closeAccMenu(); openSettings('export'); });
  $('#miSettings').addEventListener('click', () => { closeAccMenu(); openSettings('appearance'); });
  $('#closeModal').addEventListener('click', closeModal);
  $('#modalBackdrop').addEventListener('click', e => { if (e.target.id === 'modalBackdrop') closeModal(); });
  addEventListener('keydown', e => { if (e.key === 'Escape') { closeModal(); closeAccMenu(); } });

  // Start after deferred add-on scripts have registered their tabs.
  const boot = () => {
    loadMe();
    refresh().catch(err => {
      $('#app').innerHTML = `<div class="dossier" style="border-radius:16px"><p class="sub">${esc(err.message)}</p></div>`;
    });
  };
  if (document.readyState === 'complete') boot(); else document.addEventListener('DOMContentLoaded', boot);
})();
