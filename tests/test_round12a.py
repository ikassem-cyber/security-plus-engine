"""Repair round 12a regression tests (2026-11-11; docs/completion/mastery-repair/root-cause-investigation-2.md, K4/K5,
policy-free scope only). round11-traceability.md maps each test to its finding and its failing output on the
pre-round-12a tree.

  K5 writer closure   every production writer in every mode (Adaptive, Sequential, the four fixed-form test modes with
                      immediate and end feedback, Mock, PBQ Practice, CLI quiz, CLI adaptive, CLI PBQ, CLI mock) writes
                      the provenance evidence-spec section 7 requires; the writers are ENUMERATED BY INSPECTION (AST over
                      src/), so a new unlinked writer fails (MODES11-02, the CLI responses omissions)
  K4 one context      no evidence consumer outside evidence.py builds exposures / units / de-duplication itself (AST
                      allowlist; selection-only sites listed with a reason); CYC12-06 (repeated_after_gap per unit)
  crash               a hand-edited miss whose answer is a numeric string is a handled HistoryFormatError
Production writers under the round-11 controlled clock in temp dirs; hand-written rows are labelled IMPORTED.
data/user is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import ast
import json
import unittest
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, history, mastery, pbq as pbq_engine, readiness
from security_plus_engine import test_sessions as ts, web_service as ws
from tests.round11_harness import Clock, Workflow, wrong
from tests.test_round11_workflows import Page

SRC = Path(evidence.__file__).resolve().parent
B = {q.question_id: q for q in QUESTIONS}
PBQS = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}


def ledger(path=None):
    p = Path(path) if path is not None else ws.exposure_ledger_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def reveals(rows, item):
    return [r for r in rows if r.get("item_id") == item and str(r.get("context", "")).startswith("reveal_")]


def _calls(tree, names):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            if name in names:
                yield name, node


def _functions(tree):
    """(function name, node) for every def, innermost first for lookups."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(node)
    return out


def _enclosing(tree, target):
    best = None
    for fn in _functions(tree):
        if any(n is target for n in ast.walk(fn)):
            if best is None or (fn.lineno >= best.lineno and fn.end_lineno <= best.end_lineno):
                best = fn
    return best.name if best else "<module>"


def _modules():
    for p in sorted(SRC.glob("*.py")):
        yield p.name, ast.parse(p.read_text(encoding="utf-8"))


# ===================================================================================== K5 writer closure (inspection)

# Every place in src/ that appends exposure-ledger rows directly, with the reason its rows look as they do. A new
# call site is a NEW WRITER: it fails here until it is classified (and, if it reveals a key, linked).
LEDGER_WRITERS = {
    ("evidence.py", "record_exposures"): "the shared locked writer itself",
    ("test_sessions.py", "_exposure_rows"): "the session/reveal row writer (rows built by _ledger_row)",
    ("web_service.py", "record_mock_exposures"): "mock items shown/answered: sitting-tagged, unowned by design",
    ("web_service.py", "record_adaptive_showing"): "Adaptive showing: owner_attempt_id + session_id + fingerprint",
    ("web_service.py", "close_orphaned_adaptive_showings"): "closing rows of unanswered showings: unowned by design",
    ("web_service.py", "record_adaptive_unanswered"): "closing row of an unanswered showing: unowned by design",
    ("exam_cli.py", "run_mock"): "archived CLI mock state rows: sitting-tagged, unowned by design",
    ("web_service.py", "load_mock_progress"): "pending rows of a mock moved aside: sitting-tagged, unowned by design",
    ("main.py", "_record_cli_reveal"): "CLI quiz reveal: attempt_id + fingerprint",
}
REVEAL_CALLS = {"record_reveal", "reveal_exposure"}
KEY_FIELDS = {"explanation", "option_explanations", "selection_explanation", "correct_answer"}
# Functions outside the reveal gate that DISPLAY a key (they read a key field / print graded feedback). Each must record
# its reveal in the same function, or be listed here with the reason it needs none.
NO_REVEAL_NEEDED = {
    ("main.py", "check_answer"): "grading only: compares with the key, displays nothing",
    ("exam_cli.py", "print_feedback"): "renderer; its callers record the reveal (run_pbq)",
    ("exam_cli.py", "show_acronym"): "acronym study notes, no assessment key",
    ("exam_cli.py", "print_mock_report"): "renderer; run_mock records the mock review reveal before calling it",
}


