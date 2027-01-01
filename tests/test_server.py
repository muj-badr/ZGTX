"""HTTP API, persistence, review rules, add-ons, themes, RO-Crate and pre-release database migration."""
from __future__ import annotations

import contextlib
import io
import json
import re
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from unittest import mock

from zgtx import cli, db, receipts, rocrate, server
from zgtx.config import load_config

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class ServerCase(unittest.TestCase):
    env: dict[str, str] = {}

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.start()

    def start(self) -> None:
        cfg = load_config({"ZGTX_PORT": "0", "ZGTX_OWNER": "Ada", **self.env}, data_root=self.root)
        self.cfg = cfg
        self.srv = server.create_server(cfg, quiet=True)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()

    def tearDown(self) -> None:
        self.stop()
        self.tmp.cleanup()

    def req(self, path: str, method: str = "GET", body: dict | None = None, headers: dict | None = None) -> tuple[int, bytes]:
        hdrs = dict(headers or {})
        raw = None
        if body is not None:
            raw = json.dumps(body).encode()
            hdrs.setdefault("Content-Type", "application/json")
        r = urllib.request.Request(self.base + path, data=raw, method=method, headers=hdrs)
        try:
            with urllib.request.urlopen(r, timeout=8) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read()

    def jreq(self, *a, **k):
        st, raw = self.req(*a, **k)
        return st, json.loads(raw) if raw else None


