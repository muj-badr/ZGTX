"""Add-ons: plain Python modules named in ZGTX_ADDONS, each with a setup(ctx) function.

    def setup(ctx):
        ctx.schema("CREATE TABLE IF NOT EXISTS my_table (...)")
        @ctx.route("GET", r"/api/my-thing/([^/]+)")
        def get_thing(req):            # req: Request; return (status, json-able data)
            return 200, {"id": req.match[0], "by": req.actor.name}
        ctx.state(lambda db_path: {"my_key": ...})       # merged into GET /api/state
        ctx.script(Path(__file__).with_name("tab.js"))  # appended to /addons.js (use window.ZGTX.registerTab)
        ctx.ingest(lambda db_path, payload, actor: ...)  # sees every bulk import / RO-Crate restore
        ctx.export(lambda db_path, mission_id: {...})    # extra keys written into an RO-Crate's mission.json
"""
from __future__ import annotations

import importlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from zgtx import db


@dataclass
class Request:
    method: str
    path: str
    match: tuple[str, ...]
    query: dict[str, list[str]]
    body: dict[str, Any]
    actor: Any
    db_path: Path
    cfg: Any


@dataclass
class Registry:
    names: list[str] = field(default_factory=list)
    routes: list[tuple[str, re.Pattern[str], Callable[[Request], tuple[int, Any]]]] = field(default_factory=list)
    state_hooks: list[Callable[[Path], dict[str, Any]]] = field(default_factory=list)
    ingest_hooks: list[Callable[[Path, dict[str, Any], Any], Any]] = field(default_factory=list)
    export_hooks: list[Callable[[Path, str], dict[str, Any]]] = field(default_factory=list)
    scripts: list[Path] = field(default_factory=list)

    def find(self, method: str, path: str) -> tuple[Callable[[Request], tuple[int, Any]], tuple[str, ...]] | None:
        for m, pattern, fn in self.routes:
            hit = pattern.fullmatch(path)
            if m == method and hit:
                return fn, hit.groups()
        return None

    def script_bundle(self) -> bytes:
        return b"\n;\n".join(p.read_bytes() for p in self.scripts)


class Context:
    def __init__(self, registry: Registry, cfg: Any, db_path: Path):
        self._r = registry
        self.cfg = cfg
        self.db_path = db_path

    def schema(self, sql: str) -> None:
        with db.connect(self.db_path) as con:
            con.executescript(sql)

    def route(self, method: str, pattern: str) -> Callable:
        def deco(fn: Callable[[Request], tuple[int, Any]]) -> Callable:
            self._r.routes.append((method.upper(), re.compile(pattern), fn))
            return fn
        return deco

    def state(self, fn: Callable[[Path], dict[str, Any]]) -> None:
        self._r.state_hooks.append(fn)

    def ingest(self, fn: Callable[[Path, dict[str, Any], Any], Any]) -> None:
        self._r.ingest_hooks.append(fn)

    def export(self, fn: Callable[[Path, str], dict[str, Any]]) -> None:
        self._r.export_hooks.append(fn)

    def script(self, path: str | Path) -> None:
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(p)
        self._r.scripts.append(p)


def load(cfg: Any, db_path: Path) -> Registry:
    reg = Registry()
    for name in cfg.addons:
        module = importlib.import_module(name)
        module.setup(Context(reg, cfg, db_path))
        reg.names.append(name)
    return reg
