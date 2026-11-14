"""Student Readiness Tracker (GitHub issue #2; docs/readiness-tracker.md). READ-ONLY; no Streamlit import.

One learner-facing report assembled ONLY from the engine's existing, validated functions (no parallel calculation,
no new thresholds):
  * evidence eligibility   evidence.build_context (THE EvidenceContext constructor) + context.verdict
  * readiness verdict      readiness.readiness (verdict, gates, mocks, PBQs; approved readiness.THRESHOLDS)
  * objective practice     progress.build_report(context=...)  (labelled PRACTICE: raw attempts)
  * concept support        learning.learning_state(context=...) (review policy v1 "supported")
  * mastery dimensions     mastery.concept_mastery (policy v7) with the exposures every page passes
  * content gaps           mastery.reachability / coverage.item_status
  * spaced review          learning.due_review_queue / review_schedule / next_review_time
  * weak concepts          weak_concepts() below: THE weak-concept rule, shared with planner.py
Reassessment dates are derived only from existing parameters (review schedule, mastery policy at_risk_after_days,
readiness THRESHOLDS last_mock_within_days / mock_window_days / evidence_window_days).

The overall status is readiness()["verdict"] verbatim. The tracker never computes its own readiness percentage,
never converts a percentage to CompTIA's scaled score, never predicts a pass and never writes a file.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

TRACKER_VERSION = 1
WEAK_WINDOW_DAYS = 30  # a currently-missed item answered in the last 30 days marks its concept weak (planner rule)
STATES = ("available", "insufficient_data", "no_content", "withheld_error")

VERDICT_TEXT = {
    "insufficient_evidence": "Not enough valid evidence yet to judge the readiness gates",
    "not_yet": "Enough evidence to judge, but not every readiness gate is met",
    "bank_targets_met_external_criteria_not_verified": "Bank targets met; external criteria not verified",
}
STATUS_NOTE = ("Overall status is the engine's EXPERIMENTAL readiness verdict, shown verbatim. It measures this "
               "question bank only, has not been validated against real exam outcomes, is not a CompTIA score or "
               "scaled-score estimate and does not predict a pass. Protocol criteria 5 and 6 are never measured "
               "here.")

# Plain-language text for every mock rejection code readiness.mock_evidence can emit (item_<blocker> uses BLOCKER_TEXT).
REASON_TEXT = {
    "short": "not full length (fewer than the exam's 90 items)",
    "provenance": "contains an item that is not a validated bank question or reviewed PBQ, or repeats an item",
    "malformed_item_id": "contains an item without a valid item ID (an edited or imported file); it cannot be judged",
    "unscored_items": "an item has no usable points/maximum, so the score cannot be recomputed",
    "summary_mismatch": "the stored score disagrees with the item results",
    "contradictory_answered": "an item marked unanswered carries points, a correct flag or a choice",
    "over_time_or_untimed": "over the time limit, or no valid start/finish time",
    "invalid_answer_time": "an answer time lies outside the sitting",
    "not_fresh": "too many items had been seen recently, or too few never-seen items",
    "stale": "older than the mock window (30 days)",
    "guess_majority": "more than half of the answered questions were marked 'guess'",
}
# Plain-language text for every evidence.attempt_verdict blocker.
BLOCKER_TEXT = {
    "no_timestamp": "no valid time recorded",
    "future": "recorded time is in the future",
    "unknown_item": "the item is not in the current bank",
    "provisional": "provisional practice (not reviewed content)",
    "unreviewed": "the item has not been independently reviewed",
    "retired": "the item is retired",
    "superseded_version": "answered on an older version replaced by a correction",
    "not_assessment": "a lesson knowledge check (practice only)",
    "concept_mismatch": "the record's concept does not match the item",
    "inconsistent_record": "the record contradicts itself (its stored result, answer or identity disagree): rejected, "
                           "kept for diagnostics, no credit and no penalty",
    "malformed_field": "a field of the record is malformed (rejected: no credit, no penalty)",
    "unverified_version": "answered on a version that cannot be matched to the current item",
    "exposure_unknown_time": "the item was shown at an unknown time",
    "invalid_shown_time": "its recorded showing time is impossible (after the answer or in the future)",
    "revealed_repeat": "spaced-review practice: a repeat of a known item soon after its answer was revealed (not new "
                       "independent mastery evidence)",
    "prior_exposure": "the item had been seen before (not a first attempt)",
    "stale": "outside the evidence window",
}
CORE = ("foundational", "understanding", "application", "advanced")
DIMENSION_LABEL = {"foundational": "Knowledge (foundational)", "understanding": "Understanding",
                   "application": "Application", "advanced": "Advanced application"}

METRIC_HELP = {
    "overall status": STATUS_NOTE,
    "practised": "Concepts with at least one answer on reviewed, non-provisional, non-retired content. Practice, not "
                 "evidence of mastery.",
    "lesson studied": "Lesson sections whose knowledge checks you finished in the guided --study workflow. Knowledge "
                      "checks are practice and never count as evidence.",
    "supported": "Review policy v1: answered correctly and 'sure' on two different, independent questions at least a "
                 "day apart within 30 days.",
    "demonstrated": "Mastery policy v7: every intended dimension reached 'demonstrated' (2 distinct, independent "
                    "reviewed questions answered correctly and 'sure', spaced apart). Guesses, unsure answers, "
                    "revealed repeats and provisional/unreviewed/retired items never count.",
    "dimension levels": "none (no evidence), emerging (some correct answers), demonstrated, at risk (a miss not cleared "
                        "by new evidence, or no new sure-correct evidence for 45 days).",
    "retention": "A later answer on the concept at least 7 days after its first sure-correct answer.",
    "due / overdue": "Spaced-review policy v1 schedule (intervals 1, 3, 7, 14, 30 days).",
    "weak": "At risk in a mastery dimension, or the latest eligible answer on an item in the last 30 days is wrong.",
    "valid evidence": "Answers the shared evidence rule accepts. 'Correct but not sure' answers are recorded but never "
                      "positive evidence.",
    "qualifying mock": "A full-length, timed mock of validated items, fresh (<= 20% seen in the previous 14 days, "
                       ">= 72 never-seen), recomputed from its items, within 30 days, not guess-majority.",
    "first attempts": "Readiness accuracy uses first attempts only, from the last 60 days; a first attempt counts as "
                      "correct only when answered 'sure'.",
    "reassessment dates": "Dates computed from the existing schedule and policy parameters: next review, when "
                          "demonstrated evidence turns 'at risk' (45 days), when the newest qualifying mock must be "
                          "repeated (14 days), when counted mocks and first attempts leave their windows (30 / 60 "
                          "days).",
    "benchmark comparison": "Your own record of third-party practice exam results next to the engine's domain "
                            "estimates. Uncalibrated: not a CompTIA score and not a pass prediction.",
}


def _objective_key(oid):
    return tuple(int(x) for x in str(oid).split("."))


# --------------------------------------------------------------------------- THE weak-concept rule (shared)

def weak_concepts(questions, history, *, context, mastery_state, now, concept_info, weights,
                  window_days=WEAK_WINDOW_DAYS) -> dict:
    """THE weak-concept definition (planner.py and the tracker both call this; one rule, no copies).

    Every assessment answer is judged by context.verdict (use "evidence"). Answers with a STATUS blocker
    (provisional, unreviewed, retired, superseded, knowledge check, concept mismatch, inconsistent record, ...) are
    exposure only. A concept is weak when mastery (policy v7) has it "at risk" in a core dimension, or the latest
    ELIGIBLE answer on one of its items, within `window_days`, is wrong. A revealed repeat is not eligible, so it
    never clears a weakness. Order: at risk first, then sure-wrong, then most missed items, then higher-weight domain,
    then official objective order.

    Returns {"weak": ordered concept ids (restricted to concept_info), "at_risk": set, "missed": {concept: [qid]},
    "sure_wrong": set, "started": set of concepts with any status-eligible answer}."""
    from security_plus_engine import evidence, learning, mastery
    from security_plus_engine.history import clean_history

    evidence.require_context(context, "weak_concepts")
    by_id = {q.question_id: q for q in questions}
    rows = []
    for a in clean_history(history):
        if not isinstance(a, dict) or not isinstance(a.get("question_id"), str):
            continue
        q = by_id.get(a["question_id"])
        stamp = learning.utc_time(a.get("timestamp"))
        if q is None or q.purpose != "assessment" or stamp is None or stamp > now:
            continue
        rows.append((stamp, a, context.verdict(a, use="evidence")))
    rows.sort(key=lambda r: r[0])
    started = set()
    latest = {}  # question_id -> (time, verdict, confidence) of its latest ELIGIBLE answer
    for stamp, a, v in rows:
        if v.blocker in evidence.STATUS_BLOCKERS:
            continue
        started.add(v.concept_id)
        if v.eligible:
            latest[a["question_id"]] = (stamp, v, a.get("confidence"))
    window = now - timedelta(days=window_days)
    missed = defaultdict(list)
    sure_wrong = set()
    for qid, (stamp, v, conf) in latest.items():
        if v.correct is False and stamp >= window:
            missed[v.concept_id].append(qid)
            if conf == "sure":
                sure_wrong.add(v.concept_id)
    at_risk = {c for c, s in mastery_state.items()
               if any((s.get(d) or {}).get("level") == "at_risk" for d in mastery.CORE)}
    weak = sorted(((set(missed) | at_risk) & set(concept_info)),
                  key=lambda c: (c not in at_risk, c not in sure_wrong, -len(missed.get(c, ())),
                                 -weights.get(concept_info[c]["domain"], 0),
                                 _objective_key(concept_info[c]["objective_id"]), c))
    return {"weak": weak, "at_risk": at_risk, "missed": missed, "sure_wrong": sure_wrong, "started": started}


def weak_reasons(cid, result, window_days=WEAK_WINDOW_DAYS) -> list[str]:
    """Why `cid` is weak, in plain words (the same wording the planner shows)."""
    reasons = []
    if cid in result["at_risk"]:
        reasons.append("mastery v7: at risk")
    if result["missed"].get(cid):
        reasons.append(f"{len(result['missed'][cid])} item(s) currently missed (last {window_days} days)")
    if cid in result["sure_wrong"]:
        reasons.append("answered wrong while 'sure' (possible misconception)")
    return reasons


# --------------------------------------------------------------------------- helpers

def _iso(t):
    return t.isoformat(timespec="minutes") if isinstance(t, datetime) else None


def _date(t):
    return t.date().isoformat() if isinstance(t, datetime) else None


def _parse(value):
    from security_plus_engine.learning import utc_time
    return utc_time(value) if isinstance(value, str) else (value if isinstance(value, datetime) else None)


def _studied_lessons(learning_progress):
    """{concept_id: objective_id} of lesson sections whose knowledge checks were all answered in the guided --study
    workflow (or whose objective reached its assessment). Practice only. A broken module is skipped."""
    from security_plus_engine import curriculum
    out = {}
    objectives = (learning_progress or {}).get("objectives") if isinstance(learning_progress, dict) else None
    if not isinstance(objectives, dict):
        return out
    for oid, state in objectives.items():
        if not isinstance(state, dict):
            continue
        try:
            module = curriculum.load_module(oid)
        except Exception:  # noqa: BLE001 - an unknown or invalid module simply gives no lesson progress
            continue
        finished = state.get("phase") in ("assessment", "complete")
        results = state.get("results") if isinstance(state.get("results"), dict) else {}
        for section in module.get("sections", []):
            checks = section.get("knowledge_checks") or []
            done = results.get(section.get("id"), {})
            if finished or (checks and isinstance(done, dict)
                            and all(isinstance(done.get(c), dict) and "first" in done[c] for c in checks)):
                for cid in section.get("concept_ids", []):
                    out.setdefault(cid, oid)
    return out


# --------------------------------------------------------------------------- the report

def build_tracker(questions, study_history, pbq_history, mock_history, ledger, *, now, session_showings,
                  learning_progress=None, learning_progress_error=None, benchmarks=None, benchmark_error=None,
                  blueprint=None, weights=None, lesson_ids=None, matrix=None) -> dict:
    """The full tracker report. Pure: nothing is written and no input is mutated.

    `session_showings`: open test-session showings (evidence.open_session_showings for the same data dir).
    `learning_progress`: the guided-study progress document (workflow.load_progress) or None;
    `learning_progress_error` / `benchmark_error`: a message when that file could not be read (that section is
    withheld; it is never evidence). `benchmarks`: benchmark_log.load_benchmarks() output or None.
    A malformed exposure source raises (evidence.MalformedExposure / HistoryFormatError): no report (fail closed)."""
    from security_plus_engine import coverage, curriculum, evidence, learning, mastery, mock_exam, progress, readiness
    from security_plus_engine.history import clean_history

    if now is None or now.tzinfo is None:
        raise ValueError("build_tracker needs a timezone-aware now")
    if weights is None:
        weights = mock_exam.load_profile()["published_facts"]["domain_weights"]
    if blueprint is None:
        blueprint = curriculum.load_blueprint()
    if lesson_ids is None:
        from security_plus_engine import planner
        lesson_ids = planner._lesson_objectives()
    questions = list(questions)
    study, pbqh = list(study_history), list(pbq_history)
    mocks, ledger = list(mock_history), list(ledger)
    showings = list(session_showings or ())
    t = readiness.THRESHOLDS
    policy = mastery.load_policy()
    sure = policy["demonstrated_requires_confidence"]

    # ---- the engine calls (each exactly as the existing pages / CLI make them)
    ctx = evidence.build_context(questions, study, pbqh, mocks, ledger, now=now, session_showings=showings)
    # round 12a (K4): the page exposure input through the shared consumer context (not a second hand-built map)
    mastery_exposures = evidence.consumer_context((), mock=mocks, ledger=ledger, session_showings=showings,
                                                  now=now).exposures
    ready = readiness.readiness(questions, study, pbqh, mocks, weights, now, exposure_ledger=ledger,
                                session_showings=showings)
    report = progress.build_report(questions, study, blueprint, now=now, lesson_ids=lesson_ids, context=ctx)
    state = mastery.concept_mastery(questions, study, pbqh, now, exposures=mastery_exposures)
    reach = mastery.reachability(questions)
    owner = {cid: oid for oid, obj in blueprint.items() for cid in obj["concepts"]}
    support = learning.learning_state(study, set(owner), now, unreviewed_ids=learning.unreviewed_question_ids(questions),
                                      context=ctx)
    info = {}
    for oid, obj in blueprint.items():
        for cid, name in obj["concepts"].items():
            if cid not in obj.get("retired", {}):
                info[cid] = {"concept_id": cid, "name": name, "objective_id": oid, "domain": obj["domain"]}
    weak = weak_concepts(questions, study, context=ctx, mastery_state=state, now=now, concept_info=info,
                         weights=weights)
    schedulable = learning.schedulable_questions([q for q in questions if q.purpose == "assessment"])
    sched_ids = {q.question_id for q in schedulable}
    shown = [a for a in study if isinstance(a, dict)]  # round 14 (B1): every record goes to the ingest step; a pre-filter would change its identity groups
    due = learning.due_review_queue(schedulable, shown, now)
    next_review = learning.next_review_time(schedulable, shown, now)
    schedule = learning.review_schedule(shown, {q.concept_id for q in schedulable}, now)
    bank_count = Counter(q.concept_id for q in schedulable)

    # ---- attempts vs valid evidence (counting the shared verdict; no rule of its own)
    unique = ctx.unique(clean_history(study))
    acc = {"recorded_rows": len(study), "duplicate_rows": len(study) - len(unique), "attempts": len(unique),
           "positive_evidence": 0, "negative_evidence": 0, "correct_not_sure": 0}
    excluded = Counter()
    latest_valid = {}   # objective -> latest eligible answer time
    latest_concept = {}
    latest_any = None
    kinds = Counter()  # round 13 (C9 labels): practice vs new independent evidence; labels never change an outcome
    for a in unique:
        v = ctx.verdict(a, use="evidence")
        kinds[evidence.evidence_kind(ctx, a)] += 1
        if not v.eligible:
            excluded[v.blocker] += 1
            continue
        stamp = learning.utc_time(a.get("timestamp"))
        if v.correct is True and a.get("confidence") == sure:
            acc["positive_evidence"] += 1
        elif v.correct is True:
            acc["correct_not_sure"] += 1
        else:
            acc["negative_evidence"] += 1
        oid = owner.get(v.concept_id)
        if oid:
            latest_valid[oid] = max(latest_valid.get(oid, stamp), stamp)
        latest_concept[v.concept_id] = max(latest_concept.get(v.concept_id, stamp), stamp)
        latest_any = stamp if latest_any is None else max(latest_any, stamp)
    acc["eligible"] = acc["positive_evidence"] + acc["negative_evidence"] + acc["correct_not_sure"]
    acc["excluded"] = dict(sorted(excluded.items()))
    acc["excluded_total"] = sum(excluded.values())
    acc["excluded_text"] = {b: BLOCKER_TEXT.get(b, b) for b in acc["excluded"]}
    acc["evidence_kinds"] = {k: n for k, n in sorted(kinds.items()) if k != "not_evidence"}
    acc["evidence_kind_text"] = {k: evidence.EVIDENCE_KIND_TEXT[k] for k in acc["evidence_kinds"]}
    pbq_unique = ctx.unique(clean_history(pbqh), "pbq")
    pbq_excluded = Counter()
    pbq_ok = 0
    latest_pbq = None
    for r in pbq_unique:
        v = ctx.verdict(r, kind="pbq", use="status")
        if v.eligible:
            pbq_ok += 1
            stamp = learning.utc_time(r.get("timestamp"))
            latest_pbq = stamp if latest_pbq is None else max(latest_pbq, stamp)
        else:
            pbq_excluded[v.blocker] += 1
    mcq = ready["mcq"]
    first = {"first_attempts_counted": mcq.get("unseen", {}).get("total", 0),
             "repeats_not_counted": mcq.get("repeated", {}).get("total", 0),
             "older_than_window_not_counted": mcq.get("stale_first_attempts", {}).get("total", 0),
             "correct_but_not_sure": mcq.get("correct_but_not_sure", 0)}
    accounting = {"state": "available" if unique or pbq_unique or mocks else "insufficient_data",
                  "mcq": acc, "first_attempts": first,
                  "pbq": {"attempts": len(pbq_unique), "content_eligible": pbq_ok,
                          "excluded": dict(sorted(pbq_excluded.items())),
                          "first_attempts_counted": ready["pbq"]["distinct_pbqs"],
                          "shown_before_first_attempt": ready["pbq"]["not_first_attempts"]},
                  "mocks": {"recorded": ready["mock_exams"]["count"],
                            "qualifying": ready["mock_exams"]["qualifying_count"]},
                  # round 14 (B1; owner OQ-2): the records the ingest step rejected, reported apart (diagnostics only:
                  # they are bare showings and count in no practice figure)
                  "rejected": {"rows": len(ctx.rejected),
                               "by_reason": dict(sorted(Counter(r["reason"] for r in ctx.rejected).items()))}}

    # ---- mocks and PBQs (readiness output surfaced; no recomputation)
    results = ready["mock_exams"]["results"]
    counted = [m for m in results if m["qualifying"]][-t["min_mocks"]:]
    counted_ids = {id(m) for m in counted}
    mock_rows = []
    for m in results:
        mock_rows.append({
            "submitted_at": m["submitted_at"], "day": m["day"], "percent": m.get("percent"),
            "never_seen_percent": m.get("unseen_percent"), "fresh_items": m.get("fresh_items"),
            "mcq_items": m.get("mcq_items"), "recently_seen_share": m.get("recent_seen_share"),
            "guess_share": m.get("guess_share"), "guess_heavy": bool(m.get("guess_heavy")),
            "qualifying": m["qualifying"], "counted": id(m) in counted_ids,
            "reasons": list(m.get("rejected") or []),
            "reasons_text": [_reason_text(code) for code in m.get("rejected") or []],
            "ineligible_items": dict(m.get("ineligible_items") or {}),
            "by_domain": {d: v.get("percent") for d, v in (m.get("by_domain") or {}).items()}})
    mocks_section = {"state": "available" if results else "insufficient_data", "results": mock_rows,
                     "qualifying": ready["mock_exams"]["qualifying_count"], "needed": t["min_mocks"],
                     "counts": ready["counts"]}
    p = ready["pbq"]
    pbq_section = {"state": "available" if p["distinct_pbqs"] else "insufficient_data",
                   "first_attempts": [{"pbq_id": k, "first_attempt_percent": v,
                                       "in_window": k in set(p.get("recent_ids") or [])}
                                      for k, v in sorted(p.get("by_pbq", {}).items())],
                   "distinct": p["distinct_pbqs"], "recent_distinct": p["recent_distinct_pbqs"],
                   "recent_competencies": p["recent_competencies"], "recent_confident_mean": p["recent_confident_mean"],
                   "first_seen_in_mock": p["first_seen_in_mock"], "not_first_attempts": p["not_first_attempts"],
                   "needed": {"pbqs": t["min_pbqs"], "competencies": t["min_pbq_competencies"],
                              "confident_mean": t["pbq_mean"]}}

    # ---- concepts (drill-down) and dimension roll-ups
    studied = _studied_lessons(learning_progress) if learning_progress_error is None else {}
    at_risk_after = timedelta(days=policy["at_risk_after_days"])
    due_by_concept = defaultdict(list)
    by_id = {q.question_id: q for q in questions}
    for qid, d, _ in due:
        due_by_concept[by_id[qid].concept_id].append(d)
    upcoming_at_risk = []
    concepts = {}
    for cid, c in info.items():
        s = state.get(cid)
        r = reach.get(cid)
        dims = {}
        for dim in CORE:
            ds = (s or {}).get(dim) or {}
            level = ds.get("level", "none")
            strong = [_parse(e.get("time")) for e in ds.get("evidence", []) if e.get("correct") and
                      e.get("confidence") == sure]
            strong = [x for x in strong if x is not None]
            last_strong = max(strong) if strong else None
            reason = None
            if level == "at_risk":
                reason = ("no new sure-correct evidence for more than "
                          f"{policy['at_risk_after_days']} days" if last_strong and now - last_strong > at_risk_after
                          else ("a miss not yet cleared by new evidence" if last_strong else
                                "implied by an at-risk higher dimension"))
            turns = last_strong + at_risk_after if level == "demonstrated" and last_strong else None
            if turns:
                upcoming_at_risk.append((turns, cid, dim))
            intended = (s or {}).get(dim, {}).get("intended") if s else (r or {}).get(dim, {}).get("intended")
            reachable = (r or {}).get(dim, {}).get("reachable", False)
            dims[dim] = {"level": level, "intended": bool(intended), "reachable": bool(reachable),
                         "basis": ds.get("basis"), "sure_correct_answers": len(strong),
                         "latest_sure_correct": _iso(last_strong), "turns_at_risk_on": _date(turns),
                         "at_risk_reason": reason}
        questions_due = due_by_concept.get(cid, [])
        future = [q["due"] for qid, q in (schedule.get(cid) or {}).get("questions", {}).items()
                  if qid in sched_ids and q["due"] > now]
        missing = []
        if not bank_count.get(cid):
            missing.append("no reviewed assessment questions in the bank yet (content gap, not a learner weakness)")
        else:
            for dim in CORE:
                d = dims[dim]
                if d["intended"] and d["level"] in ("none", "emerging"):
                    if not d["reachable"]:
                        missing.append(f"{DIMENSION_LABEL[dim]}: cannot be demonstrated yet (not enough reviewed "
                                       "questions; content gap)")
                    else:
                        missing.append(f"{DIMENSION_LABEL[dim]}: needs "
                                       f"{policy['demonstrated_min_distinct_questions'][dim]} distinct, independent "
                                       f"reviewed questions answered correctly and 'sure', at least "
                                       f"{policy['demonstrated_min_spacing_hours']} h apart")
                elif d["intended"] and d["level"] == "at_risk":
                    missing.append(f"{DIMENSION_LABEL[dim]}: new sure-correct evidence on a question you have not "
                                   "just seen (at risk)")
        sup = support.get(cid, {})
        if not bank_count.get(cid):
            cstate = "no_content"
        elif s is None and cid not in weak["started"]:
            cstate = "insufficient_data"
        else:
            cstate = "available"
        concepts[cid] = {
            **c, "state": cstate, "reviewed_questions": bank_count.get(cid, 0),
            "practised": cid in weak["started"], "lesson_studied": cid in studied,
            "supported": sup.get("status") == "supported", "distinct_sure_correct": sup.get("distinct_sure_correct", 0),
            "stage": (s or {}).get("stage"), "intended_dimensions": list((s or {}).get("intended_dimensions")
                                                                          or (r or {}).get("intended_dimensions", [])),
            "intended_demonstrated": bool((s or {}).get("intended_demonstrated")),
            "dimensions": dims, "retention": ((s or {}).get("retention") or {}).get("level", "none"),
            "pbq": ((s or {}).get("pbq") or {}).get("level", "none"),
            "calibration": ((s or {}).get("calibration") or {}).get("level", "insufficient"),
            "misconception_signals": len((s or {}).get("misconception_signals") or []),
            "weak": cid in weak["weak"], "weak_reasons": weak_reasons(cid, weak) if cid in weak["weak"] else [],
            "at_risk": cid in weak["at_risk"],
            "due_now": len(questions_due),
            "days_overdue": max(((now - d).days for d in questions_due), default=0),
            "next_review_at": _iso(min(future)) if future else None,
            "latest_valid_evidence_at": _iso(latest_concept.get(cid)),
            "missing_evidence": missing,
            "explanation": mastery.explain(cid, s) if s else f"{cid}: no mastery evidence yet",
        }

    def rollup(ids):
        out = {}
        for dim in CORE + ("retention", "pbq"):
            levels = Counter()
            intended = 0
            for cid in ids:
                c = concepts[cid]
                if dim in CORE:
                    levels[c["dimensions"][dim]["level"]] += 1
                    intended += c["dimensions"][dim]["intended"]
                else:
                    levels[c[dim]] += 1
            out[dim] = {"demonstrated": levels.get("demonstrated", 0), "at_risk": levels.get("at_risk", 0),
                        "emerging": levels.get("emerging", 0), "attempted": levels.get("attempted", 0),
                        "none": levels.get("none", 0),
                        **({"intended": intended} if dim in CORE else {})}
        return out

    # ---- objectives
    cov_state, cov_summary, cov_error = "available", {}, None
    try:
        matrix = coverage.load_matrix() if matrix is None else matrix
        problems = coverage.validate_matrix(matrix, blueprint)
        if problems:
            raise ValueError("; ".join(problems[:3]))
        cov_summary = coverage.summarize(coverage.item_status(matrix, questions, history=study, context=ctx))
    except (OSError, ValueError, KeyError) as exc:
        cov_state, cov_error = "withheld_error", f"Official-item coverage is unavailable ({exc})."
    objectives = []
    for o in report["objectives"]:
        oid = o["objective_id"]
        ids = [cid for cid in blueprint[oid]["concepts"] if cid in info]
        cs = [concepts[c] for c in ids]
        if not o["concepts_with_questions"]:
            ostate = "no_content"
        elif not any(c["practised"] for c in cs) and not o["attempts"]:
            ostate = "insufficient_data"
        else:
            ostate = "available"
        objectives.append({
            "objective_id": oid, "domain": o["domain"], "title": o["title"], "state": ostate,
            "practice_status": o["status"], "concepts": len(ids),
            "concepts_with_questions": o["concepts_with_questions"],
            "practised": sum(c["practised"] for c in cs), "lesson_studied": sum(c["lesson_studied"] for c in cs),
            "supported": o["supported_concepts"],
            "demonstrated": sum(c["intended_demonstrated"] for c in cs),
            "any_dimension_demonstrated": sum(c["stage"] is not None for c in cs),
            "weak": sum(c["weak"] for c in cs), "at_risk": sum(c["at_risk"] for c in cs),
            "due_now": sum(c["due_now"] for c in cs),
            "practice_attempts": o["attempts"], "practice_accuracy": (round(o["accuracy"], 1)
                                                                     if o["accuracy"] is not None else None),
            "official_items": cov_summary.get(oid), "latest_valid_evidence_at": _iso(latest_valid.get(oid)),
            "evidence_age_days": (now - latest_valid[oid]).days if oid in latest_valid else None,
            "dimensions": rollup(ids), "concept_ids": ids})

    # ---- reviews
    reviews = {"state": "available" if schedule else "insufficient_data", "due_now": len(due),
               "most_overdue_days": max(((now - d).days for _, d, _ in due), default=0),
               "next_review_at": _iso(next_review),
               "due": [{"question_id": qid, "concept_id": by_id[qid].concept_id, "objective_id": by_id[qid].objective_id,
                        "due_since": _iso(d), "days_overdue": max(0, (now - d).days)} for qid, d, _ in due]}

    # ---- weak and at-risk
    weak_rows = [{"concept_id": c, "name": info[c]["name"], "objective_id": info[c]["objective_id"],
                  "domain": info[c]["domain"], "reasons": "; ".join(weak_reasons(c, weak))} for c in weak["weak"]]
    at_risk_rows = []
    for c in sorted(weak["at_risk"] & set(info), key=lambda c: (_objective_key(info[c]["objective_id"]), c)):
        for dim in CORE:
            d = concepts[c]["dimensions"][dim]
            if d["level"] == "at_risk":
                at_risk_rows.append({"concept_id": c, "name": info[c]["name"], "dimension": DIMENSION_LABEL[dim],
                                     "reason": d["at_risk_reason"], "latest_sure_correct": d["latest_sure_correct"]})

    # ---- gates, blockers, missing evidence
    gates = [{"gate": g["gate"], "met": g["met"], "detail": g["detail"]} for g in ready["gates"]]
    reach_summary = mastery.reachability_summary(reach)
    blockers = {"learner": [g for g in gates if not g["met"]],
                "content_gaps": {"unreachable_concepts": reach_summary["unreachable_concepts"],
                                 "objectives_without_questions": [o["objective_id"] for o in objectives
                                                                  if o["state"] == "no_content"],
                                 "note": "Content gaps are limits of the question bank, not learner weaknesses."},
                "not_measured": list(ready["not_measured"])}
    missing = _missing_evidence(ready, weights, t)

    # ---- reassessment dates (existing parameters only)
    in_window = timedelta(days=t["evidence_window_days"])
    window_start = now - in_window
    oldest_first = None
    for a in unique:
        v = ctx.verdict(a, use="first_attempt", window_start=window_start)
        if v.eligible:
            stamp = learning.utc_time(a.get("timestamp"))
            oldest_first = stamp if oldest_first is None else min(oldest_first, stamp)
    newest_counted = _parse(counted[-1]["submitted_at"]) if counted else None
    oldest_counted = _parse(counted[0]["submitted_at"]) if counted else None
    reassessment = {
        "next_review_at": _iso(next_review), "reviews_due_now": len(due),
        "demonstrated_turns_at_risk": [{"date": _date(d), "concept_id": c, "dimension": DIMENSION_LABEL[dim]}
                                       for d, c, dim in sorted(upcoming_at_risk)[:20]],
        "newest_qualifying_mock_must_be_repeated_by": _date(newest_counted + timedelta(days=t["last_mock_within_days"]))
        if newest_counted else None,
        "oldest_counted_mock_leaves_window_on": _date(oldest_counted + timedelta(days=t["mock_window_days"]))
        if oldest_counted else None,
        "oldest_counted_first_attempt_leaves_window_on": _date(oldest_first + in_window) if oldest_first else None,
        "parameters": {"at_risk_after_days": policy["at_risk_after_days"],
                       "last_mock_within_days": t["last_mock_within_days"], "mock_window_days": t["mock_window_days"],
                       "evidence_window_days": t["evidence_window_days"],
                       "review_intervals_days": list(learning.INTERVAL_DAYS)},
    }
    latest_mock = max((_parse(m["submitted_at"]) for m in results if m["qualifying"]), default=None)
    candidates = [x for x in (latest_any, latest_pbq, latest_mock) if x is not None]
    freshness = {"generated_at": _iso(now), "latest_valid_answer_at": _iso(latest_any),
                 "latest_valid_pbq_at": _iso(latest_pbq), "latest_qualifying_mock_at": _iso(latest_mock),
                 "latest_valid_evidence_at": _iso(max(candidates)) if candidates else None,
                 "evidence_age_days": (now - max(candidates)).days if candidates else None,
                 "state": "available" if candidates else "insufficient_data"}

    totals = {"concepts": len(info), "practised": sum(c["practised"] for c in concepts.values()),
              "lesson_studied": sum(c["lesson_studied"] for c in concepts.values()),
              "supported": sum(c["supported"] for c in concepts.values()),
              "demonstrated": sum(c["intended_demonstrated"] for c in concepts.values()),
              "any_dimension_demonstrated": sum(c["stage"] is not None for c in concepts.values()),
              "weak": len(weak["weak"]), "at_risk": len(weak["at_risk"] & set(info)),
              "no_content": sum(c["state"] == "no_content" for c in concepts.values())}
    overall = {"verdict": ready["verdict"], "verdict_text": VERDICT_TEXT.get(ready["verdict"], ready["verdict"]),
               "experimental": True, "gates_met": sum(g["met"] for g in gates), "gates_total": len(gates),
               "scope": ready["scope"], "not_measured": list(ready["not_measured"]), "note": STATUS_NOTE,
               "state": "insufficient_data" if ready["verdict"] == "insufficient_evidence" else "available"}

    return {
        "tracker_version": TRACKER_VERSION, "generated_at": now.isoformat(), "read_only": True,
        "overall": overall, "totals": totals, "objectives": objectives, "concepts": concepts,
        "dimensions": {"overall": rollup(list(info)), "by_domain": {
            d: rollup([c for c in info if info[c]["domain"] == d]) for d in sorted(weights)}},
        "reviews": reviews, "weak": {"state": "available" if weak_rows else "insufficient_data", "concepts": weak_rows},
        "at_risk": {"state": "available" if at_risk_rows else "insufficient_data", "rows": at_risk_rows},
        "mocks": mocks_section, "pbqs": pbq_section, "evidence_accounting": accounting,
        "gates": gates, "blockers": blockers, "missing_evidence": missing,
        "next_actions": _next_actions(report, weak_rows, due, missing),
        "reassessment": reassessment, "freshness": freshness,
        "coverage": {"state": cov_state, "error": cov_error},
        "lesson_progress": {"state": "withheld_error" if learning_progress_error else
                            ("available" if studied else "insufficient_data"), "error": learning_progress_error},
        "benchmarks": _benchmark_section(benchmarks, benchmark_error, ready, counted, weights, t),
        "readiness_inputs": {"weak_objectives": ready["weak_objectives"],
                             "untested_objectives": ready["untested_objectives"],
                             "concepts_supported": ready["concepts_supported"]},
        "help": dict(METRIC_HELP),
    }


def _reason_text(code):
    if code.startswith("item_"):
        return "an item is excluded: " + BLOCKER_TEXT.get(code[5:], code[5:])
    return REASON_TEXT.get(code, code)


def _missing_evidence(ready, weights, t):
    """Count shortfalls against the approved readiness THRESHOLDS (have / need), from readiness output only.
    Accuracy shortfalls are reported by the unmet gate itself."""
    mcq, p = ready["mcq"], ready["pbq"]
    rows = []

    def need(gate, have, required, text):
        if have < required:
            rows.append({"gate": gate, "have": have, "need": required, "short_by": required - have, "text": text})
    need("sufficiency", mcq.get("unseen", {}).get("total", 0), t["min_unseen_total"],
         "first attempts on never-seen reviewed questions (last 60 days)")
    for d in sorted(weights):
        need("sufficiency", mcq.get("by_domain", {}).get(d, {}).get("total", 0), t["min_unseen_per_domain"],
             f"first attempts in domain {d}")
    need("mock_exams", ready["mock_exams"]["qualifying_count"], t["min_mocks"], "qualifying fresh timed mock exams")
    need("pbq", p["recent_distinct_pbqs"], t["min_pbqs"], "reviewed PBQ first attempts (last 60 days)")
    need("pbq", p["recent_competencies"], t["min_pbq_competencies"], "distinct PBQ competencies (last 60 days)")
    need("retention", mcq.get("retained", {}).get("total", 0), t["min_retention_attempts"],
         "first attempts on fresh questions 7+ days after a sure-correct answer on the concept")
    need("calibration", mcq.get("sure_answers", 0), t["min_sure_answers"], "first-attempt answers marked 'sure'")
    need("difficulty_mix", mcq.get("by_difficulty", {}).get("hard", {}).get("total", 0), t["min_hard_attempts"],
         "first attempts on hard questions")
    need("independent_concepts", ready["concepts_supported"], t["min_supported_concepts"],
         "concepts with spaced sure-correct evidence on two independent questions")
    return rows


def _next_actions(report, weak_rows, due, missing):
    acts = []
    if due:
        acts.append({"action": f"Clear {len(due)} due spaced review(s), most overdue first", "web": "Spaced Review",
                     "cli": "--review"})
    for w in weak_rows[:5]:
        acts.append({"action": f"Re-study weak concept {w['concept_id']} {w['name']} ({w['reasons']})",
                     "web": "Study, then Adaptive Session", "cli": f"--lesson {w['objective_id']} then "
                                                                     f"--adaptive-session {w['objective_id']}"})
    for o in report["objectives"]:
        if o["status"] == "not_started" and len(acts) < 8:
            acts.append({"action": f"Start objective {o['objective_id']} ({o['questions']} question(s))",
                         "web": "Sequential Learning / Study" if o["has_lesson"] else "Objective Test",
                         "cli": f"--study {o['objective_id']}" if o["has_lesson"]
                         else f"--adaptive-session {o['objective_id']}"})
    gates = {m["gate"] for m in missing}
    if "sufficiency" in gates:
        acts.append({"action": "Answer more never-seen questions across every domain (first attempts, 'sure' only "
                               "when you are)", "web": "Mixed Practice / Domain Test", "cli": "--adaptive-session"})
    if "mock_exams" in gates:
        acts.append({"action": "Take a full timed mock exam on a day you have not just practised the same items",
                     "web": "Mock Exam", "cli": "--mock"})
    if "pbq" in gates:
        acts.append({"action": "Try reviewed PBQs you have not seen, across different competencies",
                     "web": "PBQ Practice", "cli": "--pbq"})
    acts.append({"action": "Protocol criteria 5 and 6 are yours to check: explain distractors on missed items, and "
                           "take an independent third-party practice exam (record its result below)",
                 "web": "Readiness Tracker", "cli": "--benchmark-add"})
    return acts


def _benchmark_section(benchmarks, error, ready, counted, weights, t):
    """Recorded third-party results next to the engine's domain estimates (UNCALIBRATED; no claim either way)."""
    from security_plus_engine import benchmark_log
    if error:
        return {"state": "withheld_error", "error": error, "records": [], "comparison": [],
                "note": benchmark_log.UNCALIBRATED_NOTE}
    records = list((benchmarks or {}).get("records") or [])
    by_domain = ready["mcq"].get("by_domain", {})
    latest_mock = counted[-1] if counted else None
    internal = {}
    for d in sorted(weights):
        b = by_domain.get(d, {})
        n = b.get("total", 0)
        internal[d] = {"first_attempt_percent": b.get("accuracy") if n >= t["min_unseen_per_domain"] else None,
                       "first_attempts": n, "sufficient": n >= t["min_unseen_per_domain"],
                       "latest_counted_mock_percent": ((latest_mock or {}).get("by_domain") or {}).get(d, {})
                       .get("percent") if latest_mock else None}
    comparison = []
    for r in records:
        rows = []
        for d in sorted(weights):
            ext = (r.get("domains") or {}).get(d)
            inn = internal[d]["first_attempt_percent"]
            rows.append({"domain": d, "benchmark_percent": ext, "engine_first_attempt_percent": inn,
                         "engine_first_attempts": internal[d]["first_attempts"],
                         "engine_latest_counted_mock_percent": internal[d]["latest_counted_mock_percent"],
                         "difference_points": round(ext - inn, 1) if ext is not None and inn is not None else None,
                         "comparable": ext is not None and inn is not None})
        comparison.append({"benchmark_id": r["benchmark_id"], "provider": r["provider"], "taken_on": r["taken_on"],
                           "score_percent": r["score_percent"], "domains": rows})
    return {"state": "available" if records else "insufficient_data", "error": None, "records": records,
            "invalid_rows": (benchmarks or {}).get("invalid", 0), "internal": internal, "comparison": comparison,
            "note": benchmark_log.UNCALIBRATED_NOTE, "content_note": benchmark_log.CONTENT_NOTE,
            "no_results_note": None if records else
            "No external results recorded yet: protocol criterion 6 (independent, unfamiliar questions) is not "
            "measured, and the tracker makes no claim about it."}


