import base64
import json
import tempfile
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from zgtx import auth, oidc

ISS = "https://idp.example.org"


def cfg(**kw):
    d = dict(data_root=Path(tempfile.mkdtemp()), host="127.0.0.1", auth="none",
             proxy_headers=["X-Forwarded-User", "Remote-User"], oidc_issuer="", oidc_client_id="zgtx",
             oidc_client_secret="", oidc_scopes="openid profile email", oidc_allowed=[],
             public_url="http://localhost:8765", session_secret="s3cret", owner="owner", allow_open=False)
    d.update(kw)
    return SimpleNamespace(**d)


def jwt(claims):
    enc = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
    return enc(b'{"alg":"none"}') + "." + enc(json.dumps(claims).encode()) + "."


def claims(**kw):
    c = {"iss": ISS, "aud": "zgtx", "exp": time.time() + 300, "nonce": "n1", "sub": "u1"}
    c.update(kw)
    return c


class Modes(unittest.TestCase):
    def test_none(self):
        self.assertEqual(auth.Authenticator(cfg(), "x").identify({}, None), auth.Actor("owner", "person"))

    def test_proxy(self):
        a = auth.Authenticator(cfg(auth="proxy"), "x")
        self.assertEqual(a.identify({"remote-user": " ann "}, None), auth.Actor("ann", "person"))
        self.assertIsNone(a.identify({}, None))

    def test_bearer(self):
        a = auth.Authenticator(cfg(auth="none"), "x")
        with mock.patch("zgtx.db.verify_token", create=True,
                        side_effect=lambda p, t: {"id": 1, "name": "bot", "kind": "agent"} if t == "good" else None):
            self.assertEqual(a.identify({"Authorization": "Bearer good"}, None), auth.Actor("bot", "agent"))
            self.assertIsNone(a.identify({"Authorization": "Bearer bad"}, None))  # no fall-through to none mode
        self.assertTrue(a.is_bearer({"authorization": "Bearer x"}))
        self.assertFalse(a.is_bearer({}))

    def test_cookie_roundtrip(self):
        a = auth.Authenticator(cfg(auth="oidc"), "x")
        v = a.sign({"t": "session", "name": "Ann"}, 60)
        self.assertEqual(a.unsign(v)["name"], "Ann")
        self.assertIsNone(a.unsign(v[:-2] + "xx"))
        body, sig = v.split(".")
        forged = base64.urlsafe_b64encode(b'{"name":"Eve","exp":9999999999}').rstrip(b"=").decode()
        self.assertIsNone(a.unsign(forged + "." + sig))
        self.assertIsNone(a.unsign(a.sign({"name": "Ann"}, -5)))
        self.assertEqual(a.identify({}, "zgtx_session=" + v), auth.Actor("Ann", "person"))
        # a login-flow cookie is signed with the same key but must never work as a session
        self.assertIsNone(a.identify({}, "zgtx_session=" + a.sign({"t": "flow", "name": "Ann"}, 60)))

    def test_session_key_file(self):
        c = cfg(session_secret="")
        a = auth.Authenticator(c, "x")
        a.sign({}, 1)
        f = c.data_root / "session.key"
        self.assertEqual(f.stat().st_mode & 0o777, 0o600)
        self.assertEqual(auth.Authenticator(c, "x")._secret(), a._secret())

    def test_next_and_bind(self):
        self.assertEqual(auth.safe_next("//evil.com"), "/")
        self.assertEqual(auth.safe_next("https://evil.com"), "/")
        self.assertEqual(auth.safe_next("/missions/1?x=2"), "/missions/1?x=2")
        with self.assertRaises(SystemExit):
            auth.check_bind(cfg(host="0.0.0.0"))
        auth.check_bind(cfg(host="0.0.0.0", allow_open=True))
        with self.assertRaises(SystemExit):  # the user header could be faked by anyone reaching the port
            auth.check_bind(cfg(host="0.0.0.0", auth="proxy"))
        auth.check_bind(cfg(host="0.0.0.0", auth="proxy", allow_open=True))
        with self.assertRaises(SystemExit):
            auth.check_bind(cfg(auth="oidc"))


