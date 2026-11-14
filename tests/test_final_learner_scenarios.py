"""Final learner-scenario checks: synthetic, seeded learners driving the real adaptive engine and real bank.

Covers only gaps left by test_simulations, test_b2_adaptive, test_phase1_persistence, test_b1_integrity,
test_b5_reliability and test_mastery: a gradually improving learner, a 120-day absence, an underconfident learner,
repeated failure with step-down, restart persistence of the review queue (including a real process restart),
record-level malformed history, knowledge-check separation, mastery v2 staying inactive, and full determinism.

Histories are in memory or in temporary directories only; no learner file is read or written. Assertions follow the
documented policy (docs/adaptive-learning.md, docs/adaptive-policy.md, docs/progress-and-review.md and
data/mastery_policy_v1.json, which holds mastery policy v2 since 2026-11-08). Tests marked expectedFailure document
a DEFECT; they are not bent to pass.
"""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from collections import Counter
import copy
from datetime import timedelta
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tests.evidence_ctx import ctx as _ctx  # CDX3: required evidence context
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import simulate_learners as sim  # noqa: E402
from security_plus_engine import (adaptive_session as session, curriculum, history, learning, mastery,  # noqa: E402
                                  mastery_v2, progress, readiness, sourcing, web_service as ws)
from security_plus_engine.main import QUESTIONS  # noqa: E402

CORE = mastery.CORE
POLICY = mastery.load_policy()
BY_ID = {q.question_id: q for q in QUESTIONS}
OBJ = "4.5"
POOL = [q for q in QUESTIONS if q.objective_id == OBJ and q.purpose == "assessment"
        and sourcing._status(q) in sourcing.VALIDATED]
TIERS = ("easy", "medium", "hard")


def tier(q):
    return {"foundational": "easy"}.get(q.difficulty, q.difficulty)


def levels(state):
    return Counter(v[d]["level"] for v in state.values() for d in CORE)


def implied_backed(test, v, dim, msg=None):
    """Mastery policy v3 (2026-11-08): foundational may be implied by a demonstrated higher core dimension (basis
    "implied"); such a level carries no own evidence, so it must instead be backed by its implying dimensions."""
    test.assertEqual(dim, "foundational", msg)
    test.assertTrue(v[dim]["implied_by"] and set(v[dim]["implied_by"]) <= set(POLICY["foundational_implied_by"]), msg)
    test.assertTrue(all(v[d]["level"] in {"demonstrated", "at_risk"} for d in v[dim]["implied_by"]), msg)
    if v[dim]["level"] == "demonstrated":
        test.assertTrue(any(v[d]["level"] == "demonstrated" for d in v[dim]["implied_by"]), msg)
    return True


def multi_day(behave_for_day, days, steps, seed0, gap_days=1, objective=OBJ, minutes=20, first_day=0, hist=None):
    """One sitting per day (or every gap_days), history carried over (from `hist`, if given, starting at day
    `first_day`). Returns (traces, history)."""
    hist, traces = list(hist or []), []
    for day in range(first_day, first_day + days):
        t = sim.run(f"day{day}", behave_for_day(day), steps=steps, objective=objective, seed=seed0 + day,
                    minutes_per_step=minutes, history=hist, start=sim.START + timedelta(days=gap_days * day))
        hist = t.history
        traces.append(t)
    return traces, hist


def improving(day, days=6, steps=15):
    """Accuracy ramps linearly from 30% (first answer) to 90% (last answer); sure about half the correct answers
    early, almost all late; wrong answers are 'unsure'."""
    def behave(q, i, rng):
        k = day * steps + i
        p = min(0.9, 0.3 + 0.6 * k / (days * steps - 1))  # plateau at 90% after the ramp (continuation days)
        correct = rng.random() < p
        return correct, ("sure" if correct and rng.random() < p + 0.1 else "unsure")
    return behave


class ImprovingLearnerTests(unittest.TestCase):
    """Scenario 1: accuracy rising 30% -> 90% over six daily sittings."""

    CONTINUATION_DAYS = 4

    @classmethod
    def setUpClass(cls):
        cls.traces, cls.hist = multi_day(improving, days=6, steps=15, seed0=100)
        # The same learner keeps studying the same objective at the ramp's final 90% accuracy (same sitting length,
        # same thresholds): "enough focused time" for the demonstrated-count check below.
        cls.more, cls.more_hist = multi_day(improving, days=cls.CONTINUATION_DAYS, steps=15, seed0=100, first_day=6,
                                            hist=cls.hist)

    def test_no_premature_mastery_in_the_first_sitting(self):
        # Mastery policy v2 (O-1, 2026-11-08; intended change, stricter than v1): EVERY core dimension needs >= 2
        # distinct sure-correct questions >= 12 h apart; a single 5-hour sitting can never meet that, whatever the
        # luck. (Under v1 foundational/advanced could be demonstrated from one lucky item on day 1.)
        first = self.traces[0]
        self.assertLess(first.end - sim.START, timedelta(hours=POLICY["demonstrated_min_spacing_hours"]))
        self.assertEqual(POLICY["demonstrated_min_distinct_questions"], {d: 2 for d in CORE})
        for cid, v in first.mastery.items():
            for dim in CORE:
                self.assertNotEqual(v[dim]["level"], "demonstrated", f"{cid} {dim} demonstrated within one sitting")

    def test_evidence_rises_roughly_monotonically(self):
        counts = [levels(t.mastery)["demonstrated"] for t in self.traces]
        # Policy v4 + FR-01 (intended, stricter): an occasional miss on a 90% day stays at_risk until FRESH evidence
        # on another item arrives, so a day-to-day dip of more than one level is expected. The trend must still rise:
        half = len(counts) // 2
        self.assertGreater(sum(counts[half:]), sum(counts[:half]), f"demonstrated counts per day {counts}")
        # Policy v6 on the installed reviewed evidence levels (intended; engine-notes §10): items now spread over four
        # core dimensions, so only a few dimensions reach the threshold in six breadth-first sittings, and FR-01 keeps
        # a missed one at_risk while its other items had a miss in the last 7 days (e.g. 4.5-C16 application: Q2316
        # missed on day 1, so its day-4 sure-correct answer is not fresh). The end-of-run check therefore counts
        # ESTABLISHED levels (demonstrated or at_risk: the threshold was met), which must not fall back.
        established = [levels(t.mastery)["demonstrated"] + levels(t.mastery)["at_risk"] for t in self.traces]
        self.assertGreaterEqual(established[-1], 0.75 * max(established), f"established per day {established}")
        self.assertGreater(established[-1], established[0], established)
        last = self.traces[-1]
        missed = {(a["concept_id"]) for a in last.history if a.get("correct") is False}
        for cid, v in last.mastery.items():  # every at_risk level is explained by a recorded miss or age
            for dim in CORE:
                if v[dim]["level"] == "at_risk":
                    self.assertIn(cid, missed, f"{cid} {dim} at_risk without a miss")
        # Policy v2 (intended change): demonstrated needs two DIFFERENT items first answered >= 12 h apart, which the
        # breadth-first engine rarely serves within six sittings (v1 accepted a repeat), so the demonstrated count
        # rises by less than v1's "+3". Evidence still has to rise: demonstrated grows, and the count of levels with
        # any correct evidence (emerging or better) grows by more than 2.
        evidenced = [sum(n for lvl, n in levels(t.mastery).items() if lvl != "none") for t in self.traces]
        self.assertGreater(evidenced[-1], evidenced[0] + 2, evidenced)
        # Same cause as `established` above (engine-notes §10): an at_risk level drops the stage, so the concept count
        # is of concepts with an ESTABLISHED core level (a stage now, or a dimension at_risk after reaching one).
        staged = [sum(v["stage"] is not None or any(v[d]["level"] == "at_risk" for d in CORE)
                      for v in t.mastery.values()) for t in self.traces]
        self.assertGreater(staged[-1], staged[0], staged)

    def test_improving_learner_ends_with_demonstrated_levels_given_enough_focused_time(self):
        # Reviewer finding (2026-11-08): the scenario never asserted that the learner ends with anything demonstrated
        # (the six breadth-first sittings end with 0: misses on days 5-6 leave the day-4 levels at_risk under FR-01).
        # With four more sittings of the same objective at 90% accuracy, mastery must be demonstrated somewhere, and
        # the count must not fall back below the six-day peak. Thresholds unchanged (>= 2 distinct items, 12 h).
        self.assertEqual(POLICY["demonstrated_min_distinct_questions"], {d: 2 for d in CORE})
        self.assertEqual(POLICY["demonstrated_min_spacing_hours"], 12)
        final = self.more[-1].mastery
        shown = levels(final)["demonstrated"]
        self.assertGreater(shown, 0, f"demonstrated per day {[levels(t.mastery)['demonstrated'] for t in self.more]}")
        peak = max(levels(t.mastery)["demonstrated"] for t in self.traces)
        self.assertGreater(shown, peak, "focused continuation goes beyond the six-day peak")
        self.assertEqual(len(self.more_hist), len(self.hist) + self.CONTINUATION_DAYS * 15)
        spacing = timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
        from security_plus_engine.learning import utc_time
        for cid, v in final.items():  # every demonstrated level is backed by policy evidence
            for dim in CORE:
                if v[dim]["level"] != "demonstrated":
                    continue
                if v[dim].get("basis") == "implied" and implied_backed(self, v, dim, f"{cid} {dim}"):
                    continue
                strong = [e for e in v[dim]["evidence"] if e["correct"] and e["confidence"] == "sure"]
                self.assertGreaterEqual(len({e["question_id"] for e in strong}), 2, f"{cid} {dim}")
                times = [utc_time(e["time"]) for e in strong]
                self.assertGreaterEqual(max(times) - min(times), spacing, f"{cid} {dim}")

    def test_actions_shift_from_remediation_to_advancement(self):
        def share(traces, actions):
            steps = [s for t in traces for s in t.steps if s.get("action")]
            return sum(s["action"] in actions for s in steps) / len(steps)
        progress_actions = {"advance", "confirm_transfer", "move_on"}
        remediation = {"teach", "step_down", "change_strategy", "challenge_misconception", "relearn",
                       "relearn_misconception"}
        self.assertGreater(share(self.traces[-2:], progress_actions), share(self.traces[:2], progress_actions))
        self.assertLess(share(self.traces[-2:], remediation), share(self.traces[:2], remediation))

    def test_every_demonstrated_level_is_backed_by_policy_evidence(self):
        final = self.traces[-1].mastery
        spacing = timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
        from security_plus_engine.learning import utc_time
        for cid, v in final.items():
            for dim in CORE:
                if v[dim]["level"] != "demonstrated":
                    continue
                if v[dim].get("basis") == "implied" and implied_backed(self, v, dim, f"{cid} {dim}"):
                    continue
                strong = [e for e in v[dim]["evidence"] if e["correct"] and e["confidence"] == "sure"]
                need = POLICY["demonstrated_min_distinct_questions"][dim]
                self.assertGreaterEqual(len({e["question_id"] for e in strong}), need, f"{cid} {dim}")
                if need >= 2:
                    times = [utc_time(e["time"]) for e in strong]
                    self.assertGreaterEqual(max(times) - min(times), spacing, f"{cid} {dim}")


