# Forge ZGTX — Build Notes

- **Zero pip runtime dependencies on VPS:** `server.py` and `zgtx/*` use Python 3 standard library only (`http.server`, `sqlite3`, `urllib.request`, `zipfile`, `hashlib`, `secrets`). No venv required on the VPS.
- **Data boundary (`ZGTX_DATA_ROOT`):** Every mutable file (`zgtx.sqlite3`, `zgtx.env`, `backups/`) hangs off `ZGTX_DATA_ROOT` (never next to code). Raw datasets and Zotero SQLite stay on the MacBook Pro.
- **Auth boundaries:**
  - Browser routes (`/` and `/api/*` except `/api/health` and `/api/pro/*`) sit behind Caddy `forge_id_new`.
  - `/api/pro/*` requires `Authorization: Bearer <ZGTX_PRO_TOKEN>` verified via constant-time `hmac.compare_digest` (returns `401` if missing/wrong, `503` if unconfigured).
  - `/api/health` returns `{ok, app_id, version, commit, db_ok, missions, runs}` with no private data.
- **Epistemic guarantees:** Every claim distinguishes `ai_suggestion` vs `owner_reviewed`, carries reading scope and mandatory counterpoint, and flips `stale = 1` automatically when a source/dataset is marked updated without silently altering decisions.
- **HAL website seam:** Reads `ZGTX_HAL_WEBSITE_URL` on demand only; never polls or runs duplicate monitoring; truthfully reports `not_connected` when unconfigured.
