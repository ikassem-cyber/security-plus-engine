"""Milestone H: whole-workflow simulations of eight learner profiles on the real engine and real bank, plus an
interrupted session persisted through web_service and a provisional-content inflation check.

All histories are in memory or in temp files; no learner file is read or written. Behaviour checks only: passing says
the engine follows its documented policy, not that it teaches well or that content is correct.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
import dataclasses
from datetime import timedelta
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import simulate_learners as sim  # noqa: E402
from security_plus_engine import adaptive_session as session, mastery, readiness, web_service as ws  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402

CORE = ("foundational", "understanding", "application", "advanced")


def levels(trace):
    return Counter(v[d]["level"] for v in trace.mastery.values() for d in CORE)


def stages(trace):
    return Counter(v["stage"] for v in trace.mastery.values())


class LearnerProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = sim.all_profiles()

    def test_all_eight_profiles_ran_without_knowledge_checks(self):
        self.assertEqual(set(self.t), set(sim.EXPECTED))
        self.assertEqual(len(self.t), 8)
        by_id = {q.question_id: q for q in QUESTIONS}
        for name, trace in self.t.items():
            with self.subTest(profile=name):
                served = [s["question"] for s in trace.steps if s.get("question")]
                self.assertTrue(served)
                self.assertTrue(all(by_id[q].purpose == "assessment" for q in served))

    def test_no_session_loops_on_one_or_two_questions(self):
        for name, trace in self.t.items():
            served = [s["question"] for s in trace.steps if s.get("question")]
            with self.subTest(profile=name):
                if len(served) >= 12:
                    window = max(len(set(served[i:i + 8])) for i in range(len(served) - 7))
                    self.assertGreater(min(len(set(served[i:i + 8])) for i in range(len(served) - 7)), 2,
                                       f"a stretch of 8 steps used <= 2 distinct questions (max distinct {window})")

    def test_beginner(self):
        t = self.t["beginner"]
        actions = t.counter("action")
        self.assertGreater(actions["teach"] + actions["step_down"] + actions["change_strategy"], len(t.steps) // 2)
        self.assertEqual(set(stages(t)) - {None}, set(), "no concept demonstrated")
        self.assertEqual(t.readiness, "insufficient_evidence")

    def test_strong(self):
        t = self.t["strong"]
        actions = t.counter("action")
        self.assertIn("confirm_transfer", actions)
        self.assertNotIn("challenge_misconception", actions)
        self.assertIn("hard", Counter(s["difficulty"] for s in t.steps))
        self.assertEqual(levels(t)["at_risk"], 0)
        # Mastery policy v2 (O-1, 2026-11-08; intended change): the single breadth-first run serves a concept's items
        # of one dimension back to back, so no dimension has two DIFFERENT items first answered >= 12 h apart and
        # nothing is demonstrated yet (v1 counted re-answers and showed application/advanced stages and move_on).
        # The same history under the previous policy still shows those stages: the evidence is there, v2 is stricter.
        old = sim.previous_policy()
        v1 = mastery.concept_mastery(QUESTIONS, t.history, (), t.end, policy=old)
        self.assertTrue({"application", "advanced"} & {v["stage"] for v in v1.values()})

    def test_strong_over_several_days_demonstrates_and_moves_on(self):
        """v2 positive control: the strong learner studying on four days (2 days apart) demonstrates and moves on."""
        hist, actions = [], Counter()
        for day in range(4):  # objective 1.1 (10 concepts): breadth is covered in the first sitting
            t = sim.run("strong-days", sim.PROFILES["strong"][0], steps=15, objective="1.1", seed=day,
                        minutes_per_step=20, history=hist, start=sim.START + timedelta(days=2 * day))
            hist, actions = t.history, actions + t.counter("action")
        self.assertTrue({"application", "advanced"} & set(stages(t)), stages(t))
        self.assertIn("move_on", actions)
        self.assertNotIn("challenge_misconception", actions)
        self.assertEqual(levels(t)["at_risk"], 0)

    def test_overconfident(self):
        t = self.t["overconfident"]
        self.assertGreater(t.counter("action")["challenge_misconception"], 0)
        self.assertIn("overconfident", {v["calibration"].get("level") for v in t.mastery.values()})

    def test_guesser(self):
        t = self.t["guesser"]
        after_guess = Counter(s["action"] for s in t.steps if s["confidence"] == "guess")
        self.assertEqual(after_guess["advance"] + after_guess["move_on"], 0)
        self.assertIn("guess_streak", t.modifiers())
        self.assertEqual(set(stages(t)) - {None}, set())

    def test_fails_hard(self):
        t = self.t["fails_hard"]
        hard_misses = [s for s in t.steps if s["difficulty"] == "hard" and not s["correct"]]
        self.assertTrue(hard_misses)
        for s in hard_misses:
            self.assertIn(s["action"], {"challenge_misconception", "change_strategy", "step_down", "relearn",
                                        "relearn_misconception"})
            if s["action"] == "change_strategy":
                self.assertNotEqual(s["tier"], "hard", "repeated hard misses step down")
        self.assertIn("application", set(stages(t)), "failing hard does not erase demonstrated application")

    def test_forgetting(self):
        t = self.t["forgetting"]
        after = t.steps[30:]
        self.assertTrue({"review", "teach"} & {s["kind"] for s in after})
        self.assertEqual(levels(t)["demonstrated"], 0)
        # Mastery policy v2 (intended change): the 30-step first day demonstrates nothing under v2 (see test_strong),
        # so relearn/at_risk need a learner who demonstrated something first: test_forgetting_after_demonstrating.

    def test_forgetting_after_demonstrating(self):
        """The v1 forgetting expectations on a learner who demonstrated under v2 first (four sittings), then a
        60-day gap with errors: relearn fires on previously demonstrated work, some dimension is at_risk, nothing
        stays demonstrated."""
        hist = []
        for day in range(4):
            t = sim.run("strong-days", sim.PROFILES["strong"][0], steps=15, objective="1.1", seed=day,
                        minutes_per_step=20, history=hist, start=sim.START + timedelta(days=2 * day))
            hist = t.history
        self.assertTrue(any(v["stage"] for v in t.mastery.values()), "control: demonstrated before the gap")
        back = sim.run("forgot", lambda q, i, r: (False, "sure"), steps=15, objective="1.1", seed=9,
                       minutes_per_step=20, history=hist, start=t.end + timedelta(days=60))
        self.assertTrue({"review", "teach"} & {s["kind"] for s in back.steps})
        self.assertTrue({"relearn", "relearn_misconception"} & {s["action"] for s in back.steps})
        self.assertGreater(levels(back)["at_risk"], 0)
        self.assertEqual(levels(back)["demonstrated"], 0)

    def test_uneven(self):
        t = self.t["uneven"]
        objectives = Counter(s["concept"].split("-")[0] for s in t.steps if s.get("concept"))
        self.assertGreater(objectives["2.5"], objectives["4.5"])
        self.assertGreaterEqual(len({s["concept"] for s in t.steps if s.get("concept")}), 5)

    def test_exhausted_inventory_ends_cleanly(self):
        t = self.t["exhausted"]
        self.assertIn("inventory", t.modifiers())
        self.assertEqual(t.steps[-1]["kind"], "none")
        self.assertLess(len(t.steps), 15)

    def test_reproducible(self):
        again = sim.run("beginner", sim.PROFILES["beginner"][0], seed=11, minutes_per_step=60)
        self.assertEqual([s.get("question") for s in again.steps],
                         [s.get("question") for s in self.t["beginner"].steps])


class InterruptedSessionTests(unittest.TestCase):
    """A session persisted through web_service, killed mid-way (including a retried save), then resumed from disk."""

    def test_resume_from_disk_without_duplicates_or_lost_answers(self):
        pool = [q for q in QUESTIONS if q.objective_id == "4.5"]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "study_history.json"
            now, memory = sim.START, []
            for sitting, steps in enumerate((7, 8)):
                hist = ws.read_history(path)  # restart: everything comes from the file
                step = session.start(pool, hist, (), now, "4.5")
                for i in range(steps):
                    q = next(x for x in pool if x.question_id == step.question_id)
                    hist = ws.read_history(path)
                    record, nxt = session.after_answer(q, q.correct_answer, "sure", hist, (), now, step.to_dict(),
                                                       objective="4.5", questions=pool)
                    extras = {k: record.get(k) for k in ("provisional", "source", "adaptive_decision", "session_id")}
                    attempt = f"s{sitting}-{i}"
                    ws.record_attempt(q, q.correct_answer, "sure", attempt, path, extras=extras,
                                      timestamp=record["timestamp"])
                    memory.append(record)
                    if i == 3:  # crash after saving, client retries the same save
                        _, created = ws.record_attempt(q, q.correct_answer, "sure", attempt, path, extras=extras,
                                                       timestamp=record["timestamp"])
                        self.assertFalse(created)
                    now += timedelta(minutes=30)
                    step = nxt
                now += timedelta(days=1)  # interruption between sittings
            saved = ws.read_history(path)
            self.assertEqual(len(saved), 15)
            self.assertEqual(len({r["attempt_id"] for r in saved}), 15)
            stamps = [r["timestamp"] for r in saved]
            self.assertEqual(stamps, sorted(stamps))
            self.assertTrue(all("adaptive_decision" in r for r in saved))
            # Mastery recomputed from disk equals mastery from the in-memory records (derive, don't migrate).
            state = mastery.concept_mastery(pool, saved, (), now)
            self.assertTrue(state)
            self.assertEqual(state, mastery.concept_mastery(pool, memory, (), now), "derived, never migrated")
            # Mastery policy v2 (O-1, intended change): the second sitting re-serves first-sitting items, and a repeat
            # never counts twice, so v2 shows no stage here; the same saved history under v1 did (the old assertion).
            self.assertTrue(any(v["stage"] for v in mastery.concept_mastery(
                pool, saved, (), now, policy=sim.previous_policy()).values()), "two sittings gave v1 spaced evidence")
            self.assertTrue(any(e["confidence"] == "sure" for v in state.values() for d in CORE
                                for e in v[d]["evidence"]), "the resumed history is evidence")


class ProvisionalInflationTests(unittest.TestCase):
    """The same perfect learner on unreviewed copies of the bank must earn no mastery and no readiness evidence."""

    def test_unreviewed_content_cannot_inflate_mastery_or_readiness(self):
        validated = [q for q in QUESTIONS if q.objective_id == "4.5"]
        drafts = [dataclasses.replace(q, content_review={"status": "agent_draft"}) for q in validated]
        perfect = sim.PROFILES["strong"][0]
        real = sim.run("strong", perfect, objective="4.5", questions=validated, minutes_per_step=60, seed=11)
        fake = sim.run("strong-on-drafts", perfect, objective="4.5", questions=drafts, minutes_per_step=60, seed=11)
        # Control (updated for mastery policy v2, intended change: one 40-hour breadth-first run no longer reaches a
        # stage, see LearnerProfileTests.test_strong): validated work IS counted as evidence, with sure-correct rows.
        self.assertTrue(any(e["correct"] and e["confidence"] == "sure" for v in real.mastery.values() for d in CORE
                            for e in v[d]["evidence"]), "control: validated work does count")
        self.assertEqual(fake.mastery, {}, "no provisional attempt is evidence at all")
        served = [s for s in fake.steps if s.get("question")]
        self.assertTrue(served and all(s["provisional"] for s in served), "every draft attempt is flagged")
        self.assertFalse(any(v["stage"] for v in fake.mastery.values()))
        self.assertEqual(levels(fake)["demonstrated"], 0)
        report = readiness.readiness(QUESTIONS, fake.history, [], [], sim.WEIGHTS, fake.end)
        # The fake records reuse real (validated) question IDs, so only the provisional flag keeps them out.
        counted = {k: v for k, v in report["mcq"].items() if isinstance(v, dict) and v.get("total")}
        self.assertEqual(counted, {}, "no provisional attempt reaches any readiness MCQ measure")
        self.assertEqual(report["verdict"], "insufficient_evidence")
        # Mixing provisional records into a real history changes nothing (the v6 rule, kept via its reproduction).
        # round 13 (CYC12-03, X1): the two simulated runs write rows without attempt ids at the SAME item and time;
        # such id-less rows share one identity, so their different payloads contradict each other and both would be
        # rejected (order-independently). The fake rows carry their own attempt ids here, as every writer stores one.
        # round 14 (B1, CYC13-03): different payloads on one item at ONE instant are one contradictory identity group
        # whatever their ids (both rejected), so each fake row is stamped one second after the real one it mirrors
        from datetime import datetime as _dtm
        mixed = real.history + [dict(r, attempt_id=f"fake-{n}", timestamp=(_dtm.fromisoformat(r["timestamp"])
                                                                           + timedelta(seconds=1)).isoformat())
                                for n, r in enumerate(fake.history)]
        pol = mastery.load_policy()
        v6 = {**pol, **{k: v for k, v in pol["policy_v6"].items() if k in pol}}
        self.assertEqual(mastery.concept_mastery(validated, mixed, (), fake.end, policy=v6),
                         mastery.concept_mastery(validated, real.history, (), fake.end, policy=v6))
        # Policy v7 (final audit FA-03, intended): the fake records reuse the real IDs, so each provisional attempt
        # REVEALED that item's key; a validated answer within 7 days of it is exposure only. Mixing can therefore only
        # LOWER levels, never raise one, and no provisional attempt is ever evidence (engine-notes section 11).
        rank = {"none": 0, "emerging": 1, "at_risk": 2, "demonstrated": 3}
        with_fake = mastery.concept_mastery(validated, mixed, (), fake.end)
        alone = mastery.concept_mastery(validated, real.history, (), fake.end)
        real_times = {(a["question_id"], a["timestamp"]) for a in real.history}
        for cid, v in with_fake.items():
            for d in CORE + ("retention",):
                self.assertLessEqual(rank[v[d]["level"]], rank[alone.get(cid, {}).get(d, {}).get("level", "none")],
                                     (cid, d))
                for e in v[d]["evidence"]:
                    self.assertIn((e["question_id"], e["time"] if isinstance(e["time"], str) else e["time"].isoformat()),
                                  real_times, "only validated attempts are evidence")


if __name__ == "__main__":
    unittest.main()
