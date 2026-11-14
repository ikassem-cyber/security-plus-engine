"""Repair round 5, structural fix B (docs/completion/modes/root-cause-reveal-and-schema.md): parse into bounded
records, compute-then-commit behind a pre-commit boundary, and an EXHAUSTIVE property test.

The property test (unlike round 4's) visits EVERY list index and EVERY dict key of real saved documents and uses
every invalid shape, including numbers that are huge (10**400), non-finite (NaN, +-Infinity), extreme floats and
over-long strings. For each case it runs the real consumers, including the reveal gate's cached-feedback paths:
the only allowed outcomes are SessionError with zero writes (history, sessions file, ledger byte-identical) or a
correct run. Real temporary files; learner data is never touched.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
import ast
import copy
import json
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from security_plus_engine import evidence, reveal_gate as gate, test_sessions as ts, web_service as ws
from tests.test_test_sessions import BY_ID, ScoringTests, TempData

ROOT = Path(__file__).resolve().parents[1]
WEB_APP = ROOT / "src" / "security_plus_engine" / "web_app.py"
INVALID = (("<delete>",), None, [], {}, "", "x", -1, 10 ** 6, True, 1.5, "2026-99-99", 10 ** 400, float("nan"),
           float("inf"), float("-inf"), 1e308, -1e308, "y" * 25_000)


def now():
    return datetime.now(timezone.utc)


def _renderers():
    def say(*a, **k):
        pass
    st = SimpleNamespace(markdown=say, caption=say, info=say, warning=say, error=say, subheader=say, success=say,
                         container=lambda *a, **k: nullcontext(), expander=lambda *a, **k: nullcontext())
    nodes = [n for n in ast.parse(WEB_APP.read_text()).body if isinstance(n, ast.FunctionDef)
             and n.name in ("show_feedback", "show_review_row", "show_pbq_result", "show_missed_row")]
    ns = {"st": st, "ws": ws, "MARK_CORRECT": "[Correct]", "MARK_WRONG": "[Wrong]", "MARK_PROBLEM": "[Problem]",
          "score_cell": str}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(WEB_APP), "exec"), ns)
    return ns


class Numbers03Tests(TempData):
    def test_codex_reproduction_huge_pbq_max_is_refused_on_load(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        from security_plus_engine import pbq as pbq_engine
        grade = pbq_engine.grade(ts.load_pbqs()[state["items"][i]["id"]], {})
        grade["max"] = 10 ** 400
        doc = json.loads(ts.sessions_path().read_text())
        doc["sessions"]["custom_quiz"]["responses"][str(i)] = {
            "confidence": "sure", "score": grade["score"], "max": grade["max"], "fraction": grade["fraction"],
            "timestamp": now().isoformat(), "result": grade}
        ts.sessions_path().write_text(json.dumps(doc))
        before = ts.sessions_path().read_bytes()
        with self.assertRaises(ts.SessionError):
            ts.load_session("custom_quiz")
        with self.assertRaises(ts.SessionError):
            ts.score_session(doc["sessions"]["custom_quiz"])
        self.assertEqual(ts.sessions_path().read_bytes(), before)
        self.assertEqual(self.hist(), [])

    def test_non_finite_json_constants_are_refused(self):
        self.started({"objectives": ["1.1"]}, 1, seed=1)
        text = ts.sessions_path().read_text().replace('"schema": 1', '"schema": NaN', 1)
        ts.sessions_path().write_text(text)
        with self.assertRaisesRegex(ts.SessionError, "non-finite"):
            ts.load_session("objective_test")

    def test_bounded_number_helpers(self):
        for good in (0, 1, 2.5, 1e9, -1e9):
            self.assertTrue(ts._is_num(good), good)
        for bad in (10 ** 400, float("nan"), float("inf"), float("-inf"), 1e308, True, "1", None):
            self.assertFalse(ts._is_num(bad), bad)
        self.assertFalse(ts._is_int(2 ** 60))
        self.assertTrue(ts._is_int(2 ** 50))

    def test_loaded_points_are_floats(self):
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 10, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        from security_plus_engine import pbq as pbq_engine
        task = pbq_engine.public_view(ts.load_pbqs()[state["items"][i]["id"]])["tasks"][0]
        ts.answer_pbq(state, i, {task["task_id"]: ScoringTests._some_answer(task)}, "sure")
        resp = ts.load_session("custom_quiz")["responses"][str(i)]
        self.assertTrue(all(isinstance(resp[k], float) for k in ("score", "max", "fraction")))


class Boundary02Tests(TempData):
    def test_unexpected_exceptions_become_session_errors_with_nothing_written(self):
        state = self.started({"objectives": ["2.1"]}, 1, seed=1)
        before = ts.sessions_path().read_bytes()
        with patch.object(ts, "_ensure_valid_after", side_effect=ZeroDivisionError("synthetic")):
            with self.assertRaisesRegex(ts.SessionError, "ZeroDivisionError"):
                ts.answer_mcq(state, 0, 1, "sure")
        self.assertEqual(self.hist(), [])
        self.assertEqual(ts.sessions_path().read_bytes(), before)

    def test_every_public_entry_point_is_behind_the_boundary(self):
        for name in ts.PUBLIC_ENTRY_POINTS:
            self.assertTrue(getattr(getattr(ts, name), "boundary", False), name)
        for name in ("question_feedback", "pbq_feedback", "session_item_feedback", "session_review", "mock_review"):
            self.assertTrue(getattr(getattr(gate, name), "boundary", False), name)


class ExhaustivePropertyTests(TempData):
    def saved(self):
        from security_plus_engine import pbq as pbq_engine
        state = self.started({"objectives": ["4.4", "4.5", "4.6"]}, 4, include_pbqs=True, pbq_count=1, seed=12,
                             mode="custom_quiz")
        i_pbq = next(i for i, it in enumerate(state["items"]) if it["kind"] == "pbq")
        task = pbq_engine.public_view(ts.load_pbqs()[state["items"][i_pbq]["id"]])["tasks"][0]
        state = ts.mark_shown(state, i_pbq)
        state, _, _ = ts.answer_pbq(state, i_pbq, {task["task_id"]: ScoringTests._some_answer(task)}, "sure")
        i_mcq = next(i for i, it in enumerate(state["items"]) if it["kind"] == "mcq")
        state = ts.mark_shown(state, i_mcq)
        q = ws.questions_by_id()[state["items"][i_mcq]["id"]]
        ts.answer_mcq(state, i_mcq, q.correct_answer, "sure")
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
        """EVERY dict key and EVERY list index, at every depth."""
        if path:
            yield path
        if isinstance(value, dict):
            for k, v in value.items():
                yield from ExhaustivePropertyTests.paths(v, path + (k,))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                yield from ExhaustivePropertyTests.paths(v, path + (i,))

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

    def test_every_field_every_index_every_invalid_shape(self):
        sessions, sequential = self.saved()
        snapshot = _files()
        cases = [("sessions", p, v) for p in self.paths(sessions) for v in range(len(INVALID))] + \
                [("sequential", p, v) for p in self.paths(sequential) for v in range(len(INVALID))]
        self.assertGreater(len(cases), 3000)
        import multiprocessing
        workers = max(2, min(12, (os.cpu_count() or 2) - 2))
        chunks = [cases[i::workers] for i in range(workers)]
        ctx = multiprocessing.get_context("fork")  # workers inherit the bank and the patched paths, then re-point them
        with ctx.Pool(workers) as pool:
            results = pool.map(_run_chunk, [(chunk, sessions, sequential, snapshot) for chunk in chunks])
        failures = [f for r in results for f in r["failures"]]
        self.assertEqual(failures[:5], [], f"{len(failures)} failing case(s)")
        self.assertEqual(sum(r["cases"] for r in results), len(cases), "every case ran")
        self.assertGreater(sum(r["pbq_rendered"] for r in results), 50, "the PBQ renderer was really exercised")


# --------------------------------------------------------------------------- property-test workers (module level)

import os  # noqa: E402
import tempfile  # noqa: E402


def _paths_in(directory):
    return {"HISTORY_PATH": directory / "study_history.json", "PBQ_HISTORY_PATH": directory / "pbq_history.json",
            "MOCK_HISTORY_PATH": directory / "mock_exam_history.json",
            "MOCK_PROGRESS_PATH": directory / "mock_exam_in_progress.json"}


def _files():
    return [p.read_bytes() if p.exists() else b"" for p in (ts.ws.history_path(), ts.sessions_path(),
                                                             ts.sequential_path(), ws.exposure_ledger_path())]


def _consumers(r, stats):
    """Every consumer, mode by mode and objective by objective; a refusal must leave every file byte-identical.
    Returns a failure message or None. Any exception other than SessionError is a failure."""
    for mode in ts.MODES:
        before = _files()
        try:
            state = ts.load_session(mode)
            if state is None:
                continue
            ts.open_showings()
            for k in state["responses"]:  # the cached-feedback path every page uses on re-render
                try:
                    fb = gate.session_item_feedback(mode, state["session_id"], int(k))
                except ts.SessionError:
                    fb = None
                if isinstance(fb, dict) and "options" in fb:
                    r["show_feedback"](fb)
                elif isinstance(fb, dict):
                    r["show_pbq_result"](fb)
            try:
                result = gate.session_review(state)  # round 6: the displayable review comes from the gate
            except ts.SessionError:
                if state["session_id"] not in ts.pending_items():
                    raise
                result = None
            for row in (result or {}).get("review", []):
                if row["kind"] == "pbq" and row.get("result"):
                    r["show_pbq_result"](row["result"])
                    stats["pbq_rendered"] += 1
                elif row["kind"] == "mcq":
                    r["show_review_row"](row, 1)
            if state["status"] == "in_progress":
                nxt = ts.next_item(state, [], exposures={})
                if nxt["index"] is not None and state["items"][nxt["index"]]["kind"] == "mcq":
                    ts.answer_mcq(state, nxt["index"], 1, "unsure")
        except ts.SessionError:
            if _files() != before:
                return f"{mode}: SessionError after a write"
    before = _files()
    try:
        doc = ts.load_sequential()
        ts.sequential_overview(doc)
        for oid in doc["objectives"]:
            step = ts.sequential_next(oid, [], exposures={})
            if step["kind"] == "question" and step.get("attempt_id"):
                ts.sequential_answer(oid, step["attempt_id"], 1, "unsure")
    except ts.SessionError:
        if _files() != before:
            return "sequential: SessionError after a write"
    return None


def _run_chunk(args):
    """One worker: its own temporary data directory, the saved snapshot restored before EVERY case."""
    chunk, sessions, sequential, snapshot = args
    directory = Path(tempfile.mkdtemp(prefix="spe-fuzz-"))
    for name, value in _paths_in(directory).items():
        setattr(ws, name, value)
    files = (ts.ws.history_path(), ts.sessions_path(), ts.sequential_path(), ws.exposure_ledger_path())
    r = _renderers()
    stats = {"pbq_rendered": 0}
    failures, cases = [], 0
    for which, path, v in chunk:
        cases += 1
        value = INVALID[v]
        for f, data in zip(files, snapshot):
            f.write_bytes(data)
        target_doc = sessions if which == "sessions" else sequential
        target = ts.sessions_path() if which == "sessions" else ts.sequential_path()
        target.write_text(json.dumps(ExhaustivePropertyTests.mutate(target_doc, path, value)))
        try:
            problem = _consumers(r, stats)
        except Exception as exc:  # noqa: BLE001
            problem = f"{type(exc).__name__}: {exc}"
        if problem:
            failures.append(f"{target.name} {path} = {str(value)[:30]!r}: {problem}")
    import shutil
    shutil.rmtree(directory, ignore_errors=True)
    return {"failures": failures, "cases": cases, "pbq_rendered": stats["pbq_rendered"]}
