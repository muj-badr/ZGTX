"""Portable RO-Crate 1.1 export (ZIP + JSON-LD manifest) and clean-room mission restore."""
from __future__ import annotations

import io
import json
import re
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


def _bib_escape(val: Any) -> str:
    return str(val or "").replace("{", "\\{").replace("}", "\\}").replace("%", "\\%")


def _bib_key(val: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_.:-]+", "-", str(val or "ref")).strip("-") or "ref"


def _build_bibtex(mission: dict[str, Any]) -> str:
    entries = []
    seen = set()
    for s in mission.get("sources") or []:
        raw_key = s.get("zotero_key") or s.get("id")
        if raw_key in seen:
            continue
        seen.add(raw_key)
        key = _bib_key(raw_key)
        doi = f"\n  doi = {{{_bib_escape(s['doi'])}}}," if s.get("doi") else ""
        entries.append(
            f"@misc{{{key},\n  title = {{{_bib_escape(s['title'])}}},\n  author = {{{_bib_escape(s.get('authors', ''))}}},\n  year = {{{_bib_escape(s.get('year', ''))}}},{doi}\n  note = {{PMID: {_bib_escape(s.get('pmid', ''))}}}\n}}\n"
        )
    for c in mission.get("claims") or []:
        raw_key = c.get("zotero_key") or c.get("id")
        if raw_key in seen:
            continue
        seen.add(raw_key)
        key = _bib_key(raw_key)
        entries.append(
            f"@misc{{{key},\n  title = {{{_bib_escape(c.get('source_title') or c['statement'][:60])}}},\n  note = {{Zotero key: {_bib_escape(c.get('zotero_key', ''))}; PMID: {_bib_escape(c.get('pmid', ''))}}}\n}}\n"
        )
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
    safe_code = re.sub(r"[^a-z0-9_-]+", "-", str(mission.get("code") or "").lower()).strip("-") or "mission"
    fname = f"{safe_code}-ro-crate.zip"
    return fname, buf.getvalue()


def _scope_mission_items(items: Any, mission_id: str) -> list[dict[str, Any]]:
    if items is None:
        return []
    if not isinstance(items, list):
        raise ValueError("Invalid RO-Crate mission bundle")
    scoped = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid RO-Crate mission bundle")
        scoped.append({**item, "mission_id": mission_id})
    return scoped


def restore_mission_bundle(db_path: str | Path, bundle: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    """Restore an exported mission.json bundle into a clean or existing database."""
    if not isinstance(bundle, dict):
        raise ValueError("Invalid RO-Crate mission bundle")
    m = bundle.get("mission")
    if not isinstance(m, dict) or not str(m.get("title") or "").strip() or not str(m.get("id") or "").strip():
        raise ValueError("Invalid RO-Crate mission bundle")
    mid = str(m["id"])
    payload = {
        "host": "ro-crate-restore",
        "missions": [m],
        "datasets": _scope_mission_items(m.get("datasets"), mid),
        "runs": _scope_mission_items(m.get("runs"), mid),
        "pharmacology": _scope_mission_items(m.get("pharmacology"), mid),
        "intake": _scope_mission_items(m.get("intake"), mid),
    }
    return db.ingest_payload(db_path, payload, actor=actor, actor_kind=actor_kind)
