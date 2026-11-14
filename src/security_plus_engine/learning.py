"""Deterministic policy v1; evidence is replayed from atomic attempt records."""
from datetime import datetime, timedelta, timezone

from security_plus_engine.history import LEARNING_POLICY_VERSION, clean_attempt, load_history_compatibility

POLICY_VERSION = LEARNING_POLICY_VERSION
INTERVAL_DAYS = (1, 3, 7, 14, 30)


def utc_time(value):
    """Aware ISO-8601 timestamp -> UTC datetime; 'Z' is accepted (Python 3.10's fromisoformat rejects it). Naive,
    malformed, non-string or out-of-range values return None and are ignored as evidence."""
    if isinstance(value, str) and value.endswith(("Z", "z")):
        value = value[:-1] + "+00:00"
    try:
        result = datetime.fromisoformat(value)
        if result.tzinfo is not None:
            return result.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def canonical_attempts(history, valid_concept_ids, compatibility=None):
    """Yield (index, current concept ID, attempt) in stored order, skipping other meanings.

    Equivalent IDs are folded in memory; attempts recorded under a different semantic
    revision are skipped, so legacy evidence never counts for a corrected concept.
    """
    rules = load_history_compatibility() if compatibility is None else compatibility
    for index, attempt in enumerate(history):
        attempt = clean_attempt(attempt)  # FV-02: list/dict field values are treated as missing, never a crash
        raw = attempt.get("concept_id")  # a non-object row still raises: callers report malformed history
        if not isinstance(raw, str):  # final-run LT-01: a hand-edited list/dict concept_id is skipped, never a crash
            continue
        cid = rules.get("equivalent_concept_ids", {}).get(raw, raw)
        if not isinstance(cid, str):
            continue
        revision = rules.get("semantic_revisions", {}).get(cid)
        if cid not in valid_concept_ids or (revision is not None and
                (type(attempt.get("concept_revision")) is not int or attempt["concept_revision"] != revision)):
            continue
        yield index, cid, attempt


VALIDATED = {"independent_agent_reviewed", "human_verified"}


def unreviewed_question_ids(questions):
    """Final-run CS-02: IDs of bank questions whose content review is not independent_agent_reviewed or
    human_verified (the rule mastery.py and readiness.py use; an empty review counts as agent_draft). Objects that
    carry no content_review attribute at all (lightweight test doubles) give no review information and are not
    listed."""
    return {q.question_id for q in questions if hasattr(q, "content_review")
            and (q.content_review or {}).get("status", "agent_draft") not in VALIDATED}


def is_retired(question) -> bool:
    """O-3 support: a question record marked "retired": true is never served; its historical attempts still count."""
    return getattr(question, "retired", False) is True


def schedulable_questions(questions):
    """FV-01 (2026-11-08): the questions spaced review may put in its queue. Only independently reviewed (or
    human-verified), non-retired items are scheduled. An attempt on an unreviewed item, flagged provisional or not
    (rows written before CS-02 carry no flag), never makes it due, so it cannot sit in the queue forever; the attempt
    itself stays in history and in learning_state (it still shapes that item's own schedule if it is reviewed later).
    Objects without a content_review attribute (lightweight test doubles) carry no review information and are kept."""
    unreviewed = unreviewed_question_ids(questions)
    return [q for q in questions if q.question_id not in unreviewed and not is_retired(q)]


def review_schedule(history, valid_concept_ids, now=None, compatibility=None, questions=None):
    """The review policy v1 SCHEDULE only (CDX3): {concept_id: {"questions": {qid: {stage, due, last, ...}}, "due"}},
    with no evidence fields ("status", "distinct_sure_correct"), so it can never be displayed as evidence. Round 14
    (B3): the schedule replays only the records the shared ingest step ACCEPTS (evidence.consumer_context: schema,
    time and identity groups; owner Q2: a rejected record never changes the schedule). Every accepted,
    non-provisional record shapes it, status-blocked ones included (a valid record on a superseded version by its
    stored outcome, as historical practice: OQ-1 owner decision 2026-11-11). `questions`: the bank to judge against (default:
    the installed bank). Use learning_state(..., context=) for evidence."""
    from security_plus_engine import evidence
    if now is not None and now.tzinfo is None:
        raise ValueError("Review time must be timezone-aware.")
    ctx = evidence.consumer_context(questions or (), [a for a in history if isinstance(a, dict)],
                                    now=now or datetime.now(timezone.utc), compatibility=compatibility)
    state = _learning_state(ctx.accepted_study, valid_concept_ids, now, compatibility, None, None)
    for concept in state.values():
        concept.pop("status", None)
        concept.pop("distinct_sure_correct", None)
    return state


