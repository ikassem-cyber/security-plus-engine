"""Repair round 13 regression tests (2026-11-11): the owner decisions of 2026-11-11 (docs/completion/resume-checkpoint.md
"OWNER DECISIONS"; evidence-spec.md decision log) and root-cause investigation #2 K1-K7. Every test fails on the
pre-round-13 tree (round11-traceability.md, "Round 13"). Property tests P1-P7 are in test_round13_properties.py.

Production writers under the round-11 controlled clock in temp dirs; rows written by hand are labelled IMPORTED (an
imported, merged or hand-edited file: Q1/Q8 trust boundary). data/user is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never write into a pre-set learner data dir
import copy
import dataclasses
import json
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, learning, mastery, mock_exam, pbq as pbq_engine, readiness
from security_plus_engine import readiness_tracker as rt, reveal_gate as gate, test_sessions as ts
from security_plus_engine import web_service as ws
from tests.round11_harness import Clock, Workflow, wrong
from tests.test_round10_repairs import T

B = {q.question_id: q for q in QUESTIONS}
PBQS = {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}
ROOT = Path(__file__).resolve().parents[1]


def a(q, t, aid, **kw):
    """The cycle-12 auditor's row shape (IMPORTED when changed by **kw)."""
    r = dict(question_id=q.question_id, concept_id=q.concept_id, answer=q.correct_answer, correct=True,
             confidence="sure", timestamp=t.isoformat(), content_fingerprint=evidence.content_fingerprint(q),
             attempt_id=aid, session_id="S")
    r.update(kw)
    return r


def consumers(rows, ledger=(), now=T, q=None):
    q = q or B["Q3283"]
    ctx = evidence.build_context(QUESTIONS, rows, ledger=list(ledger), now=now)
    m = mastery.concept_mastery(QUESTIONS, rows, now=now, exposures=ctx.exposures)[q.concept_id]
    s = learning.learning_state(rows, {q.concept_id}, now, context=ctx)[q.concept_id]
    return ctx, m, s


# ============================================================ Q5 + the stored-wrong-answer rule (K2), CYC12-04 (K3, Q2)

class StoredOutcomeRejectionTests(unittest.TestCase):
    base = staticmethod(lambda: [a(B["Q3283"], T - timedelta(days=3), "A"), a(B["Q6506"], T - timedelta(days=1), "B")])

    def check_rejected(self, bad, reason):
        q = B["Q3283"]
        clean_ctx, cm, cs = consumers(self.base())
        ctx, m, s = consumers(self.base() + [bad])
        self.assertEqual(ctx.verdict(bad).blocker, reason)
        self.assertEqual((m["advanced"]["level"], s["status"], s["distinct_sure_correct"]),
                         (cm["advanced"]["level"], cs["status"], cs["distinct_sure_correct"]), "no credit, no penalty")
        self.assertEqual(s["questions"][q.question_id]["due"], cs["questions"][q.question_id]["due"],
                         "Q2: an invalid record never changes the review schedule")
        self.assertIn(bad["attempt_id"], [r["record"].get("attempt_id") for r in ctx.rejected],
                      "the raw record stays available for diagnostics")

    def test_stored_incorrect_whose_answer_is_the_key_is_rejected(self):
        q = B["Q3283"]
        self.check_rejected(a(q, T - timedelta(hours=1), "C", correct=False), "inconsistent_record")  # IMPORTED

    def test_unusable_answer_misses_are_rejected(self):  # CYC12-04
        q = B["Q3283"]
        for label, choice in (("null_answer", None), ("non_option", 99), ("string", "2"), ("bool", True)):
            with self.subTest(label):
                self.check_rejected(a(q, T - timedelta(hours=1), "C", answer=choice, correct=False),
                                    "inconsistent_record")

    def test_malformed_fields_are_rejected_not_reinterpreted(self):  # K1: never silently trust imported data
        q = B["Q3283"]
        for label, change in (("confidence", {"confidence": "certain"}), ("fingerprint_type", {"content_fingerprint": 7}),
                              ("derived_field", {"mastery_evidence": {"policy_version": 1, "sure_correct": False}})):
            with self.subTest(label):
                bad = a(q, T - timedelta(hours=1), "C", **change)
                ctx, _, _ = consumers(self.base() + [bad])
                self.assertIsNotNone(ctx.verdict(bad).blocker)
                self.assertIn(ctx.verdict(bad).blocker, evidence.NONCONFORMING_BLOCKERS)


