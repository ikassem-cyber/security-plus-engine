"""Read-only readiness and mastery evidence report (never writes history).

Separates: unseen (first attempt) vs repeated; recognition (direct MCQ) vs application
(scenario); recent vs retained (correct again after a gap); MCQ vs PBQ; confidence
calibration; and guessing (correct but marked guess/unsure) vs demonstrated understanding.
Misconceptions are never diagnosed from a single wrong answer: only repeated patterns are
listed, as candidates for review.

Readiness thresholds are this engine's heuristics, not CompTIA criteria, and the verdict
is never more than "evidence consistent with readiness". The whole report is EXPERIMENTAL: it has not been validated
against real exam outcomes.

Evidence rules (Phase 3 B3, after the Phase 2 audit showed inflation paths):
  * accuracy gates use FIRST attempts and count a first attempt as correct only when it was answered "sure";
  * retention uses FRESH questions: a first attempt on a concept that had a sure-correct answer >= 7 days earlier
    (re-answering the same, already revealed item is memorisation, not retention);
  * calibration uses first attempts only;
  * mock gate: only full-length mocks (>= exam max questions) whose MCQs are all validated items count, and the last
    two QUALIFYING mocks must each pass and fall on different days;
  * PBQ gate: first attempts on reviewed PBQs with a valid fraction; a first attempt not answered "sure" scores 0;
  * independent evidence: >= min_supported_concepts concepts with spaced sure-correct evidence on 2 questions.

Mastery-repair readiness fixes (2026-11-08, independent review docs/completion/mastery-repair/review-readiness.md,
targets from docs/completion/exam-readiness-protocol.md):
  * RM-01 a mock counts only when its freshness is recomputed from study, PBQ and earlier mock history at started_at:
    <= 20% of its MCQs seen in the previous 14 days AND >= mock_min_fresh_items never-seen MCQs; the unseen score is
    recomputed over those fresh items (never the stored unseen.percent from a small denominator);
  * RM-02 per-domain floor >= 80% over the counted mocks (domains with < 8 items on a form are pooled), from items;
  * RM-03 recency: mocks count only from the last mock_window_days with the newest within last_mock_within_days;
    first attempts, calibration, retention and PBQ first attempts only from the last evidence_window_days;
  * RM-04 >= 3 counted mocks, mean >= 85%, each >= 80%; RM-05 PBQs: >= 8 first attempts from >= 6 competencies,
    'sure'-weighted mean >= 85%; RM-06 a PBQ first served in a mock has its first attempt THERE (mock score);
  * RM-07 the top verdict is TOP_VERDICT ("bank targets met; external criteria not verified"): the report measures
    performance on this question bank only, and protocol criteria 5 (explaining distractors) and 6 (independent
    external questions) are never measured, so it never says "exam-ready";
  * RM-08 difficulty mix: medium/hard share of first attempts and their accuracy, plus a hard-tier minimum;
  * RM-09 a mock where > 15% of correct MCQs were guesses is flagged; RM-10 over-time mocks never count;
    RM-11 mock percentages are recomputed from items and a mock whose stored summary disagrees never counts;
  * FA-04 (final audit) a mock where more than half of the answered MCQs were marked "guess" never counts;
  * RM-12 retired items are excluded here (attempts on them and mocks containing them), so CLI and web agree.

Codex audit fixes (2026-11-08):
  * CX-3 attempts on a retired item or on a version older than an evidence-invalidating revision
    (data/content_revisions.json) are EXPOSURE only, exactly as in mastery (evidence.evidence_blocker);
  * CX-4 exposure is tracked independently of eligibility: ANY attempt (provisional, unreviewed, retired,
    superseded), every mock item and every exposure-ledger row marks an item as seen, so a revealed item never
    later counts as an unseen first attempt;
  * CX-6 the application/recognition split uses the shared accessor (evidence.applied_claim_level: the reviewed
    evidence level, else the flagged label fallback capped by the text heuristic; counts in
    mcq["cognitive_level_basis"]), the same reviewed levels mastery uses;
  * CX-7 the exposure ledger (items shown in abandoned or unfinished mocks) feeds mock freshness and unseen tracking.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from security_plus_engine import evidence
from security_plus_engine.history import clean_history
from security_plus_engine.learning import canonical_attempts, learning_state, utc_time

RETENTION_GAP = timedelta(days=7)
RECENT_WINDOW = timedelta(days=14)
THRESHOLDS = {
    "min_unseen_total": 150, "min_unseen_per_domain": 15,
    "unseen_weighted_accuracy": 80.0, "unseen_domain_floor": 70.0,
    "application_accuracy": 75.0, "min_retention_attempts": 30, "retention_accuracy": 75.0,
    "min_sure_answers": 30, "max_sure_wrong_rate": 10.0,
    "min_pbqs": 5, "pbq_mean": 70.0, "min_mock_days": 2, "mock_percent": 80.0, "mock_unseen_percent": 75.0,
    "min_mock_items": 90, "min_supported_concepts": 30,
    # mastery-repair readiness fixes (RM-01..RM-11, 2026-11-08)
    "min_mocks": 3, "mock_mean_percent": 85.0, "mock_exposure_window_days": 14, "mock_max_recent_seen_share": 20.0,
    "mock_min_fresh_items": 72, "mock_domain_floor": 80.0, "mock_domain_pool_below_items": 8,
    "mock_window_days": 30, "last_mock_within_days": 14, "evidence_window_days": 60,
    "min_pbq_competencies": 6, "min_harder_share": 40.0, "harder_accuracy": 75.0, "min_hard_attempts": 10,
    "hard_accuracy": 70.0, "mock_guess_flag_share": 15.0, "mock_time_tolerance_minutes": 1.0,
    "mock_summary_tolerance": 1.0,
    # final audit FA-04 (2026-11-08): a mock on which MORE than half of the answered MCQs were marked "guess" never
    # counts (rejected "guess_majority"); RM-09 still only flags a mock with > 15% guessed correct MCQs.
    "mock_max_guess_share": 50.0,
}
THRESHOLDS["min_pbqs"] = 8  # RM-05 (was 5)
THRESHOLDS["pbq_mean"] = 85.0  # RM-05 (was 70)
TOP_VERDICT = "bank_targets_met_external_criteria_not_verified"  # RM-07: never "ready"
PROTOCOL = "docs/completion/exam-readiness-protocol.md"
SCOPE_NOTE = ("This measures performance on this engine's question bank, not exam readiness. Protocol criteria 5 "
              "(explaining why each distractor is wrong) and 6 (strong results on unfamiliar, independently sourced "
              f"questions) are NOT measured; complete them yourself before booking ({PROTOCOL}). The best possible "
              "result here is 'bank targets met; external criteria not verified'.")
NOT_MEASURED = ["5: explain why distractors are wrong (20 missed/hard items, self-graded)",
                "6: >= 85% on an unfamiliar, independently sourced practice set (never imported into this bank)"]


def _pct(correct, total):
    return round(100 * correct / total, 1) if total else None


def _bucket():
    return {"correct": 0, "total": 0}


def _add(bucket, ok):
    bucket["total"] += 1
    bucket["correct"] += bool(ok)


def _finish(bucket):
    return {**bucket, "accuracy": _pct(bucket["correct"], bucket["total"])}


VALIDATED = {"independent_agent_reviewed", "human_verified"}


def validated_attempts(questions, history, revisions=None, exposures=None, now=None):
    """Attempts that may count as readiness evidence: on a validated, non-retired bank assessment question, not marked
    provisional, and not on a superseded version (CX-3), decided by the shared evidence.attempt_verdict. Older
    records on unreviewed bank items (no provisional flag) are excluded too, so every readiness measure agrees.
    With `exposures` ({item_id: times}, every showing) the FA-03 revealed-repeat rule applies as well (use
    "evidence"): a sure-correct answer just after a previous showing of the same item is exposure only."""
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    by_id = {q.question_id: q for q in questions if getattr(q, "purpose", "assessment") == "assessment"}
    use = "status" if exposures is None else "evidence"
    # round 12a (K4): the shared consumer context (the caller's exposures, the units); round 14 (B1/B3): the
    # ACCEPTED records only (de-duplicated, canonical order)
    ctx = evidence.consumer_context(questions, [a for a in history if isinstance(a, dict)], extra=exposures, now=now,
                                    revisions=revisions)
    units = ctx.unit_index if exposures is not None else None  # MV-01
    return [a for a in ctx.accepted_study
            if a["question_id"] in by_id
            and ctx.judge(by_id[a["question_id"]], a, use=use, exposures=exposures, now=now,
                          units=units).blocker is None]  # round 11 (C4)


def _times(value):
    """An exposure value as a sorted list of times (accepts one datetime or an iterable of them)."""
    if value is None:
        return []
    if isinstance(value, datetime):
        return [value]
    return sorted(t for t in value if t is not None)


def mcq_evidence(questions, history, now, compatibility=None, exposures=None, window_start=None, revisions=None):
    """`exposures` {question_id: time or [times]} marks items already seen elsewhere (mock exams, the exposure
    ledger): a study attempt after an exposure is a repeat, never an unseen first attempt (Phase 3 B3 review). CX-4:
    every attempt in `history` is an exposure too, eligible or not (provisional, unreviewed, retired, superseded).
    `window_start` (RM-03): a first attempt before it still makes the item seen, but counts in no gate bucket
    (unseen, domains, objectives, application/recognition, difficulty, calibration, retention); it is counted as
    `stale_first_attempts`."""
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    # CYC8-01: ONE exposure object (evidence.Exposures): the history's own showings merged with `exposures` keeping its
    # tags (own-showing exemptions) and its TAINT (showings at an unknown time); never a timestamp-only copy.
    # Round 12a (K4): built by the shared consumer context, which also owns the units. Round 14 (B1/B3): only its
    # ACCEPTED records are read (CDX1-09 de-duplication included); a rejected record is a bare showing in `seen`
    ctx = evidence.consumer_context(questions, history, extra=exposures, now=now, revisions=revisions,
                                    compatibility=compatibility)
    history = ctx.accepted_study
    seen = ctx.exposures
    by_id = {q.question_id: q for q in questions}
    unit_index = ctx.unit_index  # MV-01: retention seeds follow the unit-level revealed-repeat rule
    valid = {q.concept_id for q in questions}
    rows = []
    for index, cid, attempt in canonical_attempts(history, valid, compatibility):
        stamp = utc_time(attempt.get("timestamp"))
        q = by_id.get(attempt.get("question_id"))
        if stamp is None or stamp > now or q is None or q.purpose != "assessment":
            continue
        # Readiness counts only validated content: provisional/unreviewed practice never inflates it. One shared
        # verdict (use "first_attempt"): status blockers drop the attempt; "prior_exposure" = a repeat; "stale" = a
        # first attempt before the evidence window.
        verdict = ctx.judge(q, attempt, use="first_attempt", exposures=seen, now=now, window_start=window_start,
                            compatibility=compatibility, units=unit_index)  # CYC10-01: the unit-wide rule, as mastery
        if verdict.blocker in evidence.STATUS_BLOCKERS:
            continue  # provisional, unreviewed, retired or superseded: exposure only (still in `seen`)
        rows.append((stamp, index, q, attempt, verdict))
    rows.sort(key=lambda r: (r[0], r[1]))
    last = {}
    buckets = defaultdict(_bucket)
    domains, objectives = defaultdict(_bucket), defaultdict(_bucket)
    calibration = defaultdict(_bucket)
    calibration_first = defaultdict(_bucket)
    wrong_choices = defaultdict(list)
    sure_wrong_by_concept = defaultdict(int)
    lucky = 0
    concept_strong = defaultdict(list)  # concept -> times of sure-correct answers (any item)
    difficulty = defaultdict(_bucket)
    level_basis = defaultdict(int)
    for stamp, _, q, attempt, verdict in rows:
        ok = verdict.correct is True  # CYC7-02: re-derived by the shared verdict, never the stored flag
        confidence = attempt.get("confidence") if attempt.get("confidence") in {"sure", "unsure", "guess"} else "unknown"
        sure_ok = ok and confidence == "sure"
        # CX-4: shown before in ANY way (ineligible attempt, mock, ledger) = a repeat (verdict "prior_exposure")
        # round 11 (C3, X2): the previous NON-OWN exposure (its own Adaptive showing is not "previous"); round 12a
        # (CYC12-06, K4): of the whole UNIT, as the verdict measures it, from the shared context
        previous = ctx.unit_previous_exposure(q.question_id, stamp, attempt) \
            if verdict.blocker == "prior_exposure" else None
        if verdict.blocker == "stale":
            buckets["stale_first_attempts"]["total"] += 1
        elif verdict.eligible:
            _add(buckets["unseen"], ok)
            # RM-08: difficulty mix of confident first attempts (foundational counts as easy)
            tier = {"foundational": "easy"}.get(q.difficulty, q.difficulty)
            _add(difficulty[tier], sure_ok)
            if tier in {"medium", "hard"}:
                _add(buckets["harder"], sure_ok)
            _add(buckets["unseen_sure"], sure_ok)
            _add(domains[q.domain], sure_ok)  # gates: a guessed or unsure correct first attempt is not evidence
            _add(objectives[q.objective_id], sure_ok)
            # CX-6: the shared cognitive-level accessor (reviewed level, else flagged label fallback), as mastery
            level, basis = _level(q)
            level_basis[basis] += 1
            _add(buckets["application" if level in {"application", "advanced"} else "recognition"], sure_ok)
            _add(calibration_first[confidence], ok)
            # Retention on a FRESH item: the concept had a sure-correct answer at least RETENTION_GAP earlier.
            if any(stamp - t >= RETENTION_GAP for t in concept_strong[q.concept_id]):
                _add(buckets["retained"], sure_ok)
        else:
            _add(buckets["repeated"], ok)
            if previous is not None and stamp - previous >= RETENTION_GAP:  # CYC10-01: a unit reveal has none
                _add(buckets["repeated_after_gap"], ok)  # reported only: same-item repeats can be memorised
        # CDX1-06: only a sure-correct answer that IS evidence (attempt_verdict use "evidence": not a revealed
        # repeat) can seed a later retention credit
        # CDX2-01: ...and only inside the RM-03 evidence window (a stale answer seeds nothing)
        if sure_ok and ctx.judge(q, attempt, use="evidence", exposures=seen, now=now, window_start=window_start,
                                 compatibility=compatibility, units=unit_index).eligible:
            concept_strong[q.concept_id].append(stamp)
        if now - stamp <= RECENT_WINDOW:
            _add(buckets["recent"], ok)
        _add(calibration[confidence], ok)
        if ok and confidence in {"guess", "unsure"}:
            lucky += 1
        if not ok:
            wrong_choices[q.question_id].append(attempt.get("answer"))
            if confidence == "sure":
                sure_wrong_by_concept[q.concept_id] += 1
        last[q.question_id] = stamp
    candidates = []
    for qid, answers in sorted(wrong_choices.items()):
        repeats = [a for a in set(answers) if a is not None and answers.count(a) >= 2]
        for answer in repeats:
            q = by_id[qid]
            candidates.append({"type": "same_wrong_option_repeated", "question_id": qid, "concept_id": q.concept_id,
                               "option": answer, "option_text": q.options[answer - 1] if 1 <= answer <= 4 else None,
                               "times": answers.count(answer)})
    for cid, count in sorted(sure_wrong_by_concept.items()):
        if count >= 2:
            candidates.append({"type": "confident_errors_in_concept", "concept_id": cid, "times": count})
    sure = calibration_first.get("sure", _bucket())
    return {
        **{k: _finish(v) for k, v in buckets.items()},
        "by_domain": {k: _finish(v) for k, v in sorted(domains.items())},
        "by_objective": {k: _finish(v) for k, v in sorted(objectives.items())},
        "by_difficulty": {k: _finish(v) for k, v in sorted(difficulty.items())},
        "calibration": {k: _finish(v) for k, v in sorted(calibration.items())},
        "calibration_first_attempts": {k: _finish(v) for k, v in sorted(calibration_first.items())},
        "sure_wrong_rate": _pct(sure["total"] - sure["correct"], sure["total"]),  # first attempts only
        "sure_answers": sure["total"],
        "correct_but_not_sure": lucky,
        "misconception_candidates": candidates,
        "cognitive_level_basis": dict(level_basis),  # CX-6: first attempts classified by reviewed level vs fallback
    }


def _reviewed_pbq_ids():
    return set(_reviewed_pbq_competencies())


def _reviewed_pbq_competencies():
    """{pbq_id: competency} for reviewed bundled PBQs (RM-05 variety)."""
    from security_plus_engine import pbq as pbq_engine
    return {p["pbq_id"]: p.get("competency") or p["pbq_id"] for p in pbq_engine.load_pbqs()
            if (p.get("content_review") or {}).get("status", "agent_draft") in VALIDATED}


def pbq_mock_attempts(mock_history, now):
    """RM-06: PBQs served inside past mocks, as attempt-like records (fraction = points/max of the mock item, 0 when
    unscorable; the learner saw the scenario and its score there, so this IS the first attempt)."""
    out = []
    for r in mock_history:
        t = utc_time(r.get("submitted_at")) if isinstance(r, dict) else None
        if t is None or t > now or not isinstance(r.get("items"), list):
            continue
        for it in r["items"]:
            if isinstance(it, dict) and it.get("kind") == "pbq" and isinstance(it.get("id"), str):
                frac = it["points"] / it["max"] if _num(it.get("points"), 0, float("inf")) \
                    and _num(it.get("max"), 1e-9, float("inf")) and it["points"] <= it["max"] else 0.0
                start = utc_time(r.get("started_at")) or t
                # CYC7-01: shown at the sitting start (version check), answered by `answered_at` (the item's own
                # time, else the submission): a showing in another mode in between means no first attempt is left
                answered = utc_time(it.get("answered_at")) or t
                out.append({"record_type": "pbq_attempt", "pbq_id": it["id"], "fraction": frac,
                            "confidence": it.get("confidence"), "timestamp": t.isoformat(), "mode": "mock",
                            "shown_at": start.isoformat(), "sitting": start.isoformat(),
                            "answered_at": answered.isoformat(),
                            **({"content_fingerprint": it["content_fingerprint"]}
                               if isinstance(it.get("content_fingerprint"), str) else {}),  # MODES7-02
                            "provisional": bool(it.get("provisional") or r.get("provisional"))})
    return out


def _pbq_catalog(reviewed_ids=None):
    """{pbq_id: item} for evidence.attempt_verdict: the bundled PBQs, or (legacy `reviewed_ids` argument) reviewed
    stand-ins for exactly those IDs."""
    if reviewed_ids is not None:
        return {pid: {"pbq_id": pid, "content_review": {"status": "independent_agent_reviewed"}} for pid in reviewed_ids}
    from security_plus_engine import pbq as pbq_engine
    return {p["pbq_id"]: p for p in pbq_engine.load_pbqs()}


def pbq_evidence(pbq_history, now, reviewed_ids=None, mock_history=(), competencies=None, window_start=None,
                 exposures=None, catalog=None, revisions=None):
    """First attempt per reviewed PBQ (repeats can be memorised), including PBQs first served in a mock (RM-06).
    Malformed records (no pbq_id, fraction outside 0..1) are ignored. `confident_mean` scores a first attempt not
    answered "sure" as 0. The gate uses the `recent_*` values: first attempts at or after `window_start` (RM-03),
    with `recent_competencies` distinct competencies (RM-05).

    CDX0-05: eligibility is evidence.attempt_verdict (use "first_attempt"). `exposures` ({item_id: times}: study,
    PBQ and mock history plus the exposure ledger) marks every showing; a PBQ shown in ANY mode before its first
    recorded attempt (an abandoned mock, a ledger row) has no first attempt left and never counts. A mock-served PBQ
    is judged at its sitting's start, so the sitting's own showings are not "prior". Retired, unreviewed and
    superseded PBQs never count."""
    catalog = _pbq_catalog(reviewed_ids) if catalog is None else catalog
    if competencies is None:
        competencies = {pid: p.get("competency") or pid for pid, p in catalog.items() if evidence.pbq_reviewed(p)} \
            if reviewed_ids is None else {}
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    # round 12a (K4) / round 14 (B1/B3): the shared context accepts the PBQ records once (schema against `catalog`,
    # time, identity groups: two payloads for one PBQ at one instant reject both, in any order); only ACCEPTED
    # records are first-attempt candidates and a rejected one is a bare showing in `seen` (N3)
    ctx = evidence.consumer_context((), (), [r for r in pbq_history if isinstance(r, dict)], mock_history,
                                    extra=exposures, now=now, revisions=revisions, pbqs=list(catalog.values()))
    seen = ctx.exposures

    def valid(r):
        f = r.get("fraction")
        return (r.get("record_type") == "pbq_attempt" and isinstance(f, (int, float)) and not isinstance(f, bool)
                and 0 <= f <= 1 and (utc_time(r.get("timestamp")) or now + timedelta(1)) <= now)
    practice = [r for r in ctx.accepted_pbq if valid(r)]  # CDX1-09 de-duplication included
    # round 13 (owner Q7, CYC12-01): the PBQ's ORIGINAL RESPONSE RECORD is the single authoritative source, mocks
    # included: a mock-served PBQ's first attempt is its native PBQ row (mode "mock_exam", written by the mock submit
    # from the learner's responses). The mock record's PBQ points are derived, never a first attempt of their own; a
    # mock PBQ without its native row is unverifiable and stays an exposure only (the mock sitting is in `seen`). The
    # old tie-break that preferred the reconstructed mock record at the same shown_at is gone (Q7).
    first = {}
    # round 14 (B2): the first attempt is the EARLIEST shown accepted record, ties broken by the canonical payload
    # (never the input position or the mode string); accepted records at one instant are exact copies only
    for r in sorted(practice, key=lambda r: (utc_time(r.get("shown_at")) or utc_time(r["timestamp"]),
                                             evidence._canon(r))):
        if r["pbq_id"] in first:
            continue
        first[r["pbq_id"]] = r if ctx.judge(catalog.get(r["pbq_id"]), r, kind="pbq", use="first_attempt",
                                            exposures=seen, now=now, shown_at=utc_time(r.get("shown_at"))
                                            ).eligible else None
    blocked = sum(r is None for r in first.values())
    first = {pid: r for pid, r in first.items() if r is not None}
    practice = [r for r in practice if evidence.pbq_reviewed(catalog.get(r["pbq_id"]))]
    fractions = [r["fraction"] for r in first.values()]
    confident = [r["fraction"] if r.get("confidence") == "sure" else 0.0 for r in first.values()]
    recent = [r for r in first.values() if window_start is None or utc_time(r["timestamp"]) >= window_start]
    recent_conf = [r["fraction"] if r.get("confidence") == "sure" else 0.0 for r in recent]
    return {"attempts": len(practice), "distinct_pbqs": len(first),
            "first_attempt_mean": round(100 * sum(fractions) / len(fractions), 1) if fractions else None,
            "confident_mean": round(100 * sum(confident) / len(confident), 1) if confident else None,
            "first_seen_in_mock": sum(r.get("mode") in {"mock", "mock_exam"} for r in first.values()),
            "recent_distinct_pbqs": len(recent),
            "recent_confident_mean": round(100 * sum(recent_conf) / len(recent_conf), 1) if recent_conf else None,
            "recent_competencies": len({competencies.get(r["pbq_id"], r["pbq_id"]) for r in recent}),
            "by_pbq": {pid: round(100 * r["fraction"], 1) for pid, r in sorted(first.items())},
            "recent_ids": sorted(r["pbq_id"] for r in recent),
            "not_first_attempts": blocked}


def mock_exposures(mock_history, now):
    """{question_id: earliest mock submission time} for MCQs served in well-formed past mocks."""
    seen = {}
    for r in mock_history:
        t = utc_time(r.get("submitted_at")) if isinstance(r, dict) else None
        if t is None or t > now or not isinstance(r.get("items"), list):
            continue
        for it in r["items"]:
            if isinstance(it, dict) and it.get("kind") == "mcq" and isinstance(it.get("id"), str):
                seen[it["id"]] = min(seen.get(it["id"], t), t)
    return seen


def _demand(q):
    """Heuristic text demand (assessment_demand), kept for reports only; readiness gates use _level (CX-6)."""
    from security_plus_engine import assessment_demand
    return assessment_demand.classify(q)[0]


def _level(q):
    """(level, basis) from evidence.applied_claim_level (reviewed level; a label fallback is capped by the text
    heuristic so labels alone never satisfy the application gate); no level mapping = ("unclassified", ...)."""
    try:
        return evidence.applied_claim_level(q)
    except (ValueError, KeyError):
        return "unclassified", "unclassified"


def _num(value, low, high):
    """A finite real number in [low, high]. Codex ADVS3-04 (2026-11-13): an integer too large for a float (an imported
    or hand-edited mock item, e.g. max = 10**400) and inf / nan are not numbers here; before, the later float
    arithmetic raised OverflowError and the readiness page crashed."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        if not math.isfinite(float(value)):
            return False
    except OverflowError:
        return False
    return low <= value <= high


