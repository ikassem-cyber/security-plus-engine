"""Deterministic policy v1; evidence is replayed from atomic attempt records."""
from datetime import datetime, timedelta, timezone

from security_plus_engine.history import LEARNING_POLICY_VERSION, load_history_compatibility

POLICY_VERSION = LEARNING_POLICY_VERSION
INTERVAL_DAYS = (1, 3, 7, 14, 30)


def utc_time(value):
    try:
        result = datetime.fromisoformat(value)
        if result.tzinfo is not None:
            return result.astimezone(timezone.utc)
    except (TypeError, ValueError):
        pass
    return None


def canonical_attempts(history, valid_concept_ids, compatibility=None):
    """Yield (index, current concept ID, attempt) in stored order, skipping other meanings.

    Equivalent IDs are folded in memory; attempts recorded under a different semantic
    revision are skipped, so legacy evidence never counts for a corrected concept.
    """
    rules = load_history_compatibility() if compatibility is None else compatibility
    for index, attempt in enumerate(history):
        cid = rules.get("equivalent_concept_ids", {}).get(attempt.get("concept_id"), attempt.get("concept_id"))
        revision = rules.get("semantic_revisions", {}).get(cid)
        if cid not in valid_concept_ids or (revision is not None and
                (type(attempt.get("concept_revision")) is not int or attempt["concept_revision"] != revision)):
            continue
        yield index, cid, attempt


def learning_state(history, valid_concept_ids, now=None, compatibility=None):
    """Rebuild schedules and conservative concept evidence without mutating history."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Review time must be timezone-aware.")
    rows = []
    for index, cid, attempt in canonical_attempts(history, valid_concept_ids, compatibility):
        stamp = utc_time(attempt.get("timestamp"))
        if stamp is not None and stamp <= now and isinstance(attempt.get("question_id"), str):
            rows.append((stamp, index, cid, attempt))
    concepts = {}
    for stamp, _, cid, attempt in sorted(rows, key=lambda row: (row[0], row[1])):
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
        if previous and strong and stamp < previous["due"] and previous["strong_at"] is not None:
            strong_at = previous["strong_at"]
        questions[qid] = {
            "stage": stage,
            "due": due,
            "last": stamp,
            "strong_at": strong_at,
            "confidence": confidence if confidence in {"sure", "unsure", "guess"} else None,
        }
    for concept in concepts.values():
        strong_times = [q["strong_at"] for q in concept["questions"].values() if q["strong_at"] is not None and now - q["strong_at"] <= timedelta(days=30)]
        supported = len(strong_times) >= 2 and max(strong_times) - min(strong_times) >= timedelta(days=1)
        concept["status"] = "supported" if supported else "learning"
        concept["distinct_sure_correct"] = len(strong_times)
        concept["due"] = min(q["due"] for q in concept["questions"].values())
    return concepts


def due_question_ids(questions, history, now=None, compatibility=None):
    """IDs of answered questions whose policy-v1 review time has arrived (in bank order)."""
    now = now or datetime.now(timezone.utc)
    state = learning_state(history, {q.concept_id for q in questions}, now, compatibility)
    due = []
    for question in questions:
        evidence = state.get(question.concept_id, {}).get("questions", {}).get(question.question_id)
        if evidence is not None and evidence["due"] <= now:
            due.append(question.question_id)
    return due


def next_review_time(questions, history, now=None, compatibility=None):
    """Earliest future review time among answered questions, or None."""
    now = now or datetime.now(timezone.utc)
    state = learning_state(history, {q.concept_id for q in questions}, now, compatibility)
    times = [state[q.concept_id]["questions"][q.question_id]["due"] for q in questions
             if q.question_id in state.get(q.concept_id, {}).get("questions", {})]
    future = [t for t in times if t > now]
    return min(future) if future else None


def order_for_review(questions, history, performance, now=None):
    now = now or datetime.now(timezone.utc)
    state = learning_state(history, {q.concept_id for q in questions}, now)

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
