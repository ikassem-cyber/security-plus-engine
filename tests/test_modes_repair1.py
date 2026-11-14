"""Regression tests for the Codex modes audit, repair round 1 (docs/completion/codex/modes1-result.md):
MODES1-01 exposure of shown/revealed unanswered items, MODES1-02 the version shown, MODES1-03 Sequential resume
re-checks, MODES1-04 strict nested validation. Each reproduces Codex's scenario with real temporary files (no
in-memory stubs) and fails on the pre-repair code. Learner data is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import dataclasses
import json
from datetime import datetime, timedelta, timezone

from security_plus_engine import evidence, history, reveal_gate as gate, main as engine, test_sessions as ts, web_service as ws
from tests.test_test_sessions import BANK, BY_ID, TempData, att, items_of, sibling_pair


def now():
    return datetime.now(timezone.utc)


class Exposure01Tests(TempData):
    def ledger(self):
        return ws.read_exposure_ledger()

    def test_codex_reproduction_final_review_reveal_blocks_the_repeat(self):
        q = items_of("1.1")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.1"]}, 1, seed=1)
        state = ts.finish_session(state["mode"], state["session_id"])
        review = gate.session_review(state)["review"][0]  # round 6: content only through the gate
        self.assertEqual((review["answered"], review["correct_answer"]), (False, q.correct_answer))
        # round 6 (intended change): the finish row plus the reveal the gate records when the review is built
        self.assertEqual({r["item_id"] for r in self.ledger()}, {q.question_id}, "the revealed key is exposure")
        self.assertEqual({r["context"] for r in self.ledger()}, {"objective_test_review", "reveal_objective_test_review"})
        again = self.started({"objectives": ["1.1"]}, 1, seed=1)
        self.assertFalse(again["items"][0]["unseen"], "a revealed item is never offered as unseen")
        ts.answer_mcq(again, 0, q.correct_answer, "sure")
        rows = self.hist()
        self.assertEqual(ws.evidence_context(rows, now()).verdict(rows[0]).blocker, "revealed_repeat")

    def test_own_first_answers_stay_evidence(self):
        a, b = items_of("1.2")[:2]
        self.bank([a, b])
        state = self.started({"objectives": ["1.2"]}, 2, seed=1)
        first = BY_ID[state["items"][0]["id"]]
        state = ts.mark_shown(state, 0)
        ts.answer_mcq(state, 0, first.correct_answer, "sure")
        ts.finish_session(state["mode"], state["session_id"])
        # repair round 4 (MODES4-02, intended change): the immediate feedback and the final review reveal the key,
        # so the answered item now HAS reveal rows; they are all stamped after the answer, so it stays evidence
        rows = self.hist()
        answered_at = datetime.fromisoformat(rows[0]["timestamp"])
        reveals = [r for r in self.ledger() if r["item_id"] == first.question_id]
        self.assertTrue(reveals)
        self.assertTrue(all(datetime.fromisoformat(r["timestamp"]) >= answered_at for r in reveals))
        self.assertIsNone(ws.evidence_context(rows, now()).verdict(rows[0]).blocker)

    def test_shown_unanswered_item_is_seen_elsewhere_and_ledgered_on_abandon(self):
        q = items_of("2.1")[0]
        self.bank([q])
        state = self.started({"objectives": ["2.1"]}, 1, seed=1)
        ts.mark_shown(state, 0)
        other = ts.build_session({"objectives": ["2.1"]}, 1, seed=1, mode="custom_quiz")
        self.assertFalse(other["items"][0]["unseen"], "on screen in an open session: seen")
        self.assertEqual(self.ledger(), [], "no row while the session is open (it would spoil the first answer)")
        ts.abandon_session(state["mode"], state["session_id"])
        self.assertEqual([r["item_id"] for r in self.ledger()], [q.question_id])
        self.assertLess(datetime.fromisoformat(state["started_at"]),
                        datetime.fromisoformat(self.ledger()[0]["timestamp"]))

    def test_replacing_a_session_ledgers_its_shown_items(self):
        q = items_of("2.2")[0]
        self.bank([q])
        state = self.started({"objectives": ["2.2"]}, 1, seed=1)
        ts.mark_shown(state, 0)
        plan = ts.build_session({"objectives": ["2.2"]}, 1, seed=2, mode="objective_test")
        ts.start_session(plan, replace=True)
        self.assertEqual([r["item_id"] for r in self.ledger()], [q.question_id])

    def test_sequential_current_item_is_seen_elsewhere(self):
        ts.sequential_mark_lesson("3.1")
        served = ts.sequential_serve("3.1", ts.sequential_next("3.1"))
        plan = ts.build_session({"objectives": ["3.1"]}, ts.MAX_COUNT, seed=1, mode="objective_test")
        row = next((it for it in plan["items"] if it["id"] == served["question_id"]), None)
        if row is not None:
            self.assertFalse(row["unseen"])
        ts.sequential_restart("3.1")
        self.assertEqual([r["item_id"] for r in self.ledger()], [served["question_id"]])


class Version02Tests(TempData):
    def revise(self, q):
        revised = dataclasses.replace(q, correct_answer=q.correct_answer % len(q.options) + 1)
        self.bank([revised if x.question_id == q.question_id else x for x in engine.QUESTIONS])
        return revised

    def test_codex_reproduction_fixed_form_answer_to_a_revised_item_is_not_recorded(self):
        q = items_of("1.3")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.3"]}, 1, seed=1)
        self.assertEqual(state["items"][0]["content_fingerprint"], evidence.content_fingerprint(q))
        revised = self.revise(q)
        with self.assertRaisesRegex(ts.SessionError, "revised after it was shown"):
            ts.answer_mcq(state, 0, revised.correct_answer, "sure")
        self.assertEqual(self.hist(), [], "never graded against the submission-time bank")
        nxt = ts.next_item(ts.load_session("objective_test"), [])
        self.assertEqual((nxt["index"], nxt["withdrawn"]), (None, [q.question_id]))

    def test_recorded_fingerprint_is_the_version_shown(self):
        q = items_of("1.4")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.4"]}, 1, seed=1)
        ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertEqual(self.hist()[0]["content_fingerprint"], state["items"][0]["content_fingerprint"])

    def test_sequential_answer_to_a_revised_item_is_not_recorded(self):
        ts.sequential_mark_lesson("4.1")
        served = ts.sequential_serve("4.1", ts.sequential_next("4.1"))
        self.assertEqual(served["content_fingerprint"], evidence.content_fingerprint(BY_ID[served["question_id"]]))
        revised = self.revise(BY_ID[served["question_id"]])
        self.assertEqual(ts.sequential_next("4.1")["reason"], "revised")
        with self.assertRaises(ts.SessionError):
            ts.sequential_answer("4.1", served["attempt_id"], revised.correct_answer, "sure")
        self.assertEqual(self.hist(), [])
        self.assertIsNone(ts.objective_state(ts.load_sequential(), "4.1")["current"])

    def test_plan_without_a_shown_version_fails_closed(self):
        state = self.started({"objectives": ["4.2"]}, 1, seed=1)
        path = ts.sessions_path()
        doc = json.loads(path.read_text())
        doc["sessions"]["objective_test"]["items"][0].pop("content_fingerprint")
        path.write_text(json.dumps(doc))
        with self.assertRaises(ts.SessionError):
            ts.answer_mcq(state, 0, 1, "sure")
        self.assertEqual(self.hist(), [])

    def test_pbq_attempt_records_when_it_was_shown(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        state = ts.mark_shown(state, i)
        from security_plus_engine import pbq as pbq_engine
        from tests.test_test_sessions import ScoringTests
        task = pbq_engine.public_view(ts.load_pbqs()[state["items"][i]["id"]])["tasks"][0]
        ts.answer_pbq(state, i, {task["task_id"]: ScoringTests._some_answer(task)}, "unsure")
        self.assertEqual(ws.read_pbq_history()[0]["shown_at"], state["shown"][str(i)])


class SequentialResume03Tests(TempData):
    def test_codex_reproduction_held_and_retired_saved_items_are_not_reshown(self):
        a, b = sibling_pair()
        oid = b.objective_id
        ts.sequential_mark_lesson(oid)
        served = ts.sequential_serve(oid, {"kind": "question", "question_id": b.question_id, "role": "progression",
                                           "level": evidence.cognitive_level(b)[0], "concept_id": b.concept_id})
        self.write_hist([history.create_attempt_record(a, a.correct_answer, True, "sure",
                                                       timestamp=(now() - timedelta(hours=1)).isoformat())])
        step = ts.sequential_next(oid)
        self.assertEqual((step["kind"], step["reason"]), ("dropped", "held"))
        self.assertIsNotNone(step["release_at"])
        self.assertIn("not a sign of weakness", step["explanation"])
        self.bank([dataclasses.replace(x, retired=True) if x.question_id == b.question_id else x for x in BANK])
        step = ts.sequential_next(oid)
        self.assertEqual((step["kind"], step["reason"]), ("dropped", "withdrawn"))
        ts.sequential_drop(oid, step["attempt_id"], step["reason"])
        self.assertIsNone(ts.objective_state(ts.load_sequential(), oid)["current"])
        self.assertEqual([r["item_id"] for r in ws.read_exposure_ledger()], [b.question_id])
        nxt = ts.sequential_next(oid)
        self.assertNotEqual(nxt.get("question_id"), b.question_id)

    def test_answer_to_a_now_held_saved_item_is_refused(self):
        a, b = sibling_pair()
        oid = b.objective_id
        ts.sequential_mark_lesson(oid)
        served = ts.sequential_serve(oid, {"kind": "question", "question_id": b.question_id, "role": "progression",
                                           "level": evidence.cognitive_level(b)[0], "concept_id": b.concept_id})
        self.write_hist([att(a, at=now() - timedelta(hours=1))])
        with self.assertRaises(ts.SessionError):
            ts.sequential_answer(oid, served["attempt_id"], b.correct_answer, "sure")
        self.assertEqual(len(self.hist()), 1, "nothing was recorded for the held item")

    def test_valid_saved_item_still_resumes(self):
        ts.sequential_mark_lesson("5.1")
        served = ts.sequential_serve("5.1", ts.sequential_next("5.1"))
        again = ts.sequential_next("5.1")
        self.assertEqual((again["kind"], again["attempt_id"]), ("question", served["attempt_id"]))


class Validation04Tests(TempData):
    def test_codex_reproduction_damaged_sequential_counter_fails_before_any_write(self):
        ts.sequential_mark_lesson("1.1")
        cur = ts.sequential_serve("1.1", ts.sequential_next("1.1"))
        path = ts.sequential_path()
        doc = json.loads(path.read_text())
        doc["objectives"]["1.1"]["answered"] = "damaged"
        path.write_text(json.dumps(doc))
        before = path.read_bytes()
        with self.assertRaises(ts.SessionError):
            ts.load_sequential()
        q = BY_ID[cur["question_id"]]
        with self.assertRaises(ts.SessionError):
            ts.sequential_answer("1.1", cur["attempt_id"], q.correct_answer, "sure")
        self.assertEqual(self.hist(), [], "no history row from an unusable record")
        self.assertEqual(path.read_bytes(), before)

    def test_damaged_sequential_fields(self):
        cases = [("correct_at_level", -1), ("lesson_read", "yes"), ("complete", 1), ("log", "x"),
                 ("pending_remediation", {"level": "foundational"}), ("current", {"question_id": "Q1"}),
                 ("current", {"question_id": "Q1", "role": "boss", "level": "foundational", "attempt_id": "a"}),
                 ("current", {"question_id": "Q1", "role": "progression", "level": "foundational", "attempt_id": "a",
                              "shown_at": "not a time"})]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                row = {**ts._fresh_objective(), key: value}
                ts.sequential_path().write_text(json.dumps({"schema": 1, "objectives": {"2.1": row}}))
                with self.assertRaises(ts.SessionError):
                    ts.load_sequential()

    def test_codex_reproduction_damaged_quiz_fields_are_refused(self):
        state = self.started("all", 2, seed=1, mode="custom_quiz")
        path = ts.sessions_path()
        good = json.loads(path.read_text())

        def damage(fn):
            doc = json.loads(json.dumps(good))
            fn(doc["sessions"]["custom_quiz"])
            path.write_text(json.dumps(doc))
        cases = {
            "response None": lambda s: s["responses"].update({"0": None}),
            "response answer str": lambda s: s["responses"].update(
                {"0": {"answer": "2", "confidence": "sure", "correct": True, "timestamp": now().isoformat()}}),
            "response no timestamp": lambda s: s["responses"].update(
                {"0": {"answer": 2, "confidence": "sure", "correct": True}}),
            "missing concept_id": lambda s: s["items"][0].pop("concept_id"),
            "bad domain": lambda s: s["items"][0].update(domain="9.0"),
            "unseen not bool": lambda s: s["items"][0].update(unseen="no"),
            "bad feedback": lambda s: s["settings"].update(feedback="later"),
            "bad shown": lambda s: s.update(shown={"0": "yesterday"}),
            "no session_id": lambda s: s.pop("session_id"),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                damage(fn)
                before = path.read_bytes()
                with self.assertRaises(ts.SessionError):
                    ts.load_session("custom_quiz")
                with self.assertRaises(ts.SessionError):
                    ts.answer_mcq(state, 1, 1, "sure")
                self.assertEqual(self.hist(), [])
                self.assertEqual(path.read_bytes(), before)
