"""Progress report (--progress) and due-only spaced review (--review).

All histories here are synthetic; private progress is never read or written.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import unittest
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from security_plus_engine import curriculum, progress
from security_plus_engine.learning import due_question_ids, next_review_time
from security_plus_engine.main import QUESTIONS, main as cli_main

NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)
NO_RULES = {"equivalent_concept_ids": {}, "semantic_revisions": {}}

BLUEPRINT = {
    "9.1": {"domain": "9.0", "title": "Alpha", "concepts": {"9.1-C01": "One", "9.1-C02": "Two"}},
    "9.2": {"domain": "9.0", "title": "Beta", "concepts": {"9.2-C01": "Three"}},
    "9.3": {"domain": "9.0", "title": "Gamma", "concepts": {"9.3-C01": "Four"}},
}


def question(qid, cid, purpose="assessment"):
    return SimpleNamespace(question_id=qid, concept_id=cid, objective_id=cid.split("-")[0], purpose=purpose)


BANK = [question("A1", "9.1-C01"), question("A2", "9.1-C01"), question("A3", "9.1-C02"),
        question("A4", "9.1-C02"), question("B1", "9.2-C01"), question("K1", "9.2-C01", "knowledge_check")]


def attempt(qid, cid, correct, confidence="sure", ago=timedelta(days=2), **extra):
    record = {"question_id": qid, "concept_id": cid, "objective_id": cid.split("-")[0], "correct": correct,
              "confidence": confidence, "timestamp": (NOW - ago).isoformat()}
    record.update(extra)
    return record


def report(history, bank=BANK, blueprint=BLUEPRINT, rules=NO_RULES, lessons=("9.1",)):
    return progress.build_report(bank, history, blueprint, now=NOW, compatibility=rules, lesson_ids=set(lessons),
                                 context=_ctx(history, NOW, bank))


def by_id(result):
    return {o["objective_id"]: o for o in result["objectives"]}


class StatusTests(unittest.TestCase):
    def test_empty_history_separates_not_started_from_untested(self):
        objectives = by_id(report([]))
        self.assertEqual(objectives["9.1"]["status"], "not_started")
        self.assertEqual(objectives["9.2"]["status"], "not_started")
        self.assertEqual(objectives["9.3"]["status"], "no_questions")
        self.assertEqual(objectives["9.2"]["questions"], 1, "knowledge checks are not assessment questions")

    def test_latest_wrong_answer_makes_objective_weak(self):
        result = report([attempt("A1", "9.1-C01", True), attempt("A3", "9.1-C02", False, ago=timedelta(hours=1))])
        o = by_id(result)["9.1"]
        self.assertEqual(o["status"], "weak")
        self.assertEqual(o["weak_concepts"], ["9.1-C02"])
        self.assertEqual((o["correct"], o["attempts"]), (1, 2))

    def test_correct_guess_is_still_weak(self):
        o = by_id(report([attempt("B1", "9.2-C01", True, "guess")]))["9.2"]
        self.assertEqual(o["status"], "weak")

    def test_recovered_question_is_no_longer_weak(self):
        history = [attempt("A1", "9.1-C01", False, ago=timedelta(days=3)),
                   attempt("A1", "9.1-C01", True, "sure", ago=timedelta(days=1))]
        o = by_id(report(history))["9.1"]
        self.assertEqual(o["status"], "learning")
        self.assertEqual(o["weak_concepts"], [])
        self.assertEqual(o["concepts_unanswered"], 1)

    def test_supported_needs_every_questioned_concept_supported(self):
        history = [attempt("A1", "9.1-C01", True, ago=timedelta(days=3)),
                   attempt("A2", "9.1-C01", True, ago=timedelta(days=1))]
        self.assertEqual(by_id(report(history))["9.1"]["status"], "learning")
        history += [attempt("A3", "9.1-C02", True, ago=timedelta(days=3)),
                    attempt("A4", "9.1-C02", True, ago=timedelta(days=1))]
        o = by_id(report(history))["9.1"]
        self.assertEqual(o["status"], "supported")
        self.assertEqual(o["supported_concepts"], 2)

    def test_same_day_repeats_never_reach_supported(self):
        history = [attempt("A1", "9.1-C01", True, ago=timedelta(hours=3)),
                   attempt("A2", "9.1-C01", True, ago=timedelta(hours=1)),
                   attempt("A3", "9.1-C02", True, ago=timedelta(days=3)),
                   attempt("A4", "9.1-C02", True, ago=timedelta(days=1))]
        self.assertEqual(by_id(report(history))["9.1"]["status"], "learning")

    def test_misconceptions_counted_and_listed_first(self):
        history = [attempt("A1", "9.1-C01", False, "unsure"), attempt("B1", "9.2-C01", False, "sure")]
        result = report(history)
        self.assertEqual([c["concept_id"] for c in result["weak_concepts"]], ["9.2-C01", "9.1-C01"])
        self.assertTrue(result["weak_concepts"][0]["misconception"])
        self.assertEqual(by_id(result)["9.2"]["sure_wrong"], 1)
        self.assertIn("likely misconception", progress.render_report(result))

    def test_calibration_counts_by_confidence(self):
        history = [attempt("A1", "9.1-C01", True), attempt("A2", "9.1-C01", False),
                   attempt("A3", "9.1-C02", True, "guess"), attempt("A4", "9.1-C02", True, None)]
        cal = report(history)["calibration"]
        self.assertEqual(cal, {"sure": [1, 2], "unsure": [0, 0], "guess": [1, 1]})
        self.assertIn("correct when sure: 1/2 (50%)", progress.render_report(report(history)))

    def test_future_records_and_unknown_concepts_ignored(self):
        history = [attempt("A1", "9.1-C01", False, ago=-timedelta(hours=1)), attempt("Z1", "8.8-C01", False)]
        self.assertEqual(by_id(report(history))["9.1"]["status"], "not_started")

    def test_history_is_not_mutated(self):
        history = [attempt("A1", "9.1-C01", False), attempt("B1", "9.2-C01", True, "guess")]
        before = deepcopy(history)
        progress.render_report(report(history))
        self.assertEqual(history, before)

    def test_report_time_must_be_timezone_aware(self):
        with self.assertRaises(ValueError):
            progress.build_report(BANK, [], BLUEPRINT, now=datetime(2026, 6, 1), context=_ctx([], NOW, BANK))


class CompatibilityTests(unittest.TestCase):
    def test_equivalent_ids_count_under_the_current_objective(self):
        blueprint = {"9.1": BLUEPRINT["9.1"], "9.4": {"domain": "9.0", "title": "Old", "concepts": {"9.4-C01": "X"}}}
        rules = {"equivalent_concept_ids": {"9.4-C01": "9.1-C01"}, "semantic_revisions": {}}
        o = by_id(report([attempt("A1", "9.4-C01", False)], blueprint=blueprint, rules=rules))
        self.assertEqual(o["9.1"]["status"], "weak")
        self.assertEqual(o["9.4"]["attempts"], 0)

    def test_other_semantic_revisions_never_count(self):
        rules = {"equivalent_concept_ids": {}, "semantic_revisions": {"9.2-C01": 2}}
        # round 14 (B1, CYC13-03): distinct times; rows on one item at one instant with different payloads are one
        # contradictory identity group and are all rejected
        history = [attempt("B1", "9.2-C01", False, ago=timedelta(days=3)),
                   attempt("B1", "9.2-C01", False, concept_revision=1, ago=timedelta(days=2, hours=12))]
        self.assertEqual(by_id(report(history, rules=rules))["9.2"]["status"], "not_started")
        history.append(attempt("B1", "9.2-C01", False, concept_revision=2))
        self.assertEqual(by_id(report(history, rules=rules))["9.2"]["status"], "weak")

    def test_production_https_alias_reports_under_4_5(self):
        blueprint = curriculum.load_blueprint()
        q = next(x for x in QUESTIONS if x.question_id == "Q0001")
        # round 14 (owner OQ-2 / Q5): the record carries the answer every writer stores (a stored miss without its
        # answer is rejected and no longer counted as practice)
        old = attempt("Q0001", "4.1-C01", False, answer=q.correct_answer % len(q.options) + 1)
        objectives = by_id(progress.build_report(QUESTIONS, [old], blueprint, now=NOW, context=_ctx([old], NOW)))
        self.assertEqual(objectives["4.5"]["status"], "weak")
        self.assertEqual(objectives["4.1"]["attempts"], 0)


class NextStepTests(unittest.TestCase):
    def test_due_reviews_come_first_then_weak_then_new(self):
        history = [attempt("B1", "9.2-C01", False, ago=timedelta(hours=1))]
        steps = progress.next_steps(report(history, lessons=("9.1", "9.2")))
        self.assertTrue(steps[0].endswith("--review"))
        self.assertIn("reread --lesson 9.2, then --objective 9.2 --adaptive", steps[1])
        self.assertIn("--study 9.1", steps[2])

    def test_objective_without_lesson_starts_with_a_quiz(self):
        steps = progress.next_steps(report([], lessons=()))
        self.assertIn("Start objective 9.1 (4 question(s)): --objective 9.1 --adaptive", steps)

    def test_render_lists_untested_objectives_and_limits(self):
        text = progress.render_report(report([]))
        self.assertIn("not an exam-readiness estimate", text)
        self.assertIn("Not yet practicable here (1 objectives, no assessment questions authored): 9.3", text)

    def test_production_report_covers_all_28_objectives(self):
        result = progress.build_report(QUESTIONS, [], curriculum.load_blueprint(), now=NOW, lesson_ids={"1.1", "1.2"},
                                        context=_ctx([], NOW))
        self.assertEqual(len(result["objectives"]), 28)
        questioned = {o["objective_id"] for o in result["objectives"] if o["status"] == "not_started"}
        self.assertEqual(questioned, {q.objective_id for q in QUESTIONS if q.purpose == "assessment"})
        from tests.test_curriculum import installed_count
        self.assertEqual(by_id(result)["1.1"]["questions"], 24 + installed_count("1.1"))  # 20 module + 4 hard-bank + completion batches


class DueReviewTests(unittest.TestCase):
    def test_due_ids_and_next_review_time(self):
        history = [attempt("A1", "9.1-C01", False, ago=timedelta(minutes=11)),
                   attempt("A3", "9.1-C02", True, ago=timedelta(hours=1))]
        self.assertEqual(due_question_ids(BANK, history, NOW, NO_RULES), ["A1"])
        self.assertEqual(next_review_time(BANK, history, NOW, NO_RULES), NOW - timedelta(hours=1) + timedelta(days=1))
        self.assertEqual(due_question_ids(BANK, [], NOW, NO_RULES), [])
        self.assertIsNone(next_review_time(BANK, [], NOW, NO_RULES))

    def test_due_items_counted_per_objective(self):
        history = [attempt("A1", "9.1-C01", False, ago=timedelta(minutes=11)),
                   attempt("A3", "9.1-C02", True, ago=timedelta(hours=1))]  # answered but not yet due
        self.assertEqual(by_id(report(history))["9.1"]["due"], ["A1"])


def args(**overrides):
    values = dict(adaptive=False, limit=None, objective=None, lessons=False, lesson=None, exercise=None,
                  coverage=None, progress=False, review=False)
    values.update(overrides)
    return SimpleNamespace(**values)


def real_attempt(qid, correct, confidence, ago):
    q = next(q for q in QUESTIONS if q.question_id == qid)
    # round 13 (owner Q5): every writer stores the answer; a stored outcome without it is rejected, so the fixture
    # carries the answer that gives this outcome
    return {"question_id": qid, "concept_id": q.concept_id, "objective_id": q.objective_id, "correct": correct,
            "answer": q.correct_answer if correct else q.correct_answer % len(q.options) + 1,
            "confidence": confidence, "timestamp": (datetime.now(timezone.utc) - ago).isoformat()}


class CliTests(unittest.TestCase):
    def test_progress_reads_but_never_writes(self):
        history = [real_attempt("Q0034", False, "sure", timedelta(hours=1))]
        with patch("security_plus_engine.main.load_history", return_value=history), \
                patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("security_plus_engine.history.save_history") as save2, \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(progress=True)), 0)
        save.assert_not_called()
        save2.assert_not_called()
        text = out.getvalue()
        self.assertIn("1.1  weak", text)
        self.assertIn("--review", text)

    def test_progress_reports_unreadable_or_malformed_history(self):
        for failure in (dict(side_effect=ValueError("bad json")), dict(return_value=[{"correct": True}, 5])):
            with self.subTest(failure=failure), patch("security_plus_engine.main.load_history", **failure), \
                    patch("security_plus_engine.main.save_quiz_attempt") as save, \
                    patch("sys.stdout", new_callable=StringIO) as out:
                self.assertEqual(cli_main(args(progress=True)), 1)
            save.assert_not_called()
            self.assertIn("nothing was changed", out.getvalue())

    def test_progress_and_review_conflicts(self):
        for bad in (args(progress=True, adaptive=True), args(progress=True, lessons=True), args(review=True, lesson="1.1"),
                    args(progress=True, review=True)):
            with self.subTest(bad=bad), patch("security_plus_engine.main.run_quiz") as quiz, \
                    patch("sys.stdout", new_callable=StringIO) as out:
                self.assertEqual(cli_main(bad), 2)
            quiz.assert_not_called()
            self.assertIn("Choose one mode", out.getvalue())

    def test_review_with_nothing_due_shows_next_time(self):
        history = [real_attempt("Q0034", True, "sure", timedelta(hours=1))]
        with patch("security_plus_engine.main.load_history", return_value=history), \
                patch("security_plus_engine.main.run_quiz") as quiz, \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(review=True)), 0)
        quiz.assert_not_called()
        self.assertIn("No reviews are due. Next review:", out.getvalue())

    def test_review_asks_only_due_questions_weakest_first_and_saves(self):
        history = [real_attempt("Q0035", True, "guess", timedelta(hours=2)),   # due, stronger concept
                   real_attempt("Q0034", True, "sure", timedelta(hours=1)),    # not due
                   real_attempt("Q0036", False, "sure", timedelta(hours=1))]   # due, weakest
        with patch("security_plus_engine.main.load_history", return_value=list(history)), \
                patch("security_plus_engine.main.save_quiz_attempt") as save, \
                patch("builtins.input", side_effect=["1", "sure"] * 2), \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(review=True)), 0)
        saved = save.call_args.args[0]
        self.assertEqual(saved[:3], history, "existing attempts are preserved unchanged")
        asked = [r["question_id"] for r in saved[3:]]
        concept = {q.question_id: q.concept_id for q in QUESTIONS}
        self.assertEqual(sorted(asked), ["Q0035", "Q0036"])
        if concept["Q0035"] != concept["Q0036"]:
            self.assertEqual(asked[0], "Q0036")
        self.assertIn("You have 2 questions.", out.getvalue())

    def test_review_respects_objective_and_limit(self):
        history = [real_attempt("Q0034", False, "sure", timedelta(hours=1)),
                   real_attempt("Q0054", False, "sure", timedelta(hours=1))]
        with patch("security_plus_engine.main.load_history", return_value=history), \
                patch("security_plus_engine.main.run_quiz") as quiz, patch("sys.stdout", new_callable=StringIO):
            self.assertEqual(cli_main(args(review=True, objective="1.2", limit=1)), 0)
        self.assertEqual(quiz.call_args.kwargs["question_ids"], ["Q0054"])
        self.assertEqual(quiz.call_args.kwargs["limit"], 1)

    def test_review_reports_unreadable_history(self):
        with patch("security_plus_engine.main.load_history", side_effect=OSError("denied")), \
                patch("security_plus_engine.main.run_quiz") as quiz, \
                patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(review=True)), 1)
        quiz.assert_not_called()
        self.assertIn("nothing was changed", out.getvalue())

    def test_non_positive_limit_rejected_before_quiz(self):
        with patch("security_plus_engine.main.run_quiz") as quiz, patch("sys.stdout", new_callable=StringIO) as out:
            self.assertEqual(cli_main(args(limit=0)), 2)
        quiz.assert_not_called()
        self.assertIn("--limit must be at least 1", out.getvalue())


if __name__ == "__main__":
    unittest.main()
