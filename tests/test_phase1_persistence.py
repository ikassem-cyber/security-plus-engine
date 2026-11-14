"""Phase 1 persistence and session regressions without Streamlit: PBQ and mock-exam files, corrupt-file handling,
repeat-mock 'unseen' flags and the review/new-material alternation. Every path is a temp file; learner data untouched."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from security_plus_engine import adaptive_session as session, mock_exam, pbq, readiness, web_service as ws
from security_plus_engine.main import QUESTIONS

NOW = datetime(2027, 1, 4, 9, tzinfo=timezone.utc)


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)


class PbqAndMockFileTests(Tmp):
    def test_pbq_attempt_is_idempotent_and_needs_confidence(self):
        item = pbq.load_pbqs()[0]
        result = pbq.grade(item, {})
        path = self.dir / "pbq.json"
        with self.assertRaises(ValueError):
            ws.record_pbq_attempt(item, result, None, "a1", path=path)
        self.assertFalse(path.exists())
        _, created = ws.record_pbq_attempt(item, result, "sure", "a1", path=path)
        _, again = ws.record_pbq_attempt(item, result, "sure", "a1", path=path)
        self.assertEqual((created, again, len(ws.read_pbq_history(path))), (True, False, 1))

    def test_non_object_entries_are_rejected_without_touching_the_file(self):
        path = self.dir / "pbq.json"
        path.write_text("[1]")
        with self.assertRaises(ws.HistoryError):
            ws.read_pbq_history(path)
        self.assertEqual(path.read_text(), "[1]")

    def test_finish_mock_once_and_removes_progress(self):
        progress, hist = self.dir / "progress.json", self.dir / "mocks.json"
        ws.save_mock_progress({"x": 1}, progress)
        record = {"record_type": "mock_exam", "started_at": "s", "seed": 1}
        ws.finish_mock(record, hist, progress)
        ws.finish_mock(record, hist, progress)
        self.assertEqual(len(ws.read_mock_history(hist)), 1)
        self.assertFalse(progress.exists())

    def _state(self, **over):
        state = {"form": {"items": [{"kind": "mcq", "id": "Q0001", "unseen": True},
                                    {"kind": "pbq", "id": "PBQ-0001", "unseen": True}],
                          "duration_minutes": 90, "seed": 1, "exam_code": "SY0-701"},
                 "started_at": "2026-01-04T09:00:00+00:00",  # fixed and in the past: future starts are rejected
                 "responses": {}, "confidence": {}, "flagged": [], "position": 1}
        state.update(over)
        return state

    def test_valid_progress_resumes(self):
        path = self.dir / "p.json"
        ws.save_mock_progress(self._state(), path)
        self.assertEqual(ws.load_mock_progress(path, {"Q0001"}, {"PBQ-0001"})["position"], 1)

    def test_unresumable_progress_is_renamed_never_overwritten(self):
        bad = ["{oops", json.dumps(self._state(responses=None)), json.dumps(self._state(started_at="x")),
               json.dumps(self._state(position=7)), json.dumps(self._state()),  # Q0001 not in the bank below
               # Review H: structures that passed the first validator and crashed the page later.
               json.dumps(self._state(form={"items": ["Q0002"], "duration_minutes": 90, "seed": 1, "exam_code": "x"})),
               json.dumps(self._state(form={"items": [{"kind": "mcq", "id": ["x"]}], "duration_minutes": 90,
                                            "seed": 1, "exam_code": "x"})),
               json.dumps(self._state(responses={"a": 1})), json.dumps(self._state(responses={"0": "x"})),
               json.dumps(self._state(confidence={"0": "very"})), json.dumps(self._state(flagged=["a"])),
               json.dumps(self._state(form={"items": [{"kind": "mcq", "id": "Q0001"}]})),
               # Verification round: overflowing times, missing 'unseen', unhashable PBQ values.
               json.dumps(self._state(form={"items": [{"kind": "mcq", "id": "Q0001", "unseen": True}],
                                            "duration_minutes": 10 ** 12, "seed": 1, "exam_code": "x"})),
               json.dumps(self._state(started_at="9999-12-31T23:00:00+00:00")),
               json.dumps(self._state(form={"items": [{"kind": "mcq", "id": "Q0001"}], "duration_minutes": 90,
                                            "seed": 1, "exam_code": "x"}, position=0)),
               json.dumps(self._state(responses={"1": {"T1": [[1]]}})), json.dumps(self._state(responses={"1": {"T1": 5}}))]
        for content in bad:
            with self.subTest(content=content[:40]):
                path = self.dir / "p.json"
                path.write_text(content)
                with self.assertRaises(ws.HistoryError) as ctx:
                    bank = {"Q9999"} if content == json.dumps(self._state()) else {"Q0001"}
                    ws.load_mock_progress(path, bank, {"PBQ-0001"})
                self.assertFalse(path.exists())
                kept = list(self.dir.glob("p.json.corrupt-*"))
                self.assertEqual([k.read_text() for k in kept], [content])
                self.assertIn(str(kept[0]), str(ctx.exception))
                kept[0].unlink()

    def test_blank_pbq_in_a_resumed_file_is_unanswered(self):
        profile = mock_exam.load_profile()
        item = pbq.load_pbqs()[0]
        form = {"items": [{"kind": "pbq", "id": item["pbq_id"], "unseen": True}], "duration_minutes": 90, "seed": 1,
                "exam_code": "x"}
        s = mock_exam.MockExamSession(form, NOW, {0: {}}, {0: "sure"})
        s.submit(NOW + timedelta(minutes=5))
        row = mock_exam.score_session(s, {}, {item["pbq_id"]: item}, profile)["items"][0]
        self.assertFalse(row["answered"])

    def test_corrupt_copies_never_overwrite_each_other(self):
        path = self.dir / "p.json"
        for content in ("{bad1", "{bad2", "{bad3"):  # all within the same second
            path.write_text(content)
            with self.assertRaises(ws.HistoryError):
                ws.load_mock_progress(path)
        self.assertEqual(sorted(k.read_text() for k in self.dir.glob("p.json.corrupt-*")), ["{bad1", "{bad2", "{bad3"])

    def test_cli_pbq_blank_is_not_graded_or_saved(self):
        from security_plus_engine import exam_cli
        path = self.dir / "pbq.json"
        out = []
        rc = exam_cli.run_pbq("PBQ-0001", ask=lambda prompt="": "", out=out.append, history_path=path,
                              study_history_path=self.dir / "study.json")
        self.assertEqual(rc, 1)
        self.assertFalse(path.exists())

    def test_cli_mock_uses_validated_questions_only(self):
        from security_plus_engine import exam_cli
        answers = iter(["s", "y"])
        paths = {k: self.dir / f"{k}.json" for k in ("study", "pbq", "mock")}
        exam_cli.run_mock(QUESTIONS, ask=lambda prompt="": next(answers), out=lambda *a: None,
                          now=lambda: NOW, study_history_path=paths["study"], pbq_history_path=paths["pbq"],
                          mock_history_path=paths["mock"], seed=3)
        record = ws.read_mock_history(paths["mock"])[0]
        by_id = {q.question_id: q for q in QUESTIONS}
        mcqs = [it["id"] for it in record["items"] if it["kind"] == "mcq"]
        self.assertTrue(mcqs)
        self.assertTrue(all(by_id[i].content_review.get("status") in {"independent_agent_reviewed", "human_verified"}
                            for i in mcqs))

    def test_after_pbq_reports_one_consistent_concept_when_nothing_is_available(self):
        item = pbq.load_pbqs()[0]
        step = session.after_pbq(item, pbq.grade(item, {}), [], [], (), NOW)
        self.assertEqual(step.kind, "none")
        self.assertEqual(step.decision["concept_id"], step.concept_id)

    def test_malformed_mock_records_do_not_count_or_crash(self):
        good = {"record_type": "mock_exam", "submitted_at": "2027-01-01T00:00:00+00:00", "overall": {"percent": 70},
                "unseen": {"percent": 90}, "unanswered": 0}
        broken = {"record_type": "mock_exam", "submitted_at": "2027-01-02T00:00:00+00:00"}
        self.assertEqual(readiness.mock_evidence([good, broken], NOW)["count"], 1)

    def test_items_from_earlier_mocks_are_not_reported_unseen(self):
        profile = mock_exam.load_profile()
        pool = [q for q in QUESTIONS if q.purpose == "assessment"]
        first = mock_exam.assemble_form(pool, pbq.load_pbqs(), [], [], profile, 1, total_items=10, pbq_count=1)
        past = [{"record_type": "mock_exam", "submitted_at": NOW.isoformat(), "items": first["items"]}]
        again = mock_exam.assemble_form(pool, pbq.load_pbqs(), [], [], profile, 1, total_items=10, pbq_count=1,
                                        mock_history=past)
        served = {it["id"] for it in first["items"]}
        self.assertTrue(all(not it["unseen"] for it in again["items"] if it["id"] in served))
        self.assertTrue(set(it["id"] for it in again["items"]) - served, "unseen items are preferred over repeats")


class ReviewAlternationTests(unittest.TestCase):
    """Simulation finding: missed items fall due after 10 minutes, and reviews used to pre-empt every decision, so a
    learner could ping-pong between two missed questions with no new material."""

    def setUp(self):
        self.pool = [q for q in QUESTIONS if q.objective_id in {"2.5", "4.5"} and q.purpose == "assessment"
                     and (q.content_review or {}).get("status") == "independent_agent_reviewed"]

    def miss(self, q, when, source="adaptive"):
        return {"question_id": q.question_id, "concept_id": q.concept_id, "answer": q.correct_answer % 4 + 1,
                "correct": False, "confidence": "unsure", "timestamp": when.isoformat(), "source": source}

    def test_excluded_concept_is_not_served_as_a_review(self):
        q = self.pool[0]
        hist = [self.miss(q, NOW - timedelta(hours=1))]
        step = session.start(self.pool, hist, (), NOW, exclude={q.concept_id})
        self.assertNotEqual(step.concept_id, q.concept_id)

    def test_review_then_new_material_alternate(self):
        q = self.pool[0]
        hist = [self.miss(q, NOW - timedelta(hours=1))]
        self.assertEqual(session.start(self.pool, hist, (), NOW).kind, "review")
        hist.append(self.miss(q, NOW - timedelta(minutes=1), source="review"))
        later = NOW + timedelta(hours=1)
        self.assertEqual(session.start(self.pool, hist, (), later).kind, "question", "new work after a review")

    def test_alternation_uses_latest_timestamp_not_file_order(self):
        q = self.pool[0]
        review = self.miss(q, NOW - timedelta(minutes=5), source="review")
        older = self.miss(self.pool[1], NOW - timedelta(hours=3))
        # File order puts the older non-review record last; the latest attempt was a review, so new work comes next.
        self.assertEqual(session.start(self.pool, [review, older], (), NOW + timedelta(hours=1)).kind, "question")

    def test_review_still_served_when_nothing_new_is_available(self):
        q = self.pool[0]
        only = [x for x in self.pool if x.concept_id == q.concept_id]
        hist = [self.miss(x, NOW - timedelta(hours=2)) for x in only]
        hist[-1]["source"] = "review"
        self.assertEqual(session.start(only, hist, (), NOW).kind, "review")


if __name__ == "__main__":
    unittest.main()
