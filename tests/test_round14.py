"""Repair round 14 regression tests (2026-11-11): root-cause investigation #3 §9 (Stage A + Stage B). Every test in the
"failing-now" set (T-M12-01, T-M12-01m, T-M12-02, T-M12-03, T-C13-05, T-C13-01, T-C13-02, T-C13-03, T-C13-04, T-N1,
T-N2, T-N3) failed on the pre-round-14 tree; the exact failing output is in round11-traceability.md ("Round 14").

Production writers are used wherever a production record is meant; rows changed by hand are labelled IMPORTED (an
imported, merged or hand-edited file: owner Q1/Q8 trust boundary). The consumer registry, the bare-exposure
counterfactual and the diff live in tests/round14_support.py. data/user is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import ast
import copy
import dataclasses
import importlib.util
import itertools
import json
import random
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, history, learning, mastery, mock_exam, pbq as pbq_engine, readiness
from security_plus_engine import reveal_gate as gate, test_sessions as ts, web_service as ws
from tests import round14_support as S
from tests.round11_harness import Clock, Workflow
from tests.test_round12a import _calls, _enclosing, _modules

B, PBQS, T = S.B, S.PBQS, S.T
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "security_plus_engine"
ALL_REVISION_ROWS = json.loads(evidence.REVISIONS_PATH.read_text(encoding="utf-8"))["revisions"]
# FL-11a (2026-11-12): the ledger now also holds PBQ rows (tools/replace_pbq.py). These tests are about MCQ versions
# (keys, prompts, explanations); PBQ rows are covered by PbqRevisionRowTests below.
_MCQ_IDS = {q.question_id for q in QUESTIONS}
REVISION_ROWS = [r for r in ALL_REVISION_ROWS if r["question_id"] in _MCQ_IDS]
PBQ_REVISION_ROWS = [r for r in ALL_REVISION_ROWS if r["question_id"] not in _MCQ_IDS]


def ctx_of(study=(), pbq=(), ledger=(), mock=(), now=T, bank=QUESTIONS):
    return evidence.build_context(bank, list(study), list(pbq), list(mock), list(ledger), now=now,
                                  session_showings=[])


# ================================================================== A1 / MODES12-01: honest mocks with answered PBQs

class HonestMockQualifiesTests(Workflow):
    """T-M12-01 / T-M12-01m: a mock sat honestly through the production writers (the Mock Exam page and the CLI
    `--mock` write the same records) qualifies whether its PBQs are answered fully, partly or left blank."""

    def sit(self, mode, interface="web"):
        profile = mock_exam.load_profile()
        form = mock_exam.assemble_form(QUESTIONS, [p for p in PBQS.values() if ts.eligible_pbq(p)], [], [], profile,
                                       seed=7)
        start = Clock.current
        s = mock_exam.MockExamSession(form, start)
        for i, it in enumerate(form["items"]):
            s.go(i)
            t = start + timedelta(seconds=30 * (i + 1))
            if it["kind"] == "mcq":
                s.answer(B[it["id"]].correct_answer, t, "sure")
            elif mode != "blank":
                s.answer(S.solution_responses(PBQS[it["id"]], partial=mode == "partial"), t, "sure")
        s.submit(start + timedelta(minutes=80))
        result = mock_exam.score_session(s, B, PBQS, profile)
        rec = mock_exam.mock_record(result)
        if interface == "cli":
            ws.append_mock_record(rec)  # exam_cli.run_mock: the result first, then the native PBQ rows
        for row in result["items"]:
            if row["kind"] == "pbq" and row["answered"] and row.get("result") is not None:
                ws.record_pbq_attempt(PBQS[row["id"]], row["result"], row["confidence"],
                                      f"mock-{rec['started_at']}-{row['id']}", mode="mock_exam", interface=interface,
                                      shown_at=rec["started_at"], content_fingerprint=row.get("content_fingerprint"),
                                      responses=s.responses.get(row["index"]))
        if interface == "web":
            ws.finish_mock(rec)  # page_mock: native rows, then the result
        return rec, start

    def judge_mock(self, start):
        now = start + timedelta(days=1)
        r = readiness.readiness(QUESTIONS, [], ws.read_pbq_history(), ws.read_mock_history(), S.WEIGHTS, now,
                                exposure_ledger=ws.read_exposure_ledger(), session_showings=[])
        return r["mock_exams"]["results"][0]

    def test_honest_full_partial_and_blank_mocks_qualify(self):  # T-M12-01
        for interface in ("web", "cli"):
            for mode in ("full", "partial", "blank"):
                with self.subTest(interface=interface, mode=mode):
                    for f in ("pbq_history.json", "mock_exam_history.json"):
                        (self.dir / f).unlink(missing_ok=True)
                    rec, start = self.sit(mode, interface)
                    res = self.judge_mock(start)
                    self.assertEqual(res["rejected"], [], (mode, res.get("ineligible_items")))
                    self.assertTrue(res["qualifying"])
                    Clock.advance(days=3)

    def test_answering_pbqs_never_turns_a_qualifying_mock_into_a_rejected_one(self):  # T-M12-01m
        got = {}
        for mode in ("blank", "partial", "full"):
            for f in ("pbq_history.json", "mock_exam_history.json"):
                (self.dir / f).unlink(missing_ok=True)
            rec, start = self.sit(mode)
            got[mode] = self.judge_mock(start)["qualifying"]
            Clock.advance(days=3)
        self.assertTrue(got["blank"], "precondition: the blank-PBQ mock qualifies")
        self.assertEqual(got, {"blank": True, "partial": True, "full": True})

    def test_one_shared_derivation_of_mock_pbq_points(self):  # A1: one function, two users
        self.assertEqual(mock_exam.pbq_points(3, 0.6667), round(3 * 0.6667, 4))
        rec, start = self.sit("partial")
        natives = {n["pbq_id"]: n for n in ws.read_pbq_history()}
        weight = mock_exam.load_profile()["practice_policy"]["pbq_point_weight"]
        for it in rec["items"]:
            if it["kind"] == "pbq":
                self.assertEqual(it["points"], mock_exam.pbq_points(weight, natives[it["id"]]["fraction"]))


# ================================================================== A3 / MODES12-02: the writer declares the reveal kind

class SpacedReviewRevealKindTests(Workflow):
    """T-M12-02: the Spaced Review page's feedback is the answer's own immediate feedback (not a results page)."""
    a, sib = "Q0082", "Q4017"

    def setUp(self):
        super().setUp()
        self.assertEqual(evidence.UnitIndex(QUESTIONS).units[self.a], evidence.UnitIndex(QUESTIONS).units[self.sib])

    def run_flow(self, strip_kind=False):
        a, sib = B[self.a], B[self.sib]
        self.quiz(a, a.correct_answer, "sure")
        Clock.advance(days=8)
        self.quiz(a, a.correct_answer, "sure", where="spaced_review")  # what page_session("review") calls
        if strip_kind:  # IMPORTED: the same ledger as a pre-round-14 writer left it (no reveal_kind field)
            path = ws.exposure_ledger_path()
            rows = json.loads(path.read_text())
            path.write_text(json.dumps([{k: v for k, v in r.items() if k != "reveal_kind"} for r in rows]))
        Clock.advance(minutes=10)
        b = self.quiz(sib, sib.correct_answer, "sure")
        Clock.advance(minutes=1)
        ctx = self.context()
        return ctx.verdict(b).blocker, ctx.verdict(b, use="first_attempt").blocker

    def test_sibling_after_a_spaced_review_answer_is_not_a_revealed_repeat(self):
        self.assertEqual(self.run_flow()[0], None)

    def test_legacy_spaced_review_rows_map_through_the_closed_table(self):
        self.assertEqual(self.run_flow(strip_kind=True)[0], None)

    def test_writer_declares_the_kind_on_every_reveal_row(self):
        a = B[self.a]
        self.quiz(a, a.correct_answer, "sure", where="spaced_review")
        rows = [r for r in ws.read_exposure_ledger() if r.get("item_id") == a.question_id]
        self.assertEqual({r.get("reveal_kind") for r in rows}, {"immediate"})


class RevealKindTableTests(unittest.TestCase):
    def test_closed_table_classifies_known_contexts_and_fails_closed_on_unknown(self):
        k = evidence.reveal_kind
        self.assertEqual(k({"context": "reveal_spaced_review"}), "immediate")
        self.assertEqual(k({"context": "reveal_custom_quiz_review"}), "results")
        self.assertEqual(k({"context": "reveal_custom_quiz_immediate"}), "immediate")
        self.assertEqual(k({"context": "reveal_mock_review"}), "mock_review")
        self.assertIsNone(k({"context": "reveal_something_new"}), "an unknown name is never immediate (fail closed)")
        self.assertIsNone(k({"context": "reveal_spaced_review", "reveal_kind": "results_page_typo"}))
        self.assertEqual(k({"context": "reveal_custom_quiz_review", "reveal_kind": "immediate"}), None,
                         "a declared kind that contradicts the closed table fails closed")

    def test_every_production_context_name_is_in_the_closed_table(self):
        """Completeness over every writer: each `context` literal / f-string written in src and each reveal call's
        `where` resolves to a closed-table entry (f-strings expanded over test_sessions.MODES)."""
        names = set()
        trees = dict(_modules())
        values = {"mode": list(ts.MODES), "why": set(), "reason": {"restart"}}

        def placeholder(expr):
            if isinstance(expr, ast.Subscript) and isinstance(expr.slice, ast.Constant):
                return values.get(expr.slice.value, [])
            return values.get(getattr(expr, "id", getattr(expr, "attr", None)), [])

        def expand(node):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return [node.value]
            if isinstance(node, ast.JoinedStr):
                outs = [""]
                for part in node.values:
                    outs = [o + part.value for o in outs] if isinstance(part, ast.Constant) else \
                        [o + str(m) for o in outs for m in placeholder(part.value)]
                return outs
            if isinstance(node, ast.IfExp):
                return expand(node.body) + expand(node.orelse)
            return []
        # the values each f-string placeholder takes, read from the writers themselves
        for node in ast.walk(trees["test_sessions.py"]):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_end_exposures":
                for kw in node.keywords:
                    if kw.arg == "why":
                        values["why"].update(expand(kw.value))
            if isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values):
                    if isinstance(key, ast.Constant) and key.value == "reason" and isinstance(value, ast.Constant):
                        values["reason"].add(value.value)
        for mod, tree in trees.items():
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    for key, value in zip(node.keys, node.values):
                        if isinstance(key, ast.Constant) and key.value == "context":
                            names.update(expand(value))
                if not isinstance(node, ast.Call):
                    continue
                fname = getattr(node.func, "attr", getattr(node.func, "id", None))
                if _is_reveal_call(node):
                    for kw in node.keywords:
                        if kw.arg == "where":
                            names.update("reveal_" + n for n in expand(kw.value))
                if fname == "reveal_exposure" and node.args:
                    names.update("reveal_" + n for n in expand(node.args[0]))
                if fname == "_ledger_row" and node.args:
                    names.update(expand(node.args[0]))
                if fname in ("mock_state_exposures", "record_mock_exposures") and len(node.args) >= 3:
                    names.update(expand(node.args[2]))
        names = {n for n in names if n}
        missing = sorted(n for n in names if n not in evidence.LEDGER_CONTEXTS)
        self.assertEqual(missing, [])
        self.assertTrue({"reveal_spaced_review", "reveal_adaptive_quiz", "reveal_mock_review"} <= names)

    def test_every_production_reveal_call_declares_its_kind(self):
        bad = [f"{mod}:{node.lineno}" for mod, tree in _modules() for node in ast.walk(tree)
               if isinstance(node, ast.Call) and _is_reveal_call(node)
               and not any(kw.arg == "reveal_kind" for kw in node.keywords)]
        self.assertEqual(bad, [])


REVEAL_WRITERS = {"question_feedback", "pbq_feedback", "record_reveal", "reveal_exposure"}


def _is_reveal_call(node):
    """A call of a reveal writer, directly or handed to a wrapper (web_app.revealed(gate.question_feedback, ...))."""
    name = getattr(node.func, "attr", getattr(node.func, "id", None))
    handed = [getattr(a, "attr", getattr(a, "id", None)) for a in node.args[:1]]
    return name in REVEAL_WRITERS or any(h in REVEAL_WRITERS for h in handed)


# ================================================================== A2 / MODES12-03 + CYC13-05: the version graph

def _batch_before(row):
    """The answered version BEFORE revision `row`, from the revision's own batch document (old content)."""
    doc = json.loads((ROOT / row["batch"]).read_text(encoding="utf-8"))
    for entry in doc.get("revisions", []):
        if isinstance(entry, dict) and entry.get("question_id") == row["question_id"] \
                and isinstance(entry.get("before"), dict):
            return entry["before"]
    return None