class DuplicateIdentityOrderTests(unittest.TestCase):  # CYC12-03
    def run_order(self, correct_first):
        rows, targets = [], []
        for i, (qa, qb) in enumerate([("Q3830", "Q0090"), ("Q5027", "Q0091")]):
            q, b = B[qa], B[qb]
            at = T - timedelta(days=2) + timedelta(hours=13 * i)
            good = a(q, at, f"D{i}")
            bad = dict(good, answer=wrong(q), correct=False)  # IMPORTED: one attempt id, two payloads
            z = a(b, at + timedelta(hours=1), f"Z{i}")
            rows.extend(([good, bad] if correct_first else [bad, good]) + [z])
            targets.append(z)
        c = evidence.build_context(QUESTIONS, rows, now=T)
        m = mastery.concept_mastery(QUESTIONS, rows, now=T, pbqs=[])
        return ([c.verdict(z).blocker for z in targets],
                m.get("1.2-C19", {}).get("understanding", {}).get("level", "absent"))

    def test_contradictory_payloads_under_one_id_are_order_independent(self):
        self.assertEqual(self.run_order(True), self.run_order(False))
        self.assertEqual(self.run_order(True)[0], ["revealed_repeat"] * 2)

    def test_exact_duplicates_still_collapse(self):
        q = B["Q6502"]
        row = a(q, T - timedelta(days=1), "X")
        c = evidence.build_context(QUESTIONS, [dict(row), dict(row)], now=T)
        self.assertEqual([c.verdict(r).blocker for r in (row, row)], [None, None])


class LinkContradictionTests(unittest.TestCase):  # CYC12-02, Q6
    def test_contradictory_reveal_links_never_establish_an_exemption(self):
        q, b = B["Q3830"], B["Q0090"]
        h = [a(q, T - timedelta(days=3), "old"), a(b, T - timedelta(days=1), "target")]
        for label in ("explicit_bad_fp", "legacy_bad_fp", "explicit_bad_session"):
            r = dict(record_type="exposure", item_id=q.question_id, timestamp=(T - timedelta(days=2)).isoformat(),
                     context="reveal_adaptive_session", sitting="S",
                     exposure_id=f"reveal_adaptive_session:S:old:{q.question_id}", content_fingerprint="sha256:bad")
            if label != "legacy_bad_fp":
                r["attempt_id"] = "old"
            if label == "explicit_bad_session":
                r.update(content_fingerprint=evidence.content_fingerprint(q), session_id="OTHER", sitting="OTHER")
            c = evidence.build_context(QUESTIONS, h, ledger=[r], now=T)
            with self.subTest(label):
                self.assertEqual((c.verdict(h[-1]).blocker, c.verdict(h[-1], use="first_attempt").blocker),
                                 ("revealed_repeat", "prior_exposure"))
                self.assertIsNone(c.verdict(h[0]).blocker, "a bad foreign row voids the link, not the answer")

    def test_legacy_reveal_is_owned_only_through_an_exact_answer_reference(self):  # Q6
        q, b = B["Q3830"], B["Q0090"]
        t = T - timedelta(hours=2)
        rows = [a(q, t, "A1"), a(b, t + timedelta(minutes=5), "B1")]
        for ref, expect in (("A1", None), ("0", "revealed_repeat")):
            led = [dict(record_type="exposure", item_id=q.question_id, timestamp=(t + timedelta(seconds=1)).isoformat(),
                        context="reveal_adaptive_quiz", sitting="A1",  # legacy shape: no attempt_id field
                        exposure_id=f"reveal_adaptive_quiz:A1:{ref}:{q.question_id}")]  # round 14: a closed-table name
            with self.subTest(ref=ref):
                self.assertEqual(evidence.build_context(QUESTIONS, rows, ledger=led, now=T).verdict(rows[1]).blocker,
                                 expect)


# ============================================================ Q3 (CYC12-05): support from accepted evidence only