def _finite_total(values):
    """sum(values) exactly as before (plain left-to-right `sum`, so honest percentages round as they always did;
    Codex ADVS3F-02: math.fsum changed 46.3% to 46.2% on an honest mock), or None when the total is not a finite float
    (ADVS3-04: e.g. 87 items of max 1e308, or integers whose sum no float can hold): an overflowing total is not a
    score."""
    try:
        total = sum(values)
        return total if math.isfinite(float(total)) else None
    except OverflowError:
        return None


def _exposure_times(study_history, pbq_history, mock_history, ledger=()):
    """Kept for existing callers: the ONE exposure source, evidence.collect_exposures (cycle 7)."""
    return evidence.consumer_context((), study_history, pbq_history, mock_history, ledger).exposures  # round 12a K4


def _pct_of(points, maximum):
    return round(100 * points / maximum, 1) if maximum else None


# Round 14 (registry meta-test): every reason mock_evidence can reject a mock for ("item_<blocker>" for every
# verdict blocker of an item plus the two mock-PBQ problems of evidence.mock_pbq_problems)
MOCK_REJECTION_REASONS = ("short", "provenance", "unscored_items", "summary_mismatch", "contradictory_answered",
                          "over_time_or_untimed", "invalid_answer_time", "not_fresh", "stale", "guess_majority",
                          "item_pbq_unverifiable", "item_inconsistent_record", "malformed_item_id",
                          *(f"item_{b}" for b in evidence.STATUS_BLOCKERS if b != "inconsistent_record"))


