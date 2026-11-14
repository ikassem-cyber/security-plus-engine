"""Mastery policy v2 (roadmap M5) — a versioned, NON-DESTRUCTIVE proposal that runs alongside v1.

Status: PREVIEW / INACTIVE. Adaptive sessions, review scheduling and readiness still use mastery v1 (mastery.py).
v2 never writes history and never reinterprets v1 results; it replays the same raw attempt records under a different,
documented rule set so the two can be compared before anyone decides to switch (decision D-1).

Differences from v1:
  * depth comes from MEASURED demand (assessment_demand.classify), not difficulty/type labels;
  * first exposure matters: evidence is "fresh" only when the item had never been seen before (study history OR a
    mock exam that revealed it) — the strongest signal of transfer rather than memorisation;
  * explicit concept states (roadmap M5):
      stale        met the supported bar earlier, but no sure-correct answer for 45 days (review it)
      not_started  no eligible attempt (validated bank item, not provisional, valid aware timestamp <= now)
      learning     attempts exist, but "supported" is not met
      supported    >= 2 distinct items answered correct + "sure", spread >= 1 day, at least one of them a FRESH
                   first exposure, and no miss after the latest sure-correct answer
      retained     supported AND a sure-correct FRESH answer AND a sure-correct answer >= 7 days after an earlier
                   sure-correct answer on the concept (delayed review), with no miss after the latest strong answer
    A correct guess or "unsure" answer is never strong evidence. A miss after the latest strong answer drops the
    concept to learning and sets at_risk.
  * depth: the highest measured-demand level among FRESH sure-correct answers (recall < understanding <
    application < advanced) — what the learner has shown on unseen items, not how often they repeated one.
  * calibration per concept: share of "sure" answers that were wrong (first exposures only), never a probability.
"""
from __future__ import annotations

from collections import defaultdict
import functools
from datetime import timedelta

from security_plus_engine import assessment_demand, evidence
from security_plus_engine.learning import canonical_attempts, utc_time

POLICY_VERSION = 2
STATUS = "preview_inactive"
DEPTHS = ("recall", "understanding", "application", "advanced")
SUPPORT_SPREAD = timedelta(days=1)
DELAY = timedelta(days=7)
STALE_AFTER = timedelta(days=45)        # no sure-correct answer for this long: evidence is stale (at risk)
MIN_FIRST_EXPOSURE_ACCURACY = 0.7       # first exposures on the concept must be mostly right (R2 review)
MIN_CONCEPT_ACCURACY = 0.6             # all eligible answers on the concept, repeats included (R5: lucky firsts then
                                        # mostly-wrong sure repeats reached "retained")
OBJECTIVE_WILSON_FLOOR = 0.5            # ...and the objective's pooled first exposures must be credibly > 50% (R4 review:
                                        # 2/2 lucky answers passed a concept-only gate)


def wilson_lower(correct, n, z=1.96):
    """95% Wilson lower bound for a proportion (0 when n == 0)."""
    if n == 0:
        return 0.0
    p = correct / n
    centre = p + z * z / (2 * n)
    margin = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return (centre - margin) / (1 + z * z / n)
VALIDATED = {"independent_agent_reviewed", "human_verified"}


def _eligible(questions, history, now, compatibility=None, exposures=None, revisions=None):
    """CDX1-07/CDX2-02: eligibility is the shared evidence.attempt_verdict (use "evidence", the engine's rule):
    provisional, unreviewed, retired and superseded-version attempts and FA-03 revealed repeats (a sure-correct
    answer within retention_gap_days of a previous showing of the same item, mocks and ledger included) are never v2
    evidence, because a preview shown to the learner must not count evidence the engine rejects. Misses always
    count; v2 still marks repeats not "fresh" itself. v2 stays preview_inactive."""
    by_id = {q.question_id: q for q in questions}
    rows = []
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    ctx = evidence.consumer_context(questions, [a for a in history if isinstance(a, dict)], extra=exposures, now=now,
                                    revisions=revisions)  # 12a K4
    usable = ctx.accepted_study  # round 14 (B3): accepted, de-duplicated records (v2 stays inactive)
    seen = ctx.exposures
    unit_index = ctx.unit_index  # MV-01
    for index, cid, a in canonical_attempts(usable, {q.concept_id for q in questions}, compatibility):
        q = by_id.get(a["question_id"])
        t = utc_time(a.get("timestamp"))
        v = ctx.judge(q, a, use="evidence", exposures=seen, now=now, compatibility=compatibility,
                      units=unit_index) if q is not None and t is not None else None
        if v is None or t > now or q.purpose != "assessment" or not v.eligible:
            continue
        # cycle 7: the bank's concept and the re-derived correctness (never the stored ones)
        rows.append((t, index, v.concept_id, q, {**a, "correct": v.correct is True}))
    return sorted(rows, key=lambda r: (r[0], r[1]))


