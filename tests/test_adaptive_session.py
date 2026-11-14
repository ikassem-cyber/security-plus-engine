"""Milestone F: adaptive sessions end to end on the real bank (in-memory or temp-file histories only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import sys as _sys; from pathlib import Path as _Path; _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "src"))  # noqa: E702
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from tests import unreviewed_fixture  # 2026-11-12: Q0002 (the last unreviewed item) was reviewed; tests/unreviewed_fixture restores it in memory

from security_plus_engine import adaptive_session as session, mastery, pbq, readiness, web_service
from security_plus_engine.main import QUESTIONS

NOW = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
BY_ID = {q.question_id: q for q in QUESTIONS}
VALID = {"independent_agent_reviewed", "human_verified"}


def ok(q):
    return (q.content_review or {}).get("status") in VALID


def concept_with(*tiers):
    from collections import defaultdict
    have = defaultdict(set)
    for q in QUESTIONS:
        if q.purpose == "assessment" and ok(q):
            have[q.concept_id].add({"foundational": "easy"}.get(q.difficulty, q.difficulty))
    return next(c for c in sorted(have) if set(tiers) <= have[c])


def item(concept, tier):
    return next(q for q in QUESTIONS if q.concept_id == concept and q.purpose == "assessment" and ok(q)
                and {"foundational": "easy"}.get(q.difficulty, q.difficulty) == tier)


class SessionFlowTests(unittest.TestCase):
    def test_start_serves_validated_question_with_explanation(self):
        step = session.start(QUESTIONS, [], (), NOW, objective="4.5")
        self.assertEqual(step.kind, "question")
        q = BY_ID[step.question_id]
        self.assertEqual((q.objective_id, q.purpose), ("4.5", "assessment"))
        self.assertTrue(ok(q))
        self.assertIn("start with", step.explanation)

    def test_due_review_comes_first(self):
        q = item(concept_with("medium"), "medium")
        old = [{"question_id": q.question_id, "concept_id": q.concept_id, "correct": False, "confidence": "unsure",
                "answer": 1, "timestamp": (NOW - timedelta(days=2)).isoformat()}]
        step = session.start(QUESTIONS, old, (), NOW)
        self.assertEqual((step.kind, step.question_id), ("review", q.question_id))

    def test_confident_correct_advances_and_record_carries_decision(self):
        cid = concept_with("medium", "hard")
        q = item(cid, "medium")
        record, step = session.after_answer(q, q.correct_answer, "sure", [], (), NOW, session_id="s1")
        self.assertEqual(record["adaptive_decision"]["category"], "medium-correct-sure")
        self.assertEqual((record["session_id"], record["correct"]), ("s1", True))
        self.assertNotIn("provisional", record)
        self.assertEqual(step.difficulty, "hard")
        self.assertEqual(step.concept_id, cid)
        self.assertIn("medium-correct-sure", step.explanation)

    def test_confident_error_teaches_with_lesson_and_new_scenario(self):
        cid = concept_with("easy", "medium")
        q = item(cid, "medium")
        wrong = q.correct_answer % 4 + 1
        record, step = session.after_answer(q, wrong, "sure", [], (), NOW)
        self.assertEqual(step.kind, "teach")
        self.assertTrue(step.decision["misconception_check"])
        self.assertTrue(step.lesson["available"])
        self.assertNotEqual(step.question_id, q.question_id)

    def test_repeated_failure_changes_strategy(self):
        cid = concept_with("easy", "medium")
        q = item(cid, "medium")
        wrong = q.correct_answer % 4 + 1
        prior = [{"question_id": q.question_id, "concept_id": cid, "correct": False, "confidence": "unsure",
                  "answer": wrong, "difficulty": "medium", "timestamp": (NOW - timedelta(hours=1)).isoformat()}]
        record, step = session.after_answer(q, wrong, "unsure", prior, (), NOW)
        self.assertEqual(record["adaptive_decision"]["action"], "change_strategy")
        self.assertEqual(step.difficulty, "easy")

    def test_provisional_items_are_flagged_and_never_count(self):
        draft, _ = unreviewed_fixture.install(self)
        record, _ = session.after_answer(draft, draft.correct_answer, "sure", [], (), NOW)
        self.assertTrue(record["provisional"])
        state = mastery.concept_mastery(QUESTIONS, [record, dict(record, timestamp=(NOW + timedelta(seconds=1)).isoformat())],
                                        (), NOW + timedelta(minutes=1))
        self.assertEqual(state.get(draft.concept_id, {}).get("application", {}).get("evidence", []), [])

    def test_knowledge_checks_are_refused(self):
        check = next(q for q in QUESTIONS if q.purpose == "knowledge_check")
        with self.assertRaises(ValueError):
            session.after_answer(check, 1, "sure", [], (), NOW)


class PbqIntegrationTests(unittest.TestCase):
    def test_subskill_map_is_consistent_with_pbqs(self):
        items = {p["pbq_id"]: p for p in pbq.load_pbqs()}
        mapping = mastery.load_subskills()
        self.assertEqual(set(mapping), set(items))
        for pid, tasks in mapping.items():
            self.assertEqual(set(tasks), {t["task_id"] for t in items[pid]["tasks"]}, pid)
            for concepts in tasks.values():
                self.assertTrue(set(concepts) <= set(items[pid]["concept_ids"]), pid)

    def test_pbq_errors_map_to_the_weak_task_concepts_and_remediate(self):
        item1 = {p["pbq_id"]: p for p in pbq.load_pbqs()}["PBQ-0001"]
        result = pbq.grade(item1, {"T1": ["R1", "R3"]})  # T1 perfect, T2 (rule table) missing
        step = session.after_pbq(item1, result, QUESTIONS, [], (), NOW)
        self.assertEqual(step.kind, "teach")
        self.assertIn(step.decision["concept_id"], mastery.load_subskills()["PBQ-0001"]["T2"])
        self.assertIn("T2", step.explanation)
        record = pbq.create_pbq_attempt(item1, result, "sure", timestamp=NOW.isoformat())
        fr = mastery.pbq_concept_fractions(record, mastery.load_subskills())
        self.assertEqual(fr["4.5-C03"], 1.0, "a concept exercised only by the passed task is not penalised")
        self.assertLess(fr["4.5-C29"], 0.5)


class PersistenceAndReadinessTests(unittest.TestCase):
    def test_record_attempt_persists_extras_idempotently_and_old_records_load(self):
        q = item(concept_with("medium"), "medium")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "h.json"
            path.write_text(json.dumps([{"question_id": q.question_id, "concept_id": q.concept_id, "correct": True,
                                         "answer": 1, "timestamp": "2026-01-01T00:00:00+00:00"}]))
            extras = {"source": "bank", "session_id": "s9", "adaptive_decision": {"policy_version": 1}}
            rec, created = web_service.record_attempt(q, q.correct_answer, "sure", "att-1", path, extras=extras)
            again, created2 = web_service.record_attempt(q, q.correct_answer, "sure", "att-1", path, extras=extras)
            data = json.loads(path.read_text())
            self.assertEqual((created, created2, len(data)), (True, False, 2))
            self.assertEqual(data[-1]["session_id"], "s9")
            self.assertNotIn("source", data[0], "old records are untouched")
            with self.assertRaises(ValueError):
                web_service.record_attempt(q, 1, "sure", "att-2", path, extras={"bogus": 1})

    def test_readiness_measures_agree_on_unreviewed_history(self):
        draft, _ = unreviewed_fixture.install(self)
        hist_ = [{"question_id": draft.question_id, "concept_id": draft.concept_id, "correct": True, "confidence": "sure",
                  "answer": draft.correct_answer, "timestamp": (NOW - timedelta(days=d)).isoformat()} for d in (5, 3, 1)]
        report = readiness.readiness(QUESTIONS, hist_, [], [], {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}, NOW,
                                     acronym_entries=[{"entry_id": "ACR-X", "term": "X", "competency": "apply",
                                                       "applied_assessments": [draft.question_id], "recall_assessments": [],
                                                       "pbqs": []}])
        self.assertEqual(report["concepts_with_evidence"], 0)
        self.assertEqual(report["acronyms"]["entries"]["ACR-X"]["status"], "no_evidence")
        self.assertNotIn("unseen", report["mcq"])



class ReviewRegressionTests(unittest.TestCase):
    def test_answer_just_given_is_visible_to_the_next_decision(self):
        """A review answered now must not be served again as still due (record stamped with `now`)."""
        later = datetime.now(timezone.utc) + timedelta(days=30)  # clock after any wall-clock record time
        hard = next(q for q in QUESTIONS if q.purpose == "assessment" and ok(q) and q.difficulty == "hard")
        old = [{"question_id": hard.question_id, "concept_id": hard.concept_id, "correct": True, "confidence": "sure",
                "answer": hard.correct_answer, "timestamp": (later - timedelta(days=2)).isoformat()}]
        step = session.start(QUESTIONS, old, (), later)
        self.assertEqual((step.kind, step.question_id), ("review", hard.question_id))
        self.assertEqual(step.source["source"], "review")
        record, nxt = session.after_answer(hard, hard.correct_answer, "sure", old, (), later, step.to_dict())
        self.assertEqual(record["timestamp"], later.isoformat())
        self.assertEqual(record["source"], "review")
        self.assertNotEqual(nxt.question_id, hard.question_id)

    def test_objective_scope_survives_repeated_failure(self):
        cid = concept_with("easy")
        q = item(cid, "easy")
        wrong = q.correct_answer % 4 + 1
        prior = [{"question_id": q.question_id, "concept_id": cid, "correct": False, "confidence": "guess", "answer": wrong,
                  "timestamp": (NOW - timedelta(hours=2)).isoformat()}]
        _, step = session.after_answer(q, wrong, "guess", prior, (), NOW, objective=q.objective_id)
        if step.question_id:
            self.assertEqual(BY_ID[step.question_id].objective_id, q.objective_id)

    def test_after_pbq_falls_through_to_next_weak_concept(self):
        item1 = {p["pbq_id"]: p for p in pbq.load_pbqs()}["PBQ-0001"]
        result = pbq.grade(item1, {})
        bank = [q for q in QUESTIONS if q.concept_id != "4.5-C29"]  # remove the first weak concept's questions
        step = session.after_pbq(item1, result, bank, [], (), NOW)
        self.assertEqual(step.kind, "teach")
        self.assertNotEqual(step.concept_id, "4.5-C29")


class CliSessionTests(unittest.TestCase):
    def test_invalid_input_reprompts_instead_of_ending(self):
        from security_plus_engine import exam_cli
        with tempfile.TemporaryDirectory() as tmp:
            path, out, answers = Path(tmp) / "h.json", [], iter(["x", "", "9", "1", "s", "q"])
            exam_cli.run_adaptive_session(QUESTIONS, lambda p="": next(answers), out.append, path, Path(tmp) / "p.json",
                                          objective="3.2", now=lambda: NOW)
            self.assertEqual(len(json.loads(path.read_text())), 1)
            self.assertGreaterEqual(sum("Enter a number" in o for o in out), 3)

    def test_terminal_session_saves_each_answer_and_resumes(self):
        from security_plus_engine import exam_cli
        with tempfile.TemporaryDirectory() as tmp:
            path, out = Path(tmp) / "h.json", []
            first = {"n": 0}

            def ask(prompt=""):
                if "answer" in prompt:
                    first["n"] += 1
                    return "1" if first["n"] <= 2 else "q"
                return "s"
            exam_cli.run_adaptive_session(QUESTIONS, ask, out.append, path, Path(tmp) / "p.json", objective="2.4",
                                          now=lambda: NOW)
            saved = json.loads(path.read_text())
            self.assertEqual(len(saved), 2)
            self.assertTrue(all("adaptive_decision" in r and r.get("session_id") for r in saved))
            text = "\n".join(out)
            self.assertIn("Next:", text)
            before = text.split("Correct.")[0].split("Incorrect.")[0]
            self.assertNotIn("Why best", before, "no answer review before the confidence answer")
            # Resume: a new session continues from the saved history (interrupted session recovery).
            first["n"] = 0
            exam_cli.run_adaptive_session(QUESTIONS, ask, out.append, path, Path(tmp) / "p.json", objective="2.4",
                                          now=lambda: NOW + timedelta(minutes=5))
            self.assertEqual(len(json.loads(path.read_text())), 4)


if __name__ == "__main__":
    unittest.main()
