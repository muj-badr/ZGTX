from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from zgtx import db, mcp

AGENT = SimpleNamespace(name="test-agent", kind="agent")


class McpTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "t.sqlite3"
        db.init_db(self.db)

    def mission(self, mode: str) -> str:
        m = db.create_mission(self.db, {"title": f"{mode} project", "agent_entries": mode}, actor="Ada", actor_kind="person")
        return m["id"]

    def rpc(self, method: str, params: dict | None = None, mid: int = 1):
        msg = {"jsonrpc": "2.0", "id": mid, "method": method}
        if params is not None:
            msg["params"] = params
        return mcp.handle_message(msg, self.db, AGENT, None)

    def call(self, name: str, args: dict):
        return self.rpc("tools/call", {"name": name, "arguments": args})["result"]

    def test_initialize_negotiates_version(self) -> None:
        r = self.rpc("initialize", {"protocolVersion": "2025-03-26"})["result"]
        self.assertEqual(r["protocolVersion"], "2025-03-26")
        self.assertEqual(r["serverInfo"]["name"], "zgtx")
        self.assertEqual(r["capabilities"], {"tools": {"listChanged": False}})
        self.assertEqual(self.rpc("initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"], "2025-06-18")

    def test_tools_list_and_errors(self) -> None:
        names = {t["name"] for t in self.rpc("tools/list")["result"]["tools"]}
        self.assertEqual(names, {"list_missions", "get_mission", "search_literature", "lookup_compound",
                                 "add_source", "add_claim", "add_idea", "add_decision", "record_run"})
        self.assertEqual(self.rpc("nope")["error"]["code"], -32601)
        self.assertEqual(self.rpc("tools/call", {})["error"]["code"], -32602)
        self.assertEqual(self.rpc("ping")["result"], {})

    def test_notification_returns_none(self) -> None:
        self.assertIsNone(mcp.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}, self.db, AGENT, None))

    def test_unknown_tool_is_error_result(self) -> None:
        self.assertTrue(self.call("nope", {})["isError"])

    def test_agent_claim_review_status(self) -> None:
        for mode, expected in (("review", "ai_suggestion"), ("direct", "agent_entry")):
            mid = self.mission(mode)
            r = self.call("add_claim", {"mission_id": mid, "statement": "X binds Y",
                                        "review_status": "owner_reviewed", "author": "someone else"})
            self.assertNotIn("isError", r, r)
            self.assertEqual(r["structuredContent"]["review_status"], expected)
            self.assertEqual(json.loads(r["content"][0]["text"])["review_status"], expected)

    def test_missing_mission_and_get(self) -> None:
        self.assertTrue(self.call("get_mission", {"mission_id": "nope"})["isError"])
        mid = self.mission("review")
        self.assertEqual(self.call("get_mission", {"mission_id": mid})["structuredContent"]["id"], mid)

    def test_search_uses_connector(self) -> None:
        with mock.patch("zgtx.connectors.lookup_europepmc", return_value={"results": []}) as m:
            r = self.call("search_literature", {"query": "sirt1"})
        m.assert_called_once_with("sirt1", 8)
        self.assertEqual(r["structuredContent"], {"results": []})

    def test_http_batch_and_parse_error(self) -> None:
        body = json.dumps([{"jsonrpc": "2.0", "id": 1, "method": "ping"},
                           {"jsonrpc": "2.0", "method": "notifications/initialized"},
                           {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]).encode()
        status, out = mcp.handle_http(body, self.db, AGENT, None)
        self.assertEqual(status, 200)
        self.assertEqual([r["id"] for r in json.loads(out)], [1, 2])
        self.assertEqual(mcp.handle_http(b'{"jsonrpc":"2.0","method":"notifications/initialized"}', self.db, AGENT, None), (202, None))
        self.assertEqual(json.loads(mcp.handle_http(b"{bad", self.db, AGENT, None)[1])["error"]["code"], -32700)

    def test_stdio_round_trip(self) -> None:
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "ping"},
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        out = io.StringIO()
        mcp.serve_stdio(self.db, AGENT, None, stdin=io.StringIO("\n".join(map(json.dumps, lines)) + "\n"), stdout=out)
        self.assertEqual([json.loads(x)["id"] for x in out.getvalue().splitlines()], [1, 2])


if __name__ == "__main__":
    unittest.main()
