"""Mastery attainability through the REAL engine (reduced version of tools/attainability_sim.py).

An honest learner studying one objective with the adaptive session (start/after_answer, real review queue, real
spacing hold) at 2 sittings/day x 20 questions must reach "demonstrated" on EVERY intended dimension of EVERY concept
of the objective within a bound, on the installed reviewed data (data/evidence_levels.json, data/pbq_subitems.json).
4.9 has 9 advanced-applicable concepts of 11; 1.1 and 4.2 are small objectives with 1 each. The full run and its
report are docs/completion/mastery-repair/attainability.md. Thresholds are asserted unchanged, never relaxed.
Histories are in memory only.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # never touch a pre-set learner data dir
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import attainability_sim as att  # noqa: E402
from datetime import timedelta  # noqa: E402
from security_plus_engine import adaptive_session as session, mastery  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402
from tests.test_codex_fixes import NOW, Q, att as attempt  # noqa: E402

# Bounds: the full run (attainability.md) reached every intended dimension of these objectives by day 3 (strong)
# and by day 15 (improving, 4.9); the bounds leave margin without hiding a never-reached dimension (before the
# 2026-11-08 rescue-guard fix, 4.9-C01 advanced and others stayed emerging for all 30 simulated days).
STRONG_BOUND_DAYS = 5
IMPROVING_BOUND_DAYS = 20
OBJECTIVES = ("1.1", "4.2", "4.9")


class AttainabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with att.memoized_static_loaders():
            cls.strong = {o: att.simulate(o, "strong", days=STRONG_BOUND_DAYS, questions=QUESTIONS) for o in OBJECTIVES}
            cls.improving = att.simulate("4.9", "improving", days=IMPROVING_BOUND_DAYS, questions=QUESTIONS)

    def test_thresholds_unchanged(self):
        policy = mastery.load_policy()
        self.assertEqual(policy["demonstrated_min_distinct_questions"], {d: 2 for d in mastery.CORE})
        self.assertEqual(policy["demonstrated_min_spacing_hours"], 12)
        self.assertEqual(policy["demonstrated_requires_confidence"], "sure")
        self.assertTrue(policy["at_risk_clear_requires_new_evidence"])

    def test_targets_are_the_intended_dimensions(self):
        reach = mastery.reachability(QUESTIONS)
        advanced = 0
        for o, r in self.strong.items():
            targets = att.intended_targets(QUESTIONS, o)
            self.assertEqual(r["intended"], sum(len(d) for d in targets.values()), o)
            for cid, dims in targets.items():
                self.assertEqual(dims, reach[cid]["intended_dimensions"], cid)
                self.assertTrue(reach[cid]["complete"], cid)
                advanced += "advanced" in dims
        self.assertGreaterEqual(advanced, 9, "includes advanced-applicable concepts")

    def test_strong_learner_reaches_every_intended_dimension(self):
        for o, r in self.strong.items():
            with self.subTest(objective=o):
                self.assertEqual(r["never_reached"], [], r["never_reached"])
                self.assertEqual(r["reached"], r["intended"])
                self.assertIsNotNone(r["day_all_reached"])
                self.assertLessEqual(r["day_all_reached"], STRONG_BOUND_DAYS)
                self.assertEqual(r["by_dimension"]["advanced"]["reached"], r["by_dimension"]["advanced"]["intended"])
                self.assertEqual(r["counters"].get("no_servable_item", 0), 0)
                # nothing is demonstrated on day 1 within ONE sitting: the 12 h spacing needs the second sitting
                self.assertGreater(r["counters"]["steps"], att.QUESTIONS_PER_SITTING)

    def test_improving_learner_reaches_every_intended_dimension(self):
        r = self.improving
        self.assertGreater(r["counters"].get("misses", 0), 0, "control: the improving learner does miss")
        self.assertEqual(r["never_reached"], [], r["never_reached"])
        self.assertLessEqual(r["day_all_reached"], IMPROVING_BOUND_DAYS)
        self.assertGreater(r["by_dimension"]["advanced"]["intended"], 0)


class DelayedRetrievalRescueTests(unittest.TestCase):
    """Regression (2026-11-08, attainability run, 4.7-C10 application): once a pair's first sure-correct answers came
    < 12 h apart, policy v6 re-establishes it only by a sure-correct answer >= retention_gap_days after that item's
    previous exposure; start()'s second pass re-served both seen items every day, so that never happened. Fails on
    the old code."""
    A, B = Q("RA", "R-C1"), Q("RB", "R-C1")

    def spent_pair(self, t0, spacing=timedelta(minutes=1)):
        # first answers minutes apart, then one review of each a day later (next review due 3 days after that)
        return [attempt(self.A, at=t0), attempt(self.B, at=t0 + spacing),
                attempt(self.A, at=t0 + timedelta(days=1)), attempt(self.B, at=t0 + timedelta(days=1, minutes=1))]

    def test_second_pass_does_not_re_serve_an_item_awaiting_delayed_retrieval(self):
        t0 = NOW - timedelta(days=2)
        hist = self.spent_pair(t0)
        state = mastery.concept_mastery([self.A, self.B], hist, (), NOW)
        self.assertEqual(state["R-C1"]["application"]["level"], "emerging", "control: the pair is spent")
        self.assertEqual(session.learning.due_review_queue([self.A, self.B], hist, NOW), [], "control: nothing due")
        step = session.start([self.A, self.B], hist, (), NOW)
        self.assertIsNone(step.question_id, step.explanation)

    def test_rescue_happens_through_the_review_queue(self):
        t0 = NOW - timedelta(days=30)
        hist = self.spent_pair(t0)
        now = t0 + timedelta(days=4, hours=1)  # the 3-day review falls due
        step = session.start([self.A, self.B], hist, (), now)
        self.assertEqual(step.kind, "review", step.explanation)
        hist += [attempt(self.A, at=now), attempt(self.B, at=now + timedelta(minutes=1))]
        later = now + timedelta(days=7, hours=1)  # the next (7-day) review: >= retention_gap_days since exposure
        step = session.start([self.A, self.B], hist, (), later)
        self.assertEqual(step.kind, "review", step.explanation)
        hist.append(attempt(next(q for q in (self.A, self.B) if q.question_id == step.question_id), at=later))
        self.assertEqual(mastery.concept_mastery([self.A, self.B], hist, (), later)["R-C1"]["application"]["level"],
                         "demonstrated")

    def test_met_dimensions_and_old_exposures_are_not_guarded(self):
        t0 = NOW - timedelta(days=2)
        hist = self.spent_pair(t0, spacing=timedelta(hours=13))
        state = mastery.concept_mastery([self.A, self.B], hist, (), NOW)
        self.assertEqual(state["R-C1"]["application"]["level"], "demonstrated")
        self.assertFalse(session._rescue_guard([self.A, self.B], hist, NOW, state)(self.A))
        step = session.start([self.A, self.B], hist, (), NOW)
        self.assertIsNotNone(step.question_id, "extra practice is still offered once the threshold was met")
        old = self.spent_pair(NOW - timedelta(days=20))
        state = mastery.concept_mastery([self.A, self.B], old, (), NOW)
        self.assertFalse(session._rescue_guard([self.A, self.B], old, NOW, state)(self.A), "last shown >= 7 days ago")


if __name__ == "__main__":
    unittest.main()
