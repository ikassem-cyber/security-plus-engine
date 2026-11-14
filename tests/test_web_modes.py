"""Streamlit UI tests (AppTest) for the seven learning/testing modes. Needs .venv-web:

    .venv-web/bin/python -m unittest tests.test_web_modes -v

Every path is a temporary file; learner data is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import main as engine, web_service as ws

HAVE_STREAMLIT = importlib.util.find_spec("streamlit") is not None
APP = str(Path(ws.__file__).with_name("web_app.py"))
BY_ID = {q.question_id: q for q in engine.QUESTIONS}
NEW_PAGES = ("Sequential Learning", "Objective Test", "Domain Test", "Mixed Practice", "Custom Quiz")


@unittest.skipUnless(HAVE_STREAMLIT, "Streamlit is not installed in this environment; run with .venv-web/bin/python")
class ModePageTests(unittest.TestCase):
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
        at = self.AppTest.from_file(APP, default_timeout=120).run()
        self.assertFalse(at.exception, at.exception)
        at.sidebar.radio(key="page").set_value(page).run()
        self.assertFalse(at.exception, at.exception)
        return at

    @staticmethod
    def text(at):
        kinds = ("markdown", "caption", "info", "warning", "success", "error", "header", "subheader")
        return "\n".join(str(e.value) for k in kinds for e in getattr(at, k))

    def history(self):
        p = self.dir / "study_history.json"
        return json.loads(p.read_text()) if p.exists() else []

    def sessions(self):
        p = self.dir / "test_sessions.json"
        return json.loads(p.read_text())["sessions"] if p.exists() else {}

    def answer(self, at, choice, confidence="sure"):
        next(r for r in at.radio if (r.key or "").startswith("answer-")).set_value(choice)
        if confidence:
            next(r for r in at.radio if (r.key or "").startswith("confidence-")).set_value(confidence)
        next(b for b in at.button if b.label == "Submit answer").click().run()
        self.assertFalse(at.exception, at.exception)

    def current_question(self, mode):
        state = self.sessions()[mode]
        index = min(int(i) for i in range(len(state["items"])) if str(i) not in state["responses"])
        return BY_ID[state["items"][index]["id"]]

    # ------------------------------------------------------------------------------------------------------------

    def test_pages_listed_and_render_without_writing(self):
        from security_plus_engine import web_app  # noqa: F401
        for page in NEW_PAGES:
            self.assertIn(page, web_app.PAGES)
        self.assertIn("Adaptive Session", web_app.PAGES)
        self.assertIn("Mock Exam", web_app.PAGES)
        for page in NEW_PAGES:
            with self.subTest(page=page):
                self.app(page)
        self.assertEqual([p.name for p in self.dir.iterdir() if not p.name.startswith(".")], [])

    def test_objective_test_immediate_feedback_saves_once_and_resumes(self):
        at = self.app("Objective Test")
        at.selectbox(key="objective_test-objective").set_value("2.3")
        at.number_input(key="objective_test-count").set_value(2)
        at.button(key="objective_test-build").click().run()
        q = self.current_question("objective_test")
        self.assertEqual(q.objective_id, "2.3")
        self.answer(at, q.correct_answer, confidence=None)  # no confidence: nothing revealed or saved
        self.assertIn("Nothing has been revealed or saved", self.text(at))
        self.assertEqual(self.history(), [])
        self.answer(at, q.correct_answer % 4 + 1)
        text = self.text(at)
        self.assertIn("Not quite. The best answer is", text)
        self.assertEqual(text.count("[Wrong]**"), 3)
        self.assertEqual(text.count("[Correct]**"), 1)
        self.assertIn(q.option_explanations[0][:40], text)
        self.assertEqual(len(self.history()), 1)
        at.run()  # a rerun (double submit, refresh of the same session) never records twice
        self.assertEqual(len(self.history()), 1)
        at.button(key="objective_test-next").click().run()
        # restart: a new app session resumes on the second item
        at2 = self.app("Objective Test")
        self.assertIn("Item 2 of 2", self.text(at2))
        q2 = self.current_question("objective_test")
        self.answer(at2, q2.correct_answer)
        at2.button(key="objective_test-next").click().run()
        self.assertFalse(at2.exception, at2.exception)
        text = self.text(at2)
        self.assertIn("Result: 50% correct (1/2", text)
        self.assertIn("Weak concepts:", text)
        self.assertIn(q.concept_id, text)
        self.assertEqual(self.sessions()["objective_test"]["status"], "completed")
        self.assertEqual(len(self.history()), 2)

    def test_end_of_session_feedback_hides_answers_until_the_end(self):
        at = self.app("Custom Quiz")
        at.multiselect(key="custom_quiz-objectives").set_value(["4.3"])
        at.number_input(key="custom_quiz-count").set_value(2)
        at.radio(key="custom_quiz-feedback").set_value("end")
        at.button(key="custom_quiz-build").click().run()
        first = self.current_question("custom_quiz")
        self.answer(at, first.correct_answer)
        text = self.text(at)
        self.assertNotIn("[Correct]**", text)
        self.assertNotIn(first.explanation[:40], text)
        second = self.current_question("custom_quiz")
        self.answer(at, second.correct_answer % 4 + 1)
        text = self.text(at)
        self.assertIn("Result: 50% correct", text)
        self.assertIn(first.explanation[:40], text)
        self.assertIn(second.explanation[:40], text)
        self.assertEqual(text.count("(your answer)"), 2)

    def test_custom_quiz_empty_scope_and_shortfall(self):
        at = self.app("Custom Quiz")
        at.button(key="custom_quiz-build").click().run()
        self.assertIn("scope is empty", self.text(at))
        at.multiselect(key="custom_quiz-objectives").set_value(["1.1"])
        at.number_input(key="custom_quiz-count").set_value(200)
        at.button(key="custom_quiz-build").click().run()
        self.assertIn("Not enough eligible questions: 200 requested", self.text(at))
        self.assertEqual(self.sessions(), {}, "nothing starts until the shorter session is accepted")
        accept = at.button(key="custom_quiz-accept")
        self.assertRegex(accept.label, r"Start the shorter session \(\d+ questions\)")
        accept.click().run()
        state = self.sessions()["custom_quiz"]
        self.assertTrue(state["accepted_shortfall"])
        self.assertLess(len(state["items"]), 200)

    def test_domain_test_breakdowns(self):
        at = self.app("Domain Test")
        at.selectbox(key="domain_test-domain").set_value("3.0")
        at.number_input(key="domain_test-count").set_value(4)
        at.radio(key="domain_test-feedback").set_value("end")
        at.button(key="domain_test-build").click().run()
        state = self.sessions()["domain_test"]
        self.assertEqual({it["domain"] for it in state["items"]}, {"3.0"})
        self.assertEqual(len({it["objective_id"] for it in state["items"]}), 4)
        at.button(key="domain_test-finish").click().run()
        text = self.text(at)
        self.assertIn("By domain", text)
        self.assertIn("By objective", text)
        self.assertEqual(self.sessions()["domain_test"]["status"], "completed")
        self.assertEqual(self.history(), [], "finishing early records nothing")

    def test_mixed_practice_exam_weighted(self):
        at = self.app("Mixed Practice")
        at.radio(key="mixed_practice-sampling").set_value("exam_weighted")
        at.number_input(key="mixed_practice-count").set_value(50)
        at.button(key="mixed_practice-build").click().run()
        items = self.sessions()["mixed_practice"]["items"]
        from collections import Counter
        self.assertEqual(Counter(it["domain"] for it in items), {"1.0": 6, "2.0": 11, "3.0": 9, "4.0": 14, "5.0": 10})
        at.button(key="mixed_practice-abandon").click().run()
        self.assertEqual(self.sessions()["mixed_practice"]["status"], "abandoned")

    def test_sequential_lesson_wrong_answer_remediation_and_resume(self):
        at = self.app("Sequential Learning")
        self.assertIn("Learning outcomes", self.text(at))  # the lesson comes first
        at.button(key="seq-lesson-done").click().run()
        state = json.loads((self.dir / "sequential_progress.json").read_text())["objectives"]["1.1"]
        q = BY_ID[state["current"]["question_id"]]
        self.answer(at, q.correct_answer % 4 + 1)
        text = self.text(at)
        self.assertEqual(text.count("[Wrong]**"), 3)
        self.assertIn("easier item on the same concept", text)
        at.button(key="seq-continue").click().run()
        self.assertFalse(at.exception, at.exception)
        state = json.loads((self.dir / "sequential_progress.json").read_text())["objectives"]["1.1"]
        from security_plus_engine import evidence, test_sessions as ts
        easier = [r for r in ts.items_of_objective("1.1") if r.concept_id == q.concept_id and r.question_id != q.question_id
                  and evidence.cognitive_level(r)[0] in ("foundational", evidence.cognitive_level(q)[0])]
        if easier:  # an easier (or, at foundational, another) item of the same concept comes next
            self.assertIn("Remediation", self.text(at))
            self.assertEqual(state["current"]["role"], "remediation")
            self.assertEqual(state["current"]["concept_id"], q.concept_id)
        else:  # nothing easier exists: said so honestly, and the level continues
            self.assertIn("No easier remediation item is available", self.text(at))
            self.assertEqual(state["current"]["role"], "progression")
        at2 = self.app("Sequential Learning")  # restart: same item, same attempt id
        self.assertEqual(json.loads((self.dir / "sequential_progress.json").read_text())["objectives"]["1.1"]["current"],
                         state["current"])
        self.assertIn(state["current"]["question_id"], self.text(at2))
        self.assertEqual(len(self.history()), 1)

    def test_repair1_sequential_page_never_reshows_a_retired_saved_item(self):
        import dataclasses
        at = self.app("Sequential Learning")
        at.button(key="seq-lesson-done").click().run()
        cur = json.loads((self.dir / "sequential_progress.json").read_text())["objectives"]["1.1"]["current"]
        retired = [dataclasses.replace(q, retired=True) if q.question_id == cur["question_id"] else q
                   for q in engine.QUESTIONS]
        with patch.object(engine, "QUESTIONS", retired):
            at2 = self.app("Sequential Learning")
            text = self.text(at2)
        self.assertIn("is no longer an eligible reviewed item", text)
        self.assertNotIn(cur["question_id"] + " · Objective", text, "the retired item is not shown again")
        ledger = json.loads((self.dir / "exposure_ledger.json").read_text())
        self.assertEqual([r["item_id"] for r in ledger], [cur["question_id"]])

    def test_repair1_finish_now_ledgers_revealed_unanswered_items(self):
        at = self.app("Objective Test")
        at.number_input(key="objective_test-count").set_value(2)
        at.button(key="objective_test-build").click().run()
        items = [it["id"] for it in self.sessions()["objective_test"]["items"]]
        self.assertIn("0", self.sessions()["objective_test"]["shown"], "the displayed item is marked shown")
        self.assertFalse((self.dir / "exposure_ledger.json").exists(), "no row while the item is open")
        at.button(key="objective_test-finish").click().run()
        self.assertEqual(self.text(at).count("— **not answered**"), 2, "the review reveals both keys")
        ledger = json.loads((self.dir / "exposure_ledger.json").read_text())
        # repair round 4 (intended change): finishing and then viewing the results are two reveals, both recorded
        self.assertEqual(sorted({r["item_id"] for r in ledger}), sorted(items))
        self.assertEqual({r["context"] for r in ledger}, {"objective_test_review", "reveal_objective_test_review"})

    def test_repair2_results_withheld_while_exposure_is_pending(self):
        from security_plus_engine import evidence
        at = self.app("Objective Test")
        at.number_input(key="objective_test-count").set_value(1)
        at.button(key="objective_test-build").click().run()
        q = self.current_question("objective_test")
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("ledger offline")):
            at.button(key="objective_test-finish").click().run()
            self.assertFalse(at.exception, at.exception)
            self.assertIn("exposure record is still pending", self.text(at))
            at.run()
            self.assertFalse(at.exception, at.exception)
        text = self.text(at)
        self.assertIn("Results are withheld", text)
        self.assertNotIn(q.explanation[:40], text, "no key or explanation before the exposure is recorded")
        at2 = self.app("Objective Test")  # the ledger works again: the retry writes it, then results show
        self.assertIn(q.explanation[:40], self.text(at2))
        ledger = json.loads((self.dir / "exposure_ledger.json").read_text())
        # repair round 4 (intended change): the pending finish row plus the reveal recorded when the results show
        self.assertEqual({r["item_id"] for r in ledger}, {q.question_id})
        self.assertEqual({r["context"] for r in ledger}, {"objective_test_review", "reveal_objective_test_review"})

    def test_repair3_results_page_keeps_saved_scores_when_an_item_is_removed(self):
        at = self.app("Objective Test")
        at.number_input(key="objective_test-count").set_value(2)
        at.radio(key="objective_test-feedback").set_value("end")
        at.button(key="objective_test-build").click().run()
        first = self.current_question("objective_test")
        self.answer(at, first.correct_answer % 4 + 1)  # a sure-but-wrong answer
        second = self.current_question("objective_test")
        self.answer(at, second.correct_answer)
        self.assertIn("Result: 50% correct (1/2", self.text(at))
        remaining = [q for q in engine.QUESTIONS if q.question_id != first.question_id]
        with patch.object(engine, "QUESTIONS", remaining):
            at2 = self.app("Objective Test")
            text = self.text(at2)
        self.assertIn("Result: 50% correct (1/2", text, "saved scores do not change when the bank changes")
        self.assertIn("no longer in the question bank", text)
        self.assertIn(first.concept_id, text.split("Weak concepts:")[1].splitlines()[0])
        # overnight 2026-11-12: the 40-character explanation prefix gave a false failure when another drawn item's
        # option reason began with the same sentence (Q5005 vs Q0042 "Corrective controls act after an event t...").
        # The removed item's FULL explanation and its prompt are unique to it, so both are checked (stricter).
        self.assertNotIn(first.explanation, text, "the removed item's content is not shown")
        self.assertNotIn(first.prompt, text, "the removed item's prompt is not shown")

    def test_sequential_skip_ahead(self):
        at = self.app("Sequential Learning")
        at.selectbox(key="seq-objective").set_value("3.4").run()
        at.button(key="seq-goto").click().run()
        self.assertIn("3.4", next(s.value for s in at.subheader))

    def test_adaptive_mastery_and_full_mock_labels(self):
        at = self.app("Adaptive Session")
        self.assertIn("Adaptive Mastery", self.text(at))
        at = self.app("Mock Exam")
        text = self.text(at)
        self.assertIn("Full Mock Exam", text)
        self.assertIn("NOT reproduced", text)
        self.assertEqual(at.selectbox(key="mock-size").value, 90)
        from security_plus_engine import mock_exam
        facts = mock_exam.load_profile()["published_facts"]
        self.assertEqual((facts["max_questions"], facts["duration_minutes"]), (90, 90))

    def test_adaptive_hold_message_is_honest(self):
        from security_plus_engine import adaptive_session
        hold = adaptive_session.Step("none", None, None, None, None,
                                     {"reason": "spacing_hold", "held_items": 2, "release_at": "2026-11-09T20:00:00+00:00"},
                                     None, "all remaining items are held for spacing until 2026-11-09T20:00")
        with patch.object(adaptive_session, "start", return_value=hold):
            at = self.app("Adaptive Session")
            at.button(key="adaptive-start").click().run()
        text = self.text(at)
        self.assertIn("Held for spacing: 2 item(s) wait until 2026-11-09 20:00 UTC", text)
        self.assertIn("not a sign of weakness", text)

    def test_mock_result_has_full_answer_review(self):
        at = self.app("Mock Exam")
        at.selectbox(key="mock-size").set_value(10)
        at.button(key="mock-start").click().run()
        items = json.loads((self.dir / "mock_exam_in_progress.json").read_text())["form"]["items"]
        jump = next(w for w in at.selectbox if (w.key or "").endswith("-jump-to"))
        self.assertEqual(len(jump.options), 10)
        self.assertNotIn("[Correct]**", self.text(at), "no answer reveal during the exam")
        next(c for c in at.checkbox if (c.key or "").endswith("-confirm")).check()
        next(b for b in at.button if (b.key or "").endswith("-submit")).click().run()
        at.run()
        self.assertFalse(at.exception, at.exception)
        text = self.text(at)
        self.assertIn("Weak concepts in this mock", text)
        mcqs = [it for it in items if it["kind"] == "mcq"]
        self.assertEqual(text.count("[Correct]**"), len(mcqs), "every MCQ shows its key with every option")
        self.assertEqual(self.history(), [], "mock answers never become study-history evidence")


if __name__ == "__main__":
    unittest.main()
