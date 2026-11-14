"""Evidence refactor stage S4 (SHADOW ONLY, 2026-11-13): ledger queries + the exemption policy as one pure function
(src/security_plus_engine/evidence_queries.py; design §4.2 S4, contract §1.7).

  CorpusDifferentialTests  every accepted MCQ and PBQ answer of the round-14 corpus (production-written), under EVERY
                           exemption rule (A/B/C/E) and both uses (first_attempt, evidence): the shadow's blocker equals
                           evidence.attempt_verdict over the production exposure map; sitting answers equal
                           evidence._sitting_answers; every owned showing's exemption equals production's
                           own_answer_exempt + _qualifies.
  RuleTableTests           design MEM-03..06: the T1-T6 timelines on the real Adaptive page give the documented table
                           for each rule from the shadow, and every shadow verdict equals production's under that rule.
                           Documents the options; decides nothing (B-27/B-28 stay owner-pending, tracker P-4).
  OwnershipTests           CYC14-02 by construction: a reveal whose link contradicts the answer it names is unowned in
                           the shadow (it counts against that answer); the honest own reveal stays its own.
  RuleSelectionTests       rule names / letters, the interim default, fail-closed on an unknown rule, exempt()'s
                           ownership and well-foundedness conditions.
  NeutralityTests          no production module imports a shadow module (evidence_schema / _ingest / _queries).
Synthetic data only. Learner data (data/user) is never read or written."""
import ast
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from security_plus_engine import evidence, evidence_ingest as I, evidence_queries as Q
from tests import test_refactor_s3_typing as S3

REPO = Path(__file__).resolve().parents[1]
SHADOW = ("evidence_schema", "evidence_ingest", "evidence_queries")


def pbq_map(pbqs):
    return pbqs if isinstance(pbqs, dict) else {p["pbq_id"]: p for p in pbqs}


def corpus_case(study, pbq, mock, ledger, now, questions):
    """(production exposures, acceptance, units, shadow queries, events by row hash) or None when withheld."""
    qs = S3.B if questions is None else questions
    acc = evidence.accept_rows(study, pbq, questions=qs, pbqs=S3.PBQS, revisions=S3.REV, now=now)
    led = I.ingest(study, pbq, mock, ledger, questions=qs, pbqs=S3.PBQS, revisions=S3.REV, now=now,
                   mock_options=S3.OPTS)
    try:
        exp = evidence.collect_exposures((), (), mock, ledger, (), now, acceptance=acc)
    except evidence.MalformedExposure:
        return None, led
    units = evidence.UnitIndex(list(qs.values()))
    status = lambda item, row, kind: evidence.attempt_verdict(  # noqa: E731 - the reference derivation
        item, row, kind=kind, use="status", revisions=S3.REV, now=now)
    q = Q.LedgerQueries(led, list(acc.study) + list(acc.pbq), units=units, status=status, now=now, pbqs=S3.PBQS)
    events = {e.source.sha256: e for e in led.answers + led.pbq_responses}
    return (exp, acc, units, q, events, qs), led


class CorpusDifferentialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.histories = S3._Corpus.load()

    def test_verdicts_sittings_and_exemptions_identical_under_every_rule(self):
        self.assertGreaterEqual(len(self.histories), 170)
        diffs, counts, withheld, exemptions = [], {}, 0, 0
        pmap = pbq_map(S3.PBQS)
        for name, study, pbq, mock, ledger, now, questions in self.histories:
            case, led = corpus_case(study, pbq, mock, ledger, now, questions)
            if case is None:
                self.assertTrue(led.withheld, name)  # production fails closed <=> the shadow is withheld
                withheld += 1
                continue
            exp, acc, units, q, events, qs = case
            if q.sitting_answers() != evidence._sitting_answers(exp):
                diffs.append((name, "sitting_answers"))
            for rule in Q.RULES:
                for kind, rows in (("mcq", acc.study), ("pbq", acc.pbq)):
                    for r in rows:
                        e = events[I.canonical_sha256(evidence._canon(r))]
                        item = qs.get(r["question_id"]) if kind == "mcq" else pmap.get(r["pbq_id"])
                        for use in (Q.FIRST_ATTEMPT, Q.EVIDENCE):
                            want = evidence.attempt_verdict(item, r, kind=kind, use=use, revisions=S3.REV,
                                                            exposures=exp, now=now, units=units,
                                                            exemption=rule).blocker
                            got = q.verdict(e, use, rule)
                            counts[(rule, use, want)] = counts.get((rule, use, want), 0) + 1
                            if want != got:
                                diffs.append((name, rule, kind, use, e.item_id, want, got))
                for s in led.showings:
                    if s.at is None or s.owner is None or s.at > now:
                        continue
                    want = evidence.own_answer_exempt(exp, s.item_id, s.at, s.link, s.owner, units) and \
                        evidence._qualifies(exp, units, s.owner, rule, S3.REV, evidence._default_policy(), now)
                    got = Q.exempt(s, q.records[s.owner][0], q, rule)
                    exemptions += 1
                    if want != got:
                        diffs.append((name, rule, "exempt", s.item_id, s.link, want, got))
        self.assertEqual(diffs[:10], [], f"{len(diffs)} differences")
        self.assertGreaterEqual(withheld, 1)
        self.assertGreater(exemptions, 1000)
        # not vacuous: every rule meets eligible answers and both blockers, and E blocks more than A
        for rule in Q.RULES:
            self.assertGreater(counts.get((rule, Q.EVIDENCE, None), 0), 400, rule)
            self.assertGreater(counts.get((rule, Q.EVIDENCE, "revealed_repeat"), 0), 10, rule)
            self.assertGreater(counts.get((rule, Q.FIRST_ATTEMPT, "prior_exposure"), 0), 10, rule)
        self.assertGreater(counts[("none", Q.EVIDENCE, "revealed_repeat")],
                           counts[("status_valid", Q.EVIDENCE, "revealed_repeat")])


def _shadow_verdict(case, rec, use, rule):
    from security_plus_engine import web_service as ws
    ctx = case.context()
    led = I.ingest(ws.read_history(), ws.read_pbq_history(), ws.read_mock_history(), ws.read_exposure_ledger(),
                   evidence.open_session_showings(), questions=ctx.questions, pbqs=ctx.pbqs, revisions=ctx.revisions,
                   now=ctx.now)
    q = Q.LedgerQueries(led, list(ctx.accepted_study) + list(ctx.accepted_pbq), units=ctx.unit_index,
                        status=Q.status_from(ctx, "no_review_info"), policy=ctx.policy, now=ctx.now, pbqs=ctx.pbqs)
    sha = I.canonical_sha256(evidence._canon(rec))
    event = next(e for e in led.answers if e.source.sha256 == sha)
    return q.verdict(event, use, rule)


class RuleTableTests(unittest.TestCase):
    def test_each_rule_gives_the_documented_table_from_the_shadow(self):
        from tests.test_round11_workflows import FamilyChainRuleOptionsTests, FamilyChainTests
        mismatches, verdicts = [], 0

        class ShadowChain(FamilyChainTests):  # defined here so discovery never runs it as its own test class
            rule = Q.DEFAULT_RULE

            def verdict(self, rec, use="evidence"):
                nonlocal verdicts
                prod = FamilyChainTests.verdict(self, rec, use)
                mine = _shadow_verdict(self, rec, use, self.rule)
                verdicts += 1
                if prod != mine:
                    mismatches.append((self.rule, self._testMethodName, use, prod, mine))
                return mine

        names = {n.split("_")[1]: n for n in dir(FamilyChainTests) if n.startswith("test_T")}
        self.assertEqual(sorted(names), ["T1", "T2", "T3", "T4", "T5", "T6"])
        for rule, expected in FamilyChainRuleOptionsTests.EXPECTED.items():
            with patch.object(evidence, "EXEMPTION_RULE", rule):
                for label, name in sorted(names.items()):
                    case = ShadowChain(name)
                    case.rule = rule
                    case.setUp()
                    try:
                        getattr(FamilyChainTests, name)(case)  # the body itself (no expectedFailure bookkeeping)
                        passed = True
                    except AssertionError:
                        passed = False
                    finally:
                        case.doCleanups()
                    with self.subTest(rule=rule, timeline=label):
                        self.assertEqual(passed, expected[label])
        self.assertEqual(mismatches, [])
        self.assertGreaterEqual(verdicts, 4 * 8)