class SupersededVersionTests(unittest.TestCase):
    """T-M12-03 and the OQ-1 OWNER DECISION 2026-11-11: a VALID answer on a superseded version is historical practice:
    superseded_version (never inconsistent_record), it shapes the review schedule, it never gives mastery credit for the
    current version and it is never regraded against the current key. Its outcome is checked against the answered
    version's OWN key when the ledger recovers it: a contradiction (or an unknown version) is rejected and excluded from
    both scheduling and mastery."""

    def record(self, row, answer, stored, aid=None):
        q = B[row["question_id"]]
        t = evidence.utc_time(row["revised_at"]) - timedelta(days=2)
        rec = history.create_attempt_record(q, answer=answer, correct=stored, confidence="sure",
                                            timestamp=t.isoformat())
        rec.update(content_fingerprint=row["previous_fingerprint"], attempt_id=aid or f"a{answer}{stored}")
        rec["mastery_evidence"]["sure_correct"] = stored
        return q, rec

    def test_every_answer_outcome_pair_on_every_invalidated_version(self):
        bad = []
        for row in [r for r in REVISION_ROWS if r["invalidates_prior_evidence"]]:
            old_key = row["previous_key_index"]  # the answered version's own key (recorded from its batch content)
            for answer in range(1, 5):
                for stored in (True, False):
                    q, rec = self.record(row, answer, stored)
                    blocker = ctx_of([rec]).verdict(rec, use="status").blocker
                    want = "superseded_version" if stored == (answer == old_key) else "inconsistent_record"
                    if blocker != want:
                        bad.append((row["question_id"], answer, stored, blocker))
        self.assertEqual(bad, [])

    def test_honest_old_version_answers_schedule_but_give_no_current_mastery_credit(self):
        row = next(r for r in REVISION_ROWS if r["question_id"] == "Q3283")
        q, other = B["Q3283"], B["Q6506"]
        for answer in (row["previous_key_index"], row["previous_key_index"] % 4 + 1):
            q, rec = self.record(row, answer, answer == row["previous_key_index"])
            with self.subTest(answer=answer):
                ctx = ctx_of([rec])
                self.assertEqual(ctx.rejected, [])
                self.assertEqual(ctx.verdict(rec, use="status").blocker, "superseded_version")
                self.assertIn(q.concept_id, learning.review_schedule([rec], {q.concept_id}, T))
                self.assertIn(q.question_id, learning.due_question_ids(QUESTIONS, [rec], T))
                m = mastery.concept_mastery(QUESTIONS, [rec], now=T, pbqs=[]).get(q.concept_id, {})
                self.assertFalse(any(e["question_id"] == q.question_id for d in mastery.CORE
                                     for e in (m.get(d) or {}).get("evidence", ())), "no current-version credit")
                self.assertEqual(rec["content_fingerprint"], row["previous_fingerprint"], "kept exactly as stored")

    def test_invalid_old_version_records_are_excluded_from_schedule_and_mastery(self):
        row = next(r for r in REVISION_ROWS if r["question_id"] == "Q3283")
        q = B["Q3283"]
        contradict = self.record(row, row["previous_key_index"] % 4 + 1, True)[1]  # IMPORTED: wrong for its own key
        unknown = dict(self.record(row, 1, True, aid="u")[1], content_fingerprint="sha256:00000000000000aa")  # IMPORTED
        for label, rec in (("contradicts_its_own_key", contradict), ("unknown_version", unknown)):
            with self.subTest(label):
                self.assertIn(ctx_of([rec]).verdict(rec, use="status").blocker,
                              ("inconsistent_record", "unverified_version"))
                self.assertEqual(learning.review_schedule([rec], {q.concept_id}, T), {})
                self.assertEqual(learning.due_question_ids(QUESTIONS, [rec], T), [])

    def test_a_record_written_on_the_old_version_by_the_production_writer(self):  # real pre-revision answer
        row = next(r for r in REVISION_ROWS if r["question_id"] == "Q3283")
        before = _batch_before(row)
        q = B["Q3283"]
        old = dataclasses.replace(q, prompt=before["prompt"], options=before["options"],
                                  correct_answer=before["correct_answer"])
        self.assertEqual(evidence.content_fingerprint(old), row["previous_fingerprint"])
        t = evidence.utc_time(row["revised_at"]) - timedelta(days=1)
        for answer in range(1, 5):
            rec = history.create_attempt_record(old, answer, answer == old.correct_answer, "sure",
                                                timestamp=t.isoformat())
            rec["attempt_id"] = f"old{answer}"
            with self.subTest(answer=answer):
                self.assertEqual(ctx_of([rec]).verdict(rec, use="status").blocker, "superseded_version")
                self.assertIn(q.question_id, learning.due_question_ids(QUESTIONS, [rec], T))

    def synthetic(self, edges, q=None):
        """A chain of synthetic versions v0 -> v1 -> ... -> current of `q` (keys move by edge spec)."""
        q = q or B["Q6502"]
        versions = [dataclasses.replace(q, prompt=q.prompt + f" v{n}") for n in range(len(edges))] + [q]
        rows = []
        for n, (invalidates, key_preserved) in enumerate(edges):
            a, b = versions[n], versions[n + 1]
            rows.append({"question_id": q.question_id, "revised_at": T - timedelta(days=10 - n),
                         "invalidates_prior_evidence": invalidates, "key_preserved": key_preserved,
                         "reason": "synthetic", "previous_fingerprint": evidence.content_fingerprint(a),
                         "fingerprint_after": evidence.content_fingerprint(b),
                         "previous_key_index": q.correct_answer, "key_index_after": q.correct_answer,
                         "invalidated_fingerprints": [evidence.content_fingerprint(a)] if invalidates else []})
        return q, versions, {**evidence.load_content_revisions(), q.question_id: rows}

    def verdict_on(self, q, version, revs):
        rec = history.create_attempt_record(version, q.correct_answer, True, "sure",
                                            timestamp=(T - timedelta(days=12)).isoformat())
        rec["attempt_id"] = "v"
        return evidence.consumer_context(QUESTIONS, [rec], now=T, revisions=revs).verdict(rec, use="status").blocker

    def test_version_transitions_key_preserving_invalidating_and_chained(self):
        cases = {  # edge specs (invalidates, key_preserved) from the oldest version -> the version answered: expected
            "one_gradable_edge": ([(False, True)], None),
            "one_key_moving_edge": ([(False, False)], "superseded_version"),
            "one_invalidating_edge": ([(True, True)], "superseded_version"),
            "chain_all_gradable": ([(False, True), (False, True)], None),
            "chain_then_invalidating": ([(False, True), (True, True)], "superseded_version"),
            "chain_then_key_moving": ([(False, True), (False, False)], "superseded_version"),
        }
        for label, (edges, want) in cases.items():
            with self.subTest(label):
                q, versions, revs = self.synthetic(edges)
                self.assertEqual(self.verdict_on(q, versions[0], revs), want)

    def test_an_unrecorded_edit_after_an_old_revision_row_rejects_both_versions_records(self):
        q, versions, revs = self.synthetic([(False, True)])
        edited = dataclasses.replace(q, prompt=q.prompt + " UNRECORDED")
        bank = [edited if x.question_id == q.question_id else x for x in QUESTIONS]
        for v in versions:  # v0 (documented edge into q) and q itself: no documented path to the edited version
            rec = history.create_attempt_record(v, q.correct_answer, True, "sure",
                                                timestamp=(T - timedelta(days=1)).isoformat())
            rec["attempt_id"] = "x"
            ctx = evidence.consumer_context(bank, [rec], now=T, revisions=revs)
            self.assertEqual(ctx.verdict(rec, use="status").blocker, "unverified_version")
            self.assertEqual(learning.review_schedule([rec], {q.concept_id}, T, questions=bank), {})

    def test_a_key_changing_revision_never_turns_production_records_into_inconsistent_ones(self):
        """A production record answered on a version whose KEY later moved (a synthetic, invalidating key change):
        the stored outcome was right for the version answered, so it is superseded_version, never rejected; a stored
        outcome that contradicts that version's own (recovered) key is rejected."""
        q = B["Q6502"]
        old = dataclasses.replace(q, correct_answer=q.correct_answer % 4 + 1)  # the version answered
        row = {"question_id": q.question_id, "revised_at": T - timedelta(days=1), "invalidates_prior_evidence": True,
               "key_preserved": False, "reason": "synthetic key change",
               "previous_fingerprint": evidence.content_fingerprint(old),
               "fingerprint_after": evidence.content_fingerprint(q),
               "previous_key_index": old.correct_answer, "key_index_after": q.correct_answer,
               "invalidated_fingerprints": [evidence.content_fingerprint(old)]}
        revs = {**evidence.load_content_revisions(), q.question_id: [row]}
        got = []
        for answer in range(1, 5):
            for stored in (answer == old.correct_answer, answer != old.correct_answer):
                rec = history.create_attempt_record(old, answer, stored, "sure",
                                                    timestamp=(T - timedelta(days=2)).isoformat())
                rec["attempt_id"] = f"k{answer}{stored}"
                ctx = evidence.consumer_context(QUESTIONS, [rec], now=T, revisions=revs)
                got.append((answer, stored, ctx.verdict(rec, use="status").blocker))
        self.assertEqual(got, [(a, st, "superseded_version" if st == (a == old.correct_answer) else
                                "inconsistent_record") for a, st in [(x, y) for x in range(1, 5)
                                                                     for y in (x == old.correct_answer,
                                                                               x != old.correct_answer)]])


