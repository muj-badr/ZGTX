"""SQLite (WAL) storage with an append-only change log for zgtx."""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

IDEA_STAGES = {
    "Seed",
    "Exploring",
    "Developing",
    "Proposal Ready",
    "Active Research",
    "Hold",
    "Archived",
}
GATE_STATES = {"pass", "fail", "in-progress", "pending", "deferred"}
REVIEW_STATES = {"ai_suggestion", "owner_reviewed", "agent_entry"}
AGENT_MODES = {"review", "direct"}
TOKEN_KINDS = {"person", "agent"}
INTAKE_STATES = {"new", "attached", "held", "dismissed"}


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_data_root(data_root: str | Path | None = None) -> Path:
    raw = data_root or os.environ.get("ZGTX_DATA_ROOT") or str(Path.home() / ".local" / "share" / "zgtx")
    p = Path(raw).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


def resolve_db_path(data_root: str | Path | None = None) -> Path:
    return resolve_data_root(data_root) / "zgtx.sqlite3"


@contextmanager
def connect(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    p = Path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=5000")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS missions (
    id TEXT PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    question TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Active Research',
    stage TEXT NOT NULL DEFAULT 'Active Research',
    next_action TEXT NOT NULL DEFAULT '',
    last_decision TEXT NOT NULL DEFAULT '',
    protocol_version TEXT NOT NULL DEFAULT 'v1.0',
    protocol_text TEXT NOT NULL DEFAULT '',
    protocol_sha256 TEXT NOT NULL DEFAULT '',
    protocol_note TEXT NOT NULL DEFAULT '',
    protocol_updated TEXT NOT NULL DEFAULT '',
    agent_entries TEXT NOT NULL DEFAULT 'review',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ideas (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'Seed',
    rationale TEXT NOT NULL DEFAULT '',
    archive_reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gates (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending',
    detail TEXT NOT NULL DEFAULT '',
    sort_order INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    zotero_key TEXT NOT NULL DEFAULT '',
    pmid TEXT NOT NULL DEFAULT '',
    doi TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '',
    venue TEXT NOT NULL DEFAULT '',
    year TEXT NOT NULL DEFAULT '',
    source_type TEXT NOT NULL DEFAULT 'journalArticle',
    reading_scope TEXT NOT NULL DEFAULT 'Abstract only',
    url TEXT NOT NULL DEFAULT '',
    version_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    source_id TEXT REFERENCES sources(id) ON DELETE SET NULL,
    statement TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Published finding',
    source_title TEXT NOT NULL DEFAULT '',
    zotero_key TEXT NOT NULL DEFAULT '',
    pmid TEXT NOT NULL DEFAULT '',
    reading_scope TEXT NOT NULL DEFAULT 'Abstract only',
    study_context TEXT NOT NULL DEFAULT '',
    limitations TEXT NOT NULL DEFAULT '',
    counterpoint TEXT NOT NULL DEFAULT '',
    author TEXT NOT NULL DEFAULT '',
    review_status TEXT NOT NULL DEFAULT 'owner_reviewed',
    stale INTEGER NOT NULL DEFAULT 0,
    stale_reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    date TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    alternatives TEXT NOT NULL DEFAULT '',
    rationale TEXT NOT NULL DEFAULT '',
    next_step TEXT NOT NULL DEFAULT '',
    review_status TEXT NOT NULL DEFAULT 'owner_reviewed',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS datasets (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    source_url TEXT NOT NULL DEFAULT '',
    commit_ref TEXT NOT NULL DEFAULT '',
    sha256 TEXT NOT NULL DEFAULT '',
    biological_unit TEXT NOT NULL DEFAULT '',
    license_note TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    warning TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
    script TEXT NOT NULL,
    tool TEXT NOT NULL DEFAULT 'python',
    git_commit TEXT NOT NULL DEFAULT '',
    env_lock TEXT NOT NULL DEFAULT '',
    host TEXT NOT NULL DEFAULT '',
    ran_at TEXT NOT NULL,
    gate_status TEXT NOT NULL DEFAULT 'PASS',
    peak_ram_mb REAL NOT NULL DEFAULT 0,
    summary TEXT NOT NULL DEFAULT '',
    params_json TEXT NOT NULL DEFAULT '{}',
    outputs_json TEXT NOT NULL DEFAULT '[]',
    inputs_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pharmacology (
    id TEXT PRIMARY KEY,
    mission_id TEXT REFERENCES missions(id) ON DELETE SET NULL,
    compound TEXT NOT NULL,
    formula TEXT NOT NULL DEFAULT '',
    chembl_id TEXT NOT NULL DEFAULT '',
    target TEXT NOT NULL DEFAULT '',
    organism TEXT NOT NULL DEFAULT 'Homo sapiens',
    assay_id TEXT NOT NULL DEFAULT '',
    activity_type TEXT NOT NULL DEFAULT 'IC50',
    relation TEXT NOT NULL DEFAULT '=',
    value TEXT NOT NULL DEFAULT '',
    units TEXT NOT NULL DEFAULT 'nM',
    source_doc TEXT NOT NULL DEFAULT '',
    pk_ceiling_ok INTEGER NOT NULL DEFAULT 1,
    ruler_pct INTEGER NOT NULL DEFAULT 30,
    note TEXT NOT NULL DEFAULT '',
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS intake (
    id TEXT PRIMARY KEY,
    mission_id TEXT REFERENCES missions(id) ON DELETE SET NULL,
    kind TEXT NOT NULL DEFAULT 'Paper',
    source TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '',
    id_ref TEXT NOT NULL DEFAULT '',
    zotero_key TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS zotero_cache (
    item_key TEXT PRIMARY KEY,
    collection TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '',
    year TEXT NOT NULL DEFAULT '',
    item_type TEXT NOT NULL DEFAULT 'journalArticle',
    doi TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    synced_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_tokens (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'agent',
    token_sha256 TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    last_used_at TEXT NOT NULL DEFAULT '',
    revoked_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    detail_json TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_claims_mission ON claims(mission_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_runs_mission ON runs(mission_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ideas_mission ON ideas(mission_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts DESC);
"""


def log_audit(con: sqlite3.Connection, actor: str, action: str, entity_type: str, entity_id: str, detail: dict[str, Any] | None = None) -> None:
    con.execute(
        "INSERT INTO audit_log(ts, actor, action, entity_type, entity_id, detail_json) VALUES (?, ?, ?, ?, ?, ?)",
        (utcnow(), actor or "unknown", action, entity_type, entity_id, json.dumps(detail or {}, ensure_ascii=False)),
    )


# Columns added after the first release: (table, column, definition). Old databases get them on start.
MIGRATIONS = (
    ("missions", "agent_entries", "TEXT NOT NULL DEFAULT 'review'"),
    ("decisions", "review_status", "TEXT NOT NULL DEFAULT 'owner_reviewed'"),
    ("runs", "inputs_json", "TEXT NOT NULL DEFAULT '[]'"),
)


def init_db(db_path: str | Path) -> None:
    with connect(db_path) as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA_SQL)
        for table, column, definition in MIGRATIONS:
            cols = {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}
            if column not in cols:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        # Pre-release databases kept the CLI sync status in company_meta; carry it over once.
        legacy = con.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'company_meta'").fetchone()
        if legacy and not con.execute("SELECT 1 FROM meta WHERE key = 'sync'").fetchone():
            row = con.execute("SELECT value_json, updated_at FROM company_meta WHERE key = 'pro_status'").fetchone()
            if row:
                con.execute("INSERT INTO meta(key, value_json, updated_at) VALUES ('sync', ?, ?)", (row["value_json"], row["updated_at"]))


def _get_meta(con: sqlite3.Connection, key: str, default: Any) -> Any:
    row = con.execute("SELECT value_json FROM meta WHERE key = ?", (key,)).fetchone()
    return json.loads(row["value_json"]) if row else default


def _set_meta(con: sqlite3.Connection, key: str, value: Any) -> None:
    con.execute(
        "INSERT INTO meta(key, value_json, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at",
        (key, json.dumps(value, ensure_ascii=False), utcnow()),
    )


def _rows(con: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in con.execute(sql, params).fetchall()]




def _json_list(raw: str | None) -> list[Any]:
    try:
        val = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []
    return val if isinstance(val, list) else []


def _mission_detail(con: sqlite3.Connection, m: dict[str, Any]) -> dict[str, Any]:
    mid = m["id"]
    m["ideas"] = _rows(con, "SELECT * FROM ideas WHERE mission_id = ? ORDER BY updated_at DESC", (mid,))
    m["gates"] = _rows(con, "SELECT * FROM gates WHERE mission_id = ? ORDER BY sort_order ASC, code ASC", (mid,))
    m["sources"] = _rows(con, "SELECT * FROM sources WHERE mission_id = ? ORDER BY created_at ASC", (mid,))
    claims = _rows(con, "SELECT * FROM claims WHERE mission_id = ? ORDER BY created_at DESC", (mid,))
    for c in claims:
        c["stale"] = bool(c["stale"])
    m["claims"] = claims
    m["decisions"] = _rows(con, "SELECT * FROM decisions WHERE mission_id = ? ORDER BY date DESC, created_at DESC", (mid,))
    m["datasets"] = _rows(con, "SELECT * FROM datasets WHERE mission_id = ? ORDER BY updated_at DESC", (mid,))
    runs = _rows(con, "SELECT * FROM runs WHERE mission_id = ? ORDER BY created_at DESC", (mid,))
    for r in runs:
        try:
            params = json.loads(r.pop("params_json", "{}") or "{}")
        except json.JSONDecodeError:
            params = {}
        r["params"] = params if isinstance(params, dict) else {}
        r["outputs"] = _json_list(r.pop("outputs_json", "[]"))
        r["inputs"] = _json_list(r.pop("inputs_json", "[]"))
    m["runs"] = runs
    pharma = _rows(con, "SELECT * FROM pharmacology WHERE mission_id = ? ORDER BY fetched_at DESC", (mid,))
    for p in pharma:
        p["pk_ceiling_ok"] = bool(p["pk_ceiling_ok"])
    m["pharmacology"] = pharma
    m["intake"] = _rows(con, "SELECT * FROM intake WHERE mission_id = ? ORDER BY created_at DESC", (mid,))
    return m


def get_full_state(db_path: str | Path) -> dict[str, Any]:
    with connect(db_path) as con:
        missions = [_mission_detail(con, m) for m in _rows(con, "SELECT * FROM missions ORDER BY code ASC")]
        pharma = _rows(con, "SELECT * FROM pharmacology ORDER BY fetched_at DESC")
        for p in pharma:
            p["pk_ceiling_ok"] = bool(p["pk_ceiling_ok"])
        intake = _rows(con, "SELECT * FROM intake ORDER BY created_at DESC")
        zotero_items = _rows(con, "SELECT * FROM zotero_cache ORDER BY year DESC, title ASC LIMIT 100")
        zotero_count = con.execute("SELECT COUNT(*) FROM zotero_cache").fetchone()[0]
        audit = _rows(con, "SELECT * FROM audit_log ORDER BY id DESC LIMIT 40")
        sync = _get_meta(con, "sync", {"last_sync_at": None, "host": ""})
        sync["zotero_count"] = zotero_count
        return {
            "missions": missions,
            "pharmacology": pharma,
            "intake": intake,
            "zotero": {"count": zotero_count, "items": zotero_items},
            "sync": sync,
            "audit": audit,
        }


def get_mission(db_path: str | Path, mission_id: str) -> dict[str, Any] | None:
    with connect(db_path) as con:
        row = con.execute("SELECT * FROM missions WHERE id = ?", (mission_id,)).fetchone()
        return _mission_detail(con, dict(row)) if row else None


def list_missions(db_path: str | Path) -> list[dict[str, Any]]:
    with connect(db_path) as con:
        missions = _rows(con, "SELECT * FROM missions ORDER BY code ASC")
        for m in missions:
            mid = (m["id"],)
            m["counts"] = {
                "claims": con.execute("SELECT COUNT(*) FROM claims WHERE mission_id = ?", mid).fetchone()[0],
                "sources": con.execute("SELECT COUNT(*) FROM sources WHERE mission_id = ?", mid).fetchone()[0],
                "runs": con.execute("SELECT COUNT(*) FROM runs WHERE mission_id = ?", mid).fetchone()[0],
                "decisions": con.execute("SELECT COUNT(*) FROM decisions WHERE mission_id = ?", mid).fetchone()[0],
                "drafts": con.execute(
                    "SELECT (SELECT COUNT(*) FROM claims WHERE mission_id = ?1 AND review_status = 'ai_suggestion')"
                    " + (SELECT COUNT(*) FROM decisions WHERE mission_id = ?1 AND review_status = 'ai_suggestion')",
                    mid,
                ).fetchone()[0],
            }
        return missions


def _require_mission(con: sqlite3.Connection, mission_id: str) -> sqlite3.Row:
    row = con.execute("SELECT * FROM missions WHERE id = ?", (mission_id,)).fetchone()
    if not row:
        raise ValueError("mission not found")
    return row


def _entry_status(con: sqlite3.Connection, mission_id: str, actor_kind: str, requested: Any) -> str:
    """Review status for a new claim or decision. Agents never mark their own work as reviewed."""
    mode = _require_mission(con, mission_id)["agent_entries"]
    if actor_kind == "agent":
        return "agent_entry" if mode == "direct" else "ai_suggestion"
    status = str(requested or "owner_reviewed")
    if status not in REVIEW_STATES:
        raise ValueError(f"invalid review_status: {status}")
    return status


def _check_review_change(payload: dict[str, Any], actor_kind: str) -> str | None:
    if "review_status" not in payload:
        return None
    status = str(payload["review_status"])
    if status not in REVIEW_STATES:
        raise ValueError(f"invalid review_status: {status}")
    if actor_kind == "agent":
        raise ValueError("agents cannot change review status")
    return status


def _audit_detail(detail: dict[str, Any], actor_kind: str) -> dict[str, Any]:
    return {**detail, "actor_kind": actor_kind} if actor_kind != "person" else detail


def create_mission(db_path: str | Path, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    mode = str(payload.get("agent_entries") or "review")
    if mode not in AGENT_MODES:
        raise ValueError(f"invalid agent_entries: {mode}")
    now = utcnow()
    mid = str(payload.get("id") or new_id("m"))
    with connect(db_path) as con:
        code = str(payload.get("code") or "").strip()
        if not code:
            existing_codes = [r[0] for r in con.execute("SELECT code FROM missions").fetchall()]
            nums = [int(m.group(1)) for c in existing_codes if (m := re.fullmatch(r"ZGTX-(\d+)", c))]
            code = f"ZGTX-{max(nums, default=0) + 1:02d}"
        proto_text = str(payload.get("protocol_text") or payload.get("question") or title)
        proto_sha = str(payload.get("protocol_sha256") or sha256_text(proto_text))
        con.execute(
            """INSERT INTO missions(id, code, title, question, status, stage, next_action, last_decision,
               protocol_version, protocol_text, protocol_sha256, protocol_note, protocol_updated, agent_entries, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                mid,
                code,
                title,
                str(payload.get("question") or "").strip(),
                str(payload.get("status") or "Active Research"),
                str(payload.get("stage") or "Active Research"),
                str(payload.get("next_action") or "").strip(),
                str(payload.get("last_decision") or "").strip(),
                str(payload.get("protocol_version") or "v1.0-draft"),
                proto_text,
                proto_sha,
                str(payload.get("protocol_note") or "").strip(),
                str(payload.get("protocol_updated") or now[:10]),
                mode,
                now,
                now,
            ),
        )
        log_audit(con, actor, "create", "mission", mid, _audit_detail({"code": code, "title": title}, actor_kind))
        return dict(con.execute("SELECT * FROM missions WHERE id = ?", (mid,)).fetchone())


def update_mission(db_path: str | Path, mission_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any] | None:
    if actor_kind == "agent":
        raise ValueError("agents cannot modify missions")
    allowed = ("title", "question", "status", "stage", "next_action", "last_decision", "protocol_version", "protocol_text", "protocol_note", "protocol_updated", "agent_entries")
    fields = {k: str(payload[k]) for k in allowed if k in payload}
    if "title" in fields:
        fields["title"] = fields["title"].strip()
        if not fields["title"]:
            raise ValueError("title is required")
    if "agent_entries" in fields:
        if fields["agent_entries"] not in AGENT_MODES:
            raise ValueError(f"invalid agent_entries: {fields['agent_entries']}")
    if "protocol_text" in fields:
        fields["protocol_sha256"] = sha256_text(fields["protocol_text"])
        fields.setdefault("protocol_updated", utcnow()[:10])
    if not fields:
        raise ValueError("no fields to update")
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        cur = con.execute(f"UPDATE missions SET {sets} WHERE id = ?", (*fields.values(), mission_id))
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "update", "mission", mission_id, _audit_detail({"fields": list(fields.keys())}, actor_kind))
        return dict(con.execute("SELECT * FROM missions WHERE id = ?", (mission_id,)).fetchone())


def create_idea(db_path: str | Path, mission_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    stage = str(payload.get("stage") or "Seed")
    if stage not in IDEA_STAGES:
        raise ValueError(f"invalid idea stage: {stage}")
    now = utcnow()
    iid = str(payload.get("id") or new_id("idea"))
    with connect(db_path) as con:
        _require_mission(con, mission_id)
        con.execute(
            "INSERT INTO ideas(id, mission_id, title, stage, rationale, archive_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (iid, mission_id, title, stage, str(payload.get("rationale") or "").strip(), str(payload.get("archive_reason") or "").strip(), now, now),
        )
        log_audit(con, actor, "create", "idea", iid, _audit_detail({"mission_id": mission_id, "stage": stage}, actor_kind))
        return dict(con.execute("SELECT * FROM ideas WHERE id = ?", (iid,)).fetchone())


def update_idea(db_path: str | Path, idea_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any] | None:
    fields: dict[str, Any] = {}
    if "title" in payload:
        title = str(payload["title"] or "").strip()
        if not title:
            raise ValueError("title is required")
        fields["title"] = title
    if "stage" in payload:
        st = str(payload["stage"])
        if st not in IDEA_STAGES:
            raise ValueError(f"invalid idea stage: {st}")
        fields["stage"] = st
    if "rationale" in payload:
        fields["rationale"] = str(payload["rationale"]).strip()
    if "archive_reason" in payload:
        fields["archive_reason"] = str(payload["archive_reason"]).strip()
    if not fields:
        raise ValueError("no fields to update")
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        cur = con.execute(f"UPDATE ideas SET {sets} WHERE id = ?", (*fields.values(), idea_id))
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "update", "idea", idea_id, _audit_detail(fields, actor_kind))
        return dict(con.execute("SELECT * FROM ideas WHERE id = ?", (idea_id,)).fetchone())


def create_source(db_path: str | Path, mission_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    now = utcnow()
    sid = str(payload.get("id") or new_id("src"))
    cols = ("zotero_key", "pmid", "doi", "authors", "venue", "year", "url", "version_note")
    with connect(db_path) as con:
        _require_mission(con, mission_id)
        con.execute(
            f"""INSERT INTO sources(id, mission_id, title, source_type, reading_scope, {", ".join(cols)}, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, {", ".join("?" for _ in cols)}, ?, ?)""",
            (
                sid,
                mission_id,
                title,
                str(payload.get("source_type") or "journalArticle"),
                str(payload.get("reading_scope") or "Abstract only"),
                *(str(payload.get(c) or "").strip() for c in cols),
                now,
                now,
            ),
        )
        log_audit(con, actor, "create", "source", sid, _audit_detail({"mission_id": mission_id, "title": title[:120]}, actor_kind))
        return dict(con.execute("SELECT * FROM sources WHERE id = ?", (sid,)).fetchone())


def create_claim(db_path: str | Path, mission_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    stmt = str(payload.get("statement") or "").strip()
    if not stmt:
        raise ValueError("statement is required")
    now = utcnow()
    cid = str(payload.get("id") or new_id("cl"))
    with connect(db_path) as con:
        rev = _entry_status(con, mission_id, actor_kind, payload.get("review_status"))
        author = actor if actor_kind == "agent" else str(payload.get("author") or actor)
        source_id = payload.get("source_id") or None
        source_title = str(payload.get("source_title") or "").strip()
        if source_id:
            src = con.execute("SELECT title FROM sources WHERE id = ? AND mission_id = ?", (source_id, mission_id)).fetchone()
            if not src:
                raise ValueError("source not found in this mission")
            source_title = source_title or src["title"]
        con.execute(
            """INSERT INTO claims(id, mission_id, source_id, statement, category, source_title, zotero_key, pmid,
               reading_scope, study_context, limitations, counterpoint, author, review_status, stale, stale_reason, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                cid,
                mission_id,
                source_id,
                stmt,
                str(payload.get("category") or "Published finding").strip(),
                source_title,
                str(payload.get("zotero_key") or "").strip(),
                str(payload.get("pmid") or "").strip(),
                str(payload.get("reading_scope") or "Abstract only").strip(),
                str(payload.get("study_context") or "").strip(),
                str(payload.get("limitations") or "").strip(),
                str(payload.get("counterpoint") or "").strip(),
                author,
                rev,
                1 if payload.get("stale") else 0,
                str(payload.get("stale_reason") or "").strip(),
                now,
                now,
            ),
        )
        log_audit(con, actor, "create", "claim", cid, _audit_detail({"mission_id": mission_id, "review_status": rev}, actor_kind))
        row = dict(con.execute("SELECT * FROM claims WHERE id = ?", (cid,)).fetchone())
        row["stale"] = bool(row["stale"])
        return row


def update_claim(db_path: str | Path, claim_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any] | None:
    fields: dict[str, Any] = {}
    editable = ("statement", "category", "source_title", "zotero_key", "pmid", "reading_scope", "study_context", "limitations", "counterpoint", "stale_reason")
    for k in editable + (("author",) if actor_kind == "person" else ()):
        if k in payload:
            fields[k] = str(payload[k]).strip()
    if "statement" in fields and not fields["statement"]:
        raise ValueError("statement is required")
    status = _check_review_change(payload, actor_kind)
    if status:
        fields["review_status"] = status
    if "stale" in payload:
        fields["stale"] = 1 if payload["stale"] else 0
    if not fields:
        raise ValueError("no fields to update")
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        existing = con.execute("SELECT review_status FROM claims WHERE id = ?", (claim_id,)).fetchone()
        if not existing:
            return None
        if actor_kind == "agent" and existing["review_status"] == "owner_reviewed":
            raise ValueError("agents cannot modify owner_reviewed claims")
        con.execute(f"UPDATE claims SET {sets} WHERE id = ?", (*fields.values(), claim_id))
        log_audit(con, actor, "update", "claim", claim_id, _audit_detail(fields, actor_kind))
        row = dict(con.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone())
        row["stale"] = bool(row["stale"])
        return row


def flag_mission_claims_stale(db_path: str | Path, mission_id: str, reason: str, *, actor: str = "owner", actor_kind: str = "person") -> int:
    now = utcnow()
    with connect(db_path) as con:
        cur = con.execute(
            "UPDATE claims SET stale = 1, stale_reason = ?, updated_at = ? WHERE mission_id = ?",
            (reason or "Source or dataset updated", now, mission_id),
        )
        log_audit(con, actor, "flag_stale", "mission", mission_id, _audit_detail({"affected_claims": cur.rowcount, "reason": reason}, actor_kind))
        return cur.rowcount


def _apply_decision_to_mission(con: sqlite3.Connection, mission_id: str, d_date: str, title: str, next_step: str) -> None:
    con.execute(
        "UPDATE missions SET last_decision = ?, next_action = CASE WHEN ? != '' THEN ? ELSE next_action END, updated_at = ? WHERE id = ?",
        (f"{d_date} · {title}", next_step, next_step, utcnow(), mission_id),
    )


def create_decision(db_path: str | Path, mission_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    now = utcnow()
    did = str(payload.get("id") or new_id("dec"))
    d_date = str(payload.get("date") or now[:10])
    next_step = str(payload.get("next_step") or "").strip()
    with connect(db_path) as con:
        rev = _entry_status(con, mission_id, actor_kind, payload.get("review_status"))
        author = actor if actor_kind == "agent" else str(payload.get("author") or actor)
        con.execute(
            "INSERT INTO decisions(id, mission_id, date, author, title, alternatives, rationale, next_step, review_status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (did, mission_id, d_date, author, title, str(payload.get("alternatives") or "").strip(), str(payload.get("rationale") or "").strip(), next_step, rev, now),
        )
        if rev != "ai_suggestion":  # drafts wait for a person before they steer the mission
            _apply_decision_to_mission(con, mission_id, d_date, title, next_step)
        log_audit(con, actor, "create", "decision", did, _audit_detail({"mission_id": mission_id, "title": title, "review_status": rev}, actor_kind))
        return dict(con.execute("SELECT * FROM decisions WHERE id = ?", (did,)).fetchone())


def update_decision(db_path: str | Path, decision_id: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any] | None:
    status = _check_review_change(payload, actor_kind)
    if not status:
        raise ValueError("no fields to update")
    with connect(db_path) as con:
        row = con.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
        if not row:
            return None
        con.execute("UPDATE decisions SET review_status = ? WHERE id = ?", (status, decision_id))
        if row["review_status"] == "ai_suggestion" and status != "ai_suggestion":
            _apply_decision_to_mission(con, row["mission_id"], row["date"], row["title"], row["next_step"])
        log_audit(con, actor, "review", "decision", decision_id, _audit_detail({"review_status": status}, actor_kind))
        return dict(con.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone())


def set_gate(db_path: str | Path, mission_id: str, code: str, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("invalid gate payload")
    code = str(code or "").strip()
    if not code:
        raise ValueError("gate code is required")
    state = str(payload.get("state") or "pending")
    if state not in GATE_STATES:
        raise ValueError(f"invalid gate state: {state}")
    gid = f"{mission_id}-{code}"
    now = utcnow()
    with connect(db_path) as con:
        _require_mission(con, mission_id)
        existing = con.execute("SELECT * FROM gates WHERE id = ?", (gid,)).fetchone()
        name = str(payload.get("name") or (existing["name"] if existing else code)).strip()
        detail = str(payload.get("detail") if "detail" in payload else (existing["detail"] if existing else "")).strip()
        default_order = existing["sort_order"] if existing else con.execute("SELECT COUNT(*) FROM gates WHERE mission_id = ?", (mission_id,)).fetchone()[0]
        raw_order = payload.get("sort_order", default_order)
        try:
            order = int(default_order if raw_order is None else raw_order)
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid sort_order") from exc
        con.execute(
            """INSERT INTO gates(id, mission_id, code, name, state, detail, sort_order, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET name=excluded.name, state=excluded.state, detail=excluded.detail, sort_order=excluded.sort_order, updated_at=excluded.updated_at""",
            (gid, mission_id, code, name, state, detail, order, now),
        )
        log_audit(con, actor, "set_gate", "gate", gid, _audit_detail({"state": state}, actor_kind))
        return dict(con.execute("SELECT * FROM gates WHERE id = ?", (gid,)).fetchone())


def _insert_run(con: sqlite3.Connection, mission_id: str, run: dict[str, Any], now: str) -> str:
    if not isinstance(run, dict) or not str(run.get("script") or "").strip():
        raise ValueError("script is required")
    rid = str(run.get("id") or new_id("run"))
    existing = con.execute("SELECT mission_id FROM runs WHERE id = ?", (rid,)).fetchone()
    if existing and existing["mission_id"] != mission_id:
        raise ValueError("run id belongs to another mission")
    params = run.get("params")
    if params is None:
        params = {}
    elif not isinstance(params, dict):
        raise ValueError("params must be an object")
    outputs = run.get("outputs")
    if outputs is None:
        outputs = []
    elif not isinstance(outputs, list):
        raise ValueError("outputs must be a list")
    inputs = run.get("inputs")
    if inputs is None:
        inputs = []
    elif not isinstance(inputs, list):
        raise ValueError("inputs must be a list")
    try:
        peak_ram = float(run.get("peak_ram_mb") or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid peak_ram_mb") from exc
    con.execute(
        """INSERT INTO runs(id, mission_id, script, tool, git_commit, env_lock, host, ran_at, gate_status, peak_ram_mb, summary, params_json, outputs_json, inputs_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET gate_status=excluded.gate_status, summary=excluded.summary, outputs_json=excluded.outputs_json, inputs_json=excluded.inputs_json""",
        (
            rid, mission_id, str(run["script"]), str(run.get("tool") or "python"), str(run.get("git_commit") or ""),
            str(run.get("env_lock") or ""), str(run.get("host") or ""), str(run.get("ran_at") or now),
            str(run.get("gate_status") or "PASS"), peak_ram, str(run.get("summary") or ""),
            json.dumps(params, ensure_ascii=False),
            json.dumps([str(o) for o in outputs], ensure_ascii=False),
            json.dumps([str(i) for i in inputs], ensure_ascii=False),
            now,
        ),
    )
    return rid


def add_run(db_path: str | Path, mission_id: str, run: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    if not isinstance(run, dict) or not str(run.get("script") or "").strip():
        raise ValueError("script is required")
    with connect(db_path) as con:
        _require_mission(con, mission_id)
        rid = _insert_run(con, mission_id, run, utcnow())
        log_audit(con, actor, "record", "run", rid, _audit_detail({"mission_id": mission_id, "gate_status": run.get("gate_status", "PASS")}, actor_kind))
    return next(r for r in get_mission(db_path, mission_id)["runs"] if r["id"] == rid)  # type: ignore[index]


def upsert_intake(db_path: str | Path, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    st = str(payload.get("state") or "new")
    if st not in INTAKE_STATES:
        raise ValueError(f"invalid intake state: {st}")
    now = utcnow()
    sid = str(payload.get("id") or new_id("sig"))
    with connect(db_path) as con:
        con.execute(
            """INSERT INTO intake(id, mission_id, kind, source, title, authors, id_ref, zotero_key, summary, state, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET state = excluded.state, mission_id = COALESCE(excluded.mission_id, intake.mission_id), updated_at = excluded.updated_at""",
            (
                sid,
                payload.get("mission_id"),
                str(payload.get("kind") or "Paper"),
                str(payload.get("source") or ""),
                title,
                str(payload.get("authors") or ""),
                str(payload.get("id_ref") or ""),
                str(payload.get("zotero_key") or ""),
                str(payload.get("summary") or ""),
                st,
                now,
                now,
            ),
        )
        log_audit(con, actor, "upsert", "intake", sid, _audit_detail({"state": st}, actor_kind))
        return dict(con.execute("SELECT * FROM intake WHERE id = ?", (sid,)).fetchone())


def update_intake_state(db_path: str | Path, intake_id: str, state: str, mission_id: str | None = None, *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any] | None:
    if state not in INTAKE_STATES:
        raise ValueError(f"invalid intake state: {state}")
    now = utcnow()
    with connect(db_path) as con:
        cur = con.execute(
            "UPDATE intake SET state = ?, mission_id = COALESCE(?, mission_id), updated_at = ? WHERE id = ?",
            (state, mission_id, now, intake_id),
        )
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "triage", "intake", intake_id, _audit_detail({"state": state, "mission_id": mission_id}, actor_kind))
        return dict(con.execute("SELECT * FROM intake WHERE id = ?", (intake_id,)).fetchone())


def add_pharmacology(db_path: str | Path, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("invalid pharmacology payload")
    compound = str(payload.get("compound") or "").strip()
    if not compound:
        raise ValueError("compound is required")
    raw_ruler = payload.get("ruler_pct")
    try:
        ruler_pct = 30 if raw_ruler is None else int(raw_ruler)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid ruler_pct") from exc
    now = utcnow()
    pid = str(payload.get("id") or new_id("ph"))
    with connect(db_path) as con:
        con.execute(
            """INSERT INTO pharmacology(id, mission_id, compound, formula, chembl_id, target, organism, assay_id,
               activity_type, relation, value, units, source_doc, pk_ceiling_ok, ruler_pct, note, fetched_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET value=excluded.value, note=excluded.note, fetched_at=excluded.fetched_at""",
            (
                pid,
                payload.get("mission_id"),
                compound,
                str(payload.get("formula") or ""),
                str(payload.get("chembl_id") or ""),
                str(payload.get("target") or ""),
                str(payload.get("organism") or "Homo sapiens"),
                str(payload.get("assay_id") or ""),
                str(payload.get("activity_type") or "IC50"),
                str(payload.get("relation") or "="),
                str(payload.get("value") or ""),
                str(payload.get("units") or "nM"),
                str(payload.get("source_doc") or ""),
                1 if payload.get("pk_ceiling_ok", True) else 0,
                ruler_pct,
                str(payload.get("note") or ""),
                now,
            ),
        )
        log_audit(con, actor, "upsert", "pharmacology", pid, _audit_detail({"compound": compound, "assay_id": payload.get("assay_id", "")}, actor_kind))
        row = dict(con.execute("SELECT * FROM pharmacology WHERE id = ?", (pid,)).fetchone())
        row["pk_ceiling_ok"] = bool(row["pk_ceiling_ok"])
        return row


def ingest_payload(db_path: str | Path, payload: dict[str, Any], *, actor: str = "owner", actor_kind: str = "person") -> dict[str, Any]:
    """Bulk import from the CLI or an RO-Crate restore: missions with gates/ideas/decisions/claims, datasets, runs, Zotero items, pharmacology, intake.

    Unknown top-level keys are ignored so add-ons can carry their own data alongside.
    """
    if not isinstance(payload, dict):
        raise ValueError("invalid ingest payload")
    now = utcnow()
    counts = {"runs": 0, "datasets": 0, "zotero": 0, "missions": 0, "claims": 0, "gates": 0}
    try:
        with connect(db_path) as con:
            for m in payload.get("missions") or []:
                mid = str(m["id"])
                proto_text = str(m.get("protocol_text") or m.get("question") or m["title"])
                proto_sha = str(m.get("protocol_sha256") or sha256_text(proto_text))
                mode = str(m.get("agent_entries") or "review")
                if mode not in AGENT_MODES:
                    raise ValueError(f"invalid agent_entries: {mode}")
                con.execute(
                    """INSERT INTO missions(id, code, title, question, status, stage, next_action, last_decision,
                       protocol_version, protocol_text, protocol_sha256, protocol_note, protocol_updated, agent_entries, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(id) DO UPDATE SET
                         title=excluded.title, question=excluded.question, status=excluded.status, stage=excluded.stage,
                         next_action=excluded.next_action, last_decision=excluded.last_decision,
                         protocol_version=excluded.protocol_version, protocol_text=excluded.protocol_text,
                         protocol_sha256=excluded.protocol_sha256, protocol_note=excluded.protocol_note,
                         protocol_updated=excluded.protocol_updated, updated_at=excluded.updated_at""",
                    (
                        mid, m["code"], m["title"], m.get("question", ""), m.get("status", "Active Research"),
                        m.get("stage", "Active Research"), m.get("next_action", ""), m.get("last_decision", ""),
                        m.get("protocol_version", "v1.0-frozen"), proto_text, proto_sha, m.get("protocol_note", ""),
                        m.get("protocol_updated", now[:10]), mode, m.get("created_at", now), now,
                    ),
                )
                counts["missions"] += 1
                for idx, g in enumerate(m.get("gates") or []):
                    gid = str(g.get("id") or f"{mid}-{g['code']}")
                    con.execute(
                        """INSERT INTO gates(id, mission_id, code, name, state, detail, sort_order, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                           ON CONFLICT(id) DO UPDATE SET name=excluded.name, state=excluded.state, detail=excluded.detail, updated_at=excluded.updated_at""",
                        (gid, mid, g["code"], g["name"], g.get("state", "pending"), g.get("detail", ""), idx, now),
                    )
                    counts["gates"] += 1
                for idea in m.get("ideas") or []:
                    iid = str(idea.get("id") or new_id("idea"))
                    con.execute(
                        """INSERT OR IGNORE INTO ideas(id, mission_id, title, stage, rationale, archive_reason, created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (iid, mid, idea["title"], idea.get("stage", "Seed"), idea.get("rationale", ""), idea.get("archive_reason", ""), now, now),
                    )
                for src in m.get("sources") or []:
                    con.execute(
                        """INSERT OR IGNORE INTO sources(id, mission_id, zotero_key, pmid, doi, title, authors, venue, year, source_type, reading_scope, url, version_note, created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            str(src.get("id") or new_id("src")), mid, src.get("zotero_key", ""), src.get("pmid", ""), src.get("doi", ""),
                            src["title"], src.get("authors", ""), src.get("venue", ""), src.get("year", ""),
                            src.get("source_type", "journalArticle"), src.get("reading_scope", "Abstract only"), src.get("url", ""),
                            src.get("version_note", ""), src.get("created_at", now), now,
                        ),
                    )
                for dec in m.get("decisions") or []:
                    did = str(dec.get("id") or new_id("dec"))
                    con.execute(
                        """INSERT OR IGNORE INTO decisions(id, mission_id, date, author, title, alternatives, rationale, next_step, review_status, created_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (did, mid, dec.get("date", now[:10]), dec.get("author", actor), dec["title"], dec.get("alternatives", ""), dec.get("rationale", ""), dec.get("next_step", ""), dec.get("review_status", "owner_reviewed"), now),
                    )
                for cl in m.get("claims") or []:
                    cid = str(cl.get("id") or new_id("cl"))
                    con.execute(
                        """INSERT OR IGNORE INTO claims(id, mission_id, source_id, statement, category, source_title, zotero_key, pmid,
                           reading_scope, study_context, limitations, counterpoint, author, review_status, stale, stale_reason, created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            cid, mid, cl.get("source_id"), cl["statement"], cl.get("category", "Published finding"), cl.get("source_title", ""),
                            cl.get("zotero_key", ""), cl.get("pmid", ""), cl.get("reading_scope", "Abstract only"),
                            cl.get("study_context", ""), cl.get("limitations", ""), cl.get("counterpoint", ""),
                            cl.get("author", actor), cl.get("review_status", "ai_suggestion"),
                            1 if cl.get("stale") else 0, cl.get("stale_reason", ""), now, now,
                        ),
                    )
                    counts["claims"] += 1

            for ds in payload.get("datasets") or []:
                did = str(ds.get("id") or new_id("ds"))
                con.execute(
                    """INSERT INTO datasets(id, mission_id, name, source_url, commit_ref, sha256, biological_unit, license_note, location, warning, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(id) DO UPDATE SET sha256=excluded.sha256, commit_ref=excluded.commit_ref, warning=excluded.warning, updated_at=excluded.updated_at""",
                    (
                        did, ds["mission_id"], ds["name"], ds.get("source_url", ""), ds.get("commit_ref", ""),
                        ds.get("sha256", ""), ds.get("biological_unit", ""), ds.get("license_note", ""),
                        ds.get("location", ""), ds.get("warning", ""), now,
                    ),
                )
                counts["datasets"] += 1

            for run in payload.get("runs") or []:
                _insert_run(con, str(run["mission_id"]), run, now)
                counts["runs"] += 1

            for z in payload.get("zotero") or []:
                con.execute(
                    """INSERT INTO zotero_cache(item_key, collection, title, authors, year, item_type, doi, url, synced_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(item_key) DO UPDATE SET collection=excluded.collection, title=excluded.title, authors=excluded.authors, year=excluded.year, doi=excluded.doi, synced_at=excluded.synced_at""",
                    (
                        str(z["item_key"]), str(z.get("collection", "")), str(z["title"]), str(z.get("authors", "")),
                        str(z.get("year", "")), str(z.get("item_type", "journalArticle")), str(z.get("doi", "")),
                        str(z.get("url", "")), now,
                    ),
                )
                counts["zotero"] += 1

            for p in payload.get("pharmacology") or []:
                pid = str(p.get("id") or new_id("ph"))
                raw_ruler = p.get("ruler_pct")
                ruler_pct = 30 if raw_ruler is None else int(raw_ruler)
                con.execute(
                    """INSERT OR IGNORE INTO pharmacology(id, mission_id, compound, formula, chembl_id, target, organism, assay_id,
                       activity_type, relation, value, units, source_doc, pk_ceiling_ok, ruler_pct, note, fetched_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        pid, p.get("mission_id"), p["compound"], p.get("formula", ""), p.get("chembl_id", ""),
                        p.get("target", ""), p.get("organism", "Homo sapiens"), p.get("assay_id", ""),
                        p.get("activity_type", "IC50"), p.get("relation", "="), str(p.get("value", "")),
                        p.get("units", "nM"), p.get("source_doc", ""), 1 if p.get("pk_ceiling_ok", True) else 0,
                        ruler_pct, p.get("note", ""), now,
                    ),
                )

            for s in payload.get("intake") or []:
                sid = str(s.get("id") or new_id("sig"))
                con.execute(
                    """INSERT OR IGNORE INTO intake(id, mission_id, kind, source, title, authors, id_ref, zotero_key, summary, state, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (sid, s.get("mission_id"), s.get("kind", "Paper"), s.get("source", ""), s["title"], s.get("authors", ""), s.get("id_ref", ""), s.get("zotero_key", ""), s.get("summary", ""), s.get("state", "new"), now, now),
                )

            z_total = con.execute("SELECT COUNT(*) FROM zotero_cache").fetchone()[0]
            sync = {"last_sync_at": now, "host": str(payload.get("host") or ""), "zotero_count": z_total}
            _set_meta(con, "sync", sync)
            log_audit(con, actor, "ingest", "sync", sync["host"] or "cli", _audit_detail(counts, actor_kind))
    except (TypeError, KeyError) as exc:
        raise ValueError(f"invalid ingest payload: {exc}") from exc
    return {"ok": True, "counts": counts, "synced_at": now}


def create_token(db_path: str | Path, name: str, kind: str = "agent") -> tuple[dict[str, Any], str]:
    name = str(name or "").strip()[:80]
    if not name:
        raise ValueError("token name is required")
    if kind not in TOKEN_KINDS:
        raise ValueError(f"invalid token kind: {kind}")
    plaintext = "zgtx_" + secrets.token_urlsafe(32)
    tid = new_id("tok")
    with connect(db_path) as con:
        con.execute(
            "INSERT INTO api_tokens(id, name, kind, token_sha256, created_at) VALUES (?, ?, ?, ?, ?)",
            (tid, name, kind, sha256_text(plaintext), utcnow()),
        )
        log_audit(con, "cli", "create", "token", tid, {"name": name, "kind": kind})
    return {"id": tid, "name": name, "kind": kind}, plaintext


def verify_token(db_path: str | Path, plaintext: str) -> dict[str, Any] | None:
    if not plaintext or not plaintext.startswith("zgtx_"):
        return None
    with connect(db_path) as con:
        row = con.execute(
            "SELECT id, name, kind FROM api_tokens WHERE token_sha256 = ? AND revoked_at = ''", (sha256_text(plaintext),)
        ).fetchone()
        if not row:
            return None
        con.execute("UPDATE api_tokens SET last_used_at = ? WHERE id = ?", (utcnow(), row["id"]))
        return dict(row)


def list_tokens(db_path: str | Path) -> list[dict[str, Any]]:
    with connect(db_path) as con:
        return _rows(con, "SELECT id, name, kind, created_at, last_used_at, revoked_at FROM api_tokens ORDER BY created_at")


def revoke_token(db_path: str | Path, name_or_id: str) -> int:
    with connect(db_path) as con:
        cur = con.execute(
            "UPDATE api_tokens SET revoked_at = ? WHERE (id = ? OR name = ?) AND revoked_at = ''", (utcnow(), name_or_id, name_or_id)
        )
        log_audit(con, "cli", "revoke", "token", name_or_id, {"count": cur.rowcount})
        return cur.rowcount