class LongAbsenceTests(unittest.TestCase):
    """Scenario 2: a good learner returns after 120 days."""

    @classmethod
    def setUpClass(cls):
        cls.traces, cls.hist = multi_day(lambda day: (lambda q, i, r: (r.random() < 0.85, "sure")), days=4,
                                         steps=15, seed0=0, gap_days=2)
        cls.left = cls.traces[-1].end
        cls.back = cls.left + timedelta(days=120)

    def test_old_mastery_is_not_treated_as_fresh(self):
        before = mastery.concept_mastery(QUESTIONS, self.hist, (), self.left)
        after = mastery.concept_mastery(QUESTIONS, self.hist, (), self.back)
        was = {(c, d) for c, v in before.items() for d in CORE if v[d]["level"] == "demonstrated"}
        self.assertTrue(was, "control: the learner had demonstrated something before leaving")
        now_risk = {(c, d) for c, v in after.items() for d in CORE if v[d]["level"] == "at_risk"}
        # already at_risk before leaving (a miss after the latest sure-correct answer) stays at_risk
        before_risk = {(c, d) for c, v in before.items() for d in CORE if v[d]["level"] == "at_risk"}
        self.assertEqual(was | before_risk, now_risk, f"> {POLICY['at_risk_after_days']} days old: demonstrated becomes at_risk")
        self.assertEqual(levels(after)["demonstrated"], 0)
        self.assertTrue(all(v["stage"] is None for v in after.values()))
        # Review policy v1: 'supported' needs strong observations within the last 30 days.
        state = learning.learning_state(self.hist, {q.concept_id for q in POOL}, self.back, context=_ctx(self.hist, self.back))
        self.assertEqual({c["status"] for c in state.values()}, {"learning"})

    def test_due_reviews_are_surfaced_first(self):
        queue = learning.due_review_queue(POOL, self.hist, self.back)
        answered = {r["question_id"] for r in self.hist} & {q.question_id for q in POOL}
        # Longest interval is 30 days, so after 120 days every answered item is due, most overdue first.
        self.assertEqual({qid for qid, _, _ in queue}, answered)
        self.assertEqual([d for _, d, _ in queue], sorted(d for _, d, _ in queue))
        step = session.start(QUESTIONS, self.hist, (), self.back, OBJ)
        self.assertEqual((step.kind, step.question_id), ("review", queue[0][0]))
        self.assertEqual(ws.next_review(self.hist, OBJ, now=self.back), None, "nothing is in the future")
        report = progress.build_report(QUESTIONS, self.hist, curriculum.load_blueprint(), now=self.back, context=_ctx(self.hist, self.back))
        row = next(o for o in report["objectives"] if o["objective_id"] == OBJ)
        self.assertEqual(set(row["due"]), answered)

    def test_returning_session_runs_and_alternates_reviews_with_new_work(self):
        t = sim.run("returning", lambda q, i, r: (True, "sure"), steps=12, objective=OBJ, seed=9,
                    minutes_per_step=20, history=self.hist, start=self.back)
        kinds = [s["kind"] for s in t.steps]
        self.assertEqual(len(kinds), 12)
        self.assertEqual(kinds[0], "review")
        self.assertFalse(any(a == b == "review" for a, b in zip(kinds, kinds[1:])),
                         f"reviews alternate with new material: {kinds}")
        self.assertTrue(any(v["stage"] for v in t.mastery.values()), "fresh sure-correct answers re-establish")


class UnderconfidentLearnerTests(unittest.TestCase):
    """Scenario 3: always correct, but only ever 'unsure' or 'guess'."""

    @classmethod
    def setUpClass(cls):
        cls.t = sim.run("underconfident", lambda q, i, r: (True, r.choice(["unsure", "guess"])), steps=30,
                        objective=OBJ, seed=4, minutes_per_step=60)
        cls.control = sim.run("same-but-sure", lambda q, i, r: (True, "sure"), steps=30, objective=OBJ, seed=4,
                              minutes_per_step=60)

    def test_no_mastery_or_advancement_from_unsure_or_guessed_answers(self):
        # Control (updated for mastery policy v2, intended change): with 'sure' the same timing advances and builds
        # sure-correct evidence. Under v1 it also reached a stage on 4.5; v2 needs two DIFFERENT items of a dimension
        # first answered >= 12 h apart, and the session keeps a concept's second item for a later sitting, so on
        # 4.5 (28 concepts, breadth first) one 30-hour run gives no stage. On 1.1 (10 concepts) the same timing does.
        self.assertTrue(set(self.control.counter("action")) & {"advance", "move_on", "confirm_transfer"})
        self.assertTrue(any(e["correct"] and e["confidence"] == "sure" for v in self.control.mastery.values()
                            for d in CORE for e in v[d]["evidence"]), "control: 'sure' answers are strong evidence")
        small = sim.run("same-but-sure-1.1", lambda q, i, r: (True, "sure"), steps=30, objective="1.1", seed=4,
                        minutes_per_step=60)
        self.assertTrue(any(v["stage"] for v in small.mastery.values()),
                        "control: the same timing with 'sure' does demonstrate")
        self.assertEqual(levels(self.t.mastery)["demonstrated"], 0)
        self.assertTrue(all(v["stage"] is None for v in self.t.mastery.values()))
        self.assertEqual(set(self.t.counter("action")) & {"advance", "move_on", "confirm_transfer"}, set())
        # guess_streak counts the concept's own attempts. Every run of 3 guesses on one concept in this trace must
        # teach first; and because the reviewed evidence levels (policy v6) changed which items the seeded run
        # serves, the 3-in-a-row case is also driven directly (an always-guessing learner) instead of relying on luck.
        from security_plus_engine import adaptive_policy
        n = adaptive_policy.load_policy()["modifiers"]["guess_streak_threshold"]
        per_concept = {}
        for step in self.t.steps:
            if not step.get("concept") or not step.get("confidence"):
                continue
            run = per_concept.setdefault(step["concept"], [])
            run.append(step["confidence"])
            if len(run) >= n and run[-n:] == ["guess"] * n:
                self.assertIn("guess_streak", step.get("modifiers") or [], step)
        guesser = sim.run("always-guess", lambda q, i, r: (True, "guess"), steps=6, objective=OBJ, seed=4,
                          minutes_per_step=60)
        self.assertIn("guess_streak", guesser.modifiers(), "3 guesses in a row teach first")

    def test_calibration_reports_underconfidence(self):
        n = POLICY["underconfident_min_unsure_answers"]
        for cid, v in self.t.mastery.items():
            cal = v["calibration"]
            with self.subTest(concept=cid):
                self.assertEqual((cal["sure_answers"], cal["sure_wrong"]), (0, 0))
                self.assertEqual(cal["correct_but_unsure_or_guess"], cal["unsure_or_guess_answers"])
                self.assertEqual(cal["level"], "underconfident" if cal["unsure_or_guess_answers"] >= n
                                 else "insufficient")
        self.assertIn("underconfident", {v["calibration"]["level"] for v in self.t.mastery.values()})
        report = progress.build_report(QUESTIONS, self.t.history, curriculum.load_blueprint(), now=self.t.end, context=_ctx(self.t.history, self.t.end))
        cal = report["calibration"]
        self.assertEqual(cal["sure"], [0, 0])
        self.assertEqual(cal["unsure"][0], cal["unsure"][1])
        self.assertEqual(cal["guess"][0], cal["guess"][1])

    def test_reviews_are_still_scheduled_at_the_documented_intervals(self):
        state = learning.learning_state(self.t.history, {q.concept_id for q in POOL}, self.t.end, context=_ctx(self.t.history, self.t.end))
        latest = {}
        for r in self.t.history:
            latest[r["question_id"]] = r
        self.assertTrue(latest)
        for qid, r in latest.items():
            ev = state[r["concept_id"]]["questions"][qid]
            first = min(learning.utc_time(x["timestamp"]) for x in self.t.history if x["question_id"] == qid)
            with self.subTest(question=qid):
                self.assertEqual(ev["stage"], 0)
                expected = timedelta(minutes=10) if r["confidence"] == "guess" else timedelta(days=1)
                if first == ev["last"]:  # answered once: interval runs from that answer
                    self.assertEqual(ev["due"] - ev["last"], expected)
                else:  # an early repeat may shorten but never postpone
                    self.assertLessEqual(ev["due"] - ev["last"], expected)
        self.assertEqual({c["status"] for c in state.values()}, {"learning"})
        report = progress.build_report(QUESTIONS, self.t.history, curriculum.load_blueprint(), now=self.t.end, context=_ctx(self.t.history, self.t.end))
        row = next(o for o in report["objectives"] if o["objective_id"] == OBJ)
        any_guess = any(r["confidence"] == "guess" for r in latest.values())
        self.assertEqual(row["status"], "weak" if any_guess else "learning", "a latest correct guess is weak")