def learning_state(history, valid_concept_ids, now=None, compatibility=None, unreviewed_ids=None, *, context):
    """Rebuild schedules and conservative concept evidence without mutating history.

    `context` (CDX3, REQUIRED): an evidence.EvidenceContext (evidence.build_context / load_context: study, PBQ and
    mock history, the exposure ledger, content revisions, now). Every attempt still shapes the review schedule, but a
    sure-correct answer the shared evidence.attempt_verdict rejects (retired, superseded, provisional, unreviewed, a
    revealed repeat) never counts toward "supported" or distinct_sure_correct. Missing context raises ValueError.

    `unreviewed_ids` (final-run CS-02): question IDs that are not independently reviewed. Attempts on them still
    shape that question's review schedule, but never count toward a concept's "supported" status or
    distinct_sure_correct count. Callers that report evidence pass unreviewed_question_ids(bank)."""
    from security_plus_engine import evidence
    context = evidence.require_context(context, "learning_state")
    # round 14 (B1/B3): only the records the context ACCEPTS (a rejected record never shapes the schedule or support)
    return _learning_state(context.accept(history, compatibility=compatibility), valid_concept_ids, now or context.now, compatibility,
                           unreviewed_ids, context.ok, context.unit, context.verdict)


def _learning_state(history, valid_concept_ids, now, compatibility, unreviewed_ids, evidence_ok, unit_of=None,
                    verdict_of=None):
    unreviewed = set(unreviewed_ids or ())
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Review time must be timezone-aware.")
    rows = []
    for index, cid, attempt in canonical_attempts(history, valid_concept_ids, compatibility):
        stamp = utc_time(attempt.get("timestamp"))
        qid = attempt.get("question_id")
        # Provisional practice (generated "G-" items or attempts marked provisional) never builds spaced-review evidence.
        if stamp is not None and stamp <= now and isinstance(qid, str) and not qid.startswith("G-") \
                and not attempt.get("provisional"):
            rows.append((stamp, index, cid, attempt))
    concepts = {}
    from security_plus_engine.evidence import _canon
    # round 14 (B2): ties by the canonical payload, never the input position
    for stamp, _, cid, attempt in sorted(rows, key=lambda row: (row[0], _canon(row[3]))):
        verdict = verdict_of(attempt) if verdict_of is not None else None
        if verdict is not None and verdict.blocker in _nonconforming():
            continue  # round 13 (owner Q2, K3): a non-conforming record never changes the review schedule (or support)
        concept = concepts.setdefault(cid, {"questions": {}})
        questions = concept["questions"]
        qid = attempt["question_id"]
        previous = questions.get(qid)
        confidence = attempt.get("confidence")  # Missing stays unknown, never inferred.
        strong = attempt.get("correct") is True and confidence == "sure"
        stage = previous["stage"] if previous else 0
        if not strong:
            stage = 0
        elif previous is None or stamp >= previous["due"]:
            stage = min(stage + 1, len(INTERVAL_DAYS))
        if attempt.get("correct") is not True or confidence == "guess":
            interval = timedelta(minutes=10)
        elif not strong:
            interval = timedelta(days=1)
        else:
            interval = timedelta(days=INTERVAL_DAYS[max(stage - 1, 0)])
        # Early repeats (any response before the existing due time) cannot postpone
        # review or grow intervals; weaker responses may still shorten it.
        due = stamp + interval
        if previous and stamp < previous["due"]:
            due = min(due, previous["due"])
        strong_at = stamp if strong else None
        strong_ok = strong and (verdict.eligible if verdict is not None
                                else evidence_ok is None or bool(evidence_ok(attempt)))
        if verdict is not None:
            # round 13 (owner Q3, CYC12-05): support comes from ACCEPTED evidence only, never from the schedule: an
            # accepted answer sets the item's support state (its own time when sure-correct; an accepted miss clears
            # it); every other answer (revealed repeat, status-blocked) leaves it unchanged. No due-date inheritance.
            if verdict.eligible:
                strong_at, strong_ok = (stamp, True) if verdict.correct is True and confidence == "sure" \
                    else (None, False)
            else:
                strong_at, strong_ok = (previous["strong_at"], previous.get("strong_ok", True)) if previous \
                    else (None, False)
        elif verdict is not None and verdict.blocker in _status_blockers():
            # round 11 (C4, CYC11-06): a record the shared verdict rejects on its STATUS (superseded, unverified or
            # inconsistent version, provisional, unreviewed, retired, concept mismatch, ...) still shapes the review
            # schedule above, but never changes the item's evidence, whatever outcome it claims
            strong_at, strong_ok = (previous["strong_at"], previous.get("strong_ok", True)) if previous \
                else (None, False)
        elif previous and strong and stamp < previous["due"] and previous["strong_at"] is not None:
            strong_at, strong_ok = previous["strong_at"], previous.get("strong_ok", True)
        elif previous and strong and not strong_ok and previous["strong_at"] is not None \
                and previous.get("strong_ok", True):
            # CDX3: a rejected sure-correct answer (e.g. a revealed repeat) never replaces the item's earlier
            # accepted evidence, and never counts itself
            strong_at, strong_ok = previous["strong_at"], True
        questions[qid] = {
            "stage": stage,
            "due": due,
            "last": stamp,
            "strong_at": strong_at,
            "strong_ok": strong_ok,
            "confidence": confidence if confidence in {"sure", "unsure", "guess"} else None,
        }
    for concept in concepts.values():
        strong = [(qid, q["strong_at"]) for qid, q in concept["questions"].items() if qid not in unreviewed
                  and q["strong_at"] is not None and q.get("strong_ok", True)
                  and now - q["strong_at"] <= timedelta(days=30)]
        # CYC7-06: distinct INDEPENDENCE UNITS (scenario family, else content), and the >= 1 day spread must be
        # between two different units
        span = {}
        for qid, t in strong:
            u = unit_of(qid) if unit_of else qid
            lo, hi = span.get(u, (t, t))
            span[u] = (min(lo, t), max(hi, t))
        supported = len(span) >= 2 and any(span[a][1] - span[b][0] >= timedelta(days=1)
                                           for a in span for b in span if a != b)
        concept["status"] = "supported" if supported else "learning"
        concept["distinct_sure_correct"] = len(span)
        concept["due"] = min(q["due"] for q in concept["questions"].values())
    return concepts


