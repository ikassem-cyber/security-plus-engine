"""O-3 support (retired items), FV-01 (unreviewed items never stay due) and FV-02 (non-scalar attempt fields).

Synthetic data only: histories are in memory or in temporary directories; no learner file is read or written.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import dataclasses
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from tests import unreviewed_fixture  # 2026-11-12: Q0002 (the last unreviewed item) was reviewed; tests/unreviewed_fixture restores it in memory
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from unittest.mock import patch

from security_plus_engine import (adaptive_session as session, curriculum, learning, main, mastery, mock_exam,
                                  progress, sourcing, study_plan, web_service as ws)
from security_plus_engine.main import QUESTIONS, Question
from security_plus_engine.question_bank import load_question_bank

NOW = datetime(2027, 2, 1, 9, tzinfo=timezone.utc)
OBJ = "4.5"
REVIEWED = [q for q in QUESTIONS if q.objective_id == OBJ and q.purpose == "assessment"
            and sourcing._status(q) in sourcing.VALIDATED]
UNREVIEWED = [q for q in QUESTIONS if q.purpose == "assessment" and sourcing._status(q) not in sourcing.VALIDATED]


def att(q, days_ago, correct=True, confidence="sure", **extra):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "objective_id": q.objective_id,
            "answer": q.correct_answer if correct else q.correct_answer % 4 + 1, "correct": correct,
            "confidence": confidence, "timestamp": (NOW - timedelta(days=days_ago)).isoformat(), **extra}


def retire(ids):
    """The real bank with `ids` marked retired (as a reviewed revision would set the flag)."""
    return [dataclasses.replace(q, retired=True) if q.question_id in ids else q for q in QUESTIONS]


class QuestionBankRetiredFieldTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.record = {"question_id": "Q1000", "domain": "2.0", "objective_id": "2.1", "concept_id": "2.1-C01",
                       "difficulty": "hard", "question_type": "MCQ", "prompt": "Which actor is state-sponsored?",
                       "options": ["Nation-state", "Unskilled attacker", "Hacktivist", "Shadow IT"],
                       "correct_answer": 1, "explanation": "Nation-states act for governments.", "source": "test"}

    def load(self, **fields):
        (self.dir / "domain_2.json").write_text(json.dumps([dict(self.record, **fields)]), encoding="utf-8")
        return load_question_bank(self.dir, Question)[0]

    def test_retired_is_an_optional_boolean(self):
        self.assertIs(self.load().retired, False)
        self.assertIs(self.load(retired=False).retired, False)
        self.assertIs(self.load(retired=True).retired, True)
        for bad in ("true", 1, 0, None, [], {}):
            with self.subTest(value=bad), self.assertRaisesRegex(ValueError, "retired must be true or false"):
                self.load(retired=bad)

    def test_only_reviewed_retirements_are_live(self):
        """Retiring is a reviewed content revision (docs/completion/final-run/revisions-acceptance.json + its review),
        never an engine change: every retired item must be approved there and have its reviewed replacement live."""
        import json
        final = Path(__file__).resolve().parents[1] / "docs" / "completion" / "final-run"
        batch = json.loads((final / "revisions-acceptance.json").read_text(encoding="utf-8"))
        review = {i["question_id"]: i for i in json.loads(
            (final / "review-revisions-acceptance.json").read_text(encoding="utf-8"))["items"]}
        approved = {r["question_id"] for r in batch["revisions"] if r["after"].get("retired") is True
                    and review.get(r["question_id"], {}).get("verdict") in {"approve", "approve_with_minor_edits"}}
        retired = {q.question_id for q in QUESTIONS if q.retired}
        self.assertEqual(retired, approved - {"Q0002"}, "Q0002 retirement rolled back (revisions-rollback.json)")
        replacements = {"Q2285": "Q3834", "Q2341": "Q3838"}
        by_id = {q.question_id: q for q in QUESTIONS}
        for old_id, new_id in replacements.items():
            self.assertIn(old_id, retired)
            self.assertFalse(by_id[new_id].retired)
            self.assertEqual((by_id[new_id].content_review or {}).get("status"), "independent_agent_reviewed")


class RetiredItemsAreNeverServedTests(unittest.TestCase):
    """A retired item is never served, but its historical attempts keep counting for its concept."""

    @classmethod
    def setUpClass(cls):
        dim = lambda q: mastery.dimension_for(q, mastery.load_policy())
        cls.target, cls.other = next((a, b) for a in REVIEWED for b in REVIEWED if a is not b
                                     and a.concept_id == b.concept_id and dim(a) == dim(b))
        cls.bank = retire({cls.target.question_id})

    def test_every_serving_path_skips_retired_items(self):
        rid = self.target.question_id
        hist = [att(self.target, 40), att(self.other, 39)]  # both long overdue
        with patch.object(main, "QUESTIONS", self.bank):
            self.assertNotIn(rid, {q.question_id for q in main.assessment_pool()})
            self.assertNotIn(rid, {q.question_id for q in ws.assessment_pool()})
            self.assertNotIn(rid, ws.adaptive_queue(hist))
            self.assertNotIn(rid, ws.review_queue(hist, now=NOW))
            self.assertIn(self.other.question_id, ws.review_queue(hist, now=NOW), "control: the other item is due")
        self.assertNotIn(rid, learning.due_question_ids(self.bank, hist, NOW))
        self.assertNotIn(rid, [q for q, _, _ in learning.due_review_queue(self.bank, hist, NOW)])
        self.assertIn(rid, learning.due_question_ids(QUESTIONS, hist, NOW), "control: due when not retired")
        # adaptive selection: the item is never served, whatever the history
        for h in ([], hist):
            step = session.start(self.bank, h, (), NOW, OBJ)
            self.assertNotEqual(step.question_id, rid)
        for tier in ("easy", "medium", "hard"):
            pick = session._Pick(self.target.concept_id, tier)
            self.assertNotEqual(sourcing.choose(pick, self.bank, [], NOW).question_id, rid)
        self.assertNotIn(rid, {q.question_id for q in session._validated(self.bank)})
        plan = study_plan.build_plan(self.bank, hist, (), (), NOW)
        self.assertNotIn(rid, {i["question_id"] for i in plan["parts"][0]["items"]})
        profile = mock_exam.load_profile()
        form = mock_exam.assemble_form([q for q in self.bank if q.domain == self.target.domain] + REVIEWED[:3], [],
                                       [], [], profile, 1, total_items=len(REVIEWED), pbq_count=0)
        self.assertNotIn(rid, {it["id"] for it in form["items"]})
        report = progress.build_report(self.bank, hist, curriculum.load_blueprint(), now=NOW, context=_ctx(hist, NOW, self.bank))
        due = {qid for o in report["objectives"] for qid in o["due"]}
        self.assertNotIn(rid, due)

    def test_historical_attempts_keep_counting_for_the_mapped_concept(self):
        """Under policy v5 retired history kept counting (reproduced below with policy_v5). Codex CX-3 (policy v6,
        intended change): attempts on a retired item are EXPOSURE only in mastery and readiness alike."""
        hist = [att(self.target, 3), att(self.other, 1)]
        cid = self.target.concept_id
        policy = mastery.load_policy()
        v5 = {**policy, **{k: v for k, v in policy["policy_v5"].items() if k in policy}}
        dim = mastery.dimension_for(self.target, policy)
        live = mastery.concept_mastery(QUESTIONS, hist, (), NOW, policy=v5)[cid]
        retired = mastery.concept_mastery(self.bank, hist, (), NOW, policy=v5)[cid]
        # AC-02 (2026-11-08): the reachability flags describe the servable (non-retired) bank, so they may differ;
        # everything else, evidence included, must be identical.
        reach_keys = {"reachable", "unreachable_reason", "reachable_dimensions"}
        strip = lambda out: {k: ({kk: vv for kk, vv in v.items() if kk not in reach_keys} if isinstance(v, dict) else v)
                             for k, v in out.items() if k not in reach_keys and k != "explanation"}
        self.assertEqual(strip(retired), strip(live), "v5: evidence is not moved or dropped when an item is retired")
        expected = mastery.reachability([q for q in QUESTIONS if q.question_id != self.target.question_id], v5)[cid]
        self.assertEqual(retired["reachable_dimensions"], expected["reachable_dimensions"], "reachability ignores retired")
        self.assertEqual(retired[dim]["level"], "demonstrated")
        v6 = mastery.concept_mastery(self.bank, hist, (), NOW)[cid]
        self.assertNotIn(self.target.question_id, {e["question_id"] for e in v6[dim]["evidence"]},
                         "v6: a retired item's attempts are exposure only")
        self.assertNotEqual(v6[dim]["level"], "demonstrated")
        self.assertEqual(mastery.concept_mastery(QUESTIONS, hist, (), NOW)[cid][dim]["level"], "demonstrated",
                         "the same history on the live (non-retired) item still counts")

    def test_curriculum_validation_rejects_a_retired_module_question(self):
        modules = curriculum.load_index()["modules"]
        module, qid = None, None
        for entry in modules:
            m = curriculum.load_module(entry["objective_id"])
            if m.get("check_questions"):
                module, qid = m, m["check_questions"][0]
                break
        self.assertIsNotNone(module)
        errors = curriculum.validate_module(module, curriculum.load_blueprint(), retire({qid}))
        self.assertTrue(any("retired" in e and qid in e for e in errors), errors)
        kc = module["sections"][0]["knowledge_checks"][0]
        errors = curriculum.validate_module(module, curriculum.load_blueprint(), retire({kc}))
        self.assertTrue(any("retired" in e and kc in e for e in errors), errors)


class UnreviewedItemsAreNeverDueTests(unittest.TestCase):
    """FV-01: an attempt on an unreviewed item (with or without a provisional flag) never makes it due."""

    def test_old_unflagged_and_flagged_rows_are_not_scheduled(self):
        u, _ = unreviewed_fixture.install(self)
        r = REVIEWED[0]
        for extra in ({}, {"provisional": True}):
            hist = [att(u, 400, correct=False, **extra), att(r, 400, correct=False)]
            with self.subTest(flagged=bool(extra)):
                for later in (NOW, NOW + timedelta(days=3650)):
                    self.assertNotIn(u.question_id, learning.due_question_ids(QUESTIONS, hist, later))
                    self.assertNotIn(u.question_id, [q for q, _, _ in learning.due_review_queue(QUESTIONS, hist, later)])
                    self.assertIn(r.question_id, learning.due_question_ids(QUESTIONS, hist, later), "control")
                self.assertNotIn(u.question_id, ws.review_queue(hist, now=NOW))
                report = progress.build_report(QUESTIONS, hist, curriculum.load_blueprint(), now=NOW, context=_ctx(hist, NOW))
                self.assertNotIn(u.question_id, {qid for o in report["objectives"] for qid in o["due"]})
        # Only a future review of a reviewed item is ever reported as the next review time.
        self.assertIsNone(learning.next_review_time(QUESTIONS, [att(u, 0, correct=True)], NOW))

    def test_history_rows_are_kept_and_test_doubles_without_review_info_still_schedule(self):
        u, _ = unreviewed_fixture.install(self)
        hist = [att(u, 2, correct=False)]
        state = learning.learning_state(hist, {u.concept_id}, NOW, context=_ctx(hist, NOW))
        self.assertIn(u.question_id, state[u.concept_id]["questions"], "the attempt stays in the replayed state")

        @dataclasses.dataclass
        class Bare:  # no content_review attribute: no review information, kept (unreviewed_question_ids convention)
            question_id: str
            concept_id: str
        self.assertEqual(learning.due_question_ids([Bare(u.question_id, u.concept_id)], hist, NOW), [u.question_id])


class NonScalarAttemptFieldTests(unittest.TestCase):
    """FV-02: a hand-edited list/dict confidence (or answer, source, ...) is treated as missing, never a crash."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "study_history.json"

    def test_every_engine_path_survives_non_scalar_fields(self):
        q, q2 = REVIEWED[0], REVIEWED[1]
        rows = [att(q, 2, correct=False, confidence=["sure"]), att(q, 1.5, confidence={"x": 1}),
                att(q, 1, correct=False, answer=[1]), att(q, 0.5, correct=False, answer=[1]),
                att(q2, 1, source=["review"], session_id={"s": 1}, difficulty=["hard"])]
        clean = [dict(r) for r in rows]
        for r in clean[:2]:
            r["confidence"] = None
        for r in clean[2:4]:
            r["answer"] = None
        clean[4].update(source=None, session_id=None, difficulty=None)
        snapshot = json.loads(json.dumps(rows))
        valid = {x.concept_id for x in REVIEWED}
        # round 13 (owner Q1/Q2): a list / dict-valued field makes the record MALFORMED: it is rejected (no credit, no
        # penalty, no review schedule), never silently read as "missing" (FV-02's cleaned copy). Every engine path
        # still survives it; the evidence and schedule outputs equal those of a history without these rows.
        self.assertEqual(learning.learning_state(rows, valid, NOW, context=_ctx(rows, NOW)), {})
        self.assertEqual(learning.due_review_queue(REVIEWED, rows, NOW + timedelta(days=40)), [])
        self.assertEqual(mastery.concept_mastery(QUESTIONS, rows, (), NOW), {})
        session.start(QUESTIONS, rows, (), NOW, OBJ).to_dict()
        q3 = REVIEWED[2]
        session.after_answer(q3, q3.correct_answer, "sure", rows, (), NOW, None, questions=QUESTIONS)
        progress.build_report(QUESTIONS, rows, curriculum.load_blueprint(), now=NOW, context=_ctx(rows, NOW))
        from security_plus_engine import readiness
        weights = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}
        self.assertEqual(readiness.readiness(QUESTIONS, rows, [], [], weights, NOW)["verdict"],
                         readiness.readiness(QUESTIONS, [], [], [], weights, NOW)["verdict"])
        study_plan.build_plan(QUESTIONS, rows, (), (), NOW)
        ws.dashboard(rows, now=NOW)
        ws.review_queue(rows, now=NOW)
        self.assertEqual(rows, snapshot, "history is never mutated")
        # On disk: the odd rows are kept verbatim when a new answer is appended.
        self.path.write_text(json.dumps(rows))
        ws.record_attempt(q3, q3.correct_answer, "sure", "fv02-1", self.path, timestamp=NOW.isoformat())
        self.assertEqual(ws.read_history(self.path)[:-1], snapshot)

    def test_malformed_pbq_fields_do_not_crash(self):
        rec = {"record_type": "pbq_attempt", "pbq_id": ["PBQ-0001"], "concept_ids": [REVIEWED[0].concept_id],
               "fraction": 0.5, "mode": ["x"], "confidence": ["sure"], "timestamp": NOW.isoformat()}
        later = NOW + timedelta(days=1)
        mastery.concept_mastery(QUESTIONS, [], [rec, dict(rec, pbq_id="PBQ-0001")], later)
        session.start(QUESTIONS, [], [rec], later, OBJ)
        study_plan.build_plan(QUESTIONS, [], [rec], (), later)


if __name__ == "__main__":
    unittest.main()
