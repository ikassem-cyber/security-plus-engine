"""Regression tests for the Codex modes audit, repair round 2 (docs/completion/codex/modes2-result.md):
MODES2-01 a failed exposure-ledger write after a terminal transition is recoverable, MODES2-02 the answer review never
regrades a saved answer against revised content, MODES2-03 malformed JSON types give SessionError. Real temporary
files; learner data is never touched. Each test fails on the round-1 code.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import dataclasses
import json
from datetime import datetime, timezone
from unittest.mock import patch

from security_plus_engine import evidence, reveal_gate as gate, main as engine, test_sessions as ts, web_service as ws
from tests.test_test_sessions import BANK, TempData, items_of


def now():
    return datetime.now(timezone.utc)


class LedgerFailure(TempData):
    def failing_ledger(self):
        """The real writer, but failing until .ok() is called."""
        real = evidence.record_exposures
        flag = {"fail": True}

        def writer(rows, path=None):
            if flag["fail"]:
                raise ws.HistoryError("synthetic ledger failure")
            return real(rows, path)
        p = patch.object(evidence, "record_exposures", side_effect=writer)
        p.start()
        self.addCleanup(p.stop)
        return lambda: flag.update(fail=False)


class Recovery01Tests(LedgerFailure):
    def test_codex_reproduction_failed_finish_keeps_the_exposure_and_withholds_the_review(self):
        q = items_of("1.1")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.1"]}, 1, seed=1)
        ok = self.failing_ledger()
        with self.assertRaises(ws.HistoryError):
            ts.finish_session(state["mode"], state["session_id"])
        saved = ts.load_session(state["mode"])
        self.assertEqual(saved["status"], "completed")
        self.assertEqual([r["item_id"] for r in json.loads(ts.sessions_path().read_text())["pending_exposures"]],
                         [q.question_id], "the rows were committed with the terminal state")
        with self.assertRaises(ts.SessionError):
            ts.score_session(saved)  # no key is revealed before its exposure is recorded
        with self.assertRaises(ws.HistoryError):
            ts.finish_session(state["mode"], state["session_id"])  # a retry while still failing keeps them
        ok()
        ts.finish_session(state["mode"], state["session_id"])  # a retry now writes them
        self.assertEqual([r["item_id"] for r in ws.read_exposure_ledger()], [q.question_id])
        self.assertEqual(json.loads(ts.sessions_path().read_text())["pending_exposures"], [])
        self.assertEqual(gate.session_review(saved)["review"][0]["correct_answer"], q.correct_answer)
        again = self.started({"objectives": ["1.1"]}, 1, seed=1)
        self.assertFalse(again["items"][0]["unseen"])
        ts.answer_mcq(again, 0, q.correct_answer, "sure")
        rows = self.hist()
        self.assertEqual(ws.evidence_context(rows, now()).verdict(rows[0]).blocker, "revealed_repeat")

    def test_pending_rows_count_as_seen_and_are_retried_by_the_next_build(self):
        q = items_of("1.2")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.2"]}, 1, seed=1)
        ts.mark_shown(state, 0)
        ok = self.failing_ledger()
        with self.assertRaises(ws.HistoryError):
            ts.abandon_session(state["mode"], state["session_id"])
        self.assertIn(q.question_id, ts.open_showings(), "still 'seen' while not in the ledger")
        with self.assertRaises(ws.HistoryError):
            ts.build_session({"objectives": ["1.2"]}, 1, seed=1)  # fail closed while the ledger is unwritable
        ok()
        plan = ts.build_session({"objectives": ["1.2"]}, 1, seed=1)
        self.assertFalse(plan["items"][0]["unseen"])
        self.assertEqual([r["item_id"] for r in ws.read_exposure_ledger()], [q.question_id])

    def test_replace_and_sequential_drop_restart_are_recoverable(self):
        q = items_of("2.1")[0]
        self.bank([q])
        state = self.started({"objectives": ["2.1"]}, 1, seed=1)
        ts.mark_shown(state, 0)
        ok = self.failing_ledger()
        with patch.object(ts, "flush_all_pending", return_value=0):  # build itself is not the subject here
            plan = ts.build_session({"objectives": ["2.1"]}, 1, seed=2, mode="objective_test")
        with self.assertRaises(ws.HistoryError):
            ts.start_session(plan, replace=True)
        self.assertEqual(ts.load_session("objective_test")["session_id"], plan["session_id"])
        self.assertEqual(len(json.loads(ts.sessions_path().read_text())["pending_exposures"]), 1)
        self.bank(BANK)
        ts.sequential_mark_lesson("3.1")
        first = items_of("3.1")[0]
        served = ts.sequential_serve("3.1", {"kind": "question", "question_id": first.question_id,
                                             "role": "progression", "level": "foundational",
                                             "concept_id": first.concept_id})
        with self.assertRaises(ws.HistoryError):
            ts.sequential_restart("3.1")
        self.assertEqual(len(json.loads(ts.sequential_path().read_text())["pending_exposures"]), 1)
        ok()
        self.assertEqual(ts.flush_all_pending(), 0)
        self.assertEqual(sorted(r["item_id"] for r in ws.read_exposure_ledger()),
                         sorted([q.question_id, served["question_id"]]))

    def test_malformed_pending_rows_fail_closed(self):
        ts.sessions_path().write_text(json.dumps({"schema": 1, "sessions": {}, "pending_exposures": [{"x": 1}]}))
        with self.assertRaises(ts.SessionError):
            ts.load_session("custom_quiz")


class Review02Tests(TempData):
    def test_codex_reproduction_review_never_regrades_a_saved_answer(self):
        q = items_of("1.3")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.3"]}, 1, seed=1)
        state, _, _ = ts.answer_mcq(state, 0, q.correct_answer, "sure")
        revised = dataclasses.replace(q, correct_answer=q.correct_answer % len(q.options) + 1)
        self.bank([revised])
        r = gate.session_review(state)  # round 6: content only through the gate
        row = r["review"][0]
        self.assertEqual(r["overall"]["accuracy"], 100.0)
        self.assertTrue(row["correct"], "the review agrees with the saved scoring")
        self.assertTrue(row["revised_since_answered"])
        self.assertNotIn("correct_answer", row, "the revised key is not shown as if it had been asked")
        self.assertNotIn("options", row)

    def test_unrevised_review_is_unchanged(self):
        q = items_of("1.4")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.4"]}, 1, seed=1)
        state, _, _ = ts.answer_mcq(state, 0, q.correct_answer, "sure")
        row = gate.session_review(state)["review"][0]
        self.assertEqual((row["correct"], row["correct_answer"]), (True, q.correct_answer))
        self.assertNotIn("revised_since_answered", row)

    def test_mock_review_withholds_revised_items(self):
        q = items_of("3.2")[0]
        result = {"items": [{"kind": "mcq", "id": q.question_id, "answered": True, "correct": True,
                             "chosen": q.correct_answer, "confidence": "sure",
                             "content_fingerprint": "sha256:0000000000000000", "version_changed_since_shown": True}]}
        row = gate.mock_review(result)["review"][0]
        self.assertTrue(row["revised_since_answered"])
        self.assertTrue(row["correct"])
        self.assertNotIn("correct_answer", row)


class Types03Tests(TempData):
    def test_codex_reproduction_unhashable_values_give_session_error(self):
        state = self.started("all", 2, seed=1, mode="custom_quiz")
        path = ts.sessions_path()
        good = json.loads(path.read_text())
        cases = {
            "kind list": lambda s: s["items"][0].update(kind=[]),
            "status list": lambda s: s.update(status=[]),
            "mode dict": lambda s: s.update(mode={}),
            "domain list": lambda s: s["items"][0].update(domain=["1.0"]),
            "objective list": lambda s: s["items"][0].update(objective_id=["1.1"]),
            "feedback list": lambda s: s["settings"].update(feedback=["end"]),
            "sampling dict": lambda s: s["settings"].update(sampling={}),
            "confidence dict": lambda s: s["responses"].update(
                {"0": {"answer": 1, "confidence": {}, "correct": True, "timestamp": now().isoformat()}}),
            "items not list": lambda s: s.update(items={"0": 1}),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                doc = json.loads(json.dumps(good))
                fn(doc["sessions"]["custom_quiz"])
                path.write_text(json.dumps(doc))
                before = path.read_bytes()
                with self.assertRaises(ts.SessionError):
                    ts.load_session("custom_quiz")
                with self.assertRaises(ts.SessionError):
                    ts.answer_mcq(state, 0, 1, "sure")
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(self.hist(), [])

    def test_unhashable_sequential_values_give_session_error(self):
        for key, value in (("level", []), ("current", {"question_id": "Q1", "role": [], "level": "foundational",
                                                        "attempt_id": "a"}),
                           ("current", {"question_id": "Q1", "role": "progression", "level": {},
                                        "attempt_id": "a"}),
                           ("pending_remediation", {"concept_id": "c", "level": [], "question_id": "Q1"})):
            with self.subTest(key=key, value=value):
                row = {**ts._fresh_objective(), key: value}
                ts.sequential_path().write_text(json.dumps({"schema": 1, "objectives": {"2.1": row}}))
                with self.assertRaises(ts.SessionError):
                    ts.load_sequential()
        ts.sequential_path().write_text(json.dumps({"schema": 1, "current": ["1.1"], "objectives": {}}))
        with self.assertRaises(ts.SessionError):
            ts.load_sequential()

    def test_unhashable_caller_arguments_give_session_error(self):
        with self.assertRaises(ts.SessionError):
            ts.load_session([])
        with self.assertRaises(ts.SessionError):
            ts.build_session("all", 2, mode={})
        with self.assertRaises(ts.SessionError):
            ts.start_session({"status": "planned", "mode": [], "items": [1]})
