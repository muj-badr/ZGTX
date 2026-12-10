# Forge ZGTX — Owner Decisions

## 2026-12-10 — Icon Cast Locked (`zgtx-icon`)
- **Locked icon:** **B · Volumetric Flask** (borosilicate flask with luminous emerald meniscus & machined brass collar on mineral slate-indigo tile, STOA framing + Top-Left Quiet Master Sigil). Confirmed in Forge Lab (`2026-12-10T05:31:37Z`).
- Cast files installed in `web/icon-32.png`, `web/icon-64.png`, `web/icon-dark-180.png`, `web/icon-512.png`.

## 2026-12-10 — Design Locked (`zgtx-bench-v4`)
- **Locked direction:** **F · Codex** (daylight architectural slate-stone & cobalt ink + intentional midnight-slate dark mode; physical mission dossier tabs, interactive Pharmacology Slide with skeletal structures & log PK plasma-ceiling ruler, tilting Analytical Evidence Balance, printed HPLC-style Pro Compute receipts, hairline ledgers, and Journiv-style centered Settings/RO-Crate modal). Confirmed in Forge Lab (`2026-12-10T05:20:21Z`).

## 2026-12-09 — Product Scope, Separation & Architecture Locked
- **`zigguratx.ca`** is the public website for **Ziggurat Therapeutics** (the company), separate from ZGTX and monitored read-only via HAL.
- **ZGTX (`zgtx.myforge.fyi`)** is the **standalone science workbench** serving Ziggurat Therapeutics and Mujtaba's research at the intersection of pharmaceutical science, data science, and AI.
- **"The Ziggurat" merged-app plans are discarded / no longer applicable** (VITA, MINT, and ZGTX stay separate standalone apps).
- **Runtime split (Option B + B):**
  - **VPS (`127.0.0.1:19380`, `forge-zgtx.service`, `ZGTX_DATA_ROOT=~/ForgeData/zgtx`):** Python 3 stdlib HTTP server + normalized SQLite WAL metadata store + Codex web UI behind `forge-vps-edge` / Forge ID SSO.
  - **MacBook Pro (`tools/zgtx_pro.py`):** Local compute CLI (`uv`/Python/`marimo`/`Quarto`), local raw datasets (stay at home per `OWNER-RULES.md`), and read-only local Zotero SQLite reader (`~/Zotero/zotero.sqlite`), pushing immutable Run Receipts & metadata up to `/api/pro/ingest` via a mode-600 bearer token.
- **First real acceptance mission:** Cellular Interrogation G1/G2 chronological data-leakage audit (`tools/cellular_g2_audit.py`), alongside Immunotherapy Signature Audit import.
- **Supersedes unmerged PR #6** (`factory/job-1437`, flat JSON blob store).
