import {createServer} from 'node:http';
import {randomUUID} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {extname, join, normalize} from 'node:path';

import {deleteRecord, getRecord, listRecords, openDatabase, putRecord, RECORD_TYPES} from './database.js';

const USER_HEADER = String(process.env.ZGTX_FORGE_USER_HEADER || 'x-forge-user-id').toLowerCase();
const USER_PATTERN = /^[a-zA-Z0-9._:@/-]{1,160}$/;
const MAX_BODY = 1_000_000;

export function createZgtxServer({db = openDatabase(), staticDir = './dist', fetchImpl = globalThis.fetch} = {}) {
  return createServer(async (request, response) => {
    try {
      const url = new URL(request.url || '/', 'http://zgtx.local');
      if (url.pathname === '/api/health') return json(response, 200, {status: 'ok', app_id: 'zgtx'});
      if (url.pathname.startsWith('/api/')) return await api(request, response, url, db, fetchImpl);
      return await staticFile(response, url.pathname, staticDir);
    } catch (error) {
      return json(response, error.status || 500, {error: error.status ? error.message : 'internal_error'});
    }
  });
}

async function api(request, response, url, db, fetchImpl) {
  const ownerId = trustedOwner(request);
  if (!ownerId) return json(response, 401, {error: 'forge_identity_required'});

  if (url.pathname === '/api/session' && request.method === 'GET') {
    return json(response, 200, {authenticated: true, forge_user_id: ownerId});
  }
  if (url.pathname === '/api/discovery' && request.method === 'GET') {
    return discovery(response, url, fetchImpl);
  }
  if (url.pathname === '/api/zotero/status' && request.method === 'GET') {
    return json(response, 200, {
      configured: Boolean(process.env.ZOTERO_LIBRARY_ID && process.env.ZOTERO_API_KEY),
      message: process.env.ZOTERO_LIBRARY_ID && process.env.ZOTERO_API_KEY
        ? 'Zotero server adapter configured. Sync runs only when requested.'
        : 'Zotero is disconnected. Configure server-side ZOTERO_LIBRARY_ID and ZOTERO_API_KEY.',
    });
  }
  if (url.pathname === '/api/zotero/sync' && request.method === 'POST') {
    return zoteroSync(response, db, ownerId, fetchImpl);
  }
  if (url.pathname === '/api/agent/investigate' && request.method === 'POST') {
    const body = await readJson(request);
    return investigation(response, db, ownerId, body, fetchImpl);
  }

  const match = url.pathname.match(/^\/api\/records(?:\/([^/]+))?$/);
  if (!match) return json(response, 404, {error: 'not_found'});
  const id = match[1] ? decodeURIComponent(match[1]) : null;

  if (request.method === 'GET' && !id) {
    const type = url.searchParams.get('type');
    if (type && !RECORD_TYPES.has(type)) return json(response, 400, {error: 'invalid_record_type'});
    return json(response, 200, {records: listRecords(db, ownerId, type)});
  }
  if (request.method === 'GET' && id) {
    const record = getRecord(db, ownerId, id);
    return record ? json(response, 200, {record}) : json(response, 404, {error: 'not_found'});
  }
  if ((request.method === 'POST' && !id) || (request.method === 'PUT' && id)) {
    const body = await readJson(request);
    const type = String(body.type || '');
    if (!RECORD_TYPES.has(type)) return json(response, 400, {error: 'invalid_record_type'});
    const recordId = id || String(body.id || randomUUID());
    if (!USER_PATTERN.test(recordId)) return json(response, 400, {error: 'invalid_record_id'});
    const record = putRecord(db, ownerId, {id: recordId, type, title: body.title, data: body.data});
    return json(response, request.method === 'POST' ? 201 : 200, {record});
  }
  if (request.method === 'DELETE' && id) {
    return json(response, deleteRecord(db, ownerId, id) ? 200 : 404, {deleted: true});
  }
  return json(response, 405, {error: 'method_not_allowed'});
}

function trustedOwner(request) {
  const value = request.headers[USER_HEADER];
  return typeof value === 'string' && USER_PATTERN.test(value) ? value : null;
}

