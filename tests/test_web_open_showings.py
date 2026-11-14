"""MODES6-02 / CYC7 web wiring: web_service.evidence_context and web_service.exposure_map include open test-session
showings (evidence.open_session_showings), keep the owner exemption and fail closed on malformed session documents;
a page then shows an error instead of evidence (AppTest; needs .venv-web). Every path is a temp file.

    .venv-web/bin/python -m unittest tests.test_web_open_showings -v
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import importlib.util
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, web_service as ws
from security_plus_engine.main import QUESTIONS

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
NOW = datetime.now(timezone.utc)
Q = next(q for q in QUESTIONS if q.purpose == "assessment" and not q.retired
         and q.content_review.get("status") in evidence.VALIDATED)


def answer(attempt_id):
    return {"question_id": Q.question_id, "concept_id": Q.concept_id, "answer": Q.correct_answer, "correct": True,
            "confidence": "sure", "timestamp": (NOW - timedelta(minutes=5)).isoformat(), "attempt_id": attempt_id,
            "content_fingerprint": evidence.content_fingerprint(Q)}


ROW = {"item_id": Q.question_id, "kind": "mcq", "shown_at": (NOW - timedelta(minutes=20)).isoformat(),
       "sitting": "S-1", "owner_attempt_id": "OWN-1", "context": "objective_test_open"}


class _TempData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.dir = d
        for name, value in {"HISTORY_PATH": d / "study_history.json", "PBQ_HISTORY_PATH": d / "pbq_history.json",
                            "MOCK_HISTORY_PATH": d / "mock.json",
                            "MOCK_PROGRESS_PATH": d / "mock_in_progress.json"}.items():
            p = patch.object(ws, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)


class WebServiceOpenShowingTests(_TempData):
    def test_evidence_context_and_exposure_map_include_open_showings(self):
        # 2026-11-12 (CYC14-02 fix): an own-showing link is valid only when the named answer EXISTS in the history
        # (evidence-spec 7.2/7.3, owner_of), as it always does in production once the page writes it; the owner's
        # answer is therefore part of the history here (earlier than OTHER-1, so it is not OTHER-1's prior showing
        # of interest: the open showing is).
        own = dict(answer("OWN-1"), timestamp=(NOW - timedelta(minutes=10)).isoformat())
        with patch.object(evidence, "open_session_showings", return_value=[ROW]):
            ctx = ws.evidence_context([answer("OTHER-1"), own], NOW)
            self.assertEqual(ctx.verdict(answer("OTHER-1")).blocker, "revealed_repeat", "another attempt sees it")
            self.assertIsNone(ctx.verdict(own).blocker, "the owner's own answer stays eligible")
            # an answer that is NOT in the history owns nothing: the showing stays unowned (counts for it too)
            alone = ws.evidence_context([answer("OTHER-1")], NOW)
            self.assertEqual(alone.verdict(answer("OWN-1")).blocker, "revealed_repeat")
            seen = ws.exposure_map()
        self.assertIn(Q.question_id, seen)
        self.assertEqual(seen.tagged[Q.question_id][0][1], ("open", "OWN-1"))

    def test_malformed_session_document_fails_closed(self):
        from security_plus_engine import test_sessions as ts
        (self.dir / ts.SESSIONS_NAME).write_text("{not json")
        with self.assertRaises(ws.HistoryError):
            ws.exposure_map()
        with self.assertRaises(ws.HistoryError):
            ws.evidence_context([], NOW)
        with self.assertRaises(ws.HistoryError):
            ws.concept_mastery([Q], [], (), NOW)

    def test_no_sessions_means_no_showings(self):
        self.assertEqual(dict(ws.exposure_map()), {})


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class OpenShowingPageTests(_TempData):
    def test_readiness_page_withholds_evidence_on_a_malformed_session_document(self):
        from streamlit.testing.v1 import AppTest
        from security_plus_engine import test_sessions as ts
        (self.dir / ts.SESSIONS_NAME).write_text("{not json")
        at = AppTest.from_file(APP, default_timeout=90).run()
        at.sidebar.radio(key="page").set_value("Readiness").run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any(ts.SESSIONS_NAME in str(e.value) or "Open test sessions" in str(e.value)
                            for e in at.error), [str(e.value) for e in at.error])
        self.assertEqual((self.dir / ts.SESSIONS_NAME).read_text(), "{not json", "the damaged file is untouched")


if __name__ == "__main__":
    unittest.main()
