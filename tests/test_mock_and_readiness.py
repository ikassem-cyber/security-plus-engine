"""Mock exam assembly/session/scoring and the read-only readiness report (synthetic histories only)."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
from datetime import datetime, timedelta, timezone
import unittest

from tests import unreviewed_fixture  # 2026-11-12: Q0002 (the last unreviewed item) was reviewed; tests/unreviewed_fixture restores it in memory

from security_plus_engine import mock_exam, pbq, readiness
from security_plus_engine.main import QUESTIONS

NOW = datetime(2026, 11, 7, 12, tzinfo=timezone.utc)
# Readiness counts only validated questions (unreviewed practice is excluded), so fixtures use validated ones.
ASSESSMENT = [q for q in QUESTIONS if q.purpose == "assessment"
              and (q.content_review or {}).get("status") in {"independent_agent_reviewed", "human_verified"}]
BY_ID = {q.question_id: q for q in QUESTIONS}
PBQS = pbq.load_pbqs()
PBQ_BY_ID = {p["pbq_id"]: p for p in PBQS}
PROFILE = mock_exam.load_profile()
WEIGHTS = PROFILE["published_facts"]["domain_weights"]


def attempt(q, correct, when, confidence="sure", answer=None):
    return {"question_id": q.question_id, "objective_id": q.objective_id, "concept_id": q.concept_id,
            "difficulty": q.difficulty, "answer": answer or (q.correct_answer if correct else q.correct_answer % 4 + 1),
            "correct": correct, "confidence": confidence, "timestamp": when.isoformat()}


class ProfileTests(unittest.TestCase):
    def test_profile_records_published_facts_and_unknowns(self):
        facts = PROFILE["published_facts"]
        self.assertEqual((facts["max_questions"], facts["duration_minutes"]), (90, 90))
        self.assertEqual(facts["domain_weights"], {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20})
        self.assertIn("Number of PBQs per exam", PROFILE["not_published"])
        self.assertIn("Not CompTIA policy", PROFILE["practice_policy"]["basis"])

    def test_allocation_is_exact(self):
        counts = mock_exam.allocate(90, WEIGHTS)
        self.assertEqual(sum(counts.values()), 90)
        self.assertEqual(counts, {"1.0": 11, "2.0": 20, "3.0": 16, "4.0": 25, "5.0": 18})
        self.assertEqual(sum(mock_exam.allocate(7, WEIGHTS).values()), 7)


class AssemblyTests(unittest.TestCase):
    def test_full_form_is_weighted_unique_and_deterministic(self):
        form = mock_exam.assemble_form(QUESTIONS, PBQS, [], [], PROFILE, seed=42)
        self.assertEqual(len(form["items"]), 90)
        ids = [i["id"] for i in form["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(i["kind"] == "pbq" for i in form["items"]), 3)
        self.assertNotEqual(form["items"][0]["kind"], "pbq", "PBQs are spread out, not front-loaded")
        domains = Counter(BY_ID[i["id"]].domain if i["kind"] == "mcq" else PBQ_BY_ID[i["id"]]["objective_ids"][0][0] + ".0"
                          for i in form["items"])
        self.assertEqual(domains, Counter(mock_exam.allocate(90, WEIGHTS)))
        self.assertTrue(all(BY_ID[i["id"]].purpose == "assessment" for i in form["items"] if i["kind"] == "mcq"))
        self.assertEqual(form, mock_exam.assemble_form(QUESTIONS, PBQS, [], [], PROFILE, seed=42))
        self.assertNotEqual(form["items"], mock_exam.assemble_form(QUESTIONS, PBQS, [], [], PROFILE, seed=7)["items"])

    def test_prefers_unseen_items(self):
        seen = [attempt(q, True, NOW - timedelta(days=1)) for q in ASSESSMENT if q.domain == "1.0"][:40]
        seen_p = [{"record_type": "pbq_attempt", "pbq_id": "PBQ-0001", "fraction": 1.0, "timestamp": NOW.isoformat()}]
        form = mock_exam.assemble_form(QUESTIONS, PBQS, seen, seen_p, PROFILE, seed=1)
        self.assertTrue(all(i["unseen"] for i in form["items"]))
        self.assertNotIn("PBQ-0001", [i["id"] for i in form["items"]])


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.form = mock_exam.assemble_form(QUESTIONS, PBQS, [], [], PROFILE, seed=3, total_items=10, pbq_count=1)
        self.session = mock_exam.MockExamSession(self.form, NOW)

    def test_navigation_flags_and_timing(self):
        s = self.session
        s.next(); s.next(); s.toggle_flag(); s.previous()
        self.assertEqual((s.position, s.flagged), (1, {2}))
        s.go(2); s.toggle_flag()
        self.assertEqual(s.flagged, set())
        with self.assertRaises(IndexError):
            s.go(10)
        self.assertEqual(s.remaining(NOW + timedelta(minutes=30)), timedelta(minutes=60))
        with self.assertRaises(TimeoutError):
            s.answer(1, NOW + timedelta(minutes=91))
        s.submit(NOW + timedelta(minutes=200))
        self.assertEqual(s.submitted_at, s.deadline, "late submission is capped at the deadline")
        with self.assertRaises(RuntimeError):
            s.answer(1, NOW)

    def test_scoring_separates_mcq_pbq_unseen_and_reports_no_scaled_score(self):
        s = self.session
        for index, item in enumerate(self.form["items"]):
            s.go(index)
            if item["kind"] == "mcq":
                q = BY_ID[item["id"]]
                s.answer(q.correct_answer if index % 2 == 0 else q.correct_answer % 4 + 1, NOW, "sure")
        # The PBQ is left unanswered.
        s.submit(NOW + timedelta(minutes=20))
        result = mock_exam.score_session(s, BY_ID, PBQ_BY_ID, PROFILE)
        self.assertEqual(result["pbq"]["points"], 0)
        self.assertEqual(result["unanswered"], 1)
        self.assertEqual(result["mcq"]["items"], 9)
        self.assertEqual(result["overall"]["max"], 9 + 3)
        self.assertEqual(result["minutes_used"], 20.0)
        self.assertIn("Not a CompTIA scaled score", result["scoring_note"])
        self.assertIn("sure", result["confidence_calibration"])
        record = mock_exam.mock_record(result)
        self.assertEqual(record["record_type"], "mock_exam")
        self.assertTrue(all("result" not in r for r in record["items"]))

    def test_scoring_requires_submission(self):
        with self.assertRaises(RuntimeError):
            mock_exam.score_session(self.session, BY_ID, PBQ_BY_ID, PROFILE)


class ReadinessTests(unittest.TestCase):
    def test_empty_history_is_insufficient_evidence(self):
        report = readiness.readiness(QUESTIONS, [], [], [], WEIGHTS, NOW)
        self.assertEqual(report["verdict"], "insufficient_evidence")
        self.assertEqual(len(report["untested_objectives"]), 28)
        self.assertIn("not a CompTIA score", report["note"])

    def test_single_high_score_is_never_enough(self):
        history = [attempt(q, True, NOW - timedelta(hours=1)) for q in ASSESSMENT[:200]]
        mock = [{"record_type": "mock_exam", "submitted_at": NOW.isoformat(), "overall": {"percent": 100.0},
                 "unseen": {"percent": 100.0}, "unanswered": 0}]
        report = readiness.readiness(QUESTIONS, history, [], mock, WEIGHTS, NOW)
        self.assertNotEqual(report["verdict"], readiness.TOP_VERDICT)
        failed = {g["gate"] for g in report["gates"] if not g["met"]}
        self.assertTrue({"retention", "pbq", "mock_exams"} <= failed)

    def test_unseen_repeat_retention_and_recent_are_separate(self):
        # Retention is measured on a FRESH item of a concept answered sure-correct >= RETENTION_GAP earlier (B3), so
        # q1 and q2 must share a concept. This used to be implicit in ASSESSMENT[0:2] (Q0034/Q0035, both 1.1-C01);
        # the 2026-11-08 legacy revisions made Q0001/Q0003 (different concepts) reviewed and first in bank order.
        q1 = next(q for q in ASSESSMENT if sum(o.concept_id == q.concept_id for o in ASSESSMENT) >= 2)
        q2 = next(q for q in ASSESSMENT if q.concept_id == q1.concept_id and q is not q1)
        history = [attempt(q1, False, NOW - timedelta(days=20)), attempt(q1, True, NOW - timedelta(days=10)),
                   attempt(q1, True, NOW - timedelta(days=9)), attempt(q2, True, NOW - timedelta(days=1))]
        mcq = readiness.mcq_evidence(QUESTIONS, history, NOW)
        self.assertEqual((mcq["unseen"]["correct"], mcq["unseen"]["total"]), (1, 2))
        self.assertEqual(mcq["repeated"]["total"], 2)
        self.assertEqual((mcq["retained"]["correct"], mcq["retained"]["total"]), (1, 1), "only the 10-day gap counts")
        self.assertEqual(mcq["recent"]["total"], 3)

    def test_guessing_calibration_and_misconception_candidates(self):
        q = ASSESSMENT[5]
        wrong = q.correct_answer % 4 + 1
        history = [attempt(q, False, NOW - timedelta(days=3), "sure", wrong),
                   attempt(q, False, NOW - timedelta(days=2), "sure", wrong),
                   attempt(ASSESSMENT[6], True, NOW - timedelta(days=1), "guess")]
        mcq = readiness.mcq_evidence(QUESTIONS, history, NOW)
        self.assertEqual(mcq["correct_but_not_sure"], 1)
        self.assertEqual(mcq["sure_wrong_rate"], 100.0)
        types = {c["type"] for c in mcq["misconception_candidates"]}
        self.assertEqual(types, {"same_wrong_option_repeated", "confident_errors_in_concept"})
        # One wrong answer alone never produces a candidate.
        single = readiness.mcq_evidence(QUESTIONS, history[:1], NOW)
        self.assertEqual(single["misconception_candidates"], [])

    def test_future_knowledge_checks_and_unknown_records_are_ignored(self):
        check = next(q for q in QUESTIONS if q.purpose == "knowledge_check")
        history = [attempt(check, True, NOW), attempt(ASSESSMENT[0], True, NOW + timedelta(days=1)),
                   {"question_id": "Q9999", "concept_id": "1.1-C01", "correct": True, "timestamp": NOW.isoformat()}]
        self.assertNotIn("unseen", readiness.mcq_evidence(QUESTIONS, history, NOW))

    def test_acronym_evidence_requires_application_and_pbq(self):
        # FL-11a (2026-11-12): a PBQ with no revision row; PBQ-0001 was revised, so a fingerprint-less attempt on it
        # dated before that revision is historical practice (OQ-1) and no longer counts as weak PBQ evidence.
        from security_plus_engine import evidence, pbq as pbq_engine
        revised = evidence.load_content_revisions()
        pid = next(p["pbq_id"] for p in pbq_engine.load_pbqs() if not revised.get(p["pbq_id"]))
        entry = {"entry_id": "ACR-X", "term": "X", "competency": "apply", "applied_assessments": [ASSESSMENT[0].question_id],
                 "recall_assessments": [ASSESSMENT[1].question_id], "pbqs": [pid]}
        history = [attempt(ASSESSMENT[0], True, NOW - timedelta(days=2)), attempt(ASSESSMENT[1], True, NOW - timedelta(days=1))]
        weak_pbq = [{"record_type": "pbq_attempt", "pbq_id": pid, "fraction": 0.4, "timestamp": NOW.isoformat()}]
        self.assertEqual(readiness.acronym_evidence([entry], QUESTIONS, history, [], NOW)["ACR-X"]["status"], "demonstrated")
        self.assertEqual(readiness.acronym_evidence([entry], QUESTIONS, history, weak_pbq, NOW)["ACR-X"]["status"], "partial")
        self.assertEqual(readiness.acronym_evidence([entry], QUESTIONS, [], [], NOW)["ACR-X"]["status"], "no_evidence")
        guessed = [dict(h, confidence="guess") for h in history]
        self.assertEqual(readiness.acronym_evidence([entry], QUESTIONS, guessed, [], NOW)["ACR-X"]["status"], "weak")


if __name__ == "__main__":
    unittest.main()


class MockExamReviewedOnlyTests(unittest.TestCase):
    """Final-run F-D07: scored mock exams never include unreviewed (agent_draft / unrecorded) MCQs."""

    def test_form_contains_only_reviewed_assessment_items(self):
        unreviewed_fixture.install(self)
        by_id = {q.question_id: q for q in QUESTIONS}
        unreviewed = {q.question_id for q in QUESTIONS if q.purpose == "assessment"
                      and (q.content_review or {}).get("status") not in mock_exam.REVIEWED_STATUSES}
        self.assertTrue(unreviewed, "control: the bank still holds unreviewed legacy items")
        for seed in (1, 2, 3, 42):
            form = mock_exam.assemble_form(QUESTIONS, PBQS, [], [], PROFILE, seed=seed)
            qids = {i["id"] for i in form["items"] if i.get("kind") == "mcq"} or \
                {i.get("question_id") for i in form["items"]} - {None}
            self.assertTrue(qids)
            self.assertFalse(qids & unreviewed, seed)
            self.assertTrue(all(by_id[q].purpose == "assessment" for q in qids if q in by_id))