def mock_evidence(mock_history, now, validated_ids=None, min_items=None, reviewed_pbq_ids=None, study_history=(),
                  pbq_history=(), duration_minutes=None, domain_of=None, exposure_ledger=(), questions=None,
                  pbq_catalog=None, revisions=None, exposures=None):
    """All well-formed past mocks, each flagged `qualifying` when it can count toward the readiness gate, with the
    reasons it cannot (`rejected`): fewer than min_items stored items; (when validated_ids is given) an MCQ that is not
    a validated, non-retired bank item or an unreviewed PBQ; a repeated item; RM-11 an item without numeric
    points/max, or a stored overall percent (or MCQ correctness) that disagrees with the items; RM-10 over the time
    limit; RM-01 > 20% of MCQs seen in the 14 days before started_at, or < mock_min_fresh_items never-seen MCQs;
    RM-03 submitted more than mock_window_days ago. Every percentage is recomputed from the items; `fresh_percent` is
    the score on never-seen MCQs. RM-09 `guess_heavy` flags (does not reject) a mock where > 15% of correct MCQs were
    guesses; FA-04 rejects (`guess_majority`) a mock where > mock_max_guess_share (50%) of the answered MCQs were
    marked "guess" (`guess_share`).

    CDX0-07: with `questions` (the bank, retired items included) every item is judged by evidence.attempt_verdict
    (use "status") for the version ANSWERED: the attempt is the mock sitting (started_at, else submitted_at) with the
    item's recorded content_fingerprint. A mock containing an item that is now unreviewed, retired, unknown or whose
    answered version was superseded by an evidence-invalidating revision never qualifies
    (rejected "item_<blocker>"); `ineligible_items` counts them by blocker."""
    t_ = THRESHOLDS
    min_items = t_["min_mock_items"] if min_items is None else min_items
    domain_of = domain_of or {}
    mocks = sorted((r for r in mock_history if isinstance(r, dict) and r.get("record_type") == "mock_exam"
                    and isinstance(r.get("overall"), dict) and isinstance(r.get("unseen"), dict)
                    and _num(r["overall"].get("percent"), 0, 100)
                    and (r["unseen"].get("percent") is None or _num(r["unseen"].get("percent"), 0, 100))
                    and utc_time(r.get("submitted_at")) is not None and utc_time(r.get("submitted_at")) <= now),
                   # ADVS3-03 (2026-11-13): equal submission instants are ordered by the canonical record hash, not
                   # by file order, so the latest-mock suffix never depends on how rows were appended or merged
                   key=lambda r: (utc_time(r["submitted_at"]), evidence.canonical_row_sha(r)))
    pbq_ok = _reviewed_pbq_ids() if reviewed_pbq_ids is None else set(reviewed_pbq_ids)
    # cycle 7: the ONE exposure source (strict; tagged so a sitting's own showings can be told apart)
    # CYC8-01: readiness() passes its evidence context's exposures (study, PBQ, mock, ledger AND open-session
    # showings); merged with this call's own histories, keeping tags and taint
    # round 12a (K4): the shared consumer context (no `now`: every recorded showing counts, as before)
    ctx = evidence.consumer_context(questions if questions is not None else (), study_history,
                                    [x for x in pbq_history or () if isinstance(x, dict)], mock_history,
                                    exposure_ledger, extra=exposures, now=None, revisions=revisions,
                                    pbqs=list(pbq_catalog.values()) if isinstance(pbq_catalog, dict) else None)
    exposure = ctx.exposures
    window = timedelta(days=t_["mock_exposure_window_days"])
    q_by_id = None if questions is None else {q.question_id: q for q in questions}
    # CYC10-01: mock freshness applies the same unit-wide rule as mastery (a family member revealed less than
    # retention_gap_days before the answer leaves the item no fresh, unfamiliar evidence)
    unit_index = ctx.unit_index if questions is not None else None
    policy = evidence._default_policy()
    gap = timedelta(days=policy["retention_gap_days"])
    pbq_by_id = None
    if q_by_id is not None:
        pbq_by_id = _pbq_catalog(reviewed_pbq_ids) if pbq_catalog is None else pbq_catalog
        revisions = evidence.load_content_revisions() if revisions is None else revisions

    def item_blockers(r, items):
        """{blocker: count} for the mock's items under the shared verdict (CDX0-07)."""
        if q_by_id is None:
            return {}
        sitting = r.get("started_at") or r.get("submitted_at")
        out = defaultdict(int)
        for it in items:
            kind = "pbq" if it.get("kind") == "pbq" else "mcq"
            ident = it.get("id") if isinstance(it.get("id"), str) else None
            target = (pbq_by_id if kind == "pbq" else q_by_id).get(ident) if ident else None
            # CYC7-05: the item's and the sitting's provisional flags survive; CYC7-02: an MCQ's recorded choice is
            # re-checked against the key of the version shown (a scored row without its choice is inconsistent)
            pseudo = {"timestamp": sitting, "content_fingerprint": it.get("content_fingerprint"),
                      "provisional": bool(it.get("provisional") or r.get("provisional"))}
            # overnight 2026-11-12 (CYC14-01): an item the writer records as UNANSWERED (mock_exam.score_session:
            # answered False, chosen None, correct False, 0 points; e.g. the page's auto-submit) makes no answer
            # claim, so it is judged for status only, never as an answer to re-check. Any other shape keeps the
            # answer checks below, and an "unanswered" item claiming points/choice/correctness is rejected by
            # "contradictory_answered" in assess().
            unanswered = (kind == "mcq" and it.get("answered") is False and it.get("chosen") is None
                          and it.get("correct") in (False, None) and _num(it.get("points"), 0, 0))
            if kind == "mcq" and not unanswered:
                # CYC8-03: the scored outcome is the stored "correct", else the stored points (a row that scores
                # points IS a claim of a correct answer); it is always re-checked against the recorded choice, so a
                # scored row whose choice is missing or wrong is "inconsistent_record" whatever fields it omits
                if "correct" in it:
                    pseudo["correct"] = it["correct"]
                elif _num(it.get("points"), 0, float("inf")):
                    pseudo["correct"] = it["points"] > 0
                if "chosen" in it:
                    pseudo["answer"] = it["chosen"]
            v = ctx.judge(target, pseudo, kind=kind, use="status", revisions=revisions)
            if v.blocker:
                out[v.blocker] += 1
            elif kind == "pbq" and ident:
                # round 13 (Q7) / round 14 (A1, MODES12-01): decided once by the context (evidence.mock_pbq_problems)
                # from the ACCEPTED native PBQ row with the scorer's own derivation (mock_exam.pbq_points)
                problem = ctx.mock_problems.get((r.get("started_at") if isinstance(r.get("started_at"), str)
                                                 else None, ident))
                if problem:
                    out[problem] += 1
        return dict(out)

    def assess(r):
        reasons = []
        items = r.get("items") if isinstance(r.get("items"), list) else []
        items = [it for it in items if isinstance(it, dict)]
        provenance = validated_ids is None or (len(items) == len(r.get("items") or []) and all(
            isinstance(it.get("id"), str)
            and ((it.get("kind") == "mcq" and it.get("id") in validated_ids)
                 or (it.get("kind") == "pbq" and it.get("id") in pbq_ok)) for it in items))
        ids = [it.get("id") for it in items]
        if len(set(map(str, ids))) != len(ids):
            provenance = False  # a form never repeats an item
        if not all(isinstance(i, str) and i for i in ids):
            # overnight 2026-11-12 (CYC14-03): an item without a string id cannot be judged; the mock is rejected
            # and its items are never used for membership tests below (no crash)
            reasons.append("malformed_item_id")
            items = [it for it in items if isinstance(it.get("id"), str) and it.get("id")]
        if len(items) < min_items or not items:
            reasons.append("short")
        if not provenance:
            reasons.append("provenance")
        blockers = item_blockers(r, items)
        reasons.extend(f"item_{b}" for b in sorted(blockers))
        scored = all(_num(it.get("points"), 0, float("inf")) and _num(it.get("max"), 1e-9, float("inf"))
                     and it["points"] <= it["max"] for it in items) and bool(items)
        out = {"rejected": reasons, "ineligible_items": blockers}
        if not scored:
            reasons.append("unscored_items")
            return out
        got, maximum = _finite_total(it["points"] for it in items), _finite_total(it["max"] for it in items)
        if got is None or maximum is None:  # ADVS3-04: an overflowing total is not a score
            reasons.append("unscored_items")
            return out
        percent = _pct_of(got, maximum)
        out["percent"] = percent
        if abs(percent - r["overall"]["percent"]) > t_["mock_summary_tolerance"] or any(
                it.get("kind") == "mcq" and "correct" in it and (it["points"] > 0) != (it["correct"] is True)
                for it in items):
            reasons.append("summary_mismatch")
        # CYC7-05: an item marked unanswered cannot carry points, a correct flag or a choice
        if any(it.get("answered") is False and ((_num(it.get("points"), 0, float("inf")) and it["points"] > 0)
                                                or it.get("correct") is True or it.get("chosen") is not None)
               for it in items):
            reasons.append("contradictory_answered")
        started, submitted = utc_time(r.get("started_at")), utc_time(r["submitted_at"])
        if duration_minutes is not None:
            limit = duration_minutes + t_["mock_time_tolerance_minutes"]
            used = r.get("minutes_used")
            if started is None or submitted < started or (submitted - started).total_seconds() / 60 > limit \
                    or (used is not None and not (_num(used, 0, limit))):
                reasons.append("over_time_or_untimed")
        start = started or submitted
        mcqs = [it for it in items if it.get("kind") == "mcq"]
        own = ("sitting", start)
        # CYC8-03: a recorded answer time must lie inside the sitting [start, submission]; an unparseable or
        # impossible one rejects the mock (it could otherwise hide a reveal made during the sitting)
        def bad_answer_time(it):
            t = utc_time(it["answered_at"]) if it.get("answered_at") is not None else start
            return t is None or not start <= t <= submitted
        if any(bad_answer_time(it) for it in items):
            reasons.append("invalid_answer_time")

        def latest_other(it):
            """CYC7-01: the latest showing of the item in ANY other mode (not this sitting's own) before its answer
            time (the item's answered_at when it lies inside the sitting, else the submission): a reveal during the
            open sitting contaminates the response. Round 12a (K4): the shared context's previous exposure."""
            return ctx.previous_exposure(it.get("id"), evidence.answer_cutoff(it, start, submitted), exclude={own}) \
                if isinstance(it.get("id"), str) else None

        def mate_revealed(it):
            return unit_index is not None and isinstance(it.get("id"), str) and ctx.mate_revealed(
                it["id"], start, evidence.answer_cutoff(it, start, submitted), {own}, gap, now=now)
        fresh = [it for it in mcqs if latest_other(it) is None and it.get("id") not in exposure.tainted
                 and not mate_revealed(it)]
        def recently_seen(it):
            latest = latest_other(it)
            return latest is not None and latest >= start - window
        recent = [it for it in mcqs if recently_seen(it) or it.get("id") in exposure.tainted or mate_revealed(it)]
        out.update(fresh_items=len(fresh), mcq_items=len(mcqs),
                   recent_seen_share=_pct_of(len(recent), len(mcqs)) or 0.0,
                   fresh_percent=_pct_of(sum(it["points"] for it in fresh), sum(it["max"] for it in fresh)))
        if out["recent_seen_share"] > t_["mock_max_recent_seen_share"] or len(fresh) < min(
                t_["mock_min_fresh_items"], len(mcqs)) or not mcqs:
            reasons.append("not_fresh")
        if now - submitted > timedelta(days=t_["mock_window_days"]):
            reasons.append("stale")
        by_domain = defaultdict(lambda: [0.0, 0.0, 0])
        for it in items:
            d = it.get("domain") if isinstance(it.get("domain"), str) else domain_of.get(it.get("id"))
            row = by_domain[d or "unknown"]
            row[0] += it["points"]
            row[1] += it["max"]
            row[2] += 1
        out["by_domain"] = {d: {"points": v[0], "max": v[1], "items": v[2], "percent": _pct_of(v[0], v[1])}
                            for d, v in sorted(by_domain.items())}
        correct = [it for it in mcqs if it["points"] > 0]
        guessed = sum(it.get("confidence") == "guess" for it in correct)
        out["guess_heavy"] = bool(correct) and 100 * guessed / len(correct) > t_["mock_guess_flag_share"]
        # FA-04: a majority-guess mock is not evidence of knowing the material, whatever it scored. Denominator: the
        # answered MCQs (items without an "answered" field count as answered).
        answered = [it for it in mcqs if it.get("answered", True) is not False]
        out["guess_share"] = _pct_of(sum(it.get("confidence") == "guess" for it in answered), len(answered)) or 0.0
        if out["guess_share"] > t_["mock_max_guess_share"]:
            reasons.append("guess_majority")
        return out
    results = []
    for r in mocks:
        a = assess(r)
        results.append({"submitted_at": r["submitted_at"], "day": utc_time(r["submitted_at"]).date().isoformat(),
                        "percent": a.get("percent"), "stored_percent": r["overall"].get("percent"),
                        "unseen_percent": a.get("fresh_percent"), "unanswered": r.get("unanswered"),
                        "items": r["overall"].get("items"), **{k: v for k, v in a.items() if k != "percent"},
                        "qualifying": not a["rejected"]})
    return {"count": len(mocks), "days": len({m["day"] for m in results}),
            "qualifying_count": sum(m["qualifying"] for m in results), "results": results}