class WriterClosureInspectionTests(unittest.TestCase):
    def test_every_reveal_names_its_attempt_and_version(self):
        """Each reveal writer call passes (index, item, kind, attempt_id, fingerprint) tuples (MODES11-02: the fixed-
        form immediate reveal and the Sequential reveal passed 3-tuples)."""
        bad = []
        for mod, tree in _modules():
            if mod == "reveal_gate.py":
                pass  # its entry points are calls too: checked below
            for name, call in _calls(tree, REVEAL_CALLS):
                if not call.args or len(call.args) < 3:
                    continue
                items = call.args[2]
                elts = [items.elt] if isinstance(items, ast.ListComp) else \
                    list(items.elts) if isinstance(items, (ast.List, ast.Tuple)) else None
                if elts is None:
                    continue  # a pass-through parameter (record_reveal -> reveal_exposure)
                for e in elts:
                    if not (isinstance(e, ast.Tuple) and len(e.elts) == 5):
                        bad.append(f"{mod}:{call.lineno} {_enclosing(tree, call)} passes a "
                                   f"{len(e.elts) if isinstance(e, ast.Tuple) else '?'}-tuple to {name}")
        self.assertEqual(bad, [])

    def test_every_pbq_writer_stores_responses_and_the_version_shown(self):
        bad = []
        for mod, tree in _modules():
            for _, call in _calls(tree, {"record_pbq_attempt"}):
                kws = {k.arg for k in call.keywords}
                if mod == "web_service.py" and _enclosing(tree, call) == "record_pbq_attempt":
                    continue
                for need in ("responses", "content_fingerprint"):
                    if need not in kws:
                        bad.append(f"{mod}:{call.lineno} {_enclosing(tree, call)} omits {need}=")
        self.assertEqual(bad, [])

    def test_every_direct_ledger_writer_is_classified(self):
        found = set()
        for mod, tree in _modules():
            for _, call in _calls(tree, {"record_exposures"}):
                found.add((mod, _enclosing(tree, call)))
        self.assertEqual(sorted(found - set(LEDGER_WRITERS)), [], "unclassified ledger writer(s)")

    def test_every_key_display_outside_the_gate_records_its_reveal(self):
        """CLI flows display keys without the web reveal gate: each such function must record the reveal itself."""
        bad = []
        for mod in ("main.py", "exam_cli.py"):
            tree = ast.parse((SRC / mod).read_text(encoding="utf-8"))
            for fn in [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
                shows = any(isinstance(n, ast.Attribute) and n.attr in KEY_FIELDS and isinstance(n.ctx, ast.Load)
                            for n in ast.walk(fn)) or any(True for _ in _calls(fn, {"print_feedback",
                                                                                    "print_mock_report"}))
                records = any(True for _ in _calls(fn, REVEAL_CALLS | {"save_quiz_attempt", "_record_cli_reveal",
                                                                     "record_mock_reveal"}))
                if shows and not records and (mod, fn.name) not in NO_REVEAL_NEEDED:
                    bad.append(f"{mod} {fn.name} displays a key without recording its reveal")
        self.assertEqual(bad, [])


# ===================================================================================== K5 writer closure (behaviour)

class FixedFormModeWriterTests(Workflow):
    """MODES11-02: the four fixed-form modes with immediate feedback; a sibling answered honestly afterwards."""

    def test_immediate_feedback_reveal_is_linked_in_every_fixed_form_mode(self):
        for mode in ts.MODES:
            with self.subTest(mode):
                plan = ts.build_session({"objectives": ["2.1"]}, 3, mode=mode, seed=5, feedback="immediate")
                state = ts.start_session(plan, accept_shortfall=True, replace=True)
                i = next(k for k, it in enumerate(state["items"]) if it["kind"] == "mcq")
                q = B[state["items"][i]["id"]]
                Clock.advance(seconds=20)
                state, fb, _ = ts.answer_mcq(state, i, q.correct_answer, "sure")
                self.assertIsNotNone(fb)
                rows = reveals(ledger(), q.question_id)
                self.assertTrue(rows)
                aid = state["items"][i]["attempt_id"]
                self.assertEqual({(r.get("attempt_id"), r.get("content_fingerprint")) for r in rows},
                                 {(aid, evidence.content_fingerprint(q))})
                Clock.advance(minutes=30)

    def test_honest_sibling_after_a_fixed_form_answer_is_accepted(self):
        ui = evidence.UnitIndex(QUESTIONS)
        plan = ts.build_session({"objectives": ["2.1"]}, 20, mode="custom_quiz", seed=1, feedback="immediate")
        state = ts.start_session(plan, accept_shortfall=True)
        planned = {it["id"] for it in state["items"]}
        i, a, sib = next((k, B[it["id"]], B[m]) for k, it in enumerate(state["items"]) if it["kind"] == "mcq"
                         for m in ui.mates(it["id"]) if m not in planned and ts.eligible_mcq(B[m]))
        Clock.advance(seconds=20)
        ts.answer_mcq(state, i, a.correct_answer, "sure")
        Clock.advance(minutes=13)
        rec, _ = ws.record_attempt(sib, sib.correct_answer, "sure", "sib-1")
        Clock.advance(minutes=1)
        self.assertIsNone(self.context().verdict(rec).blocker, "the answer's own reveal reveals nothing to siblings")


class OtherModeWriterTests(Page):
    def assert_linked(self, rows, aid, q):
        self.assertTrue(rows, "a reveal row was written")
        self.assertEqual({(r.get("attempt_id"), r.get("content_fingerprint")) for r in rows},
                         {(aid, evidence.content_fingerprint(q))})

    def test_adaptive_page(self):
        q = B["Q6502"]
        rec = self.page(q, q.correct_answer, "sure")
        led = ledger()
        self.assert_linked(reveals(led, q.question_id), rec["attempt_id"], q)
        shown = [r for r in led if r.get("context") == "adaptive_open" and r["item_id"] == q.question_id]
        self.assertEqual([(r["owner_attempt_id"], r.get("session_id"), r.get("content_fingerprint")) for r in shown],
                         [(rec["attempt_id"], self.session_id, evidence.content_fingerprint(q))])

    def test_sequential(self):
        ts.sequential_mark_lesson("1.1")
        step = ts.sequential_next("1.1")
        served = step if step.get("attempt_id") else ts.sequential_serve("1.1", step)
        q = B[served["question_id"]]
        ts.sequential_answer("1.1", served["attempt_id"], q.correct_answer, "sure")
        self.assert_linked(reveals(ledger(), q.question_id), served["attempt_id"], q)

    def test_end_feedback_session_review(self):
        from security_plus_engine import reveal_gate as gate
        plan = ts.build_session({"objectives": ["2.1"]}, 2, mode="domain_test", seed=3, feedback="end")
        state = ts.start_session(plan, accept_shortfall=True)
        q = B[state["items"][0]["id"]]
        state, _, _ = ts.answer_mcq(state, 0, q.correct_answer, "sure")
        ts.finish_session("domain_test", state["session_id"])
        gate.session_review(ts.load_session("domain_test"))
        self.assert_linked(reveals(ledger(), q.question_id), state["items"][0]["attempt_id"], q)

    def test_pbq_practice(self):
        p = PBQS["PBQ-0002"]
        responses = {t["task_id"]: t["solution"] for t in p["tasks"]}
        with patch.object(Workflow, "pbq_writer_takes_responses", True, create=True):
            rec = self.pbq(p, responses, "sure")
        self.assertEqual((rec.get("responses"), rec.get("content_fingerprint")), (responses, evidence.pbq_fingerprint(p)))
        rows = reveals(ledger(), p["pbq_id"])
        self.assertEqual({(r.get("attempt_id"), r.get("content_fingerprint")) for r in rows},
                         {(rec["attempt_id"], evidence.pbq_fingerprint(p))})

    def test_web_mock_submit_stores_pbq_responses(self):
        """The web mock submit path (page_mock) passes the saved responses (AST: covered by the inspection test);
        here the shared writer keeps them."""
        p = PBQS["PBQ-0002"]
        responses = {t["task_id"]: t["solution"] for t in p["tasks"]}
        rec, _ = ws.record_pbq_attempt(p, pbq_engine.grade(p, responses), "sure", "mock-x-PBQ-0002", mode="mock_exam",
                                       shown_at=Clock.current.isoformat(), content_fingerprint=evidence.pbq_fingerprint(p),
                                       responses=responses)
        self.assertEqual(rec["responses"], responses)


class CliWriterTests(Workflow):
    def setUp(self):
        super().setUp()
        self.paths = {k: self.dir / f"{k}.json" for k in ("study_history", "pbq_history", "mock_exam_history")}
        self.cli_ledger = self.dir / "exposure_ledger.json"

    def test_cli_quiz(self):
        from security_plus_engine import main
        q = B["Q6502"]
        feed = iter([str(q.correct_answer), "sure"])
        with patch.object(main, "HISTORY_PATH", self.paths["study_history"]), \
                patch("builtins.input", lambda prompt="": next(feed)), redirect_stdout(StringIO()):
            main.run_quiz(limit=1, question_ids=[q.question_id])
        rec = json.loads(self.paths["study_history"].read_text())[0]
        rows = reveals(ledger(self.cli_ledger), q.question_id)
        self.assertEqual({(r.get("attempt_id"), r.get("content_fingerprint")) for r in rows},
                         {(rec["attempt_id"], evidence.content_fingerprint(q))})

    def test_cli_pbq_practice(self):
        from security_plus_engine import exam_cli
        ask = lambda prompt="": "s" if prompt.startswith("Confidence") else "1"  # noqa: E731
        exam_cli.run_pbq("PBQ-0003", ask=ask, out=lambda *a: None, history_path=self.paths["pbq_history"],
                         study_history_path=self.paths["study_history"])
        rec = json.loads(self.paths["pbq_history"].read_text())[0]
        p = PBQS["PBQ-0003"]
        self.assertIsInstance(rec.get("responses"), dict, "the CLI PBQ record stores the learner's input")
        self.assertEqual(rec.get("content_fingerprint"), evidence.pbq_fingerprint(p))
        self.assertEqual(evidence.pbq_provenance(rec), "recorded")
        rows = reveals(ledger(self.cli_ledger), "PBQ-0003")
        self.assertEqual({(r.get("attempt_id"), r.get("content_fingerprint")) for r in rows},
                         {(rec["attempt_id"], evidence.pbq_fingerprint(p))})

    def test_cli_mock_pbq_rows_store_responses_and_the_review_is_recorded(self):
        from security_plus_engine import exam_cli
        state = {"answers": 0}

        def ask(prompt=""):
            if prompt.startswith("Confidence"):
                state["answers"] += 1
                return "s"
            if prompt.startswith("> "):
                state["prompts"] = state.get("prompts", 0) + 1
                return "s" if state["answers"] >= 3 or state["prompts"] > 30 else "a"
            if "Submit anyway" in prompt:
                return "y"
            return "1"
        exam_cli.run_mock(QUESTIONS, ask=ask, out=lambda *a: None, now=lambda: Clock.current, seed=4, total_items=3,
                          pbq_count=1, study_history_path=self.paths["study_history"],
                          pbq_history_path=self.paths["pbq_history"],
                          mock_history_path=self.paths["mock_exam_history"])
        mock = json.loads(self.paths["mock_exam_history"].read_text())[0]
        pbq_rows = json.loads(self.paths["pbq_history"].read_text()) if self.paths["pbq_history"].exists() else []
        self.assertEqual(len(pbq_rows), 1, "the drive answered the mock's PBQ ('sure'): one native PBQ row")
        self.assertIsInstance(pbq_rows[0].get("responses"), dict, "the CLI mock PBQ row stores the learner's input")
        review = [r for r in ledger(self.cli_ledger) if r.get("context") == "reveal_mock_review"]
        self.assertEqual({r["item_id"] for r in review}, {it["id"] for it in mock["items"]},
                         "the printed review is recorded as a reveal of every item")

    def test_cli_adaptive_session(self):
        from security_plus_engine import exam_cli
        feed = iter(["1", "s", "q"])
        exam_cli.run_adaptive_session(QUESTIONS, ask=lambda prompt="": next(feed), out=lambda *a: None,
                                      history_path=self.paths["study_history"],
                                      pbq_history_path=self.paths["pbq_history"], objective="1.1", limit=1,
                                      now=lambda: Clock.current, session_id="clisess")
        rec = json.loads(self.paths["study_history"].read_text())[0]
        q = B[rec["question_id"]]
        led = ledger(self.cli_ledger)
        shown = [r for r in led if r.get("context") == "adaptive_open" and r["item_id"] == q.question_id]
        self.assertEqual([(r["owner_attempt_id"], r.get("session_id"), r.get("content_fingerprint")) for r in shown],
                         [(rec["attempt_id"], "clisess", evidence.content_fingerprint(q))])
        self.assertEqual({(r.get("attempt_id"), r.get("content_fingerprint")) for r in reveals(led, q.question_id)},
                         {(rec["attempt_id"], evidence.content_fingerprint(q))})


# ===================================================================================== K4 one evidence context

# Low-level builders only evidence.py (the shared context) may call. Selection-only sites may keep their own inputs
# (evidence-spec 6.3/6.4: selection semantics never change evidence verdicts), each listed with its reason.
LOW_LEVEL = {"collect_exposures", "all_exposures", "exposure_times", "UnitIndex", "unit_map", "previous_exposure",
             "unique_attempts", "unit_previous_exposure", "unit_mate_revealed", "_unit_mate_revealed", "merged"}
SELECTION_ONLY = {  # every other selection path (spacing holds, page / CLI exposure maps) uses the shared context too
    ("mastery.py", "reachability"): "static bank analysis (no learner history): the units of the bank itself",
}


class OneEvidenceContextTests(unittest.TestCase):
    def test_no_consumer_builds_its_own_exposures_units_or_deduplication(self):
        bad = []
        for mod, tree in _modules():
            if mod == "evidence.py":
                continue
            for name, call in _calls(tree, LOW_LEVEL):
                f = call.func
                if name == "merged" and not isinstance(f, ast.Attribute):
                    continue
                if name != "merged" and isinstance(f, ast.Attribute) and not (
                        isinstance(f.value, ast.Name) and f.value.id == "evidence"):
                    continue  # a method of the shared context (ctx.previous_exposure ...), not the low-level builder
                fn = _enclosing(tree, call)
                if (mod, fn) not in SELECTION_ONLY:
                    bad.append(f"{mod}:{call.lineno} {fn} calls {name}")
        self.assertEqual(bad, [])


class Cyc1206RepeatedAfterGapTests(Workflow):
    """CYC12-06: readiness's delayed-repeat bucket uses the same unit-wide previous exposure as the verdict."""

    def test_sibling_shown_inside_the_gap_is_not_a_delayed_repeat(self):
        a, sib = B["Q0009"], B["Q0023"]
        self.quiz(a, a.correct_answer, "sure")
        Clock.advance(days=8)
        self.quiz(sib, sib.correct_answer, "sure")  # the unit is shown again
        Clock.advance(days=1)
        self.quiz(a, a.correct_answer, "sure")  # 9 d after A's own last showing, 1 d after its sibling's
        Clock.advance(hours=1)
        ctx = self.context()
        r = readiness.mcq_evidence(QUESTIONS, self.hist(), Clock.current, exposures=ctx.exposures)
        self.assertEqual(r.get("repeated_after_gap", {}).get("total", 0), 0)
        Clock.advance(days=8)
        self.quiz(a, a.correct_answer, "sure")  # >= 7 d after every showing of the unit: a delayed repeat
        Clock.advance(hours=1)
        r = readiness.mcq_evidence(QUESTIONS, self.hist(), Clock.current, exposures=self.context().exposures)
        self.assertEqual(r["repeated_after_gap"]["total"], 1)


# ===================================================================================== crash (spec 11.4)

class StringAnswerCrashTests(unittest.TestCase):
    def test_numeric_string_miss_is_a_handled_history_format_error(self):
        from tests.test_round10_repairs import T, answer
        q = B["Q6502"]
        rows = [dict(answer(q, T - timedelta(days=2)), answer=wrong(q), correct=False, confidence="sure"),
                dict(answer(q, T - timedelta(days=1)), answer=str(wrong(q) % 4 + 1), correct=False,  # IMPORTED
                     confidence="sure")]
        # round 13 (owner Q5, K2/K3): the string-answer miss no longer reaches mastery at all: it is a non-conforming
        # record (rejected, no penalty), so there is neither a crash nor a handled error
        state = mastery.concept_mastery(QUESTIONS, rows, now=T)
        self.assertEqual(evidence.build_context(QUESTIONS, rows, now=T).verdict(rows[1]).blocker, "inconsistent_record")
        self.assertEqual(state[q.concept_id]["misconception_signals"], [])


if __name__ == "__main__":
    unittest.main()