class VersionGraphIntegrityTests(unittest.TestCase):
    """T-C13-05: for EVERY item with a revision row, an unrecorded graded edit and an unrecorded display edit are each
    an integrity problem, and the graded edit voids evidence on the previous version (no row documents B -> C)."""

    def test_unrecorded_edits_after_a_recorded_revision_are_detected_on_every_revised_item(self):
        base, revs = evidence.load_content_baseline(), evidence.load_content_revisions()
        missed = []
        for qid in sorted({r["question_id"] for r in REVISION_ROWS}):
            q = B[qid]
            for label, edited in (("graded", dataclasses.replace(q, prompt=q.prompt + " UNRECORDED EDIT")),
                                  ("display", dataclasses.replace(q, explanation=q.explanation + " UNRECORDED"))):
                bank = [edited if x.question_id == qid else x for x in QUESTIONS]
                problems = [p for p in evidence.revision_integrity(base, bank, [], revs) if p.startswith(qid + ":")]
                if not problems:
                    missed.append((qid, label))
        self.assertEqual(missed, [])

    def test_graded_edit_voids_evidence_on_the_previous_version(self):
        still = []
        for qid in sorted({r["question_id"] for r in REVISION_ROWS}):
            q = B[qid]
            rec = S.prod(q, T - timedelta(hours=1), "R")
            edited = dataclasses.replace(q, prompt=q.prompt + " UNRECORDED EDIT")
            bank = [edited if x.question_id == qid else x for x in QUESTIONS]
            v = evidence.consumer_context(bank, [rec], now=T).verdict(rec)
            if v.eligible or v.blocker in (None, "revealed_repeat"):
                still.append((qid, v.blocker))
        self.assertEqual(still, [])

    def test_a_documented_transition_path_is_accepted(self):  # honest acceptance of the integrity rule
        base, revs = evidence.load_content_baseline(), evidence.load_content_revisions()
        self.assertEqual(evidence.revision_integrity(base, QUESTIONS, pbq_engine.load_pbqs(), revs), [])
        q = B["Q3283"]
        edited = dataclasses.replace(q, prompt=q.prompt + " RECORDED EDIT")
        bank = [edited if x.question_id == q.question_id else x for x in QUESTIONS]
        row = {"question_id": q.question_id, "revised_at": evidence.utc_time("2026-11-11T00:00:00+00:00"),
               "invalidates_prior_evidence": False, "key_preserved": True, "reason": "test",
               "previous_fingerprint": evidence.content_fingerprint(q),
               "fingerprint_after": evidence.content_fingerprint(edited), "invalidated_fingerprints": [],
               "previous_display_fingerprint": evidence.display_fingerprint(q),
               "display_fingerprint_after": evidence.display_fingerprint(edited)}
        revs2 = {**revs, q.question_id: list(revs.get(q.question_id, [])) + [row]}
        self.assertEqual([p for p in evidence.revision_integrity(base, bank, [], revs2) if p.startswith("Q3283:")], [])
        rec = S.prod(q, T - timedelta(hours=1), "R")  # answered on the previous version: a key-preserving path
        self.assertIsNone(evidence.consumer_context(bank, [rec], now=T, revisions=revs2).verdict(rec, use="status")
                          .blocker)

    def test_the_baseline_tool_refuses_to_write_while_its_check_fails(self):
        spec = importlib.util.spec_from_file_location("content_baseline_tool", ROOT / "tools" / "content_baseline.py")
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        q = B["Q3283"]
        bank = [dataclasses.replace(q, prompt=q.prompt + " UNRECORDED") if x is q else x for x in QUESTIONS]
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "content_baseline.json"
            target.write_text(evidence.BASELINE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
            before = target.read_text(encoding="utf-8")
            with patch.object(tool, "QUESTIONS", bank), patch.object(evidence, "BASELINE_PATH", target):
                rc = tool.main([])
            self.assertNotEqual(rc, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), before, "nothing written while the check fails")