def mock_domain_floor(latest, floor=None, pool_below=None):
    """RM-02: (met, {domain: percent}) over the counted mocks: a domain with >= pool_below items on a form must be
    >= floor on that form; domains with fewer items on a form are pooled over the counted mocks and the pool must be
    >= floor. Needs at least one counted mock."""
    floor = THRESHOLDS["mock_domain_floor"] if floor is None else floor
    pool_below = THRESHOLDS["mock_domain_pool_below_items"] if pool_below is None else pool_below
    if not latest:
        return False, {}
    domains = sorted({d for m in latest for d in m.get("by_domain", {})})
    met, shown = True, {}
    for d in domains:
        pooled = [0.0, 0.0]
        for m in latest:
            row = m.get("by_domain", {}).get(d)
            if not row:
                continue
            if row["items"] >= pool_below:
                met = met and (row["percent"] or 0) >= floor
                shown.setdefault(d, []).append(row["percent"])
            else:
                pooled[0] += row["points"]
                pooled[1] += row["max"]
        if pooled[1]:
            p = _pct_of(*pooled)
            met = met and p >= floor
            shown.setdefault(d, []).append(f"pooled {p}")
    return met, shown


def acronym_evidence(acronym_entries, questions, history, pbq_history, now, compatibility=None, exposures=None,
                     window_start=None, revisions=None, mock_history=(), pbq_catalog=None):
    """Per apply/explain-level acronym: question evidence through its mapped assessments, plus PBQs.

    CDX0-06: every attempt is judged by evidence.attempt_verdict (use "evidence"): status blockers, the FA-03
    revealed-repeat rule (a sure-correct answer within retention_gap_days of a previous showing of the same item is
    exposure only) and the RM-03 evidence window (`window_start`, default now - evidence_window_days: older
    evidence is stale). PBQ scores are first attempts under the same rule as the PBQ gate (pbq_evidence)."""
    window_start = now - timedelta(days=THRESHOLDS["evidence_window_days"]) if window_start is None else window_start
    revisions = evidence.load_content_revisions() if revisions is None else revisions
    ctx = evidence.consumer_context(questions, history, [r for r in pbq_history if isinstance(r, dict)], mock_history,
                                    extra=exposures, now=now, revisions=revisions,
                                    compatibility=compatibility)  # round 12a (K4)
    history = ctx.accepted_study  # round 14 (B1/B3): accepted, de-duplicated records only (CDX1-09 included)
    seen = ctx.exposures
    by_id = {q.question_id: q for q in questions}
    unit_index = ctx.unit_index  # MV-01
    attempts = defaultdict(list)
    for _, _, attempt in canonical_attempts(history, {q.concept_id for q in questions}, compatibility):
        stamp = utc_time(attempt.get("timestamp"))
        q = by_id.get(attempt.get("question_id")) if isinstance(attempt.get("question_id"), str) else None  # CS-08
        v = ctx.judge(q, attempt, use="evidence", exposures=seen, now=now, window_start=window_start,
                      compatibility=compatibility, units=unit_index) \
            if stamp is not None and stamp <= now and q is not None else None
        if v is not None and v.eligible:
            # CYC7-02: the re-derived correctness, never the stored flag
            attempts[attempt["question_id"]].append((stamp, {**attempt, "correct": v.correct is True}))
    pbq = pbq_evidence(pbq_history, now, mock_history=mock_history, window_start=window_start, exposures=exposures,
                       catalog=pbq_catalog, revisions=revisions)
    pbq_first = {pid: v / 100 for pid, v in pbq["by_pbq"].items()}
    recent = set(pbq["recent_ids"])
    pbq_first = {pid: v for pid, v in pbq_first.items() if pid in recent}
    units = ctx.units
    out = {}
    for entry in acronym_entries:
        if entry["competency"] == "recognize":
            continue
        qids = entry["applied_assessments"] + entry["recall_assessments"]
        answered = {qid: sorted(attempts[qid], key=lambda a: a[0]) for qid in qids if attempts.get(qid)}
        strong = [qid for qid, rows in answered.items()
                  if rows[-1][1].get("correct") is True and rows[-1][1].get("confidence") == "sure"]
        # CYC7-06: two IDs of one scenario family / identical content are ONE question
        strong_units = {units.get(qid, qid) for qid in strong}
        applied_strong = [qid for qid in strong if qid in entry["applied_assessments"]]
        pbq_scores = [pbq_first[p] for p in entry["pbqs"] if p in pbq_first]
        if not answered and not pbq_scores:
            status = "no_evidence"
        elif len(strong_units) >= 2 and (applied_strong or entry["competency"] == "explain") \
                and all(s >= 0.7 for s in pbq_scores):
            status = "demonstrated"
        elif strong or any(s >= 0.7 for s in pbq_scores):
            status = "partial"
        else:
            status = "weak"
        out[entry["entry_id"]] = {"term": entry["term"], "competency": entry["competency"], "status": status,
                                  "questions_answered": len(answered), "sure_correct_latest": len(strong),
                                  "pbq_first_scores": pbq_scores}
    return out