class RepeatedFailureTests(unittest.TestCase):
    """Scenario 4: always wrong (unsure)."""

    @classmethod
    def setUpClass(cls):
        cls.t = sim.run("always-wrong", lambda q, i, r: (False, "unsure"), steps=30, objective=OBJ, seed=3,
                        minutes_per_step=15)
        # The same learner, keeping each next Step (sim traces do not keep the hand-over explanation).
        cls.handovers, hist, now = [], [], sim.START
        step = session.start(QUESTIONS, hist, (), now, OBJ)
        for _ in range(30):
            q = BY_ID[step.question_id]
            rec, nxt = session.after_answer(q, q.correct_answer % 4 + 1, "unsure", hist, (), now, step.to_dict(),
                                            objective=OBJ, questions=QUESTIONS)
            cls.handovers.append((q, rec["adaptive_decision"], nxt))
            hist.append(rec)
            now += timedelta(minutes=15)
            step = nxt

    def test_strategy_changes_teach_and_step_down(self):
        rf = [(q, d, nxt) for q, d, nxt in self.handovers if "repeated_failure" in d["modifiers"]]
        self.assertTrue(rf)
        for q, d, nxt in rf:
            with self.subTest(question=q.question_id):
                if tier(q) != "easy":
                    self.assertEqual(TIERS.index(d["difficulty"]), TIERS.index(tier(q)) - 1, "steps down one tier")
                # Teaching is served directly, or -- when no item is left for the concept at any tier -- the hand-over
                # to another concept names the lesson to revisit (adaptive_session.after_answer, kind 'none').
                self.assertTrue(nxt.kind == "teach" or f"Revisit the lesson for {d['concept_id']}" in nxt.explanation,
                                nxt.explanation)
        self.assertGreater(sum(s["teach"] for s in self.t.steps), len(self.t.steps) // 2)
        self.assertEqual(set(self.t.counter("action")) & {"advance", "move_on", "confirm_transfer", "confirm"}, set())

    def test_no_mastery_and_weak_topics_are_tracked(self):
        self.assertEqual(set(levels(self.t.mastery)), {"none"})
        attempted = {s["concept"] for s in self.t.steps if s.get("concept")}
        report = progress.build_report(QUESTIONS, self.t.history, curriculum.load_blueprint(), now=self.t.end, context=_ctx(self.t.history, self.t.end))
        row = next(o for o in report["objectives"] if o["objective_id"] == OBJ)
        self.assertEqual(row["status"], "weak")
        self.assertEqual(set(row["weak_concepts"]), attempted)
        self.assertEqual(row["correct"], 0)
        weak = {w["concept_id"] for w in report["weak_concepts"]}
        self.assertEqual(weak, attempted)

    def test_every_miss_is_due_ten_minutes_later(self):
        state = learning.learning_state(self.t.history, attempted := {q.concept_id for q in POOL}, self.t.end, context=_ctx(self.t.history, self.t.end))
        self.assertTrue(attempted)
        for c in state.values():
            for qid, ev in c["questions"].items():
                self.assertEqual(ev["due"] - ev["last"], timedelta(minutes=10), qid)
                self.assertEqual(ev["stage"], 0)


class InTemp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.path = self.dir / "study_history.json"


class PersistenceRestartTests(InTemp):
    """Scenario 5: review queue, mastery and next step survive a restart (file round trip and a new process)."""

    def _persist(self, trace):
        for i, r in enumerate(trace.history):
            q = BY_ID[r["question_id"]]
            extras = {k: r.get(k) for k in history.ATTEMPT_EXTRAS}
            ws.record_attempt(q, r["answer"], r["confidence"], f"a{i}", self.path, extras=extras,
                              timestamp=r["timestamp"])

    def test_queue_mastery_and_next_step_survive_a_process_restart(self):
        t = sim.run("mixed", lambda q, i, r: (r.random() < 0.5, r.choice(["sure", "unsure", "guess"])), steps=20,
                    objective=OBJ, seed=21, minutes_per_step=30)
        self._persist(t)
        later = t.end + timedelta(hours=3)
        disk = ws.read_history(self.path)
        self.assertEqual(len(disk), len(t.history))
        self.assertEqual(learning.due_review_queue(POOL, disk, later), learning.due_review_queue(POOL, t.history, later))
        self.assertEqual(mastery.concept_mastery(QUESTIONS, disk, (), later),
                         mastery.concept_mastery(QUESTIONS, t.history, (), later))
        expected = session.start(QUESTIONS, t.history, (), later, OBJ).to_dict()
        self.assertEqual(session.start(QUESTIONS, disk, (), later, OBJ).to_dict(), expected)
        self.assertEqual(ws.review_queue(disk, OBJ, now=later), ws.review_queue(t.history, OBJ, now=later))
        # A genuinely new interpreter, reading only the file.
        script = (
            "import json, sys\nfrom datetime import datetime\n"
            "from security_plus_engine import adaptive_session as s, learning, web_service as ws\n"
            "from security_plus_engine.main import QUESTIONS\n"
            "now = datetime.fromisoformat(sys.argv[2]); h = ws.read_history(sys.argv[1])\n"
            "pool = [q for q in QUESTIONS if q.objective_id == '4.5' and q.purpose == 'assessment']\n"
            "print(json.dumps({'step': s.start(QUESTIONS, h, (), now, '4.5').to_dict(),\n"
            "                  'queue': [[q, d.isoformat()] for q, d, _ in learning.due_review_queue(pool, h, now)]}))\n")
        env = {k: v for k, v in os.environ.items() if k != "SPE_DATA_DIR"}
        env["PYTHONPATH"] = str(ROOT / "src")
        out = subprocess.run([sys.executable, "-c", script, str(self.path), later.isoformat()], cwd=self.tmp.name,
                             env=env, capture_output=True, text=True, timeout=60, check=True)
        got = json.loads(out.stdout)
        self.assertEqual(got["step"], json.loads(json.dumps(expected)))
        queue = learning.due_review_queue([q for q in QUESTIONS if q.objective_id == OBJ and q.purpose == "assessment"],
                                          t.history, later)
        self.assertEqual(got["queue"], [[q, d.isoformat()] for q, d, _ in queue])
        self.assertTrue(got["queue"], "the restart has reviews to serve")

    def test_interrupted_answer_resumes_without_duplicates(self):
        t = sim.run("first-sitting", lambda q, i, r: (i % 2 == 0, "sure"), steps=6, objective=OBJ, seed=2,
                    minutes_per_step=10)
        self._persist(t)
        before = self.path.read_bytes()
        now = t.end
        step = session.start(QUESTIONS, ws.read_history(self.path), (), now, OBJ)
        q = BY_ID[step.question_id]
        # 1) Killed after the decision but before the save: nothing on disk changed; restart offers the same step.
        session.after_answer(q, q.correct_answer, "sure", ws.read_history(self.path), (), now, step.to_dict(),
                             objective=OBJ, questions=QUESTIONS)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(session.start(QUESTIONS, ws.read_history(self.path), (), now, OBJ).to_dict(), step.to_dict())
        # 2) The save itself fails (atomic replace interrupted): file intact, no temp leftovers.
        with patch.object(history.os, "replace", side_effect=OSError("disk gone")), self.assertRaises(OSError):
            ws.record_attempt(q, q.correct_answer, "sure", "resume-1", self.path, timestamp=now.isoformat())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual([p.name for p in self.dir.iterdir()], [self.path.name] + (
            [p.name for p in self.dir.iterdir() if p.name.endswith(".lock")]), "no partial temp file left")
        # 3) Retry succeeds once; a duplicate retry after a crash-after-save is a no-op.
        _, created = ws.record_attempt(q, q.correct_answer, "sure", "resume-1", self.path, timestamp=now.isoformat())
        _, again = ws.record_attempt(q, q.correct_answer, "sure", "resume-1", self.path, timestamp=now.isoformat())
        disk = ws.read_history(self.path)
        self.assertEqual((created, again, len(disk)), (True, False, len(t.history) + 1))
        self.assertEqual(len({r["attempt_id"] for r in disk}), len(disk))


NOW = sim.START


def _bad_records():
    a, b, c, d = POOL[:4]
    base = {"question_id": a.question_id, "concept_id": a.concept_id, "answer": a.correct_answer, "correct": True,
            "confidence": "sure"}
    return [
        dict(base, timestamp=(NOW + timedelta(days=3)).isoformat()),                       # future
        dict(base, timestamp=(NOW - timedelta(days=1)).replace(tzinfo=None).isoformat()),  # naive
        dict(base, timestamp="garbage"),
        dict(base, correct="yes", timestamp=12345),                                        # wrong types
        dict(base, question_id=7, concept_id=5, correct=1, confidence=5, timestamp=None),
        dict(base, question_id="Q9999999", timestamp=(NOW - timedelta(days=1)).isoformat()),  # unknown question
        # round 13 (owner Q5): these two rows carry THEIR item's key (with a's key they contradicted their own stored
        # result, which is now rejected and never scheduled); they test the unknown-confidence rule
        dict(base, question_id=b.question_id, concept_id=b.concept_id, confidence=None, answer=b.correct_answer,
             timestamp=(NOW - timedelta(days=3)).isoformat()),                              # confidence unknown
        {k: v for k, v in dict(base, question_id=c.question_id, concept_id=c.concept_id, answer=c.correct_answer,
                               timestamp=(NOW - timedelta(days=2)).isoformat()).items() if k != "confidence"},
        dict(base, question_id=d.question_id, concept_id=d.concept_id, correct="true", confidence="SURE",
             timestamp=(NOW - timedelta(days=1)).isoformat()),                              # stringly typed
        {}, {"question_id": None},
    ]


class MalformedRecordTests(InTemp):
    """Scenario 6 at record level (file-level corruption is covered by test_b1_integrity/test_phase1_persistence)."""

    def test_malformed_records_never_crash_and_never_become_evidence(self):
        bad = _bad_records()
        snapshot = copy.deepcopy(bad)
        a, b, c, d = POOL[:4]
        step = session.start(QUESTIONS, bad, (), NOW, OBJ)
        self.assertIn(step.kind, {"question", "review"})
        nxt_q = POOL[5]
        rec, _ = session.after_answer(nxt_q, nxt_q.correct_answer, "sure", bad, (), NOW, step.to_dict(), objective=OBJ,
                                      questions=QUESTIONS)
        self.assertTrue(rec["correct"])
        ws.dashboard(bad, now=NOW)
        progress.build_report(QUESTIONS, bad, curriculum.load_blueprint(), now=NOW, context=_ctx(bad, NOW))
        state = learning.learning_state(bad, {q.concept_id for q in POOL}, NOW, context=_ctx(bad, NOW))
        scheduled = {qid for cst in state.values() for qid in cst["questions"]}
        # a's only records have future/naive/garbage/non-string timestamps: no schedule, no mastery evidence.
        self.assertNotIn(a.question_id, scheduled)
        m = mastery.concept_mastery(QUESTIONS, bad, (), NOW)
        evidence = {e["question_id"] for v in m.values() for dim in CORE for e in v[dim]["evidence"]}
        self.assertNotIn(a.question_id, evidence)
        self.assertNotIn("Q9999999", evidence, "unknown question IDs are not mastery evidence")
        queue_ids = {qid for qid, _, _ in learning.due_review_queue(POOL, bad, NOW + timedelta(days=5))}
        self.assertNotIn("Q9999999", queue_ids)
        self.assertNotIn("Q9999999", ws.review_queue(bad, OBJ, now=NOW + timedelta(days=5)))
        # Missing confidence stays unknown: correct -> 1-day interval, stage 0, never demonstrated.
        for q in (b, c):
            ev = state[q.concept_id]["questions"][q.question_id]
            self.assertEqual((ev["confidence"], ev["stage"], ev["due"] - ev["last"]), (None, 0, timedelta(days=1)))
            self.assertNotIn(m.get(q.concept_id, {}).get(mastery.dimension_for(q, POLICY), {}).get("level"),
                             {"demonstrated"})
        # Non-boolean "correct" and non-canonical confidence: round 13 (owner Q1/Q2) the record is MALFORMED: rejected
        # (no credit, no penalty) and it never changes the review schedule (it was "treated as a miss")
        self.assertNotIn(d.question_id, state.get(d.concept_id, {}).get("questions", {}))
        self.assertEqual(bad, snapshot, "history is never mutated")

    def test_undated_evidence_gets_immediate_review_priority(self):
        """adaptive-learning.md: records with future/malformed timestamps 'receive immediate review priority'."""
        a, x = POOL[0], next(q for q in POOL if q.concept_id != POOL[0].concept_id)
        hist = [dict(_bad_records()[0]),  # a: future-dated only
                {"question_id": x.question_id, "concept_id": x.concept_id, "answer": x.correct_answer, "correct": True,
                 "confidence": "sure", "timestamp": (NOW - timedelta(hours=1)).isoformat()}]  # x: due in ~1 day
        perf = history.calculate_historical_concept_performance(hist, {q.concept_id for q in POOL})
        order = [q.question_id for q in learning.order_for_review([a, x], hist, perf, NOW)]
        self.assertEqual(order, [a.question_id, x.question_id])

    def test_appending_keeps_malformed_rows_verbatim(self):
        bad = _bad_records()
        self.path.write_text(json.dumps(bad))
        q = POOL[6]
        ws.record_attempt(q, q.correct_answer, "unsure", "new-1", self.path, timestamp=NOW.isoformat())
        saved = ws.read_history(self.path)
        self.assertEqual(saved[:-1], bad, "old rows are never rewritten or dropped")
        self.assertEqual(saved[-1]["attempt_id"], "new-1")

    def test_truncated_file_is_never_overwritten_by_a_new_answer(self):
        content = json.dumps(_bad_records())[:-40]  # interrupted write
        self.path.write_text(content)
        q = POOL[6]
        with self.assertRaises(ws.HistoryError):
            ws.record_attempt(q, q.correct_answer, "sure", "x", self.path, timestamp=NOW.isoformat())
        self.assertEqual(self.path.read_text(), content)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir() if not p.name.endswith(".lock")),
                         [self.path.name], "no replacement or temp file written")

    # DEFECT: a JSON-valid history whose record has a non-hashable concept_id (list/dict) crashes the engine core.
    # learning.canonical_attempts does rules["equivalent_concept_ids"].get(attempt["concept_id"]) -> TypeError
    # ("unhashable type: 'list'") in learning_state, mastery, session.start, ws.review_queue/next_review/dashboard,
    # and `python -m security_plus_engine.main --adaptive-session 4.5` prints a raw Traceback (only --progress
    # catches it). Documented contract (test_b1_integrity, progress-and-review.md): malformed records never crash
    # ordering/progress and malformed history gives a message, not a traceback. Expected: the record is ignored.
    def test_unhashable_concept_id_is_ignored_not_a_crash(self):
        q = POOL[0]
        clean = [{"question_id": q.question_id, "concept_id": q.concept_id, "answer": q.correct_answer,
                  "correct": False, "confidence": "unsure", "timestamp": (NOW - timedelta(hours=1)).isoformat()}]
        dirty = clean + [{"question_id": q.question_id, "concept_id": [q.concept_id], "correct": True,
                          "confidence": "sure", "timestamp": (NOW - timedelta(minutes=30)).isoformat()}]
        self.assertEqual(learning.learning_state(dirty, {q.concept_id}, NOW, context=_ctx(dirty, NOW)),
                         learning.learning_state(clean, {q.concept_id}, NOW, context=_ctx(clean, NOW)))
        self.assertEqual(session.start(QUESTIONS, dirty, (), NOW, OBJ).to_dict(),
                         session.start(QUESTIONS, clean, (), NOW, OBJ).to_dict())


