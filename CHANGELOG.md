# Changelog

## 0.1.2 — 2027-01-01
- Enforce review-mode guards for agent bearer tokens on REST write endpoints and `owner_reviewed` claims.
- Include mission-scoped `pharmacology` and `intake` in RO-Crate export/restore, force mission scoping on restore, sync `protocol_text` on ingest conflict, sanitize export filenames, and emit full BibTeX source entries before claims with LaTeX escaping.
- Prevent run ID collisions across missions with random hex suffixes and cross-mission overwrite checks.
- Harden `auth.py` key creation, cap upstream HTTP reads in `connectors.py`, `oidc.py`, and `cli.py`, return 502 on lookup errors, validate PATCH/ingest inputs, and unquote URL path segments safely.
- Fix stored XSS in `codex.js`, scope Intake per mission, add Edit Project / Claim / Idea / Gate controls and Sources rendering, compute ChEMBL PK metrics, and fix Settings modal and responsive CSS at 1024px and mobile widths.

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
