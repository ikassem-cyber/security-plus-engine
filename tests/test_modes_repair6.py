"""Regression tests for the Codex modes audit, repair round 6 (docs/completion/codex/modes6-result.md).
MODES6-01 Adaptive Session keeps the shown version and re-checks cached items; MODES6-02 open showings are listed
for the shared exposure layer and used by mock / Adaptive selection; MODES6-03 the mock review includes PBQ
solutions regraded at the shown version; MODES6-04 the service returns verdicts only and the gate refuses an
unfinished end-feedback review; MODES6-05 malformed mock recovery is handled; MODES6-06 the boundary never claims
"nothing was written" falsely. Real temporary files; learner data is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import ast
import dataclasses
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from security_plus_engine import evidence, main as engine, mock_exam, reveal_gate as gate, test_sessions as ts
from security_plus_engine import web_service as ws
from tests.test_test_sessions import BY_ID, ScoringTests, TempData, items_of

WEB_APP = Path(__file__).resolve().parents[1] / "src" / "security_plus_engine" / "web_app.py"
KEY_FIELDS = {"correct_answer", "option_explanations", "selection_explanation", "explanation", "options", "prompt"}


def now():
    return datetime.now(timezone.utc)


class Rerun(Exception):
    pass


class AdaptiveHarness:
    """The real page_adaptive (+ its helpers) with a recording st stand-in."""

    def __init__(self, state):
        self.displayed, self.rendered, self.texts = [], [], []
        say = lambda *a, **k: self.texts.extend(str(x) for x in a)  # noqa: E731
        self.st = SimpleNamespace(session_state={"adaptive": state}, header=say, caption=say, markdown=say, info=say,
                                  warning=say, success=say, error=say, button=lambda *a, **k: False,
                                  rerun=lambda: (_ for _ in ()).throw(Rerun()), stop=lambda: None)
        tree = ast.parse(WEB_APP.read_text())
        # cycle 8 (MODES7-03/05): the page's own helpers come with it (exposure recording, eligible pool, note)
        nodes = [n for n in tree.body if (isinstance(n, ast.FunctionDef)
                 and n.name in ("page_adaptive", "_adaptive_problem", "revealed", "_adaptive_pool", "_adaptive_leave"))
                 or (isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "ADAPTIVE_POOL_NOTE"
                                                        for t in n.targets))]
        self.ns = {"st": self.st, "ws": ws, "ts": ts, "gate": gate, "_now": now,
                   "load_history": ws.read_history, "load_pbq_history": ws.read_pbq_history,
                   "load_exposure_map": ws.exposure_map, "guarded": lambda fn, *a, **k: fn(*a, **k),
                   "question_header": lambda q: self.displayed.append(q.question_id),
                   "answer_form": lambda *a: None, "show_feedback": lambda fb: self.rendered.append(fb),
                   "show_hold_note": say}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(WEB_APP), "exec"), self.ns)

    def run(self, answer=None):
        self.ns["answer_form"] = (lambda *a: answer) if answer else (lambda *a: None)
        try:
            self.ns["page_adaptive"]()
        except Rerun:
            pass


def adaptive_state(q):
    return {"step": {"kind": "question", "question_id": q.question_id, "explanation": "synthetic step",
                     "source": {"source": "bank", "provisional": False}},
            "result": None, "attempt_id": "adaptive-a", "session_id": "adaptive-s", "objective": q.objective_id,
            "answered": 0, "next": None}


class Adaptive01Tests(TempData):
    def test_codex_reproduction_revised_key_is_refused_before_recording(self):
        q = items_of("1.1")[0]
        chosen = q.correct_answer % len(q.options) + 1
        h = AdaptiveHarness(adaptive_state(q))
        h.run()
        self.assertEqual(h.displayed, [q.question_id])
        revised = dataclasses.replace(q, correct_answer=chosen)
        with patch.object(engine, "QUESTIONS", [revised] + [x for x in engine.QUESTIONS if x.question_id != q.question_id]):
            h.run(answer=(chosen, "sure"))
        self.assertEqual(self.hist(), [], "an answer to a version other than the one shown is never recorded")
        self.assertTrue(any("revised" in t for t in h.texts))

    def test_cached_feedback_keeps_the_saved_verdict_and_withholds_a_revised_key(self):
        q = items_of("1.2")[0]
        wrong = q.correct_answer % len(q.options) + 1
        state = adaptive_state(q)
        h = AdaptiveHarness(state)
        h.run()
        h.run(answer=(wrong, "sure"))
        self.assertEqual(len(self.hist()), 1)
        self.assertFalse(self.hist()[0]["correct"])
        self.assertEqual((state["result"]["saved_correct"], state["result"]["fingerprint"]),
                         (False, evidence.content_fingerprint(q)))
        revised = dataclasses.replace(q, correct_answer=wrong)
        with patch.object(engine, "QUESTIONS", [revised] + [x for x in engine.QUESTIONS if x.question_id != q.question_id]):
            h.run()
        self.assertEqual(h.rendered[1:], [], "no feedback built from the revised version")
        self.assertTrue(any("[Wrong]" in t and "as recorded" in t for t in h.texts), "the saved verdict is shown")

    def test_retired_or_draft_cached_items_are_not_displayed(self):
        q = items_of("1.3")[0]
        for name, bad in (("retired", dataclasses.replace(q, retired=True)),
                          ("draft", dataclasses.replace(q, content_review={"status": "agent_draft"}))):
            with self.subTest(name):
                h = AdaptiveHarness(adaptive_state(q))
                with patch.object(engine, "QUESTIONS", [bad] + [x for x in engine.QUESTIONS
                                                                if x.question_id != q.question_id]):
                    h.run()
                    h.run(answer=(q.correct_answer, "sure"))
                self.assertEqual(h.displayed, [], f"a {name} item is never displayed in Adaptive Mastery")
                self.assertEqual(self.hist(), [])


class OpenShowings02Tests(TempData):
    def test_codex_reproduction_open_showing_is_listed_with_its_owner_and_used_for_selection(self):
        q = items_of("2.1")[0]
        self.bank([q])
        state = ts.start_session(ts.build_session("all", 1, seed=1, mode="objective_test"))
        state = ts.mark_shown(state, 0)
        rows = ts.open_showing_exposures()
        self.assertEqual([(r["item_id"], r["owner_attempt_id"]) for r in rows],
                         [(q.question_id, state["items"][0]["attempt_id"])])
        pure = ts.open_showing_exposures(json.loads(ts.sessions_path().read_text()), {"objectives": {}})
        self.assertEqual(pure, rows, "pure when the documents are passed")
        form = mock_exam.assemble_form([q], [], [], [], mock_exam.load_profile(), seed=1, total_items=1, pbq_count=0,
                                       exposure_ledger=ws.read_exposure_ledger() + ts.open_showing_ledger_rows())
        self.assertFalse(form["items"][0]["unseen"], "the mock does not label an open showing unseen")
        h = AdaptiveHarness(adaptive_state(q))
        h.run()
        self.assertEqual(h.displayed, [], "Adaptive Mastery does not serve an item open in another mode")
        self.assertTrue(any("open in another learning mode" in t for t in h.texts))

    def test_sequential_current_item_is_listed(self):
        ts.sequential_mark_lesson("2.2")
        cur = ts.sequential_serve("2.2", ts.sequential_next("2.2"))
        self.assertEqual([(r["item_id"], r["owner_attempt_id"]) for r in ts.open_showing_exposures()],
                         [(cur["question_id"], cur["attempt_id"])])


class MockPbq03Tests(TempData):
    def sitting(self):
        from security_plus_engine import pbq as pbq_engine
        profile = mock_exam.load_profile()
        form = mock_exam.assemble_form(engine.QUESTIONS, list(ts.load_pbqs().values()), [], [], profile, seed=42,
                                       total_items=10, pbq_count=1)
        responses = {}
        for i, it in enumerate(form["items"]):
            if it["kind"] == "pbq":
                task = pbq_engine.public_view(ts.load_pbqs()[it["id"]])["tasks"][0]
                responses[str(i)] = {task["task_id"]: ScoringTests._some_answer(task)}
        session = mock_exam.MockExamSession(form, now(), {int(k): v for k, v in responses.items()},
                                            {int(k): "sure" for k in responses})
        session.submit(now())
        result = mock_exam.score_session(session, ws.questions_by_id(), ts.load_pbqs(), profile)
        return form, responses, result

    def test_codex_reproduction_mock_review_includes_pbq_solutions(self):
        form, responses, result = self.sitting()
        record = ts.mock_display_record_with_inputs(result, form, responses)
        self.assertFalse(any("result" in r for r in record["items"]), "the kept record holds no solutions")
        review = gate.mock_review(record)
        pbq_rows = [r for r in review["review"] if r["kind"] == "pbq"]
        self.assertEqual(len(pbq_rows), 1)
        self.assertTrue(pbq_rows[0]["result"]["tasks"] and pbq_rows[0]["result"]["debrief"])
        self.assertIn(pbq_rows[0]["id"], {r["item_id"] for r in ws.read_exposure_ledger()})

    def test_revised_pbq_is_withheld(self):
        form, responses, result = self.sitting()
        record = ts.mock_display_record_with_inputs(result, form, responses)
        for row in record["pbq_inputs"].values():
            row["content_fingerprint"] = "sha256:0000000000000000"
        pbq_rows = [r for r in gate.mock_review(record)["review"] if r["kind"] == "pbq"]
        self.assertEqual(pbq_rows[0].get("withheld"), "revised")
        self.assertNotIn("result", pbq_rows[0])


class VerdictOnly04Tests(TempData):
    def test_codex_reproduction_score_session_returns_no_key_and_gate_refuses_unfinished_end_review(self):
        state = ts.start_session(ts.build_session("all", 1, seed=1, feedback="end"))
        rows = ts.score_session(state)["review"]
        self.assertFalse(any(k in r for r in rows for k in KEY_FIELDS), "verdicts only from the service")
        with self.assertRaisesRegex(ts.SessionError, "only when it is finished"):
            gate.session_review(state)
        self.assertEqual(ws.read_exposure_ledger(), [])
        ts.finish_session(state["mode"], state["session_id"])
        self.assertIn("correct_answer", gate.session_review(ts.load_session(state["mode"]))["review"][0])

    def test_mock_service_review_returns_no_key(self):
        q = items_of("3.1")[0]
        result = {"items": [{"kind": "mcq", "id": q.question_id, "answered": True, "correct": False, "chosen": 1,
                             "confidence": "sure", "objective_id": q.objective_id, "concept_id": q.concept_id,
                             "content_fingerprint": evidence.content_fingerprint(q)}]}
        refs = ts.mock_review(result)["review"]
        self.assertFalse(any(k in r for r in refs for k in KEY_FIELDS))


class MockRecovery05Tests(TempData):
    def test_codex_reproduction_malformed_mock_progress_is_handled(self):
        q = items_of("3.2")[0]
        for field in ("responses", "form.items"):
            with self.subTest(field):
                state = {"form": {"exam_code": "SY0-701", "seed": 1, "duration_minutes": 90,
                                  "items": [{"id": q.question_id, "kind": "mcq", "unseen": True}]},
                         "started_at": now().isoformat(), "responses": {}, "confidence": {}, "flagged": [],
                         "position": 0}
                if field == "responses":
                    state["responses"] = 1
                else:
                    state["form"]["items"] = 1
                path = ws.MOCK_PROGRESS_PATH
                raw = json.dumps(state)
                path.write_text(raw)
                with self.assertRaises(ws.HistoryError):
                    ws.load_mock_progress(path, question_ids={q.question_id}, pbq_ids=set())
                kept = [p for p in path.parent.iterdir() if p.name.startswith(path.name + ".corrupt-")]
                self.assertTrue(any(p.read_text() == raw for p in kept), "the malformed document is preserved")
                for p in kept:
                    p.unlink()
        ledger = ws.read_exposure_ledger()
        self.assertTrue(any(r["item_id"] == q.question_id for r in ledger), "the identifiable showing is kept")


class Boundary06Tests(TempData):
    def test_codex_reproduction_feedback_failure_happens_before_any_write(self):
        state = ts.start_session(ts.build_session("all", 1, seed=1))
        q = ws.questions_by_id()[state["items"][0]["id"]]
        with patch.object(ws, "feedback", side_effect=RuntimeError("feedback failure")):
            with self.assertRaisesRegex(ts.SessionError, "nothing was written") as raised:
                ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertFalse(raised.exception.wrote)
        self.assertEqual(self.hist(), [])
        self.assertEqual(ts.load_session(state["mode"])["responses"], {})
        self.assertEqual(ws.read_exposure_ledger(), [])

    def test_failure_after_writes_is_reported_as_such(self):
        state = ts.start_session(ts.build_session("all", 1, seed=1))
        q = ws.questions_by_id()[state["items"][0]["id"]]
        with patch.object(ts, "_update_session", side_effect=RuntimeError("late failure")):
            with self.assertRaises(ts.SessionError) as raised:
                ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertTrue(raised.exception.wrote)
        self.assertIn("already been saved", str(raised.exception))
        self.assertNotIn("nothing was written", str(raised.exception))
        self.assertEqual(len(self.hist()), 1)
