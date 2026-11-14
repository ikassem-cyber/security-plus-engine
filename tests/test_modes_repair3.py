"""Regression tests for the Codex modes audit, repair round 3 (docs/completion/codex/modes3-result.md), written
for the CLASS of each finding:
  (a) results, scores, weaknesses and every review entrypoint are derived from what was SAVED (verdict, objective/
      domain/concept, shown fingerprint), never recomputed against the live bank; revised/removed items are marked;
  (b) one strict schema validator covers every persisted field (sessions, Sequential rows, pending exposure rows):
      SessionError and the file untouched.
Real temporary files; learner data is never touched. Each test fails on the round-2 code.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import ast
import copy
import dataclasses
import json
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from security_plus_engine import evidence, reveal_gate as gate, main as engine, test_sessions as ts, web_service as ws
from tests.test_test_sessions import BANK, TempData, items_of

ROOT = Path(__file__).resolve().parents[1]
WEB_APP = ROOT / "src" / "security_plus_engine" / "web_app.py"


def now():
    return datetime.now(timezone.utc)


def without_ids(rows):
    return {k: v for k, v in rows.items()}


class SavedResults01Tests(TempData):
    def two_answers(self):
        qs = [items_of("1.1")[0], items_of("1.2")[0]]
        self.bank(qs)
        state = self.started("all", 2, seed=1, mode="mixed_practice")
        for i, it in enumerate(state["items"]):
            q = ws.questions_by_id()[it["id"]]
            state, _, _ = ts.answer_mcq(state, i, q.correct_answer if i else q.correct_answer % 4 + 1, "sure")
        return state

    def test_codex_reproduction_removed_item_keeps_saved_scores_and_weakness(self):
        state = self.two_answers()
        before = gate.session_review(state)  # round 6: content only through the gate
        self.bank([ws.questions_by_id()[state["items"][1]["id"]]])  # the missed item is removed from the bank
        after = gate.session_review(state)
        for key in ("overall", "by_domain", "by_objective", "by_concept", "weak_concepts", "pbq"):
            self.assertEqual(after[key], before[key], f"{key} changed when the bank changed")
        row = after["review"][0]
        self.assertEqual((row["withheld"], row["answered"], row["correct"], row["chosen"]),
                         ("removed", True, False, state["responses"]["0"]["answer"]))
        self.assertNotIn("options", row)
        self.assertNotIn("correct_answer", row)
        self.assertEqual(after["withheld"], 1)

    def test_revised_items_keep_scores_and_are_marked_answered_or_not(self):
        q1, q2 = items_of("2.1")[:2]
        self.bank([q1, q2])
        state = self.started({"objectives": ["2.1"]}, 2, seed=1)
        first = ws.questions_by_id()[state["items"][0]["id"]]
        state, _, _ = ts.answer_mcq(state, 0, first.correct_answer, "sure")
        before = gate.session_review(state)  # round 6: content only through the gate
        self.bank([dataclasses.replace(q, correct_answer=q.correct_answer % 4 + 1) for q in (q1, q2)])
        after = gate.session_review(state)
        self.assertEqual(after["overall"], before["overall"])
        self.assertEqual([r["withheld"] for r in after["review"]], ["revised", "revised"])
        self.assertTrue(after["review"][0]["correct"], "the saved verdict, not a regrade")
        self.assertIsNone(after["review"][1]["correct"])
        self.assertFalse(any("correct_answer" in r for r in after["review"]))

    def test_re_answer_path_never_regrades_a_revised_item(self):
        q = items_of("2.2")[0]
        self.bank([q])
        state = self.started({"objectives": ["2.2"]}, 1, seed=1)
        state, _, _ = ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.bank([dataclasses.replace(q, correct_answer=q.correct_answer % 4 + 1)])
        with self.assertRaisesRegex(ts.SessionError, "saved result stands"):
            ts.answer_mcq(state, 0, q.correct_answer, "sure")

    def test_mock_review_and_missed_list_use_saved_rows(self):
        q1, q2 = items_of("3.1")[:2]
        rows = [{"kind": "mcq", "id": q.question_id, "answered": True, "correct": False,
                 "chosen": q.correct_answer % 4 + 1, "confidence": "sure", "objective_id": q.objective_id,
                 "concept_id": q.concept_id, "content_fingerprint": evidence.content_fingerprint(q)} for q in (q1, q2)]
        result = {"items": rows}
        before = gate.mock_review(result)
        with patch.object(engine, "QUESTIONS", [dataclasses.replace(q1, correct_answer=q1.correct_answer % 4 + 1)]):
            after = gate.mock_review(result)
        self.assertEqual(after["weak_concepts"], before["weak_concepts"], "weakness from saved rows only")
        self.assertEqual([r["withheld"] for r in after["missed"]], ["revised", "removed"])
        self.assertFalse(any("correct_answer" in r for r in after["missed"]))

    def test_codex_reproduction_mock_page_missed_items_section(self):
        """Codex's AST extraction of the real page_mock with a recording st stand-in (no browser, no files)."""
        q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
        revised = dataclasses.replace(q, correct_answer=q.correct_answer % 4 + 1)
        row = {"kind": "mcq", "id": q.question_id, "answered": True, "correct": False,
               "chosen": revised.correct_answer, "confidence": "sure",
               "content_fingerprint": evidence.content_fingerprint(q), "objective_id": q.objective_id,
               "concept_id": q.concept_id}
        result = {k: {} for k in ["overall", "mcq", "pbq", "unseen", "repeated", "by_domain"]}
        result.update(overall={"percent": 0}, minutes_used=1, duration_minutes=90, scoring_note="synthetic",
                      items=[row])
        texts = []
        st = SimpleNamespace(session_state={"mock_result": result}, header=lambda *a: None,
                             caption=lambda *a: None, subheader=lambda *a: None, table=lambda *a: None,
                             expander=lambda *a, **k: nullcontext(), markdown=lambda t: texts.append(t),
                             button=lambda *a, **k: False, warning=lambda *a: None)
        node = next(n for n in ast.parse(WEB_APP.read_text()).body
                    if isinstance(n, ast.FunctionDef) and n.name == "page_mock")
        # round 5: page_mock's own dependencies (the reveal gate helper and the missed-row renderer) come with it
        deps = [d for d in ast.parse(WEB_APP.read_text()).body
                if isinstance(d, ast.FunctionDef) and d.name in ("revealed", "show_missed_row")]
        ns = dict(st=st, ts=ts, ws=ws, MOCK_MODE_NOTE="", percent_cell=str, score_cell=str,
                  score_row=lambda *a: {}, show_review_row=lambda *a: None)
        from security_plus_engine import reveal_gate
        ns.update(gate=reveal_gate, MARK_CORRECT="[Correct]", MARK_WRONG="[Wrong]")
        exec(compile(ast.Module(body=[node] + deps, type_ignores=[]), str(WEB_APP), "exec"), ns)
        with patch.object(engine, "QUESTIONS", [revised]):
            ns["page_mock"]()
        current_key = f"answer {revised.correct_answer}: {revised.options[revised.correct_answer - 1]}"
        self.assertFalse(any(current_key in t for t in texts), "the revised key is never shown as the answer")
        self.assertTrue(any("revised" in t.lower() for t in texts), "the revision is labelled")

    def test_no_result_path_reads_the_live_bank(self):
        """Structural guard for the class: the result/review code of the mock page and of the fixed-form results
        never index the live bank; they go through test_sessions.mock_review / score_session (review_entry)."""
        src = WEB_APP.read_text()
        mock_results = src[src.index('if "mock_result" in st.session_state:'):src.index("state = ws.load_mock_progress")]
        session_results = src[src.index("def _session_results"):src.index("def page_sequential")]
        for name, block in (("mock results", mock_results), ("session results", session_results)):
            for forbidden in ("by_id[", "questions_by_id()", ".correct_answer", "q.explanation", "q.options"):
                self.assertNotIn(forbidden, block, f"{name} reads the live bank via {forbidden!r}")
        self.assertIn('extra["missed"]', mock_results)


