# Changelog

## 0.1.1 — 2027-01-01
- Scope ChEMBL pharmacology assays to the active mission on the Desk and Runs & Data screens.
- Hide the Pharmacology Slide on the Desk when a mission has no saved assays.

## 0.1.0 — 2026-12-11
First public release. Early: expect changes.
- Installable package with a `zgtx` command (`pip install`), no runtime dependencies.
- Sign-in modes: local (`none`), reverse-proxy header (`proxy`), built-in OpenID Connect (`oidc`); API tokens for agents and scripts.
- MCP server for AI agents (stdio and Streamable HTTP) with per-mission agent entries: `review` (drafts) or `direct`.
- Missions, sources (DOI/PMID lookup in Europe PMC), claims, gates, decisions and run receipts with input/output hashes.
- Add-ons (tables, routes, state, UI tabs, export/import hooks) and themes.
- RO-Crate export and restore.
