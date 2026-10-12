# Forge ZGTX

**Forge ZGTX** (`app_id: zgtx`) is ZigguratX's private scientific R&D and startup execution workbench. Current version: `0.2.0`.

It connects research missions, verified literature, notes, evidence, datasets and outputs with ZigguratX funding, startup credit programmes, consulting leads, proposals, services and partnerships. It is not the public zigguratx.ca website, a personal employment tool, or a generic AI dashboard.

## Product boundary

- ZGTX owns user-scoped missions and research linkage, evidence, notes, funding/application records, company opportunities, proposal drafts, datasets, reports and settings.
- Forge Core owns identity and authorization. The API accepts identity only from the trusted same-origin proxy header and fails closed without it; browser-supplied `forge_user_id` values are never accepted as request data.
- HAL owns zigguratx.ca monitoring. ZGTX retains the read-only, on-demand projection and never creates probes or polling.
- VOX and FLOW remain authoritative for mail and tasks. Their views show disconnected until declared interfaces exist.
- VITA owns personal employment and personal side work. ZGTX company leads and services are only for ZigguratX.

## Runtime and persistence

The Vite frontend is served with a small Node same-origin API and SQLite store. Records are keyed by the authenticated Forge user. Existing browser data under `forge.zgtx.v0.1` is converted once into missions, funding/leads, notes and settings after an authenticated session is available; the original browser data is preserved.

The release runner must provide a writable persistent `ZGTX_DB_PATH` and configure the trusted proxy to strip client identity headers and inject `ZGTX_FORGE_USER_HEADER` only after Forge ID authentication. This source task does not deploy or test live credentials.

## Integrations

- Europe PMC literature discovery is free, on-demand and records source/time provenance.
- Zotero sync is on-demand and uses server-only `ZOTERO_LIBRARY_ID`, `ZOTERO_LIBRARY_TYPE` and `ZOTERO_API_KEY`.
- Scientific Agent Bench retrieves real references and saves a review-ready note. Without a configured model provider it explicitly does not synthesize scientific conclusions.
- HAL configuration remains documented in `.env.example`.

## Development

```bash
npm ci
npm test
npm run build
ZGTX_DB_PATH=./data/zgtx.sqlite npm start
```

For local API testing, place the app behind a development proxy that injects a test Forge user header; the server intentionally rejects unauthenticated writes. Product version and build commit remain separately visible.