# ================================================================== B1/B2/B3: eager quarantine, group-then-decide

VARIANTS = {  # (kind, rows) added to the honest history; every row is IMPORTED and must be rejected
    "stored_true_wrong_answer": lambda g, w: [dict(g, answer=w)],
    "stored_false_key_answer": lambda g, w: [dict(g, correct=False)],
    "dup_id_two_payloads": lambda g, w: [g, dict(g, answer=w, correct=False)],
    "invalid_shown_at": lambda g, w: [dict(g, shown_at="garbage")],
    "shown_after_answer": lambda g, w: [dict(g, shown_at=(evidence.utc_time(g["timestamp"])
                                                          + timedelta(minutes=5)).isoformat())],
    "bad_confidence": lambda g, w: [dict(g, confidence="SURE!")],
    "unknown_fingerprint": lambda g, w: [dict(g, content_fingerprint="sha256:0000000000000000")],
    "concept_mismatch": lambda g, w: [dict(g, concept_id="1.1-C01")],
    "same_time_diff_ids": lambda g, w: [g, dict(g, attempt_id="N2", answer=w, correct=False,
                                                mastery_evidence=dict(g["mastery_evidence"], sure_correct=False))],
    "list_session_id": lambda g, w: [dict(g, session_id=["x"])],
    "dict_answer": lambda g, w: [dict(g, answer={"x": 1})],
    "str_answer_miss": lambda g, w: [dict(g, answer="2", correct=False)],
    "dict_attempt_id": lambda g, w: [dict(g, attempt_id={})],
    # found by the 1,000-case neutrality oracle (tools/round14_oracles.py): a copy of an honest row under the SAME id
    # with one field broken makes a contradictory group; callers that pre-filtered rows (bad time, non-string concept)
    # before the ingest step accepted the honest half (tracker / planner / study plan due queues, Adaptive selection)
    "dup_id_bad_timestamp": lambda g, w: [g, dict(g, timestamp="garbage")],
    "dup_id_int_concept": lambda g, w: [g, dict(g, concept_id=1)],
}


