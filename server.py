#!/usr/bin/env python3
"""Forge ZGTX — Standalone Science Workbench HTTP Server (Python 3 stdlib)."""
from __future__ import annotations

import hmac
import json
import mimetypes
import os
import re
import sqlite3
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from zgtx import connectors, db, rocrate

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
MAX_BODY = 2_000_000


def read_version() -> str:
    vf = ROOT / "VERSION"
    return vf.read_text(encoding="utf-8").strip() if vf.is_file() else "1.0.0"


def read_deploy_commit() -> str:
    df = ROOT / "DEPLOYED"
    if df.is_file():
        for line in df.read_text(encoding="utf-8").splitlines():
            if line.startswith("commit="):
                return line.split("=", 1)[1].strip()
    return "source"


def actor_from_headers(headers) -> str:
    for key in ("X-Forge-User-Name", "X-Forge-User", "X-Forge-User-Id"):
        val = headers.get(key)
        if val and val.strip():
            return val.strip()[:80]
    return "Mujtaba"


def verify_pro_token(headers) -> tuple[bool, int, str]:
    expected = str(os.environ.get("ZGTX_PRO_TOKEN") or "").strip()
    if not expected:
        return False, HTTPStatus.SERVICE_UNAVAILABLE, "pro_token_not_configured"
    auth = str(headers.get("Authorization") or "")
    if not auth.startswith("Bearer "):
        return False, HTTPStatus.UNAUTHORIZED, "bearer_token_required"
    supplied = auth[7:].strip()
    if not hmac.compare_digest(supplied, expected):
        return False, HTTPStatus.UNAUTHORIZED, "invalid_bearer_token"
    return True, HTTPStatus.OK, "ok"


