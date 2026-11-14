"""Personalised daily study planner (QUEUED #2 item 2; docs/planner.md). ADVISORY and READ-ONLY.

Inputs: the published SY0-701 domain weights (data/exam_profile_sy0_701.json), the learner's saved history (study,
PBQ, mock, exposure ledger, open test-session showings) read through the existing readers, the learner's available
study minutes per day and the exam date (default 2027-01-11, configurable).

Every judgement about the learner comes from the existing engine, never from a parallel calculation:
  * evidence eligibility     evidence.build_context (THE EvidenceContext constructor; the same inputs load_context
                             reads) and context.verdict -> provisional, unreviewed, retired, superseded, knowledge-check
                             and revealed-repeat answers are never evidence;
  * mastery (policy v7)      mastery.concept_mastery with the same exposure inputs web_service.concept_mastery uses
                             (stored mocks + exposure ledger + open session showings) -> "at risk" concepts;
  * objective progress       progress.build_report(context=...) -> supported concepts per objective;
  * spaced review            learning.due_review_queue (review policy v1) -> overdue items, most overdue first;
  * readiness                readiness.readiness -> verdict and qualifying fresh mocks (never an exam-readiness claim).

Output: today's ordered blocks (overdue reviews, weak-concept remediation, new material in official objective order,
periodic mixed / mock practice as the exam nears) with time estimates, plus a day-by-day calendar to the exam date with
coverage pacing and honest warnings when the time is insufficient.

The planner never records attempts, never changes mastery and never writes any file (tests check byte-for-byte).
No Streamlit import: web_app's "Study Planner" page only calls plan_for_web and draws the result.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from security_plus_engine import readiness_tracker

PLANNER_VERSION = 1
DEFAULT_EXAM_DATE = date(2027, 1, 11)
DEFAULT_MINUTES = 60
MIN_MINUTES, MAX_MINUTES = 10, 720

# Time estimates (minutes). Engine ASSUMPTIONS for planning only (Claude Code, 2026-11-09), not measured data.
MIN_PER_REVIEW = 1.5          # one spaced-review question incl. reading the feedback
MIN_PER_REMEDIATION = 10      # re-read the concept's lesson section (~5) + about 3 targeted questions
MIN_PER_NEW_CONCEPT = 6       # read one lesson concept (~3) + its knowledge check / 1-2 practice questions
MIN_MIXED_BLOCK = 15          # about 10 domain-weighted mixed questions
MIN_MOCK = 105                # the 90-minute timed mock + about 15 minutes reviewing the results
DEFAULT_PBQ_MINUTES = 10
REVIEW_SHARE_CAP = 0.5        # reviews take at most half of today's time while other work is pending
REMEDIATION_SHARE_CAP = 0.3   # remediation takes at most 30% of today's time
FUTURE_REVIEW_SHARE = 0.25    # calendar projection: time kept free on later days for reviews / weak spots
WEAK_WINDOW_DAYS = readiness_tracker.WEAK_WINDOW_DAYS  # 30: a currently-missed item in the last 30 days = weak
MAX_REMEDIATION_LISTED = 10

# Phases by days before the exam (planning heuristics, documented in docs/planner.md).
CONSOLIDATION_DAYS = 42       # 6 weeks out: a daily mixed block starts
FINAL_DAYS = 14               # 2 weeks out: new material should be finished; mixed + mocks
MOCK_DAYS_BEFORE = (28, 21, 14, 7, 3)  # readiness needs 3 qualifying fresh mocks within 30 days, last within 14
RECENT_MOCK_DAYS = 2          # no second mock within 2 days of a submitted one
MAX_CALENDAR_DAYS = 366

ADVISORY_NOTE = ("Advisory only: this plan is a suggestion built from your saved practice. It records nothing, "
                 "changes no mastery and edits no file. Only reviewed, non-provisional, non-retired items and answers "
                 "that are not revealed repeats count as evidence. Following it does not mean exam readiness.")

ASSUMPTIONS = [
    f"Time estimates are planning assumptions, not measurements: {MIN_PER_REVIEW} min per review question, "
    f"{MIN_PER_REMEDIATION} min per weak concept (lesson section + targeted practice), {MIN_PER_NEW_CONCEPT} min per "
    f"new concept, {MIN_MIXED_BLOCK} min per mixed block, {MIN_MOCK} min per full mock (90 timed + review).",
    f"The calendar keeps {int(FUTURE_REVIEW_SHARE * 100)}% of each later day free for spaced reviews and weak spots "
    "that cannot be predicted today.",
    f"New material should be finished {FINAL_DAYS + 1} days before the exam; the last {FINAL_DAYS} days are for "
    "review, mixed practice and mock exams.",
    "Mock days (" + ", ".join(f"{d}" for d in MOCK_DAYS_BEFORE) + " days before the exam) follow the readiness "
    "report's mock gates (3 qualifying fresh mocks within 30 days, the last within 14 days).",
    "Dates are calendar days in UTC.",
]

MODES = {
    "review": {"web": "Spaced Review", "cli": "--review"},
    "mixed": {"web": "Mixed Practice", "cli": "--adaptive-session"},
    "mock": {"web": "Mock Exam", "cli": "--mock"},
}


class PlanInputError(ValueError):
    """Invalid planner input (minutes or exam date)."""


# --------------------------------------------------------------------------- input validation

def parse_exam_date(value) -> date:
    """A date, or an ISO YYYY-MM-DD string; anything else raises PlanInputError."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value is None:
        return DEFAULT_EXAM_DATE
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        raise PlanInputError(f"Exam date {value!r} is not a valid YYYY-MM-DD date.") from None


