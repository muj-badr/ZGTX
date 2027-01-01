"""Minimal OpenID Connect relying party (authorization-code flow + PKCE), standard library only."""
from __future__ import annotations

import base64
import json
import time
import urllib.parse
import urllib.request

TIMEOUT = 10
MAX_BYTES = 5 * 1024 * 1024
_UA = "zgtx"
_CACHE: dict[str, tuple[float, dict]] = {}
_LOCAL = ("localhost", "127.0.0.1", "::1")


def _check_url(url: str) -> None:
    p = urllib.parse.urlsplit(url)
    if p.scheme != "https" and not (p.scheme == "http" and p.hostname in _LOCAL):
        raise ValueError("OIDC endpoints must use https")


def _open(req: urllib.request.Request) -> dict:
    req.add_header("User-Agent", _UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        raw = r.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("OIDC response too large")
        return json.loads(raw.decode("utf-8"))


def discover(issuer: str) -> dict:
    now = time.time()
    hit = _CACHE.get(issuer)
    if hit and now - hit[0] < 3600:
        return hit[1]
    url = issuer.rstrip("/") + "/.well-known/openid-configuration"
    _check_url(url)
    meta = _open(urllib.request.Request(url))
    for k in ("authorization_endpoint", "token_endpoint"):
        _check_url(meta.get(k) or "")
    _CACHE[issuer] = (now, meta)
    return meta


def auth_url(meta: dict, client_id: str, redirect_uri: str, scopes: str,
             state: str, nonce: str, code_challenge: str) -> str:
    q = urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
        "scope": scopes, "state": state, "nonce": nonce,
        "code_challenge": code_challenge, "code_challenge_method": "S256",
    })
    ep = meta["authorization_endpoint"]
    return ep + ("&" if "?" in ep else "?") + q


def exchange_code(meta: dict, client_id: str, client_secret: str, redirect_uri: str,
                  code: str, verifier: str) -> dict:
    form = {"grant_type": "authorization_code", "code": code,
            "redirect_uri": redirect_uri, "code_verifier": verifier}
    headers = {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}
    if client_secret:
        cred = urllib.parse.quote(client_id, safe="") + ":" + urllib.parse.quote(client_secret, safe="")
        headers["Authorization"] = "Basic " + base64.b64encode(cred.encode()).decode()
    else:
        form["client_id"] = client_id
    req = urllib.request.Request(meta["token_endpoint"], data=urllib.parse.urlencode(form).encode(),
                                 headers=headers, method="POST")
    return _open(req)


def validate_id_token(id_token: str, issuer: str, client_id: str, nonce: str) -> dict:
    try:
        seg = id_token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4)))
    except Exception as e:
        raise ValueError("malformed id_token") from e
    # OIDC Core 3.1.3.7(6): signature check may be replaced by TLS validation, as the token comes directly from the token endpoint over TLS.
    if str(claims.get("iss", "")).rstrip("/") != issuer.rstrip("/"):
        raise ValueError("issuer mismatch")
    aud = claims.get("aud")
    if client_id not in (aud if isinstance(aud, list) else [aud]):
        raise ValueError("audience mismatch")
    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or exp + 60 <= time.time():
        raise ValueError("id_token expired")
    if claims.get("nonce") != nonce:
        raise ValueError("nonce mismatch")
    return claims


def display_name(claims: dict) -> str:
    for k in ("name", "preferred_username", "email", "sub"):
        if claims.get(k):
            return str(claims[k])
    return ""