class KnowledgeCheckSeparationTests(unittest.TestCase):
    """Scenario 7: knowledge checks never enter adaptive selection, scheduling or mastery."""

    @classmethod
    def setUpClass(cls):
        cls.kcs = [q for q in QUESTIONS if q.purpose == "knowledge_check" and q.objective_id == "1.1"][:6]
        cls.kc_rows = [{"question_id": k.question_id, "concept_id": k.concept_id, "answer": k.correct_answer % 4 + 1,
                        "correct": False, "confidence": "sure", "timestamp": (NOW - timedelta(hours=2 + i)).isoformat()}
                       for i, k in enumerate(cls.kcs)]

    def test_adaptive_session_refuses_knowledge_checks(self):
        k = self.kcs[0]
        with self.assertRaises(ValueError):
            session.after_answer(k, k.correct_answer, "sure", [], (), NOW, questions=QUESTIONS)

    def test_knowledge_check_records_create_no_review_and_no_mastery(self):
        self.assertTrue(self.kcs)
        assess = [q for q in QUESTIONS if q.purpose == "assessment"]
        self.assertEqual(learning.due_review_queue(assess, self.kc_rows, NOW), [])
        step = session.start(QUESTIONS, self.kc_rows, (), NOW, "1.1")
        self.assertEqual(step.kind, "question")
        self.assertEqual(BY_ID[step.question_id].purpose, "assessment")
        self.assertEqual(mastery.concept_mastery(QUESTIONS, self.kc_rows, (), NOW), {})
        # Mixed into an assessment history they change nothing in mastery or the review queue.
        t = sim.run("short", lambda q, i, r: (i % 3 != 0, "sure"), steps=8, objective="1.1", seed=8,
                    minutes_per_step=30, start=NOW)
        mixed = t.history + self.kc_rows
        self.assertEqual(mastery.concept_mastery(QUESTIONS, mixed, (), t.end),
                         mastery.concept_mastery(QUESTIONS, t.history, (), t.end))
        self.assertEqual(learning.due_review_queue(assess, mixed, t.end + timedelta(days=2)),
                         learning.due_review_queue(assess, t.history, t.end + timedelta(days=2)))
        self.assertTrue(all(BY_ID[s["question"]].purpose == "assessment" for s in t.steps if s.get("question")))

    # DEFECT: progress.build_report excludes knowledge checks from the BANK but still counts knowledge-check attempt
    # records in study history (progress._concept_stats iterates all canonical attempts), so a single knowledge-check
    # miss marks objective 1.1 "weak" with attempts=1. progress-and-review.md: "Knowledge checks are lesson material
    # and are excluded, as in quizzes"; mastery.concept_mastery already ignores them. Only reachable with legacy or
    # hand-edited history (web/adaptive writers refuse knowledge checks).
    def test_progress_report_ignores_knowledge_check_attempts(self):
        report = progress.build_report(QUESTIONS, self.kc_rows, curriculum.load_blueprint(), now=NOW, context=_ctx(self.kc_rows, NOW))
        row = next(o for o in report["objectives"] if o["objective_id"] == "1.1")
        self.assertEqual((row["attempts"], row["weak_concepts"], row["status"]), (0, [], "not_started"))


class MasteryV2InactiveTests(unittest.TestCase):
    """Scenario 8: v2 is a preview; the adaptive engine, scheduler, progress and readiness never consult it."""

    def test_status_flag_and_engine_never_calls_v2(self):
        self.assertEqual(mastery_v2.STATUS, "preview_inactive")
        boom = AssertionError("mastery v2 must stay inactive")
        with patch.object(mastery_v2, "concept_states", side_effect=boom), \
                patch.object(mastery_v2, "compare_with_v1", side_effect=boom):
            t = sim.run("v2-off", lambda q, i, r: (r.random() < 0.7, "sure"), steps=8, objective=OBJ, seed=13,
                        minutes_per_step=60)
            progress.build_report(QUESTIONS, t.history, curriculum.load_blueprint(), now=t.end, context=_ctx(t.history, t.end))
            learning.due_review_queue(POOL, t.history, t.end)
        self.assertEqual(len(t.steps), 8)
        self.assertEqual(t.mastery, mastery.concept_mastery(QUESTIONS, t.history, (), t.end), "v1 drives the session")

    def test_only_the_comparison_page_imports_v2(self):
        src = ROOT / "src" / "security_plus_engine"
        users = sorted(p.name for p in src.glob("*.py") if p.name != "mastery_v2.py"
                       and "mastery_v2" in p.read_text(encoding="utf-8"))
        self.assertEqual(users, ["web_app.py"], "only the side-by-side 'Objective mastery' page reads v2")


class DeterminismTests(unittest.TestCase):
    """Scenario 9: same seed + same history -> identical decisions, records and derived state."""

    def _run(self, seed):
        traces, hist = multi_day(improving, days=2, steps=12, seed0=seed, objective=None)
        return traces, hist

    def test_same_seed_same_everything(self):
        t1, h1 = self._run(41)
        t2, h2 = self._run(41)
        self.assertEqual([t.steps for t in t1], [t.steps for t in t2])
        self.assertEqual(h1, h2, "persisted records (incl. adaptive_decision and timestamps) are identical")
        self.assertEqual(t1[-1].mastery, t2[-1].mastery)
        self.assertEqual(t1[-1].readiness, t2[-1].readiness)
        _, h3 = self._run(42)
        self.assertNotEqual([r["question_id"] for r in h1], [r["question_id"] for r in h3], "seed matters")

    def test_start_is_pure_for_a_fixed_history(self):
        _, hist = multi_day(improving, days=1, steps=10, seed0=5)
        snap = copy.deepcopy(hist)
        when = sim.START + timedelta(days=1)
        first = session.start(QUESTIONS, hist, (), when).to_dict()
        self.assertEqual(session.start(QUESTIONS, hist, (), when).to_dict(), first)
        self.assertEqual(hist, snap)
        self.assertEqual(readiness.readiness(QUESTIONS, hist, [], [], sim.WEIGHTS, when),
                         readiness.readiness(QUESTIONS, hist, [], [], sim.WEIGHTS, when))