def _nonconforming():
    from security_plus_engine import evidence
    return evidence.NONCONFORMING_BLOCKERS


def _status_blockers():
    from security_plus_engine import evidence
    return evidence.STATUS_BLOCKERS


def due_question_ids(questions, history, now=None, compatibility=None):
    """IDs of answered questions whose policy-v1 review time has arrived (in bank order). Unreviewed and retired
    items are never due (schedulable_questions)."""
    now = now or datetime.now(timezone.utc)
    questions = schedulable_questions(questions)
    state = review_schedule(history, {q.concept_id for q in questions}, now, compatibility, questions=questions)
    due = []
    for question in questions:
        evidence = state.get(question.concept_id, {}).get("questions", {}).get(question.question_id)
        if evidence is not None and evidence["due"] <= now:
            due.append(question.question_id)
    return due


def due_review_queue(questions, history, now=None, compatibility=None):
    """Due questions, MOST OVERDUE FIRST (bank order breaks ties): [(question_id, due, last_attempt)]. Unreviewed and
    retired items are never due (schedulable_questions)."""
    now = now or datetime.now(timezone.utc)
    questions = schedulable_questions(questions)
    state = review_schedule(history, {q.concept_id for q in questions}, now, compatibility, questions=questions)
    rows = []
    for order, question in enumerate(questions):
        evidence = state.get(question.concept_id, {}).get("questions", {}).get(question.question_id)
        if evidence is not None and evidence["due"] <= now:
            rows.append((evidence["due"], order, question.question_id, evidence["last"]))
    return [(qid, due, last) for due, _, qid, last in sorted(rows)]


def next_review_time(questions, history, now=None, compatibility=None):
    """Earliest future review time among answered schedulable questions, or None."""
    now = now or datetime.now(timezone.utc)
    questions = schedulable_questions(questions)
    state = review_schedule(history, {q.concept_id for q in questions}, now, compatibility, questions=questions)
    times = [state[q.concept_id]["questions"][q.question_id]["due"] for q in questions
             if q.question_id in state.get(q.concept_id, {}).get("questions", {})]
    future = [t for t in times if t > now]
    return min(future) if future else None


def order_for_review(questions, history, performance, now=None):
    now = now or datetime.now(timezone.utc)
    state = review_schedule(history, {q.concept_id for q in questions}, now, questions=questions)

    def priority(question):
        concept = state.get(question.concept_id, {})
        evidence = concept.get("questions", {}).get(question.question_id)
        accuracy = performance.get(question.concept_id, {}).get("accuracy", 0)
        if evidence is None:
            if not concept and question.concept_id in performance:
                return (1, accuracy, now)
            return (0, accuracy, now)
        if evidence["due"] <= now:
            return (1, accuracy, evidence["due"])
        return (2, evidence["due"], accuracy)

    return sorted(questions, key=priority)
