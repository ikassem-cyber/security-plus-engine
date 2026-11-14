"""Overnight bounded fixes (2026-11-11/12, coordinator; owner overnight directive). Each test failed on the tree
before the fix; exact failing output is recorded in docs/completion/overnight-2026-11-12.md.

- CYC14-01 (production): an honest mock with an unanswered MCQ (the Mock Exam page auto-submits when time runs out)
  must not be rejected as an inconsistent record; it is scored 0 for that item.
- CYC14-05 (imported): a mock PBQ item marked answered needs its native PBQ response record even when it scored 0.
- CYC14-03 (imported, crash): a non-string mock item id must never crash readiness or the tracker; the mock is
  rejected instead.
Production writers are used for honest records; hand-edited rows are labelled IMPORTED. data/user is never touched."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import copy
import unittest
from datetime import timedelta

from security_plus_engine.main import QUESTIONS
from security_plus_engine import history, mock_exam, readiness, readiness_tracker, test_sessions as ts, web_service as ws
from tests import round14_support as S
from tests.round11_harness import Clock, Workflow

B, PBQS = S.B, S.PBQS


class MockWorkflow(Workflow):
    def sit(self, skip_mcqs=0, pbq_mode="full", zero_pbq=False):
        """One mock through the production writers (the Mock Exam page path: native PBQ rows, then the result)."""
        for f in ("pbq_history.json", "mock_exam_history.json"):
            (self.dir / f).unlink(missing_ok=True)
        profile = mock_exam.load_profile()
        form = mock_exam.assemble_form(QUESTIONS, [p for p in PBQS.values() if ts.eligible_pbq(p)], [], [], profile,
                                       seed=7)
        start = Clock.current
        s = mock_exam.MockExamSession(form, start)
        skipped = 0
        for i, it in enumerate(form["items"]):
            s.go(i)
            t = start + timedelta(seconds=30 * (i + 1))
            if it["kind"] == "mcq":
                if skipped < skip_mcqs:
                    skipped += 1
                    continue  # left unanswered (auto-submit when the timer ends)
                s.answer(B[it["id"]].correct_answer, t, "sure")
            elif pbq_mode != "blank":
                resp = ({task["task_id"]: "WRONG" for task in PBQS[it["id"]]["tasks"]} if zero_pbq
                        else S.solution_responses(PBQS[it["id"]], partial=pbq_mode == "partial"))
                s.answer(resp, t, "sure")
        s.submit(start + timedelta(minutes=80))
        result = mock_exam.score_session(s, B, PBQS, profile)
        rec = mock_exam.mock_record(result)
        natives = []
        for row in result["items"]:
            if row["kind"] == "pbq" and row["answered"] and row.get("result") is not None:
                ws.record_pbq_attempt(PBQS[row["id"]], row["result"], row["confidence"],
                                      f"mock-{rec['started_at']}-{row['id']}", mode="mock_exam", interface="web",
                                      shown_at=rec["started_at"], content_fingerprint=row.get("content_fingerprint"),
                                      responses=s.responses.get(row["index"]))
        ws.finish_mock(rec)
        return rec, start

    def judge(self, start, mocks=None, pbq_rows=None):
        now = start + timedelta(days=1)
        r = readiness.readiness(QUESTIONS, [], ws.read_pbq_history() if pbq_rows is None else pbq_rows,
                                ws.read_mock_history() if mocks is None else mocks, S.WEIGHTS, now,
                                exposure_ledger=ws.read_exposure_ledger(), session_showings=[])
        return r["mock_exams"]["results"][0]


class UnansweredMcqMockTests(MockWorkflow):
    """CYC14-01: production false rejection."""

    def test_honest_mock_with_unanswered_mcqs_is_not_inconsistent(self):
        for skip in (1, 3):
            with self.subTest(skip=skip):
                rec, start = self.sit(skip_mcqs=skip)
                unanswered = [it for it in rec["items"] if it["kind"] == "mcq" and it["answered"] is False]
                self.assertEqual(len(unanswered), skip, "precondition: the writer records unanswered MCQs")
                res = self.judge(start)
                self.assertNotIn("item_inconsistent_record", res["rejected"], res.get("ineligible_items"))
                self.assertEqual(res["rejected"], [], res)
                self.assertTrue(res["qualifying"])
                self.assertLess(res["percent"], 100.0)  # the unanswered item scores 0, never credit
                Clock.advance(days=3)

    def test_answering_more_mcqs_never_turns_a_qualifying_mock_into_a_rejected_one(self):
        got = {}
        for skip in (0, 1):
            rec, start = self.sit(skip_mcqs=skip)
            got[skip] = self.judge(start)["qualifying"]
            Clock.advance(days=3)
        self.assertEqual(got, {0: True, 1: True})

    def test_imported_unanswered_item_with_points_or_choice_is_still_rejected(self):
        rec, start = self.sit(skip_mcqs=1)
        base = ws.read_mock_history()
        for field, value in (("points", 1), ("chosen", 2), ("correct", True)):
            with self.subTest(field=field):
                bad = copy.deepcopy(base)  # IMPORTED: a hand-edited unanswered item claiming an answer
                it = next(x for x in bad[-1]["items"] if x["kind"] == "mcq" and x["answered"] is False)
                it[field] = value
                res = self.judge(start, mocks=bad)
                self.assertFalse(res["qualifying"], res)


class AnsweredZeroScorePbqTests(MockWorkflow):
    """CYC14-05: an answered PBQ needs its native response record whatever it scored."""

    def test_honest_zero_score_pbq_mock_qualifies(self):
        rec, start = self.sit(zero_pbq=True)
        pbqs = [it for it in rec["items"] if it["kind"] == "pbq"]
        self.assertTrue(pbqs and all(it["answered"] and it["points"] == 0 for it in pbqs), pbqs)
        res = self.judge(start)
        self.assertEqual(res["rejected"], [], res)

    def test_imported_answered_zero_score_pbq_without_native_row_is_unverifiable(self):
        rec, start = self.sit(zero_pbq=True)
        res = self.judge(start, pbq_rows=[])  # IMPORTED: native PBQ responses removed
        self.assertIn("item_pbq_unverifiable", res["rejected"], res)
        self.assertFalse(res["qualifying"])

    def test_blank_pbq_without_native_row_is_still_fine(self):
        rec, start = self.sit(pbq_mode="blank")
        res = self.judge(start, pbq_rows=[])
        self.assertNotIn("item_pbq_unverifiable", res["rejected"], res)


class NonStringMockItemIdTests(MockWorkflow):
    """CYC14-03: totality for mock item ids."""

    def test_list_valued_mock_item_id_rejects_the_mock_without_crashing(self):
        rec, start = self.sit()
        for value in ([rec["items"][0]["id"]], {"id": rec["items"][0]["id"]}, 7, None):
            with self.subTest(value=repr(value)):
                bad = copy.deepcopy(ws.read_mock_history())  # IMPORTED
                bad[-1]["items"][0]["id"] = value
                try:
                    res = self.judge(start, mocks=bad)
                except history.HistoryFormatError:  # ADV-01: ONLY the controlled history-format error is acceptable
                    continue                        # (MalformedExposure / HistoryError subclass it); anything else fails
                self.assertFalse(res["qualifying"], res)

    def test_tracker_does_not_crash_on_list_valued_mock_item_id(self):
        rec, start = self.sit()
        bad = copy.deepcopy(ws.read_mock_history())  # IMPORTED
        bad[-1]["items"][0]["id"] = [bad[-1]["items"][0]["id"]]
        now = start + timedelta(days=1)
        try:
            readiness_tracker.build_tracker(QUESTIONS, [], ws.read_pbq_history(), bad, ws.read_exposure_ledger(),
                                            now=now, session_showings=[], matrix={})
        except history.HistoryFormatError:  # ADV-01: only the controlled history-format error is acceptable
            pass


if __name__ == "__main__":
    unittest.main()