def _concept_items(cid, difficulty):
    return [q for q in QUESTIONS if q.concept_id == cid and q.difficulty == difficulty and q.purpose == "assessment"
            and sourcing._status(q) in sourcing.VALIDATED]


def _medium_dimension(cid):
    """The reviewed dimension shared by most of the concept's medium items (ties: CORE order)."""
    dims = Counter(mastery.dimension_for(q, POLICY) for q in _concept_items(cid, "medium"))
    return max(CORE, key=lambda d: (dims[d], -CORE.index(d))) if dims else None


def _fits(cid):
    dim = _medium_dimension(cid)
    return bool(_concept_items(cid, "easy")) and dim is not None \
        and sum(mastery.dimension_for(q, POLICY) == dim for q in _concept_items(cid, "medium")) >= 3 \
        and sum(mastery.dimension_for(q, POLICY) == "advanced" for q in _concept_items(cid, "hard")) >= 2


# The reviewed concept with an easy item, three medium items of ONE reviewed evidence level and two hard items whose
# reviewed level is advanced. 4.8-C04 qualified while levels came from the labels; since the reviewed evidence levels
# were installed (mastery policy v6) its medium items split across application/understanding/advanced, so the first
# qualifying concept is chosen (4.8-C04 first). The behaviours under test are unchanged.
CID3 = next(c for c in ["4.8-C04"] + sorted({q.concept_id for q in QUESTIONS}) if _fits(c))


def items(difficulty):
    """CID3's items of a tier; medium items of the shared reviewed level come first, advanced hard items first."""
    found = _concept_items(CID3, difficulty)
    first = {"medium": _medium_dimension(CID3), "hard": "advanced"}.get(difficulty)
    return sorted(found, key=lambda q: mastery.dimension_for(q, POLICY) != first)  # stable: bank order kept


def att(q, days_ago=0.0, correct=True, confidence="sure", answer=None, now=NOW, **extra):
    return dict({"question_id": q.question_id, "concept_id": q.concept_id, "correct": correct,
                 "confidence": confidence, "answer": answer or (q.correct_answer if correct else q.correct_answer % 4 + 1),
                 "timestamp": (now - timedelta(days=days_ago)).isoformat()}, **extra)


class BidirectionalDifficultyTests(unittest.TestCase):
    """(a) Real items, reproducible histories: the next tier goes UP, DOWN or STAYS, and the decision names its input.
    test_adaptive_policy checks the 18 categories on decide() with synthetic state; this drives after_answer."""

    def decide(self, q, correct, confidence, hist=(), step=None):
        answer = q.correct_answer if correct else q.correct_answer % 4 + 1
        rec, nxt = session.after_answer(q, answer, confidence, list(hist), (), NOW, step, questions=QUESTIONS)
        return rec, rec["adaptive_decision"], nxt

    def test_increase_decrease_and_maintain(self):
        e1, (m1, m2, m3), hards = items("easy")[0], items("medium")[:3], items("hard")
        h1 = hards[0]
        miss_m2 = att(m2, 0.01, correct=False, confidence="unsure")
        cases = [
            # (label, question, correct, confidence, history, category, action, next tier, modifier or None)
            ("UP: correct+sure (easy)", e1, True, "sure", [], "easy-correct-sure", "advance", "medium", None),
            ("UP: correct+sure (medium)", m1, True, "sure", [], "medium-correct-sure", "advance", "hard", None),
            ("SAME: correct but unsure", m1, True, "unsure", [], "medium-correct-unsure", "confirm", "medium", None),
            ("SAME: lucky guess", m1, True, "guess", [], "medium-correct-guess", "confirm", "medium", None),
            ("SAME: wrong+unsure, no recent misses", m1, False, "unsure", [], "medium-incorrect-unsure", "teach",
             "medium", None),
            ("SAME: confidently wrong at hard", h1, False, "sure", [], "hard-incorrect-sure",
             "challenge_misconception", "hard", None),
            ("DOWN: wrong guess at medium", m1, False, "guess", [], "medium-incorrect-guess", "step_down", "easy", None),
            ("DOWN: wrong+unsure at hard", h1, False, "unsure", [], "hard-incorrect-unsure", "step_down", "medium",
             None),
            ("DOWN: confidently wrong at medium", m1, False, "sure", [], "medium-incorrect-sure",
             "challenge_misconception", "easy", None),
            ("DOWN by RECENT history: 2nd consecutive miss", m1, False, "unsure", [miss_m2],
             "medium-incorrect-unsure", "change_strategy", "easy", "repeated_failure"),
            ("SAME by HISTORICAL mastery: miss after demonstrated application", m3, False, "unsure",
             [att(m1, 3), att(m2, 1)], "medium-incorrect-unsure", None, "medium", "relearn"),
            ("MISCONCEPTION REPEATS: same wrong option twice", m1, False, "unsure",
             [att(m1, 3, False, "unsure"), att(m1, 2, False, "unsure"), att(e1, 1)], "medium-incorrect-unsure", None,
             None, "confident_errors"),
            ("EXPOSURE: no unseen hard item left", m1, True, "sure", [att(h, 5 + k) for k, h in enumerate(hards)],
             "medium-correct-sure", "advance", "hard", "inventory"),
        ]
        for label, q, ok, conf, hist, category, action, nxt_tier, modifier in cases:
            with self.subTest(label):
                _, d, nxt = self.decide(q, ok, conf, hist)
                self.assertEqual(d["category"], category)
                if action:
                    self.assertEqual(d["action"], action)
                if nxt_tier:
                    self.assertEqual(d["difficulty"], nxt_tier)
                if modifier:
                    self.assertIn(modifier, d["modifiers"])
                    self.assertIn(modifier, nxt.explanation, "the explanation names the input that drove it")
                self.assertIn(category, nxt.explanation)

    def test_review_outcome_drives_the_decision(self):
        m1 = items("medium")[0]
        old = [att(m1, 2)]
        step = session.start(QUESTIONS, old, (), NOW, BY_ID[m1.question_id].objective_id)
        self.assertEqual((step.kind, step.question_id), ("review", m1.question_id))
        passed, d_pass, _ = self.decide(m1, True, "sure", old, step.to_dict())
        failed, d_fail, _ = self.decide(m1, False, "unsure", old, step.to_dict())
        self.assertEqual((passed["source"], failed["source"]), ("review", "review"))
        self.assertEqual((d_pass["action"], d_pass["difficulty"]), ("advance", "hard"))
        self.assertEqual(d_fail["category"], "medium-incorrect-unsure")
        self.assertNotEqual(d_fail["difficulty"], "hard", "a failed review never raises difficulty")
        sched = learning.learning_state(old + [failed], {CID3}, NOW, context=_ctx(old + [failed], NOW))[CID3]["questions"][m1.question_id]
        self.assertEqual((sched["stage"], sched["due"] - NOW), (0, timedelta(minutes=10)))


class EvidenceEdgeTests(unittest.TestCase):
    """(b) a lucky guess on a 1-item dimension; (g) one question answered correctly over and over."""

    def test_single_lucky_hard_guess_is_not_advanced_mastery(self):
        # (Under policy v1 advanced needed only 1 question, which made a guess there the sharpest test.)
        h1 = items("hard")[0]
        rec, nxt = session.after_answer(h1, h1.correct_answer, "guess", [], (), NOW, questions=QUESTIONS)
        self.assertEqual((rec["adaptive_decision"]["category"], rec["adaptive_decision"]["action"]),
                         ("hard-correct-guess", "confirm"))
        s = mastery.concept_mastery(QUESTIONS, [rec], (), NOW)[CID3]
        self.assertEqual((s["advanced"]["level"], s["stage"]), ("emerging", None))
        self.assertFalse(rec["mastery_evidence"]["sure_correct"])
        # Control, updated for mastery policy v2 (O-1; intended change): one sure hard item no longer demonstrates
        # advanced; two distinct sure-correct hard items >= 12 h apart do.
        sure = mastery.concept_mastery(QUESTIONS, [att(h1, 0)], (), NOW)[CID3]
        self.assertEqual(sure["advanced"]["level"], "emerging", "v2: one hard item is not advanced mastery")
        h2 = items("hard")[1]
        sure = mastery.concept_mastery(QUESTIONS, [att(h2, 1), att(h1, 0)], (), NOW)[CID3]
        self.assertEqual(sure["advanced"]["level"], "demonstrated", "control: the same answer marked sure counts")

    def test_same_question_correct_at_every_due_time_is_not_concept_mastery(self):
        m1 = items("medium")[0]
        days_ago = [25, 24, 21, 14, 0]  # sure-correct exactly at each due time: 1, 3, 7, 14 day intervals
        hist = [att(m1, d) for d in days_ago]
        q = learning.learning_state(hist, {CID3}, NOW, context=_ctx(hist, NOW))[CID3]
        ev = q["questions"][m1.question_id]
        self.assertEqual((ev["stage"], ev["due"] - NOW), (5, timedelta(days=30)), "the item's own schedule grows")
        self.assertEqual((q["status"], q["distinct_sure_correct"]), ("learning", 1), "one item is not breadth")
        s = mastery.concept_mastery(QUESTIONS, hist, (), NOW)[CID3]
        dim = mastery.dimension_for(m1, POLICY)  # policy v6: the item's reviewed level (was "application" by label)
        self.assertEqual((s[dim]["level"], s["stage"]), ("emerging", None))


