"""End-to-end backend, persistence, security, RO-Crate, and G2 leakage tests for Forge ZGTX."""
from __future__ import annotations

import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import server
from tools import cellular_g2_audit
from zgtx import db, rocrate


class ZgtxServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.data_root = Path(self.tmp.name)
        os.environ["ZGTX_QUIET"] = "1"
        os.environ["ZGTX_PRO_TOKEN"] = "test-secret-pro-token-32chars-min"
        os.environ.pop("ZGTX_HAL_WEBSITE_URL", None)
        self.srv = server.create_server("127.0.0.1", 0, data_root=self.data_root)
        self.port = self.srv.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def _req(self, path: str, method: str = "GET", body: dict | None = None, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        hdrs = dict(headers or {})
        raw = None
        if body is not None:
            raw = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=raw, method=method, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_health_static_and_icons(self) -> None:
        st, raw = self._req("/api/health")
        self.assertEqual(st, 200)
        h = json.loads(raw)
        self.assertTrue(h["ok"])
        self.assertEqual(h["app_id"], "zgtx")
        self.assertEqual(h["version"], "1.0.0")

        for asset in ("/", "/forge-header.css", "/codex.css", "/codex.js", "/icon-32.png", "/icon-64.png", "/icon-dark-180.png", "/manifest.webmanifest"):
            s, b = self._req(asset)
            self.assertEqual(s, 200, f"failed loading {asset}")
            self.assertGreater(len(b), 100)

    def test_honest_hal_disconnected(self) -> None:
        st, raw = self._req("/api/hal/website")
        self.assertEqual(st, 200)
        hal = json.loads(raw)
        self.assertEqual(hal["website"], "zigguratx.ca")
        self.assertEqual(hal["status"], "not_connected")

    def test_pro_ingest_auth_boundary(self) -> None:
        st, _ = self._req("/api/pro/ingest", method="POST", body={"runs": []})
        self.assertEqual(st, 401)
        st, _ = self._req("/api/pro/ingest", method="POST", body={"runs": []}, headers={"Authorization": "Bearer wrong"})
        self.assertEqual(st, 401)
        st, raw = self._req(
            "/api/pro/ingest",
            method="POST",
            body={"host": "MacBookPro", "zotero": [{"item_key": "ABCD1234", "title": "Nyman 2020"}]},
            headers={"Authorization": "Bearer test-secret-pro-token-32chars-min"},
        )
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(raw)["counts"]["zotero"], 1)

    def test_full_scientific_workflow_persistence_and_rocrate_restore(self) -> None:
        # 1. Create mission, idea, AI suggestion claim + counterpoint, decision, opportunity
        st, raw = self._req("/api/missions", method="POST", body={
            "code": "ZGTX-01",
            "title": "Cellular Interrogation",
            "question": "Does adaptive observation outperform fixed schedules?",
            "next_action": "Run G2 leakage audit",
        })
        self.assertEqual(st, 201)
        mid = json.loads(raw)["id"]

        st, raw = self._req(f"/api/missions/{mid}/ideas", method="POST", body={"title": "TP53 repair", "stage": "Seed", "rationale": "Initial concept"})
        self.assertEqual(st, 201)
        iid = json.loads(raw)["id"]
        st, raw = self._req(f"/api/ideas/{iid}", method="PATCH", body={"stage": "Archived", "archive_reason": "No wet-lab partner yet"})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(raw)["stage"], "Archived")

        st, raw = self._req(f"/api/missions/{mid}/claims", method="POST", body={
            "statement": "Interpolated CSV leaks future timepoints",
            "source_title": "Nyman 2020 save_data.m",
            "zotero_key": "ABCD1234",
            "reading_scope": "Full text + code",
            "counterpoint": "Usable as non-causal reference only",
            "review_status": "ai_suggestion",
            "author": "Ishtar",
        })
        self.assertEqual(st, 201)
        cid = json.loads(raw)["id"]
        self.assertEqual(json.loads(raw)["review_status"], "ai_suggestion")

        # Promote AI claim to owner_reviewed
        st, raw = self._req(f"/api/claims/{cid}", method="PATCH", body={"review_status": "owner_reviewed", "author": "Mujtaba"})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(raw)["review_status"], "owner_reviewed")

        # Record decision & opportunity (eligibility defaults to Unknown)
        st, _ = self._req(f"/api/missions/{mid}/decisions", method="POST", body={"title": "Require G2 gate", "rationale": "Prevent false positives"})
        self.assertEqual(st, 201)
        st, raw = self._req("/api/opportunities", method="POST", body={"mission_id": mid, "org": "CCS", "title": "Spark Grant"})
        self.assertEqual(st, 201)
        self.assertEqual(json.loads(raw)["eligibility"], "Unknown")

        # Trigger staleness propagation without altering decision
        st, raw = self._req(f"/api/missions/{mid}/flag-stale", method="POST", body={"reason": "Dataset commit updated"})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(raw)["affected_claims"], 1)

        # Export RO-Crate ZIP and verify required scientific files + EXCLUSIONS.md
        st, zbytes = self._req(f"/api/missions/{mid}/export")
        self.assertEqual(st, 200)
        with zipfile.ZipFile(io.BytesIO(zbytes), "r") as zf:
            names = set(zf.namelist())
            self.assertTrue({"ro-crate-metadata.json", "mission.json", "claims.md", "references.bib", "EXCLUSIONS.md"}.issubset(names))
            bundle = json.loads(zf.read("mission.json").decode("utf-8"))
            self.assertIn("Excluded by design", zf.read("EXCLUSIONS.md").decode("utf-8"))

        # Clean-room restore into a fresh blank database
        with tempfile.TemporaryDirectory() as clean_dir:
            clean_db = Path(clean_dir) / "restored.sqlite3"
            db.init_db(clean_db)
            rocrate.restore_mission_bundle(clean_db, bundle)
            restored = db.get_full_state(clean_db)
            self.assertEqual(len(restored["missions"]), 1)
            self.assertEqual(restored["missions"][0]["title"], "Cellular Interrogation")
            self.assertEqual(len(restored["missions"][0]["claims"]), 1)
            self.assertTrue(restored["missions"][0]["claims"][0]["stale"])
            self.assertEqual(len(restored["opportunities"]), 1)

        # Restart server on same data root to prove SQLite WAL persistence
        self.srv.shutdown()
        self.srv.server_close()
        self.srv = server.create_server("127.0.0.1", 0, data_root=self.data_root)
        self.port = self.srv.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

        st, raw = self._req("/api/state")
        self.assertEqual(st, 200)
        reloaded = json.loads(raw)
        self.assertEqual(len(reloaded["missions"]), 1)
        self.assertGreaterEqual(len(reloaded["audit"]), 5)

    def test_real_cellular_interrogation_g2_leakage_audit(self) -> None:
        audit_dir = cellular_g2_audit.DEFAULT_AUDIT_DIR
        if not (audit_dir / "nyman-data.csv").is_file():
            self.skipTest("Local Nyman audit files not present in this environment")
        rc_clean, rec_clean = cellular_g2_audit.run_audit(audit_dir, inject_leak=False)
        self.assertEqual(rc_clean, 0)
        self.assertEqual(rec_clean["gate_status"], "PASS")
        self.assertEqual(rec_clean["max_policy_drift_on_future_perturbation"], 0.0)
        self.assertTrue(rec_clean["time_discrepancy_74m_verified_in_main_m"])

        rc_leak, rec_leak = cellular_g2_audit.run_audit(audit_dir, inject_leak=True)
        self.assertEqual(rc_leak, 2)
        self.assertEqual(rec_leak["gate_status"], "FAIL (LEAKAGE)")
        self.assertGreater(rec_leak["max_policy_drift_on_future_perturbation"], 0.01)


if __name__ == "__main__":
    unittest.main()