class ZgtxHandler(BaseHTTPRequestHandler):
    server_version = "ForgeZGTX/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        if os.environ.get("ZGTX_QUIET") != "1":
            super().log_message(fmt, *args)

    @property
    def db_path(self) -> Path:
        return self.server.db_path  # type: ignore[attr-defined]

    def _send_json(self, status: int, data: Any) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, status: int, content_type: str, raw: bytes, extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > MAX_BODY:
            raise ValueError("Payload too large")
        raw = self.rfile.read(length) if length else b"{}"
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON object expected")
        return parsed

    def _serve_static(self, rel_path: str) -> None:
        clean = rel_path.lstrip("/") or "index.html"
        if ".." in Path(clean).parts:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_path"})
            return
        target = (WEB_DIR / clean).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            if "." not in Path(clean).name:
                target = WEB_DIR / "index.html"
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype = f"{ctype}; charset=utf-8"
        cache = "public, max-age=3600" if target.suffix in (".png", ".ico", ".svg") else "no-cache"
        self._send_bytes(HTTPStatus.OK, ctype, target.read_bytes(), {"Cache-Control": cache})

    def do_GET(self) -> None:
        try:
            parts = urlsplit(self.path)
            path = parts.path
            qs = parse_qs(parts.query)

            if path == "/api/health":
                with db.connect(self.db_path) as con:
                    m_cnt = con.execute("SELECT COUNT(*) FROM missions").fetchone()[0]
                    r_cnt = con.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
                self._send_json(HTTPStatus.OK, {
                    "ok": True,
                    "app_id": "zgtx",
                    "name": "Forge ZGTX",
                    "version": read_version(),
                    "commit": read_deploy_commit(),
                    "missions": m_cnt,
                    "runs": r_cnt,
                })
                return

            if path == "/api/state":
                state = db.get_full_state(self.db_path)
                state["version"] = read_version()
                state["commit"] = read_deploy_commit()
                state["hal"] = connectors.read_hal_website_status()
                self._send_json(HTTPStatus.OK, state)
                return

            if path == "/api/hal/website":
                self._send_json(HTTPStatus.OK, connectors.read_hal_website_status())
                return

            if path == "/api/lookup/europepmc":
                q = (qs.get("q") or [""])[0]
                self._send_json(HTTPStatus.OK, connectors.lookup_europepmc(q))
                return

            if path == "/api/lookup/chembl":
                q = (qs.get("q") or [""])[0]
                self._send_json(HTTPStatus.OK, connectors.lookup_chembl(q))
                return

            m_exp = re.fullmatch(r"/api/missions/([^/]+)/export", path)
            if m_exp:
                res = rocrate.export_mission_zip(self.db_path, m_exp.group(1))
                if not res:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "mission_not_found"})
                    return
                fname, blob = res
                self._send_bytes(
                    HTTPStatus.OK,
                    "application/zip",
                    blob,
                    {"Content-Disposition": f'attachment; filename="{fname}"', "Cache-Control": "no-store"},
                )
                return

            m_man = re.fullmatch(r"/api/missions/([^/]+)/rocrate-manifest", path)
            if m_man:
                state = db.get_full_state(self.db_path)
                mission = next((m for m in state["missions"] if m["id"] == m_man.group(1)), None)
                if not mission:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "mission_not_found"})
                    return
                self._send_json(HTTPStatus.OK, rocrate.build_ro_crate_metadata(mission))
                return

            if path.startswith("/api/"):
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return

            self._serve_static(path)
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"{type(exc).__name__}: {exc}"})

    def do_POST(self) -> None:
        try:
            path = urlsplit(self.path).path
            actor = actor_from_headers(self.headers)

            if path == "/api/pro/ingest":
                ok, status, err = verify_pro_token(self.headers)
                if not ok:
                    self._send_json(status, {"error": err})
                    return
                body = self._read_json()
                result = db.ingest_pro_payload(self.db_path, body, actor=str(body.get("actor") or "pro-cli"))
                self._send_json(HTTPStatus.OK, result)
                return

            body = self._read_json()

            if path == "/api/missions":
                self._send_json(HTTPStatus.CREATED, db.create_mission(self.db_path, body, actor=actor))
                return

            if path == "/api/missions/import":
                self._send_json(HTTPStatus.OK, rocrate.restore_mission_bundle(self.db_path, body, actor=actor))
                return

            m = re.fullmatch(r"/api/missions/([^/]+)/ideas", path)
            if m:
                self._send_json(HTTPStatus.CREATED, db.create_idea(self.db_path, m.group(1), body, actor=actor))
                return

            m = re.fullmatch(r"/api/missions/([^/]+)/claims", path)
            if m:
                self._send_json(HTTPStatus.CREATED, db.create_claim(self.db_path, m.group(1), body, actor=actor))
                return

            m = re.fullmatch(r"/api/missions/([^/]+)/decisions", path)
            if m:
                self._send_json(HTTPStatus.CREATED, db.create_decision(self.db_path, m.group(1), body, actor=actor))
                return

            m = re.fullmatch(r"/api/missions/([^/]+)/flag-stale", path)
            if m:
                affected = db.flag_mission_claims_stale(
                    self.db_path, m.group(1), str(body.get("reason") or "Source or dataset updated"), actor=actor
                )
                self._send_json(HTTPStatus.OK, {"ok": True, "affected_claims": affected})
                return

            if path == "/api/opportunities":
                self._send_json(HTTPStatus.CREATED, db.create_opportunity(self.db_path, body, actor=actor))
                return

            if path == "/api/intake":
                self._send_json(HTTPStatus.CREATED, db.upsert_intake(self.db_path, body, actor=str(body.get("actor") or actor)))
                return

            if path == "/api/pharmacology":
                self._send_json(HTTPStatus.CREATED, db.add_pharmacology(self.db_path, body, actor=actor))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except sqlite3.IntegrityError as exc:
            self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"{type(exc).__name__}: {exc}"})

    def do_PATCH(self) -> None:
        try:
            path = urlsplit(self.path).path
            actor = actor_from_headers(self.headers)
            body = self._read_json()

            m = re.fullmatch(r"/api/missions/([^/]+)", path)
            if m:
                rec = db.update_mission(self.db_path, m.group(1), body, actor=actor)
                self._send_json(HTTPStatus.OK if rec else HTTPStatus.NOT_FOUND, rec or {"error": "not_found"})
                return

            m = re.fullmatch(r"/api/ideas/([^/]+)", path)
            if m:
                rec = db.update_idea(self.db_path, m.group(1), body, actor=actor)
                self._send_json(HTTPStatus.OK if rec else HTTPStatus.NOT_FOUND, rec or {"error": "not_found"})
                return

            m = re.fullmatch(r"/api/claims/([^/]+)", path)
            if m:
                rec = db.update_claim(self.db_path, m.group(1), body, actor=actor)
                self._send_json(HTTPStatus.OK if rec else HTTPStatus.NOT_FOUND, rec or {"error": "not_found"})
                return

            m = re.fullmatch(r"/api/opportunities/([^/]+)", path)
            if m:
                rec = db.update_opportunity(self.db_path, m.group(1), body, actor=actor)
                self._send_json(HTTPStatus.OK if rec else HTTPStatus.NOT_FOUND, rec or {"error": "not_found"})
                return

            m = re.fullmatch(r"/api/intake/([^/]+)", path)
            if m:
                rec = db.update_intake_state(self.db_path, m.group(1), str(body.get("state") or ""), body.get("mission_id"), actor=actor)
                self._send_json(HTTPStatus.OK if rec else HTTPStatus.NOT_FOUND, rec or {"error": "not_found"})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"{type(exc).__name__}: {exc}"})


def create_server(host: str = "127.0.0.1", port: int = 19380, data_root: str | Path | None = None) -> ThreadingHTTPServer:
    db_path = db.resolve_db_path(data_root)
    db.init_db(db_path)
    srv = ThreadingHTTPServer((host, port), ZgtxHandler)
    srv.db_path = db_path  # type: ignore[attr-defined]
    return srv


def main() -> int:
    host = os.environ.get("ZGTX_HOST", "127.0.0.1")
    port = int(os.environ.get("ZGTX_PORT", "19380"))
    srv = create_server(host=host, port=port)
    print(f"Forge ZGTX v{read_version()} listening on http://{host}:{port} (db={srv.db_path})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