class IdToken(unittest.TestCase):
    def v(self, c, **kw):
        return oidc.validate_id_token(jwt(c), kw.get("iss", ISS + "/"), "zgtx", kw.get("nonce", "n1"))

    def test_ok(self):
        self.assertEqual(self.v(claims(aud=["x", "zgtx"]))["sub"], "u1")

    def test_rejects(self):
        for c, kw in [(claims(iss="https://evil"), {}), (claims(aud="other"), {}),
                      (claims(exp=time.time() - 120), {}), (claims(), {"nonce": "zz"})]:
            with self.assertRaises(ValueError):
                self.v(c, **kw)
        with self.assertRaises(ValueError):
            oidc.validate_id_token("garbage", ISS, "zgtx", "n1")

    def test_display_name(self):
        self.assertEqual(oidc.display_name({"email": "a@b", "sub": "1"}), "a@b")


class Provider(BaseHTTPRequestHandler):
    email = "ann@example.org"
    nonce = ""

    def log_message(self, *a):
        pass

    def _json(self, obj):
        b = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        base = f"http://127.0.0.1:{self.server.server_port}"
        self._json({"issuer": base, "authorization_endpoint": base + "/authorize", "token_endpoint": base + "/token"})

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        base = f"http://127.0.0.1:{self.server.server_port}"
        extra = {"email_verified": False} if getattr(self.server, "unverified", False) else {}
        self._json({"id_token": jwt(claims(iss=base, nonce=self.server.nonce, email=self.server.email, name="Ann", **extra))})


class Flow(unittest.TestCase):
    def setUp(self):
        self.srv = HTTPServer(("127.0.0.1", 0), Provider)
        self.srv.nonce, self.srv.email = "", "ann@example.org"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.issuer = f"http://127.0.0.1:{self.srv.server_port}"

    def run_flow(self, allowed):
        a = auth.Authenticator(cfg(auth="oidc", oidc_issuer=self.issuer, oidc_allowed=allowed), "x")
        st, h, _ = a.handle("GET", "/auth/login", {"next": "//evil.com"}, {}, None)
        self.assertEqual(st, 302)
        loc = urllib.parse.urlsplit(h["Location"])
        q = dict(urllib.parse.parse_qsl(loc.query))
        self.assertEqual(q["code_challenge_method"], "S256")
        self.srv.nonce = q["nonce"]
        flow = h["Set-Cookie"].split(";")[0]
        self.assertIn("HttpOnly", h["Set-Cookie"])
        return a, a.handle("GET", "/auth/callback", {"code": "c", "state": q["state"]}, {}, flow), flow

    def test_login_callback(self):
        a, (st, h, _), _ = self.run_flow(["ANN@example.org"])
        self.assertEqual((st, h["Location"]), (302, "/"))
        cookies = h["Set-Cookie"]
        sess = next(c for c in cookies if c.startswith("zgtx_session="))
        self.assertIn("Max-Age=604800", sess)
        self.assertEqual(a.identify({}, sess.split(";")[0]), auth.Actor("Ann", "person"))

    def test_not_allowed(self):
        _, (st, h, body), _ = self.run_flow(["other@example.org"])
        self.assertEqual(st, 403)
        self.assertNotIn("Set-Cookie", h)

    def test_unverified_email_not_allowed(self):
        self.srv.unverified = True
        _, (st, _h, _b), _ = self.run_flow(["ann@example.org"])
        self.assertEqual(st, 403)

    def test_bad_state(self):
        a, _, flow = self.run_flow([])
        self.assertEqual(a.handle("GET", "/auth/callback", {"code": "c", "state": "nope"}, {}, flow)[0], 400)

    def test_other_modes_ignored(self):
        self.assertIsNone(auth.Authenticator(cfg(), "x").handle("GET", "/auth/login", {}, {}, None))


if __name__ == "__main__":
    unittest.main()
