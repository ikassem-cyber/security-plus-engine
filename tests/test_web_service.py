"""Web service layer: persistence safety, idempotent recording and reuse of engine logic.

Standard library only (runs without Streamlit). Every history file is temporary.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import dataclasses
import json
import multiprocessing
import sys
import tempfile
import unittest
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from datetime import datetime, timedelta, timezone
from pathlib import Path

from security_plus_engine import learning, main as engine, web_service as ws

BY_ID = {q.question_id: q for q in engine.QUESTIONS}


def _worker(path, prefix, count):
    for n in range(count):
        ws.record_attempt(BY_ID["Q0034"], 1, "sure", f"{prefix}-{n}", path=path)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "data/user/study_history.json"

    def tearDown(self):
        self.tmp.cleanup()

    def stored(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_records_engine_compatible_attempt_with_id(self):
        record, created = ws.record_attempt(BY_ID["Q0034"], 2, "unsure", "a1", path=self.path)
        self.assertTrue(created)
        self.assertEqual(self.stored(), [record])
        self.assertEqual((record["attempt_id"], record["interface"], record["confidence"]), ("a1", "web", "unsure"))
        self.assertEqual(record["correct"], engine.check_answer(BY_ID["Q0034"], 2))
        state = learning.learning_state(self.stored(), {"1.1-C01"}, context=_ctx(self.stored()))
        self.assertIn("Q0034", state["1.1-C01"]["questions"])

    def test_same_attempt_id_is_never_recorded_twice(self):
        first, created = ws.record_attempt(BY_ID["Q0034"], 1, "sure", "same", path=self.path)
        again, created_again = ws.record_attempt(BY_ID["Q0034"], 3, "guess", "same", path=self.path)
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(again, first, "the stored answer wins over a resubmission")
        self.assertEqual(len(self.stored()), 1)

    def test_existing_and_concurrently_added_records_are_preserved(self):
        existing = [{"question_id": "Q0001", "concept_id": "4.1-C01", "correct": True, "custom": [1, 2]}]
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps(existing), encoding="utf-8")
        ws.record_attempt(BY_ID["Q0034"], 1, "sure", "a1", path=self.path)
        outside = self.stored() + [{"question_id": "Q0035", "concept_id": "1.1-C01", "correct": False, "from": "cli"}]
        self.path.write_text(json.dumps(outside), encoding="utf-8")  # another session saved in between
        ws.record_attempt(BY_ID["Q0036"], 1, "sure", "a2", path=self.path)
        saved = self.stored()
        self.assertEqual(saved[:3], outside)
        self.assertEqual(saved[3]["attempt_id"], "a2")

    def test_parallel_writers_lose_nothing(self):
        ctx = multiprocessing.get_context("fork")
        procs = [ctx.Process(target=_worker, args=(self.path, f"p{n}", 8)) for n in range(4)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(30)
            self.assertEqual(p.exitcode, 0)
        ids = [r["attempt_id"] for r in self.stored()]
        self.assertEqual(len(ids), 32)
        self.assertEqual(len(set(ids)), 32)

    def test_unreadable_history_is_never_overwritten(self):
        self.path.parent.mkdir(parents=True)
        for content in ("{not json", '{"a": 1}'):
            with self.subTest(content=content):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ws.HistoryError):
                    ws.record_attempt(BY_ID["Q0034"], 1, "sure", "x", path=self.path)
                with self.assertRaises(ws.HistoryError):
                    ws.read_history(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), content)
        leftovers = [p.name for p in self.path.parent.iterdir() if p.name.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_invalid_submissions_write_nothing(self):
        check = next(q for q in engine.QUESTIONS if q.purpose == "knowledge_check")
        bad = [(check, 1, "sure", "k"), (BY_ID["Q0034"], 1, None, "c"), (BY_ID["Q0034"], 1, "certain", "c"),
               (BY_ID["Q0034"], 0, "sure", "z"), (BY_ID["Q0034"], 5, "sure", "z"), (BY_ID["Q0034"], 1, "sure", "")]
        for args in bad:
            with self.subTest(args=args[1:]), self.assertRaises(ValueError):
                ws.record_attempt(*args, path=self.path)
        self.assertFalse(self.path.exists())

    def test_missing_history_reads_as_empty_without_creating_it(self):
        self.assertEqual(ws.read_history(self.path), [])
        self.assertFalse(self.path.exists())

    def test_semantic_revision_stamped_like_the_cli(self):
        question = next((q for q in engine.QUESTIONS if q.concept_id == "1.2-C15" and q.purpose == "assessment"), None)
        if question is None:
            self.skipTest("no assessment question targets 1.2-C15")
        record, _ = ws.record_attempt(question, 1, "sure", "c15", path=self.path)
        self.assertEqual(record["concept_revision"], 2)


def attempt(qid, correct, confidence="sure", ago=timedelta(hours=1)):
    q = BY_ID[qid]
    # round 13 (owner Q5): the stored answer is the canonical fact (a stored outcome without it is rejected)
    return {"question_id": qid, "concept_id": q.concept_id, "objective_id": q.objective_id, "correct": correct,
            "answer": q.correct_answer if correct else q.correct_answer % len(q.options) + 1,
            "confidence": confidence, "timestamp": (datetime.now(timezone.utc) - ago).isoformat()}


class EngineReuseTests(unittest.TestCase):
    def test_adaptive_queue_is_the_engine_order(self):
        history = [attempt("Q0034", False), attempt("Q0054", True)]
        # servable pool = assessments minus retired items (O-3); retired items must never be queued
        pool = [q for q in engine.QUESTIONS if q.purpose != "knowledge_check" and not q.retired]
        from security_plus_engine import mastery
        # Codex CX-2 (intended): the engine order with the mastery spacing hold applied (one unseen item per concept
        # and dimension per queue), the same filter every selection path uses
        ordered = engine.get_adaptive_question_order(pool, history)
        expected = [q.question_id for q in mastery.filter_spacing_holds(ordered, engine.QUESTIONS, history)[0]]
        self.assertLess(len(expected), len(ordered))
        self.assertFalse({q.question_id for q in engine.QUESTIONS if q.retired} & set(ws.adaptive_queue(history)))
        self.assertEqual(ws.adaptive_queue(history), expected)
        self.assertEqual(ws.adaptive_queue(history, "1.1", 3), [i for i in expected if BY_ID[i].objective_id == "1.1"][:3])
        self.assertTrue(all(BY_ID[i].purpose == "assessment" for i in expected))

    def test_review_queue_only_due_items_weakest_first(self):
        history = [attempt("Q0035", True, "guess", timedelta(hours=2)),  # due
                   attempt("Q0034", True, "sure"),                       # not due
                   attempt("Q0036", False)]                              # due, weakest concept
        self.assertEqual(ws.review_queue(history), ["Q0036", "Q0035"])
        self.assertEqual(ws.review_queue(history, limit=1), ["Q0036"])
        self.assertEqual(ws.review_queue(history, "1.2"), [])
        self.assertEqual(ws.review_queue([]), [])
        self.assertIsNotNone(ws.next_review([attempt("Q0034", True)]))

    def test_feedback_has_every_option_and_lesson_remediation(self):
        q = BY_ID["Q0034"]
        wrong = next(n for n in range(1, 5) if n != q.correct_answer)
        result = ws.feedback(q, wrong)
        self.assertFalse(result["correct"])
        self.assertEqual(len(result["option_explanations"]), len(q.options))
        self.assertEqual(result["remediation"]["concept_id"], q.concept_id)
        self.assertIsNone(ws.feedback(q, q.correct_answer)["remediation"])
        # Every bank question now has a lesson, so use a copy relabelled to an objective without one (3.1).
        no_lesson = dataclasses.replace(BY_ID["Q0034"], objective_id="9.9", concept_id="9.9-C01")
        self.assertIsNone(ws.feedback(no_lesson, (no_lesson.correct_answer % 4) + 1)["remediation"])

    def test_knowledge_checks_come_from_the_module_sections(self):
        module = ws.load_lesson("1.1")
        checks = [q for _, qs in ws.knowledge_checks(module) for q in qs]
        self.assertEqual(len(checks), 11)
        self.assertTrue(all(q.purpose == "knowledge_check" for q in checks))

    def test_dashboard_covers_five_domains_and_28_objectives(self):
        report = ws.dashboard([attempt("Q0034", False)])
        self.assertEqual([d["domain"] for d in report["domains"]], ["1.0", "2.0", "3.0", "4.0", "5.0"])
        self.assertEqual(sum(d["objectives"] for d in report["domains"]), 28)
        self.assertEqual(sum(d["weight"] for d in report["domains"]), 100)
        self.assertEqual(sum(d["objectives_with_questions"] for d in report["domains"]), len({q.objective_id for q in engine.QUESTIONS}))
        self.assertEqual(report["domains"][0]["weak_objectives"], ["1.1"])
        self.assertTrue(report["next_steps"][0].startswith("Spaced Review"))
        self.assertIn("reread its lesson in Study", report["next_steps"][1])

    def test_coverage_summary_lists_every_objective(self):
        self.assertEqual(len(ws.coverage_summary([])), 28)

    def test_service_does_not_require_streamlit(self):
        self.assertNotIn("streamlit", sys.modules.get("security_plus_engine.web_service").__dict__)


if __name__ == "__main__":
    unittest.main()
