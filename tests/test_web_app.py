"""Streamlit UI tests (AppTest). They need Streamlit, installed only in .venv-web:

    .venv-web/bin/python -m unittest tests.test_web_app -v

Each test points the app at a temporary history file; private progress is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import main as engine, web_service as ws

NO_QUESTIONS = 28 - len({q.objective_id for q in engine.QUESTIONS})  # derived, so new content does not break the UI tests

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
BY_ID = {q.question_id: q for q in engine.QUESTIONS}


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class WebAppTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.AppTest = AppTest
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "study_history.json"
        patcher = patch.object(ws, "HISTORY_PATH", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        # round 5: every answer reveal now records a ledger row next to the mock/PBQ files, so point those at the
        # same temporary directory too (isolation only: nothing may be written under the working directory)
        for name, fname in (("PBQ_HISTORY_PATH", "pbq_history.json"), ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                            ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
            other = patch.object(ws, name, Path(self.tmp.name) / fname)
            other.start()
            self.addCleanup(other.stop)
        self.addCleanup(self.tmp.cleanup)

    def app(self, page="Dashboard"):
        at = self.AppTest.from_file(APP, default_timeout=60).run()
        self.assertFalse(at.exception, at.exception)
        if at.sidebar.radio(key="page").value != page:  # the Study Release opens on Study (owner 2026-11-12)
            at.sidebar.radio(key="page").set_value(page).run()
            self.assertFalse(at.exception, at.exception)
        return at

    def stored(self):
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def write(self, records):
        self.path.write_text(json.dumps(records), encoding="utf-8")

    @staticmethod
    def text(at):
        parts = [e.value for kind in ("markdown", "caption", "info", "warning", "success", "error", "header", "subheader")
                 for e in getattr(at, kind)]
        return "\n".join(str(p) for p in parts)

    def answer(self, at, choice, confidence):
        answer = next(r for r in at.radio if (r.key or "").startswith("answer-"))
        conf = next(r for r in at.radio if (r.key or "").startswith("confidence-"))
        if choice is not None:
            answer.set_value(choice)
        if confidence is not None:
            conf.set_value(confidence)
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)

    def start(self, at, mode, objective="All", limit=10):
        at.selectbox(key=f"{mode}-objective").set_value(objective)
        at.number_input(key=f"{mode}-limit").set_value(limit)
        at.button(key=f"{mode}-start").click().run()
        self.assertFalse(at.exception, at.exception)

    def test_every_page_renders_with_no_history(self):
        for page in ("Dashboard", "Study", "Adaptive Quiz", "Spaced Review", "Progress Analytics"):
            with self.subTest(page=page):
                self.app(page)
        self.assertFalse(self.path.exists(), "viewing pages must not create or write history")

    def test_dashboard_separates_evidence_from_coverage(self):
        text = self.text(self.app())
        self.assertIn("Demonstrated evidence", text)
        self.assertIn("Content coverage", text)
        if NO_QUESTIONS:
            self.assertIn(f"{NO_QUESTIONS} of 28 objectives have no questions yet", text)
        else:
            self.assertNotIn("have no questions yet", text)  # all 28 objectives now have questions
        self.assertIn("not an exam-readiness estimate", text)

    def test_quiz_requires_confidence_before_reveal_and_saves_once(self):
        at = self.app("Adaptive Quiz")
        self.start(at, "quiz", "1.1", 2)
        first = BY_ID["Q0034"]
        self.answer(at, first.correct_answer, None)
        self.assertIn("Nothing has been revealed or saved", self.text(at))
        self.assertNotIn("Every option", self.text(at))
        self.assertEqual(self.stored(), [])

        self.answer(at, first.correct_answer, "sure")
        saved = self.stored()
        self.assertEqual([(r["question_id"], r["correct"], r["confidence"]) for r in saved], [("Q0034", True, "sure")])
        text = self.text(at)
        self.assertIn("Correct!", text)
        self.assertIn("Every option", text)
        for option in first.options:
            self.assertIn(option, text)

        at.run()  # a rerun of the feedback screen (e.g. any widget interaction) must not re-save
        at.run()
        self.assertEqual(len(self.stored()), 1)

        at.button(key="quiz-next").click().run()
        second = BY_ID["Q0035"]
        self.answer(at, (second.correct_answer % 4) + 1, "guess")
        saved = self.stored()
        self.assertEqual([r["question_id"] for r in saved], ["Q0034", "Q0035"])
        self.assertNotEqual(saved[0]["attempt_id"], saved[1]["attempt_id"])
        self.assertTrue(any(e.label.startswith("Review before moving on") for e in at.expander))
        self.assertIn("**Definition:**", self.text(at))
        at.button(key="quiz-next").click().run()
        self.assertIn("Session complete: 1/2 correct", self.text(at))

    def test_browser_refresh_starts_a_new_session_without_duplicates(self):
        at = self.app("Adaptive Quiz")
        self.start(at, "quiz", "1.1", 1)
        self.answer(at, 1, "sure")
        self.assertEqual(len(self.stored()), 1)
        refreshed = self.app("Adaptive Quiz")  # a refresh is a brand-new Streamlit session
        self.assertEqual(len(self.stored()), 1)
        self.assertTrue(any(b.key == "quiz-start" for b in refreshed.button), "refresh returns to the start screen")
        dashboard = self.app()
        self.assertEqual(dashboard.metric[0].value, "1")

    def test_spaced_review_asks_only_due_questions(self):
        at = self.app("Spaced Review")
        self.start(at, "review")
        self.assertIn("No reviews are due", self.text(at))
        now = datetime.now(timezone.utc)
        rows = []
        for qid, correct, confidence, ago in (("Q0034", True, "sure", 1), ("Q0036", False, "sure", 1)):
            q = BY_ID[qid]
            # round 13 (owner Q5): every writer stores the answer; an outcome without it is rejected and never
            # scheduled, so the fixture carries the answer that gives this outcome
            rows.append({"question_id": qid, "concept_id": q.concept_id, "objective_id": q.objective_id,
                         "correct": correct, "confidence": confidence,
                         "answer": q.correct_answer if correct else q.correct_answer % len(q.options) + 1,
                         "timestamp": (now - timedelta(hours=ago)).isoformat()})
        self.write(rows)
        at = self.app("Spaced Review")
        self.start(at, "review")
        self.assertIn("Q0036", self.text(at))
        self.assertIn("Question 1 of 1", at.get("progress")[0].proto.text)
        self.answer(at, BY_ID["Q0036"].correct_answer, "sure")
        self.assertEqual([r["question_id"] for r in self.stored()], ["Q0034", "Q0036", "Q0036"])
        self.assertEqual(self.stored()[:2], rows)

    def test_corrupt_history_is_reported_and_left_untouched(self):
        self.path.write_text("{broken", encoding="utf-8")
        for page in ("Dashboard", "Progress Analytics"):
            at = self.app(page)
            self.assertIn("Could not read study history", self.text(at))
        at = self.app("Adaptive Quiz")
        self.start(at, "quiz", "1.1", 1)
        self.assertIn("Could not read study history", self.text(at))
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")

    def test_study_lesson_and_unsaved_knowledge_checks(self):
        at = self.app("Study")
        text = self.text(at)
        self.assertIn("Learning outcomes", text)
        self.assertIn("not saved", text)
        check = BY_ID["Q0132"]
        form_key = f"kc-{check.question_id}"
        at.radio(key=f"answer-{form_key}").set_value(check.correct_answer)
        at.radio(key=f"confidence-{form_key}").set_value("sure")
        next(b for b in at.button if b.label == "Submit answer" and form_key in str(b.proto.form_id)).click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertIn("Correct!", self.text(at))
        self.assertFalse(self.path.exists(), "knowledge checks are never written to quiz history")

    def test_study_exercises_are_prompt_only(self):
        """FL-14 (owner decision 2026-11-14): the Exercises tab lists prompts read-only; no answers, explanations,
        verdicts, answer inputs or check buttons are shown, and nothing is written."""
        from security_plus_engine import curriculum
        at_objective = "1.1"
        module = curriculum.load_module(at_objective)
        at = self.app("Study")
        text = self.text(at)
        self.assertIn("Answers, explanations and feedback are **not shown**", text)
        self.assertIn(f"--exercise {at_objective}", text)
        labels = [e.label for e in at.expander]
        for exercise in module["exercises"]:
            self.assertIn(f"Exercise: {exercise['title']} ({len(exercise['items'])} prompts)", labels)
            for item in exercise["items"]:
                self.assertIn(item["prompt"], text)
                self.assertNotIn(item["explanation"], text, "an exercise explanation must not be shown")
        for verdict in ("Fully correct items", "Not the best fit", "Accepted:", "Why:"):
            self.assertNotIn(verdict, text)
        self.assertFalse([r for r in at.radio if (r.key or "").startswith("ex-")], "no answer inputs")
        self.assertFalse([b for b in at.button if b.label == "Check answers"], "no grading button")
        self.assertFalse(self.path.exists())

    def test_study_note_points_to_reliable_pages(self):
        """FL-14 (L-3): the knowledge-check note names reliable Study Release pages, not experimental ones."""
        text = self.text(self.app("Study"))
        self.assertIn("Saved, scored practice for this objective is in Sequential Learning and Objective Test", text)
        self.assertNotIn("Saved, scored practice is in Adaptive Quiz and Spaced Review", text)

    def test_objective_1_3_lesson_and_checks_render(self):
        at = self.app("Study")
        at.selectbox(key="study-objective").set_value("1.3").run()
        self.assertFalse(at.exception, at.exception)
        labels = [e.label for e in at.expander]
        self.assertIn("1. Approval process (1.3-C01)", labels)
        self.assertIn("18. Version control (1.3-C18)", labels)
        self.assertIn("Documentation and version control (3 checks)", labels)
        self.assertIn("The change lifecycle", self.text(at))
        self.assertFalse(self.path.exists())

    def test_objective_without_lesson_is_not_fabricated(self):
        # All 28 objectives are now authored, so selecting one serves its real lesson, not a fabricated placeholder.
        at = self.app("Study")
        at.selectbox(key="study-objective").set_value("3.1").run()
        text = self.text(at)
        self.assertNotIn("No lesson has been written for this objective yet", text)
        self.assertIn("architecture models", text)  # the genuine Objective 3.1 lesson content

    def test_analytics_lists_untested_areas_and_coverage(self):
        q = BY_ID["Q0034"]
        # round 14 (owner OQ-2 / Q5): the record carries the answer every writer stores (a stored miss without its
        # answer is rejected and no longer counted as practice)
        self.write([{"question_id": "Q0034", "concept_id": q.concept_id, "objective_id": "1.1", "correct": False,
                     "answer": q.correct_answer % len(q.options) + 1,
                     "confidence": "sure", "timestamp": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}])
        at = self.app("Progress Analytics")
        text = self.text(at)
        self.assertIn(f"No questions authored yet ({NO_QUESTIONS})", text)  # 0 now: "...yet (0): none"
        self.assertIn("Content coverage of official SY0-701 items", text)
        self.assertIn("Sure 0/1", text)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class ExhibitRenderingTests(unittest.TestCase):
    def test_every_documented_exhibit_type_is_rendered(self):
        """PBQ-c3 drafter finding: the web UI silently skipped `text` exhibits (table / log / text are documented)."""
        import sys
        sys.path.insert(0, str(Path(APP).parent.parent))
        spec = importlib.util.spec_from_file_location("web_app_under_test", APP)
        calls = []

        class FakeSt:
            def __getattr__(self, name):
                return lambda *a, **k: calls.append((name, a))
        with patch.dict(sys.modules, {"streamlit": FakeSt()}):
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
            except Exception:  # the page script may run UI code at import; only _exhibits matters here
                pass
            calls.clear()
            module._exhibits({"scenario": "s", "exhibits": [
                {"title": "T", "type": "table", "columns": ["a"], "rows": [["1"]]},
                {"title": "L", "type": "log", "lines": [{"id": "L1", "text": "x"}]},
                {"title": "P", "type": "text", "text": "policy body"}]})
        self.assertIn(("text", ("policy body",)), calls)
        self.assertTrue(any(n == "table" for n, _ in calls) and any(n == "code" for n, _ in calls))