class SupportFromAcceptedEvidenceTests(unittest.TestCase):
    def test_rejected_or_repeat_rows_never_move_support(self):
        S = T - timedelta(days=45)
        q, o = B["Q6502"], B["Q6960"]
        base = [a(q, S + timedelta(days=d), f"q{d}") for d in (0, 1, 4, 11, 33)] + \
            [a(o, S + timedelta(days=35), "other")]
        extra = a(q, S + timedelta(days=25), "extra")
        led = [dict(record_type="exposure", item_id=q.question_id, timestamp=(S + timedelta(days=24)).isoformat())]
        out = {}
        for label, row in (("clean", None), ("unverified_added", dict(extra, content_fingerprint="sha256:unknown")),
                           ("revealed_repeat_added", extra)):
            h = base + ([] if row is None else [row])
            c = evidence.build_context(QUESTIONS, h, ledger=led, now=T)
            s = learning.learning_state(h, {q.concept_id}, T, context=c)[q.concept_id]
            tr = rt.build_tracker(QUESTIONS, h, [], [], led, now=T, session_showings=[], matrix={})
            out[label] = (s["questions"][q.question_id]["strong_at"], s["status"],
                          tr["concepts"][q.concept_id]["supported"])
        self.assertEqual(out["unverified_added"], out["clean"])
        self.assertEqual(out["revealed_repeat_added"], out["clean"])
        self.assertEqual(out["clean"][1:], ("supported", True))


# ============================================================ Q7 (CYC12-01): the original PBQ response record decides

class MockPbqAuthoritativeSourceTests(Workflow):
    def sitting(self, forge):
        p = PBQS["PBQ-0002"]
        responses = {t["task_id"]: copy.deepcopy(t["solution"]) for t in p["tasks"]}
        responses["T1"].append("L00")
        responses["T2"]["A1"] = "benign"
        profile = mock_exam.load_profile()
        form = mock_exam.assemble_form(QUESTIONS, [p], [], [], profile, 42, total_items=90, pbq_count=1)
        start = Clock.current
        s = mock_exam.MockExamSession(form, start)
        for i, it in enumerate(form["items"]):
            s.responses[i] = responses if it["kind"] == "pbq" else B[it["id"]].correct_answer
            s.confidence[i] = "sure"
        Clock.advance(minutes=60)
        s.submit(Clock.current)
        result = mock_exam.score_session(s, B, {p["pbq_id"]: p}, profile)
        row = next(r for r in result["items"] if r["kind"] == "pbq")
        native, _ = ws.record_pbq_attempt(p, row["result"], "sure", f"mock-{start.isoformat()}-{p['pbq_id']}",
                                          mode="mock_exam", shown_at=start.isoformat(),
                                          content_fingerprint=row.get("content_fingerprint"),
                                          responses=responses)  # what page_mock writes
        rec = mock_exam.mock_record(result)
        if forge:  # IMPORTED: the persisted mock record's PBQ points raised to full marks
            it = next(x for x in rec["items"] if x["kind"] == "pbq")
            it.update(points=it["max"], correct=True)
            rec["overall"]["percent"] = round(100 * sum(x["points"] for x in rec["items"])
                                              / sum(x["max"] for x in rec["items"]), 1)
        return p, native, rec

    def test_mock_points_never_outrank_the_native_response_record(self):
        p, native, rec = self.sitting(forge=False)
        honest = readiness.pbq_evidence([native], Clock.current, mock_history=[rec])["by_pbq"]
        p, native2, forged = self.sitting(forge=True)
        got = readiness.pbq_evidence([native2], Clock.current, mock_history=[forged])["by_pbq"]
        self.assertEqual(got, {p["pbq_id"]: round(100 * native2["fraction"], 1)})
        self.assertEqual(honest, {p["pbq_id"]: round(100 * native["fraction"], 1)})
        mr = readiness.mock_evidence([forged], Clock.current, questions=QUESTIONS, validated_ids=set(B),
                                     duration_minutes=90, pbq_history=[native2])["results"][0]
        self.assertFalse(mr["qualifying"])
        self.assertIn("item_inconsistent_record", mr["rejected"])

    def test_a_mock_pbq_without_its_response_record_gives_no_score(self):
        p, native, rec = self.sitting(forge=False)
        self.assertEqual(readiness.pbq_evidence([], Clock.current, mock_history=[rec])["by_pbq"], {},
                         "unverifiable mock points are exposure only")


# ============================================================ K6 / Q4 (MODES11-01): the own-answer exemption bound

