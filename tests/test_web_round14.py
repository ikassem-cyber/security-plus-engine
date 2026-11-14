"""Repair round 14 real-workflow tests through the ACTUAL Streamlit pages (AppTest). Needs .venv-web:

    .venv-web/bin/python -m unittest tests.test_web_round14 -v

  * Mock Exam page: a 90-item mock submitted through the page with its PBQs answered fully, partly or left blank
    qualifies for readiness (MODES12-01, T-M12-01 / monotonicity);
  * Spaced Review page followed by a sibling of the same family 10 minutes later: the sibling's answer is not a
    revealed repeat (MODES12-02, T-M12-02);
  * a pre-revision answer in the learner's file: the pages render, the record is superseded_version and stays in
    the review queue (MODES12-03; owner OQ-1 pending, default switch).
Every path is a temporary file; learner data is never touched."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import copy
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, history, learning, main as engine, readiness, web_service as ws
from tests import round14_support as S

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
BY_ID = {q.question_id: q for q in engine.QUESTIONS}
ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}


def widget_shape(value):
    """A PBQ solution in the shape the page's widgets write (strings: web_service._pbq_task_value_ok)."""
    if isinstance(value, dict):
        return {str(k): v if isinstance(v, str) else str(v) for k, v in value.items()}
    if isinstance(value, list):
        return [widget_shape(x) if isinstance(x, dict) else x if isinstance(x, str) else str(x) for x in value]
    return value


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class Round14PageTests(unittest.TestCase):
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

    def app(self, page):
        at = self.AppTest.from_file(APP, default_timeout=300).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value(page).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def jload(self, name):
        p = self.dir / name
        return json.loads(p.read_text()) if p.exists() else []

    # -------------------------------------------------------------------------------------------- Mock Exam page
    def sit_mock(self, mode):
        for f in ("pbq_history.json", "mock_exam_history.json", "exposure_ledger.json"):
            (self.dir / f).unlink(missing_ok=True)
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(90)
        at.button(key="mock-start").click().run()
        self.assertFalse(at.exception, at.exception)
        state = json.loads((self.dir / "mock_exam_in_progress.json").read_text())
        pbqs = {p["pbq_id"]: p for p in __import__("security_plus_engine.pbq", fromlist=["x"]).load_pbqs()}
        for i, it in enumerate(state["form"]["items"]):
            if it["kind"] == "mcq":
                state["responses"][str(i)] = BY_ID[it["id"]].correct_answer
                state["confidence"][str(i)] = "sure"
            elif mode != "blank":
                state["responses"][str(i)] = S.solution_responses(pbqs[it["id"]], partial=mode == "partial")
                state["confidence"][str(i)] = "sure"
        ws.save_mock_progress(state)  # the page's own persistence writer
        self.assertEqual(ws._mock_progress_problem(state, set(BY_ID), set(pbqs)), None)
        at.run()
        for c in at.checkbox:  # the page asks for a confirmation only while items are unanswered
            if (c.key or "").endswith("-confirm"):
                c.check()
        next(b for b in at.button if (b.key or "").endswith("-submit")).click().run()
        at.run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(len(self.jload("mock_exam_history.json")), 1, "the page saved the result")
        now = datetime.now(timezone.utc) + timedelta(days=1)
        r = readiness.readiness(engine.QUESTIONS, [], self.jload("pbq_history.json"),
                                self.jload("mock_exam_history.json"), WEIGHTS, now,
                                exposure_ledger=self.jload("exposure_ledger.json"), session_showings=[])
        return r["mock_exams"]["results"][0], len(self.jload("pbq_history.json"))

    def test_mock_exam_page_with_full_partial_and_blank_pbqs_qualifies(self):
        got = {}
        for mode in ("blank", "partial", "full"):
            res, natives = self.sit_mock(mode)
            got[mode] = (res["qualifying"], res["rejected"], natives > 0)
        self.assertEqual(got["blank"][:2], (True, []))
        self.assertEqual(got["partial"], (True, [], True))
        self.assertEqual(got["full"], (True, [], True))

    # -------------------------------------------------------------------------------------- Spaced Review page
    def test_spaced_review_then_a_sibling_is_not_a_revealed_repeat(self):
        a, sib = BY_ID["Q0082"], BY_ID["Q4017"]
        old = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
        ws.record_attempt(a, a.correct_answer, "sure", ws.new_attempt_id(), timestamp=old)  # due by now
        at = self.app("Spaced Review")
        at.selectbox(key="review-objective").set_value(a.objective_id)
        at.button(key="review-start").click().run()
        self.assertEqual(at.session_state["session-review"]["queue"][0], a.question_id)
        next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(a.correct_answer)
        next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value("sure")
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)
        rec, _ = ws.record_attempt(sib, sib.correct_answer, "sure", ws.new_attempt_id())  # the sibling, next
        ctx = ws.evidence_context(ws.read_history(), datetime.now(timezone.utc) + timedelta(minutes=10))
        self.assertIsNone(ctx.verdict(rec).blocker)
        rows = [r for r in self.jload("exposure_ledger.json") if r.get("context") == "reveal_spaced_review"]
        self.assertTrue(rows and all(r.get("reveal_kind") == "immediate" for r in rows), rows)

    # ------------------------------------------------------------------------------------ a pre-revision answer
    def test_a_pre_revision_answer_renders_and_stays_scheduled(self):
        import dataclasses
        row = next(r for r in json.loads(evidence.REVISIONS_PATH.read_text())["revisions"]
                   if r["question_id"] == "Q3283")
        doc = json.loads((ROOT / row["batch"]).read_text())
        before = next(e["before"] for e in doc["revisions"] if e.get("question_id") == "Q3283" and "before" in e)
        q = BY_ID["Q3283"]
        old = dataclasses.replace(q, prompt=before["prompt"], options=before["options"],
                                  correct_answer=before["correct_answer"])
        t = evidence.utc_time(row["revised_at"]) - timedelta(days=1)
        wrong = old.correct_answer % 4 + 1
        recs = [history.create_attempt_record(old, ans, ans == old.correct_answer, "sure", timestamp=t.isoformat())
                for ans in (old.correct_answer, wrong)]
        for n, r in enumerate(recs):
            r["attempt_id"] = f"pre{n}"
            r["timestamp"] = (t + timedelta(minutes=n)).isoformat()
        (self.dir / "study_history.json").write_text(json.dumps(recs))
        ctx = ws.evidence_context(ws.read_history())
        self.assertEqual([ctx.verdict(r, use="status").blocker for r in recs], ["superseded_version"] * 2)
        self.assertEqual(ctx.rejected, [])
        self.assertIn(q.question_id, learning.due_question_ids(engine.QUESTIONS, ws.read_history()))
        for page in ("Dashboard", "Spaced Review", "Readiness Tracker"):
            with self.subTest(page):
                self.app(page)


if __name__ == "__main__":
    unittest.main()
