"""HTTP server: JSON API, MCP endpoint and the web UI (Python standard library only)."""
from __future__ import annotations

import json
import mimetypes
import re
import sqlite3
import sys
import urllib.error
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, unquote, urlsplit

from zgtx import __version__, addons, auth, connectors, db, mcp, rocrate
from zgtx.config import Config, load_config

WEB_DIR = Path(__file__).resolve().parent / "web"
MAX_BODY = 2_000_000

Handler = Callable[["ZgtxHandler", tuple[str, ...], dict[str, list[str]], dict[str, Any]], tuple[int, Any]]


def _one(qs: dict[str, list[str]], key: str) -> str:
    return (qs.get(key) or [""])[0]


class ZgtxHandler(BaseHTTPRequestHandler):
    server_version = f"zgtx/{__version__}"
    timeout = 30

    # --- plumbing -------------------------------------------------------
    @property
    def cfg(self) -> Config:
        return self.server.cfg  # type: ignore[attr-defined]

    @property
    def db_path(self) -> Path:
        return self.server.cfg.db_path  # type: ignore[attr-defined]

    @property
    def registry(self) -> addons.Registry:
        return self.server.registry  # type: ignore[attr-defined]

    @property
    def authn(self) -> auth.Authenticator:
        return self.server.authn  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:
        if not getattr(self.server, "quiet", False):
            super().log_message(fmt, *args)

    def _send(self, status: int, content_type: str, raw: bytes, headers: dict[str, Any] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        for k, v in (headers or {}).items():
            for item in v if isinstance(v, list) else [v]:
                self.send_header(k, item)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def _json(self, status: int, data: Any) -> None:
        self._send(status, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode("utf-8"), {"Cache-Control": "no-store"})

    def _body_bytes(self) -> bytes:
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > MAX_BODY:
            raise ValueError("payload too large")
        return self.rfile.read(length) if length else b""

    def _body_json(self) -> dict[str, Any]:
        raw = self._body_bytes() or b"{}"
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON object expected")
        return parsed

    def _static(self, rel: str) -> None:
        clean = unquote(rel).lstrip("/") or "index.html"
        if ".." in Path(clean).parts or "\\" in clean:
            self._json(HTTPStatus.BAD_REQUEST, {"error": "invalid_path"})
            return
        for base in [d for d in (self.cfg.theme_dir, WEB_DIR) if d]:
            target = (base / clean).resolve()
            if target.is_relative_to(base.resolve()) and target.is_file():
                break
        else:
            if "." in Path(clean).name:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return
            theme_index = self.cfg.theme_dir / "index.html" if self.cfg.theme_dir else None
            target = theme_index if theme_index and theme_index.is_file() else WEB_DIR / "index.html"
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            ctype += "; charset=utf-8"
        cache = "public, max-age=3600" if target.suffix in (".png", ".ico", ".svg", ".woff2") else "no-cache"
        self._send(HTTPStatus.OK, ctype, target.read_bytes(), {"Cache-Control": cache})

    # --- dispatch -------------------------------------------------------
    def _dispatch(self, method: str) -> None:
        try:
            parts = urlsplit(self.path)
            path, qs = parts.path, parse_qs(parts.query)
            cookie = self.headers.get("Cookie")

            if method == "GET" and path == "/api/health":
                self._health()
                return
            prefix = self.cfg.token_prefix
            if prefix and (path == prefix or path.startswith(prefix + "/")):
                # A path the proxy lets through without its sign-in: only API tokens count here, never proxy headers or cookies.
                path = path[len(prefix):] or "/"
                if not self.authn.is_bearer(self.headers) or not (path.startswith("/api/") or path == "/mcp"):
                    self._json(HTTPStatus.UNAUTHORIZED, {"error": "token_required"})
                    return
            handled = self.authn.handle(method, path, qs, self.headers, cookie)
            if handled:
                status, headers, body = handled
                self._send(status, headers.pop("Content-Type", "text/plain; charset=utf-8"), body, headers)
                return

            is_api = path.startswith("/api/") or path == "/mcp"
            actor = self.authn.identify(self.headers, cookie)
            if actor is None:
                login = self.authn.login_url(path if not is_api else "/")
                if not is_api and login and method == "GET":
                    self._send(HTTPStatus.FOUND, "text/plain; charset=utf-8", b"", {"Location": self.authn.login_url(self.path)})
                    return
                self._json(HTTPStatus.UNAUTHORIZED, {"error": "sign_in_required", "login": login})
                return
            self.actor = actor

            if method not in ("GET", "HEAD") and not self.authn.is_bearer(self.headers):
                # Cookie or proxy sessions: a JSON content type cannot be sent cross-site without CORS, so this blocks CSRF.
                if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                    self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "json_required"})
                    return

            if path == "/mcp" and method == "POST":
                status, raw = mcp.handle_http(self._body_bytes(), self.db_path, actor, self.cfg)
                if raw is None:
                    self._send(status, "text/plain", b"")
                else:
                    self._send(status, "application/json", raw, {"Cache-Control": "no-store"})
                return

            if not is_api:
                if method in ("GET", "HEAD"):
                    if path == "/addons.js":
                        self._send(HTTPStatus.OK, "application/javascript; charset=utf-8", self.registry.script_bundle(), {"Cache-Control": "no-cache"})
                    else:
                        self._static(path)
                else:
                    self._json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "method_not_allowed"})
                return

            for m, pattern, fn in ROUTES:
                hit = pattern.fullmatch(path)
                if m == method and hit:
                    body = self._body_json() if method in ("POST", "PUT", "PATCH") else {}
                    groups = tuple(unquote(g) for g in hit.groups())
                    result = fn(self, groups, qs, body)
                    if result is not None:
                        self._json(*result)
                    return
            found = self.registry.find(method, path)
            if found:
                fn, groups = found
                groups = tuple(unquote(g) for g in groups)
                body = self._body_json() if method in ("POST", "PUT", "PATCH") else {}
                self._json(*fn(addons.Request(method, path, groups, qs, body, actor, self.db_path, self.cfg)))
                return
            self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
        except (ValueError, json.JSONDecodeError) as exc:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except sqlite3.IntegrityError as exc:
            self._json(HTTPStatus.CONFLICT, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            self.log_error("unhandled %s: %s", type(exc).__name__, exc)
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": type(exc).__name__})

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_HEAD(self) -> None:
        self._dispatch("HEAD")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def _health(self) -> None:
        with db.connect(self.db_path) as con:
            missions = con.execute("SELECT COUNT(*) FROM missions").fetchone()[0]
            runs = con.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        self._json(HTTPStatus.OK, {"ok": True, "app_id": "zgtx", "name": "zgtx", "version": __version__,
                                   "commit": self.server.commit, "missions": missions, "runs": runs})  # type: ignore[attr-defined]

    @property
    def who(self) -> dict[str, str]:
        return {"actor": self.actor.name, "actor_kind": self.actor.kind}


# --- core routes ------------------------------------------------------------
def _me(h: ZgtxHandler, g, qs, body):
    return 200, {"name": h.actor.name, "kind": h.actor.kind, "auth": h.cfg.auth, "logout": h.authn.logout_url(), "version": __version__}


def _state(h: ZgtxHandler, g, qs, body):
    state = db.get_full_state(h.db_path)
    for hook in h.registry.state_hooks:
        state.update(hook(h.db_path))
    state.update(version=__version__, commit=h.server.commit, addons=h.registry.names)  # type: ignore[attr-defined]
    return 200, state


def _export(h: ZgtxHandler, g, qs, body):
    extra: dict[str, Any] = {}
    for hook in h.registry.export_hooks:
        extra.update(hook(h.db_path, g[0]))
    res = rocrate.export_mission_zip(h.db_path, g[0], creator=h.cfg.owner if h.cfg.auth == "none" else h.actor.name, org=h.cfg.org, extra=extra)
    if not res:
        return 404, {"error": "mission_not_found"}
    fname, blob = res
    h._send(200, "application/zip", blob, {"Content-Disposition": f'attachment; filename="{fname}"', "Cache-Control": "no-store"})
    return None


def _manifest(h: ZgtxHandler, g, qs, body):
    mission = db.get_mission(h.db_path, g[0])
    if not mission:
        return 404, {"error": "mission_not_found"}
    return 200, rocrate.build_ro_crate_metadata(mission, h.actor.name, h.cfg.org)


def _ingest(h: ZgtxHandler, g, qs, body):
    if h.actor.kind != "person":
        return 403, {"error": "bulk import needs a person's token"}
    result = db.ingest_payload(h.db_path, body, **h.who)
    for hook in h.registry.ingest_hooks:
        hook(h.db_path, body, h.actor)
    return 200, result


def _import(h: ZgtxHandler, g, qs, body):
    if h.actor.kind != "person":
        return 403, {"error": "restoring an RO-Crate needs a person"}
    result = rocrate.restore_mission_bundle(h.db_path, body, **h.who)
    for hook in h.registry.ingest_hooks:
        hook(h.db_path, body, h.actor)
    return 200, result


def _found(rec: Any) -> tuple[int, Any]:
    return (200, rec) if rec else (404, {"error": "not_found"})


def _person_only(msg: str, fn: Handler) -> Handler:
    def wrapped(h: ZgtxHandler, g: tuple[str, ...], qs: dict[str, list[str]], b: dict[str, Any]) -> tuple[int, Any]:
        if h.actor.kind != "person":
            return 403, {"error": msg}
        return fn(h, g, qs, b)
    return wrapped


def _lookup(fn: Callable[[str], Any], qs: dict[str, list[str]]) -> tuple[int, Any]:
    try:
        return 200, fn(_one(qs, "q"))
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return 502, {"error": f"upstream lookup failed: {exc}"}


def _flag(h: ZgtxHandler, g, qs, body):
    n = db.flag_mission_claims_stale(h.db_path, g[0], str(body.get("reason") or "Source or dataset updated"), **h.who)
    return 200, {"ok": True, "affected_claims": n}


def _intake_patch(h: ZgtxHandler, g, qs, body):
    return _found(db.update_intake_state(h.db_path, g[0], str(body.get("state") or ""), body.get("mission_id"), **h.who))


ROUTES: list[tuple[str, re.Pattern[str], Handler]] = [(m, re.compile(p), f) for m, p, f in [
    ("GET", r"/api/me", _me),
    ("GET", r"/api/state", _state),
    ("GET", r"/api/lookup/europepmc", lambda h, g, qs, b: _lookup(connectors.lookup_europepmc, qs)),
    ("GET", r"/api/lookup/chembl", lambda h, g, qs, b: _lookup(connectors.lookup_chembl, qs)),
    ("GET", r"/api/missions/([^/]+)/export", _export),
    ("GET", r"/api/missions/([^/]+)/rocrate-manifest", _manifest),
    ("POST", r"/api/missions", _person_only("creating missions needs a person's token", lambda h, g, qs, b: (201, db.create_mission(h.db_path, b, **h.who)))),
    ("POST", r"/api/missions/import", _import),
    ("POST", r"/api/ingest", _ingest),
    ("POST", r"/api/missions/([^/]+)/ideas", lambda h, g, qs, b: (201, db.create_idea(h.db_path, g[0], b, **h.who))),
    ("POST", r"/api/missions/([^/]+)/sources", lambda h, g, qs, b: (201, db.create_source(h.db_path, g[0], b, **h.who))),
    ("POST", r"/api/missions/([^/]+)/claims", lambda h, g, qs, b: (201, db.create_claim(h.db_path, g[0], b, **h.who))),
    ("POST", r"/api/missions/([^/]+)/decisions", lambda h, g, qs, b: (201, db.create_decision(h.db_path, g[0], b, **h.who))),
    ("POST", r"/api/missions/([^/]+)/runs", lambda h, g, qs, b: (201, db.add_run(h.db_path, g[0], b, **h.who))),
    ("POST", r"/api/missions/([^/]+)/flag-stale", _person_only("flagging stale claims needs a person's token", _flag)),
    ("PUT", r"/api/missions/([^/]+)/gates/([^/]+)", _person_only("setting gates needs a person's token", lambda h, g, qs, b: (200, db.set_gate(h.db_path, g[0], g[1], b, **h.who)))),
    ("POST", r"/api/intake", lambda h, g, qs, b: (201, db.upsert_intake(h.db_path, b, **h.who))),
    ("POST", r"/api/pharmacology", lambda h, g, qs, b: (201, db.add_pharmacology(h.db_path, b, **h.who))),
    ("PATCH", r"/api/missions/([^/]+)", lambda h, g, qs, b: _found(db.update_mission(h.db_path, g[0], b, **h.who))),
    ("PATCH", r"/api/ideas/([^/]+)", _person_only("editing ideas needs a person's token", lambda h, g, qs, b: _found(db.update_idea(h.db_path, g[0], b, **h.who)))),
    ("PATCH", r"/api/claims/([^/]+)", lambda h, g, qs, b: _found(db.update_claim(h.db_path, g[0], b, **h.who))),
    ("PATCH", r"/api/decisions/([^/]+)", lambda h, g, qs, b: _found(db.update_decision(h.db_path, g[0], b, **h.who))),
    ("PATCH", r"/api/intake/([^/]+)", _intake_patch),
]]


def create_server(cfg: Config, *, quiet: bool = False, commit: str = "source") -> ThreadingHTTPServer:
    auth.check_bind(cfg)
    db.init_db(cfg.db_path)
    srv = ThreadingHTTPServer((cfg.host, cfg.port), ZgtxHandler)
    srv.cfg = cfg  # type: ignore[attr-defined]
    srv.quiet = quiet  # type: ignore[attr-defined]
    srv.commit = commit  # type: ignore[attr-defined]
    srv.authn = auth.Authenticator(cfg, cfg.db_path)  # type: ignore[attr-defined]
    srv.registry = addons.load(cfg, cfg.db_path)  # type: ignore[attr-defined]
    return srv


def serve(cfg: Config, commit: str = "source") -> int:
    srv = create_server(cfg, commit=commit)
    print(f"zgtx {__version__} on http://{cfg.host}:{srv.server_address[1]} (auth={cfg.auth}, data={cfg.data_root})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(serve(load_config()))