class OwnAnswerExemptionScopeTests(unittest.TestCase):
    """evidence.own_answer_exempt, alone: which showings of a qualifying mate answer are exempt."""

    def setUp(self):
        self.q, self.sib = B["Q3830"], B["Q0090"]
        self.t = T - timedelta(days=2)
        self.ans = a(self.q, self.t, "M", session_id="SESS")

    def exempt(self, row):
        ex = evidence.build_context(QUESTIONS, [self.ans], ledger=[row], now=self.t + timedelta(days=30)).exposures
        t = evidence.utc_time(row["timestamp"])
        tag = next(tag for x, tag in ex.tagged[self.q.question_id] if x == t and tag[0] != "attempt")
        return evidence.own_answer_exempt(ex, self.q.question_id, t, tag, "M")

    def reveal(self, dt, context="reveal_adaptive_session", sitting="SESS", **kw):
        return dict(record_type="exposure", item_id=self.q.question_id, timestamp=(self.t + dt).isoformat(),
                    context=context, sitting=sitting, attempt_id="M",
                    content_fingerprint=evidence.content_fingerprint(self.q),
                    exposure_id=f"{context}:{sitting}:M:x:{self.q.question_id}", **kw)

    def test_own_showing_and_immediate_reveal_in_the_same_sitting(self):
        self.assertTrue(self.exempt(dict(record_type="exposure", item_id=self.q.question_id,
                                         timestamp=(self.t - timedelta(seconds=30)).isoformat(),
                                         context="adaptive_open", owner_attempt_id="M", session_id="SESS",
                                         exposure_id=f"adaptive_shown:SESS:M:{self.q.question_id}")))
        self.assertTrue(self.exempt(self.reveal(timedelta(seconds=2))))

    def test_results_page_reopened_later_is_never_exempt(self):
        self.assertFalse(self.exempt(self.reveal(timedelta(days=10), context="reveal_custom_quiz_review")))
        self.assertFalse(self.exempt(self.reveal(timedelta(minutes=5), context="reveal_custom_quiz_review")))

    def test_reveal_in_another_sitting_or_after_the_sitting_is_not_exempt(self):
        self.assertFalse(self.exempt(self.reveal(timedelta(seconds=2), sitting="OTHER")))
        self.assertFalse(self.exempt(self.reveal(timedelta(days=8))))


class ReopenedResultsPageWorkflowTests(Workflow):
    """MODES11-01 end to end: a finished Custom Quiz's results reopened 10 days later re-display A's key."""

    def test_sibling_after_a_reopened_results_page_is_not_evidence(self):
        ui = evidence.UnitIndex(QUESTIONS)
        plan = ts.build_session({"objectives": ["2.1"]}, 20, mode="custom_quiz", seed=1, feedback="immediate")
        state = ts.start_session(plan, accept_shortfall=True)
        planned = {it["id"] for it in state["items"]}
        i, A, sib = next((k, B[it["id"]], B[m]) for k, it in enumerate(state["items"]) if it["kind"] == "mcq"
                         for m in ui.mates(it["id"]) if m not in planned and ts.eligible_mcq(B[m]))
        Clock.advance(seconds=20)
        ts.answer_mcq(state, i, A.correct_answer, "sure")
        Clock.advance(minutes=2)
        ts.finish_session("custom_quiz", state["session_id"])
        Clock.advance(days=10)
        gate.session_review(ts.load_session("custom_quiz"))  # the results page, reopened
        Clock.advance(minutes=5)
        rec, _ = ws.record_attempt(sib, sib.correct_answer, "sure", "sib-late")
        Clock.advance(minutes=1)
        ctx = self.context()
        self.assertEqual((ctx.verdict(rec).blocker, ctx.verdict(rec, use="first_attempt").blocker),
                         ("revealed_repeat", "prior_exposure"))


# ============================================================ Q9: revision integrity

