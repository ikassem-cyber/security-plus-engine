"""Regression tests for the Codex modes audit, repair round 4 (docs/completion/codex/modes4-result.md).

MODES4-02 (class): every place that reveals a key or explanation records a reveal-time exposure through the
existing ledger BEFORE the reveal (no credit), so the revealed-repeat rule measures from the reveal:
  fixed-form immediate feedback (MCQ and PBQ), the re-answer path, the end-of-session review (finish), every later
  results view, the mock results (full review and "Review missed items"), Sequential Learning feedback.
MODES4-01 (class): the schema is checked against what the consumers need. A property test mutates EVERY key at
every depth of real saved documents (free-form sections included) to every invalid shape and drives the real
consumers (load, score, review renderers, serving, answering): each run must end in SessionError with no history
or file write, or in a correct result; never another exception or a partial write.
Real temporary files; learner data is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import ast
import copy
import json
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from security_plus_engine import evidence, history, reveal_gate as gate, main as engine, test_sessions as ts, web_service as ws
from tests.test_test_sessions import BANK, BY_ID, TempData, items_of

ROOT = Path(__file__).resolve().parents[1]
WEB_APP = ROOT / "src" / "security_plus_engine" / "web_app.py"
OLD = timedelta(days=8)


def now():
    return datetime.now(timezone.utc)


class _Past(datetime):
    """ts.datetime replaced so session timestamps (and reveal rows written then) are 8 days old."""
    @classmethod
    def now(cls, tz=None):
        return datetime.now(tz) - OLD


def _renderer(name, recorder=None):
    """A web_app renderer extracted by AST and run against a permissive st stand-in (no Streamlit)."""
    texts = [] if recorder is None else recorder

    def say(*a, **k):
        texts.extend(str(x) for x in a)
    st = SimpleNamespace(markdown=say, caption=say, info=say, warning=say, error=say, subheader=say, success=say,
                         container=lambda *a, **k: nullcontext(), expander=lambda *a, **k: nullcontext())
    tree = ast.parse(WEB_APP.read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in (name, "show_pbq_result")]
    ns = {"st": st, "ws": ws, "MARK_CORRECT": "[Correct]", "MARK_WRONG": "[Wrong]", "MARK_PROBLEM": "[Problem]",
          "score_cell": str}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(WEB_APP), "exec"), ns)
    return ns[name]


class Reveal02Tests(TempData):
    def ledger(self, item=None):
        rows = ws.read_exposure_ledger()
        return [r for r in rows if item is None or r["item_id"] == item]

    def answer_old(self, state, index, correct=False):
        """Answer item `index` with an attempt timestamped 8 days ago (the Codex scenario)."""
        q = ws.questions_by_id()[state["items"][index]["id"]]
        real = ws.record_attempt
        with patch.object(ts, "datetime", _Past), \
                patch.object(ws, "record_attempt",
                             side_effect=lambda *a, **k: real(*a, **k, timestamp=(now() - OLD).isoformat())):
            state, _, _ = ts.answer_mcq(state, index, q.correct_answer if correct else q.correct_answer % 4 + 1,
                                        "sure")
        return state, q

    def immediate_repeat_blocker(self, q):
        self.bank([q])
        again = self.started({"objectives": [q.objective_id]}, 1, seed=9, mode="custom_quiz")
        ts.answer_mcq(again, 0, q.correct_answer, "sure")
        rows = self.hist()
        return ws.evidence_context(rows, now()).verdict(rows[-1]).blocker

    def test_codex_reproduction_end_review_reveal_blocks_the_immediate_repeat(self):
        q1, q2 = items_of("1.1")[0], items_of("1.2")[0]
        self.bank([q1, q2])
        with patch.object(ts, "datetime", _Past):
            state = ts.start_session(ts.build_session("all", 2, feedback="end", seed=1), accept_shortfall=True)
            state = ts.mark_shown(state, 0)
        state, q = self.answer_old(state, 0)
        self.assertEqual(self.ledger(q.question_id), [], "end feedback: nothing revealed at answer time")
        state = ts.finish_session(state["mode"], state["session_id"])
        self.assertTrue(self.ledger(q.question_id), "finishing reveals the answered key too")
        self.assertEqual(self.immediate_repeat_blocker(q), "revealed_repeat")
        rows = self.hist()
        self.assertIsNone(ws.evidence_context(rows, now()).verdict(rows[0]).blocker,
                          "the original (wrong) answer still counts at its own time")

    def test_later_results_view_is_a_new_reveal(self):
        q = items_of("1.3")[0]
        self.bank([q])
        with patch.object(ts, "datetime", _Past):
            state = ts.start_session(ts.build_session({"objectives": ["1.3"]}, 1, feedback="end", seed=1))
        state, _ = self.answer_old(state, 0)
        with patch.object(ts, "datetime", _Past):
            state = ts.finish_session(state["mode"], state["session_id"])  # finished (and revealed) 8 days ago
        ts.record_review_reveal(state)  # the results page is opened again today
        self.assertEqual(self.immediate_repeat_blocker(q), "revealed_repeat")

    def test_immediate_feedback_and_re_answer_record_reveals(self):
        q = items_of("1.4")[0]
        self.bank([q])
        state = self.started({"objectives": ["1.4"]}, 1, seed=1)
        state, _, _ = ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertEqual([r["context"] for r in self.ledger(q.question_id)], ["reveal_objective_test_immediate"])
        # the already-answered path shows the feedback again; round 5 (intended change): it goes through the reveal
        # gate like every render (one context per item, one row per minute), so a re-answer in a LATER minute must
        # add a new reveal row
        with patch.object(ts, "minute_bucket", return_value="20991231T2359"):
            ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertEqual(len(self.ledger(q.question_id)), 2, "the re-answer's reveal is recorded")
        rows = self.hist()
        self.assertTrue(all(datetime.fromisoformat(r["timestamp"]) >= datetime.fromisoformat(rows[0]["timestamp"])
                            for r in self.ledger(q.question_id)), "reveals are stamped after the answer")
        self.assertIsNone(ws.evidence_context(rows, now()).verdict(rows[0]).blocker)

    def test_end_feedback_answer_reveals_nothing_until_the_end(self):
        q = items_of("2.1")[0]
        self.bank([q, items_of("2.1")[1]])
        state = self.started({"objectives": ["2.1"]}, 2, feedback="end", seed=1)
        q = ws.questions_by_id()[state["items"][0]["id"]]
        state, _, _ = ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertEqual(self.ledger(), [])
        with self.assertRaises(ts.SessionError):
            ts.answer_mcq(state, 0, q.correct_answer, "sure")  # no feedback before the end in this mode
        self.assertEqual(self.ledger(), [])

    def test_pbq_immediate_feedback_records_a_reveal(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        from security_plus_engine import pbq as pbq_engine
        from tests.test_test_sessions import ScoringTests
        task = pbq_engine.public_view(ts.load_pbqs()[state["items"][i]["id"]])["tasks"][0]
        ts.answer_pbq(state, i, {task["task_id"]: ScoringTests._some_answer(task)}, "unsure")
        self.assertEqual([(r["kind"], r["context"]) for r in self.ledger(state["items"][i]["id"])],
                         [("pbq", "reveal_custom_quiz_immediate")])

    def test_sequential_feedback_records_a_reveal(self):
        ts.sequential_mark_lesson("3.1")
        cur = ts.sequential_serve("3.1", ts.sequential_next("3.1"))
        q = BY_ID[cur["question_id"]]
        ts.sequential_answer("3.1", cur["attempt_id"], q.correct_answer % 4 + 1, "sure")
        self.assertEqual([r["context"] for r in self.ledger(q.question_id)], ["reveal_sequential"])

    def test_mock_review_and_missed_list_record_reveals_before_display(self):
        q1, q2 = items_of("3.2")[:2]
        started = (now() - OLD).isoformat()
        rows = [{"kind": "mcq", "id": q.question_id, "answered": True, "correct": False, "chosen": q.correct_answer % 4 + 1,
                 "confidence": "sure", "objective_id": q.objective_id, "concept_id": q.concept_id,
                 "content_fingerprint": evidence.content_fingerprint(q)} for q in (q1, q2)]
        (self.dir / "mock_exam_history.json").write_text(json.dumps(
            [{"record_type": "mock_exam", "started_at": started, "seed": 1, "items": rows}]))
        result = {k: {} for k in ["mcq", "pbq", "unseen", "repeated", "by_domain"]}
        result.update(overall={"percent": 0}, minutes_used=1, duration_minutes=90, scoring_note="synthetic",
                      items=rows, started_at=started, seed=1)
        texts = []
        st = SimpleNamespace(session_state={"mock_result": result}, header=lambda *a: None, caption=lambda *a: None,
                             subheader=lambda *a: None, table=lambda *a: None, warning=lambda *a: None,
                             error=lambda *a: texts.append("ERROR"), stop=lambda: (_ for _ in ()).throw(SystemExit),
                             expander=lambda *a, **k: nullcontext(), markdown=lambda t: texts.append(t),
                             button=lambda *a, **k: False)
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
        ns["page_mock"]()
        self.assertTrue(any(f"answer {q1.correct_answer}" in t for t in texts), "the missed list was shown")
        for q in (q1, q2):
            self.assertIn("reveal_mock_review", {r["context"] for r in self.ledger(q.question_id)})
        self.assertEqual(self.immediate_repeat_blocker(q1), "revealed_repeat")
        # a failing ledger withholds every review section
        texts.clear()
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("offline")):
            with self.assertRaises(SystemExit):
                ns["page_mock"]()
        self.assertIn("ERROR", texts)
        self.assertFalse(any("answer " in t for t in texts))

    def test_failed_reveal_write_returns_no_feedback(self):
        q = items_of("4.1")[0]
        self.bank([q])
        state = self.started({"objectives": ["4.1"]}, 1, seed=1)
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("offline")):
            # round 6 (MODES6-06): the error says truthfully that the answer was saved; nothing is revealed
            with self.assertRaisesRegex(ts.SessionError, "answer was saved") as raised:
                ts.answer_mcq(state, 0, q.correct_answer, "sure")
        self.assertTrue(raised.exception.wrote)
        self.assertEqual(len(self.hist()), 1, "the answer itself stands")
        self.assertEqual(set(ts.load_session("objective_test")["responses"]), {"0"})


class Schema01Tests(TempData):
    def test_codex_reproduction_current_without_concept_is_refused_before_recording(self):
        ts.sequential_mark_lesson("1.1")
        served = ts.sequential_serve("1.1", ts.sequential_next("1.1"))
        doc = json.loads(ts.sequential_path().read_text())
        del doc["objectives"]["1.1"]["current"]["concept_id"]
        ts.sequential_path().write_text(json.dumps(doc))
        before = ts.sequential_path().read_bytes()
        with self.assertRaises(ts.SessionError):
            ts.load_sequential()
        q = BY_ID[served["question_id"]]
        with self.assertRaises(ts.SessionError):
            ts.sequential_answer("1.1", served["attempt_id"], q.correct_answer, "sure")
        self.assertEqual(self.hist(), [])
        self.assertEqual(ts.sequential_path().read_bytes(), before)

    def test_codex_reproduction_malformed_pbq_result_is_refused(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        from security_plus_engine import pbq as pbq_engine
        grade = pbq_engine.grade(ts.load_pbqs()[state["items"][i]["id"]], {})
        grade["tasks"] = []
        doc = json.loads(ts.sessions_path().read_text())
        doc["sessions"]["custom_quiz"]["responses"][str(i)] = {
            "confidence": "sure", "score": grade["score"], "max": grade["max"], "fraction": grade["fraction"],
            "timestamp": now().isoformat(), "result": grade}
        ts.sessions_path().write_text(json.dumps(doc))
        with self.assertRaises(ts.SessionError):
            ts.load_session("custom_quiz")

    def test_inconsistent_saved_verdict_is_refused(self):
        q = items_of("4.2")[0]
        self.bank([q])
        state = self.started({"objectives": ["4.2"]}, 1, seed=1)
        ts.answer_mcq(state, 0, q.correct_answer % 4 + 1, "sure")
        doc = json.loads(ts.sessions_path().read_text())
        doc["sessions"]["objective_test"]["responses"]["0"]["correct"] = True  # a wrong answer marked right
        ts.sessions_path().write_text(json.dumps(doc))
        with self.assertRaisesRegex(ts.SessionError, "verdict does not match"):
            ts.load_session("objective_test")


INVALID = (("<delete>",), None, [], {}, "", "x", -1, 10 ** 6, True, 1.5, "2026-99-99")


class ConsumerPropertyTests(TempData):
    """MODES4-01 property: for every key at every depth of real saved documents, and every invalid shape, the
    real consumers either refuse with SessionError (nothing written) or work correctly. Never another exception."""

    def saved(self):
        q_end = None
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 6, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        from security_plus_engine import pbq as pbq_engine
        from tests.test_test_sessions import ScoringTests
        for i, it in enumerate(state["items"][:3]):
            state = ts.mark_shown(state, i)
            if it["kind"] == "pbq":
                task = pbq_engine.public_view(ts.load_pbqs()[it["id"]])["tasks"][0]
                state, _, _ = ts.answer_pbq(state, i, {task["task_id"]: ScoringTests._some_answer(task)}, "sure")
            else:
                q = ws.questions_by_id()[it["id"]]
                state, _, _ = ts.answer_mcq(state, i, q.correct_answer if i % 2 else q.correct_answer % 4 + 1, "sure")
        if not any(it["kind"] == "pbq" and str(i) in state["responses"] for i, it in enumerate(state["items"])):
            i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
            task = pbq_engine.public_view(ts.load_pbqs()[state["items"][i]["id"]])["tasks"][0]
            state, _, _ = ts.answer_pbq(state, i, {task["task_id"]: ScoringTests._some_answer(task)}, "sure")
        other = self.started({"objectives": ["1.1"]}, 2, seed=3, mode="objective_test")
        ts.mark_shown(other, 0)
        with patch.object(evidence, "record_exposures", side_effect=ws.HistoryError("offline")):
            try:
                ts.finish_session("objective_test", other["session_id"])
            except ws.HistoryError:
                pass
        ts.sequential_mark_lesson("1.1")
        cur = ts.sequential_serve("1.1", ts.sequential_next("1.1"))
        ts.sequential_answer("1.1", cur["attempt_id"], BY_ID[cur["question_id"]].correct_answer % 4 + 1, "sure")
        ts.sequential_serve("1.1", ts.sequential_next("1.1"))
        return json.loads(ts.sessions_path().read_text()), json.loads(ts.sequential_path().read_text())

    @staticmethod
    def paths(value, path=()):
        if path:
            yield path
        if isinstance(value, dict):
            for k, v in value.items():
                yield from ConsumerPropertyTests.paths(v, path + (k,))
        elif isinstance(value, list):
            for i, v in enumerate(value[:3]):  # the first elements of each list
                yield from ConsumerPropertyTests.paths(v, path + (i,))

    @staticmethod
    def mutate(doc, path, value):
        bad = copy.deepcopy(doc)
        target = bad
        for p in path[:-1]:
            target = target[p]
        if value == ("<delete>",):
            del target[path[-1]]
        else:
            target[path[-1]] = value
        return bad

    def run_session_consumers(self, render_review, render_pbq):
        """Every consumer of every saved fixed-form session, mode by mode (one mode refusing, e.g. results withheld
        while its exposure is pending, never hides the others). SessionError with nothing written is the only
        allowed failure. Returns how many modes refused and how many ran correctly."""
        out = {"ok": 0, "refused": 0}

        def snapshot():
            return (ts.ws.history_path().read_bytes() if ts.ws.history_path().exists() else b"",
                    ts.sessions_path().read_bytes())
        for mode in ts.MODES:
            before = snapshot()
            try:
                state = ts.load_session(mode)
                if state is None:
                    continue
                ts.open_showings()
                try:
                    result = gate.session_review(state)  # round 6: the displayable review comes from the gate
                except ts.SessionError:
                    if state["session_id"] not in ts.pending_items():
                        raise
                    result = None  # withheld while its exposure is pending: correct; keep driving the rest
                for row in (result or {}).get("review", []):
                    if row["kind"] == "pbq":
                        if row.get("result"):
                            render_pbq(row["result"])
                            self.pbq_rendered += 1
                    else:
                        render_review(row, 1)
                if state["status"] == "in_progress":
                    nxt = ts.next_item(state, [], exposures={})
                    if nxt["index"] is not None and state["items"][nxt["index"]]["kind"] == "mcq":
                        ts.answer_mcq(state, nxt["index"], 1, "unsure")
                out["ok"] += 1
            except ts.SessionError:
                self.assertEqual(snapshot(), before, "SessionError after a write (partial processing)")
                out["refused"] += 1
        return "refused" if out["refused"] else "ok"

    def run_sequential_consumers(self):
        hist_before = ts.ws.history_path().read_bytes() if ts.ws.history_path().exists() else b""
        file_before = ts.sequential_path().read_bytes()
        try:
            doc = ts.load_sequential()
            ts.sequential_overview(doc)
            ts.open_showings()
            for oid in doc["objectives"]:
                step = ts.sequential_next(oid, [], exposures={})
                if step["kind"] == "question" and step.get("attempt_id"):
                    ts.sequential_answer(oid, step["attempt_id"], 1, "unsure")
            return "ok"
        except ts.SessionError:
            hist_after = ts.ws.history_path().read_bytes() if ts.ws.history_path().exists() else b""
            self.assertEqual(hist_after, hist_before, "SessionError after a history write (partial processing)")
            self.assertEqual(ts.sequential_path().read_bytes(), file_before, "the file was changed on refusal")
            return "refused"

    def test_every_field_every_invalid_shape(self):
        sessions, sequential = self.saved()
        hist_file = ts.ws.history_path()
        hist_bytes = hist_file.read_bytes()
        ledger_file = ws.exposure_ledger_path()
        ledger_bytes = ledger_file.read_bytes() if ledger_file.exists() else None
        render_review, render_pbq = _renderer("show_review_row"), _renderer("show_pbq_result")
        self.pbq_rendered = 0
        outcomes = {"ok": 0, "refused": 0}
        cases = 0
        for doc, path, runner in ((sessions, ts.sessions_path(),
                                   lambda: self.run_session_consumers(render_review, render_pbq)),
                                  (sequential, ts.sequential_path(), self.run_sequential_consumers)):
            other = ts.sequential_path() if path == ts.sessions_path() else ts.sessions_path()
            other_doc = sequential if path == ts.sessions_path() else sessions
            for p in list(self.paths(doc)):
                for value in INVALID:
                    cases += 1
                    hist_file.write_bytes(hist_bytes)
                    if ledger_bytes is not None:
                        ledger_file.write_bytes(ledger_bytes)
                    other.write_text(json.dumps(other_doc))
                    path.write_text(json.dumps(self.mutate(doc, p, value)))
                    try:
                        outcomes[runner()] += 1
                    except AssertionError as exc:
                        raise AssertionError(f"{path.name} {p} = {value!r}: {exc}") from None
                    except Exception as exc:  # noqa: BLE001
                        self.fail(f"{path.name} {p} = {value!r}: {type(exc).__name__}: {exc}")
        self.assertGreater(cases, 1000)
        self.assertGreater(self.pbq_rendered, 100, "the PBQ review renderer was really exercised")
        self.assertGreater(outcomes["refused"], outcomes["ok"])
