"""Adaptive decision engine (policy v1, separate from spaced-review policy v1 in learning.py).

decide() takes the attempt just made, the question, the concept's mastery state (mastery.concept_mastery) and a
small context (recent attempts on the concept, unseen inventory per difficulty), and returns a Decision: the next
learning action, target concept and difficulty, whether to teach first, whether a new scenario is required, the
review delay, and a human-readable explanation listing every rule and piece of evidence used.

The 18 base categories (easy/medium/hard x correct/incorrect x guess/unsure/sure) come from
data/adaptive_policy_v1.json; history-aware modifiers then adjust them:
  repeated_failure     >= N consecutive misses on the concept at this tier -> change strategy (teach + step down,
                       or a prerequisite/related concept if already at the easiest tier)
  confident_errors     repeated confident errors or a repeated wrong option -> misconception challenge
  relearn              miss in a dimension previously demonstrated -> brief re-teach at the same tier (forgetting)
  guess_streak         >= N recent guesses -> teach before more questions
  move_on              confident hard success with advanced already demonstrated -> next concept + long review
  inventory            no unseen validated question at the target tier -> flagged for sourcing (generation or
                       adjacent tier); the policy itself never generates content.
Unknown confidence (older records) is treated as "unsure" and noted in the explanation.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import timedelta
import json
from pathlib import Path

POLICY_PATH = Path(__file__).resolve().parent / "data" / "adaptive_policy_v1.json"
CONFIDENCES = ("guess", "unsure", "sure")


def load_policy(path: Path = POLICY_PATH) -> dict:
    policy = json.loads(Path(path).read_text(encoding="utf-8"))
    expected = {f"{d}-{o}-{c}" for d in policy["difficulty_order"] for o in ("correct", "incorrect") for c in CONFIDENCES}
    if set(policy["categories"]) != expected:
        raise ValueError(f"Policy must define exactly the 18 categories; missing {sorted(expected - set(policy['categories']))}")
    for key, rule in policy["categories"].items():
        if key.endswith(("-correct-guess", "-correct-unsure")) and (rule["action"] in {"advance", "move_on"} or rule["difficulty"] == "up"):
            raise ValueError(f"{key}: a correct guess/unsure answer must not advance or move on")
    return policy


@dataclass
class Decision:
    category: str
    action: str
    concept_id: str
    difficulty: str
    teach: bool
    new_scenario: bool
    misconception_check: bool
    review_in_minutes: int
    generation_candidate: bool
    modifiers: list = field(default_factory=list)
    explanation: str = ""
    policy_version: int = 1

    def to_dict(self):
        return asdict(self)


def _shift(policy, tier, direction):
    order = policy["difficulty_order"]
    i = order.index(tier)
    if direction == "up":
        return order[min(i + 1, len(order) - 1)]
    if direction == "down":
        return order[max(i - 1, 0)]
    return tier


def decide(question, correct: bool, confidence, concept_state: dict | None = None, context: dict | None = None,
           policy: dict | None = None) -> Decision:
    policy = policy or load_policy()
    context = context or {}
    state = concept_state or {}
    notes = []
    if confidence not in CONFIDENCES:
        notes.append("unknown_confidence: not recorded (older record); treated as unsure")
        confidence = "unsure"
    tier = policy["tier_of"][question.difficulty]
    category = f"{tier}-{'correct' if correct else 'incorrect'}-{confidence}"
    rule = policy["categories"][category]
    action, teach = rule["action"], bool(rule.get("teach")) or rule["action"] == "teach"
    target = _shift(policy, tier, rule["difficulty"])
    concept_id = question.concept_id
    misconception = action == "challenge_misconception"
    review = rule["review"]
    mods = policy["modifiers"]
    # recent_attempts: earlier attempts on this concept, newest last, EXCLUDING the attempt just made; the current
    # attempt is appended here so thresholds count it exactly once.
    recent = list(context.get("recent_attempts", [])) + [{"correct": correct, "confidence": confidence,
                                                          "difficulty": question.difficulty}]
    try:
        from security_plus_engine import mastery as _m
        dim = _m.dimension_for(question, _m.load_policy())
    except (ValueError, AttributeError):
        dim = {"easy": "foundational", "medium": "application", "hard": "advanced"}[tier]

    misses = 0
    for r in reversed(recent):
        if r.get("correct") or policy["tier_of"].get(r.get("difficulty"), r.get("difficulty")) != tier:
            break
        misses += 1
    if not correct and misses >= mods["repeated_failure_threshold"]:
        teach = True
        if tier == policy["difficulty_order"][0]:
            related = context.get("related_concepts") or []
            if related:
                concept_id = related[0]
                notes.append(f"repeated_failure: {misses} misses in a row at easy; switching to related concept {concept_id} with teaching")
            else:
                notes.append(f"repeated_failure: {misses} misses in a row at easy; teaching with a worked example before retrying")
            action = "change_strategy"
        else:
            target = _shift(policy, tier, "down")
            action = "change_strategy"
            notes.append(f"repeated_failure: {misses} misses in a row at {tier}; teach and step down to {target} instead of repeating similar questions")

    signals = state.get("misconception_signals") or []
    if not correct and confidence != "guess" and signals and not misconception:
        misconception, teach = True, True
        notes.append(f"confident_errors: {len(signals)} repeated-error signal(s) in history; adding a misconception challenge")

    # "Previously" = before this answer when the caller supplies prior_levels (sessions do); else the given state.
    level = (state.get("prior_levels") or {}).get(dim, (state.get(dim) or {}).get("level"))
    if not correct and level in {"demonstrated", "at_risk"} and action not in {"change_strategy"}:
        action = "relearn_misconception" if misconception else "relearn"
        teach, target = True, tier
        notes.append(f"relearn: {dim} was previously {level}; brief re-teach and retry at {tier} rather than stepping far down")

    window = recent[-mods["guess_streak_threshold"]:]
    guesses = sum(1 for r in window if r.get("confidence") == "guess")
    if len(window) == mods["guess_streak_threshold"] and guesses == len(window):
        teach = True
        notes.append(f"guess_streak: last {guesses} answers (including this one) were guesses; teach before further questions")

    # "Already demonstrated" means before this answer: sessions pass prior_levels (levels without the attempt being
    # judged), so the first hard success gets the category's confirm_transfer, not an immediate move_on.
    prior = (state.get("prior_levels") or {}).get("advanced", (state.get("advanced") or {}).get("level"))
    if correct and confidence == "sure" and tier == "hard" and mods["move_on_when_advanced_demonstrated"] \
            and prior == "demonstrated":
        action, review = "move_on", "extended"
        notes.append("move_on: advanced analysis already demonstrated; move to another concept and schedule spaced review")

    # unseen_available describes the original concept; it says nothing about a related concept we switched to.
    available = context.get("unseen_available", {}) if concept_id == question.concept_id else {}
    generation = bool(available) and available.get(target, 0) == 0 and action != "move_on"
    if generation:
        notes.append(f"inventory: no unseen validated {target} question for {concept_id}; sourcing must use an adjacent tier, a cached item or (if enabled) generation")

    minutes = policy["review_minutes"][review]
    explanation = (f"{category}: {rule['why']}" + (" Adjustments: " + "; ".join(notes) + "." if notes else "")
                   + f" Next: {action} on {concept_id} at {target}"
                   + (" after teaching" if teach else "") + f"; review in {timedelta(minutes=minutes)}.")
    return Decision(category, action, concept_id, target, teach, rule["new_scenario"], misconception, minutes,
                    generation, [n.split(":")[0] for n in notes], explanation, policy["policy_version"])