def check_minutes(value) -> int:
    if value is None:
        return DEFAULT_MINUTES
    if isinstance(value, bool) or not isinstance(value, int):
        try:
            value = int(str(value).strip())
        except ValueError:
            raise PlanInputError(f"Study minutes {value!r} must be a whole number.") from None
    if not MIN_MINUTES <= value <= MAX_MINUTES:
        raise PlanInputError(f"Study minutes per day must be between {MIN_MINUTES} and {MAX_MINUTES} (got {value}).")
    return value


# --------------------------------------------------------------------------- curriculum helpers (read-only)

def _objective_key(oid):
    return tuple(int(x) for x in str(oid).split("."))


@lru_cache(maxsize=1)
def _lesson_sections():
    """{concept_id: (objective_id, section_title)} from the lesson modules (loaded once; a broken module is skipped,
    so a lesson problem never breaks the plan)."""
    from security_plus_engine import curriculum
    out = {}
    try:
        modules = curriculum.load_index()["modules"]
    except (OSError, ValueError, KeyError):
        return {}
    for entry in modules:
        try:
            module = curriculum.load_module(entry["objective_id"])
        except Exception:  # noqa: BLE001 - an invalid module is reported elsewhere (validation), never here
            continue
        for section in module.get("sections", []):
            for cid in section.get("concept_ids", []):
                out.setdefault(cid, (module.get("objective_id"), section.get("title")))
        for concept in module.get("concepts", []):
            out.setdefault(concept.get("concept_id"), (module.get("objective_id"), None))
    return out


def _lesson_objectives():
    return {oid for oid, _ in _lesson_sections().values() if oid}


def _phase(days_before):
    if days_before < 0:
        return "past"
    if days_before == 0:
        return "exam_day"
    if days_before <= FINAL_DAYS:
        return "final"
    if days_before <= CONSOLIDATION_DAYS:
        return "consolidation"
    return "build"


PHASE_TEXT = {"build": "Build (learn new material, review what is due)",
              "consolidation": "Consolidation (new material + daily mixed practice, weekly mocks)",
              "final": "Final review (mixed practice, mock exams, weak spots; little or no new material)",
              "exam_day": "Exam day (light review only)", "past": "Exam date has passed"}


# --------------------------------------------------------------------------- learner state from the engine

def _learner_state(questions, history, pbq_history, mock_history, ledger, context, mastery_exposures, now,
                   blueprint, weights, session_showings=None):
    """Everything the plan needs about the learner, from the existing engine functions (no parallel rule)."""
    from security_plus_engine import evidence, learning, mastery, progress, readiness
    from security_plus_engine.history import clean_history

    evidence.require_context(context, "planner")
    by_id = {q.question_id: q for q in questions}
    schedulable = learning.schedulable_questions([q for q in questions if q.purpose == "assessment"])
    practice_counts = Counter(q.concept_id for q in schedulable)

    state = mastery.concept_mastery(questions, history, pbq_history, now, exposures=mastery_exposures)
    stages = Counter((s.get("stage") or "none yet") for s in state.values())

    shown = [a for a in history if isinstance(a, dict)]  # round 14 (B1): every record goes to the ingest step; a pre-filter would change its identity groups
    due = learning.due_review_queue(schedulable, shown, now)

    lesson_ids = _lesson_objectives()
    report = progress.build_report(questions, history, blueprint, now=now, lesson_ids=lesson_ids, context=context)
    supported = {o["objective_id"]: o["supported_concepts"] for o in report["objectives"]}

    # B-21: the open test-session showings of the SAME data dir as every other input (None = readiness's default,
    # the learner data dir, which is what the web path reads)
    ready = readiness.readiness(questions, history, pbq_history, mock_history, weights, now,
                                exposure_ledger=list(ledger), session_showings=session_showings)
    last_mock = None
    for r in mock_history:
        if isinstance(r, dict) and r.get("record_type", "mock_exam") == "mock_exam":
            t = learning.utc_time(r.get("submitted_at")) or learning.utc_time(r.get("started_at"))
            if t is not None and t <= now and (last_mock is None or t > last_mock):
                last_mock = t

    concept_info = {}
    for oid, obj in blueprint.items():
        for cid, name in obj["concepts"].items():
            if cid in obj.get("retired", {}):
                continue
            concept_info[cid] = {"concept_id": cid, "name": name, "objective_id": oid, "domain": obj["domain"]}
    # THE weak-concept rule, shared with the Readiness Tracker (readiness_tracker.weak_concepts; issue #2)
    w = readiness_tracker.weak_concepts(questions, history, context=context, mastery_state=state, now=now,
                                        concept_info=concept_info, weights=weights, window_days=WEAK_WINDOW_DAYS)
    weak, at_risk, missed, sure_wrong, started = w["weak"], w["at_risk"], w["missed"], w["sure_wrong"], w["started"]
    return {"by_id": by_id, "concept_info": concept_info, "started": started & set(concept_info),
            "practice_counts": practice_counts, "weak": weak, "at_risk": at_risk, "missed": missed,
            "sure_wrong": sure_wrong, "stages": stages, "due": due, "supported": supported, "readiness": ready,
            "last_mock": last_mock, "lesson_ids": lesson_ids}


