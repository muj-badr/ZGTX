"""Tiny add-on used by the tests (and a readable example of the add-on API)."""
from pathlib import Path


def setup(ctx):
    ctx.schema("CREATE TABLE IF NOT EXISTS sample_notes (id INTEGER PRIMARY KEY, text TEXT NOT NULL)")

    @ctx.route("GET", r"/api/sample/echo/([^/]+)")
    def echo(req):
        return 200, {"echo": req.match[0], "by": req.actor.name}

    ctx.state(lambda db_path: {"sample": {"ok": True}})
    ctx.export(lambda db_path, mission_id: {"sample_extra": mission_id})
    ctx.script(Path(__file__).with_name("sample_tab.js"))
