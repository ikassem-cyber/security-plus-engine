"""Tests for tools/audit_loop.py classification: refusals, missing audits and open findings never count as PASS."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "audit_loop", Path(__file__).resolve().parents[1] / "tools" / "audit_loop.py")
audit_loop = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit_loop)


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.res, self.log = self.d / "r.md", self.d / "l.txt"

    def _w(self, res=None, log="reasoning effort: high\n"):
        if res is not None:
            self.res.write_text(res)
        self.log.write_text(log)
        return audit_loop.classify(self.res, self.log)

    def test_refusal_is_refused_not_pass(self):
        out = self._w(None, "reasoning effort: high\nERROR: This content was flagged for possible cybersecurity risk.")
        self.assertEqual(out["status"], "REFUSED")

    def test_refusal_even_with_pass_text_is_refused(self):
        out = self._w("**Overall verdict: PASS**", "ERROR: flagged for possible cybersecurity risk")
        self.assertEqual(out["status"], "REFUSED")

    def test_missing_result_is_incomplete(self):
        self.assertEqual(self._w(None)["status"], "INCOMPLETE")

    def test_no_verdict_line_is_incomplete(self):
        self.assertEqual(self._w("some notes, no verdict")["status"], "INCOMPLETE")

    def test_fail_with_findings(self):
        out = self._w("**X1-01 — high — OPEN: something broke**\n\n**Overall verdict: FAIL**")
        self.assertEqual(out["status"], "FAIL")
        self.assertEqual(out["findings"][0]["severity"], "high")
        self.assertEqual(out["effort"], "high")

    def test_pass_overridden_by_open_medium(self):
        out = self._w("**X1-02 — medium — OPEN: gap**\n**Overall verdict: PASS**")
        self.assertEqual(out["status"], "FAIL")

    def test_pass_with_only_low(self):
        out = self._w("**X1-03 — low — OPEN: nit**\n**Overall verdict: PASS**")
        self.assertEqual(out["status"], "PASS")

    def test_real_m7_refusal_log_is_refused(self):
        repo = Path(__file__).resolve().parents[1]
        log = repo / "docs" / "completion" / "codex" / "modes7-REFUSED-log.txt"
        if not log.exists():
            self.skipTest("M7 refusal evidence not present")
        self.assertEqual(audit_loop.classify(self.d / "none.md", log)["status"], "REFUSED")


class SnapshotManifestTests(unittest.TestCase):
    def test_manifest_is_inside_snapshot(self):
        import os
        from unittest import mock
        tmp = Path(tempfile.mkdtemp())
        repo = tmp / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / "src" / "a.py").write_text("x = 1\n")
        (repo / "data" / "user").mkdir(parents=True)
        (repo / "data" / "user" / "progress.json").write_text("{}")
        with mock.patch.object(audit_loop, "REPO", repo), \
             mock.patch.object(audit_loop, "SCRATCH", tmp / "snaps"), \
             mock.patch.object(audit_loop, "CODEX_DIR", repo / "docs" / "completion" / "codex"):
            dest = audit_loop.snapshot("snap-t")
        inner = dest / "docs" / "completion" / "codex" / "snap-t.MANIFEST.sha256"
        self.assertTrue(inner.exists())
        self.assertIn("./src/a.py", inner.read_text())
        self.assertFalse((dest / "data" / "user").exists())


if __name__ == "__main__":
    unittest.main()