# --------------------------------------------------------------------------- PBQ choice (engine verdict)

def _pick_pbq(pbqs, pbq_history, context, weak_objectives):
    from security_plus_engine import evidence, learning
    usable = [p for p in pbqs if isinstance(p, dict) and isinstance(p.get("pbq_id"), str) and evidence.pbq_reviewed(p)
              and not p.get("retired")]
    if not usable:
        return None, "no reviewed PBQs are available"
    seen, first = set(), {}
    for r in sorted((r for r in pbq_history if isinstance(r, dict) and isinstance(r.get("pbq_id"), str)
                     and learning.utc_time(r.get("timestamp")) and learning.utc_time(r["timestamp"]) <= context.now),
                    key=lambda r: learning.utc_time(r["timestamp"])):
        seen.add(r["pbq_id"])
        # round 11 (X7): a PBQ's "first attempt" is the readiness one (use first_attempt: no earlier showing anywhere)
        v = context.verdict(r, kind="pbq", use="first_attempt")
        if v.eligible and isinstance(r.get("fraction"), (int, float)) and not isinstance(r.get("fraction"), bool):
            first.setdefault(r["pbq_id"], float(r["fraction"]))

    # round 11 (X7): a PBQ shown in ANY mode (a mock, the ledger) has been tried: never "not tried yet"
    seen |= {p["pbq_id"] for p in usable if p["pbq_id"] in getattr(context, "exposures", {})}

    def order(p):
        objs = sorted((o for o in p.get("objective_ids") or [] if isinstance(o, str)), key=_objective_key)
        return (not (set(objs) & weak_objectives), _objective_key(objs[0]) if objs else (99,), p["pbq_id"])
    untried = sorted((p for p in usable if p["pbq_id"] not in seen), key=order)
    if untried:
        return untried[0], ("a reviewed PBQ you have not tried yet" +
                            (" on an objective with weak concepts" if set(untried[0].get("objective_ids") or [])
                             & weak_objectives else " (official objective order)"))
    scored = [p for p in usable if p["pbq_id"] in first]
    if scored:
        p = min(scored, key=lambda p: (first[p["pbq_id"]], p["pbq_id"]))
        return p, f"your weakest eligible first PBQ attempt ({first[p['pbq_id']]:.0%})"
    return sorted(usable, key=order)[0], "every PBQ has been seen; repeat one for practice (not new evidence)"


# --------------------------------------------------------------------------- calendar simulation

def _mock_dates(today, exam_date):
    return {exam_date - timedelta(days=d) for d in MOCK_DAYS_BEFORE if exam_date - timedelta(days=d) >= today}


def _simulate(today, exam_date, minutes, new_concepts, day0_used, backlog_minutes, mock_dates):
    """Assign new concepts to days (in the given order). Day 0 has `day0_used` minutes already planned (reviews,
    remediation, mixed/mock, PBQ). `backlog_minutes`: reviews/remediation carried over from today, taken first on the
    following days. Returns (days, leftover concept list)."""
    days_left = (exam_date - today).days
    horizon = min(days_left, MAX_CALENDAR_DAYS)
    target = exam_date - timedelta(days=FINAL_DAYS + 1) if days_left > FINAL_DAYS + 1 else exam_date - timedelta(days=1)
    remaining = list(new_concepts)
    carry = backlog_minutes
    days = []
    for i in range(max(horizon, 0)):
        d = today + timedelta(days=i)
        before = (exam_date - d).days
        phase = _phase(before)
        mock = d in mock_dates and minutes >= MIN_MOCK
        mixed = phase in ("consolidation", "final") and not mock
        if i == 0:
            used = day0_used
        else:
            used = math.ceil(minutes * FUTURE_REVIEW_SHARE)
            take = min(carry, max(0, minutes - used))
            used += take
            carry -= take
            if mock:
                used += MIN_MOCK
            elif mixed:
                used += MIN_MIXED_BLOCK
        capacity = max(0, minutes - used) // MIN_PER_NEW_CONCEPT
        if d <= target:
            content_days = (target - d).days + 1
            quota = math.ceil(len(remaining) / content_days) if remaining else 0
        else:
            quota = len(remaining)  # catch-up after the target date
        n = min(capacity, quota, len(remaining))
        chosen, remaining = remaining[:n], remaining[n:]
        days.append({"date": d.isoformat(), "days_before_exam": before, "phase": phase,
                     "new_concepts": n, "new_concept_ids": [c["concept_id"] for c in chosen],
                     "objectives": sorted({c["objective_id"] for c in chosen}, key=_objective_key),
                     "mixed_practice": mixed, "mock_exam": mock,
                     "mock_needs_longer_session": d in mock_dates and minutes < MIN_MOCK,
                     "behind_pace": d <= target and capacity < quota,
                     "planned_minutes": min(minutes, used + n * MIN_PER_NEW_CONCEPT)})
    return days, remaining, carry