class OpenModeTests(ServerCase):
    def test_health_and_static(self) -> None:
        st, h = self.jreq("/api/health")
        self.assertEqual((st, h["ok"], h["app_id"]), (200, True, "zgtx"))
        for asset in ("/", "/codex.css", "/codex.js", "/favicon.svg", "/manifest.webmanifest", "/addons.js"):
            self.assertEqual(self.req(asset)[0], 200, asset)
        self.assertEqual(self.req("/../etc/passwd")[0] in (400, 404), True)
        self.assertEqual(self.req("/nope.css")[0], 404)

    def test_me_uses_owner_name(self) -> None:
        st, me = self.jreq("/api/me")
        self.assertEqual((me["name"], me["kind"], me["auth"], me["logout"]), ("Ada", "person", "none", None))

    def test_workflow_review_rules_rocrate_and_persistence(self) -> None:
        st, m = self.jreq("/api/missions", "POST", {"title": "Leakage audit", "question": "Does the replay leak?", "agent_entries": "review"})
        self.assertEqual(st, 201)
        mid = m["id"]
        _, src = self.jreq(f"/api/missions/{mid}/sources", "POST", {"title": "A paper", "doi": "10.1000/x", "authors": "Doe J", "year": "2020"})
        st, claim = self.jreq(f"/api/missions/{mid}/claims", "POST", {"statement": "Interpolation leaks", "source_id": src["id"], "counterpoint": "Only in one file"})
        self.assertEqual((st, claim["review_status"], claim["author"], claim["source_title"]), (201, "owner_reviewed", "Ada", "A paper"))

        # an agent token: in a review mission its entries wait as drafts and cannot approve themselves
        _, token = db.create_token(self.cfg.db_path, "claude", "agent")
        bearer = {"Authorization": f"Bearer {token}"}
        _, draft = self.jreq(f"/api/missions/{mid}/claims", "POST", {"statement": "Agent claim", "review_status": "owner_reviewed", "author": "Ada"}, bearer)
        self.assertEqual((draft["review_status"], draft["author"]), ("ai_suggestion", "claude"))
        st, _ = self.jreq(f"/api/claims/{draft['id']}", "PATCH", {"review_status": "owner_reviewed"}, bearer)
        self.assertEqual(st, 400)
        _, dec = self.jreq(f"/api/missions/{mid}/decisions", "POST", {"title": "Stop here", "next_step": "agent step"}, bearer)
        self.assertEqual(dec["review_status"], "ai_suggestion")
        _, state = self.jreq("/api/state")
        self.assertEqual(state["missions"][0]["last_decision"], "")
        _, ok = self.jreq(f"/api/decisions/{dec['id']}", "PATCH", {"review_status": "owner_reviewed"})
        self.assertEqual(ok["review_status"], "owner_reviewed")
        _, state = self.jreq("/api/state")
        self.assertIn("Stop here", state["missions"][0]["last_decision"])
        self.assertEqual(state["missions"][0]["next_action"], "agent step")

        # direct mode: straight in, marked with the agent's name
        self.jreq(f"/api/missions/{mid}", "PATCH", {"agent_entries": "direct"})
        _, direct = self.jreq(f"/api/missions/{mid}/claims", "POST", {"statement": "Direct claim"}, bearer)
        self.assertEqual((direct["review_status"], direct["author"]), ("agent_entry", "claude"))
        self.assertEqual(self.jreq(f"/api/missions/{mid}", "PATCH", {"agent_entries": "review"}, bearer)[0], 400)

        # bulk import is for people only
        self.assertEqual(self.jreq("/api/ingest", "POST", {"zotero": []}, bearer)[0], 403)
        st, res = self.jreq("/api/ingest", "POST", {"host": "laptop", "zotero": [{"item_key": "ABCD1234", "title": "Paper"}]})
        self.assertEqual((st, res["counts"]["zotero"]), (200, 1))

        _, run = self.jreq(f"/api/missions/{mid}/runs", "POST", {"script": "audit.py", "summary": "PASS", "inputs": ["data.csv · sha256:ab"], "outputs": ["out.json"]})
        self.assertEqual(run["inputs"], ["data.csv · sha256:ab"])
        _, gate = self.jreq(f"/api/missions/{mid}/gates/G1", "PUT", {"name": "No leakage", "state": "pass"})
        self.assertEqual(gate["state"], "pass")
        self.assertEqual(self.jreq(f"/api/missions/{mid}/flag-stale", "POST", {"reason": "data changed"})[1]["affected_claims"], 3)

        st, blob = self.req(f"/api/missions/{mid}/export")
        self.assertEqual(st, 200)
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            self.assertTrue({"ro-crate-metadata.json", "mission.json", "claims.md", "decisions.md", "references.bib", "EXCLUSIONS.md"} <= set(zf.namelist()))
            meta = json.loads(zf.read("ro-crate-metadata.json"))
            self.assertEqual(meta["@graph"][1]["creator"]["name"], "Ada")
            self.assertIn("doi = {10.1000/x}", zf.read("references.bib").decode())
            bundle = json.loads(zf.read("mission.json"))
        with tempfile.TemporaryDirectory() as clean:
            clean_db = Path(clean) / "restored.sqlite3"
            db.init_db(clean_db)
            rocrate.restore_mission_bundle(clean_db, bundle)
            restored = db.get_full_state(clean_db)["missions"][0]
            self.assertEqual((restored["title"], len(restored["claims"]), len(restored["sources"]), len(restored["runs"])), ("Leakage audit", 3, 1, 1))

        self.stop()
        self.start()
        _, state = self.jreq("/api/state")
        self.assertEqual(len(state["missions"]), 1)
        self.assertGreaterEqual(len(state["audit"]), 8)

    def test_bad_input_is_400_and_missing_mission_is_reported(self) -> None:
        self.assertEqual(self.jreq("/api/missions", "POST", {"title": "x", "agent_entries": "sometimes"})[0], 400)
        self.assertEqual(self.jreq("/api/missions/nope/claims", "POST", {"statement": "x"})[0], 400)
        self.assertEqual(self.jreq("/api/claims/nope", "PATCH", {"statement": "x"})[0], 404)

    def test_pharmacology_is_scoped_per_mission_in_client_and_state(self) -> None:
        _, m1 = self.jreq("/api/missions", "POST", {"title": "Pharma Mission"})
        _, m2 = self.jreq("/api/missions", "POST", {"title": "Supply Chain Mission"})
        st, ph = self.jreq("/api/pharmacology", "POST", {
            "mission_id": m1["id"], "compound": "Vemurafenib", "chembl_id": "CHEMBL1229517",
            "target": "BRAF", "organism": "Homo sapiens", "assay_id": "CHEMBL1",
            "activity_type": "IC50", "relation": "=", "value": 31.0, "units": "nM",
        })
        self.assertEqual((st, ph["mission_id"]), (201, m1["id"]))
        _, state = self.jreq("/api/state")
        self.assertEqual([p["mission_id"] for p in state["pharmacology"]], [m1["id"]])
        self.assertNotIn(m2["id"], [p["mission_id"] for p in state["pharmacology"]])
        js = (Path(server.WEB_DIR) / "codex.js").read_text(encoding="utf-8")
        self.assertIn("p.mission_id === m.id", js)
        self.assertIn("desk-stage-2", js)

    def test_agent_rest_review_mode_guard(self) -> None:
        _, m = self.jreq("/api/missions", "POST", {"title": "Guard Test", "agent_entries": "review"})
        mid = m["id"]
        _, idea = self.jreq(f"/api/missions/{mid}/ideas", "POST", {"title": "Idea 1"})
        _, owner_claim = self.jreq(f"/api/missions/{mid}/claims", "POST", {"statement": "Owner claim", "counterpoint": "None"})
        _, token = db.create_token(self.cfg.db_path, "claude", "agent")
        bearer = {"Authorization": f"Bearer {token}"}

        self.assertEqual(self.jreq("/api/missions", "POST", {"title": "Agent mission"}, bearer)[0], 403)
        self.assertEqual(self.jreq(f"/api/missions/{mid}", "PATCH", {"title": "Hijacked"}, bearer)[0], 400)
        self.assertEqual(self.jreq(f"/api/missions/{mid}/gates/G1", "PUT", {"state": "pass"}, bearer)[0], 403)
        self.assertEqual(self.jreq(f"/api/missions/{mid}/flag-stale", "POST", {"reason": "x"}, bearer)[0], 403)
        self.assertEqual(self.jreq(f"/api/ideas/{idea['id']}", "PATCH", {"stage": "Hold"}, bearer)[0], 403)

        st, _ = self.jreq(f"/api/claims/{owner_claim['id']}", "PATCH", {"statement": "Rewritten by agent"}, bearer)
        self.assertEqual(st, 400)
        claims = db.get_mission(self.cfg.db_path, mid)["claims"]
        self.assertEqual(next(c for c in claims if c["id"] == owner_claim["id"])["statement"], "Owner claim")

        st, draft = self.jreq(f"/api/missions/{mid}/claims", "POST", {"statement": "Draft by agent"}, bearer)
        self.assertEqual((st, draft["review_status"]), (201, "ai_suggestion"))

    def test_rocrate_scoping_protocol_text_bibtex_and_filename(self) -> None:
        _, m1 = self.jreq("/api/missions", "POST", {
            "code": "ZGTX-01 / Test?", "title": "Export Mission", "question": "Q1", "protocol_text": "Proto v1",
        })
        _, m2 = self.jreq("/api/missions", "POST", {"code": "ZGTX-02", "title": "Other Mission", "question": "Q2"})
        m1_id, m2_id = m1["id"], m2["id"]
        self.jreq(f"/api/missions/{m1_id}/sources", "POST", {
            "title": "Paper {100%}", "zotero_key": "ZKEY1", "authors": "Smith {A} & 100%", "year": "2025", "doi": "10.1000/test",
        })
        self.jreq(f"/api/missions/{m1_id}/claims", "POST", {
            "statement": "Claim 1", "zotero_key": "ZKEY1", "source_title": "Paper {100%}",
        })
        self.jreq(f"/api/missions/{m1_id}/runs", "POST", {"id": "run-m1", "script": "a.py", "summary": "ok"})
        self.jreq(f"/api/missions/{m2_id}/runs", "POST", {"id": "run-m2", "script": "b.py", "summary": "keep"})
        self.jreq("/api/pharmacology", "POST", {"id": "ph-m1", "mission_id": m1_id, "compound": "DrugA", "value": "10"})
        self.jreq("/api/pharmacology", "POST", {"id": "ph-m2", "mission_id": m2_id, "compound": "DrugB", "value": "20"})
        self.jreq("/api/intake", "POST", {"id": "sig-m1", "mission_id": m1_id, "title": "Signal 1"})
        self.jreq("/api/intake", "POST", {"id": "sig-m2", "mission_id": m2_id, "title": "Signal 2"})

        fname, blob = rocrate.export_mission_zip(self.cfg.db_path, m1_id, creator="Ada")
        self.assertEqual(fname, "zgtx-01-test-ro-crate.zip")
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            bib = zf.read("references.bib").decode()
            self.assertIn("author = {Smith \\{A\\} & 100\\%}", bib)
            self.assertIn("doi = {10.1000/test}", bib)
            self.assertIn("title = {Paper \\{100\\%\\}}", bib)
            bundle = json.loads(zf.read("mission.json"))

        self.assertEqual([p["id"] for p in bundle["mission"]["pharmacology"]], ["ph-m1"])
        self.assertEqual([i["id"] for i in bundle["mission"]["intake"]], ["sig-m1"])

        with tempfile.TemporaryDirectory() as clean:
            clean_db = Path(clean) / "restored.sqlite3"
            db.init_db(clean_db)
            db.create_mission(clean_db, {"id": m2_id, "code": "ZGTX-02", "title": "Clean M2"})
            db.add_run(clean_db, m2_id, {"id": "run-m2", "script": "b.py", "summary": "keep"})
            tampered = dict(bundle)
            tampered["zotero"] = [{"item_key": "EVIL1", "title": "Injected"}]
            tampered["pharmacology"] = [{"id": "ph-evil", "mission_id": m2_id, "compound": "EvilDrug"}]
            tampered["intake"] = [{"id": "sig-evil", "mission_id": m2_id, "title": "EvilSignal"}]
            tampered["mission"] = dict(bundle["mission"])
            tampered["mission"]["runs"] = [{**r, "mission_id": m2_id} for r in bundle["mission"]["runs"]]
            tampered["mission"]["datasets"] = [{"id": "ds-m1", "mission_id": m2_id, "name": "DS1"}]
            rocrate.restore_mission_bundle(clean_db, tampered)

            st_clean = db.get_full_state(clean_db)
            self.assertEqual(st_clean["zotero"]["count"], 0)
            m1_restored = db.get_mission(clean_db, m1_id)
            m2_restored = db.get_mission(clean_db, m2_id)
            self.assertEqual([p["id"] for p in m1_restored["pharmacology"]], ["ph-m1"])
            self.assertEqual([i["id"] for i in m1_restored["intake"]], ["sig-m1"])
            self.assertEqual([d["mission_id"] for d in m1_restored["datasets"]], [m1_id])
            self.assertEqual([r["id"] for r in m1_restored["runs"]], ["run-m1"])
            self.assertEqual([r["id"] for r in m2_restored["runs"]], ["run-m2"])
            self.assertEqual(m2_restored["datasets"], [])
            self.assertEqual(m2_restored["pharmacology"], [])
            self.assertEqual(m2_restored["intake"], [])

            # ingest_payload updates protocol_text alongside protocol_sha256 on conflict
            db.ingest_payload(clean_db, {
                "missions": [{"id": m1_id, "code": "ZGTX-01", "title": "Export Mission", "protocol_text": "Proto v2"}],
            })
            updated = db.get_mission(clean_db, m1_id)
            self.assertEqual(updated["protocol_text"], "Proto v2")
            self.assertEqual(updated["protocol_sha256"], db.sha256_text("Proto v2"))

    def test_run_id_collision_guard_and_receipts_suffix(self) -> None:
        _, rec = receipts.run_command([sys.executable, "-c", "print('ok')"])
        self.assertRegex(rec["id"], r"^run-\d{8}-\d{6}-[0-9a-f]{4}$")

        _, m1 = self.jreq("/api/missions", "POST", {"title": "M1"})
        _, m2 = self.jreq("/api/missions", "POST", {"title": "M2"})
        st, _ = self.jreq(f"/api/missions/{m1['id']}/runs", "POST", {"id": "run-shared", "script": "a.py", "summary": "m1"})
        self.assertEqual(st, 201)
        st2, err = self.jreq(f"/api/missions/{m2['id']}/runs", "POST", {"id": "run-shared", "script": "b.py", "summary": "m2"})
        self.assertEqual(st2, 400)
        self.assertIn("another mission", err["error"])
        self.assertEqual(db.get_mission(self.cfg.db_path, m1["id"])["runs"][0]["summary"], "m1")

    def test_http_and_db_robustness(self) -> None:
        _, m = self.jreq("/api/missions", "POST", {"code": "ZGTX-03", "title": "Seeded"})
        _, m2 = self.jreq("/api/missions", "POST", {"title": "Auto Code"})
        self.assertEqual(m2["code"], "ZGTX-04")
        mid = m["id"]
        _, idea = self.jreq(f"/api/missions/{mid}/ideas", "POST", {"title": "I1"})
        _, claim = self.jreq(f"/api/missions/{mid}/claims", "POST", {"statement": "C1"})
        _, dec = self.jreq(f"/api/missions/{mid}/decisions", "POST", {"title": "D1"})

        for path in (f"/api/missions/{mid}", f"/api/ideas/{idea['id']}", f"/api/claims/{claim['id']}", f"/api/decisions/{dec['id']}"):
            self.assertEqual(self.jreq(path, "PATCH", {})[0], 400, path)
        self.assertEqual(self.jreq(f"/api/missions/{mid}", "PATCH", {"title": "   "})[0], 400)
        self.assertEqual(self.jreq(f"/api/ideas/{idea['id']}", "PATCH", {"title": ""})[0], 400)
        self.assertEqual(self.jreq(f"/api/claims/{claim['id']}", "PATCH", {"statement": "  "})[0], 400)

        self.assertEqual(self.jreq(f"/api/missions/{mid}/gates/G1", "PUT", {"state": "pass", "sort_order": []})[0], 400)
        self.assertEqual(self.jreq("/api/pharmacology", "POST", {"compound": "X", "ruler_pct": []})[0], 400)
        self.assertEqual(self.jreq(f"/api/missions/{mid}/runs", "POST", {"script": "a.py", "peak_ram_mb": "bad"})[0], 400)
        self.assertEqual(self.jreq("/api/ingest", "POST", {"missions": [{"id": mid}]})[0], 400)

        st, gate = self.jreq(f"/api/missions/{mid}/gates/G%201", "PUT", {"state": "pass"})
        self.assertEqual((st, gate["code"]), (200, "G 1"))
        self.assertEqual(self.req("/%2e%2e/etc/passwd")[0] in (400, 404), True)

        with mock.patch("zgtx.connectors._get_json", side_effect=urllib.error.URLError("offline")):
            self.assertEqual(self.jreq("/api/lookup/europepmc?q=braf")[0], 502)
        with mock.patch("zgtx.connectors._get_json", side_effect=TimeoutError("timed out")):
            self.assertEqual(self.jreq("/api/lookup/chembl?q=vemurafenib")[0], 502)

    def test_codex_client_xss_scoping_and_crud(self) -> None:
        js = (Path(server.WEB_DIR) / "codex.js").read_text(encoding="utf-8")
        for attr in ('data-idea-stage="${esc(', 'data-promote="${esc(', 'data-clear-stale="${esc(',
                     'data-approve-decision="${esc(', 'data-sig-id="${esc(', 'data-mid="${esc('):
            self.assertIn(attr, js)
        self.assertIn("i.mission_id === m.id || !i.mission_id", js)
        self.assertIn("epmcResults = []", js)
        self.assertIn("chemblResults = []", js)
        self.assertIn("Edit Project", js)
        self.assertIn("computePkMetrics", js)


