"""Normalized SQLite WAL storage and append-only provenance for Forge ZGTX."""
from __future__ import annotations

import hashlib
import json
import os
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
REVIEW_STATES = {"ai_suggestion", "owner_reviewed"}
INTAKE_STATES = {"new", "attached", "held", "dismissed"}
ELIGIBILITY_STATES = {"Unknown", "Likely", "Confirmed", "Ineligible"}


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_data_root(data_root: str | Path | None = None) -> Path:
    raw = data_root or os.environ.get("ZGTX_DATA_ROOT") or str(Path.home() / ".local" / "share" / "forge-zgtx")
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
    con.execute("PRAGMA journal_mode=WAL")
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
    author TEXT NOT NULL DEFAULT 'Mujtaba',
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
    author TEXT NOT NULL DEFAULT 'Mujtaba',
    title TEXT NOT NULL,
    alternatives TEXT NOT NULL DEFAULT '',
    rationale TEXT NOT NULL DEFAULT '',
    next_step TEXT NOT NULL DEFAULT '',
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
    host TEXT NOT NULL DEFAULT 'MacBook Pro',
    ran_at TEXT NOT NULL,
    gate_status TEXT NOT NULL DEFAULT 'PASS',
    peak_ram_mb REAL NOT NULL DEFAULT 0,
    summary TEXT NOT NULL DEFAULT '',
    params_json TEXT NOT NULL DEFAULT '{}',
    outputs_json TEXT NOT NULL DEFAULT '[]',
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