# --------------------------------------------------------------------------- entry points (read-only)

def tracker_for_data_dir(questions, directory=None, *, now=None, **kw) -> dict:
    """CLI entry point: the data dir's study, PBQ, mock, ledger files, open test-session showings, guided-study
    progress and benchmark log (read only). A malformed evidence file raises HistoryFormatError (fail closed)."""
    from security_plus_engine import benchmark_log, evidence, history as hist, workflow
    now = now or datetime.now(timezone.utc)
    base = Path(directory) if directory is not None else hist.data_dir()
    study = hist.load_history(base / "study_history.json")
    pbqh = hist.load_history(base / "pbq_history.json")
    mocks = hist.load_history(base / "mock_exam_history.json")
    ledger = hist.load_history(base / evidence.LEDGER_NAME)
    showings = evidence.open_session_showings(base)
    lp, lp_err = _read_learning_progress(base / "learning_progress.json", workflow)
    bm, bm_err = _read_benchmarks(benchmark_log.benchmark_path(base), benchmark_log)
    return build_tracker(questions, study, pbqh, mocks, ledger, now=now, session_showings=showings,
                         learning_progress=lp, learning_progress_error=lp_err, benchmarks=bm, benchmark_error=bm_err,
                         **kw)


def _read_learning_progress(path, workflow):
    try:
        return workflow.load_progress(path), None
    except (ValueError, OSError) as exc:
        return None, f"Guided-study progress could not be read ({exc}); lesson progress is not shown."


