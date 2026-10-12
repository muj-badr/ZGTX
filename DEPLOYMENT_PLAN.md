# Forge ZGTX — Deployment Plan

Status: SOURCE READY; NOT DEPLOYED
App: Forge ZGTX (`app_id: zgtx`)
Version: `0.2.0`

This repository work does not authorize deployment, routing, registry changes, Cloudflare access or credential tests.

## Runner-side prerequisites

1. Build with `npm ci && npm test && npm run build`.
2. Provide Node with `node:sqlite` support and a persistent writable `ZGTX_DB_PATH` outside replaceable source/image state.
3. Put the same-origin API behind the Forge ID proxy. The proxy must strip client identity headers and inject `ZGTX_FORGE_USER_HEADER` only after successful authentication.
4. Configure optional server-only Zotero values (`ZOTERO_LIBRARY_ID`, `ZOTERO_LIBRARY_TYPE`, `ZOTERO_API_KEY`). Never expose them as `VITE_*` values.
5. Configure the existing HAL read-only seam if a declared endpoint exists. Do not add monitoring or polling.
6. Verify `/api/health`, authenticated `/api/session`, owner isolation and persistent restart behavior in the release environment.

HAL, VOX, FLOW and Forge Core remain external authorities. Missing interfaces must remain disconnected. External grant, programme and client submissions remain supervised actions and are never sent automatically.
