"""Portable RO-Crate 1.1 export (ZIP + JSON-LD manifest) and clean-room mission restore."""
from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from zgtx import db


def build_ro_crate_metadata(mission: dict[str, Any]) -> dict[str, Any]:
    return {
        "@context": "https://w3id.org/ro/crate/1.1/context",
        "@graph": [
            {
                "@id": "ro-crate-metadata.json",
                "@type": "CreativeWork",
                "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"},
                "about": {"@id": "./"},
            },
            {
                "@id": "./",
                "@type": "Dataset",
                "name": f"{mission['code']} — {mission['title']}",
                "description": mission.get("question", ""),
                "datePublished": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "creator": {"@id": "#mujtaba", "@type": "Person", "name": "Mujtaba Badr", "affiliation": "Ziggurat Therapeutics"},
                "hasPart": [
                    {"@id": "mission.json", "encodingFormat": "application/json"},
                    {"@id": "protocol/protocol.md", "sha256": mission.get("protocol_sha256", "")},
                    {"@id": "claims.md", "encodingFormat": "text/markdown"},
                    {"@id": "runs.json", "encodingFormat": "application/json"},
                    {"@id": "references.bib", "encodingFormat": "application/x-bibtex"},
                    {"@id": "EXCLUSIONS.md", "encodingFormat": "text/markdown"},
                ],
            },
        ],
    }


def _build_claims_md(mission: dict[str, Any]) -> str:
    lines = [f"# {mission['code']} — {mission['title']}", "", f"**Question:** {mission.get('question', '')}", ""]
    lines.append("## Claims & Counterpoints")
    for c in mission.get("claims") or []:
        status = "STALE — NEEDS REVIEW" if c.get("stale") else c.get("review_status", "")
        lines += [
            f"### {c['statement']}",
            f"- **Status:** {status} (Author: {c.get('author', '')})",
            f"- **Source:** {c.get('source_title', '')} ({c.get('reading_scope', '')}) · Zotero: `zotero://select/library/items/{c.get('zotero_key', '')}`",
            f"- **Counterpoint:** {c.get('counterpoint', '')}",
            f"- **Limitations:** {c.get('limitations', '')}",
            "",
        ]
    return "\n".join(lines)


def _build_bibtex(mission: dict[str, Any]) -> str:
    entries = []
    seen = set()
    for c in mission.get("claims") or []:
        key = c.get("zotero_key") or c.get("id")
        if key in seen:
            continue
        seen.add(key)
        entries.append(
            f"@misc{{{key},\n  title = {{{c.get('source_title') or c['statement'][:60]}}},\n  note = {{Zotero key: {c.get('zotero_key', '')}; PMID: {c.get('pmid', '')}}}\n}}\n"
        )
    return "\n".join(entries) or "% No bibliography entries yet\n"


def _build_exclusions_md(mission: dict[str, Any]) -> str:
    lines = [
        "# Export Exclusions & Rights Disclosure",
        "",
        "This RO-Crate archive contains complete structured metadata, protocol hash, claims/counterpoints, decisions, and Pro Compute run receipts.",
        "",
        "## Excluded by design (kept on MacBook Pro)",
    ]
    for ds in mission.get("datasets") or []:
        lines.append(f"- **{ds['name']}** (`{ds.get('location', 'local Pro')}`, SHA-256 `{ds.get('sha256', '')}`): {ds.get('license_note', 'Excluded for file size or redistribution rights.')}")
    lines += [
        "- **Publisher PDFs & Zotero attachments:** Zotero remains the authoritative reference library; item keys (`zotero://select/library/items/...`) are included instead of redistributing copyrighted PDFs.",
        "",
    ]
    return "\n".join(lines)


def export_mission_zip(db_path: str | Path, mission_id: str) -> tuple[str, bytes] | None:
    state = db.get_full_state(db_path)
    mission = next((m for m in state["missions"] if m["id"] == mission_id), None)
    if not mission:
        return None
    opps = [o for o in state["opportunities"] if o.get("mission_id") == mission_id]
    bundle = {
        "schema_version": "zgtx-rocrate-1.0",
        "exported_at": db.utcnow(),
        "mission": mission,
        "opportunities": opps,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("ro-crate-metadata.json", json.dumps(build_ro_crate_metadata(mission), indent=2, ensure_ascii=False))
        zf.writestr("mission.json", json.dumps(bundle, indent=2, ensure_ascii=False))
        zf.writestr("protocol/protocol.md", mission.get("protocol_text") or f"# {mission['title']}\n\n{mission.get('question', '')}\n")
        zf.writestr("claims.md", _build_claims_md(mission))
        zf.writestr("runs.json", json.dumps(mission.get("runs") or [], indent=2, ensure_ascii=False))
        zf.writestr("references.bib", _build_bibtex(mission))
        zf.writestr("EXCLUSIONS.md", _build_exclusions_md(mission))
    fname = f"{mission['code'].lower()}-ro-crate.zip"
    return fname, buf.getvalue()


def restore_mission_bundle(db_path: str | Path, bundle: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    """Restore an exported mission.json bundle into a clean or existing database."""
    m = bundle.get("mission")
    if not isinstance(m, dict) or not m.get("title"):
        raise ValueError("Invalid RO-Crate mission bundle")
    payload = {
        "host": "ro-crate-restore",
        "missions": [m],
        "datasets": m.get("datasets") or [],
        "runs": m.get("runs") or [],
        "opportunities": bundle.get("opportunities") or [],
    }
    return db.ingest_pro_payload(db_path, payload, actor=actor)