class ProxyModeTests(ServerCase):
    env = {"ZGTX_AUTH": "proxy", "ZGTX_PROXY_HEADERS": "X-Test-User", "ZGTX_TOKEN_PREFIX": "/agents"}

    def test_token_prefix_accepts_only_tokens(self) -> None:
        user = {"X-Test-User": "Grace"}  # a proxy that skips sign-in here may pass this header straight through
        self.assertEqual(self.jreq("/agents/api/state", headers=user)[0], 401)
        _, token = db.create_token(self.cfg.db_path, "claude", "agent")
        bearer = {"Authorization": f"Bearer {token}", **user}
        st, me = self.jreq("/agents/api/me", headers=bearer)
        self.assertEqual((st, me["name"], me["kind"]), (200, "claude", "agent"))
        self.assertEqual(self.req("/agents/", headers=bearer)[0], 401)
        st, raw = self.req("/agents/mcp", "POST", {"jsonrpc": "2.0", "id": 1, "method": "ping"}, bearer)
        self.assertEqual((st, json.loads(raw)["id"]), (200, 1))

    def test_proxy_header_required_and_csrf_guard(self) -> None:
        self.assertEqual(self.jreq("/api/state")[0], 401)
        self.assertEqual(self.req("/api/health")[0], 200)
        user = {"X-Test-User": "Grace"}
        self.assertEqual(self.jreq("/api/me", headers=user)[1]["name"], "Grace")
        st, _ = self.req("/api/missions", "POST", headers={**user, "Content-Type": "text/plain"})
        self.assertEqual(st, 415)
        self.assertEqual(self.jreq("/api/missions", "POST", {"title": "t", "agent_entries": "review"}, user)[0], 201)
        self.assertEqual(self.jreq("/api/state", headers={"Authorization": "Bearer zgtx_wrong", **user})[0], 401)