CREATE TABLE IF NOT EXISTS opportunities (
    id TEXT PRIMARY KEY,
    mission_id TEXT REFERENCES missions(id) ON DELETE SET NULL,
    org TEXT NOT NULL,
    title TEXT NOT NULL,
    opp_type TEXT NOT NULL DEFAULT 'Grant',
    funding_kind TEXT NOT NULL DEFAULT 'Cash',
    eligibility TEXT NOT NULL DEFAULT 'Unknown',
    eligibility_rationale TEXT NOT NULL DEFAULT '',
    deadline TEXT NOT NULL DEFAULT 'Unverified',
    last_checked TEXT NOT NULL DEFAULT '',
    next_action TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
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

CREATE TABLE IF NOT EXISTS company_meta (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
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


def init_db(db_path: str | Path) -> None:
    with connect(db_path) as con:
        con.executescript(SCHEMA_SQL)
        now = utcnow()
        row = con.execute("SELECT value_json FROM company_meta WHERE key = 'profile'").fetchone()
        if not row:
            default_company = {
                "name": "Ziggurat Therapeutics",
                "website": "zigguratx.ca",
                "vision": "Pharmaceutical science × data science × AI at the frontier of computational biology and biological engineering.",
                "capabilities": [
                    {"id": "cap-1", "name": "Cytokine immunology & pharmacology", "basis": "publication record"},
                    {"id": "cap-2", "name": "Leakage-resistant biological replay", "basis": "Cellular Interrogation G1/G2 framework"},
                    {"id": "cap-3", "name": "Multicohort biomarker auditing", "basis": "multicohort signature audit"},
                ],
                "collaborators": [
                    {"id": "col-1", "name": "collaborator (target)", "role": "Matched-normal live-cell imaging", "status": "Not contacted"},
                    {"id": "col-2", "name": "co-reader", "role": "Immunotherapy manuscript review", "status": "Planned"},
                ],
            }
            con.execute(
                "INSERT INTO company_meta(key, value_json, updated_at) VALUES ('profile', ?, ?)",
                (json.dumps(default_company, ensure_ascii=False), now),
            )
            con.execute(
                "INSERT OR IGNORE INTO company_meta(key, value_json, updated_at) VALUES ('pro_status', ?, ?)",
                (json.dumps({"last_sync_at": None, "host": "MacBook Pro", "zotero_count": 0}), now),
            )


def _rows(con: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in con.execute(sql, params).fetchall()]


def get_full_state(db_path: str | Path) -> dict[str, Any]:
    with connect(db_path) as con:
        missions = _rows(con, "SELECT * FROM missions ORDER BY code ASC")
        for m in missions:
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
                    r["params"] = json.loads(r.pop("params_json", "{}") or "{}")
                except json.JSONDecodeError:
                    r["params"] = {}
                try:
                    r["outputs"] = json.loads(r.pop("outputs_json", "[]") or "[]")
                except json.JSONDecodeError:
                    r["outputs"] = []
            m["runs"] = runs

        pharma = _rows(con, "SELECT * FROM pharmacology ORDER BY fetched_at DESC")
        for p in pharma:
            p["pk_ceiling_ok"] = bool(p["pk_ceiling_ok"])
        intake = _rows(con, "SELECT * FROM intake ORDER BY created_at DESC")
        opportunities = _rows(con, "SELECT * FROM opportunities ORDER BY updated_at DESC")
        zotero_items = _rows(con, "SELECT * FROM zotero_cache ORDER BY year DESC, title ASC LIMIT 100")
        zotero_count = con.execute("SELECT COUNT(*) FROM zotero_cache").fetchone()[0]
        audit = _rows(con, "SELECT * FROM audit_log ORDER BY id DESC LIMIT 40")

        comp_row = con.execute("SELECT value_json FROM company_meta WHERE key = 'profile'").fetchone()
        pro_row = con.execute("SELECT value_json FROM company_meta WHERE key = 'pro_status'").fetchone()
        company = json.loads(comp_row["value_json"]) if comp_row else {"name": "Ziggurat Therapeutics", "website": "zigguratx.ca"}
        pro_status = json.loads(pro_row["value_json"]) if pro_row else {"last_sync_at": None, "host": "MacBook Pro", "zotero_count": 0}
        pro_status["zotero_count"] = zotero_count

        return {
            "missions": missions,
            "pharmacology": pharma,
            "intake": intake,
            "opportunities": opportunities,
            "zotero": {"count": zotero_count, "items": zotero_items},
            "company": company,
            "pro": pro_status,
            "audit": audit,
        }


def create_mission(db_path: str | Path, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    now = utcnow()
    mid = str(payload.get("id") or new_id("m"))
    with connect(db_path) as con:
        code = str(payload.get("code") or "").strip()
        if not code:
            cnt = con.execute("SELECT COUNT(*) FROM missions").fetchone()[0]
            code = f"ZGTX-{cnt + 1:02d}"
        proto_text = str(payload.get("protocol_text") or payload.get("question") or title)
        proto_sha = str(payload.get("protocol_sha256") or sha256_text(proto_text))
        con.execute(
            """INSERT INTO missions(id, code, title, question, status, stage, next_action, last_decision,
               protocol_version, protocol_text, protocol_sha256, protocol_note, protocol_updated, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
                now,
                now,
            ),
        )
        log_audit(con, actor, "create", "mission", mid, {"code": code, "title": title})
        return dict(con.execute("SELECT * FROM missions WHERE id = ?", (mid,)).fetchone())


def update_mission(db_path: str | Path, mission_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any] | None:
    allowed = ("title", "question", "status", "stage", "next_action", "last_decision", "protocol_version", "protocol_text", "protocol_note", "protocol_updated")
    fields = {k: str(payload[k]) for k in allowed if k in payload}
    if "protocol_text" in fields:
        fields["protocol_sha256"] = sha256_text(fields["protocol_text"])
        fields.setdefault("protocol_updated", utcnow()[:10])
    if not fields:
        return None
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        cur = con.execute(f"UPDATE missions SET {sets} WHERE id = ?", (*fields.values(), mission_id))
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "update", "mission", mission_id, {"fields": list(fields.keys())})
        return dict(con.execute("SELECT * FROM missions WHERE id = ?", (mission_id,)).fetchone())


def create_idea(db_path: str | Path, mission_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    stage = str(payload.get("stage") or "Seed")
    if stage not in IDEA_STAGES:
        raise ValueError(f"invalid idea stage: {stage}")
    now = utcnow()
    iid = str(payload.get("id") or new_id("idea"))
    with connect(db_path) as con:
        con.execute(
            "INSERT INTO ideas(id, mission_id, title, stage, rationale, archive_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (iid, mission_id, title, stage, str(payload.get("rationale") or "").strip(), str(payload.get("archive_reason") or "").strip(), now, now),
        )
        log_audit(con, actor, "create", "idea", iid, {"mission_id": mission_id, "stage": stage})
        return dict(con.execute("SELECT * FROM ideas WHERE id = ?", (iid,)).fetchone())


def update_idea(db_path: str | Path, idea_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any] | None:
    fields: dict[str, Any] = {}
    if "title" in payload:
        fields["title"] = str(payload["title"]).strip()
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
        return None
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        cur = con.execute(f"UPDATE ideas SET {sets} WHERE id = ?", (*fields.values(), idea_id))
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "update", "idea", idea_id, fields)
        return dict(con.execute("SELECT * FROM ideas WHERE id = ?", (idea_id,)).fetchone())


def create_claim(db_path: str | Path, mission_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    stmt = str(payload.get("statement") or "").strip()
    if not stmt:
        raise ValueError("statement is required")
    rev = str(payload.get("review_status") or ("ai_suggestion" if actor.lower() == "ishtar" else "owner_reviewed"))
    if rev not in REVIEW_STATES:
        raise ValueError(f"invalid review_status: {rev}")
    now = utcnow()
    cid = str(payload.get("id") or new_id("cl"))
    with connect(db_path) as con:
        con.execute(
            """INSERT INTO claims(id, mission_id, source_id, statement, category, source_title, zotero_key, pmid,
               reading_scope, study_context, limitations, counterpoint, author, review_status, stale, stale_reason, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                cid,
                mission_id,
                payload.get("source_id"),
                stmt,
                str(payload.get("category") or "Published finding").strip(),
                str(payload.get("source_title") or "").strip(),
                str(payload.get("zotero_key") or "").strip(),
                str(payload.get("pmid") or "").strip(),
                str(payload.get("reading_scope") or "Abstract only").strip(),
                str(payload.get("study_context") or "").strip(),
                str(payload.get("limitations") or "").strip(),
                str(payload.get("counterpoint") or "").strip(),
                str(payload.get("author") or actor),
                rev,
                1 if payload.get("stale") else 0,
                str(payload.get("stale_reason") or "").strip(),
                now,
                now,
            ),
        )
        log_audit(con, actor, "create", "claim", cid, {"mission_id": mission_id, "review_status": rev})
        row = dict(con.execute("SELECT * FROM claims WHERE id = ?", (cid,)).fetchone())
        row["stale"] = bool(row["stale"])
        return row


def update_claim(db_path: str | Path, claim_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any] | None:
    fields: dict[str, Any] = {}
    for k in ("statement", "category", "source_title", "zotero_key", "pmid", "reading_scope", "study_context", "limitations", "counterpoint", "author", "stale_reason"):
        if k in payload:
            fields[k] = str(payload[k]).strip()
    if "review_status" in payload:
        rv = str(payload["review_status"])
        if rv not in REVIEW_STATES:
            raise ValueError(f"invalid review_status: {rv}")
        fields["review_status"] = rv
    if "stale" in payload:
        fields["stale"] = 1 if payload["stale"] else 0
    if not fields:
        return None
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        cur = con.execute(f"UPDATE claims SET {sets} WHERE id = ?", (*fields.values(), claim_id))
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "update", "claim", claim_id, fields)
        row = dict(con.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone())
        row["stale"] = bool(row["stale"])
        return row


def flag_mission_claims_stale(db_path: str | Path, mission_id: str, reason: str, actor: str = "Mujtaba") -> int:
    now = utcnow()
    with connect(db_path) as con:
        cur = con.execute(
            "UPDATE claims SET stale = 1, stale_reason = ?, updated_at = ? WHERE mission_id = ?",
            (reason or "Source or dataset updated", now, mission_id),
        )
        log_audit(con, actor, "flag_stale", "mission", mission_id, {"affected_claims": cur.rowcount, "reason": reason})
        return cur.rowcount


def create_decision(db_path: str | Path, mission_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    title = str(payload.get("title") or "").strip()
    if not title:
        raise ValueError("title is required")
    now = utcnow()
    did = str(payload.get("id") or new_id("dec"))
    d_date = str(payload.get("date") or now[:10])
    next_step = str(payload.get("next_step") or "").strip()
    with connect(db_path) as con:
        con.execute(
            "INSERT INTO decisions(id, mission_id, date, author, title, alternatives, rationale, next_step, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (did, mission_id, d_date, str(payload.get("author") or actor), title, str(payload.get("alternatives") or "").strip(), str(payload.get("rationale") or "").strip(), next_step, now),
        )
        con.execute(
            "UPDATE missions SET last_decision = ?, next_action = CASE WHEN ? != '' THEN ? ELSE next_action END, updated_at = ? WHERE id = ?",
            (f"{d_date} · {title}", next_step, next_step, now, mission_id),
        )
        log_audit(con, actor, "create", "decision", did, {"mission_id": mission_id, "title": title})
        return dict(con.execute("SELECT * FROM decisions WHERE id = ?", (did,)).fetchone())


def create_opportunity(db_path: str | Path, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    org = str(payload.get("org") or "").strip()
    title = str(payload.get("title") or "").strip()
    if not org or not title:
        raise ValueError("org and title are required")
    elig = str(payload.get("eligibility") or "Unknown")
    if elig not in ELIGIBILITY_STATES:
        raise ValueError(f"invalid eligibility: {elig}")
    now = utcnow()
    oid = str(payload.get("id") or new_id("opp"))
    with connect(db_path) as con:
        con.execute(
            """INSERT INTO opportunities(id, mission_id, org, title, opp_type, funding_kind, eligibility, eligibility_rationale,
               deadline, last_checked, next_action, source_url, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                oid,
                payload.get("mission_id"),
                org,
                title,
                str(payload.get("opp_type") or "Grant").strip(),
                str(payload.get("funding_kind") or "Cash").strip(),
                elig,
                str(payload.get("eligibility_rationale") or "").strip(),
                str(payload.get("deadline") or "Unverified").strip(),
                str(payload.get("last_checked") or now[:10]).strip(),
                str(payload.get("next_action") or "").strip(),
                str(payload.get("source_url") or "").strip(),
                now,
                now,
            ),
        )
        log_audit(con, actor, "create", "opportunity", oid, {"org": org, "eligibility": elig})
        return dict(con.execute("SELECT * FROM opportunities WHERE id = ?", (oid,)).fetchone())


def update_opportunity(db_path: str | Path, opp_id: str, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any] | None:
    fields: dict[str, Any] = {}
    for k in ("org", "title", "opp_type", "funding_kind", "eligibility_rationale", "deadline", "last_checked", "next_action", "source_url"):
        if k in payload:
            fields[k] = str(payload[k]).strip()
    if "eligibility" in payload:
        el = str(payload["eligibility"])
        if el not in ELIGIBILITY_STATES:
            raise ValueError(f"invalid eligibility: {el}")
        fields["eligibility"] = el
    if not fields:
        return None
    fields["updated_at"] = utcnow()
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(db_path) as con:
        cur = con.execute(f"UPDATE opportunities SET {sets} WHERE id = ?", (*fields.values(), opp_id))
        if cur.rowcount == 0:
            return None
        log_audit(con, actor, "update", "opportunity", opp_id, fields)
        return dict(con.execute("SELECT * FROM opportunities WHERE id = ?", (opp_id,)).fetchone())


def upsert_intake(db_path: str | Path, payload: dict[str, Any], actor: str = "Ishtar") -> dict[str, Any]:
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
        log_audit(con, actor, "upsert", "intake", sid, {"state": st})
        return dict(con.execute("SELECT * FROM intake WHERE id = ?", (sid,)).fetchone())


def update_intake_state(db_path: str | Path, intake_id: str, state: str, mission_id: str | None = None, actor: str = "Mujtaba") -> dict[str, Any] | None:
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
        log_audit(con, actor, "triage", "intake", intake_id, {"state": state, "mission_id": mission_id})
        return dict(con.execute("SELECT * FROM intake WHERE id = ?", (intake_id,)).fetchone())


def add_pharmacology(db_path: str | Path, payload: dict[str, Any], actor: str = "Mujtaba") -> dict[str, Any]:
    compound = str(payload.get("compound") or "").strip()
    if not compound:
        raise ValueError("compound is required")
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
                int(payload.get("ruler_pct", 30)),
                str(payload.get("note") or ""),
                now,
            ),
        )
        log_audit(con, actor, "upsert", "pharmacology", pid, {"compound": compound, "assay_id": payload.get("assay_id", "")})
        row = dict(con.execute("SELECT * FROM pharmacology WHERE id = ?", (pid,)).fetchone())
        row["pk_ceiling_ok"] = bool(row["pk_ceiling_ok"])
        return row


def ingest_pro_payload(db_path: str | Path, payload: dict[str, Any], actor: str = "pro-cli") -> dict[str, Any]:
    """Ingest immutable Pro Compute Run Receipts, Dataset hashes, Zotero snapshots, or real mission bundles."""
    now = utcnow()
    counts = {"runs": 0, "datasets": 0, "zotero": 0, "missions": 0, "claims": 0, "gates": 0}
    with connect(db_path) as con:
        for m in payload.get("missions") or []:
            mid = str(m["id"])
            proto_text = str(m.get("protocol_text") or m.get("question") or m["title"])
            proto_sha = str(m.get("protocol_sha256") or sha256_text(proto_text))
            con.execute(
                """INSERT INTO missions(id, code, title, question, status, stage, next_action, last_decision,
                   protocol_version, protocol_text, protocol_sha256, protocol_note, protocol_updated, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                     title=excluded.title, question=excluded.question, status=excluded.status, stage=excluded.stage,
                     next_action=excluded.next_action, last_decision=excluded.last_decision,
                     protocol_version=excluded.protocol_version, protocol_sha256=excluded.protocol_sha256,
                     protocol_note=excluded.protocol_note, protocol_updated=excluded.protocol_updated, updated_at=excluded.updated_at""",
                (
                    mid, m["code"], m["title"], m.get("question", ""), m.get("status", "Active Research"),
                    m.get("stage", "Active Research"), m.get("next_action", ""), m.get("last_decision", ""),
                    m.get("protocol_version", "v1.0-frozen"), proto_text, proto_sha, m.get("protocol_note", ""),
                    m.get("protocol_updated", now[:10]), m.get("created_at", now), now,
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
            for dec in m.get("decisions") or []:
                did = str(dec.get("id") or new_id("dec"))
                con.execute(
                    """INSERT OR IGNORE INTO decisions(id, mission_id, date, author, title, alternatives, rationale, next_step, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (did, mid, dec.get("date", now[:10]), dec.get("author", "Mujtaba"), dec["title"], dec.get("alternatives", ""), dec.get("rationale", ""), dec.get("next_step", ""), now),
                )
            for cl in m.get("claims") or []:
                cid = str(cl.get("id") or new_id("cl"))
                con.execute(
                    """INSERT OR IGNORE INTO claims(id, mission_id, source_id, statement, category, source_title, zotero_key, pmid,
                       reading_scope, study_context, limitations, counterpoint, author, review_status, stale, stale_reason, created_at, updated_at)
                       VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        cid, mid, cl["statement"], cl.get("category", "Published finding"), cl.get("source_title", ""),
                        cl.get("zotero_key", ""), cl.get("pmid", ""), cl.get("reading_scope", "Abstract only"),
                        cl.get("study_context", ""), cl.get("limitations", ""), cl.get("counterpoint", ""),
                        cl.get("author", "Ishtar"), cl.get("review_status", "ai_suggestion"),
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
            rid = str(run.get("id") or new_id("run"))
            con.execute(
                """INSERT INTO runs(id, mission_id, script, tool, git_commit, env_lock, host, ran_at, gate_status, peak_ram_mb, summary, params_json, outputs_json, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET gate_status=excluded.gate_status, summary=excluded.summary, outputs_json=excluded.outputs_json""",
                (
                    rid, run["mission_id"], run["script"], run.get("tool", "python"), run.get("git_commit", ""),
                    run.get("env_lock", ""), run.get("host", "MacBook Pro"), run.get("ran_at", now),
                    run.get("gate_status", "PASS"), float(run.get("peak_ram_mb", 0)), run.get("summary", ""),
                    json.dumps(run.get("params") or {}, ensure_ascii=False),
                    json.dumps(run.get("outputs") or [], ensure_ascii=False),
                    now,
                ),
            )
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
            con.execute(
                """INSERT OR IGNORE INTO pharmacology(id, mission_id, compound, formula, chembl_id, target, organism, assay_id,
                   activity_type, relation, value, units, source_doc, pk_ceiling_ok, ruler_pct, note, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    pid, p.get("mission_id"), p["compound"], p.get("formula", ""), p.get("chembl_id", ""),
                    p.get("target", ""), p.get("organism", "Homo sapiens"), p.get("assay_id", ""),
                    p.get("activity_type", "IC50"), p.get("relation", "="), str(p.get("value", "")),
                    p.get("units", "nM"), p.get("source_doc", ""), 1 if p.get("pk_ceiling_ok", True) else 0,
                    int(p.get("ruler_pct", 30)), p.get("note", ""), now,
                ),
            )

        for s in payload.get("intake") or []:
            sid = str(s.get("id") or new_id("sig"))
            con.execute(
                """INSERT OR IGNORE INTO intake(id, mission_id, kind, source, title, authors, id_ref, zotero_key, summary, state, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (sid, s.get("mission_id"), s.get("kind", "Paper"), s.get("source", ""), s["title"], s.get("authors", ""), s.get("id_ref", ""), s.get("zotero_key", ""), s.get("summary", ""), s.get("state", "new"), now, now),
            )

        for o in payload.get("opportunities") or []:
            oid = str(o.get("id") or new_id("opp"))
            con.execute(
                """INSERT OR IGNORE INTO opportunities(id, mission_id, org, title, opp_type, funding_kind, eligibility, eligibility_rationale,
                   deadline, last_checked, next_action, source_url, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (oid, o.get("mission_id"), o["org"], o["title"], o.get("opp_type", "Grant"), o.get("funding_kind", "Cash"), o.get("eligibility", "Unknown"), o.get("eligibility_rationale", ""), o.get("deadline", "Unverified"), o.get("last_checked", now[:10]), o.get("next_action", ""), o.get("source_url", ""), now, now),
            )

        z_total = con.execute("SELECT COUNT(*) FROM zotero_cache").fetchone()[0]
        pro_meta = {"last_sync_at": now, "host": str(payload.get("host") or "MacBook Pro"), "zotero_count": z_total}
        con.execute(
            "INSERT INTO company_meta(key, value_json, updated_at) VALUES ('pro_status', ?, ?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at",
            (json.dumps(pro_meta), now),
        )
        log_audit(con, actor, "pro_ingest", "pro", pro_meta["host"], counts)
    return {"ok": True, "counts": counts, "synced_at": now}
