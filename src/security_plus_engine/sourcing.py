"""Adaptive question sourcing: choose where the next question comes from (pure; never writes anything).

Order of preference for a decision (concept, tier, new_scenario):
 1. bank      unseen, validated (independent review or better) bank question at the target tier; ranked by
              dissimilarity to the learner's recent scenarios on the concept (memorization risk)
 2. bank      validated question not seen within `cooldown_hours`, least recently seen first
 3. cache     validated cached generated question (provisional practice only; never counts toward readiness)
 4. generate  only if generation is enabled in settings and the inventory is insufficient — a request, not content
 5. fallback  nearest other tier for the same concept, then a related concept at the target tier
 6. none      nothing suitable; caller should teach or move on
A "new scenario" excludes candidates whose stem is too similar (word-set Jaccard >= `similarity_limit`) to the
question just answered. Unreviewed (agent_draft) items are allowed only as provisional practice and are marked so.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
import re

from security_plus_engine.learning import is_retired, utc_time

VALIDATED = {"independent_agent_reviewed", "human_verified"}
# Generated questions become practice-eligible only after a substantive review; they stay provisional.
CACHE_ELIGIBLE = VALIDATED | {"generated_reviewed"}
STOP = set("which what when where while with that this from into their there these those would should could about "
           "following best most first next describes scenario company team".split())


@dataclass
class SourcingSettings:
    cooldown_hours: float = 24.0
    similarity_limit: float = 0.5
    recent_window: int = 5
    generation_enabled: bool = False
    allow_unreviewed_practice: bool = True


@dataclass
class SourceChoice:
    source: str
    question_id: str | None
    concept_id: str
    difficulty: str
    provisional: bool
    reason: str
    considered: int = 0
    generation_request: dict | None = None
    unseen: bool = False  # True only when the item has never been attempted by this learner

    def to_dict(self):
        return asdict(self)


def _words(text):
    # Keep short tokens (acronyms such as MFA, CRL) but drop question boilerplate.
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOP}


def similarity(a, b):
    """Word-set Jaccard of two stems; None when either stem is too short to judge."""
    wa, wb = _words(a), _words(b)
    if len(wa) < 3 or len(wb) < 3:
        return None
    return len(wa & wb) / len(wa | wb)


def _parse(stamp):
    if isinstance(stamp, str) and stamp.endswith("Z"):
        stamp = stamp[:-1] + "+00:00"
    return utc_time(stamp)


def _tier(q):
    return {"foundational": "easy"}.get(q.difficulty, q.difficulty)


def _status(q):
    return (getattr(q, "content_review", None) or {}).get("status", "agent_draft")


def choose(decision, questions, history, now=None, settings=None, cache=(), related=(), just_answered=None,
           exposures=None) -> SourceChoice:
    """decision needs .concept_id, .difficulty, .new_scenario (an adaptive_policy.Decision works). `exposures`
    (CX-4/CX-7): {item_id: [times]} shown outside study history (mock exams, exposure ledger); those items are seen."""
    settings = settings or SourcingSettings()
    now = now or datetime.now(timezone.utc)
    if getattr(decision, "action", None) == "move_on":
        return SourceChoice("next_concept", None, decision.concept_id, decision.difficulty, False,
                            "mastery demonstrated for this concept; the caller should pick another concept", 0)
    by_id = {q.question_id: q for q in questions}
    by_id.update({c.question_id: c for c in cache})
    last_seen, seen_untimed = {}, set()
    for record in history:
        qid, stamp = record.get("question_id"), _parse(record.get("timestamp"))
        if not isinstance(qid, str):
            continue
        if stamp is not None and stamp <= now:
            last_seen[qid] = max(last_seen.get(qid, stamp), stamp)
        else:
            seen_untimed.add(qid)  # seen, but when is unknown: never "unseen", never treated as cooled down
    for qid, times in (exposures or {}).items():
        for stamp in times or ():
            if isinstance(qid, str) and stamp is not None and stamp <= now:
                last_seen[qid] = max(last_seen.get(qid, stamp), stamp)
    recent = [by_id[r["question_id"]] for r in history
              if r.get("question_id") in by_id and by_id[r["question_id"]].concept_id == decision.concept_id
              and _parse(r.get("timestamp")) is not None and _parse(r.get("timestamp")) <= now][-settings.recent_window:]
    anchor = by_id.get(just_answered) if just_answered in by_id else (recent[-1] if recent else None)

    def pool(concept, tier):
        return [q for q in questions if q.purpose == "assessment" and not is_retired(q) and q.concept_id == concept
                and _tier(q) == tier
                and not (decision.new_scenario and q.question_id == getattr(anchor, "question_id", None))]

    def sim(a, b):
        value = similarity(getattr(a, "prompt", ""), getattr(b, "prompt", ""))
        return 1.0 if value is None else value  # unknown similarity is treated as risky, never as fresh

    def fresh(q):
        return not decision.new_scenario or anchor is None or sim(q, anchor) < settings.similarity_limit

    def novelty(q):
        return max((sim(q, r) for r in recent), default=0.0)

    def rank(candidates, label, concept, tier, note="", strict=True, drafts_ok=False):
        validated = [q for q in candidates if _status(q) in VALIDATED and (fresh(q) or not strict)]
        unseen = sorted((q for q in validated if q.question_id not in last_seen and q.question_id not in seen_untimed),
                        key=lambda q: (novelty(q), q.question_id))
        if unseen:
            q = unseen[0]
            return SourceChoice(label, q.question_id, concept, tier, False,
                                f"unseen validated {tier} question{note}; least similar to recent scenarios "
                                f"(max similarity {novelty(q):.2f})", len(candidates), unseen=True)
        cooled = [q for q in validated if q.question_id in last_seen and q.question_id not in seen_untimed
                  and last_seen[q.question_id] <= now - timedelta(hours=settings.cooldown_hours)]
        if cooled:
            q = min(cooled, key=lambda q: (last_seen[q.question_id], novelty(q)))
            return SourceChoice(label, q.question_id, concept, tier, False,
                                f"all validated {tier} questions{note} seen; least recently seen one outside the "
                                f"{settings.cooldown_hours:g} h cooldown", len(candidates))
        if drafts_ok and settings.allow_unreviewed_practice:
            drafts = sorted((q for q in candidates if _status(q) not in VALIDATED and q.question_id not in last_seen
                             and q.question_id not in seen_untimed),
                            key=lambda q: q.question_id)
            if drafts:
                return SourceChoice(label, drafts[0].question_id, concept, tier, True,
                                    f"only an unreviewed {tier} question{note} is available; provisional practice, "
                                    "excluded from readiness", len(candidates))
        return None

    concept, tier = decision.concept_id, decision.difficulty
    choice = rank(pool(concept, tier), "bank", concept, tier)
    if choice:
        return choice
    relaxed = rank(pool(concept, tier), "bank", concept, tier, " (no sufficiently different scenario left; least "
                   "similar validated item chosen)", strict=False)
    if relaxed:
        return relaxed
    cached = [c for c in cache if c.concept_id == concept and _tier(c) == tier and _status(c) in CACHE_ELIGIBLE
              and c.question_id not in last_seen and c.question_id not in seen_untimed and fresh(c)]
    if cached:
        c = sorted(cached, key=lambda c: c.question_id)[0]
        return SourceChoice("cache", c.question_id, concept, tier, True,
                            "no suitable bank question; reusing a reviewed generated question (provisional practice, not validated assessment)", len(cached))
    if settings.generation_enabled:
        return SourceChoice("generate", None, concept, tier, True,
                            "bank and cache exhausted or too similar for a new scenario; requesting a generated question",
                            0, {"concept_id": concept, "objective_id": concept.split("-")[0], "difficulty": tier,
                                "avoid_similar_to": (getattr(anchor, "prompt", "") or "")[:300] or None,
                                "misconception_check": getattr(decision, "misconception_check", False)})
    order = ["easy", "medium", "hard"]
    for other in sorted((t for t in order if t != tier), key=lambda t: abs(order.index(t) - order.index(tier))):
        choice = rank(pool(concept, other), "fallback", concept, other, f" (nearest tier; none left at {tier})")
        if choice:
            return choice
    for rel in related:
        choice = rank(pool(rel, tier), "fallback", rel, tier, f" for related concept {rel}")
        if choice:
            return choice
    choice = rank(pool(concept, tier), "bank", concept, tier, " (unreviewed)", strict=False, drafts_ok=True)
    if choice:
        return choice
    return SourceChoice("none", None, concept, tier, False,
                        "no suitable question in the bank, cache or related concepts and generation is disabled; "
                        "teach or move on", 0)


def unseen_inventory(concept_id, questions, history):
    """Unseen validated assessment questions per tier for a concept (feeds the policy's inventory modifier)."""
    seen = {r.get("question_id") for r in history}
    counts = {"easy": 0, "medium": 0, "hard": 0}
    for q in questions:
        if q.purpose == "assessment" and not is_retired(q) and q.concept_id == concept_id and _status(q) in VALIDATED \
                and q.question_id not in seen and _tier(q) in counts:
            counts[_tier(q)] += 1
    return counts
