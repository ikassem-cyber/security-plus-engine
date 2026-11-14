"""Simulated learner profiles driving the real adaptive engine (adaptive_session) over the real question bank.

Usage: PYTHONPATH=src python3 tools/simulate_learners.py   -> docs/learner-simulations.md (reproducible: fixed seeds)
       PYTHONPATH=src python3 tools/simulate_learners.py --policy-compare   -> prints the mastery v1 -> v2
       reinterpretation table quoted in docs/adaptive-policy.md (writes nothing)
Tests: tests/test_simulations.py asserts each profile's documented expected behaviour.
Histories are in memory only; no learner file is read or written.
"""
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from security_plus_engine import adaptive_session as session, mastery, readiness, sourcing  # noqa: E402
from security_plus_engine.main import QUESTIONS  # noqa: E402

START = datetime(2027, 1, 4, 9, tzinfo=timezone.utc)
WEIGHTS = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}


@dataclass
class Trace:
    profile: str
    steps: list = field(default_factory=list)
    history: list = field(default_factory=list)

    def counter(self, key):
        return Counter(s[key] for s in self.steps if s.get(key) is not None)

    def modifiers(self):
        return Counter(m for s in self.steps for m in s["modifiers"])


def run(profile, behave, steps=40, objective="4.5", questions=None, minutes_per_step=20, seed=7, gap_after=None,
        gap_days=0, history=None, start=None):
    """behave(question, step_index, rng) -> (correct: bool, confidence)."""
    questions = questions or QUESTIONS
    rng = random.Random(seed)
    trace = Trace(profile, history=list(history or []))
    now = start or START
    step = session.start(questions, trace.history, (), now, objective)
    for i in range(steps):
        if gap_after is not None and i == gap_after:
            now += timedelta(days=gap_days)
            step = session.start(questions, trace.history, (), now, objective)
        if not step.question_id:
            trace.steps.append({"i": i, "kind": step.kind, "category": None, "action": None, "tier": None,
                                "modifiers": [], "source": None, "concept": None})
            break
        q = next(x for x in questions if x.question_id == step.question_id)
        correct, confidence = behave(q, i, rng)
        answer = q.correct_answer if correct else q.correct_answer % 4 + 1
        record, nxt = session.after_answer(q, answer, confidence, trace.history, (), now, step.to_dict(),
                                           objective=objective, questions=questions)
        d = record["adaptive_decision"]
        trace.steps.append({"i": i, "kind": step.kind, "question": q.question_id, "concept": q.concept_id,
                            "difficulty": q.difficulty, "correct": correct, "confidence": confidence,
                            "category": d["category"], "action": d["action"], "tier": d["difficulty"],
                            "modifiers": d["modifiers"], "teach": nxt.kind == "teach",
                            "source": (nxt.source or {}).get("source"), "provisional": bool(record.get("provisional"))})
        trace.history.append(record)
        now += timedelta(minutes=minutes_per_step)
        step = nxt
    trace.end = now
    trace.mastery = mastery.concept_mastery(questions, trace.history, (), now)
    trace.readiness = readiness.readiness(questions, trace.history, [], [], WEIGHTS, now)["verdict"]
    return trace


def tier(q):
    return {"foundational": "easy"}.get(q.difficulty, q.difficulty)


PROFILES = {
    "beginner": (lambda q, i, r: (r.random() < 0.3, r.choice(["guess", "unsure"])),
                 "Weak fundamentals: ~30% correct, never sure. Expect teaching, step-downs/strategy changes, no advanced mastery."),
    "strong": (lambda q, i, r: (True, "sure"),
               "Always correct and sure. Expect advancement to hard, move_on, demonstrated stages."),
    "overconfident": (lambda q, i, r: (r.random() < 0.4, "sure"),
                      "Sure on every answer, ~40% correct. Expect misconception challenges and overconfident calibration."),
    "guesser": (lambda q, i, r: (r.random() < 0.6, "guess"),
                "Always guesses (~60% correct). Expect no advancement on guesses, guess-streak teaching, no demonstrated mastery."),
    "fails_hard": (lambda q, i, r: (tier(q) != "hard", "sure"),
                   "Strong at easy/medium, always wrong at hard. Expect step-downs from hard and preserved application mastery."),
}


def all_profiles():
    # 60-minute steps: 40 steps span > 12 h, the spacing the mastery policy requires between two questions.
    traces = {name: run(name, fn, seed=11, minutes_per_step=60) for name, (fn, _) in PROFILES.items()}
    # Forgetting: strong for 30 steps over a day, then a 60-day gap and errors.
    forgetful = lambda q, i, r: (i < 30, "sure")
    traces["forgetting"] = run("forgetting", forgetful, steps=45, minutes_per_step=60, gap_after=30, gap_days=60, seed=5)
    # Uneven: strong on 4.x concepts' first objective, weak elsewhere, session across two objectives.
    uneven = lambda q, i, r: (q.objective_id == "4.5", "sure" if q.objective_id == "4.5" else "unsure")
    traces["uneven"] = run("uneven", uneven, steps=40, objective=None, seed=3,
                           questions=[q for q in QUESTIONS if q.objective_id in {"4.5", "2.5"}])
    # Exhausted inventory: a bank containing one concept only.
    cid = Counter(q.concept_id for q in QUESTIONS if q.purpose == "assessment").most_common()[-1][0]
    small = [q for q in QUESTIONS if q.concept_id == cid]
    traces["exhausted"] = run("exhausted", lambda q, i, r: (True, "sure"), steps=15, objective=None, questions=small,
                              minutes_per_step=5, seed=2)
    return traces


