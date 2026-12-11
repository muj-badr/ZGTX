"""Model Context Protocol server: lets any AI agent read projects and add entries.

One handler (`handle_message`) behind two transports: newline-delimited JSON-RPC on
stdio (`serve_stdio`) and Streamable HTTP with plain JSON replies (`handle_http`).
"""
from __future__ import annotations

import json
import sys
from typing import Any, Callable

from . import __version__, connectors, db

SUPPORTED_VERSIONS = ["2025-06-18", "2025-03-26", "2024-11-05"]

INSTRUCTIONS = (
    "zgtx is a research-provenance log. Read projects with list_missions and get_mission, then add "
    "sources, claims, ideas, decisions and runs. Every entry you add is recorded with your agent name. "
    "In projects set to \"review\", your entries wait as drafts until a person approves them; in "
    "\"direct\" projects they go straight in, marked as agent entries."
)

_S = {"type": "string"}


def _schema(props: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": required}


def _d(description: str) -> dict[str, Any]:
    return {"type": "string", "description": description}


_MID = _d("Project (mission) id, from list_missions.")
_LIST = {"type": "array", "items": _S}


def _writer(fn: Callable, keys: list[str]) -> Callable:
    """Build a handler that copies only whitelisted keys, so agents cannot set review_status or author."""
    def run(db_path, actor, cfg, a: dict[str, Any]) -> Any:
        mid = a.get("mission_id")
        if not isinstance(mid, str) or not mid:
            raise ValueError("mission_id is required")
        payload = {k: a[k] for k in keys if a.get(k) not in (None, "")}
        return fn(db_path, mid, payload, actor=actor.name, actor_kind=actor.kind)
    return run


def _run_record(db_path, actor, cfg, a: dict[str, Any]) -> Any:
    keys = ["script", "summary", "gate_status", "tool", "git_commit", "params", "inputs", "outputs"]
    mid = a.get("mission_id")
    if not isinstance(mid, str) or not mid:
        raise ValueError("mission_id is required")
    run = {k: a[k] for k in keys if a.get(k) not in (None, "")}
    return db.add_run(db_path, mid, run, actor=actor.name, actor_kind=actor.kind)


def _get_mission(db_path, actor, cfg, a: dict[str, Any]) -> Any:
    m = db.get_mission(db_path, str(a.get("mission_id", "")))
    if m is None:
        raise ValueError("mission not found")
    return m


def _lookup(fn_name: str) -> Callable:
    def run(db_path, actor, cfg, a: dict[str, Any]) -> Any:
        q = a.get("query")
        if not isinstance(q, str) or not q.strip():
            raise ValueError("query is required")
        return getattr(connectors, fn_name)(q, int(a.get("limit") or 8))
    return run


_CLAIM_KEYS = ["statement", "source_id", "source_title", "pmid", "reading_scope", "study_context",
               "limitations", "counterpoint", "category"]
_SOURCE_KEYS = ["title", "doi", "pmid", "authors", "venue", "year", "url", "reading_scope"]

# name -> (description, inputSchema, handler)
TOOLS: dict[str, tuple[str, dict[str, Any], Callable]] = {
    "list_missions": (
        "List all projects (missions) with counts of claims, sources, runs, decisions and drafts. Read-only.",
        _schema({}, []),
        lambda db_path, actor, cfg, a: {"missions": db.list_missions(db_path)},
    ),
    "get_mission": (
        "Get one project in full: ideas, gates, sources, claims, decisions, datasets and runs. Read-only.",
        _schema({"mission_id": _MID}, ["mission_id"]),
        _get_mission,
    ),
    "search_literature": (
        "Search Europe PMC for papers. Read-only; nothing is written to the project.",
        _schema({"query": _d("Search text."), "limit": {"type": "integer", "description": "Max results (default 8)."}}, ["query"]),
        _lookup("lookup_europepmc"),
    ),
    "lookup_compound": (
        "Look up a compound in ChEMBL. Read-only; nothing is written to the project.",
        _schema({"query": _d("Compound name or identifier."), "limit": {"type": "integer", "description": "Max results (default 8)."}}, ["query"]),
        _lookup("lookup_chembl"),
    ),
    "add_source": (
        "Write a new source (paper, dataset, page) into a project. The entry is recorded with your agent name.",
        _schema({
            "mission_id": _MID, "title": _d("Title of the source."), "doi": _S, "pmid": _S,
            "authors": _S, "venue": _S, "year": {"type": ["integer", "string"]}, "url": _S,
            "reading_scope": _d("What you actually read: abstract, full text, figures, etc."),
        }, ["mission_id", "title"]),
        _writer(db.create_source, _SOURCE_KEYS),
    ),
    "add_claim": (
        "Write a new claim into a project, tied to a source. The entry is recorded with your agent name; "
        "in review projects it is saved as a draft (ai_suggestion) until a person approves it.",
        _schema({
            "mission_id": _MID, "statement": _d("The claim, in one clear sentence."),
            "source_id": _d("Id of an existing source in this project."),
            "source_title": _d("Source title, if you have no source_id."), "pmid": _S,
            "reading_scope": _d("What you actually read: abstract, full text, figures, etc."),
            "study_context": _d("Species, model, dose, population, design."),
            "limitations": _S, "counterpoint": _S, "category": _S,
        }, ["mission_id", "statement"]),
        _writer(db.create_claim, _CLAIM_KEYS),
    ),
    "add_idea": (
        "Write a new idea into a project. The entry is recorded with your agent name.",
        _schema({"mission_id": _MID, "title": _S, "rationale": _S}, ["mission_id", "title"]),
        _writer(db.create_idea, ["title", "rationale"]),
    ),
    "add_decision": (
        "Write a new decision into a project. The entry is recorded with your agent name; in review "
        "projects it is a draft and does not change the project's next action until a person approves it.",
        _schema({"mission_id": _MID, "title": _S, "rationale": _S, "alternatives": _S, "next_step": _S}, ["mission_id", "title"]),
        _writer(db.create_decision, ["title", "rationale", "alternatives", "next_step"]),
    ),
    "record_run": (
        "Record an analysis run (script, inputs, outputs, git commit) in a project. The entry is "
        "recorded with your agent name.",
        _schema({
            "mission_id": _MID, "script": _d("Script or command that was run."), "summary": _S,
            "gate_status": _S, "tool": _S, "git_commit": _S,
            "params": {"type": "object", "description": "Parameters used."},
            "inputs": {**_LIST, "description": "Input file paths or ids."},
            "outputs": {**_LIST, "description": "Output file paths or ids."},
        }, ["mission_id", "script"]),
        _run_record,
    ),
}


def _ok(rid: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def _call_tool(params: Any, db_path, actor, cfg) -> dict[str, Any]:
    if not isinstance(params, dict) or not isinstance(params.get("name"), str):
        raise TypeError("name is required")
    args = params.get("arguments") or {}
    if not isinstance(args, dict):
        raise TypeError("arguments must be an object")
    tool = TOOLS.get(params["name"])
    try:
        if tool is None:
            raise ValueError(f"unknown tool: {params['name']}")
        out = tool[2](db_path, actor, cfg, args)
        return {"content": [{"type": "text", "text": json.dumps(out, default=str)}], "structuredContent": out}
    except Exception as exc:  # tool failures are results, not protocol errors
        return {"content": [{"type": "text", "text": str(exc) or exc.__class__.__name__}], "isError": True}


def handle_message(msg: Any, db_path, actor, cfg) -> dict[str, Any] | None:
    if not isinstance(msg, dict) or not isinstance(msg.get("method"), str):
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "invalid request")
    method, rid, params = msg["method"], msg.get("id"), msg.get("params") or {}
    if "id" not in msg:
        return None  # notification
    if method == "initialize":
        want = params.get("protocolVersion") if isinstance(params, dict) else None
        return _ok(rid, {
            "protocolVersion": want if want in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0],
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "zgtx", "version": __version__},
            "instructions": INSTRUCTIONS,
        })
    if method == "ping":
        return _ok(rid, {})
    if method == "tools/list":
        return _ok(rid, {"tools": [{"name": n, "description": d, "inputSchema": s} for n, (d, s, _) in TOOLS.items()]})
    if method == "tools/call":
        try:
            return _ok(rid, _call_tool(params, db_path, actor, cfg))
        except TypeError as exc:
            return _err(rid, -32602, str(exc))
    return _err(rid, -32601, f"method not found: {method}")


def handle_http(body: bytes, db_path, actor, cfg) -> tuple[int, bytes | None]:
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return 200, json.dumps(_err(None, -32700, "parse error")).encode()
    batch = isinstance(data, list)
    if batch and not data:
        return 200, json.dumps(_err(None, -32600, "empty batch")).encode()
    replies = [r for r in (handle_message(m, db_path, actor, cfg) for m in (data if batch else [data])) if r]
    if not replies:
        return 202, None
    return 200, json.dumps(replies if batch else replies[0]).encode()


def serve_stdio(db_path, actor, cfg, stdin=sys.stdin, stdout=sys.stdout) -> None:
    for line in stdin:
        if not line.strip():
            continue
        status, out = handle_http(line.encode(), db_path, actor, cfg)
        if out is not None:
            stdout.write(out.decode() + "\n")
            stdout.flush()