class OwnershipTests(unittest.TestCase):
    """CYC14-02 in the shadow, on the fixture of tests/test_refactor_s4_ownership."""

    def judge(self, reveal_at, aid, answer_extra=None, **extra):
        from tests.round14_support import B, QUESTIONS, T, prod, reveal
        q, other = B["Q3283"], B["Q6506"]
        t = T - timedelta(days=1)
        study = [prod(other, T - timedelta(days=3), "O"), prod(q, t, "A", **(answer_extra or {}))]
        ledger = [reveal(q, t + reveal_at, aid, **extra)] if reveal_at is not None else []
        ctx = evidence.build_context(QUESTIONS, study, ledger=ledger, now=T)
        led = I.ingest(study, (), (), ledger, questions=ctx.questions, pbqs=ctx.pbqs, revisions=ctx.revisions, now=T)
        queries = Q.LedgerQueries(led, ctx.accepted_study, units=ctx.unit_index,
                                  status=Q.status_from(ctx, "no_review_info"), policy=ctx.policy, now=T, pbqs=ctx.pbqs)
        event = led.answer("A")
        shadow = (queries.verdict(event, Q.EVIDENCE), queries.first_attempt(event))
        production = (ctx.verdict(study[-1]).blocker, ctx.verdict(study[-1], use="first_attempt").blocker)
        return shadow, production, led

    def test_contradictory_link_leaves_the_reveal_unowned_and_counting(self):
        for extra in ({"content_fingerprint": "sha256:bad"}, {"session_id": "WRONG"}):
            with self.subTest(extra=extra):
                shadow, production, led = self.judge(-timedelta(minutes=1), "A", **extra)
                self.assertEqual(shadow, ("revealed_repeat", "prior_exposure"))
                self.assertEqual(shadow, production)
                self.assertIsNone(next(s for s in led.showings if s.link == ("reveal", "A")).owner)

    def test_foreign_reveal_control_and_honest_own_reveal(self):
        shadow, production, _ = self.judge(-timedelta(minutes=1), "FOREIGN")
        self.assertEqual((shadow, production), (("revealed_repeat", "prior_exposure"),) * 2)
        shadow, production, led = self.judge(timedelta(seconds=5), "A")
        self.assertEqual((shadow, production), ((None, None),) * 2)
        self.assertEqual(next(s for s in led.showings if s.link == ("reveal", "A")).owner, "A")


    def test_a_reveal_while_the_item_was_open_blocks_the_answer(self):
        """shown_between: another answer's reveal AFTER the item was shown and before it was answered (no earlier
        showing exists, so only the while-open rule can see it)."""
        from tests.round14_support import T
        opened = {"shown_at": (T - timedelta(days=1, minutes=10)).isoformat()}
        shadow, production, _ = self.judge(-timedelta(minutes=5), "FOREIGN", answer_extra=opened)
        self.assertEqual((shadow, production), (("revealed_repeat", "prior_exposure"),) * 2)
        shadow, production, _ = self.judge(None, None, answer_extra=opened)  # control: nothing shown meanwhile
        self.assertEqual((shadow, production), ((None, None),) * 2)


    def test_sitting_answers_read_a_pbq_rows_session_id_as_production(self):
        from tests.round14_support import B, PBQS, QUESTIONS, T, prod, prod_pbq
        p = next(iter(PBQS.values())) if isinstance(PBQS, dict) else PBQS[0]
        study = [prod(B["Q3283"], T - timedelta(hours=2), "A", session_id="S1")]
        pbq = [prod_pbq(p, T - timedelta(hours=1), "P", session_id="S1")]  # an imported row naming a session
        ctx = evidence.build_context(QUESTIONS, study, pbq, now=T)
        led = I.ingest(study, pbq, questions=ctx.questions, pbqs=ctx.pbqs, revisions=ctx.revisions, now=T)
        self.assertEqual([e.session_id for e in led.pbq_responses], ["S1"])
        queries = Q.LedgerQueries(led, list(ctx.accepted_study) + list(ctx.accepted_pbq), units=ctx.unit_index,
                                  status=Q.status_from(ctx), now=T, pbqs=ctx.pbqs)
        self.assertEqual(queries.sitting_answers(), evidence._sitting_answers(ctx.exposures))
        self.assertEqual(len(queries.sitting_answers()["S1"]), 2)


