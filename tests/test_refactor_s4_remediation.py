"""Evidence refactor stage S4 remediation (2026-11-16): the independent review advisory-s4-20261114 (ADVS4-01..04) and
its two surviving mutants, against the SHADOW queries (src/security_plus_engine/evidence_queries.py). Production code is
not changed; every comparison is the shadow against production's attempt_verdict / own_answer_exempt.

  StatusCacheTests          ADVS4-01: an identical payload accepted as an MCQ AND as a PBQ is judged per record type,
                            in either query order.
  PerCallInputTests         ADVS4-02: the shadow verdict takes production's per-call inputs `positive` and
                            `window_start` (PBQ mastery passes positivity; stale evidence), for both uses.
  CorpusPerCallTests        ADVS4-02: the round-14 corpus differential beyond default arguments.
  UnknownConfidenceTests    ADVS4-03: a stored null confidence compares as production compares it, under any policy.
  RuleCOwnershipTests       ADVS4-04: Rule C's own-showing exclusion is owner-aware and its recursive exemptions go
                            through the one exempt() policy.
  SurvivingMutantTests      the reviewer's two surviving mutants: the immediate-reveal TTL boundary, and future answers
                            in the sitting index.
Synthetic data only. Learner data (data/user) is never read or written."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # noqa: E702
import unittest
from datetime import timedelta

from security_plus_engine import evidence, evidence_ingest as I, evidence_queries as Q
from tests import test_refactor_s3_typing as S3
from tests.round14_support import B, PBQS, QUESTIONS, T, bare, prod, prod_pbq, reveal
from tests.test_refactor_s4_queries import corpus_case, pbq_map


def build(study=(), pbq=(), ledger=(), now=T, policy=None):
    """(production context, shadow ledger, shadow queries) for one synthetic history."""
    ctx = evidence.build_context(QUESTIONS, study, pbq, ledger=ledger, now=now, policy=policy)
    led = I.ingest(study, pbq, (), ledger, questions=ctx.questions, pbqs=ctx.pbqs, revisions=ctx.revisions, now=now)
    q = Q.LedgerQueries(led, list(ctx.accepted_study) + list(ctx.accepted_pbq), units=ctx.unit_index,
                        status=Q.status_from(ctx, "no_review_info"), policy=ctx.policy, now=now, pbqs=ctx.pbqs)
    return ctx, led, q


def event_of(led, row, kind):
    sha = I.canonical_sha256(evidence._canon(row))
    pool = led.answers if kind == "mcq" else led.pbq_responses
    return next(e for e in pool if e.source.sha256 == sha)


class StatusCacheTests(unittest.TestCase):
    def test_one_payload_as_mcq_and_pbq_is_judged_per_type_in_either_order(self):
        t = T + timedelta(days=1)
        r = {**prod(B["Q2285"], t, "SHARED"), **prod_pbq(PBQS["PBQ-0001"], t, "SHARED")}
        r.pop("content_fingerprint")
        now = T + timedelta(days=2)
        ctx, led, _ = build([r], [r], now=now)
        self.assertEqual((len(ctx.accepted_study), len(ctx.accepted_pbq)), (1, 1), "both records accepted")
        want = {k: ctx.verdict(r, use="status", kind=k).blocker for k in ("mcq", "pbq")}
        self.assertEqual(want, {"mcq": "retired", "pbq": None}, "fixture: production judges the types differently")
        for order in (("mcq", "pbq"), ("pbq", "mcq")):
            _, led, q = build([r], [r], now=now)
            with self.subTest(order=order):
                got = {k: q.status(event_of(led, r, k)).blocker for k in order}
                self.assertEqual(got, want)


class PerCallInputTests(unittest.TestCase):
    def test_pbq_positivity_passed_by_the_caller(self):
        p = PBQS["PBQ-0002"]
        t = T - timedelta(days=1)
        row = prod_pbq(p, t, "P")
        shown = bare(prod_pbq(p, t - timedelta(hours=1), "X"), "pbq")
        ctx, led, q = build(pbq=[row], ledger=[shown])
        self.assertEqual(len(ctx.accepted_pbq), 1)
        e = event_of(led, row, "pbq")
        for positive in (None, True, False):
            with self.subTest(positive=positive):
                want = ctx.verdict(row, use="evidence", kind="pbq", positive=positive).blocker
                self.assertEqual(q.verdict(e, Q.EVIDENCE, positive=positive), want)
        self.assertEqual(ctx.verdict(row, use="evidence", kind="pbq", positive=True).blocker, "revealed_repeat",
                         "fixture: the caller's positivity makes the earlier showing count")

    def test_window_start_makes_old_evidence_stale_in_both_uses(self):
        row = prod(B["Q3283"], T - timedelta(days=9), "A")
        ctx, led, q = build([row])
        e = event_of(led, row, "mcq")
        for window in (None, T - timedelta(days=7), T - timedelta(days=10)):
            for use in (Q.EVIDENCE, Q.FIRST_ATTEMPT):
                with self.subTest(window=window, use=use):
                    want = ctx.verdict(row, use=use, window_start=window).blocker
                    self.assertEqual(q.verdict(e, use, window_start=window), want)
        self.assertEqual(ctx.verdict(row, window_start=T - timedelta(days=7)).blocker, "stale")


class CorpusPerCallTests(unittest.TestCase):
    """ADVS4-02: the corpus differential with production's per-call inputs (not only default arguments)."""

    def test_positive_and_window_start_identical_across_the_corpus(self):
        histories = S3._Corpus.load()
        pmap = pbq_map(S3.PBQS)
        diffs, compared = [], 0
        for name, study, pbq, mock, ledger, now, questions in histories:
            case, _ = corpus_case(study, pbq, mock, ledger, now, questions)
            if case is None:
                continue
            exp, acc, units, q, events, qs = case
            window = now - timedelta(days=7)
            for rule in ("status_valid", "key_honest"):
                for kind, rows in (("mcq", acc.study), ("pbq", acc.pbq)):
                    for r in rows:
                        e = events[I.canonical_sha256(evidence._canon(r))]
                        item = qs.get(r["question_id"]) if kind == "mcq" else pmap.get(r["pbq_id"])
                        calls = [(Q.EVIDENCE, {"positive": True}), (Q.EVIDENCE, {"positive": False}),
                                 (Q.EVIDENCE, {"window_start": window}), (Q.FIRST_ATTEMPT, {"window_start": window})]
                        for use, kw in calls:
                            want = evidence.attempt_verdict(item, r, kind=kind, use=use, revisions=S3.REV,
                                                            exposures=exp, now=now, units=units, exemption=rule,
                                                            **kw).blocker
                            got = q.verdict(e, use, rule, **kw)
                            compared += 1
                            if want != got:
                                diffs.append((name, rule, kind, use, kw, e.item_id, want, got))
        self.assertEqual(diffs[:10], [], f"{len(diffs)} differences")
        self.assertGreater(compared, 4000)