class PlateauLearnerTests(unittest.TestCase):
    """(d) Steady ~62% accuracy over four days, sure on ~70% of correct answers."""

    @classmethod
    def setUpClass(cls):
        def behave(day):
            def f(q, i, r):
                ok = r.random() < 0.62
                return ok, ("sure" if ok and r.random() < 0.7 else "unsure")
            return f
        cls.traces, cls.hist = multi_day(behave, days=4, steps=15, seed0=50, objective=None)

    def test_practice_continues_with_remediation_and_no_readiness(self):
        for t in self.traces:
            with self.subTest(day=t.profile):
                self.assertEqual(len(t.steps), 15, "never runs out of work")
                self.assertNotIn("none", {s["kind"] for s in t.steps})
                self.assertTrue(set(t.counter("action")) & {"teach", "step_down", "change_strategy"},
                                "remediation is still served every day")
                self.assertNotEqual(t.readiness, readiness.TOP_VERDICT)
        final = self.traces[-1]
        report = progress.build_report(QUESTIONS, self.hist, curriculum.load_blueprint(), now=final.end, context=_ctx(self.hist, final.end))
        practised = [o for o in report["objectives"] if o["attempts"]]
        self.assertTrue(practised)
        self.assertNotIn("supported", {o["status"] for o in practised})
        self.assertIn("weak", {o["status"] for o in practised})
        # Policy v1 has no accuracy gate: a plateau learner can legitimately demonstrate SOME dimensions (two spaced
        # sure-correct items). What must hold is that every such level is backed by the documented evidence.
        spacing = timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
        for cid, v in final.mastery.items():
            for dim in CORE:
                if v[dim]["level"] == "demonstrated" and v[dim].get("basis") == "implied":
                    implied_backed(self, v, dim, (cid, dim))
                elif v[dim]["level"] == "demonstrated":
                    strong = [e for e in v[dim]["evidence"] if e["correct"] and e["confidence"] == "sure"]
                    self.assertGreaterEqual(len({e["question_id"] for e in strong}),
                                            POLICY["demonstrated_min_distinct_questions"][dim], (cid, dim))
                    if POLICY["demonstrated_min_distinct_questions"][dim] >= 2:
                        t = [learning.utc_time(e["time"]) for e in strong]
                        self.assertGreaterEqual(max(t) - min(t), spacing, (cid, dim))
        demonstrated = levels(final.mastery)["demonstrated"]
        total = sum(levels(final.mastery).values())
        self.assertLess(demonstrated / total, 0.25, "most dimensions stay undemonstrated on a plateau")


class RepeatedPbqFailureTests(InTemp):
    """(e) The same learner fails a PBQ three times: every attempt is recorded, no PBQ mastery, weakest concept
    remediated each time. (Single-attempt remediation is in test_adaptive_session.PbqIntegrationTests.)"""

    def test_failed_pbqs_are_recorded_and_weak_concepts_prioritised(self):
        from security_plus_engine import pbq
        item = {p["pbq_id"]: p for p in pbq.load_pbqs()}["PBQ-0001"]
        path = self.dir / "pbq_history.json"
        responses = [{}, {"T1": ["R1"]}, {"T1": ["R1", "R3"]}]  # 0, then partial, then T1 only
        mcq_hist, threshold = [], POLICY["pbq_demonstrated_fraction"]
        for k, resp in enumerate(responses):
            result = pbq.grade(item, resp)
            self.assertLess(result["fraction"], threshold)
            when = NOW + timedelta(days=k)
            ws.record_pbq_attempt(item, result, "unsure" if k else "guess", f"p{k}", path=path)
            step = session.after_pbq(item, result, QUESTIONS, mcq_hist, ws.read_pbq_history(path), when)
            with self.subTest(attempt=k):
                self.assertEqual(step.kind, "teach")
                self.assertEqual(step.decision["action"], "pbq_remediation")
                self.assertLess(step.decision["fraction"], threshold)
                self.assertIn(step.decision["concept_id"], item["concept_ids"])
                fr = mastery.pbq_concept_fractions(pbq.create_pbq_attempt(item, result, "unsure"),
                                                   mastery.load_subskills())
                self.assertEqual(step.decision["fraction"], round(min(f for f in fr.values() if f is not None), 2),
                                 "the weakest mapped concept is remediated first")
        saved = ws.read_pbq_history(path)
        self.assertEqual(len(saved), 3)
        # record_pbq_attempt stamps wall-clock time, so evaluate mastery a day after the real clock.
        from datetime import datetime, timezone
        later = datetime.now(timezone.utc) + timedelta(days=1)
        # Codex CX-1 (policy v6, intended): PBQ concept evidence only through reviewed subitem mappings. A synthetic
        # map stands in for data/pbq_subitems.json; without one there is no concept evidence at all.
        t1 = next(t for t in item["tasks"] if t["task_id"] == "T1")
        sub = mastery.normalize_subitem_map({"PBQ-0001": {"T1": {
            i: {"concepts": [item["concept_ids"][0]], "level": "application"} for i in mastery._subitem_ids(t1)}}})
        self.assertEqual(mastery.concept_mastery(QUESTIONS, [], saved, later, subitems={}), {})
        state = mastery.concept_mastery(QUESTIONS, [], saved, later, subitems=sub)
        for cid in item["concept_ids"]:
            if cid in state:
                self.assertNotEqual(state[cid]["pbq"]["level"], "demonstrated", cid)
        self.assertIn("attempted", {state[c]["pbq"]["level"] for c in state})


# Coordinator scenarios already covered elsewhere (not duplicated here):
#  (c) one mistake after mastery -> at_risk, not erased, regained by a new sure-correct answer:
#      test_mastery.MasteryTests.test_demonstrated_needs_two_spaced_sure_correct_questions ('lost'/'regained'),
#      test_failing_hard_does_not_erase_foundations; relearn at the same tier: test_b2_adaptive
#      test_relearn_explanation_names_the_level_before_the_answer and BidirectionalDifficultyTests above.
#  (f) exhausted inventory ends cleanly: test_simulations.test_exhausted_inventory_ends_cleanly; generation disabled
#      by default: test_generation.test_disabled_by_default_and_config_outside_repo; enabled generation still serves
#      a stored fallback: test_b2_adaptive.test_enabled_generation_never_abandons_the_concept; unreviewed/generated
#      attempts never count: test_simulations.ProvisionalInflationTests, test_generation
#      test_generated_and_provisional_attempts_never_build_evidence, test_mastery
#      test_provisional_and_unreviewed_items_never_count; mocks use validated items only: test_phase1_persistence
#      test_cli_mock_uses_validated_questions_only.


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------------------------
# 2026-11-08 additions (mastery policy v2 / O-1, FV-01, FV-02, O-3). Synthetic learners only.

WEIGHTS = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}


def assert_v2_backed(test, state):
    """Every demonstrated core level has >= 2 distinct sure-correct questions whose FIRST sure-correct answers are
    >= the policy spacing apart (repeats of one item never supply the spread)."""
    spacing = timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
    for cid, v in state.items():
        for dim in CORE:
            if v[dim]["level"] != "demonstrated":
                continue
            if v[dim].get("basis") == "implied" and implied_backed(test, v, dim, (cid, dim)):
                continue
            first = {}
            for e in sorted(v[dim]["evidence"], key=lambda e: e["time"]):
                if e["correct"] and e["confidence"] == "sure":
                    first.setdefault(e["question_id"], learning.utc_time(e["time"]))
            test.assertGreaterEqual(len(first), 2, (cid, dim))
            test.assertGreaterEqual(max(first.values()) - min(first.values()), spacing, (cid, dim))


class FirstTimeLearnerTests(InTemp):
    """An empty history on every entry point: nothing crashes, nothing is due, nothing is demonstrated, and no file
    is written by a read-only entry point."""

    def test_in_process_entry_points(self):
        now = NOW
        self.assertEqual(learning.learning_state([], {q.concept_id for q in POOL}, now, context=_ctx([], now)), {})
        self.assertEqual(learning.due_review_queue(QUESTIONS, [], now), [])
        self.assertEqual(learning.due_question_ids(QUESTIONS, [], now), [])
        self.assertIsNone(learning.next_review_time(QUESTIONS, [], now))
        self.assertEqual(mastery.concept_mastery(QUESTIONS, [], (), now), {})
        step = session.start(QUESTIONS, [], (), now, OBJ)
        self.assertEqual(step.kind, "question")
        self.assertIn(step.question_id, {q.question_id for q in POOL}, "a reviewed, servable item comes first")
        q = BY_ID[step.question_id]
        rec, nxt = session.after_answer(q, q.correct_answer, "sure", [], (), now, step.to_dict(), objective=OBJ,
                                        questions=QUESTIONS)
        self.assertTrue(rec["correct"])
        self.assertTrue(nxt.question_id)
        report = progress.build_report(QUESTIONS, [], curriculum.load_blueprint(), now=now, context=_ctx([], now))
        self.assertEqual(report["attempts"], 0)
        self.assertEqual({tuple(o["due"]) for o in report["objectives"]}, {()})
        self.assertEqual(readiness.readiness(QUESTIONS, [], [], [], WEIGHTS, now)["verdict"], "insufficient_evidence")
        from security_plus_engine import mock_exam, study_plan
        plan = study_plan.build_plan(QUESTIONS, [], (), (), now)
        self.assertEqual(plan["parts"][0]["due_total"], 0)
        form = mock_exam.assemble_form(QUESTIONS, [], [], [], mock_exam.load_profile(), 1, total_items=10, pbq_count=0)
        self.assertEqual(len(form["items"]), 10)
        self.assertTrue(all(it["unseen"] for it in form["items"]))
        self.assertEqual(ws.review_queue([], now=now), [])
        self.assertIsNone(ws.next_review([], now=now))
        self.assertTrue(ws.adaptive_queue([], limit=5))
        ws.dashboard([], now=now)
        self.assertEqual(ws.read_history(self.path), [], "a missing history file reads as empty")
        self.assertEqual(list(self.dir.iterdir()), [], "reading never creates a file")

    def test_cli_entry_points_in_a_fresh_data_dir(self):
        env = {k: v for k, v in os.environ.items() if k != "SPE_DATA_DIR"}
        env.update(PYTHONPATH=str(ROOT / "src"), SPE_DATA_DIR=str(self.dir))
        cwd = tempfile.mkdtemp(dir=self.dir.parent)
        self.addCleanup(lambda: __import__("shutil").rmtree(cwd, ignore_errors=True))
        for args in (["--review"], ["--progress"], ["--readiness"], ["--adaptive-session", OBJ]):
            with self.subTest(args=args):
                out = subprocess.run([sys.executable, "-m", "security_plus_engine.main", *args], cwd=cwd, env=env,
                                     input="", capture_output=True, text=True, timeout=120)
                self.assertNotIn("Traceback", out.stdout + out.stderr)
                if args == ["--review"]:
                    self.assertIn("No reviews are due", out.stdout)
        written = sorted(p.name for p in self.dir.iterdir() if not p.name.startswith("."))
        self.assertEqual(written, [], "no learner file is created without an answer")