async function discovery(response, url, fetchImpl) {
  const query = String(url.searchParams.get('q') || '').trim();
  if (query.length < 3) return json(response, 400, {error: 'query_too_short'});
  if (typeof fetchImpl !== 'function') return json(response, 503, {error: 'discovery_unavailable'});
  const endpoint = new URL('https://www.ebi.ac.uk/europepmc/webservices/rest/search');
  endpoint.searchParams.set('query', query);
  endpoint.searchParams.set('format', 'json');
  endpoint.searchParams.set('pageSize', '8');
  const upstream = await fetchImpl(endpoint, {headers: {'user-agent': 'Forge-ZGTX/0.2'}});
  if (!upstream.ok) return json(response, 502, {error: 'literature_source_error', source: 'Europe PMC'});
  const payload = await upstream.json();
  const results = (payload?.resultList?.result || []).map(item => ({
    id: item.pmid ? `pmid:${item.pmid}` : item.pmcid ? `pmc:${item.pmcid}` : item.id,
    title: item.title || 'Untitled reference',
    authors: item.authorString || '',
    journal: item.journalTitle || '',
    published: item.firstPublicationDate || item.pubYear || '',
    doi: item.doi || '',
    url: item.pmid ? `https://pubmed.ncbi.nlm.nih.gov/${item.pmid}/` : item.pmcid ? `https://europepmc.org/article/MED/${item.pmcid}` : '',
    source: 'Europe PMC',
  }));
  return json(response, 200, {source: 'Europe PMC', retrieved_at: new Date().toISOString(), results});
}

async function zoteroSync(response, db, ownerId, fetchImpl) {
  const libraryId = process.env.ZOTERO_LIBRARY_ID;
  const apiKey = process.env.ZOTERO_API_KEY;
  const libraryType = process.env.ZOTERO_LIBRARY_TYPE === 'group' ? 'groups' : 'users';
  if (!libraryId || !apiKey) return json(response, 409, {error: 'zotero_not_configured'});
  const upstream = await fetchImpl(`https://api.zotero.org/${libraryType}/${encodeURIComponent(libraryId)}/items/top?format=json&limit=50`, {
    headers: {'Zotero-API-Key': apiKey, 'Zotero-API-Version': '3'},
  });
  if (!upstream.ok) return json(response, 502, {error: 'zotero_sync_failed'});
  const items = await upstream.json();
  let imported = 0;
  for (const item of items) {
    const data = item.data || {};
    if (!data.title) continue;
    putRecord(db, ownerId, {
      id: `zotero-${item.key}`,
      type: 'reference',
      title: data.title,
      data: {
        source: 'Zotero',
        source_id: item.key,
        item_type: data.itemType,
        creators: data.creators || [],
        publication: data.publicationTitle || '',
        date: data.date || '',
        doi: data.DOI || '',
        url: data.url || '',
      },
    });
    imported += 1;
  }
  return json(response, 200, {imported, source: 'Zotero', synced_at: new Date().toISOString()});
}

async function investigation(response, db, ownerId, body, fetchImpl) {
  const question = String(body.question || '').trim();
  const missionId = String(body.mission_id || '').trim();
  if (question.length < 5) return json(response, 400, {error: 'question_too_short'});
  const capture = {body: null, status: 200};
  await discovery({
    writeHead(status) { capture.status = status; },
    end(value) { capture.body = value; },
  }, new URL(`http://local/?q=${encodeURIComponent(question)}`), fetchImpl);
  const found = capture.body ? JSON.parse(capture.body) : null;
  if (capture.status !== 200) return json(response, capture.status, found);
  const references = found.results.slice(0, 5);
  const note = putRecord(db, ownerId, {
    id: randomUUID(),
    type: 'note',
    title: `Investigation: ${question}`,
    data: {
      mission_id: missionId,
      format: 'markdown',
      content: `# Investigation\n\n**Question:** ${question}\n\n## Retrieved references\n${references.map((item, index) => `${index + 1}. [${item.title}](${item.url || '#'}) — ${item.authors || 'authors unavailable'} (${item.source})`).join('\n')}\n\n## Synthesis\nNo model provider is configured, so ZGTX saved the retrieved source set without generating scientific conclusions. Review the papers and record supported evidence before drafting a brief.`,
      provenance: {source: found.source, retrieved_at: found.retrieved_at, references},
    },
  });
  return json(response, 200, {note, references, provider: 'none', message: 'References retrieved; no synthesis provider configured.'});
}

async function readJson(request) {
  let raw = '';
  for await (const chunk of request) {
    raw += chunk;
    if (raw.length > MAX_BODY) throw Object.assign(new Error('body_too_large'), {status: 413});
  }
  try {
    return raw ? JSON.parse(raw) : {};
  } catch {
    throw Object.assign(new Error('invalid_json'), {status: 400});
  }
}

async function staticFile(response, pathname, staticDir) {
  const relative = pathname === '/' ? 'index.html' : normalize(pathname).replace(/^[/\\]+/, '');
  const path = join(staticDir, relative);
  try {
    const body = await readFile(path);
    response.writeHead(200, {'content-type': mime(path)});
    response.end(body);
  } catch {
    if (extname(relative)) return json(response, 404, {error: 'not_found'});
    const body = await readFile(join(staticDir, 'index.html'));
    response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
    response.end(body);
  }
}

function mime(path) {
  return ({'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml'})[extname(path)] || 'application/octet-stream';
}

function json(response, status, value) {
  response.writeHead(status, {'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store'});
  response.end(JSON.stringify(value));
}
