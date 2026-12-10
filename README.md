# Forge ZGTX

- **Stable app_id:** `zgtx`
- **Version:** `1.0.0` (Codex)
- **App:** [zgtx.myforge.fyi](https://zgtx.myforge.fyi)
- **Company website (separate):** `zigguratx.ca` (Ziggurat Therapeutics; monitored read-only via HAL)

**Forge ZGTX** is Mujtaba's standalone scientific research workbench serving **Ziggurat Therapeutics** at the intersection of pharmaceutical science, data science, and AI.

## Architecture (VPS UI + MacBook Pro Compute)

- **VPS (`127.0.0.1:19380`, `forge-zgtx.service`):** Zero-dependency Python 3 stdlib server (`server.py`), normalized SQLite WAL metadata store under `ZGTX_DATA_ROOT`, RO-Crate 1.1 export/restore, live Europe PMC & ChEMBL assay lookups, honest read-only HAL seam, and the locked **Codex** web UI behind Forge ID (`forge-vps-edge`).
- **MacBook Pro (`tools/zgtx_pro.py`):** Local compute CLI keeping raw datasets, Python/`marimo`/`Quarto` runs, and read-only local Zotero (`~/Zotero/zotero.sqlite`) at home while pushing immutable Run Receipts and metadata to `/api/pro/ingest`.
- **Cellular Interrogation G1/G2 Audit (`tools/cellular_g2_audit.py`):** Real chronological leakage audit over Nyman et al. (2020) raw melanoma files (`G2 PASS` on clean replay; `G2_LEAKAGE_DETECTED` exit 2 on `--inject-leak` negative control).

## Local Checks

```bash
python3 -B -m unittest discover -s tests -v
```