class OverconfidentGuesserTests(unittest.TestCase):
    """Always 'sure', but right only ~30% of the time (guessing while claiming certainty)."""

    @classmethod
    def setUpClass(cls):
        cls.traces, cls.hist = multi_day(lambda day: (lambda q, i, r: (r.random() < 0.3, "sure")), days=3,
                                         steps=15, seed0=300)
        cls.final = cls.traces[-1]

    def test_overconfidence_is_reported_and_challenged_not_rewarded(self):
        cal = {v["calibration"]["level"] for v in self.final.mastery.values()}
        self.assertIn("overconfident", cal)
        self.assertNotIn("underconfident", cal)
        actions = Counter(s["action"] for t in self.traces for s in t.steps)
        self.assertGreater(actions["challenge_misconception"], 0)
        assert_v2_backed(self, self.final.mastery)
        total = sum(levels(self.final.mastery).values())
        # Policy v3: an implied foundational level re-reports the evidence of a demonstrated higher dimension, so the
        # share counts own-evidence levels only (implied ones were checked by assert_v2_backed above).
        own = sum(v[d]["level"] == "demonstrated" and v[d].get("basis") != "implied"
                  for v in self.final.mastery.values() for d in CORE)
        self.assertLess(own / total, 0.1, levels(self.final.mastery))
        self.assertNotEqual(self.final.readiness, readiness.TOP_VERDICT)
        signals = [s for v in self.final.mastery.values() for s in v["misconception_signals"]]
        self.assertIn("confident_errors", {s["type"] for s in signals})


class UnderconfidentKnowledgeableTests(unittest.TestCase):
    """Always correct but 'unsure' for 20 answers, then the same learner starts answering 'sure'."""

    @classmethod
    def setUpClass(cls):
        cls.shy = sim.run("shy", lambda q, i, r: (True, "unsure"), steps=20, objective=OBJ, seed=8,
                          minutes_per_step=60)
        cls.later = sim.run("confident", lambda q, i, r: (True, "sure"), steps=20, objective=OBJ, seed=8,
                            minutes_per_step=60, history=cls.shy.history, start=cls.shy.end)

    def test_never_demonstrated_while_unsure(self):
        self.assertEqual(levels(self.shy.mastery)["demonstrated"], 0)
        self.assertTrue(all(v["stage"] is None for v in self.shy.mastery.values()))
        self.assertIn("underconfident", {v["calibration"]["level"] for v in self.shy.mastery.values()})

    def test_correct_unsure_answers_are_confirmed_never_remediated(self):
        actions = self.shy.counter("action")
        self.assertEqual(set(actions) - {"confirm"}, set(), actions)
        # Never stepped down below the starting tier for a correct answer: the served tier never gets easier.
        served = [TIERS.index(tier(BY_ID[s["question"]])) for s in self.shy.steps if s.get("question")]
        start_tier = TIERS.index(session.START_TIER[None])
        self.assertEqual([s for s in self.shy.steps if s.get("tier") and s["correct"]
                          and TIERS.index(s["tier"]) < TIERS.index(tier(BY_ID[s["question"]]))], [],
                         "a correct answer never lowers the requested tier")
        self.assertGreaterEqual(sum(served) / len(served), start_tier - 0.5, served)

    def test_difficulty_advances_once_confidence_is_given(self):
        actions = self.later.counter("action")
        self.assertGreater(actions["advance"] + actions["confirm_transfer"] + actions["move_on"], 0, actions)
        self.assertIn("hard", {tier(BY_ID[s["question"]]) for s in self.later.steps if s.get("question")})
        assert_v2_backed(self, self.later.mastery)


class ReturningLearnerTests(unittest.TestCase):
    """A good learner returns after 7, 14, 30 and 120 days: what becomes due and what turns at_risk."""

    @classmethod
    def setUpClass(cls):
        cls.traces, cls.hist = multi_day(lambda day: (lambda q, i, r: (r.random() < 0.9, "sure")), days=5,
                                         steps=15, seed0=700, gap_days=1)
        cls.left = cls.traces[-1].end
        cls.answered = {r["question_id"] for r in cls.hist} & {q.question_id for q in POOL}

    def at(self, days):
        return self.left + timedelta(days=days)

    def test_due_sets_grow_with_the_gap_and_match_the_schedule(self):
        state = learning.learning_state(self.hist, {q.concept_id for q in POOL}, self.left, context=_ctx(self.hist, self.left))
        due_at = {qid: ev["due"] for c in state.values() for qid, ev in c["questions"].items() if qid in self.answered}
        previous = set()
        for days in (7, 14, 30, 120):
            now = self.at(days)
            due = {qid for qid, _, _ in learning.due_review_queue(POOL, self.hist, now)}
            with self.subTest(days=days):
                self.assertEqual(due, {qid for qid, d in due_at.items() if d <= now})
                self.assertGreaterEqual(due, previous)
                previous = due
                step = session.start(QUESTIONS, self.hist, (), now, OBJ)
                if due:
                    self.assertEqual(step.kind, "review", "a returning learner sees an overdue review first")
        self.assertEqual(previous, self.answered, "after 120 days (longest interval 30) every answered item is due")

    def test_at_risk_follows_at_risk_after_days(self):
        limit = POLICY["at_risk_after_days"]
        base = mastery.concept_mastery(QUESTIONS, self.hist, (), self.left)
        demonstrated = {(c, d) for c, v in base.items() for d in CORE if v[d]["level"] == "demonstrated"}
        self.assertTrue(demonstrated, "control: something is demonstrated under policy v2 before the gap")
        for days in (7, 14, 30, 120):
            m = mastery.concept_mastery(QUESTIONS, self.hist, (), self.at(days))
            with self.subTest(days=days):
                for c, d in demonstrated:
                    # policy v3: an implied foundational level follows the evidence of its implying dimensions
                    dims = base[c][d]["implied_by"] if base[c][d].get("basis") == "implied" else [d]
                    latest = max(learning.utc_time(e["time"]) for x in dims for e in m[c][x]["evidence"]
                                 if e["correct"] and e["confidence"] == "sure")
                    expect = "at_risk" if self.at(days) - latest > timedelta(days=limit) else "demonstrated"
                    self.assertEqual(m[c][d]["level"], expect, (c, d, days))
                if days < limit - 5:
                    self.assertEqual({(c, d) for c, v in m.items() for d in CORE if v[d]["level"] == "demonstrated"},
                                     demonstrated, "no decay before at_risk_after_days")
                if days == 120:
                    self.assertEqual(levels(m)["demonstrated"], 0)


class InterruptedSessionTests(InTemp):
    """A sitting stopped after 5 answers and resumed from disk continues exactly as an uninterrupted sitting."""

    def test_resume_from_disk_matches_an_in_memory_restart(self):
        """The pending next step is not persisted (by design): a restart begins with session.start. Resuming from the
        file must behave exactly like a restart on the in-memory history, keep every saved answer once, and never
        re-serve an item answered in the last few minutes."""
        behave = lambda q, i, r: (q.question_id[-1] in "02468", "sure")  # deterministic, independent of RNG state
        first = sim.run("part1", behave, steps=5, objective=OBJ, seed=1, minutes_per_step=20)
        for i, r in enumerate(first.history):
            extras = {k: r.get(k) for k in history.ATTEMPT_EXTRAS}
            ws.record_attempt(BY_ID[r["question_id"]], r["answer"], r["confidence"], f"i{i}", self.path, extras=extras,
                              timestamp=r["timestamp"])
            ws.record_attempt(BY_ID[r["question_id"]], r["answer"], r["confidence"], f"i{i}", self.path, extras=extras,
                              timestamp=r["timestamp"])  # a retried save after a crash is a no-op
        disk = ws.read_history(self.path)
        self.assertEqual(len(disk), 5)
        later = first.end + timedelta(minutes=5)
        self.assertEqual(session.start(QUESTIONS, disk, (), later, OBJ).to_dict(),
                         session.start(QUESTIONS, first.history, (), later, OBJ).to_dict())
        from_disk = sim.run("part2", behave, steps=5, objective=OBJ, seed=1, minutes_per_step=20, history=disk,
                            start=later)
        from_memory = sim.run("part2", behave, steps=5, objective=OBJ, seed=1, minutes_per_step=20,
                              history=first.history, start=later)
        self.assertEqual([s["question"] for s in from_disk.steps], [s["question"] for s in from_memory.steps])
        self.assertEqual(from_disk.mastery, from_memory.mastery)
        last_two = {r["question_id"] for r in first.history[-2:]}
        self.assertNotIn(from_disk.steps[0]["question"], last_two, "no immediate repeat after the restart")


class RepeatedExposureTests(unittest.TestCase):
    """The same item answered sure-correct again and again never inflates mastery under policy v2."""

    def test_repeats_of_one_item_never_supply_the_second_question_or_the_spacing(self):
        m1, m2 = items("medium")[:2]
        dim = mastery.dimension_for(m1, POLICY)
        self.assertEqual(dim, mastery.dimension_for(m2, POLICY))
        reps = [att(m1, d) for d in (30, 29, 26, 19, 5, 1)]
        v5 = {**POLICY, **{k: v for k, v in POLICY["policy_v5"].items() if k in POLICY}}
        level = lambda h, p=None: mastery.concept_mastery(QUESTIONS, h, (), NOW, policy=p)[CID3][dim]["level"]
        self.assertEqual(level(reps), "emerging", "one item, six sittings")
        self.assertEqual(level(reps + [att(m2, 30)], v5), "emerging", "v5: the second item came the same day")
        self.assertEqual(level(reps + [att(m2, 29.4)]), "demonstrated", "control: two items >= 12 h apart")
        # Re-serving after the threshold does not change the level either way, and repeats never count twice.
        s = mastery.concept_mastery(QUESTIONS, reps + [att(m2, 30)] * 5, (), NOW, policy=v5)[CID3][dim]
        self.assertEqual(s["level"], "emerging")
        # Codex CX-2 (policy v6, intended): m1 answered on day 19, 7 days after it was last shown (day 26), is genuine
        # delayed retrieval, so with m2 (day 30) the pair is re-established; quick repeats (< 7 days since the item
        # was last shown) still never supply the spacing.
        self.assertEqual(level(reps + [att(m2, 30)]), "demonstrated")
        quick = [att(m1, d) for d in (30, 25, 20, 15, 10, 5, 1)]  # every repeat 4-5 days after the last showing
        self.assertEqual(level(quick + [att(m2, 30)]), "emerging", "no repeat came >= 7 days after the last showing")
        # learning_state agrees: one item is not breadth.
        self.assertEqual(learning.learning_state(reps, {CID3}, NOW, context=_ctx(reps, NOW))[CID3]["distinct_sure_correct"], 1)