class RuleSelectionTests(unittest.TestCase):
    def test_names_letters_and_the_interim_default(self):
        self.assertEqual(Q.RULES, evidence.EXEMPTION_RULES)
        self.assertEqual(Q.DEFAULT_RULE, evidence.EXEMPTION_RULE)
        self.assertEqual(Q.DEFAULT_RULE, "status_valid", "rule A until the owner rules (P-4)")
        self.assertEqual(Q.resolve_rule(None), "status_valid")
        for letter, name in (("A", "status_valid"), ("B", "evidence"), ("C", "key_honest"), ("E", "none")):
            self.assertEqual((Q.resolve_rule(letter), Q.resolve_rule(name)), (name, name))
        for bad in ("D", "F", "", "status-valid", 1):
            with self.assertRaises(ValueError):
                Q.resolve_rule(bad)

    def test_exempt_requires_ownership_and_respects_before(self):
        from types import SimpleNamespace as NS
        t = evidence.utc_time("2026-11-01T00:00:00+00:00")
        answer = NS(key="A", timestamp=t)
        calls = []
        queries = NS(own_showing_exempt=lambda s, k: calls.append(("own", k)) or True,
                     qualifies=lambda k, rule: calls.append(("q", k, rule)) or True)
        mine, unowned, foreign = (NS(owner=o) for o in ("A", None, "B"))
        self.assertTrue(Q.exempt(mine, answer, queries))
        self.assertEqual(calls[-1], ("q", "A", "status_valid"))
        self.assertFalse(Q.exempt(unowned, answer, queries))
        self.assertFalse(Q.exempt(foreign, answer, queries))
        self.assertFalse(Q.exempt(mine, None, queries))
        for rule in ("B", "C"):
            self.assertFalse(Q.exempt(mine, answer, queries, rule, before=t), "not earlier than the judged answer")
            self.assertTrue(Q.exempt(mine, answer, queries, rule, before=t + timedelta(seconds=1)))
        self.assertTrue(Q.exempt(mine, answer, queries, "A", before=t), "rule A ignores `before`")
        calls.clear()
        queries.qualifies = lambda k, rule: rule != "none"
        self.assertFalse(Q.exempt(mine, answer, queries, "E"))


class NeutralityTests(unittest.TestCase):
    def test_no_production_module_imports_a_shadow_module(self):
        offenders = []
        for p in sorted((REPO / "src" / "security_plus_engine").glob("*.py")):
            if p.stem in SHADOW:
                continue
            for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
                mod = node.module or "" if isinstance(node, ast.ImportFrom) else ""
                if any(x.split(".")[-1] in SHADOW for x in names + [mod]):
                    offenders.append(p.name)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