class RevisionIntegrityTests(unittest.TestCase):
    def test_the_committed_baseline_matches_the_bank_or_a_revision_row(self):
        problems = evidence.revision_integrity(evidence.load_content_baseline(), QUESTIONS, pbq_engine.load_pbqs(),
                                               evidence.load_content_revisions())
        self.assertEqual(problems, [])

    def test_an_unrecorded_content_change_is_detected_and_old_evidence_is_invalid(self):
        base = evidence.load_content_baseline()
        q = B["Q6502"]
        edited = dataclasses.replace(q, prompt=q.prompt + " (edited)")
        bank = [edited if x.question_id == q.question_id else x for x in QUESTIONS]
        self.assertTrue(any(q.question_id in p for p in evidence.revision_integrity(base, bank, [], {})))
        old = a(q, T - timedelta(days=1), "OLD")
        self.assertEqual(evidence.build_context(bank, [old], now=T).verdict(old).blocker, "unverified_version")
        shown = dataclasses.replace(q, explanation=q.explanation + " (reworded)")  # learner-visible, not graded
        bank2 = [shown if x.question_id == q.question_id else x for x in QUESTIONS]
        self.assertTrue(any(q.question_id in p for p in evidence.revision_integrity(base, bank2, [], {})))
        rev = {q.question_id: [{"question_id": q.question_id, "revised_at": T, "invalidates_prior_evidence": True,
                                "reason": "edited", "invalidated_fingerprints": [evidence.content_fingerprint(q)],
                                "previous_fingerprint": evidence.content_fingerprint(q),
                                # round 14 (A2): a row documents the TRANSITION (naming the old version is not enough)
                                "fingerprint_after": evidence.content_fingerprint(edited),
                                "previous_display_fingerprint": base["mcq"][q.question_id]["display"]}]}
        self.assertEqual([p for p in evidence.revision_integrity(base, bank, [], rev) if q.question_id in p], [])
        self.assertEqual(evidence.build_context(bank, [old], now=T, revisions=rev).verdict(old).blocker,
                         "superseded_version")

    def test_pbq_changes_are_detected_too(self):
        base = evidence.load_content_baseline()
        p = copy.deepcopy(PBQS["PBQ-0002"])
        p["debrief"] = str(p.get("debrief")) + " (edited)"  # learner-visible: part of the PBQ's version
        self.assertTrue(any("PBQ-0002" in x for x in evidence.revision_integrity(base, [], [p], {})))


# ============================================================ C9 labels (no outcome change)

class EvidenceKindLabelTests(Workflow):
    def test_practice_is_labelled_apart_from_new_independent_evidence(self):
        q = B["Q6502"]
        first = self.quiz(q, q.correct_answer, "sure")
        Clock.advance(hours=1)
        rep = self.quiz(q, q.correct_answer, "sure")
        Clock.advance(days=8)
        late = self.quiz(q, q.correct_answer, "sure")
        Clock.advance(minutes=1)
        ctx = self.context()
        self.assertEqual([evidence.evidence_kind(ctx, r) for r in (first, rep, late)],
                         ["new_independent_evidence", "spaced_review_practice", "delayed_retrieval_of_known_item"])
        tr = self.tracker()
        self.assertEqual(tr["evidence_accounting"]["mcq"]["evidence_kinds"],
                         {"new_independent_evidence": 1, "spaced_review_practice": 1,
                          "delayed_retrieval_of_known_item": 1})


# ============================================================ K1: an imported malformed file

class ImportedMalformedFileTests(Workflow):
    def test_malformed_rows_fail_safely_and_deterministically_on_every_consumer(self):
        q, o = B["Q3283"], B["Q6506"]
        good = [a(q, Clock.current - timedelta(days=3), "A"), a(o, Clock.current - timedelta(days=1), "B")]
        bad = [a(q, Clock.current - timedelta(hours=k), f"X{k}", **chg) for k, chg in enumerate((
            {"answer": "2", "correct": False}, {"answer": None, "correct": False}, {"answer": True},
            {"confidence": ["sure"]}, {"confidence": "maybe"}, {"content_fingerprint": 12}, {"correct": "yes"},
            {"shown_at": "not a time"}, {"concept_id": "9.9-C99"}), start=1)]
        outs = []
        for rows in (good + bad, list(reversed(good + bad)), good):
            self.write_hist(rows)
            ctx = self.context()
            m = self.mastery(q.concept_id)
            s = learning.learning_state(self.hist(), {q.concept_id}, Clock.current, context=ctx)[q.concept_id]
            tr = self.tracker()
            outs.append((m["advanced"]["level"], s["status"], tr["concepts"][q.concept_id]["supported"],
                         tr["evidence_accounting"]["mcq"]["positive_evidence"],
                         tr["evidence_accounting"]["mcq"]["negative_evidence"]))
        self.assertEqual(outs[0], outs[1], "order independent")
        self.assertEqual(outs[0], outs[2], "no credit and no penalty from the malformed rows")


if __name__ == "__main__":
    unittest.main()
