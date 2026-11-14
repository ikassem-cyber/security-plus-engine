"""Mastery validity invariants (QUEUED #4 P2 synthetic learners + P3 transitions), reduced version of
tools/mastery_validity_sim.py (full report: docs/completion/mastery-validity/report.md).

Everything runs through the REAL engine (mastery.concept_mastery, adaptive_session) on the installed reviewed data
(evidence levels, scenario families, content revisions, policy v7) with in-memory synthetic histories. Thresholds
are asserted unchanged. Known defect MV-01 is pinned with expectedFailure: the test turns into an unexpected
success (a suite failure) once the engine treats a family-mate answered just after another member's showing as
exposure only, so the pin must then be removed. Synthetic behaviour, not real learners.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never touch a pre-set learner data dir
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import mastery_validity_sim as mv  # noqa: E402
from security_plus_engine import mastery  # noqa: E402

OBJECTIVES = {"1.1", "4.2"}  # small objectives (10 concepts each), as in tests/test_attainability.py


def setUpModule():
    global MEMO, BANK, TRANSITIONS
    MEMO = mv.memoized_static_loaders()
    MEMO.__enter__()
    BANK = mv.Bank()
    TRANSITIONS = {r["id"]: r for r in mv.transition_checks(BANK)}


def tearDownModule():
    MEMO.__exit__(None, None, None)


class PolicyUnchangedTests(unittest.TestCase):
    def test_policy_v7_thresholds(self):
        p = mastery.load_policy()
        self.assertEqual(p["policy_version"], 7)
        self.assertEqual(p["demonstrated_min_distinct_questions"], {d: 2 for d in mastery.CORE})
        self.assertEqual((p["demonstrated_min_spacing_hours"], p["retention_gap_days"], p["at_risk_after_days"],
                          p["demonstrated_requires_confidence"]), (12, 7, 45, "sure"))
        self.assertTrue(p["evidence_excludes_revealed_repeats"] and p["at_risk_clear_requires_new_evidence"])


class TransitionTests(unittest.TestCase):
    """P3 transitions on real reviewed items (ids and scenarios in the report)."""

    def assertChecks(self, prefix, skip=()):
        rows = [r for k, r in TRANSITIONS.items() if k.startswith(prefix) and k not in skip]
        self.assertTrue(rows)
        for r in rows:
            self.assertTrue(r["ok"], f"{r['id']} {r['scenario']}: expected {r['expected']}, got {r['observed']}")

    def test_promotion_requires_sufficient_eligible_evidence(self):
        self.assertChecks("T1")

    def test_mixed_results(self):
        # T2c documents the policy as it is (a miss BEFORE two spaced fresh successes is cleared): PARTIAL, no ratio
        self.assertChecks("T2")
        self.assertEqual(TRANSITIONS["T2c"]["observed"], "demonstrated")

    def test_failure_and_forgetting_give_at_risk_never_lower(self):
        self.assertChecks("T3")

    def test_recovery_achievable_only_with_new_evidence(self):
        self.assertChecks("T4")

    def test_retention_cannot_be_bypassed(self):
        self.assertChecks("T5")

    def test_one_mistake_does_not_arbitrarily_demote(self):
        self.assertChecks("T6")

    def test_advanced_only_where_applicable(self):
        self.assertChecks("T7")

    def test_families_collapse_family_mates(self):
        for k in ("T8a", "T8b", "T8d", "T8f"):
            self.assertTrue(TRANSITIONS[k]["ok"], TRANSITIONS[k])


class KnownDefectTests(unittest.TestCase):
    def test_mv01_family_mate_answered_after_another_members_showing_is_not_fresh(self):
        """MV-01 (fixed in repair round 9, engine-notes section 21): standard.md gate (3)/(4); the revealed-repeat
        rule applies to the whole independence unit."""
        self.assertTrue(TRANSITIONS["T8c"]["ok"] and TRANSITIONS["T8e"]["ok"],
                        (TRANSITIONS["T8c"]["observed"], TRANSITIONS["T8e"]["observed"]))


class ScriptedLearnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.concepts = BANK.concepts(OBJECTIVES)
        cls.res = {lr: mv.run_scripted(BANK, lr, cls.concepts)
                   for lr in ("transfer", "improver", "forgetter", "memorizer", "guesser", "guesser_unsure",
                              "definitions", "familiar")}

    def test_no_knowledge_learners_are_never_promoted(self):
        for lr in ("memorizer", "guesser", "guesser_unsure"):
            s = self.res[lr]["end"]
            self.assertEqual(s["inappropriate"], 0, lr)
            self.assertEqual(s["totals"].get("retention", {}).get("demonstrated", 0), 0, lr)

    def test_definitions_only_reaches_nothing_above_foundational(self):
        s = self.res["definitions"]["end"]
        self.assertEqual(s["inappropriate"], 0)
        self.assertEqual(s["foundational_implied"], 0)

    def test_familiar_promotions_are_all_attributable_to_mv01(self):
        s = self.res["familiar"]["end"]
        self.assertEqual(s["counterfactual_unit_fa03"]["inappropriate"], 0)
        # families can only merge units: ignoring them never gives fewer demonstrated pairs
        self.assertGreaterEqual(s["counterfactual_no_families"]["demonstrated"], len(s["demonstrated"]))

    def test_transfer_learner_reaches_every_reachable_intended_dimension(self):
        i = self.res["transfer"]["end"]["intended"]
        self.assertGreater(i["reachable"], 0)
        self.assertEqual(i["demonstrated"], i["reachable"])
        self.assertGreater(self.res["transfer"]["retention"]["totals"]["retention"].get("demonstrated", 0), 0)

    def test_improver_progresses(self):
        a, b = self.res["improver"]["ramp_end"]["intended"], self.res["improver"]["consolidated"]["intended"]
        self.assertGreater(b["demonstrated"], a["demonstrated"] if a["demonstrated"] < b["reachable"] else -1)
        self.assertEqual(b["demonstrated"], b["reachable"])

    def test_forgetter_goes_at_risk_and_is_never_promoted_while_idle(self):
        s = self.res["forgetter"]["after_50_days"]
        self.assertGreater(s["mastered_count"], 0)
        self.assertEqual(s["mastered_now_at_risk"], s["mastered_count"])
        self.assertEqual(s["inappropriate"], 0)


class AdaptiveSmokeTests(unittest.TestCase):
    """Short real-session runs (4 days on 1.1): within 7 days no delayed retrieval exists, so no promotion at all."""

    def test_memorizer_and_guesser_never_promoted_by_the_session(self):
        for lr in ("memorizer", "guesser"):
            r = mv.adaptive_run(BANK, "1.1", lr, days=4, per_sitting=12)
            self.assertGreater(r["steps"], 0)
            self.assertEqual(r["checkpoints"]["end"]["inappropriate"], 0, lr)


if __name__ == "__main__":
    unittest.main()