def variant_rows(name):
    q = B["Q6502"]
    g = S.prod(q, T - timedelta(days=1), "N", session_id="S")
    return VARIANTS[name](g, q.correct_answer % 4 + 1)


class NeutralityTests(unittest.TestCase):
    """T-C13-02 / T-N1 (and the full-consumer neutrality oracle): a rejected record changes NO consumer output beyond
    the registered diagnostics; it acts exactly like a bare exposure of its item at its time."""
    consumers = sorted(S.CONSUMERS)

    def compare(self, with_rows, bare_rows, names=None):
        h = S.honest_history()
        got = S.Inputs(h.study + with_rows, h.pbq, h.mock, h.ledger, h.now)
        ref = S.Inputs(h.study, h.pbq, h.mock, h.ledger + [b for b in map(S.bare, bare_rows) if b], h.now)
        out = {}
        for name in names or self.consumers:
            ok1, a = S.run(name, got)
            ok2, b = S.run(name, ref)
            self.assertTrue(ok1 and ok2, (name, a if not ok1 else b))
            d = S.meaningful(name, S.diff(a, b))
            if d:
                out[name] = d[:4]
        return out

    def test_every_rejected_variant_is_neutral_on_every_consumer(self):
        bad = {}
        for name in VARIANTS:
            rows = variant_rows(name)
            ctx = ctx_of(S.honest_history().study + rows, ledger=S.honest_history().ledger)
            self.assertEqual(len(ctx.rejected), len(rows), (name, [r["reason"] for r in ctx.rejected]))
            d = self.compare(rows, rows)
            if d:
                bad[name] = d
        self.assertEqual(bad, {})

    def test_schedule_and_due_queues_ignore_rejected_rows(self):  # T-C13-02 (the schedule part, quick)
        names = ["review_schedule", "due_now", "due_+3d", "due_queue", "next_review", "study_plan"]
        bad = {n: self.compare(variant_rows(n), variant_rows(n), names)
               for n in ("dup_id_two_payloads", "invalid_shown_at", "shown_after_answer")}
        self.assertEqual({k: v for k, v in bad.items() if v}, {})

    def test_progress_and_tracker_practice_figures_exclude_rejected_rows(self):  # T-N1 (owner OQ-2)
        rows = variant_rows("stored_true_wrong_answer")
        self.assertEqual(self.compare(rows, rows, ["progress", "tracker"]), {})
        h = S.honest_history()
        rep = S.CONSUMERS["progress"](S.Inputs(h.study + rows, h.pbq, h.mock, h.ledger, h.now))
        self.assertEqual(rep["rejected_rows"], 1, "the rejected count is reported separately")

    def test_pbq_rejected_rows_are_neutral(self):
        h = S.honest_history()
        good = S.prod_pbq(PBQS["PBQ-0009"], T - timedelta(hours=5), "PN")
        for label, row in (("score", dict(good, score=0, fraction=0.0)), ("mode_list", dict(good, mode=["x"])),
                           ("shown_at", dict(good, shown_at="bad")), ("shown_int", dict(good, shown_at=5))):
            with self.subTest(label):
                got = S.Inputs(h.study, h.pbq + [row], h.mock, h.ledger, h.now)
                ref = S.Inputs(h.study, h.pbq, h.mock, h.ledger + [S.bare(row, "pbq")], h.now)
                for name in ("readiness", "pbq_evidence", "tracker", "concept_mastery", "study_plan"):
                    ok1, a = S.run(name, got)
                    ok2, b = S.run(name, ref)
                    self.assertTrue(ok1 and ok2, (name, a, b))
                    self.assertEqual(S.meaningful(name, S.diff(a, b)), [], name)


class IdentityGroupTests(unittest.TestCase):
    """T-C13-03: one identity per record type, decided per GROUP (same attempt id OR same item and time, in any
    order): any two payloads in a group reject every member; exact copies collapse."""

    def rows(self):
        q, o = B["Q3283"], B["Q6506"]
        good = S.prod(q, T - timedelta(days=1), "G")
        bad = dict(good, attempt_id="M", answer=q.correct_answer % 4 + 1, correct=False,
                   mastery_evidence=dict(good["mastery_evidence"], sure_correct=False))  # IMPORTED
        return S.prod(o, T - timedelta(days=3), "O"), good, bad

    def test_same_item_and_time_with_different_ids_rejects_both_in_any_order(self):
        other, good, bad = self.rows()
        for order in ([other, good, bad], [other, bad, good], [bad, other, good]):
            ctx = ctx_of(order)
            self.assertEqual(sorted(r["record"]["attempt_id"] for r in ctx.rejected), ["G", "M"])
            self.assertEqual({r["reason"] for r in ctx.rejected}, {"inconsistent_record"})

    def test_every_consumer_is_order_invariant(self):
        other, good, bad = self.rows()
        h = S.honest_history()
        outs = []
        for order in ([other, good, bad], [bad, good, other]):
            i = S.Inputs(h.study + order, h.pbq, h.mock, h.ledger, h.now)
            outs.append({n: S.run(n, i) for n in S.CONSUMERS})
        self.assertEqual({n: S.diff(outs[0][n], outs[1][n]) for n in S.CONSUMERS if outs[0][n] != outs[1][n]}, {})

    def test_exact_copies_collapse_to_one_accepted_record(self):
        other, good, bad = self.rows()
        ctx = ctx_of([good, dict(good), other])
        self.assertEqual(ctx.rejected, [])
        self.assertEqual(len(ctx.accepted_study), 2)