def readiness(questions, history, pbq_history, mock_history, weights, now=None, acronym_entries=None,
              compatibility=None, duration_minutes=None, exposure_ledger=(), session_showings=None):
    """`exposure_ledger` (CX-7): rows of the data dir's exposure_ledger.json (items shown in unfinished or abandoned
    mocks); they mark items as seen for unseen tracking and mock freshness and never give credit.

    CYC8-01: every part of the report (first attempts, domain/objective coverage, application, retention seeds, PBQ
    first attempts, mock freshness, concept support, acronyms) is judged against ONE exposure object, the evidence
    context's (evidence.build_context over study, PBQ and mock history, the ledger AND open test-session showings),
    with its tags and taint intact: the same exposure interpretation as mastery. `session_showings` defaults to
    evidence.open_session_showings() (the learner data dir), exactly as evidence.load_context; a malformed session
    document raises MalformedExposure (fail closed: no report)."""
    from security_plus_engine.learning import is_retired
    now = now or datetime.now(timezone.utc)
    t = THRESHOLDS
    bank = list(questions)  # CDX0-07: mock items are judged against the whole bank (a retired item says "retired")
    # RM-12: one shared rule for CLI and web: retired items are never readiness evidence (attempts on them are
    # dropped and a mock containing one never counts, because it is no longer a validated item).
    questions = [q for q in questions if not is_retired(q)]
    if duration_minutes is None:
        try:
            from security_plus_engine import mock_exam
            duration_minutes = mock_exam.load_profile()["published_facts"]["duration_minutes"]
        except (OSError, ValueError, KeyError):
            duration_minutes = None
    # CYC9-01: the exposure source is built from the ORIGINAL inputs (the strict parser taints items named by
    # malformed rows and rejects a non-object ledger row: fail closed); only the evidence CANDIDATES are sanitized
    raw = (list(history or ()), list(pbq_history or ()), list(mock_history or ()), list(exposure_ledger or ()))
    mock_history = [r for r in mock_history if isinstance(r, dict)]
    pbq_history = clean_history(r for r in pbq_history if isinstance(r, dict) and isinstance(r.get("pbq_id"), str))
    history = clean_history(a for a in history if isinstance(a, dict) and isinstance(a.get("question_id"), str))  # FV-02
    window_start = now - timedelta(days=t["evidence_window_days"])  # RM-03
    exposure_ledger = [r for r in exposure_ledger if isinstance(r, dict)]
    if session_showings is None:
        session_showings = evidence.open_session_showings()
    ctx = evidence.build_context(questions, raw[0], raw[1], raw[2], raw[3], now=now,
                                 session_showings=session_showings)  # CDX3 / CYC8-01: THE exposure source
    shown = ctx.exposures
    mcq = mcq_evidence(questions, history, now, compatibility, exposures=shown, window_start=window_start)
    # CDX0-05: the PBQ gate sees every showing (ledger, mocks, study, PBQ practice): no first attempt after exposure
    pbqs = pbq_evidence(pbq_history, now, mock_history=mock_history, window_start=window_start, exposures=shown)
    validated_ids = {q.question_id for q in questions
                     if (getattr(q, "content_review", None) or {}).get("status", "agent_draft") in VALIDATED}
    mocks = mock_evidence(mock_history, now, validated_ids, study_history=history, pbq_history=pbq_history,
                          duration_minutes=duration_minutes, domain_of={q.question_id: q.domain for q in questions},
                          exposure_ledger=exposure_ledger, questions=bank, exposures=shown)
    # shared verdict with the revealed-repeat rule: a re-answer of a just-shown item supports no concept
    state = learning_state(validated_attempts(questions, history, exposures=shown, now=now),
                           {q.concept_id for q in questions}, now, compatibility, context=ctx)
    domains = mcq["by_domain"]
    weighted = None
    if all(domains.get(d, {}).get("total") for d in weights):
        weighted = round(sum(domains[d]["accuracy"] * w for d, w in weights.items()) / sum(weights.values()), 1)
    latest_mocks = [m for m in mocks["results"] if m["qualifying"]][-t["min_mocks"]:]
    mock_mean = round(sum(m["percent"] for m in latest_mocks) / len(latest_mocks), 1) if latest_mocks else None
    newest_ok = bool(latest_mocks) and now - utc_time(latest_mocks[-1]["submitted_at"]) \
        <= timedelta(days=t["last_mock_within_days"])
    floor_met, floor_detail = mock_domain_floor(latest_mocks if len(latest_mocks) >= t["min_mocks"] else [])
    unseen_total = mcq.get("unseen", {}).get("total", 0)
    harder = mcq.get("harder", {"correct": 0, "total": 0, "accuracy": None})
    hard = mcq.get("by_difficulty", {}).get("hard", {"correct": 0, "total": 0, "accuracy": None})
    harder_share = _pct(harder["total"], unseen_total)

    def show(value):
        return "n/a" if value is None else f"{value}%"
    supported = sum(c["status"] == "supported" for c in state.values())
    days = t["evidence_window_days"]
    gates = [
        ("unseen_weighted_accuracy", weighted is not None and weighted >= t["unseen_weighted_accuracy"],
         f"domain-weighted confident first-attempt accuracy {show(weighted)} (need {t['unseen_weighted_accuracy']}%; "
         f"a first attempt counts only if correct AND answered 'sure', and only from the last {days} days)"),
        ("every_domain_floor", all((domains.get(d, {}).get("accuracy") or 0) >= t["unseen_domain_floor"] for d in weights),
         f"every domain >= {t['unseen_domain_floor']}% confident first-attempt accuracy (last {days} days)"),
        ("application", (mcq.get("application", {}).get("accuracy") or 0) >= t["application_accuracy"],
         f"scenario (application) confident first-attempt accuracy {show(mcq.get('application', {}).get('accuracy'))}"),
        ("difficulty_mix", (harder_share or 0) >= t["min_harder_share"]
         and (harder["accuracy"] or 0) >= t["harder_accuracy"]
         and hard["total"] >= t["min_hard_attempts"] and (hard["accuracy"] or 0) >= t["hard_accuracy"],
         f"medium/hard items are {show(harder_share)} of first attempts (need {t['min_harder_share']}%) at "
         f"{show(harder['accuracy'])} confident accuracy (need {t['harder_accuracy']}%); hard: {hard['total']} at "
         f"{show(hard['accuracy'])} (need {t['min_hard_attempts']} at {t['hard_accuracy']}%)"),
        ("retention", mcq.get("retained", {}).get("total", 0) >= t["min_retention_attempts"]
         and (mcq["retained"]["accuracy"] or 0) >= t["retention_accuracy"],
         f"fresh questions on concepts answered sure-correct >= 7 days earlier (last {days} days): "
         f"{mcq.get('retained', {}).get('total', 0)} attempts, {show(mcq.get('retained', {}).get('accuracy'))} "
         f"(need {t['min_retention_attempts']} at {t['retention_accuracy']}%; same-item repeats do not count)"),
        ("calibration", mcq["sure_answers"] >= t["min_sure_answers"]
         and (mcq["sure_wrong_rate"] if mcq["sure_wrong_rate"] is not None else 100) <= t["max_sure_wrong_rate"],
         f"first-attempt 'sure' answers that were wrong (last {days} days): {show(mcq['sure_wrong_rate'])} of "
         f"{mcq['sure_answers']}"),
        ("pbq", pbqs["recent_distinct_pbqs"] >= t["min_pbqs"] and pbqs["recent_competencies"] >= t["min_pbq_competencies"]
         and (pbqs["recent_confident_mean"] or 0) >= t["pbq_mean"],
         f"{pbqs['recent_distinct_pbqs']} reviewed PBQ first attempts in the last {days} days from "
         f"{pbqs['recent_competencies']} competencies (need {t['min_pbqs']} from {t['min_pbq_competencies']}); "
         f"counting only 'sure' first attempts {show(pbqs['recent_confident_mean'])} (need {t['pbq_mean']}%); a PBQ "
         f"first served in a mock has its first attempt there ({pbqs['first_seen_in_mock']})"),
        ("mock_exams", len(latest_mocks) >= t["min_mocks"] and len({m["day"] for m in latest_mocks}) >= t["min_mock_days"]
         and newest_ok and (mock_mean or 0) >= t["mock_mean_percent"]
         and all((m["percent"] or 0) >= t["mock_percent"] and (m["unseen_percent"] or 0) >= t["mock_unseen_percent"]
                 for m in latest_mocks),
         f"{mocks['qualifying_count']} qualifying fresh mock(s) of {mocks['count']} (need {t['min_mocks']}: full "
         f"length >= {t['min_mock_items']} validated items, timed, <= {t['mock_max_recent_seen_share']}% of MCQs seen "
         f"in the previous {t['mock_exposure_window_days']} days and >= {t['mock_min_fresh_items']} never seen, "
         f"within {t['mock_window_days']} days, the newest within {t['last_mock_within_days']}); the last "
         f"{t['min_mocks']} on >= {t['min_mock_days']} days: mean {show(mock_mean)} (need {t['mock_mean_percent']}%), "
         f"each >= {t['mock_percent']}% and >= {t['mock_unseen_percent']}% on never-seen items"),
        ("mock_domain_floor", floor_met,
         f"every domain >= {t['mock_domain_floor']}% on each counted mock (domains with < "
         f"{t['mock_domain_pool_below_items']} items on a form pooled): {floor_detail or 'n/a'}"),
        ("independent_concepts", supported >= t["min_supported_concepts"],
         f"{supported} concepts with spaced sure-correct evidence on 2 questions (need {t['min_supported_concepts']})"),
    ]
    enough = (unseen_total >= t["min_unseen_total"]
              and all(domains.get(d, {}).get("total", 0) >= t["min_unseen_per_domain"] for d in weights)
              and mocks["qualifying_count"] >= 1)
    if not enough:
        verdict = "insufficient_evidence"
    elif all(ok for _, ok, _ in gates):
        verdict = TOP_VERDICT
    else:
        verdict = "not_yet"
    weak = [o for o, b in mcq["by_objective"].items() if b["total"] >= 5 and b["accuracy"] < 70]
    tested = set(mcq["by_objective"])
    untested = sorted({q.objective_id for q in questions if q.purpose == "assessment"} - tested)
    report = {
        "verdict": verdict, "gates": [{"gate": g, "met": ok, "detail": d} for g, ok, d in gates],
        "mcq": mcq, "pbq": pbqs, "mock_exams": mocks,
        "concepts_supported": supported,
        "experimental": True,
        "concepts_with_evidence": len(state),
        "weak_objectives": weak, "untested_objectives": untested,
        "scope": SCOPE_NOTE, "not_measured": list(NOT_MEASURED), "protocol": PROTOCOL,
        "counts": {"qualifying_fresh_mocks": f"{len(latest_mocks)}/{t['min_mocks']}",
                   "mock_domains_covered": sorted({d for m in latest_mocks for d in m.get("by_domain", {})}),
                   "guess_heavy_mocks": sum(bool(m.get("guess_heavy")) for m in mocks["results"]),
                   "stale_first_attempts": mcq.get("stale_first_attempts", {}).get("total", 0)},
        "note": "EXPERIMENTAL engine heuristics, not validated against real exam outcomes: not a CompTIA score, "
                "scaled-score estimate or pass prediction. A single high practice score never satisfies these gates. "
                + SCOPE_NOTE,
    }
    if acronym_entries is not None:
        acr = acronym_evidence(acronym_entries, questions, history, pbq_history, now, compatibility,
                               exposures=shown,
                               window_start=window_start, mock_history=mock_history)
        counts = defaultdict(int)
        for row in acr.values():
            counts[row["status"]] += 1
        report["acronyms"] = {"by_status": dict(counts), "entries": acr}
    return report
