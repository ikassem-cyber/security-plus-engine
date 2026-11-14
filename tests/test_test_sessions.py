"""Core tests for the seven learning/testing modes' shared service (src/security_plus_engine/test_sessions.py).

Every file is in a temporary data directory; learner data (data/user) is never touched.
    python3 -m unittest tests.test_test_sessions -v
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import dataclasses
import json
import stat
import tempfile
import threading
import unittest
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, reveal_gate as gate, main as engine, mastery, test_sessions as ts, web_service as ws

NOW = datetime.now(timezone.utc)
BANK = list(engine.QUESTIONS)
BY_ID = {q.question_id: q for q in BANK}
RETIRED = {"Q2285", "Q2341"}


def level(q):
    return evidence.cognitive_level(q)[0]


def items_of(objective):
    return [q for q in BANK if ts.eligible_mcq(q) and q.objective_id == objective]


def sibling_pair(min_level=None):
    """Two eligible items of one concept with the same reviewed level (for spacing-hold scenarios)."""
    groups = {}
    for q in BANK:
        if ts.eligible_mcq(q) and evidence.cognitive_level(q)[1] == "evidence_level":
            if min_level is None or mastery.CORE.index(level(q)) >= mastery.CORE.index(min_level):
                groups.setdefault((q.concept_id, level(q)), []).append(q)
    for key in sorted(groups):
        if len(groups[key]) >= 2:
            return groups[key][:2]
    raise AssertionError("no sibling pair in the bank")


def att(q, correct=True, confidence="sure", at=None, **extra):
    return {"question_id": q.question_id, "concept_id": q.concept_id, "objective_id": q.objective_id,
            "difficulty": q.difficulty, "answer": q.correct_answer if correct else q.correct_answer % 4 + 1,
            "correct": correct, "confidence": confidence, "timestamp": (at or NOW).isoformat(),
            "content_fingerprint": evidence.content_fingerprint(q), **extra}


class TempData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        for name, fname in (("HISTORY_PATH", "study_history.json"), ("PBQ_HISTORY_PATH", "pbq_history.json"),
                            ("MOCK_HISTORY_PATH", "mock_exam_history.json"),
                            ("MOCK_PROGRESS_PATH", "mock_exam_in_progress.json")):
            p = patch.object(ws, name, self.dir / fname)
            p.start()
            self.addCleanup(p.stop)

    def hist(self):
        return ws.read_history()

    def write_hist(self, rows):
        (self.dir / "study_history.json").write_text(json.dumps(rows), encoding="utf-8")

    def bank(self, questions):
        p = patch.object(engine, "QUESTIONS", list(questions))
        p.start()
        self.addCleanup(p.stop)

    def started(self, scope, count, **kw):
        kw.setdefault("mode", "objective_test")
        plan = ts.build_session(scope, count, **kw)
        return ts.start_session(plan, accept_shortfall=True)


# --------------------------------------------------------------------------- selection and filtering

class SelectionTests(TempData):
    def test_only_reviewed_non_retired_assessment_items_are_served(self):
        base = items_of("1.1")
        bad = [dataclasses.replace(base[0], question_id="QX-RET", retired=True),
               dataclasses.replace(base[1], question_id="QX-DRAFT", content_review={"status": "agent_draft"}),
               dataclasses.replace(base[2], question_id="QX-KC", purpose="knowledge_check"),
               dataclasses.replace(base[3], question_id="QX-GEN", content_review={"status": "generated_reviewed"})]
        self.bank(base + bad)
        plan = ts.build_session({"objectives": ["1.1"]}, ts.MAX_COUNT, mode="objective_test", seed=1)
        ids = {it["id"] for it in plan["items"]}
        self.assertTrue(ids)
        self.assertFalse(ids & {b.question_id for b in bad})
        self.assertTrue(all(ts.eligible_mcq(BY_ID[i]) for i in ids))

    def test_real_retired_items_never_appear(self):
        objectives = sorted({BY_ID[q].objective_id for q in RETIRED if q in BY_ID})
        self.assertTrue(objectives, "the retired items exist in the bank")
        for seed in range(3):
            plan = ts.build_session({"objectives": objectives}, ts.MAX_COUNT, seed=seed, include_pbqs=True)
            self.assertFalse({it["id"] for it in plan["items"]} & RETIRED)

    def test_difficulty_filter(self):
        plan = ts.build_session({"domains": ["2.0"]}, 30, difficulty="hard", seed=2)
        self.assertEqual({BY_ID[it["id"]].difficulty for it in plan["items"] if it["kind"] == "mcq"}, {"hard"})

    def test_never_duplicates_and_never_two_unseen_of_one_concept_level(self):
        plan = ts.build_session("all", ts.MAX_COUNT, include_pbqs=True, seed=3, mode="mixed_practice")
        ids = [it["id"] for it in plan["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        keys = [(it["concept_id"], mastery.dimension_for(BY_ID[it["id"]], mastery.load_policy()))
                for it in plan["items"] if it["kind"] == "mcq" and it["unseen"]]
        self.assertEqual(len(keys), len(set(keys)), "the spacing safeguard: one unseen item per concept and level")

    def test_prefers_unseen_then_least_recently_seen(self):
        pool = items_of("1.2")
        concept = pool[0].concept_id
        unseen = [q for q in pool if q.concept_id == concept]
        exposures = {q.question_id: [NOW - timedelta(days=1 + i)] for i, q in enumerate(pool) if q not in unseen}
        plan = ts.build_session({"objectives": ["1.2"]}, 1, seed=4, history=[], exposures=exposures)
        self.assertEqual(plan["items"][0]["concept_id"], concept)
        self.assertTrue(plan["items"][0]["unseen"])
        # everything seen: the least recently seen item comes first, and the repeat is reported, not hidden
        exposures = {q.question_id: [NOW - timedelta(days=1 + i)] for i, q in enumerate(pool)}
        plan = ts.build_session({"objectives": ["1.2"]}, 1, seed=4, history=[], exposures=exposures)
        self.assertEqual(plan["items"][0]["id"], pool[-1].question_id)
        self.assertEqual(plan["repeats"], 1)
        self.assertIn("not mastery evidence", plan["repeat_note"])

    def test_seen_includes_ledger_mock_and_provisional_exposure(self):
        pool = items_of("1.3")
        keep = pool[0].concept_id
        others = [q for q in pool if q.concept_id != keep]
        third = len(others) // 3
        ledger = [{"record_type": "exposure", "exposure_id": f"t:{q.question_id}", "item_id": q.question_id,
                   "kind": "mcq", "timestamp": (NOW - timedelta(days=2)).isoformat()} for q in others[:third]]
        evidence.record_exposures(ledger, ws.exposure_ledger_path())
        mock = [{"record_type": "mock_exam", "started_at": (NOW - timedelta(days=3)).isoformat(),
                 "items": [{"kind": "mcq", "id": q.question_id} for q in others[third:2 * third]]}]
        (self.dir / "mock_exam_history.json").write_text(json.dumps(mock))
        self.write_hist([att(q, at=NOW - timedelta(days=4), provisional=True) for q in others[2 * third:]])
        plan = ts.build_session({"objectives": ["1.3"]}, 1, seed=5)
        self.assertEqual(plan["items"][0]["concept_id"], keep, "ledger, mock and provisional showings are 'seen'")

    def test_malformed_ledger_fails_closed(self):
        ws.exposure_ledger_path().write_text("{not json")
        with self.assertRaises(ws.HistoryError):
            ts.build_session({"objectives": ["1.1"]}, 5)

    def test_balanced_and_exam_weighted_sampling(self):
        plan = ts.build_session("all", 50, sampling="balanced", seed=6, mode="mixed_practice")
        self.assertEqual(Counter(it["domain"] for it in plan["items"]), {d: 10 for d in ws.DOMAINS})
        plan = ts.build_session("all", 100, sampling="exam_weighted", seed=6, mode="mixed_practice")
        self.assertEqual(Counter(it["domain"] for it in plan["items"]),
                         {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20})

    def test_domain_test_spreads_across_its_objectives(self):
        plan = ts.build_session({"domains": ["1.0"]}, 8, seed=7, mode="domain_test")
        self.assertEqual(Counter(it["objective_id"] for it in plan["items"]), {o: 2 for o in ("1.1", "1.2", "1.3", "1.4")})

    def test_custom_scope_union_and_pbqs(self):
        plan = ts.build_session({"domains": ["5.0"], "objectives": ["1.1"]}, 20, include_pbqs=True, seed=8)
        objectives = {it["objective_id"] for it in plan["items"] if it["kind"] == "mcq"}
        self.assertIn("1.1", objectives)
        self.assertTrue(objectives <= {"1.1", "5.1", "5.2", "5.3", "5.4", "5.5", "5.6"})
        pbqs = [it for it in plan["items"] if it["kind"] == "pbq"]
        self.assertEqual(len(pbqs), 2)
        catalog = ts.load_pbqs()
        self.assertTrue(all(ts.eligible_pbq(catalog[p["id"]]) for p in pbqs))

    def test_seeded_builds_are_reproducible(self):
        a = ts.build_session("all", 20, seed=9, history=[], exposures={})
        b = ts.build_session("all", 20, seed=9, history=[], exposures={})
        self.assertEqual([i["id"] for i in a["items"]], [i["id"] for i in b["items"]])


class EdgeCaseTests(TempData):
    def test_invalid_input_is_refused(self):
        for scope in ({"objectives": []}, {"domains": [], "objectives": []}, {}, [], "everything",
                      {"objectives": ["9.9"]}, {"domains": ["7.0"]}, {"topics": ["1.1"]}, {"objectives": [1.1]}):
            with self.subTest(scope=scope), self.assertRaises(ts.SessionError):
                ts.build_session(scope, 5)
        for count in (0, -1, ts.MAX_COUNT + 1, "5", True, 2.5):
            with self.subTest(count=count), self.assertRaises(ts.SessionError):
                ts.build_session("all", count)
        for kw in ({"sampling": "random"}, {"feedback": "never"}, {"difficulty": "brutal"}, {"mode": "exam"},
                   {"include_pbqs": "yes"}, {"seed": "x"}):
            with self.subTest(kw=kw), self.assertRaises(ts.SessionError):
                ts.build_session("all", 5, **kw)
        self.assertFalse(ts.sessions_path().exists(), "nothing written for invalid input")

    def test_empty_scope_message(self):
        with self.assertRaisesRegex(ts.SessionError, "scope is empty"):
            ts.build_session({"domains": [], "objectives": []}, 5)

    def test_insufficient_items_report_an_honest_shortfall(self):
        plan = ts.build_session({"objectives": ["1.1"]}, ts.MAX_COUNT, seed=1)
        short = plan["shortfall"]
        self.assertEqual(short["requested"], ts.MAX_COUNT)
        self.assertEqual(short["available"], len(plan["items"]))
        self.assertLess(len(plan["items"]), ts.MAX_COUNT)
        self.assertIn("never used to fill the gap", short["message"])
        with self.assertRaises(ts.ShortfallError):
            ts.start_session(plan)
        self.assertFalse(ts.sessions_path().exists())
        state = ts.start_session(plan, accept_shortfall=True)
        self.assertTrue(state["accepted_shortfall"])
        self.assertEqual(len(state["items"]), short["available"])

    def test_no_eligible_item_cannot_start(self):
        plan = ts.build_session({"objectives": ["1.1"]}, 5, difficulty="foundational", seed=1)
        if plan["items"]:  # the label exists in other objectives only; find one without it
            empty = next(o for o in ts.objective_order()
                         if not [q for q in items_of(o) if q.difficulty == "foundational"])
            plan = ts.build_session({"objectives": [empty]}, 5, difficulty="foundational", seed=1)
        self.assertEqual(plan["items"], [])
        self.assertEqual(plan["shortfall"]["available"], 0)
        with self.assertRaises(ts.SessionError):
            ts.start_session(plan, accept_shortfall=True)

    def test_held_items_are_left_out_at_build_and_skipped_when_served(self):
        a, b = sibling_pair()
        self.bank([a, b])
        self.write_hist([att(a, at=NOW - timedelta(hours=1))])
        plan = ts.build_session({"objectives": [a.objective_id]}, 2, seed=1)
        self.assertEqual([it["id"] for it in plan["items"]], [a.question_id], "B is held: never served early")
        self.assertEqual(plan["held_for_spacing"], 1)
        self.assertIn("held for spacing", plan["shortfall"]["message"])

    def test_all_held_at_serving_time(self):
        a, b = sibling_pair()
        self.bank([a, b])
        state = self.started({"objectives": [a.objective_id]}, 1, seed=1, history=[], exposures={})
        self.assertEqual(len(state["items"]), 1)
        other = a if state["items"][0]["id"] == b.question_id else b
        self.write_hist([att(other, at=NOW - timedelta(minutes=30))])  # answered elsewhere after the build
        nxt = ts.next_item(state, self.hist())
        self.assertIsNone(nxt["index"])
        self.assertEqual(len(nxt["held"]), 1)
        self.assertIsNotNone(nxt["held"][0]["release_at"])
        text = ts.hold_explanation(nxt["held"])
        self.assertIn("not a sign of weakness", text)
        self.assertIn("UTC", text)

    def test_item_withdrawn_after_build_is_skipped_and_never_recorded(self):
        state = self.started({"objectives": ["2.1"]}, 2, seed=1)
        first = BY_ID[state["items"][0]["id"]]
        self.bank([dataclasses.replace(q, retired=True) if q.question_id == first.question_id else q for q in BANK])
        self.assertEqual(ts.next_item(state)["index"], 1)
        self.assertEqual(ts.next_item(state)["withdrawn"], [first.question_id])
        with self.assertRaises(ts.SessionError):
            ts.answer_mcq(state, 0, 1, "sure")
        self.assertEqual(self.hist(), [])

    def test_invalid_answers_are_refused_and_nothing_saved(self):
        state = self.started({"objectives": ["2.2"]}, 2, seed=1)
        for args in ((0, 5, "sure"), (0, 1, None), (0, 1, "certain"), (9, 1, "sure"), (-1, 1, "sure")):
            with self.subTest(args=args), self.assertRaises((ValueError, ts.SessionError)):
                ts.answer_mcq(state, *args)
        self.assertEqual(self.hist(), [])
        self.assertEqual(ts.load_session("objective_test")["responses"], {})


# --------------------------------------------------------------------------- scoring and explanations

class ScoringTests(TempData):
    def test_scores_breakdowns_weak_concepts_and_full_review(self):
        state = self.started({"domains": ["1.0", "3.0"]}, 6, seed=11, mode="custom_quiz")
        plan = [BY_ID[it["id"]] for it in state["items"]]
        outcomes = [True, False, True, False, True]  # the sixth item stays unanswered
        for i, ok in enumerate(outcomes):
            q = plan[i]
            state, fb, created = ts.answer_mcq(state, i, q.correct_answer if ok else q.correct_answer % 4 + 1, "sure")
            self.assertTrue(created)
            self.assertEqual(fb["correct"], ok)
            self.assertEqual(len(fb["option_explanations"]), len(q.options))
        r = gate.session_review(state)  # round 6: displayable review rows only through the reveal gate
        self.assertEqual((r["overall"]["answered"], r["overall"]["correct"], r["overall"]["planned"]), (5, 3, 6))
        self.assertEqual(r["overall"]["accuracy"], 60.0)
        for i, q in enumerate(plan[:5]):
            self.assertGreaterEqual(r["by_domain"][q.domain]["answered"], 1)
            self.assertGreaterEqual(r["by_objective"][q.objective_id]["answered"], 1)
        self.assertEqual(sum(v["answered"] for v in r["by_concept"].values()), 5)
        self.assertEqual(sum(v["answered"] for v in r["by_domain"].values()), 5)
        missed = {plan[1].concept_id, plan[3].concept_id}
        self.assertTrue(missed <= {w["concept_id"] for w in r["weak_concepts"]})
        self.assertTrue(all(w["sure_but_wrong"] for w in r["weak_concepts"] if w["concept_id"] in missed))
        self.assertEqual(len(r["review"]), 6, "every item is in the review, answered or not")
        for row, q in zip(r["review"], plan):
            self.assertEqual(row["correct_answer"], q.correct_answer)
            self.assertEqual(row["option_explanations"], list(q.option_explanations))
            self.assertEqual(len(row["option_explanations"]), len(row["options"]))
            self.assertTrue(row["every_option_explained"])
            self.assertEqual(row["explanation"], q.explanation)
            self.assertEqual(row["selection_explanation"], q.selection_explanation or None)
        self.assertFalse(r["review"][5]["answered"])
        self.assertIsNone(r["review"][5]["correct"], "an unanswered item is neither right nor wrong")

    def test_best_most_explanation_is_included(self):
        q = next(q for q in BANK if ts.eligible_mcq(q) and q.selection_explanation)
        row = gate._content_row(q, q.correct_answer, "sure")
        self.assertEqual(row["selection_explanation"], q.selection_explanation)
        self.assertTrue(row["correct"])

    def test_pbq_items_are_graded_recorded_and_scored(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        p = ts.load_pbqs()[state["items"][i]["id"]]
        with self.assertRaises(ts.SessionError):
            ts.answer_pbq(state, i, {}, "sure")  # blank: never graded or saved
        from security_plus_engine import pbq as pbq_engine
        task = pbq_engine.public_view(p)["tasks"][0]
        response = {task["task_id"]: self._some_answer(task)}
        state, result, created = ts.answer_pbq(state, i, response, "unsure")
        self.assertTrue(created)
        state, again, created2 = ts.answer_pbq(state, i, response, "unsure")
        self.assertFalse(created2)
        rows = ws.read_pbq_history()
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["pbq_id"], rows[0]["mode"], rows[0]["attempt_id"]),
                         (p["pbq_id"], "practice", state["items"][i]["attempt_id"]))
        r = ts.score_session(state)
        self.assertEqual((r["pbq"]["items"], r["pbq"]["answered"]), (1, 1))
        self.assertEqual(r["pbq"]["points"], result["score"])

    @staticmethod
    def _some_answer(task):
        kind = task["kind"]
        if kind == "match":
            return {it["id"]: task["choices"][0]["id"] for it in task["items"]}
        if kind == "multi_select":
            return [task["choices"][0]["id"]]
        if kind == "order":
            return [it["id"] for it in task["items"]]
        if kind == "numeric":
            return {f["id"]: "1" for f in task["fields"]}
        return [{"action": task["columns"]["action"][0], **{f: task["columns"][f][0] for f in task["match_fields"]}}]

    def test_mock_review_explains_every_option_and_lists_weak_concepts(self):
        q1, q2 = items_of("3.1")[:2]
        # rows shaped like mock_exam.score_session rows (shown fingerprint, objective and concept: CDX5-01)
        meta = lambda q: {"content_fingerprint": evidence.content_fingerprint(q),  # noqa: E731
                          "objective_id": q.objective_id, "concept_id": q.concept_id}
        result = {"items": [{"kind": "mcq", "id": q1.question_id, "answered": True, "correct": False,
                             "chosen": q1.correct_answer % 4 + 1, "confidence": "sure", **meta(q1)},
                            {"kind": "mcq", "id": q2.question_id, "answered": False, "correct": False,
                             "chosen": None, "confidence": None, **meta(q2)}, {"kind": "pbq", "id": "PBQ-0001"}]}
        out = gate.mock_review(result)
        # round 6 (MODES6-03, intended change): the review also lists PBQs; MCQ rows are checked here, and the PBQ row
        # (no saved input in this synthetic record) is present but withheld
        mcq_rows = [r for r in out["review"] if r["kind"] == "mcq"]
        self.assertEqual([r["id"] for r in mcq_rows], [q1.question_id, q2.question_id])
        self.assertTrue(all(len(r["option_explanations"]) == len(r["options"]) for r in mcq_rows))
        self.assertEqual([r["id"] for r in out["review"] if r["kind"] == "pbq"], ["PBQ-0001"])
        self.assertEqual([w["concept_id"] for w in out["weak_concepts"]], [q1.concept_id])
        self.assertEqual(out["weak_concepts"][0]["sure_but_wrong"], 1)


# --------------------------------------------------------------------------- persistence

class PersistenceTests(TempData):
    def test_resume_after_restart(self):
        state = self.started({"objectives": ["3.2"]}, 4, seed=21)
        state, _, _ = ts.answer_mcq(state, 0, 1, "unsure")
        import importlib
        fresh = importlib.reload(ts)  # a restart: nothing kept in memory
        try:
            loaded = fresh.load_session("objective_test")
            self.assertEqual(loaded["session_id"], state["session_id"])
            self.assertEqual([i["id"] for i in loaded["items"]], [i["id"] for i in state["items"]])
            self.assertEqual(set(loaded["responses"]), {"0"})
            self.assertEqual(fresh.next_item(loaded)["index"], 1)
        finally:
            importlib.reload(fresh)

    def test_one_in_progress_session_per_mode(self):
        self.started({"objectives": ["1.1"]}, 3, seed=1)
        plan = ts.build_session({"objectives": ["1.2"]}, 3, seed=1, mode="objective_test")
        with self.assertRaisesRegex(ts.SessionError, "already in progress"):
            ts.start_session(plan)
        other = ts.build_session({"domains": ["2.0"]}, 3, seed=1, mode="domain_test")
        ts.start_session(other)  # another mode is independent
        replaced = ts.start_session(plan, replace=True)
        self.assertEqual(ts.load_session("objective_test")["session_id"], replaced["session_id"])
        self.assertEqual(ts.load_session("domain_test")["status"], "in_progress")

    def test_answers_recorded_once_even_concurrently(self):
        state = self.started({"objectives": ["4.1"]}, 2, seed=2)
        errors = []

        def go():
            try:
                ts.answer_mcq(state, 0, 2, "sure")
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)
        threads = [threading.Thread(target=go) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(len(self.hist()), 1)
        self.assertEqual(len(ts.load_session("objective_test")["responses"]), 1)
        _, _, created = ts.answer_mcq(ts.load_session("objective_test"), 0, 3, "guess")
        self.assertFalse(created)
        self.assertEqual(len(self.hist()), 1, "a second answer to the same item is never recorded")

    def test_replaced_or_abandoned_session_refuses_answers(self):
        state = self.started({"objectives": ["4.2"]}, 2, seed=3)
        ts.abandon_session("objective_test", state["session_id"])
        with self.assertRaises(ts.SessionError):
            ts.answer_mcq(state, 0, 1, "sure")
        self.assertEqual(ts.load_session("objective_test")["status"], "abandoned")
        new = self.started({"objectives": ["4.2"]}, 2, seed=4)
        with self.assertRaises(ts.SessionError):
            ts.answer_mcq({**state, "status": "in_progress"}, 0, 1, "sure")  # the old id is no longer saved
        self.assertEqual(ts.load_session("objective_test")["session_id"], new["session_id"])

    def test_malformed_file_is_never_overwritten(self):
        for text in ("{not json", "[]", json.dumps({"schema": 1, "sessions": {"objective_test": {"mode": "x"}}})):
            with self.subTest(text=text):
                ts.sessions_path().unlink(missing_ok=True)
                plan = ts.build_session({"objectives": ["1.1"]}, 2, seed=1, mode="objective_test")
                ts.sessions_path().write_text(text)
                with self.assertRaises(ts.SessionError):
                    ts.load_session("objective_test")
                with self.assertRaises(ts.SessionError):  # repair round 1: building also fails closed
                    ts.build_session({"objectives": ["1.1"]}, 2, seed=1, mode="objective_test")
                with self.assertRaises(ts.SessionError):
                    ts.start_session(plan)
                self.assertEqual(ts.sessions_path().read_text(), text)

    def test_file_mode_private_when_new_and_preserved_when_existing(self):
        state = self.started({"objectives": ["1.4"]}, 2, seed=5)
        path = ts.sessions_path()
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        path.chmod(0o640)
        ts.answer_mcq(state, 0, 1, "sure")
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640, "the atomic replace keeps the existing mode")
        self.assertEqual(sorted(p.name for p in self.dir.iterdir() if p.suffix == ".tmp"), [])

    def test_viewing_never_writes(self):
        self.assertIsNone(ts.load_session("custom_quiz"))
        ts.build_session("all", 10, seed=1)
        ts.load_sequential()
        ts.sequential_next("1.1")
        self.assertEqual([p.name for p in self.dir.iterdir() if not p.name.startswith(".")], [])


# --------------------------------------------------------------------------- mastery and exposure accounting

class AccountingTests(TempData):
    def test_attempt_goes_through_the_shared_writer_with_version_and_session(self):
        state = self.started({"objectives": ["5.1"]}, 2, seed=31, mode="domain_test")
        q = BY_ID[state["items"][0]["id"]]
        with patch.object(ws, "record_attempt", wraps=ws.record_attempt) as spy:
            ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertEqual(spy.call_count, 1)
        row = self.hist()[0]
        self.assertEqual((row["question_id"], row["attempt_id"], row["source"], row["session_id"]),
                         (q.question_id, state["items"][0]["attempt_id"], "domain_test", state["session_id"]))
        self.assertEqual(row["content_fingerprint"], evidence.content_fingerprint(q))
        self.assertNotIn("provisional", row)

    def test_answered_items_are_marked_seen(self):
        state = self.started({"objectives": ["5.2"]}, 3, seed=32)
        for i in range(3):
            state, _, _ = ts.answer_mcq(state, i, 1, "unsure")
        ids = {it["id"] for it in state["items"]}
        exposures = ws.evidence_context(self.hist(), datetime.now(timezone.utc)).exposures
        self.assertTrue(ids <= set(exposures))
        later = ts.build_session({"objectives": ["5.2"]}, ts.MAX_COUNT, seed=33)
        for it in later["items"]:
            self.assertEqual(it["unseen"], it["id"] not in ids)

    def test_repeat_in_a_later_session_is_not_evidence(self):
        q = items_of("5.3")[0]
        self.bank([q])
        first = self.started({"objectives": ["5.3"]}, 1, seed=1)
        ts.answer_mcq(first, 0, q.correct_answer % 4 + 1, "sure")  # miss: the key is revealed
        ts.finish_session("objective_test", first["session_id"])
        second = self.started({"objectives": ["5.3"]}, 1, seed=2)
        self.assertFalse(second["items"][0]["unseen"])
        self.assertIn("not mastery evidence", second["repeat_note"])
        ts.answer_mcq(second, 0, q.correct_answer, "sure")
        rows = self.hist()
        self.assertEqual(len(rows), 2)
        ctx = ws.evidence_context(rows, datetime.now(timezone.utc))
        self.assertEqual(ctx.verdict(rows[1]).blocker, "revealed_repeat")
        state = ws.concept_mastery(BANK, rows, (), datetime.now(timezone.utc)).get(q.concept_id) or {}
        self.assertNotEqual(state.get(mastery.dimension_for(q, mastery.load_policy()), {}).get("level"), "demonstrated")

    def test_pre_revision_and_provisional_attempts_stay_exposure_only(self):
        revisions = evidence.load_content_revisions()
        qid = next(i for i, rows in sorted(revisions.items()) if any(r["invalidates_prior_evidence"] for r in rows)
                   and i in BY_ID and ts.eligible_mcq(BY_ID[i]))
        q = BY_ID[qid]
        old = min(r["revised_at"] for r in revisions[qid] if r["invalidates_prior_evidence"])
        # OQ-1 owner decision 2026-11-11: the documented old version (an unknown fingerprint is now unverified_version)
        prev = next(r["previous_fingerprint"] for r in revisions[qid] if r["invalidates_prior_evidence"])
        rows = [att(q, at=old - timedelta(days=30), content_fingerprint=prev)]
        ctx = ws.evidence_context(rows, datetime.now(timezone.utc))
        self.assertEqual(ctx.verdict(rows[0]).blocker, "superseded_version")
        plan = ts.build_session({"objectives": [q.objective_id]}, ts.MAX_COUNT, history=rows, seed=1)
        served = {it["id"]: it for it in plan["items"]}
        if qid in served:
            self.assertFalse(served[qid]["unseen"], "a pre-revision attempt still marks the item as seen")
        prov = [att(items_of("2.3")[0], provisional=True)]
        ctx = ws.evidence_context(prov, datetime.now(timezone.utc))
        self.assertEqual(ctx.verdict(prov[0]).blocker, "provisional")

    def test_no_premature_mastery_from_one_session(self):
        state = self.started({"objectives": ["2.4"]}, 12, seed=34)
        for i, it in enumerate(state["items"]):
            state, _, _ = ts.answer_mcq(state, i, BY_ID[it["id"]].correct_answer, "sure")
        levels = ws.concept_mastery(BANK, self.hist(), (), datetime.now(timezone.utc))
        demonstrated = [(cid, d) for cid, row in levels.items() for d in mastery.CORE
                        if row[d]["level"] == "demonstrated" and row[d].get("basis") != "implied"]
        self.assertEqual(demonstrated, [], "one sitting can never demonstrate a dimension (spacing rule)")


# --------------------------------------------------------------------------- Sequential Learning

class SequentialTests(TempData):
    def answer_current(self, objective, correct=True, confidence="sure"):
        step = ts.sequential_next(objective)
        self.assertEqual(step["kind"], "question", step)
        served = step if step.get("attempt_id") else ts.sequential_serve(objective, step)
        q = BY_ID[served["question_id"]]
        fb, note, created = ts.sequential_answer(objective, served["attempt_id"],
                                                 q.correct_answer if correct else q.correct_answer % 4 + 1, confidence)
        return q, served, fb, note

    def test_official_order(self):
        order = ts.objective_order()
        self.assertEqual((len(order), order[0], order[-1]), (28, "1.1", "5.6"))
        self.assertEqual(ts.load_sequential()["current"], "1.1")

    def test_lesson_first_then_levels_in_order_by_reviewed_level(self):
        self.assertEqual(ts.sequential_next("1.1")["kind"], "lesson")
        ts.sequential_mark_lesson("1.1")
        seen_levels = []
        for _ in range(ts.LEVEL_TARGET * 4):
            q, served, fb, note = self.answer_current("1.1")
            self.assertEqual(evidence.cognitive_level(q), (served["level"], "evidence_level"))
            seen_levels.append(served["level"])
        self.assertEqual(seen_levels, [lv for lv in mastery.CORE for _ in range(ts.LEVEL_TARGET)])
        self.assertEqual(ts.sequential_next("1.1")["kind"], "complete")
        self.assertEqual(len(self.hist()), ts.LEVEL_TARGET * 4)
        self.assertEqual({r["source"] for r in self.hist()}, {"sequential_learning"})

    def test_wrong_answer_explains_every_option_then_serves_an_easier_item_of_the_concept(self):
        objective = next(o for o in ts.objective_order()
                         if any(level(q) == "understanding" and any(level(r) == "foundational" and r.concept_id == q.concept_id
                                                                    for r in items_of(o)) for q in items_of(o)))
        ts.sequential_mark_lesson(objective)
        for _ in range(ts.LEVEL_TARGET):
            self.answer_current(objective)
        doc = ts.load_sequential()
        self.assertEqual(ts.objective_state(doc, objective)["level"], "understanding")
        # steer the next understanding item to a concept that has a foundational sibling
        target = next(q for q in items_of(objective) if level(q) == "understanding" and q.question_id not in
                      {r["question_id"] for r in self.hist()} and any(
                          level(r) == "foundational" and r.concept_id == q.concept_id and r.question_id not in
                          {h["question_id"] for h in self.hist()} for r in items_of(objective)))
        step = {"kind": "question", "question_id": target.question_id, "role": "progression",
                "level": "understanding", "concept_id": target.concept_id}
        served = ts.sequential_serve(objective, step)
        fb, note, _ = ts.sequential_answer(objective, served["attempt_id"], target.correct_answer % 4 + 1, "sure")
        self.assertFalse(fb["correct"])
        self.assertEqual(len(fb["option_explanations"]), len(target.options))
        self.assertIn("easier item", note)
        nxt = ts.sequential_next(objective)
        self.assertEqual((nxt["kind"], nxt["role"], nxt["concept_id"]), ("question", "remediation", target.concept_id))
        self.assertEqual(nxt["level"], "foundational")
        self.assertNotEqual(nxt["question_id"], target.question_id)
        q, served, fb, note = self.answer_current(objective)
        self.assertEqual(served["role"], "remediation")
        self.assertIn("back to the understanding level", note)
        row = ts.objective_state(ts.load_sequential(), objective)
        self.assertEqual((row["level"], row["correct_at_level"], row["pending_remediation"]), ("understanding", 0, None))

    def test_guess_correct_does_not_advance(self):
        ts.sequential_mark_lesson("2.1")
        _, _, _, note = self.answer_current("2.1", correct=True, confidence="guess")
        self.assertIn("guess", note)
        self.assertEqual(ts.objective_state(ts.load_sequential(), "2.1")["correct_at_level"], 0)

    def test_served_item_resumes_after_restart_and_is_recorded_once(self):
        ts.sequential_mark_lesson("3.3")
        step = ts.sequential_next("3.3")
        served = ts.sequential_serve("3.3", step)
        again = ts.sequential_next("3.3")  # a refresh / restart reads the same item back
        self.assertEqual((again["question_id"], again["attempt_id"]), (served["question_id"], served["attempt_id"]))
        q = BY_ID[served["question_id"]]
        ts.sequential_answer("3.3", served["attempt_id"], q.correct_answer, "sure")
        with self.assertRaises(ts.SessionError):
            ts.sequential_answer("3.3", served["attempt_id"], q.correct_answer, "sure")
        self.assertEqual(len(self.hist()), 1)

    def test_revisit_and_skip_ahead(self):
        ts.sequential_mark_lesson("1.1")
        ts.sequential_goto("4.7")
        self.assertEqual(ts.load_sequential()["current"], "4.7")
        ts.sequential_goto("1.1")
        self.assertTrue(ts.objective_state(ts.load_sequential(), "1.1")["lesson_read"], "each objective keeps its state")
        with self.assertRaises(ts.SessionError):
            ts.sequential_goto("9.9")
        ts.sequential_skip_level("1.1")
        self.assertEqual(ts.objective_state(ts.load_sequential(), "1.1")["level"], "understanding")

    def test_all_held_at_a_level_is_explained(self):
        a, b = sibling_pair()
        self.bank([a, b])
        objective = a.objective_id
        ts.sequential_mark_lesson(objective)
        doc_level = level(a)
        while ts.objective_state(ts.load_sequential(), objective)["level"] != doc_level:
            ts.sequential_skip_level(objective)
        self.write_hist([att(a, at=NOW - timedelta(hours=1))])
        step = ts.sequential_next(objective)
        self.assertEqual(step["kind"], "hold")
        self.assertEqual([h["id"] for h in step["held"]], [b.question_id])
        self.assertIn("not a sign of weakness", step["explanation"])
        release = datetime.fromisoformat(step["held"][0]["release_at"])
        self.assertAlmostEqual((release - NOW).total_seconds(), 11 * 3600, delta=120)

    def test_exhausted_level_is_reported(self):
        q = items_of("5.4")[0]
        self.bank([q])
        ts.sequential_mark_lesson("5.4")
        while ts.objective_state(ts.load_sequential(), "5.4")["level"] != level(q):
            ts.sequential_skip_level("5.4")
        self.write_hist([att(q, correct=False, at=NOW - timedelta(days=1))])
        step = ts.sequential_next("5.4")
        self.assertEqual(step["kind"], "exhausted")
        self.assertIn("would not add evidence", step["explanation"])

    def test_malformed_progress_file_fails_closed(self):
        ts.sequential_path().write_text(json.dumps({"schema": 1, "objectives": {"1.1": {"level": "expert"}}}))
        with self.assertRaises(ts.SessionError):
            ts.load_sequential()
        with self.assertRaises(ts.SessionError):
            ts.sequential_goto("1.2")
        self.assertIn("expert", ts.sequential_path().read_text())


if __name__ == "__main__":
    unittest.main()