class OrderIndependenceTests(unittest.TestCase):
    """Order independence across ALL registered consumers: any permutation of the study, PBQ and ledger rows (honest
    plus imported rejected rows) gives identical outputs."""

    def test_permutations_of_every_input_give_identical_outputs(self):
        h = S.honest_history()
        study = h.study + variant_rows("dup_id_two_payloads") + variant_rows("same_time_diff_ids")[1:]
        pbq = h.pbq + [S.prod_pbq(PBQS["PBQ-0009"], T - timedelta(hours=5), "PN")]
        rng = random.Random(14)
        base = None
        for _ in range(3):
            s, p, led = list(study), list(pbq), list(h.ledger) + [S.reveal(B["Q3830"], T - timedelta(hours=3), "H3",
                                                                            sitting="SS")]
            rng.shuffle(s), rng.shuffle(p), rng.shuffle(led)
            out = {n: S.run(n, S.Inputs(s, p, [], led, h.now)) for n in S.CONSUMERS}
            if base is None:
                base = out
            self.assertEqual({n: S.diff(base[n], out[n])[:3] for n in S.CONSUMERS if base[n] != out[n]}, {})


class LinkMetadataConflictTests(unittest.TestCase):
    """T-C13-04: two ledger rows of ONE showing (item, time, owner tag) with contradictory facts leave the showing
    UNOWNED in either order (group-then-decide; never the first row's facts)."""

    def setup(self):
        h, good, bad, targets = [], [], [], []
        for i, (left, right) in enumerate([("Q3830", "Q0090"), ("Q5027", "Q0091")]):
            q, b = B[left], B[right]
            t = T - timedelta(days=2) + timedelta(hours=13 * i)
            h.extend([S.prod(q, t, "A" + str(i), session_id="A" + str(i)),
                      S.prod(b, t + timedelta(minutes=5), "B" + str(i), session_id="B" + str(i))])
            targets.append(h[-1])
            x = S.reveal(q, t + timedelta(seconds=1), "A" + str(i), sitting="A" + str(i))
            good.append(x)
            bad.append(dict(x, content_fingerprint="sha256:bad"))  # IMPORTED
        return h, good, bad, targets

    def test_conflicting_reveal_metadata_is_unowned_in_either_order(self):
        h, good, bad, targets = self.setup()
        expect = [ctx_of(h, ledger=bad).verdict(z).blocker for z in targets]
        self.assertEqual([ctx_of(h, ledger=good).verdict(z).blocker for z in targets], [None, None],
                         "precondition: the honest reveal alone is the answer's own immediate feedback")
        for led in (good + bad, bad + good):
            self.assertEqual([ctx_of(h, ledger=led).verdict(z).blocker for z in targets], expect)

    def test_merged_exposures_decide_the_same_way_in_both_orders(self):
        h, good, bad, targets = self.setup()
        c1 = evidence.collect_exposures(h, (), (), good, (), T)
        c2 = evidence.collect_exposures((), (), (), bad, (), T)
        key = next(k for k in c1.merged(c2, T).meta if k[0] == "Q3830")
        self.assertEqual(c1.merged(c2, T).meta[key], c2.merged(c1, T).meta[key])
        self.assertIsNone(evidence.owner_of(c1.merged(c2, T), key[0], key[2], key[1]))


class SittingNeutralityTests(unittest.TestCase):
    """T-N2: a rejected answer row in a sitting never ends another honest answer's own-reveal exemption."""

    def test_rejected_row_does_not_count_as_the_sittings_next_answer(self):
        q, b, x = B["Q3830"], B["Q0090"], B["Q6502"]
        t = T - timedelta(hours=2)
        A = S.prod(q, t, "A", session_id="S")
        led = [S.reveal(q, t + timedelta(seconds=60), "A", sitting="S")]
        Bt = S.prod(b, t + timedelta(minutes=5), "B", session_id="S2")
        rej = S.prod(x, t + timedelta(seconds=30), "X", session_id="S", answer=x.correct_answer % 4 + 1)
        rej["correct"] = True  # IMPORTED: stored correct with a wrong answer (rejected)
        control = ctx_of([A, Bt], ledger=led)
        got = ctx_of([A, rej, Bt], ledger=led)
        self.assertEqual([r["reason"] for r in got.rejected], ["inconsistent_record"])
        for use in evidence.USES:
            self.assertEqual(got.verdict(Bt, use=use).blocker, control.verdict(Bt, use=use).blocker, use)


class PbqFirstSlotTests(unittest.TestCase):
    """T-N3: the PBQ first attempt is order-invariant and never taken by a rejected row."""

    def test_first_attempt_is_order_invariant_and_never_a_rejected_row(self):
        native = S.prod_pbq(PBQS["PBQ-0002"], T - timedelta(hours=2), "P1")
        later = S.prod_pbq(PBQS["PBQ-0002"], T - timedelta(hours=1), "P2")
        for label, bad in (("mode_list", dict(native, attempt_id="BAD", mode=["x"])),
                           ("bad_score", dict(native, attempt_id="BAD", score=0, fraction=0.0))):
            with self.subTest(label):
                outs = []
                for ph in ([native, bad, later], [bad, native, later], [later, bad, native]):
                    rr = readiness.readiness(QUESTIONS, [], ph, [], S.WEIGHTS, T, session_showings=[])
                    outs.append(rr["pbq"]["by_pbq"])
                self.assertEqual(outs[0], outs[1])
                self.assertEqual(outs[0], outs[2])
                self.assertNotEqual(outs[0], {"PBQ-0002": 0.0}, "a rejected row never supplies the first attempt")


# ================================================================== CYC13-01: totality (type-space fuzz)

FUZZ_VALUES = [None, True, False, 0, 1, -1, 2.5, float("nan"), "", "x", "sure", "2026-11-10T00:00:00+00:00",
               "garbage", [], ["x"], {}, {"a": 1}, [1, 2], 10 ** 20, "Q6502", "PBQ-0002", "mock_exam",
               "reveal_adaptive_session", "reveal_spaced_review", "immediate"]