def _required_minutes(today, exam_date, new_concepts, day0_fixed, backlog, mock_dates):
    """Smallest daily minutes (MIN..MAX) at which every remaining concept is reached by the content target date
    under the same simulation; None when even MAX_MINUTES is not enough."""
    days_left = (exam_date - today).days
    target = exam_date - timedelta(days=FINAL_DAYS + 1) if days_left > FINAL_DAYS + 1 else exam_date - timedelta(days=1)

    def ok(m):
        days, left, _ = _simulate(today, exam_date, m, new_concepts, min(m, day0_fixed(m)), backlog, mock_dates)
        reached = sum(d["new_concepts"] for d in days if date.fromisoformat(d["date"]) <= target)
        return not left and reached == len(new_concepts)
    if not ok(MAX_MINUTES):
        return None
    lo, hi = MIN_MINUTES, MAX_MINUTES
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


# --------------------------------------------------------------------------- the plan

def build_plan(questions, history, pbq_history, mock_history, ledger, *, context, mastery_exposures, minutes=None,
               exam_date=None, now=None, pbqs=None, weights=None, blueprint=None, session_showings=None) -> dict:
    """Today's plan + calendar. Pure: nothing is written; inputs are not mutated.

    `context`: an evidence.EvidenceContext over the same histories (build_context / load_context / web_service.
    evidence_context). `mastery_exposures`: the non-study exposures mastery gets everywhere (web_service.exposure_map
    / evidence.collect_exposures((), (), mocks, ledger, showings, now))."""
    from security_plus_engine import curriculum, mock_exam
    minutes = check_minutes(minutes)
    exam_date = parse_exam_date(exam_date)
    now = now or context.now
    if now.tzinfo is None:
        raise PlanInputError("now must be timezone-aware")
    today = now.astimezone(timezone.utc).date()
    days_left = (exam_date - today).days
    phase = _phase(days_left)
    if weights is None:
        weights = mock_exam.load_profile()["published_facts"]["domain_weights"]
    if blueprint is None:
        blueprint = curriculum.load_blueprint()
    if pbqs is None:
        from security_plus_engine import pbq as pbq_engine
        pbqs = pbq_engine.load_pbqs()
    history, pbq_history = list(history), list(pbq_history)
    mock_history, ledger = list(mock_history), list(ledger)

    s = _learner_state(questions, history, pbq_history, mock_history, ledger, context, mastery_exposures, now,
                       blueprint, weights, session_showings)
    info = s["concept_info"]
    sections = _lesson_sections()
    warnings = []

    official = sorted((c for cid, c in info.items() if cid not in s["started"]),
                      key=lambda c: (_objective_key(c["objective_id"]), c["concept_id"]))
    official_index = {c["concept_id"]: i for i, c in enumerate(official)}

    # ---- today: budget allocation in priority order (reviews, remediation, mock/mixed, PBQ, new material)
    budget = minutes
    blocks = {}
    due = s["due"]
    other_work = bool(s["weak"] or official) and phase not in ("past",)
    review_cap = minutes if not other_work else math.floor(minutes * REVIEW_SHARE_CAP)
    if phase == "exam_day":
        review_cap = min(minutes, 30)
    is_mock_day = phase in ("consolidation", "final") and today in _mock_dates(today, exam_date)
    recent_mock = s["last_mock"] is not None and now - s["last_mock"] < timedelta(days=RECENT_MOCK_DAYS)
    take_mock = is_mock_day and not recent_mock and minutes >= MIN_MOCK
    if take_mock:
        budget -= MIN_MOCK
        review_cap = min(review_cap, budget)
    n_reviews = min(len(due), int(review_cap // MIN_PER_REVIEW))
    review_minutes = math.ceil(n_reviews * MIN_PER_REVIEW)
    budget -= review_minutes
    blocks["review"] = {
        "kind": "review", "title": "Overdue spaced reviews", "minutes": review_minutes, "mode": MODES["review"],
        "count": n_reviews, "due_total": len(due),
        "items": [{"question_id": qid, "concept_id": s["by_id"][qid].concept_id,
                   "objective_id": s["by_id"][qid].objective_id, "due_since": d.isoformat(timespec="minutes"),
                   "days_overdue": max(0, (now - d).days)} for qid, d, _ in due[:n_reviews]],
        "why": (f"{len(due)} item(s) are due under review policy v1 (most overdue first)" if due
                else "no reviews are due today")}
    if len(due) > n_reviews:
        warnings.append(f"{len(due)} reviews are due but today's time covers {n_reviews}; the other "
                        f"{len(due) - n_reviews} carry over (about {math.ceil((len(due) - n_reviews) * MIN_PER_REVIEW)}"
                        " min). Clear the backlog before adding much new material.")

    remediation_cap = math.floor(minutes * REMEDIATION_SHARE_CAP) if phase != "past" else budget
    if phase == "exam_day":
        remediation_cap = 0
    n_rem = min(len(s["weak"]), int(min(budget, remediation_cap) // MIN_PER_REMEDIATION))
    if n_rem == 0 and s["weak"] and budget >= MIN_PER_REMEDIATION and phase != "exam_day":
        n_rem = 1  # at least one weak concept whenever it fits at all
    rem_items = []
    for cid in s["weak"][:n_rem]:
        c = info[cid]
        oid, title = sections.get(cid, (None, None))
        reasons = readiness_tracker.weak_reasons(cid, s, WEAK_WINDOW_DAYS)
        rem_items.append({"concept_id": cid, "name": c["name"], "objective_id": c["objective_id"],
                          "domain": c["domain"], "lesson_section": title, "reasons": "; ".join(reasons),
                          "web": "Study (lesson section), then Objective Test / Adaptive Session",
                          "cli": (f"--lesson {c['objective_id']}" if c["objective_id"] in s["lesson_ids"] else "")
                          + f" then --adaptive-session {c['objective_id']}"})
    rem_minutes = n_rem * MIN_PER_REMEDIATION
    budget -= rem_minutes
    blocks["remediation"] = {
        "kind": "remediation", "title": "Weak-concept remediation (lesson + targeted practice)", "minutes": rem_minutes,
        "count": n_rem, "weak_total": len(s["weak"]), "items": rem_items,
        "mode": {"web": "Study, then Objective Test or Adaptive Session", "cli": "--lesson OBJ, then --adaptive-session OBJ"},
        "why": ("at-risk concepts first (mastery v7), then sure-wrong answers, then the most missed items; ties go "
                "to the higher-weight domain" if s["weak"] else "no weak concepts detected from eligible evidence")}
    if len(s["weak"]) > n_rem:
        warnings.append(f"{len(s['weak'])} weak concept(s); today covers {n_rem}. The rest stay first in line on "
                        "the following days.")

    mixed_minutes = 0
    if take_mock:
        blocks["practice"] = {
            "kind": "mock", "title": "Full timed mock exam", "minutes": MIN_MOCK, "mode": MODES["mock"], "count": 1,
            "items": [{"what": "90 items / 90 minutes, domain-weighted; review every miss afterwards"}],
            "why": f"scheduled mock day ({days_left} days before the exam); readiness counts qualifying fresh mocks "
                   f"(now {s['readiness']['counts']['qualifying_fresh_mocks']})"}
    elif phase in ("consolidation", "final") and budget >= MIN_MIXED_BLOCK:
        from security_plus_engine import mock_exam as me
        mixed_minutes = MIN_MIXED_BLOCK
        budget -= mixed_minutes
        split = me.allocate(10, weights)
        blocks["practice"] = {
            "kind": "mixed", "title": "Mixed practice (domain-weighted)", "minutes": mixed_minutes,
            "mode": MODES["mixed"], "count": 10,
            "items": [{"domain": d, "weight_percent": weights[d], "questions": n} for d, n in sorted(split.items())],
            "why": ("the exam is " + str(days_left) + " days away: interleaved practice across domains"
                    + (" (mock day, but a mock was taken in the last 2 days)" if is_mock_day and recent_mock else "")
                    + (" (mock day, but a full mock needs about 105 minutes)" if is_mock_day and minutes < MIN_MOCK
                       else ""))}
    if is_mock_day and minutes < MIN_MOCK:
        warnings.append(f"Today is a planned mock day but a full timed mock needs about {MIN_MOCK} minutes "
                        f"(you have {minutes}). Plan one longer session for it; a mock cannot be split.")

    pbq_block = None
    pbq_due = phase not in ("past", "exam_day") and (phase != "build" or days_left % 3 == 0)
    if pbq_due:
        weak_objectives = {info[c]["objective_id"] for c in s["weak"]}
        pick, why = _pick_pbq(pbqs, pbq_history, context, weak_objectives)
        est = pick.get("estimated_minutes") if pick else None
        est = est if isinstance(est, int) and not isinstance(est, bool) and 0 < est <= 60 else DEFAULT_PBQ_MINUTES
        if pick and budget >= est:
            budget -= est
            pbq_block = {"kind": "pbq", "title": "Performance-based question", "minutes": est, "count": 1,
                         "mode": {"web": "PBQ Practice", "cli": f"--pbq {pick['pbq_id']}"},
                         "items": [{"pbq_id": pick["pbq_id"], "title": pick.get("title"),
                                    "objectives": ", ".join(pick.get("objective_ids") or [])}], "why": why}

    day0_fixed = minutes - budget  # everything planned for today except new material

    # ---- calendar: official order first; weight priority only when official order cannot finish in time
    mock_dates = _mock_dates(today, exam_date) if phase not in ("past", "exam_day") else set()
    backlog = math.ceil(max(0, len(due) - n_reviews) * MIN_PER_REVIEW) + \
        max(0, len(s["weak"]) - n_rem) * MIN_PER_REMEDIATION
    ordering = "official"
    new_list = official
    calendar, leftover, carry = ([], list(official), backlog)
    if phase not in ("past", "exam_day"):
        calendar, leftover, carry = _simulate(today, exam_date, minutes, official, day0_fixed, backlog, mock_dates)
        if leftover:
            prio = sorted(official, key=lambda c: (-weights.get(c["domain"], 0), official_index[c["concept_id"]]))
            calendar, leftover, carry = _simulate(today, exam_date, minutes, prio, day0_fixed, backlog, mock_dates)
            ordering, new_list = "weight_priority", prio
    if calendar:  # day 0 shows what today's plan actually contains
        calendar[0]["mock_exam"] = take_mock
        calendar[0]["mixed_practice"] = blocks.get("practice", {}).get("kind") == "mixed"

    today_new_ids = calendar[0]["new_concept_ids"] if calendar else []
    by_obj = defaultdict(list)
    for cid in today_new_ids:
        by_obj[info[cid]["objective_id"]].append(cid)
    new_items = []
    for oid in sorted(by_obj, key=_objective_key):
        has_lesson = oid in s["lesson_ids"]
        new_items.append({"objective_id": oid, "title": blueprint[oid]["title"], "domain": blueprint[oid]["domain"],
                          "concepts": ", ".join(by_obj[oid]),
                          "names": "; ".join(info[c]["name"] for c in by_obj[oid]),
                          "web": "Sequential Learning / Study" if has_lesson else "Objective Test",
                          "cli": f"--study {oid}" if has_lesson else f"--adaptive-session {oid}"})
    new_minutes = len(today_new_ids) * MIN_PER_NEW_CONCEPT
    budget -= new_minutes
    blocks["new"] = {
        "kind": "new", "title": "New material", "minutes": new_minutes, "count": len(today_new_ids),
        "remaining_total": len(official), "items": new_items,
        "mode": {"web": "Sequential Learning or Study", "cli": "--study OBJ"},
        "why": ("not-yet-studied concepts in official objective order, paced to finish before the final review "
                "phase" if ordering == "official" else
                "not-yet-studied concepts, HIGHEST-WEIGHT DOMAINS FIRST because official order cannot finish in "
                "the time available (" + ", ".join(f"{d} {w}%" for d, w in
                                                   sorted(weights.items(), key=lambda x: (-x[1], x[0]))) + ")")
        if official else "every concept has been started; focus on review, weak spots and mixed practice"}
    if phase == "exam_day":
        blocks["new"]["why"] = "no new material on exam day"
    if phase == "past":
        blocks["new"]["why"] = "the exam date has passed: set a new exam date to plan new material"

    ordered = [blocks["review"], blocks["remediation"], blocks["new"]]
    if "practice" in blocks:
        ordered.append(blocks["practice"])
    if pbq_block:
        ordered.append(pbq_block)
    for i, b in enumerate(ordered, 1):
        b["order"] = i
    planned = sum(b["minutes"] for b in ordered)

    # ---- pacing and honest warnings
    target = exam_date - timedelta(days=FINAL_DAYS + 1) if days_left > FINAL_DAYS + 1 else exam_date - timedelta(days=1)
    required = None
    if phase not in ("past", "exam_day") and official:
        def fixed(m):  # today's non-new work at m minutes (same priorities, proportional caps)
            return min(m, day0_fixed if m == minutes else math.ceil(day0_fixed * m / minutes))
        required = _required_minutes(today, exam_date, new_list, fixed, backlog, mock_dates)
    reached_by_target = sum(d["new_concepts"] for d in calendar if date.fromisoformat(d["date"]) <= target)
    complete_day = None
    total = 0
    for d in calendar:
        total += d["new_concepts"]
        if total == len(official) and d["new_concepts"]:
            complete_day = d["date"]
            break
    if not official:
        complete_day = today.isoformat()
    on_track = phase not in ("past",) and not leftover and reached_by_target == len(official)

    if phase == "past":
        warnings.insert(0, f"The exam date {exam_date.isoformat()} is in the past ({-days_left} day(s) ago). Set your "
                           "new exam date to get a calendar; today's plan covers only reviews and weak concepts.")
    elif phase == "exam_day":
        warnings.insert(0, "The exam is today: light review only. No new material and no mock exam.")
    else:
        if leftover:
            pct = round(100 * len(leftover) / max(1, len(official)))
            dom = Counter(c["domain"] for c in leftover)
            warnings.insert(0, f"Not enough time: at {minutes} min/day about {len(leftover)} of {len(official)} "
                               f"remaining concepts ({pct}%) would not be reached by the exam on "
                               f"{exam_date.isoformat()} (by domain: " + ", ".join(f"{d}: {n}" for d, n in
                                                                                   sorted(dom.items())) + "). " +
                            (f"About {required} min/day would finish them before the final-review phase. "
                             if required else f"Even {MAX_MINUTES} min/day would not finish them. ") +
                            "Options: more daily time, a later exam date, or study the highest-weight domains first "
                            "(the plan now does this) and use established study materials for the rest.")
        elif reached_by_target < len(official):
            warnings.insert(0, f"New material would finish on {complete_day}, after the target "
                               f"{target.isoformat()}, leaving less than {FINAL_DAYS} days for final review. "
                            + (f"About {required} min/day would finish on time." if required else ""))
        if days_left <= FINAL_DAYS + 1 and official:
            warnings.append(f"Only {days_left} day(s) remain: there is no full {FINAL_DAYS}-day final-review phase "
                            f"for the {len(official)} concept(s) not yet studied.")
        scheduled_mocks = sum(1 for d in calendar if d["mock_exam"])
        if scheduled_mocks < 3:
            warnings.append(f"Only {scheduled_mocks} full mock(s) fit before the exam at {minutes} min/day; the "
                            "readiness report's mock gate needs 3 qualifying fresh mocks within 30 days"
                            + (" (each needs about 105 minutes)." if minutes < MIN_MOCK else "."))
        if days_left > MAX_CALENDAR_DAYS:
            warnings.append(f"The calendar shows the next {MAX_CALENDAR_DAYS} days only.")

    by_domain = []
    leftover_ids = {c["concept_id"] for c in leftover}
    for d in sorted(weights):
        ids = [c for c, v in info.items() if v["domain"] == d]
        by_domain.append({"domain": d, "weight_percent": weights[d], "concepts": len(ids),
                          "started": sum(c in s["started"] for c in ids),
                          "supported": sum(v for o, v in s["supported"].items() if blueprint[o]["domain"] == d),
                          "weak": sum(info[c]["domain"] == d for c in s["weak"]),
                          "not_reached_by_exam": sum(c in leftover_ids for c in ids)})

    return {
        "planner_version": PLANNER_VERSION, "advisory": True, "generated_at": now.isoformat(),
        "today": today.isoformat(), "exam_date": exam_date.isoformat(), "days_left": days_left,
        "phase": phase, "phase_text": PHASE_TEXT[phase], "minutes_per_day": minutes,
        "blocks": ordered, "planned_minutes": planned, "unallocated_minutes": max(0, minutes - planned),
        "ordering": ordering,
        "status": {"concepts_total": len(info), "concepts_started": len(s["started"]),
                   "concepts_remaining": len(official), "weak_concepts": len(s["weak"]),
                   "at_risk_concepts": len(s["at_risk"] & set(info)), "due_reviews": len(due),
                   "mastery_stages": dict(sorted(s["stages"].items())), "by_domain": by_domain},
        "readiness": {"verdict": s["readiness"]["verdict"],
                      "qualifying_fresh_mocks": s["readiness"]["counts"]["qualifying_fresh_mocks"],
                      "note": "Engine readiness evidence (EXPERIMENTAL); never a CompTIA score or pass prediction."},
        "pacing": {"content_target_date": target.isoformat() if phase not in ("past", "exam_day") else None,
                   "projected_completion_date": complete_day, "concepts_not_reached": len(leftover),
                   "on_track": on_track, "required_minutes_per_day": required,
                   "carry_over_minutes_after_calendar": carry if calendar else 0,
                   "mock_dates": sorted(d.isoformat() for d in mock_dates)},
        "calendar": calendar, "warnings": warnings, "assumptions": list(ASSUMPTIONS), "note": ADVISORY_NOTE,
    }


# --------------------------------------------------------------------------- read-only entry points

def plan_for_data_dir(questions, directory=None, *, minutes=None, exam_date=None, now=None, **kw) -> dict:
    """CLI entry point: read the data dir's study, PBQ, mock and exposure-ledger files and open test-session showings
    (the same inputs evidence.load_context reads; malformed files raise HistoryFormatError and are never modified),
    build the one EvidenceContext and plan. Writes nothing."""
    from security_plus_engine import evidence, history as hist
    now = now or datetime.now(timezone.utc)
    base = Path(directory) if directory is not None else hist.data_dir()
    study = hist.load_history(base / "study_history.json")
    pbq_history = hist.load_history(base / "pbq_history.json")
    mocks = hist.load_history(base / "mock_exam_history.json")
    ledger = hist.load_history(base / evidence.LEDGER_NAME)
    showings = evidence.open_session_showings(base)
    context = evidence.build_context(questions, study, pbq_history, mocks, ledger, now=now, session_showings=showings)
    exposures = evidence.consumer_context((), mock=mocks, ledger=ledger, session_showings=showings,
                                          now=now).exposures  # round 12a (K4)
    return build_plan(questions, study, pbq_history, mocks, ledger, context=context, mastery_exposures=exposures,
                      minutes=minutes, exam_date=exam_date, now=now, session_showings=showings, **kw)


def plan_for_web(*, minutes=None, exam_date=None, now=None, **kw) -> dict:
    """Web entry point: the stored histories through the existing web_service readers (evidence_context and
    exposure_map are the same calls every web page makes). A malformed file raises web_service.HistoryError."""
    from security_plus_engine import web_service as ws
    now = now or datetime.now(timezone.utc)
    hist = ws.read_history()
    pbq_history, mocks, ledger = ws.read_pbq_history(), ws.read_mock_history(), ws.read_exposure_ledger()
    context = ws.evidence_context(hist, now)
    exposures = ws.exposure_map(mock_history=mocks)
    return build_plan(list(ws.questions_by_id().values()), hist, pbq_history, mocks, ledger, context=context,
                      mastery_exposures=exposures, minutes=minutes, exam_date=exam_date, now=now, **kw)


def weekly_summary(calendar) -> list[dict]:
    """The calendar grouped by 7-day weeks starting today (for compact display)."""
    weeks = []
    for i in range(0, len(calendar), 7):
        chunk = calendar[i:i + 7]
        objs = sorted({o for d in chunk for o in d["objectives"]}, key=_objective_key)
        weeks.append({"week": i // 7 + 1, "from": chunk[0]["date"], "to": chunk[-1]["date"],
                      "phase": "/".join(dict.fromkeys(d["phase"] for d in chunk)),
                      "new_concepts": sum(d["new_concepts"] for d in chunk),
                      "objectives": ", ".join(objs) if len(objs) <= 6 else f"{objs[0]} .. {objs[-1]} ({len(objs)})",
                      "mixed_days": sum(d["mixed_practice"] for d in chunk),
                      "mock_dates": ", ".join(d["date"] for d in chunk if d["mock_exam"]) or "-",
                      "behind_pace_days": sum(d["behind_pace"] for d in chunk)})
    return weeks


def render_plan(plan) -> str:
    """Plain-text plan for the CLI."""
    out = [f"Study plan for {plan['today']} (exam {plan['exam_date']}, {plan['days_left']} day(s) away; "
           f"{plan['minutes_per_day']} min/day)",
           f"Phase: {plan['phase_text']}", plan["note"], ""]
    if plan["warnings"]:
        out.append("WARNINGS:")
        out += [f"  ! {w}" for w in plan["warnings"]]
        out.append("")
    out.append(f"Today ({plan['planned_minutes']} of {plan['minutes_per_day']} min planned; "
               f"{plan['unallocated_minutes']} min free):")
    for b in plan["blocks"]:
        out.append(f"  {b['order']}. {b['title']} - about {b['minutes']} min ({b['count']} item(s)); "
                   f"web: {b['mode']['web']}; CLI: {b['mode']['cli']}")
        out.append(f"     why: {b['why']}")
        for item in b["items"][:12]:
            out.append("     - " + "; ".join(f"{k}: {v}" for k, v in item.items() if v not in (None, "")))
        if len(b["items"]) > 12:
            out.append(f"     ... and {len(b['items']) - 12} more")
    st = plan["status"]
    out += ["", f"Status: {st['concepts_started']}/{st['concepts_total']} concepts started (eligible evidence only); "
                f"{st['weak_concepts']} weak; {st['due_reviews']} reviews due; readiness verdict "
                f"{plan['readiness']['verdict']} (qualifying fresh mocks {plan['readiness']['qualifying_fresh_mocks']})."]
    for d in st["by_domain"]:
        out.append(f"  Domain {d['domain']} ({d['weight_percent']}%): {d['started']}/{d['concepts']} started, "
                   f"{d['supported']} supported, {d['weak']} weak, {d['not_reached_by_exam']} not reached by the exam")
    p = plan["pacing"]
    if plan["calendar"]:
        out += ["", f"Calendar to the exam (new material target {p['content_target_date']}; projected completion "
                    f"{p['projected_completion_date'] or 'not before the exam'}; "
                    f"{'on track' if p['on_track'] else 'NOT on track'}"
                    + (f"; about {p['required_minutes_per_day']} min/day needed" if p['required_minutes_per_day']
                       and not p['on_track'] else "") + "):"]
        for w in weekly_summary(plan["calendar"]):
            out.append(f"  Week {w['week']} {w['from']}..{w['to']} [{w['phase']}]: {w['new_concepts']} new concept(s) "
                       f"({w['objectives'] or '-'}); mixed days {w['mixed_days']}; mocks {w['mock_dates']}"
                       + (f"; behind pace on {w['behind_pace_days']} day(s)" if w["behind_pace_days"] else ""))
    out += ["", "Assumptions:"] + [f"  - {a}" for a in plan["assumptions"]]
    return "\n".join(out)