class AddonAndThemeTests(ServerCase):
    def setUp(self) -> None:
        sys.path.insert(0, str(FIXTURES))
        self.theme = tempfile.TemporaryDirectory()
        Path(self.theme.name, "index.html").write_text("<!doctype html><title>themed</title>")
        self.env = {"ZGTX_ADDONS": "sample_addon", "ZGTX_THEME_DIR": self.theme.name}
        super().setUp()

    def tearDown(self) -> None:
        super().tearDown()
        self.theme.cleanup()
        sys.path.remove(str(FIXTURES))

    def test_addon_routes_state_script_export_and_theme(self) -> None:
        self.assertEqual(self.jreq("/api/sample/echo/hi")[1], {"echo": "hi", "by": "Ada"})
        _, state = self.jreq("/api/state")
        self.assertEqual((state["sample"], state["addons"]), ({"ok": True}, ["sample_addon"]))
        self.assertIn(b"registerTab", self.req("/addons.js")[1])
        self.assertIn(b"themed", self.req("/")[1])
        self.assertEqual(self.req("/codex.js")[0], 200)  # theme falls back to built-in files
        _, m = self.jreq("/api/missions", "POST", {"title": "t", "agent_entries": "direct"})
        with zipfile.ZipFile(io.BytesIO(self.req(f"/api/missions/{m['id']}/export")[1])) as zf:
            self.assertEqual(json.loads(zf.read("mission.json"))["sample_extra"], m["id"])


