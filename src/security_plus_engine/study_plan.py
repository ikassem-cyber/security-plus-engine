"""Today's recommended study session (roadmap M6) — pure and read-only (never writes history).

A plan mixes, in this order:
  1. overdue spaced reviews (most overdue first; review policy v1)
  2. remediation: concepts at risk or with recent misses, each linked to its lesson section
  3. new material: concepts never attempted, in the domains furthest below their exam weight
  4. one PBQ never attempted (or the weakest first attempt), for practical skill
  5. the lesson module to read next (the objective with the least validated practice)
Each part says why it was chosen. Counts are bounded so a day's plan stays manageable (default ~30-40 minutes).
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from security_plus_engine import evidence, learning, mastery
from security_plus_engine.history import clean_history

VALIDATED = {"independent_agent_reviewed", "human_verified"}


def _section(concept_id):
    try:
        from security_plus_engine import adaptive_session
        lesson = adaptive_session.lesson_for(concept_id, adaptive_session.blueprint_concepts())
        return lesson.get("section_title") if lesson.get("available") else None
    except Exception:  # a missing or invalid module never breaks the plan
        return None


def build_plan(questions, history, pbq_history=(), pbqs=(), now=None, reviews=8, remediation=4, new=6,
               weights=None, exposures=None):
    """`exposures`: {item_id: [times]} shown outside study history (mocks, the exposure ledger), passed to mastery
    exactly as the adaptive engine does (CX-2); the web Today page passes web_service.exposure_map()."""
    now = now or datetime.now(timezone.utc)
    pool = [q for q in questions if q.purpose == "assessment" and (q.content_review or {}).get("status") in VALIDATED]
    by_id = {q.question_id: q for q in pool}
    history = clean_history(history)  # FV-02: non-scalar field values are treated as missing
    # CDX2-03: mastery, the review queue and "attempted" get EVERY well-formed past attempt (provisional included:
    # it is exposure, and evidence.attempt_verdict / learning_state decide eligibility themselves). Counts labelled
    # as validated evidence use the shared verdict (status) instead of a private provisional filter.
    shown = [a for a in history if isinstance(a, dict)]  # round 14 (B1): every record goes to the ingest step; a pre-filter would change its identity groups
    # round 14 (B3): the plan's own counts read only the records the shared ingest step ACCEPTS (mastery and the
    # review queue get `shown` and accept it themselves, so a rejected record stays a bare showing there)
    ctx = evidence.consumer_context(questions, shown, [r for r in pbq_history if isinstance(r, dict)], now=now,
                                    pbqs=list(pbqs) or None)
    clean = [a for a in ctx.accepted_study if a["question_id"] in by_id
             and ctx.judge(by_id[a["question_id"]], a, use="status", now=now).eligible]
    plan = {"generated_at": now.isoformat(), "parts": []}

    due = learning.due_review_queue(pool, shown, now)
    plan["parts"].append({"kind": "review", "count": min(reviews, len(due)), "due_total": len(due),
                          "items": [{"question_id": q, "concept_id": by_id[q].concept_id,
                                     "due_since": d.isoformat(timespec="minutes")} for q, d, _ in due[:reviews]],
                          "why": f"{len(due)} item(s) are due under review policy v1; most overdue first"
                          if due else "no reviews are due"})

    state = mastery.concept_mastery(pool, shown, pbq_history, now, exposures=exposures)
    recent = [a for a in clean if (learning.utc_time(a.get("timestamp")) or now + timedelta(1)) <= now
              and now - learning.utc_time(a["timestamp"]) <= timedelta(days=14) and a["question_id"] in by_id]
    misses = Counter(by_id[a["question_id"]].concept_id for a in recent if a.get("correct") is not True)  # CDX1
    at_risk = {c for c, s in state.items() if any(s.get(d, {}).get("level") == "at_risk" for d in mastery.CORE)}
    weak = sorted(set(misses) | at_risk, key=lambda c: (c not in at_risk, -misses[c], c))[:remediation]
    plan["parts"].append({"kind": "remediation", "count": len(weak),
                          "items": [{"concept_id": c, "at_risk": c in at_risk, "recent_misses": misses[c],
                                     "lesson_section": _section(c)} for c in weak],
                          "why": "at-risk concepts first, then the most recent misses (last 14 days); read the lesson "
                                 "section before retrying" if weak else "no weak concepts detected yet"})

    if weights is None:
        from security_plus_engine import adaptive_session
        weights = adaptive_session.domain_weights()
    attempted = {by_id[a["question_id"]].concept_id for a in clean if a["question_id"] in by_id}
    per_domain = Counter(by_id[a["question_id"]].domain for a in clean if a["question_id"] in by_id)
    total = sum(per_domain.values())
    deficit = {d: w / sum(weights.values()) - (per_domain[d] / total if total else 0) for d, w in weights.items()}
    fresh = sorted({q.concept_id: q for q in pool if q.concept_id not in attempted and not learning.is_retired(q)}.values(),
                   key=lambda q: (-deficit.get(q.domain, 0), q.objective_id, q.concept_id))
    chosen, used = [], Counter()
    for q in fresh:  # spread new concepts over domains instead of filling the plan from one domain
        if used[q.domain] < max(1, new // 3) and len(chosen) < new:
            chosen.append(q)
            used[q.domain] += 1
    plan["parts"].append({"kind": "new", "count": len(chosen),
                          "items": [{"concept_id": q.concept_id, "objective_id": q.objective_id, "domain": q.domain}
                                    for q in chosen],
                          "why": "never-attempted concepts in the domains furthest below their exam weight "
                                 f"({', '.join(f'{d} {w}%' for d, w in sorted(weights.items()))})"})

    first = {}
    # round 14 (B2/B3): accepted PBQ records only, in the context's canonical order (time, then payload)
    for r in ctx.accepted_pbq:
        if r.get("record_type") == "pbq_attempt" and learning.utc_time(r["timestamp"]) <= now \
                and r["pbq_id"] not in first:
            first[r["pbq_id"]] = r.get("fraction")
    untried = [p for p in pbqs if p["pbq_id"] not in first]
    pick = untried[0] if untried else (min(pbqs, key=lambda p: first.get(p["pbq_id"]) or 0) if pbqs else None)
    plan["parts"].append({"kind": "pbq", "count": 1 if pick else 0,
                          "items": [{"pbq_id": pick["pbq_id"], "title": pick["title"]}] if pick else [],
                          "why": ("a PBQ you have not attempted yet" if untried else "your weakest first PBQ attempt")
                          if pick else "no PBQs available"})

    per_obj = Counter(by_id[a["question_id"]].objective_id for a in clean if a["question_id"] in by_id)
    objectives = sorted({q.objective_id for q in pool}, key=lambda o: (per_obj[o], [int(x) for x in o.split(".")]))
    plan["parts"].append({"kind": "lesson", "count": 1 if objectives else 0,
                          "items": [{"objective_id": objectives[0], "validated_attempts": per_obj[objectives[0]]}]
                          if objectives else [],
                          "why": "the objective with the least validated practice so far"})
    minutes = 1.5 * (plan["parts"][0]["count"] + plan["parts"][1]["count"] * 2 + plan["parts"][2]["count"]) \
        + (8 if pick else 0) + 10
    plan["estimated_minutes"] = round(minutes)
    plan["note"] = ("A suggestion, not a requirement. It uses saved, validated practice only; knowledge checks and "
                    "provisional items never count. Completing the bank does not mean exam readiness.")
    return plan