class UnknownConfidenceTests(unittest.TestCase):
    def test_a_null_confidence_compares_as_production_under_any_policy(self):
        q9 = B["Q3283"]
        t = T - timedelta(days=1)
        row = prod(q9, t, "A", confidence=None)
        ledger = [bare(prod(q9, t - timedelta(hours=1), "X"))]
        for required in (None, "unknown", "sure"):
            pol = dict(evidence._default_policy(), demonstrated_requires_confidence=required)
            ctx, led, q = build([row], ledger=ledger, policy=pol)
            self.assertEqual(len(ctx.accepted_study), 1)
            with self.subTest(required=required):
                self.assertEqual(q.verdict(event_of(led, row, "mcq"), Q.EVIDENCE), ctx.verdict(row).blocker)
        pol = dict(evidence._default_policy(), demonstrated_requires_confidence=None)
        ctx, _, _ = build([row], ledger=ledger, policy=pol)
        self.assertEqual(ctx.verdict(row).blocker, "revealed_repeat", "fixture: production compares the stored null")


class RuleCOwnershipTests(unittest.TestCase):
    def test_a_contradictory_reveal_is_not_excused_as_own_under_rule_c(self):
        q9, q23 = B["Q0009"], B["Q0023"]
        self.assertIn("Q0023", evidence.UnitIndex(list(B.values())).mates("Q0009"), "fixture: one family")
        t = T - timedelta(days=8)
        a = prod(q9, t, "A")
        sibling = prod(q23, t + timedelta(days=7, seconds=-30), "S2", session_id="S2")
        ledger = [reveal(q9, t - timedelta(minutes=1), "A", content_fingerprint="sha256:bad")]
        ctx, led, q = build([a, sibling], ledger=ledger)
        r = next(s for s in led.showings if s.link == ("reveal", "A"))
        self.assertIsNone(r.owner, "ingest leaves the contradictory reveal unowned (CYC14-02)")
        self.assertFalse(q.qualifies("A", "C"), "its own unowned showing in the gap: not key-honest")
        self.assertEqual(q.verdict(event_of(led, sibling, "mcq"), Q.EVIDENCE, "C"), "revealed_repeat")
        self.assertIsNone(q.verdict(event_of(led, sibling, "mcq"), Q.EVIDENCE, "A"), "rule A unchanged")

    def test_rule_c_recursion_goes_through_exempt(self):
        import inspect
        src = inspect.getsource(Q.LedgerQueries._qualifies_now)
        self.assertIn("exempt(", src)
        self.assertNotIn("s.link in own", src, "no raw-link ownership comparison")


EQX_01 = {"id": "EQX-01", "finding": "ADVS4R-03", "rule": "key_honest",
          "production": {"qualifies": True, "evidence": None, "first_attempt": None},
          "shadow": {"qualifies": False, "evidence": "revealed_repeat", "first_attempt": "prior_exposure"}}