EXPECTED = {
    "beginner": "teaching and step-downs/strategy changes on misses; no concept demonstrated; readiness insufficient",
    "strong": "advances toward hard (confirm_transfer); no misconception challenges; under mastery policy v2 one "
              "breadth-first run demonstrates nothing yet (a concept's second item of a dimension is kept >= 12 h; "
              "multi-day runs demonstrate and move on: tests/test_simulations.py)",
    "overconfident": "misconception challenges on sure misses; at least one concept calibrated as overconfident",
    "guesser": "never advances or moves on after a guess; guess_streak teaching; no concept demonstrated",
    "fails_hard": "no advance after a hard miss: a first sure miss is challenged at hard, repeated misses step down "
                  "(change_strategy); application still demonstrated for some concept",
    "forgetting": "after the 60-day gap: reviews/teaching are served and nothing is demonstrated (under policy v2 the "
                  "first day demonstrates nothing, so relearn/at_risk are checked on a multi-day learner in "
                  "tests/test_simulations.py)",
    "uneven": "practice concentrates on the weaker objective (2.5) and spreads over several of its concepts instead of "
              "looping on one; observed limitation: the stronger objective is not revisited within 40 steps",
    "exhausted": "inventory flagged; ends cleanly with a 'none' step; no crash; no knowledge checks served",
}


def report(traces):
    lines = ["# Learner simulations (generated by tools/simulate_learners.py)", "",
             "Real adaptive engine and question bank, scripted learners, simulated clock, in-memory history only. These "
             "check the engine behaves as documented; they say nothing about real learning outcomes. Assertions: "
             "tests/test_simulations.py.", ""]
    for name, t in traces.items():
        stages = Counter(v["stage"] or "none" for v in t.mastery.values())
        lines += [f"## {name}", "", f"- Expected: {EXPECTED[name]}",
                  f"- Steps: {len(t.steps)}; actions {dict(t.counter('action'))}",
                  f"- Tiers served: {dict(Counter(s.get('difficulty') for s in t.steps if s.get('difficulty')))}",
                  f"- Modifiers: {dict(t.modifiers())}; next-step sources {dict(t.counter('source'))}",
                  f"- Mastery stages: {dict(stages)}; readiness verdict: {t.readiness}", ""]
    return "\n".join(lines) + "\n"


def previous_policy():
    """Mastery policy v1 rebuilt from the previous_policy record in the policy file (O-1, 2026-11-08)."""
    current = mastery.load_policy()
    return {**current, **{k: v for k, v in current["previous_policy"].items() if k in current}}


def policy_reinterpretation():
    """O-1 reinterpretation check: generate every profile's history with mastery policy v1 in force (as histories
    recorded before 2026-11-08 were), then derive levels from the SAME histories under v1 and under v2.
    Returns {profile: {"v1": Counter(levels), "v2": Counter(levels), "v1_stages": n, "v2_stages": n}}."""
    from unittest.mock import patch
    old = previous_policy()
    with patch.object(mastery, "load_policy", lambda path=None: old):
        traces = all_profiles()
        # Multi-day learners (one sitting per day or every other day, history carried over), as in
        # tests/test_final_learner_scenarios.py.
        for name, behave, days, gap in (
                ("multi_day_strong (85% sure-correct, 4 sittings 2 days apart)",
                 lambda q, i, r: (r.random() < 0.85, "sure"), 4, 2),
                ("multi_day_improving (30% -> 90%, 6 daily sittings)", None, 6, 1)):
            hist, end = [], START
            for day in range(days):
                if behave is None:
                    def fn(q, i, r, day=day):
                        p = 0.3 + 0.6 * (day * 15 + i) / (6 * 15 - 1)
                        ok = r.random() < p
                        return ok, ("sure" if ok and r.random() < p + 0.1 else "unsure")
                else:
                    fn = behave
                tr = run(name, fn, steps=15, objective="4.5", seed=100 + day, minutes_per_step=20, history=hist,
                         start=START + timedelta(days=gap * day))
                hist, end = tr.history, tr.end
            tr.history, tr.end = hist, end
            traces[name] = tr
    out = {}
    for name, t in traces.items():
        row = {}
        for label, pol in (("v1", old), ("v2", mastery.load_policy())):
            m = mastery.concept_mastery(QUESTIONS, t.history, (), t.end, policy=pol)
            row[label] = Counter(v[d]["level"] for v in m.values() for d in mastery.CORE)
            row[label + "_stages"] = sum(v["stage"] is not None for v in m.values())
        out[name] = row
    return out


def reinterpretation_table(rows):
    lines = ["| profile | demonstrated v1 -> v2 | at_risk v1 -> v2 | concepts with a stage v1 -> v2 |",
             "|---|---|---|---|"]
    tot = Counter()
    for name, r in rows.items():
        lines.append(f"| {name} | {r['v1']['demonstrated']} -> {r['v2']['demonstrated']} | "
                     f"{r['v1']['at_risk']} -> {r['v2']['at_risk']} | {r['v1_stages']} -> {r['v2_stages']} |")
        for k in ("demonstrated", "at_risk"):
            tot[k + "1"] += r["v1"][k]
            tot[k + "2"] += r["v2"][k]
        tot["s1"] += r["v1_stages"]
        tot["s2"] += r["v2_stages"]
    lines.append(f"| **total** | {tot['demonstrated1']} -> {tot['demonstrated2']} | {tot['at_risk1']} -> "
                 f"{tot['at_risk2']} | {tot['s1']} -> {tot['s2']} |")
    return "\n".join(lines)


if __name__ == "__main__" and "--policy-compare" in sys.argv:
    print(reinterpretation_table(policy_reinterpretation()))  # prints only; writes nothing
    sys.exit(0)

if __name__ == "__main__":
    out = report(all_profiles())
    (ROOT / "docs" / "learner-simulations.md").write_text(out, encoding="utf-8")
    print(out)