def fuzz_cases(seed, n):
    """`n` single-field mutations of an honest MCQ, PBQ, ledger or mock row (values from a fixed JSON value set, not a
    grammar copied from the schema), each as an Inputs."""
    rng = random.Random(seed)
    h = S.honest_history()
    mock = {"record_type": "mock_exam", "started_at": (T - timedelta(days=1)).isoformat(),
            "submitted_at": (T - timedelta(days=1) + timedelta(minutes=60)).isoformat(),
            "overall": {"percent": 100.0}, "unseen": {"percent": 100.0},
            "items": [{"kind": "mcq", "id": "Q6506", "points": 1, "max": 1, "correct": True, "chosen":
                       B["Q6506"].correct_answer, "content_fingerprint": evidence.content_fingerprint(B["Q6506"])}]}
    for _ in range(n):
        which = rng.choice(["mcq", "pbq", "led", "mock", "mock_item"])
        study, pbq, led, mocks = list(h.study), list(h.pbq), list(h.ledger), [copy.deepcopy(mock)]
        if which == "mcq":
            row = dict(rng.choice(h.study))
            target = study
        elif which == "pbq":
            row = copy.deepcopy(rng.choice(h.pbq))
            target = pbq
        elif which == "led":
            row = dict(rng.choice(h.ledger))
            target = led
        else:
            row = mocks[0] if which == "mock" else mocks[0]["items"][0]
            target = None
        field = rng.choice(sorted(row) + ["shown_at", "answered_at", "sitting", "owner_attempt_id", "mode",
                                          "reveal_kind", "session_id", "concept_revision", "provisional"])
        row[field] = copy.deepcopy(rng.choice(FUZZ_VALUES))
        if target is not None:
            target.append(row)
        yield which, field, S.Inputs(study, pbq, mocks, led, T)


class TotalityFuzzTests(unittest.TestCase):
    """T-C13-01: no malformed field raises an unhandled exception in ANY registered consumer (only the documented
    history.HistoryFormatError may stop a report). Fixed seed; >= 2,000 consumer calls."""
    SEED, CASES = 20261111, 140
    maxDiff = None

    def test_no_consumer_raises_on_any_malformed_field(self):
        calls, crashes = 0, {}
        for which, field, i in fuzz_cases(self.SEED, self.CASES):
            for name, fn in S.CONSUMERS.items():
                calls += 1
                try:
                    fn(i)
                except history.HistoryFormatError:
                    pass
                except Exception as exc:  # noqa: BLE001 - every other exception is a crash
                    crashes.setdefault((name, which, field, type(exc).__name__), str(exc)[:80])
        self.assertGreaterEqual(calls, 2000)
        self.assertEqual(crashes, {})


# ================================================================== honest acceptance (registry meta-test)

class ProductionWritersAcceptedTests(Workflow):
    """Every production writer's record is ACCEPTED downstream: no rejection, owned reveals, scheduled, eligible."""

    def test_every_writer_record_is_accepted_and_scheduled(self):
        a, sib, other = B["Q0082"], B["Q4017"], B["Q3283"]
        self.adaptive(a, a.correct_answer, "sure")
        Clock.advance(minutes=3)
        self.quiz(other, other.correct_answer % 4 + 1, "unsure")
        Clock.advance(days=8)
        self.quiz(a, a.correct_answer, "sure", where="spaced_review")
        Clock.advance(minutes=10)
        self.quiz(sib, sib.correct_answer, "sure")
        rec = self.pbq(PBQS["PBQ-0002"], S.solution_responses(PBQS["PBQ-0002"]), "sure")
        Clock.advance(minutes=1)
        ctx = self.context()
        self.assertEqual(ctx.rejected, [])
        self.assertEqual(len(ctx.accepted_study), len(self.hist()))
        self.assertEqual([r["attempt_id"] for r in ctx.accepted_pbq], [rec["attempt_id"]])
        self.assertTrue(all(ctx.verdict(r, use="status").blocker is None for r in self.hist()))
        due = learning.review_schedule(self.hist(), {q.concept_id for q in QUESTIONS}, Clock.current)
        self.assertTrue({a.concept_id, other.concept_id} <= set(due))
        owned = [evidence.owner_of(ctx.exposures, r["item_id"], tag, evidence.utc_time(r["timestamp"]))
                 for r in ws.read_exposure_ledger() if r.get("reveal_kind") == "immediate"
                 for x, tag in ctx.exposures.tagged.get(r["item_id"], ()) if x == evidence.utc_time(r["timestamp"])
                 and tag[0] == "reveal"]
        self.assertTrue(owned and all(owned), owned)


REJECTION_RULES = {  # rule id -> the test that shows it rejects, the test that shows production records pass
    **{f"mcq_schema.{n}": {"rejects": "tests.test_round13.StoredOutcomeRejectionTests",
                           "accepts": "tests.test_round14.ProductionWritersAcceptedTests"
                                      ".test_every_writer_record_is_accepted_and_scheduled"}
       for n in ("cleaned", "confidence", "attempt_id", "fingerprint_type", "field_types", "concept", "answer",
                 "outcome", "derived_sure_correct")},
    "mcq_schema.version": {"rejects": "tests.test_round14.VersionGraphIntegrityTests"
                                      ".test_graded_edit_voids_evidence_on_the_previous_version",
                           "accepts": "tests.test_round14.VersionGraphIntegrityTests"
                                      ".test_a_documented_transition_path_is_accepted"},
    **{f"pbq_schema.{n}": {"rejects": "tests.test_round14.NeutralityTests.test_pbq_rejected_rows_are_neutral",
                           "accepts": "tests.test_round14.ProductionWritersAcceptedTests"
                                      ".test_every_writer_record_is_accepted_and_scheduled"}
       for n in ("cleaned", "confidence", "attempt_id", "fingerprint_type", "field_types", "version", "scores",
                 "regrade")},
    **{f"blocker.{b}": {"rejects": "tests.test_round14.NeutralityTests"
                                   ".test_every_rejected_variant_is_neutral_on_every_consumer",
                        "accepts": "tests.test_round14.ProductionWritersAcceptedTests"
                                   ".test_every_writer_record_is_accepted_and_scheduled"}
       for b in ("inconsistent_record", "unverified_version", "concept_mismatch", "invalid_shown_time",
                 "malformed_field", "no_timestamp")},
    **{f"mock.{r}": {"rejects": "tests.test_round13.MockPbqAuthoritativeSourceTests",
                     "accepts": "tests.test_round14.HonestMockQualifiesTests"
                                ".test_honest_full_partial_and_blank_mocks_qualify"}
       for r in getattr(readiness, "MOCK_REJECTION_REASONS", ())},
    # overnight 2026-11-12: rule-specific pairs (CYC14-01/03/05 showed the generic pair above missed honest shapes)
    "mock.item_inconsistent_record": {
        "rejects": "tests.test_overnight_fixes.UnansweredMcqMockTests"
                   ".test_imported_unanswered_item_with_points_or_choice_is_still_rejected",
        "accepts": "tests.test_overnight_fixes.UnansweredMcqMockTests"
                   ".test_honest_mock_with_unanswered_mcqs_is_not_inconsistent"},
    "mock.item_pbq_unverifiable": {
        "rejects": "tests.test_overnight_fixes.AnsweredZeroScorePbqTests"
                   ".test_imported_answered_zero_score_pbq_without_native_row_is_unverifiable",
        "accepts": "tests.test_overnight_fixes.AnsweredZeroScorePbqTests.test_honest_zero_score_pbq_mock_qualifies"},
    "mock.malformed_item_id": {
        "rejects": "tests.test_overnight_fixes.NonStringMockItemIdTests"
                   ".test_list_valued_mock_item_id_rejects_the_mock_without_crashing",
        "accepts": "tests.test_round14.HonestMockQualifiesTests.test_honest_full_partial_and_blank_mocks_qualify"},
    "identity": {"rejects": "tests.test_round14.IdentityGroupTests",
                 "accepts": "tests.test_round14.IdentityGroupTests.test_exact_copies_collapse_to_one_accepted_record"},
    "link": {"rejects": "tests.test_round14.LinkMetadataConflictTests",
             "accepts": "tests.test_round14.ProductionWritersAcceptedTests"
                        ".test_every_writer_record_is_accepted_and_scheduled"},
    "exemption": {"rejects": "tests.test_round13.OwnAnswerExemptionScopeTests",
                  "accepts": "tests.test_round14.SpacedReviewRevealKindTests"
                             ".test_sibling_after_a_spaced_review_answer_is_not_a_revealed_repeat"},
    "revision_integrity": {"rejects": "tests.test_round14.VersionGraphIntegrityTests"
                                      ".test_unrecorded_edits_after_a_recorded_revision_are_detected_on_every_"
                                      "revised_item",
                           "accepts": "tests.test_round14.VersionGraphIntegrityTests"
                                      ".test_a_documented_transition_path_is_accepted"},
}