class MigrationAndCliTests(unittest.TestCase):
    def test_1x_database_upgrades_in_place(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "zgtx.sqlite3"
            con = sqlite3.connect(path)
            con.executescript("""
                CREATE TABLE missions (id TEXT PRIMARY KEY, code TEXT NOT NULL UNIQUE, title TEXT NOT NULL, question TEXT NOT NULL DEFAULT '',
                  status TEXT NOT NULL DEFAULT '', stage TEXT NOT NULL DEFAULT '', next_action TEXT NOT NULL DEFAULT '', last_decision TEXT NOT NULL DEFAULT '',
                  protocol_version TEXT NOT NULL DEFAULT '', protocol_text TEXT NOT NULL DEFAULT '', protocol_sha256 TEXT NOT NULL DEFAULT '',
                  protocol_note TEXT NOT NULL DEFAULT '', protocol_updated TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
                CREATE TABLE decisions (id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, date TEXT NOT NULL, author TEXT NOT NULL DEFAULT '',
                  title TEXT NOT NULL, alternatives TEXT NOT NULL DEFAULT '', rationale TEXT NOT NULL DEFAULT '', next_step TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
                CREATE TABLE runs (id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, script TEXT NOT NULL, tool TEXT NOT NULL DEFAULT 'python',
                  git_commit TEXT NOT NULL DEFAULT '', env_lock TEXT NOT NULL DEFAULT '', host TEXT NOT NULL DEFAULT '', ran_at TEXT NOT NULL,
                  gate_status TEXT NOT NULL DEFAULT 'PASS', peak_ram_mb REAL NOT NULL DEFAULT 0, summary TEXT NOT NULL DEFAULT '',
                  params_json TEXT NOT NULL DEFAULT '{}', outputs_json TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL);
                CREATE TABLE company_meta (key TEXT PRIMARY KEY, value_json TEXT NOT NULL, updated_at TEXT NOT NULL);
                INSERT INTO missions(id, code, title, created_at, updated_at) VALUES ('m-1', 'ZGTX-01', 'Old', 't', 't');
                INSERT INTO decisions(id, mission_id, date, title, created_at) VALUES ('d-1', 'm-1', '2026-01-01', 'Old decision', 't');
                INSERT INTO runs(id, mission_id, script, ran_at, created_at) VALUES ('r-1', 'm-1', 'a.py', 't', 't');
                INSERT INTO company_meta VALUES ('pro_status', '{"last_sync_at": "2026-12-01T00:00:00+00:00", "host": "laptop"}', 't');
            """)
            con.commit()
            con.close()
            db.init_db(path)
            db.init_db(path)  # idempotent
            m = db.get_mission(path, "m-1")
            self.assertEqual((m["agent_entries"], m["decisions"][0]["review_status"], m["runs"][0]["inputs"]), ("review", "owner_reviewed", []))
            self.assertEqual(db.get_full_state(path)["sync"]["last_sync_at"], "2026-12-01T00:00:00+00:00")

    def test_cli_run_records_a_receipt_with_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            data = Path(d) / "in.csv"
            data.write_text("a,b\n1,2\n")
            out = Path(d) / "out.txt"
            db.init_db(Path(d) / "zgtx.sqlite3")
            mid = db.create_mission(Path(d) / "zgtx.sqlite3", {"title": "t"})
            script = f"open({str(out)!r}, 'w').write('x'); print('{{\"gate_status\": \"PASS\", \"summary\": \"ok\"}}')"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                rc = cli.main(["--data-root", d, "--client-env", "/nonexistent", "run", mid["id"], "--input", str(data), "--output", str(out), "--", sys.executable, "-c", script])
            self.assertEqual(rc, 0)
            run = db.get_mission(Path(d) / "zgtx.sqlite3", mid["id"])["runs"][0]
            self.assertEqual((run["gate_status"], run["summary"]), ("PASS", "ok"))
            self.assertIn("sha256:", run["inputs"][0])
            self.assertIn("sha256:", run["outputs"][0])


if __name__ == "__main__":
    unittest.main()
