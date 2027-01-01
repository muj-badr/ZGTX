"""Command line: `zgtx --help`."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from zgtx import __version__, connectors, db, receipts, rocrate, zotero
from zgtx.config import load_config

CLIENT_ENV = Path.home() / ".config" / "zgtx" / "client.env"
MAX_BYTES = 5 * 1024 * 1024


def _client_env(path: Path) -> dict[str, str]:
    """ZGTX_SERVER / ZGTX_TOKEN for talking to a remote zgtx server; the environment wins over the file."""
    vals: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
    vals.update({k: v for k, v in os.environ.items() if k in ("ZGTX_SERVER", "ZGTX_TOKEN")})
    return vals


def _post(server: str, token: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    req = urllib.request.Request(
        server.rstrip("/") + path,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}", "User-Agent": f"zgtx-cli/{__version__}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise SystemExit(f"{server}{path}: response too large")
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"{server}{path}: HTTP {exc.code} {exc.read(1024).decode('utf-8', 'replace')[:300]}") from None


def _print(data: Any) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    command: list[str] = []
    if "--" in argv:  # everything after -- is the command for `zgtx run`
        i = argv.index("--")
        argv, command = argv[:i], argv[i + 1:]

    ap = argparse.ArgumentParser(prog="zgtx", description="A provenance ledger for research projects.")
    ap.add_argument("--version", action="version", version=f"zgtx {__version__}")
    ap.add_argument("--data-root", help="data folder (default: $ZGTX_DATA_ROOT or ~/.local/share/zgtx)")
    ap.add_argument("--server", help="send to this zgtx server instead of the local database (or ZGTX_SERVER)")
    ap.add_argument("--client-env", default=str(CLIENT_ENV), help="file with ZGTX_SERVER and ZGTX_TOKEN")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create the data folder and database")
    p = sub.add_parser("serve", help="run the web app and API")
    p.add_argument("--host")
    p.add_argument("--port", type=int)
    p = sub.add_parser("mcp", help="MCP server on stdin/stdout for a local AI agent")
    p.add_argument("--as", dest="agent", required=True, help="the agent's name, recorded on everything it adds")

    p = sub.add_parser("lookup", help="search Europe PMC or ChEMBL")
    p.add_argument("service", choices=["europepmc", "chembl"])
    p.add_argument("query")

    p = sub.add_parser("mission", help="list or add missions")
    msub = p.add_subparsers(dest="mcmd", required=True)
    msub.add_parser("list")
    p = msub.add_parser("add")
    p.add_argument("title")
    p.add_argument("--question", default="")
    p.add_argument("--agent-entries", choices=["review", "direct"], required=True,
                   help="review: agents' entries wait as drafts; direct: they go straight in, marked with the agent's name")

    p = sub.add_parser("source", help="add a source to a mission")
    ssub = p.add_subparsers(dest="scmd", required=True)
    p = ssub.add_parser("add")
    p.add_argument("mission_id")
    p.add_argument("--doi", default="")
    p.add_argument("--pmid", default="")
    p.add_argument("--title", default="", help="needed when there is no DOI or PMID")
    p.add_argument("--reading-scope", default="Abstract only")

    p = sub.add_parser("claim", help="add a claim to a mission")
    csub = p.add_subparsers(dest="ccmd", required=True)
    p = csub.add_parser("add")
    p.add_argument("mission_id")
    p.add_argument("statement")
    p.add_argument("--source", dest="source_id")
    p.add_argument("--counterpoint", default="")
    p.add_argument("--limitations", default="")
    p.add_argument("--reading-scope", default="Abstract only")

    p = sub.add_parser("gate", help="set a gate's state")
    gsub = p.add_subparsers(dest="gcmd", required=True)
    p = gsub.add_parser("set")
    p.add_argument("mission_id")
    p.add_argument("code")
    p.add_argument("state", choices=sorted(db.GATE_STATES))
    p.add_argument("--name", default="")
    p.add_argument("--detail", default="")

    p = sub.add_parser("run", help="run a command and record a receipt: zgtx run MISSION -- python analysis.py")
    p.add_argument("mission_id")
    p.add_argument("--tool", default="python")
    p.add_argument("--input", dest="inputs", action="append", help="input file to hash (repeatable)")
    p.add_argument("--output", dest="outputs", action="append", help="output file to hash (repeatable)")
    p.add_argument("--run-id")

    p = sub.add_parser("export", help="export a mission as an RO-Crate zip")
    p.add_argument("mission_id")
    p.add_argument("-o", "--out")

    p = sub.add_parser("zotero", help="index a local Zotero library (read-only)")
    zsub = p.add_subparsers(dest="zcmd", required=True)
    p = zsub.add_parser("sync")
    p.add_argument("--path", default=str(zotero.DEFAULT_ZOTERO))

    p = sub.add_parser("token", help="API tokens for agents and the CLI")
    tsub = p.add_subparsers(dest="tcmd", required=True)
    p = tsub.add_parser("add")
    p.add_argument("name")
    p.add_argument("--kind", choices=["agent", "person"], required=True)
    tsub.add_parser("list")
    p = tsub.add_parser("revoke")
    p.add_argument("name_or_id")

    a = ap.parse_args(argv)
    cfg = load_config(data_root=a.data_root)
    dbp = cfg.db_path
    db.init_db(dbp)
    me = {"actor": cfg.owner, "actor_kind": "person"}
    client = _client_env(Path(a.client_env).expanduser())
    server = a.server or client.get("ZGTX_SERVER", "")

    def remote() -> tuple[str, str]:
        if not client.get("ZGTX_TOKEN"):
            raise SystemExit("ZGTX_TOKEN is not set (environment or --client-env file)")
        return server, client["ZGTX_TOKEN"]

    if a.cmd == "init":
        print(f"zgtx {__version__} ready: {dbp}")
    elif a.cmd == "serve":
        from zgtx.server import serve
        cfg.host = a.host or cfg.host
        cfg.port = a.port if a.port is not None else cfg.port
        return serve(cfg, commit=os.environ.get("ZGTX_COMMIT", "source"))
    elif a.cmd == "mcp":
        from zgtx.auth import Actor
        from zgtx.mcp import serve_stdio
        serve_stdio(dbp, Actor(a.agent, "agent"), cfg)
    elif a.cmd == "lookup":
        _print(connectors.lookup_europepmc(a.query) if a.service == "europepmc" else connectors.lookup_chembl(a.query))
    elif a.cmd == "mission" and a.mcmd == "list":
        for m in db.list_missions(dbp):
            c = m["counts"]
            print(f"{m['id']}\t{m['code']}\t{m['title']}\t{m['agent_entries']}\tclaims={c['claims']} runs={c['runs']} drafts={c['drafts']}")
    elif a.cmd == "mission":
        _print(db.create_mission(dbp, {"title": a.title, "question": a.question, "agent_entries": a.agent_entries}, **me))
    elif a.cmd == "source":
        payload: dict[str, Any] = {"doi": a.doi, "pmid": a.pmid, "title": a.title, "reading_scope": a.reading_scope}
        if a.doi or a.pmid:
            work = connectors.fetch_work(a.doi, a.pmid)
            if not work and not a.title:
                raise SystemExit("not found in Europe PMC; pass --title to add it by hand")
            for key in ("title", "authors", "venue", "year", "url", "doi", "pmid", "source_type"):
                if work and work.get(key) and not payload.get(key):
                    payload[key] = work[key]
        _print(db.create_source(dbp, a.mission_id, payload, **me))
    elif a.cmd == "claim":
        _print(db.create_claim(dbp, a.mission_id, {"statement": a.statement, "source_id": a.source_id, "counterpoint": a.counterpoint,
                                                   "limitations": a.limitations, "reading_scope": a.reading_scope}, **me))
    elif a.cmd == "gate":
        _print(db.set_gate(dbp, a.mission_id, a.code, {"state": a.state, **({"name": a.name} if a.name else {}), **({"detail": a.detail} if a.detail else {})}, **me))
    elif a.cmd == "run":
        rc, run = receipts.run_command(command, tool=a.tool, inputs=a.inputs, outputs=a.outputs, run_id=a.run_id)
        if server:
            res = _post(*remote(), f"/api/missions/{a.mission_id}/runs", run)
        else:
            res = db.add_run(dbp, a.mission_id, run, **me)
        print(f"zgtx: receipt {res['id']} recorded ({run['gate_status']})", file=sys.stderr)
        return rc
    elif a.cmd == "export":
        res = rocrate.export_mission_zip(dbp, a.mission_id, creator=cfg.owner, org=cfg.org)
        if not res:
            raise SystemExit("mission not found")
        fname, blob = res
        out = Path(a.out or fname)
        out.write_bytes(blob)
        print(out)
    elif a.cmd == "zotero":
        items = zotero.read_local_zotero(Path(a.path).expanduser())
        payload = {"host": os.uname().nodename.split(".")[0], "zotero": items}
        _print(_post(*remote(), "/api/ingest", payload) if server else db.ingest_payload(dbp, payload, **me))
    elif a.cmd == "token" and a.tcmd == "add":
        row, plaintext = db.create_token(dbp, a.name, a.kind)
        print(f"{row['name']} ({row['kind']}): {plaintext}\nShown once. Use it as: Authorization: Bearer <token>")
    elif a.cmd == "token" and a.tcmd == "list":
        for t in db.list_tokens(dbp):
            print(f"{t['id']}\t{t['name']}\t{t['kind']}\tcreated {t['created_at']}\tlast used {t['last_used_at'] or '-'}\t{'revoked' if t['revoked_at'] else 'live'}")
    elif a.cmd == "token":
        print(f"revoked {db.revoke_token(dbp, a.name_or_id)}")
    return 0