class RuleCEquivalenceExceptionTests(unittest.TestCase):
    """Contract §1.7 EQX-01: the one registered shadow/production difference, pinned on its exact fixture; every
    neighbouring case stays exactly equivalent."""

    def case(self, reveal_offset=timedelta(minutes=-1), aid="A", **extra):
        q9, q23 = B["Q0009"], B["Q0023"]
        t = T - timedelta(days=8)
        a = prod(q9, t, "A")
        sibling = prod(q23, t + timedelta(days=7, seconds=-30), "S2", session_id="S2")
        ledger = [reveal(q9, t + reveal_offset, aid, **extra)]
        ctx, led, q = build([a, sibling], ledger=ledger)
        return ctx, led, q, a, sibling

    def outputs(self, rule, **kw):
        ctx, led, q, a, sibling = self.case(**kw)
        e = event_of(led, sibling, "mcq")
        prod_ = {"qualifies": evidence._qualifies(ctx.exposures, ctx.unit_index, "A", rule, ctx.revisions, ctx.policy,
                                                  ctx.now),
                 "evidence": ctx.verdict(sibling, exemption=rule).blocker,
                 "first_attempt": ctx.verdict(sibling, use="first_attempt", exemption=rule).blocker}
        shadow = {"qualifies": q.qualifies("A", rule), "evidence": q.verdict(e, Q.EVIDENCE, rule),
                  "first_attempt": q.verdict(e, Q.FIRST_ATTEMPT, rule)}
        return prod_, shadow

    def test_the_registered_exception_is_pinned_exactly(self):
        production, shadow = self.outputs("key_honest", content_fingerprint="sha256:bad")
        self.assertEqual(production, EQX_01["production"])
        self.assertEqual(shadow, EQX_01["shadow"])

    def test_the_same_fixture_is_equivalent_under_every_other_rule(self):
        for rule in ("status_valid", "evidence", "none"):
            with self.subTest(rule=rule):
                production, shadow = self.outputs(rule, content_fingerprint="sha256:bad")
                self.assertEqual(shadow, production)

    def test_neighbouring_rule_c_cases_remain_equivalent(self):
        variants = {"honest own reveal after the answer": dict(reveal_offset=timedelta(seconds=5)),
                    "foreign reveal before the answer": dict(aid="FOREIGN"),
                    "contradictory session instead of fingerprint, after the answer":
                        dict(reveal_offset=timedelta(seconds=5), session_id="WRONG"),
                    # out of EQX-01's scope: the contradictory reveal lies before answer A's own retention gap
                    "contradictory reveal before the answer's gap":
                        dict(reveal_offset=timedelta(days=-8), content_fingerprint="sha256:bad")}
        for name, kw in variants.items():
            with self.subTest(variant=name):
                production, shadow = self.outputs("key_honest", **kw)
                self.assertEqual(shadow, production)


class SurvivingMutantTests(unittest.TestCase):
    def _ttl_case(self, delay):
        q9, q23 = B["Q0009"], B["Q0023"]
        t = T - timedelta(days=2)
        a = prod(q9, t, "A")
        ledger = [reveal(q9, t + delay, "A")]
        sibling = prod(q23, t + delay + timedelta(minutes=2), "S2", session_id="S2")
        ctx, led, q = build([a, sibling], ledger=ledger)
        s = next(x for x in led.showings if x.link == ("reveal", "A"))
        want_exempt = evidence.own_answer_exempt(ctx.exposures, s.item_id, s.at, s.link, s.owner, ctx.unit_index)
        got_exempt = q.own_showing_exempt(s, "A")
        want = ctx.verdict(sibling).blocker
        got = q.verdict(event_of(led, sibling, "mcq"), Q.EVIDENCE)
        return (want_exempt, want), (got_exempt, got)

    def test_immediate_reveal_ttl_boundary(self):
        ttl = evidence.OPEN_LEDGER_ROW_TTL
        self.assertEqual(ttl, timedelta(hours=12))
        at, after = self._ttl_case(ttl), self._ttl_case(ttl + timedelta(seconds=1))
        self.assertEqual(at[1], at[0])
        self.assertEqual(after[1], after[0])
        self.assertEqual(at[0], (True, None), "fixture: at the TTL the reveal is the answer's own feedback")
        self.assertEqual(after[0], (False, "revealed_repeat"), "fixture: one second later it reveals the family")

    def test_future_answers_are_not_in_the_sitting_index(self):
        now = T
        past = prod(B["Q3283"], now - timedelta(days=1), "A", session_id="S1")
        future = prod(B["Q6506"], now + timedelta(days=1), "F", session_id="S9")
        ctx, led, q = build([past, future], now=now)
        self.assertEqual(q.sitting_answers(), evidence._sitting_answers(ctx.exposures))
        self.assertNotIn("S9", q.sitting_answers())
        self.assertNotIn("F", q.records)


if __name__ == "__main__":
    unittest.main()