class RejectionRuleRegistryTests(unittest.TestCase):
    """Every rejection / blocker rule enumerated FROM THE CODE has a named rejection test AND a named honest-acceptance
    test (a production-written record that is accepted)."""

    @staticmethod
    def code_rules():
        rules = {f"mcq_schema.{n}" for n, _ in evidence.MCQ_SCHEMA} | {f"pbq_schema.{n}" for n, _ in evidence.PBQ_SCHEMA}
        rules |= {f"blocker.{b}" for b in evidence.REJECTION_BLOCKERS}
        rules |= {f"mock.{r}" for r in readiness.MOCK_REJECTION_REASONS}
        return rules | {"identity", "link", "exemption", "revision_integrity"}

    def test_every_rule_has_a_rejection_and_an_acceptance_test(self):
        missing = sorted(self.code_rules() - set(REJECTION_RULES))
        self.assertEqual(missing, [])
        import importlib
        for rule, entry in REJECTION_RULES.items():
            for side in ("rejects", "accepts"):
                parts = entry[side].split(".")
                mod = importlib.import_module(".".join(parts[:2]))
                obj = mod
                for p in parts[2:]:
                    obj = getattr(obj, p, None)
                    self.assertIsNotNone(obj, f"{rule}: {side} test {entry[side]} does not exist")

    def test_mock_rejection_reasons_listed_in_code_are_complete(self):
        tree = ast.parse((SRC / "readiness.py").read_text(encoding="utf-8"))
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "mock_evidence")
        found = {n.args[0].value for n in ast.walk(fn) if isinstance(n, ast.Call)
                 and getattr(n.func, "attr", None) == "append" and n.args and isinstance(n.args[0], ast.Constant)
                 and isinstance(n.args[0].value, str)}
        self.assertTrue(found <= set(readiness.MOCK_REJECTION_REASONS), found - set(readiness.MOCK_REJECTION_REASONS))


# ================================================================== B4: source-scanning guards

class SourceGuardTests(unittest.TestCase):
    def test_no_attempt_verdict_call_outside_evidence(self):
        bad = [f"{mod}:{call.lineno} {_enclosing(tree, call)}" for mod, tree in _modules() if mod != "evidence.py"
               for name, call in _calls(tree, {"attempt_verdict"})]
        self.assertEqual(bad, [])

    def test_learning_conforming_rows_is_gone(self):
        self.assertFalse(hasattr(learning, "conforming_rows"))

    def test_consumers_read_only_record_fields_the_schema_types(self):
        """Field coverage: any record field a production writer writes that a consumer module reads as a string key
        must be a field the schema types (evidence.RECORD_FIELDS)."""
        writer_fields = set(S.prod(B["Q3283"], T, "x")) | set(S.prod_pbq(PBQS["PBQ-0002"], T, "y"))
        writer_fields |= {"shown_at", "answered_at", "sitting", "owner_attempt_id", "session_id", "provisional",
                          "source", "adaptive_decision", "interface", "mode", "concept_revision"}
        consumers = ("learning.py", "progress.py", "readiness.py", "readiness_tracker.py", "study_plan.py",
                     "adaptive_session.py", "mastery.py", "planner.py", "coverage.py", "main.py", "web_service.py")
        bad = set()
        for mod, tree in _modules():
            if mod not in consumers:
                continue
            for node in ast.walk(tree):
                key = None
                if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "get" and node.args \
                        and isinstance(node.args[0], ast.Constant):
                    key = node.args[0].value
                elif isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
                    key = node.slice.value
                if isinstance(key, str) and key in writer_fields and key not in evidence.RECORD_FIELDS:
                    bad.add(f"{mod}:{key}")
        self.assertEqual(sorted(bad), [])



class PbqRevisionRowTests(unittest.TestCase):
    """FL-11a (2026-11-12): every PBQ with a recorded revision row: the rows name live PBQs, an unrecorded edit after
    the recorded revision is detected, and an attempt on the replaced version is SUPERSEDED (historical practice)."""

    def test_pbq_rows_name_live_pbqs_and_unrecorded_edits_are_detected(self):
        import copy
        live = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
        base, revs = evidence.load_content_baseline(), evidence.load_content_revisions()
        self.assertTrue(PBQ_REVISION_ROWS)
        missed = []
        for pid in sorted({r["question_id"] for r in PBQ_REVISION_ROWS}):
            self.assertIn(pid, live)
            edited = copy.deepcopy(live[pid])
            edited["scenario"] = edited["scenario"] + " UNRECORDED EDIT"
            pbqs = [edited if x["pbq_id"] == pid else x for x in live.values()]
            if not [p for p in evidence.revision_integrity(base, QUESTIONS, pbqs, revs) if p.startswith(pid + ":")]:
                missed.append(pid)
        self.assertEqual(missed, [])

    def test_every_replaced_version_is_superseded(self):
        live = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
        revs = evidence.load_content_revisions()
        bad = []
        for row in PBQ_REVISION_ROWS:
            current = evidence.pbq_fingerprints(live[row["question_id"]])
            for fp in row["invalidated_fingerprints"]:
                cls = evidence.version_class(revs, row["question_id"], fp, current)
                if cls != "superseded":
                    bad.append((row["question_id"], fp, cls))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
