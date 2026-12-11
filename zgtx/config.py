"""Settings, read from ZGTX_* environment variables (see README)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping


def _list(raw: str | None) -> list[str]:
    return [p.strip() for p in (raw or "").split(",") if p.strip()]


@dataclass
class Config:
    data_root: Path
    host: str = "127.0.0.1"
    port: int = 8765
    auth: str = "none"
    proxy_headers: list[str] = field(default_factory=lambda: ["X-Forwarded-User", "X-Auth-Request-User", "Remote-User"])
    oidc_issuer: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: str = ""
    oidc_scopes: str = "openid profile email"
    oidc_allowed: list[str] = field(default_factory=list)
    public_url: str = ""
    session_secret: str = ""
    owner: str = "owner"
    org: str = ""
    addons: list[str] = field(default_factory=list)
    theme_dir: Path | None = None
    contact: str = ""
    allow_open: bool = False
    token_prefix: str = ""

    @property
    def db_path(self) -> Path:
        return self.data_root / "zgtx.sqlite3"


def load_config(env: Mapping[str, str] = os.environ, data_root: str | Path | None = None) -> Config:
    root = Path(data_root or env.get("ZGTX_DATA_ROOT") or Path.home() / ".local" / "share" / "zgtx").expanduser()
    root.mkdir(parents=True, exist_ok=True)
    auth = env.get("ZGTX_AUTH", "none").strip().lower() or "none"
    if auth not in ("none", "proxy", "oidc"):
        raise SystemExit(f"ZGTX_AUTH must be none, proxy or oidc (got {auth!r})")
    cfg = Config(
        data_root=root,
        host=env.get("ZGTX_HOST", "127.0.0.1"),
        port=int(env.get("ZGTX_PORT", "8765")),
        auth=auth,
        oidc_issuer=env.get("ZGTX_OIDC_ISSUER", "").strip(),
        oidc_client_id=env.get("ZGTX_OIDC_CLIENT_ID", "").strip(),
        oidc_client_secret=env.get("ZGTX_OIDC_CLIENT_SECRET", "").strip(),
        oidc_scopes=env.get("ZGTX_OIDC_SCOPES", "openid profile email"),
        oidc_allowed=_list(env.get("ZGTX_OIDC_ALLOWED")),
        public_url=env.get("ZGTX_PUBLIC_URL", "").strip().rstrip("/"),
        session_secret=env.get("ZGTX_SESSION_SECRET", "").strip(),
        owner=env.get("ZGTX_OWNER", "owner").strip() or "owner",
        org=env.get("ZGTX_ORG", "").strip(),
        addons=_list(env.get("ZGTX_ADDONS")),
        theme_dir=Path(env["ZGTX_THEME_DIR"]).expanduser() if env.get("ZGTX_THEME_DIR") else None,
        contact=env.get("ZGTX_CONTACT", "").strip(),
        allow_open=env.get("ZGTX_ALLOW_OPEN") == "1",
        token_prefix=env.get("ZGTX_TOKEN_PREFIX", "").strip().rstrip("/"),
    )
    if env.get("ZGTX_PROXY_HEADERS"):
        cfg.proxy_headers = _list(env["ZGTX_PROXY_HEADERS"])
    return cfg