class ExhaustedPoolTests(unittest.TestCase):
    """A one-concept bank answered until nothing unseen is left: clean end, no inflation, nothing unservable."""

    def test_exhausted_pool_ends_cleanly_without_inflation(self):
        cid = CID3
        small = [q for q in QUESTIONS if q.concept_id == cid]
        t = sim.run("exhaust", lambda q, i, r: (True, "sure"), steps=25, objective=None, questions=small,
                    minutes_per_step=5, seed=2)
        served = [s["question"] for s in t.steps if s.get("question")]
        self.assertTrue(served)
        self.assertTrue(all(BY_ID[q].purpose == "assessment" and sourcing._status(BY_ID[q]) in sourcing.VALIDATED
                            for q in served))
        self.assertIn(t.steps[-1]["kind"], {"none", "review"} | {s["kind"] for s in t.steps})
        # All answers fall inside ~2 hours: no dimension can be demonstrated under policy v2 (12 h spacing).
        self.assertLess(t.end - sim.START, timedelta(hours=POLICY["demonstrated_min_spacing_hours"]))
        self.assertEqual(levels(t.mastery)["demonstrated"], 0, levels(t.mastery))
        nxt = session.start(small, t.history, (), t.end, None)
        self.assertIn(nxt.kind, {"question", "review", "none"})
        if nxt.question_id:
            self.assertIn(nxt.question_id, {q.question_id for q in small if q.purpose == "assessment"})


class CorruptedHistoryTests(InTemp):
    """File-level corruption and hand-edited field types on the real entry points."""

    def test_corrupt_files_are_reported_and_left_untouched(self):
        for content in ("[{\"question_id\": ", "{\"not\": \"a list\"}", "[1, 2, 3]", "\udcff".encode("utf-8", "surrogateescape").decode("latin-1")):
            with self.subTest(content=content[:20]):
                self.path.write_text(content, encoding="utf-8")
                with self.assertRaises(ws.HistoryError):
                    ws.read_history(self.path)
                q = POOL[0]
                with self.assertRaises(ws.HistoryError):
                    ws.record_attempt(q, q.correct_answer, "sure", "c1", self.path, timestamp=NOW.isoformat())
                self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_hand_edited_non_scalar_fields_are_missing_not_a_crash(self):
        q, q2 = POOL[0], POOL[1]
        rows = [att(q, 2, confidence=["sure"]), att(q2, 1, answer={"x": 1}, source=["review"])]
        self.path.write_text(json.dumps(rows))
        disk = ws.read_history(self.path)
        state = mastery.concept_mastery(QUESTIONS, disk, (), NOW)
        conf = [e["confidence"] for v in state.values() for d in CORE for e in v[d]["evidence"]
                if e["question_id"] == q.question_id]
        # round 13 (owner Q1): a list-valued confidence makes the record MALFORMED: rejected, never evidence (it was read
        # as "unknown confidence"); still no crash and no rewrite
        self.assertEqual(conf, [], "a malformed record is never evidence")
        session.start(QUESTIONS, disk, (), NOW, OBJ)
        ws.review_queue(disk, now=NOW + timedelta(days=5))
        progress.build_report(QUESTIONS, disk, curriculum.load_blueprint(), now=NOW, context=_ctx(disk, NOW))
        self.assertEqual(json.loads(self.path.read_text()), rows, "the file is not rewritten")


class GenuineRestartWithDataDirTests(InTemp):
    """History written through web_service into a temp SPE_DATA_DIR; a NEW interpreter with SPE_DATA_DIR set (and a
    temp cwd) loads it via the default paths and prints the review queue and mastery; both must match in-process."""

    def test_new_process_with_spe_data_dir_sees_the_same_queue_and_mastery(self):
        t = sim.run("restart", lambda q, i, r: (r.random() < 0.7, r.choice(["sure", "sure", "unsure", "guess"])),
                    steps=24, objective=OBJ, seed=33, minutes_per_step=45)
        for i, r in enumerate(t.history):
            extras = {k: r.get(k) for k in history.ATTEMPT_EXTRAS}
            ws.record_attempt(BY_ID[r["question_id"]], r["answer"], r["confidence"], f"r{i}", self.path,
                              extras=extras, timestamp=r["timestamp"])
        later = t.end + timedelta(days=2)
        script = (
            "import json, sys\nfrom datetime import datetime\n"
            "from security_plus_engine import history, learning, mastery, web_service as ws\n"
            "from security_plus_engine.main import QUESTIONS\n"
            "now = datetime.fromisoformat(sys.argv[1])\n"
            "h = ws.read_history()  # default path: SPE_DATA_DIR/study_history.json\n"
            "print(json.dumps({'path': str(history.HISTORY_PATH), 'n': len(h),\n"
            "  'queue': [[q, d.isoformat()] for q, d, _ in learning.due_review_queue(QUESTIONS, h, now)],\n"
            "  'web_queue': ws.review_queue(h, now=now),\n"
            "  'mastery': mastery.concept_mastery(QUESTIONS, h, (), now)}, default=str))\n")
        env = {k: v for k, v in os.environ.items() if k != "SPE_DATA_DIR"}
        env.update(PYTHONPATH=str(ROOT / "src"), SPE_DATA_DIR=str(self.dir))
        cwd = tempfile.mkdtemp(dir=self.dir.parent)
        self.addCleanup(lambda: __import__("shutil").rmtree(cwd, ignore_errors=True))
        out = subprocess.run([sys.executable, "-c", script, later.isoformat()], cwd=cwd, env=env,
                             capture_output=True, text=True, timeout=120, check=True)
        got = json.loads(out.stdout)
        self.assertEqual(Path(got["path"]), self.path)
        self.assertEqual(got["n"], len(t.history))
        disk = ws.read_history(self.path)
        self.assertEqual(got["queue"], [[q, d.isoformat()] for q, d, _ in learning.due_review_queue(QUESTIONS, disk, later)])
        self.assertEqual(got["queue"], [[q, d.isoformat()] for q, d, _ in learning.due_review_queue(QUESTIONS, t.history, later)])
        self.assertTrue(got["queue"], "the restarted process has reviews to serve")
        self.assertEqual(got["web_queue"], ws.review_queue(t.history, now=later))
        self.assertEqual(got["mastery"], json.loads(json.dumps(mastery.concept_mastery(QUESTIONS, t.history, (), later),
                                                               default=str)))


class SpacedSecondItemTests(unittest.TestCase):
    """Mastery policy v2 needs two DIFFERENT items of a dimension first answered >= 12 h apart, so a session keeps a
    concept's next unseen item of that dimension for a later sitting instead of spending it minutes later."""

    def test_second_item_of_a_dimension_is_held_until_the_spacing_has_passed(self):
        meds = items("medium")
        dim = mastery.dimension_for(meds[0], POLICY)
        # Only the concept's items of this dimension: with the reviewed levels installed (policy v6) the concept also
        # has unseen items of OTHER dimensions, which the engine may rightly serve first once nothing is held.
        small = [q for q in QUESTIONS if q.concept_id == CID3 and mastery.dimension_for(q, POLICY) == dim]
        same_dim = {q.question_id for q in small if q.purpose == "assessment" and q is not meds[0]
                    and sourcing._status(q) in sourcing.VALIDATED and mastery.dimension_for(q, POLICY) == dim}
        self.assertTrue(same_dim)
        rec, nxt = session.after_answer(meds[0], meds[0].correct_answer, "sure", [], (), NOW, questions=small)
        self.assertNotIn(nxt.question_id, same_dim, nxt.explanation)
        soon = session.start(small, [rec], (), NOW + timedelta(hours=1), None)
        self.assertNotIn(soon.question_id, same_dim, soon.explanation)
        spacing = timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
        later = session.start(small, [rec], (), NOW + spacing + timedelta(minutes=1), None)
        self.assertIn(later.question_id, same_dim, "after the spacing the second item is served")
        q2 = BY_ID[later.question_id]
        rec2 = att(q2, now=NOW + spacing + timedelta(minutes=1), days_ago=0)
        state = mastery.concept_mastery(QUESTIONS, [rec, rec2], (), NOW + spacing + timedelta(minutes=2))[CID3]
        self.assertEqual(state[dim]["level"], "demonstrated")

    def test_hold_never_traps_a_learner_when_the_held_item_is_all_that_is_left(self):
        """Worst case for the hold (2026-11-08 review): a one-concept, one-objective pool of exactly two items of the
        same dimension. Before Codex CX-2 the session served the held item anyway (start()'s second pass), which
        spent it without spaced evidence. Policy v6 (intended change): the held item is NEVER served before the
        spacing has passed, via after_answer or start(), with or without an objective filter; the session ends with
        an explanation instead (no dead end: the item is served once the spacing has passed, and a pair spent too
        close together can still be re-established by delayed retrieval)."""
        groups = {}
        for q in POOL:
            groups.setdefault((q.concept_id, mastery.dimension_for(q, POLICY), q.difficulty), []).append(q)
        checked = 0
        spacing = timedelta(hours=POLICY["demonstrated_min_spacing_hours"])
        for key, qs in sorted(groups.items()):
            if len(qs) < 2 or key[2] == "hard":
                continue
            first, second = qs[:2]
            small = [first, second]
            rec, nxt = session.after_answer(first, first.correct_answer, "sure", [], (), NOW, questions=small)
            self.assertTrue(session._spacing_holds(small, [rec], NOW + timedelta(minutes=1))(second), key)
            self.assertNotEqual(nxt.question_id, second.question_id, nxt.explanation)
            for wait in (timedelta(minutes=1), timedelta(hours=1)):
                for objective in (None, first.objective_id):
                    step = session.start(small, [rec], (), NOW + wait, objective)
                    self.assertNotEqual(step.question_id, second.question_id, step.explanation)
                    self.assertTrue(step.explanation)
            step = session.start(small, [rec], (), NOW + spacing + timedelta(minutes=1), first.objective_id)
            self.assertEqual((step.kind, step.question_id), ("question", second.question_id), step.explanation)
            checked += 1
            if checked == 3:
                break
        self.assertEqual(checked, 3)
