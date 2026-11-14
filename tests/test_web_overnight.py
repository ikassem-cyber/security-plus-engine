"""Overnight 2026-11-12 (MODES13-02, owner OQ-2): the Progress Analytics and Dashboard pages show how many saved
records were rejected (not counted), as the CLI progress text already does. Needs .venv-web. Temp files only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import history, main as engine, web_service as ws

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
REJECTED_TEXT = "Rejected records"


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class RejectedCountOnPagesTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        for name, fname in (("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
                            ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                            ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
            p = patch.object(ws, name, self.dir / fname)
            p.start()
            self.addCleanup(p.stop)
        q = next(x for x in engine.QUESTIONS if x.question_id == "Q0090")  # a reviewed assessment item
        t = datetime.now(timezone.utc) - timedelta(hours=2)
        good, _ = ws.record_attempt(q, q.correct_answer, "sure", "A1", timestamp=t.isoformat())
        rows = json.loads((self.dir / "study_history.json").read_text())
        # IMPORTED (owner Q1/Q8): a hand-edited copy contradicting the stored answer -> rejected by the ingest step
        bad = dict(rows[0], attempt_id="A2", correct=False, timestamp=(t + timedelta(minutes=5)).isoformat())
        history.save_history(rows + [bad], self.dir / "study_history.json")

    def page(self, name):
        at = self.AppTest.from_file(APP, default_timeout=300).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value(name).run()
        self.assertFalse(at.exception, at.exception)
        return " ".join(str(getattr(e, "value", "")) for e in list(at.caption) + list(at.markdown) + list(at.warning))

    def test_progress_analytics_shows_rejected_count(self):
        text = self.page("Progress Analytics")
        self.assertIn(REJECTED_TEXT, text)
        self.assertIn("1", text.split(REJECTED_TEXT, 1)[1][:200])

    def test_dashboard_shows_rejected_count(self):
        self.assertIn(REJECTED_TEXT, self.page("Dashboard"))

    def test_no_rejected_caption_for_clean_history(self):
        rows = json.loads((self.dir / "study_history.json").read_text())
        history.save_history(rows[:1], self.dir / "study_history.json")
        self.assertNotIn(REJECTED_TEXT, self.page("Progress Analytics"))


if __name__ == "__main__":
    unittest.main()
