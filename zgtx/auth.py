"""Identity: bearer tokens, trusted proxy headers, or OIDC login with a signed session cookie."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import urllib.parse
from dataclasses import dataclass
from http.cookies import SimpleCookie

from zgtx import oidc

SESSION_COOKIE = "zgtx_session"
FLOW_COOKIE = "zgtx_oidc"
SESSION_TTL = 7 * 24 * 3600
FLOW_TTL = 600
_LOOPBACK = ("127.0.0.1", "::1", "localhost")


@dataclass(frozen=True)
class Actor:
    name: str
    kind: str  # "person" | "agent"


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _header(headers, name: str) -> str:
    if headers is None:
        return ""
    v = headers.get(name)
    if v is None:
        low = name.lower()
        v = next((val for k, val in headers.items() if k.lower() == low), "")
    return v or ""


def _bearer(headers) -> str | None:
    h = _header(headers, "Authorization").strip()
    return h[7:].strip() if h[:7].lower() == "bearer " else None


def safe_next(path: str | None) -> str:
    p = path or "/"
    return p if p.startswith("/") and not p.startswith("//") and "\\" not in p and "\n" not in p and "\r" not in p else "/"


def check_bind(cfg) -> None:
    if cfg.auth == "none" and cfg.host not in _LOOPBACK and not cfg.allow_open:
        raise SystemExit(f"Refusing to listen on {cfg.host} with ZGTX_AUTH=none: anyone who can reach it could edit your data. "
                         "Set ZGTX_AUTH=proxy or oidc, bind to 127.0.0.1, or set ZGTX_ALLOW_OPEN=1 to accept the risk.")
    if cfg.auth == "proxy" and cfg.host not in _LOOPBACK and not cfg.allow_open:
        raise SystemExit(f"Refusing to listen on {cfg.host} with ZGTX_AUTH=proxy: anyone who reaches the port directly could fake the "
                         "user header. Bind to 127.0.0.1 behind your proxy, or set ZGTX_ALLOW_OPEN=1 if the network already blocks that.")
    if cfg.auth == "oidc":
        missing = [n for n, v in (("ZGTX_OIDC_ISSUER", cfg.oidc_issuer), ("ZGTX_OIDC_CLIENT_ID", cfg.oidc_client_id),
                                  ("ZGTX_PUBLIC_URL", cfg.public_url)) if not v]
        if missing:
            raise SystemExit("ZGTX_AUTH=oidc needs: " + ", ".join(missing))


class Authenticator:
    def __init__(self, cfg, db_path):
        self.cfg, self.db_path = cfg, db_path
        self._key: bytes | None = None
        self._key_lock = threading.Lock()

    # signing
    def _secret(self) -> bytes:
        if self._key is not None:
            return self._key
        with self._key_lock:
            if self._key is None:
                s = self.cfg.session_secret
                if not s:
                    f = self.cfg.data_root / "session.key"
                    if not f.exists():
                        f.parent.mkdir(parents=True, exist_ok=True)
                        tmp = f.with_name(f".session.key.{os.getpid()}.{threading.get_ident()}.tmp")
                        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                        try:
                            with os.fdopen(fd, "w") as fh:
                                fh.write(secrets.token_hex(32))
                            try:
                                os.link(tmp, f)
                            except FileExistsError:
                                pass
                        finally:
                            tmp.unlink(missing_ok=True)
                    s = f.read_text().strip()
                self._key = s.encode()
        return self._key

    def sign(self, payload: dict, ttl: int) -> str:
        body = _b64(json.dumps({**payload, "exp": int(time.time()) + ttl}, separators=(",", ":")).encode())
        return body + "." + _b64(hmac.new(self._secret(), body.encode(), hashlib.sha256).digest())

    def unsign(self, value: str | None) -> dict | None:
        try:
            body, sig = (value or "").split(".")
            good = _b64(hmac.new(self._secret(), body.encode(), hashlib.sha256).digest())
            if not hmac.compare_digest(sig, good):
                return None
            data = json.loads(_unb64(body))
            return data if data.get("exp", 0) > time.time() else None
        except Exception:
            return None

    @staticmethod
    def _cookie(cookie_header: str | None, name: str) -> str | None:
        try:
            c = SimpleCookie(cookie_header or "")
        except Exception:
            return None
        return c[name].value if name in c else None

    # identity
    def is_bearer(self, headers) -> bool:
        return _bearer(headers) is not None

    def identify(self, headers, cookie_header: str | None) -> Actor | None:
        token = _bearer(headers)
        if token is not None:
            from zgtx import db
            row = db.verify_token(self.db_path, token)
            return Actor(row["name"], row["kind"]) if row else None
        mode = self.cfg.auth
        if mode == "none":
            return Actor(self.cfg.owner, "person")
        if mode == "proxy":
            for name in self.cfg.proxy_headers:
                v = _header(headers, name).strip()[:80]
                if v:
                    return Actor(v, "person")
            return None
        if mode == "oidc":
            data = self.unsign(self._cookie(cookie_header, SESSION_COOKIE))
            return Actor(data["name"], "person") if data and data.get("t") == "session" and data.get("name") else None
        return None

    def login_url(self, next_path: str = "/") -> str | None:
        if self.cfg.auth != "oidc":
            return None
        return "/auth/login?" + urllib.parse.urlencode({"next": safe_next(next_path)})

    def logout_url(self) -> str | None:
        return "/auth/logout" if self.cfg.auth == "oidc" else None

    # OIDC endpoints
    def _set_cookie(self, name: str, value: str, path: str, max_age: int) -> str:
        s = f"{name}={value}; HttpOnly; SameSite=Lax; Path={path}; Max-Age={max_age}"
        return s + ("; Secure" if self.cfg.public_url.startswith("https") else "")

    def _redirect(self, to: str, cookies: list[str]) -> tuple[int, dict, bytes]:
        h = {"Location": to, "Cache-Control": "no-store"}
        if len(cookies) == 1:
            h["Set-Cookie"] = cookies[0]
        elif cookies:
            h["Set-Cookie"] = cookies  # type: ignore[assignment]  # shortcut: server must emit one header per list item
        return 302, h, b""

    @staticmethod
    def _err(status: int, msg: str) -> tuple[int, dict, bytes]:
        return status, {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}, msg.encode()

    def handle(self, method: str, path: str, query: dict, headers, cookie_header: str | None):
        if self.cfg.auth != "oidc" or path not in ("/auth/login", "/auth/callback", "/auth/logout"):
            return None
        q = {k: (v[0] if isinstance(v, (list, tuple)) else v) for k, v in (query or {}).items()}
        redirect_uri = self.cfg.public_url.rstrip("/") + "/auth/callback"
        if path == "/auth/logout":
            return self._redirect("/", [self._set_cookie(SESSION_COOKIE, "", "/", 0)])
        if path == "/auth/login":
            state, nonce, verifier = (secrets.token_urlsafe(24), secrets.token_urlsafe(24), secrets.token_urlsafe(48))
            challenge = _b64(hashlib.sha256(verifier.encode()).digest())
            try:
                meta = oidc.discover(self.cfg.oidc_issuer)
            except Exception:
                return self._err(502, "Sign-in provider unreachable")
            flow = self.sign({"t": "flow", "s": state, "n": nonce, "v": verifier, "next": safe_next(q.get("next"))}, FLOW_TTL)
            url = oidc.auth_url(meta, self.cfg.oidc_client_id, redirect_uri, self.cfg.oidc_scopes, state, nonce, challenge)
            return self._redirect(url, [self._set_cookie(FLOW_COOKIE, flow, "/auth", FLOW_TTL)])
        # callback
        flow = self.unsign(self._cookie(cookie_header, FLOW_COOKIE))
        if not flow or flow.get("t") != "flow" or not hmac.compare_digest(str(q.get("state", "")), str(flow.get("s", ""))):
            return self._err(400, "Sign-in expired or invalid, please try again")
        if q.get("error") or not q.get("code"):
            return self._err(400, "Sign-in was not completed")
        try:
            meta = oidc.discover(self.cfg.oidc_issuer)
            tok = oidc.exchange_code(meta, self.cfg.oidc_client_id, self.cfg.oidc_client_secret,
                                     redirect_uri, q["code"], flow["v"])
            claims = oidc.validate_id_token(tok.get("id_token", ""), self.cfg.oidc_issuer,
                                            self.cfg.oidc_client_id, flow["n"])
        except Exception:
            return self._err(400, "Sign-in failed")
        allowed = {a.strip().lower() for a in self.cfg.oidc_allowed if a.strip()}
        # an email counts only if the provider has not marked it unverified
        email = str(claims.get("email", "")).lower() if claims.get("email_verified") is not False else ""
        if allowed and not (({email, str(claims.get("sub", "")).lower()} - {""}) & allowed):
            return self._err(403, "This account is not allowed")
        session = self.sign({"t": "session", "name": oidc.display_name(claims)[:80]}, SESSION_TTL)
        return self._redirect(flow["next"], [self._set_cookie(SESSION_COOKIE, session, "/", SESSION_TTL),
                                             self._set_cookie(FLOW_COOKIE, "", "/auth", 0)])