class Schema03Tests(TempData):
    def saved_documents(self):
        """A real sessions file (in-progress session with an answer, a shown item, a pending row) and a real
        Sequential file (served current item, log, pending row)."""
        state = self.started({"objectives": ["4.1"]}, 3, seed=1, mode="objective_test")
        state = ts.mark_shown(state, 0)
        q = ws.questions_by_id()[state["items"][0]["id"]]
        ts.answer_mcq(state, 0, q.correct_answer, "sure")
        ts.mark_shown(ts.load_session("objective_test"), 1)
        other = self.started({"objectives": ["4.2"]}, 2, seed=2, mode="domain_test")
        ts.mark_shown(other, 0)
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("offline")):
            try:
                ts.abandon_session("domain_test", other["session_id"])
            except ws.HistoryError:
                pass
        ts.sequential_mark_lesson("1.1")
        cur = ts.sequential_serve("1.1", ts.sequential_next("1.1"))
        q = ws.questions_by_id()[cur["question_id"]]
        ts.sequential_answer("1.1", cur["attempt_id"], q.correct_answer % 4 + 1, "sure")
        ts.sequential_serve("1.1", ts.sequential_next("1.1"))
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("offline")):
            try:
                ts.sequential_restart("1.1")
            except ws.HistoryError:
                pass
        ts.sequential_mark_lesson("1.2")
        ts.sequential_serve("1.2", ts.sequential_next("1.2"))
        sessions = json.loads(ts.sessions_path().read_text())
        sequential = json.loads(ts.sequential_path().read_text())
        self.assertTrue(sessions["pending_exposures"] and sequential["pending_exposures"])
        return sessions, sequential

    @staticmethod
    def leaves(value, path=()):
        free_form = {"result", "shortfall", "sampling_deviation", "scope"}  # free-form JSON by design
        if isinstance(value, dict):
            for k, v in value.items():
                if k in free_form:
                    continue
                yield from Schema03Tests.leaves(v, path + (k,))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                yield from Schema03Tests.leaves(v, path + (i,))
        else:
            yield path

    @staticmethod
    def set_path(doc, path, value):
        target = doc
        for p in path[:-1]:
            target = target[p]
        target[path[-1]] = value

    def assert_every_leaf_is_checked(self, doc, path, load):
        paths = list(self.leaves(doc))
        self.assertGreater(len(paths), 20)  # the fixture documents are rich (sessions ~100, Sequential 30 leaves)
        for leaf in paths:
            with self.subTest(path=leaf):
                bad = copy.deepcopy(doc)
                self.set_path(bad, leaf, [[]])  # an unhashable value no persisted leaf accepts
                path.write_text(json.dumps(bad))
                before = path.read_bytes()
                with self.assertRaises(ts.SessionError):
                    load()
                self.assertEqual(path.read_bytes(), before)

    def test_every_persisted_session_field_is_validated(self):
        sessions, _ = self.saved_documents()
        self.assert_every_leaf_is_checked(sessions, ts.sessions_path(), lambda: ts.load_session("objective_test"))

    def test_every_persisted_sequential_field_is_validated(self):
        _, sequential = self.saved_documents()
        self.assert_every_leaf_is_checked(sequential, ts.sequential_path(), ts.load_sequential)

    def test_codex_reproduction_malformed_pending_sitting(self):
        row = {"record_type": "exposure", "exposure_id": "x", "item_id": "Q0001", "kind": "mcq",
               "context": "objective_test_review", "timestamp": now().isoformat(), "sitting": []}
        ts.sessions_path().write_text(json.dumps({"schema": 1, "sessions": {}, "pending_exposures": [row]}))
        before = ts.sessions_path().read_bytes()
        with self.assertRaises(ts.SessionError):
            ts._read_doc(ts.sessions_path(), "sessions")
        with self.assertRaises(ts.SessionError):
            ts.score_session({"session_id": "synthetic"})
        with self.assertRaises(ts.SessionError):
            ts.flush_all_pending()
        self.assertEqual(ts.sessions_path().read_bytes(), before)

    def test_unknown_fields_are_refused_and_invalid_documents_never_written(self):
        sessions, sequential = self.saved_documents()
        for path, doc, where in ((ts.sessions_path(), sessions, ("sessions", "objective_test")),
                                 (ts.sequential_path(), sequential, ("objectives", "1.2"))):
            for target in ((), where):
                with self.subTest(path=path.name, target=target):
                    bad = copy.deepcopy(doc)
                    node = bad
                    for p in target:
                        node = node[p]
                    node["surprise"] = 1
                    path.write_text(json.dumps(bad))
                    with self.assertRaises(ts.SessionError):
                        ts._read_doc(path, "sessions" if path == ts.sessions_path() else "objectives")
            path.write_text(json.dumps(doc))
        bad = copy.deepcopy(sessions)
        bad["sessions"]["objective_test"]["items"][0]["unseen"] = "maybe"
        before = ts.sessions_path().read_bytes()
        with self.assertRaises(ts.SessionError):
            ts._write_doc(ts.sessions_path(), bad)
        self.assertEqual(ts.sessions_path().read_bytes(), before)
