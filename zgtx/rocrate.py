"""Portable RO-Crate 1.1 export (ZIP + JSON-LD manifest) and clean-room mission restore."""
from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from zgtx import db


def build_ro_crate_metadata(mission: dict[str, Any], creator: str = "", org: str = "") -> dict[str, Any]:
    person: dict[str, Any] = {"@id": "#creator", "@type": "Person", "name": creator or "unknown"}
    if org:
        person["affiliation"] = org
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
                "creator": person,
                "hasPart": [
                    {"@id": "mission.json", "encodingFormat": "application/json"},
                    {"@id": "protocol/protocol.md", "sha256": mission.get("protocol_sha256", "")},
                    {"@id": "claims.md", "encodingFormat": "text/markdown"},
                    {"@id": "decisions.md", "encodingFormat": "text/markdown"},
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
            f"- **Source:** {c.get('source_title', '')} ({c.get('reading_scope', '')})" + (f" · Zotero: `zotero://select/library/items/{c['zotero_key']}`" if c.get("zotero_key") else ""),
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
    for s in mission.get("sources") or []:
        key = s.get("zotero_key") or s.get("id")
        if key in seen:
            continue
        seen.add(key)
        doi = f"\n  doi = {{{s['doi']}}}," if s.get("doi") else ""
        entries.append(f"@misc{{{key},\n  title = {{{s['title']}}},\n  author = {{{s.get('authors', '')}}},\n  year = {{{s.get('year', '')}}},{doi}\n  note = {{PMID: {s.get('pmid', '')}}}\n}}\n")
    return "\n".join(entries) or "% No bibliography entries yet\n"


def _build_exclusions_md(mission: dict[str, Any]) -> str:
    lines = [
        "# Export Exclusions & Rights Disclosure",
        "",
        "This RO-Crate archive contains the structured metadata, protocol hash, claims and counterpoints, decisions, and run receipts.",
        "",
        "## Excluded by design (kept where they live; only hashes are recorded)",
    ]
    for ds in mission.get("datasets") or []:
        lines.append(f"- **{ds['name']}** (`{ds.get('location', 'local')}`, SHA-256 `{ds.get('sha256', '')}`): {ds.get('license_note', 'Excluded for file size or redistribution rights.')}")
    lines += [
        "- **Publisher PDFs and Zotero attachments:** item keys and identifiers are included instead of redistributing copyrighted files.",
        "",
    ]
    return "\n".join(lines)


def _build_decisions_md(mission: dict[str, Any]) -> str:
    lines = [f"# Decisions — {mission['code']}", ""]
    for d in mission.get("decisions") or []:
        lines += [
            f"## {d['date']} · {d['title']}",
            f"- **By:** {d.get('author', '')} ({d.get('review_status', 'owner_reviewed')})",
            f"- **Alternatives:** {d.get('alternatives', '')}",
            f"- **Rationale:** {d.get('rationale', '')}",
            f"- **Next step:** {d.get('next_step', '')}",
            "",
        ]
    return "\n".join(lines)


def export_mission_zip(db_path: str | Path, mission_id: str, creator: str = "", org: str = "", extra: dict[str, Any] | None = None) -> tuple[str, bytes] | None:
    mission = db.get_mission(db_path, mission_id)
    if not mission:
        return None
    bundle = {"schema_version": "zgtx-rocrate-1.0", "exported_at": db.utcnow(), "mission": mission, **(extra or {})}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("ro-crate-metadata.json", json.dumps(build_ro_crate_metadata(mission, creator, org), indent=2, ensure_ascii=False))
        zf.writestr("mission.json", json.dumps(bundle, indent=2, ensure_ascii=False))
        zf.writestr("protocol/protocol.md", mission.get("protocol_text") or f"# {mission['title']}\n\n{mission.get('question', '')}\n")
        zf.writestr("claims.md", _build_claims_md(mission))
        zf.writestr("decisions.md", _build_decisions_md(mission))
        zf.writestr("runs.json", json.dumps(mission.get("runs") or [], indent=2, ensure_ascii=False))
        zf.writestr("references.bib", _build_bibtex(mission))
        zf.writestr("EXCLUSIONS.md", _build_exclusions_md(mission))
    fname = f"{mission['code'].lower()}-ro-crate.zip"
    return fname, buf.getvalue()


def restore_mission_bundle(db_path: str | Path, bundle: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    """Restore an exported mission.json bundle into a clean or existing database."""
    m = bundle.get("mission")
    if not isinstance(m, dict) or not m.get("title"):
        raise ValueError("Invalid RO-Crate mission bundle")
    payload = {
        "host": "ro-crate-restore",
        "missions": [m],
        "datasets": m.get("datasets") or [],
        "runs": m.get("runs") or [],
    }
    return db.ingest_payload(db_path, {**bundle, **payload}, actor=actor, actor_kind=actor_kind)