def mock_exposures(mock_history, now):
    """{question_id: earliest time a mock revealed it}. Mock keys are shown after submission."""
    seen = {}
    for r in mock_history or ():
        t = utc_time(r.get("submitted_at")) if isinstance(r, dict) else None
        if t is None or t > now or not isinstance(r.get("items"), list):
            continue
        for it in r["items"]:
            if isinstance(it, dict) and it.get("kind") == "mcq" and isinstance(it.get("id"), str):
                seen[it["id"]] = min(seen.get(it["id"], t), t)
    return seen


@functools.lru_cache(maxsize=None)
def _demand(question_id, prompt, difficulty):
    return assessment_demand.classify({"prompt": prompt, "difficulty": difficulty})[0]


def concept_states(questions, history, now, mock_history=(), compatibility=None, exposures=None, revisions=None):
    """{concept_id: {...}} for every concept with at least one eligible attempt (others are not_started)."""
    exposed = mock_exposures(mock_history, now)
    # Any earlier sighting counts as exposure, including provisional or otherwise ineligible attempts (R2 review).
    for a in history:
        t = utc_time(a.get("timestamp")) if isinstance(a, dict) else None
        if t is not None and t <= now and isinstance(a.get("question_id"), str):
            exposed[a["question_id"]] = min(exposed.get(a["question_id"], t), t)
    seen = {}
    per = defaultdict(list)
    ctx = evidence.consumer_context(questions, mock=mock_history or (), extra=exposures, now=now)  # round 12a K4
    shown = ctx.exposures
    for ident, times in (exposures or {}).items():  # ledger showings (unfinished mocks) also end freshness
        times = [t for t in ([times] if hasattr(times, "tzinfo") else times or ()) if t is not None and t <= now]
        if times:
            exposed[ident] = min([exposed.get(ident, min(times))] + times)
    units = ctx.units
    for t, _, cid, q, a in _eligible(questions, history, now, compatibility, shown, revisions):
        prior = seen.get(q.question_id) or (exposed[q.question_id] if exposed.get(q.question_id, t) < t else None)
        ok = a.get("correct") is True
        sure = a.get("confidence") == "sure"
        per[cid].append({"time": t, "question_id": q.question_id, "correct": ok, "sure": sure, "fresh": prior is None,
                         "demand": _demand(q.question_id, q.prompt, q.difficulty)})
        seen.setdefault(q.question_id, t)
    by_objective = defaultdict(lambda: [0, 0])  # first exposures (correct, total) pooled per objective
    for cid, rows in per.items():
        for r in rows:
            if r["fresh"]:
                by_objective[cid.split("-")[0]][0] += r["correct"]
                by_objective[cid.split("-")[0]][1] += 1
    out = {}
    for cid, rows in per.items():
        strong = [r for r in rows if r["correct"] and r["sure"]]
        misses = [r["time"] for r in rows if not r["correct"]]
        latest_strong = max((r["time"] for r in strong), default=None)
        at_risk = bool(strong) and bool(misses) and max(misses) > latest_strong
        distinct = {units.get(r["question_id"], r["question_id"]) for r in strong}  # CYC7-06: independence units
        spread = (max(r["time"] for r in strong) - min(r["time"] for r in strong)) if strong else timedelta(0)
        fresh_strong = [r for r in strong if r["fresh"]]
        delayed = spread >= DELAY  # a sure-correct answer >= 7 days after an earlier one (O(n), R2 review)
        firsts = [r for r in rows if r["fresh"]]
        sure_first = [r for r in firsts if r["sure"]]
        # Accuracy over ALL first exposures (unsure/guess misses included), so confidence cannot be gamed (R3 review).
        first_accuracy = sum(r["correct"] for r in firsts) / len(firsts) if firsts else None
        pooled_ok = wilson_lower(*by_objective[cid.split("-")[0]]) >= OBJECTIVE_WILSON_FLOOR
        overall = sum(r["correct"] for r in rows) / len(rows)
        accurate = (first_accuracy is None or first_accuracy >= MIN_FIRST_EXPOSURE_ACCURACY) and pooled_ok \
            and overall >= MIN_CONCEPT_ACCURACY
        stale = latest_strong is not None and now - latest_strong > STALE_AFTER
        missed_after = at_risk
        at_risk = at_risk or stale
        established = len(distinct) >= 2 and spread >= SUPPORT_SPREAD and bool(fresh_strong) and accurate
        supported = established and not at_risk
        # A concept that met the bar but has no recent sure-correct answer is "stale" (needs review), not "learning".
        state = ("retained" if supported and delayed else "supported" if supported
                 else "stale" if established and stale and not missed_after else "learning")
        depth = max((DEPTHS.index(r["demand"]) for r in fresh_strong), default=None)
        reasons = []
        if not supported:
            if len(distinct) < 2:
                reasons.append(f"{len(distinct)} of 2 distinct sure-correct items")
            if strong and spread < SUPPORT_SPREAD:
                reasons.append("sure-correct answers not yet spread over a day")
            if strong and not fresh_strong:
                reasons.append("no sure-correct answer on a first exposure (repeats can be memorised)")
            if missed_after:
                reasons.append("a miss after the latest sure-correct answer")
            if stale:
                reasons.append("no sure-correct answer in the last 45 days")
            if not accurate:
                c, n = by_objective[cid.split("-")[0]]
                reasons.append(f"first answers not reliably right yet: concept {first_accuracy:.0%} (needs "
                               f"{MIN_FIRST_EXPOSURE_ACCURACY:.0%}), objective {c}/{n} first answers correct (needs a "
                               f"95% lower bound above 50%), all answers {overall:.0%} (needs "
                               f"{MIN_CONCEPT_ACCURACY:.0%})" if first_accuracy is not None else
                               "no first-exposure evidence yet")
        elif not delayed:
            reasons.append("no sure-correct answer 7+ days after an earlier one yet")
        out[cid] = {
            "policy_version": POLICY_VERSION, "status": STATUS, "state": state, "at_risk": at_risk,
            "attempts": len(rows), "first_exposures": len(firsts),
            "fresh_sure_correct": len(fresh_strong),
            "depth": None if depth is None else DEPTHS[depth],
            "sure_wrong_rate_first_exposure": round(sum(not r["correct"] for r in sure_first) / len(sure_first), 3)
            if sure_first else None,
            "lucky_correct": sum(r["correct"] and not r["sure"] for r in rows),
            "explanation": "; ".join(reasons) or ("retained: fresh and delayed sure-correct evidence"
                                                  if state == "retained" else "supported"),
        }
    return out


def compare_with_v1(questions, history, now, pbq_history=(), mock_history=(), ledger=()):
    """Side-by-side counts for decision D-1 (read-only): v1 stage vs v2 state per concept. Both sides get the same
    mock and exposure-ledger showings (CDX4 sweep: v1 used to get none here)."""
    from security_plus_engine import mastery
    shown = evidence.consumer_context((), mock=mock_history or (), ledger=ledger or (), now=now).exposures  # 12a K4
    v1 = mastery.concept_mastery(questions, history, pbq_history, now, exposures=shown)
    v2 = concept_states(questions, history, now, mock_history,
                        exposures=evidence.consumer_context((), ledger=ledger or (), now=now).exposures)
    rows = {}
    for cid in sorted(set(v1) | set(v2)):
        rows[cid] = {"v1_stage": (v1.get(cid) or {}).get("stage"), "v2_state": (v2.get(cid) or {}).get("state",
                                                                                                         "not_started"),
                     "v2_depth": (v2.get(cid) or {}).get("depth")}
    disagreements = {c: r for c, r in rows.items() if (r["v1_stage"] is not None) != (r["v2_state"] in
                                                                                     {"supported", "retained"})}
    return {"concepts": rows, "disagreements": disagreements}