def _read_benchmarks(path, benchmark_log):
    try:
        return benchmark_log.load_benchmarks(path), None
    except (ValueError, OSError) as exc:
        return None, f"The benchmark log could not be read ({exc}); it was left untouched."


def render_tracker(tr) -> str:
    """Plain-text tracker for the CLI."""
    o = tr["overall"]
    out = ["=== Readiness Tracker (read-only; EXPERIMENTAL engine heuristics) ===",
           f"Overall status: {o['verdict_text']} [{o['verdict']}]; gates met {o['gates_met']}/{o['gates_total']}.",
           o["note"], f"Generated {tr['freshness']['generated_at']} UTC; latest valid evidence "
                      f"{tr['freshness']['latest_valid_evidence_at'] or 'none yet'}.", ""]
    tt = tr["totals"]
    out.append(f"Concepts: {tt['concepts']}; practised {tt['practised']}; lesson studied {tt['lesson_studied']}; "
               f"supported {tt['supported']}; demonstrated (all intended dimensions) {tt['demonstrated']}; weak "
               f"{tt['weak']}; at risk {tt['at_risk']}; no reviewed questions {tt['no_content']}.")
    out += ["", "Obj  State              Practised  Studied  Supported  Demonstrated  Weak  AtRisk  Due  Last evidence"]
    for ob in tr["objectives"]:
        out.append(f"{ob['objective_id']:<4} {ob['state']:<18} {ob['practised']:>4}/{ob['concepts']:<4} "
                   f"{ob['lesson_studied']:>7}  {ob['supported']:>9}  {ob['demonstrated']:>12}  {ob['weak']:>4}  "
                   f"{ob['at_risk']:>6}  {ob['due_now']:>3}  {ob['latest_valid_evidence_at'] or '-'}")
    d = tr["dimensions"]["overall"]
    out += ["", "Retained mastery per dimension (concepts: demonstrated / at risk / emerging / none):"]
    for dim in CORE:
        out.append(f"  {DIMENSION_LABEL[dim]}: {d[dim]['demonstrated']} / {d[dim]['at_risk']} / {d[dim]['emerging']} / "
                   f"{d[dim]['none']} (intended for {d[dim]['intended']})")
    out.append(f"  Retention: {d['retention']['demonstrated']} demonstrated, {d['retention']['at_risk']} at risk; "
               f"PBQ: {d['pbq']['demonstrated']} demonstrated")
    a = tr["evidence_accounting"]["mcq"]
    out += ["", f"Attempts vs valid evidence: {a['attempts']} answers recorded; {a['eligible']} valid "
                f"({a['positive_evidence']} sure-correct, {a['negative_evidence']} wrong, {a['correct_not_sure']} "
                f"correct but not sure: never positive); {a['excluded_total']} excluded"
            + (": " + ", ".join(f"{k} {v}" for k, v in a["excluded"].items()) if a["excluded"] else ".")]
    r = tr["reviews"]
    out.append(f"Spaced review: {r['due_now']} due now (most overdue {r['most_overdue_days']} day(s)); next review "
               f"{r['next_review_at'] or 'none scheduled'}.")
    if tr["weak"]["concepts"]:
        out.append("Weak concepts: " + "; ".join(f"{w['concept_id']} ({w['reasons']})" for w in tr["weak"]["concepts"][:10]))
    m = tr["mocks"]
    out += ["", f"Mock exams: {len(m['results'])} recorded, {m['qualifying']} qualifying (need {m['needed']})."]
    for row in m["results"]:
        out.append(f"  {row['day']}: {row['percent']}% (never-seen {row['never_seen_percent']}%) "
                   + ("QUALIFYING" + (" (counted)" if row["counted"] else "") if row["qualifying"]
                      else "not counted: " + "; ".join(row["reasons_text"])))
    p = tr["pbqs"]
    out.append(f"PBQs: {p['distinct']} first attempts ({p['recent_distinct']} in the last 60 days from "
               f"{p['recent_competencies']} competencies).")
    out += ["", "Blockers (readiness gates not met):"]
    out += [f"  - {g['gate']}: {g['detail']}" for g in tr["blockers"]["learner"]] or ["  none"]
    if tr["missing_evidence"]:
        out.append("Missing evidence:")
        out += [f"  - {x['text']}: {x['have']} of {x['need']}" for x in tr["missing_evidence"]]
    gaps = tr["blockers"]["content_gaps"]
    out.append(f"Content gaps (not your weakness): {len(gaps['unreachable_concepts'])} concept(s) cannot be "
               f"demonstrated with the current reviewed bank.")
    rs = tr["reassessment"]
    out += ["", "Reassessment dates:", f"  next review: {rs['next_review_at'] or '-'}",
            f"  newest qualifying mock must be repeated by: {rs['newest_qualifying_mock_must_be_repeated_by'] or '-'}",
            f"  oldest counted mock leaves the window on: {rs['oldest_counted_mock_leaves_window_on'] or '-'}",
            f"  oldest counted first attempt leaves the window on: "
            f"{rs['oldest_counted_first_attempt_leaves_window_on'] or '-'}"]
    out += [f"  {x['date']}: {x['concept_id']} {x['dimension']} turns at risk without new evidence"
            for x in rs["demonstrated_turns_at_risk"][:5]]
    out += ["", "Next actions:"] + [f"  {i}. {x['action']} (web: {x['web']}; CLI: {x['cli']})"
                                    for i, x in enumerate(tr["next_actions"], 1)]
    b = tr["benchmarks"]
    out += ["", "External benchmarks (your records):"]
    if b["state"] == "withheld_error":
        out.append(f"  {b['error']}")
    elif not b["records"]:
        out.append(f"  {b['no_results_note']}")
    else:
        for c in b["comparison"]:
            out.append(f"  {c['taken_on']} {c['provider']}: {c['score_percent']}%")
            for row in c["domains"]:
                if row["benchmark_percent"] is not None:
                    out.append(f"    domain {row['domain']}: recorded {row['benchmark_percent']}%; engine first-attempt "
                               f"{row['engine_first_attempt_percent'] if row['engine_first_attempt_percent'] is not None else 'insufficient data'}"
                               + (f" (difference {row['difference_points']:+} points)" if row["comparable"] else ""))
    out.append(f"  {b['note']}")
    return "\n".join(out)
