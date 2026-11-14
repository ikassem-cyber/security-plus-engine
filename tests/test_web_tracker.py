"""Readiness Tracker page (web_app.page_tracker) under Streamlit AppTest (.venv-web). Temp files only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never touch a pre-set learner data dir
import hashlib
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from tests.test_readiness_tracker import CONTROL_PAIR, DISTINCT, FORBIDDEN, rec

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class TrackerPageTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        from security_plus_engine import web_service as ws
        self.AppTest, self.ws = AppTest, ws
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        for name, fname in (("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
                            ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                            ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
            p = patch.object(ws, name, self.dir / fname)
            p.start()
            self.addCleanup(p.stop)
        self.app_path = str(Path(ws.__file__).with_name("web_app.py"))

    def write(self, name, rows):
        (self.dir / name).write_text(json.dumps(rows), encoding="utf-8")

    def open(self):
        at = self.AppTest.from_file(self.app_path, default_timeout=180).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value("Readiness Tracker").run()
        self.assertFalse(at.exception, at.exception)
        return at

    @staticmethod
    def text(at):
        parts = [str(e.value) for kind in ("markdown", "caption", "info", "warning", "error", "success", "header",
                                           "subheader") for e in getattr(at, kind)]
        parts += [json.dumps(t.value.to_dict(orient="records"), default=str) for t in at.table]
        return "\n".join(parts)

    def digest(self):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.dir.iterdir()) if p.is_file()}

    def test_empty_learner_sees_insufficient_data_and_scope(self):
        at = self.open()
        text = self.text(at)
        self.assertIn("Readiness Tracker", [h.value for h in at.header])
        self.assertIn("EXPERIMENTAL", text)
        self.assertIn("Not enough valid evidence yet", text)
        self.assertIn("Insufficient data", text)
        self.assertIn("Coverage across all 28 objectives", text)
        self.assertIn("criterion 6", text)
        self.assertEqual(len(at.table[0].value), 28, "one row per official objective")
        self.assertIsNone(FORBIDDEN.search(text))

    def test_learner_view_drill_down_and_read_only(self):
        now = datetime.now(timezone.utc)
        a, b = CONTROL_PAIR
        miss = rec(DISTINCT[0], now - timedelta(days=2), False)
        self.write("study_history.json", [rec(a, now - timedelta(days=6)), rec(b, now - timedelta(days=2)), miss])
        before = self.digest()
        at = self.open()
        text = self.text(at)
        self.assertIn(DISTINCT[0].concept_id, text, "the weak concept is listed")
        self.assertIn("Attempts vs valid evidence", text)
        at.selectbox(key="tracker-objective").set_value(a.objective_id).run()
        at.selectbox(key="tracker-concept").set_value(a.concept_id).run()
        self.assertFalse(at.exception, at.exception)
        text = self.text(at)
        self.assertIn(f"**{a.concept_id} ", text)
        self.assertIn("supported: yes", text)
        self.assertIn("Demonstrated", text)
        self.assertIsNone(FORBIDDEN.search(text))
        self.assertEqual(self.digest(), before, "viewing the tracker writes nothing")

    def test_mock_exclusion_reasons_are_shown(self):
        from tests import test_b3_readiness as b3
        short = b3.mock(1, items=30)
        short["submitted_at"] = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        short["started_at"] = (datetime.now(timezone.utc) - timedelta(days=1, minutes=40)).isoformat()
        self.write("mock_exam_history.json", [short])
        at = self.open()
        self.assertIn("not full length", self.text(at))

    def test_benchmark_form_records_once_and_shows_the_comparison(self):
        self.write("study_history.json", [])
        before = self.digest()
        at = self.open()
        at.text_input(key="bm-provider").set_value("Vendor A")
        at.text_input(key="bm-score").set_value("70/90")
        at.text_input(key="bm-dom-1.0").set_value("80")
        at.button(key="bm-submit").click().run()
        self.assertFalse(at.exception, at.exception)
        stored = json.loads((self.dir / "external_benchmarks.json").read_text())
        self.assertEqual(len(stored), 1)
        self.assertEqual(stored[0]["score_percent"], 77.8)
        text = self.text(at)
        self.assertIn("Benchmark result recorded", text)
        self.assertIn("Vendor A", text)
        self.assertIn("Uncalibrated", text)
        self.assertIn("insufficient data", text)
        at.button(key="bm-submit").click().run()  # the form was cleared: a second click stores nothing
        self.assertTrue(any("Provider is required" in e.value for e in at.error))
        self.assertEqual(len(json.loads((self.dir / "external_benchmarks.json").read_text())), 1)
        after = self.digest()
        self.assertEqual({k: v for k, v in after.items() if k in before}, before, "history files untouched")

    def test_invalid_benchmark_input_is_refused(self):
        at = self.open()
        at.text_input(key="bm-provider").set_value("Vendor A")
        at.text_input(key="bm-score").set_value("750")
        at.button(key="bm-submit").click().run()
        self.assertTrue(any("not a scaled score" in e.value for e in at.error))
        self.assertFalse((self.dir / "external_benchmarks.json").exists())

    def test_malformed_history_shows_an_error_not_a_report(self):
        (self.dir / "mock_exam_history.json").write_text("[1, 2", encoding="utf-8")
        before = self.digest()
        at = self.open()
        self.assertTrue(at.error)
        self.assertNotIn("Coverage across all 28 objectives", self.text(at))
        self.assertEqual(self.digest(), before)


class PagesOrderTests(unittest.TestCase):
    def test_tracker_sits_just_before_the_study_planner(self):
        src = (Path(__file__).resolve().parents[1] / "src" / "security_plus_engine" / "web_app.py").read_text()
        start = src.index("PAGES = (")
        pages = src[start:src.index(")", start)]
        self.assertTrue(pages.rstrip().endswith('"Readiness Tracker", "Study Planner"'))
        self.assertIn('"Readiness Tracker": page_tracker', src)


if __name__ == "__main__":
    unittest.main()
