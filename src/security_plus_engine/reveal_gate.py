"""THE reveal gate (repair rounds 5-6; structural fix A of docs/completion/modes/root-cause-reveal-and-schema.md).

Every piece of displayable feedback (an answer key, the explanation of each option, the BEST/MOST note, a graded
PBQ's solutions and debrief, an answer review row) that any page shows is BUILT here and only here; the service
layer (test_sessions.score_session / mock_review) returns verdict-only references.

Order inside every entry point (round 6, MODES6-06): (1) validate and build the whole payload in memory (pure;
any failure raises before anything is written), (2) record the reveal-time exposure through the existing ledger
(evidence.record_exposures: locked, idempotent per minute bucket, never credit), (3) return the payload. If (2)
fails the call raises and nothing is revealed (fail closed). Pages keep only REFERENCES in st.session_state and call
the gate on every render, so a later re-render records that later reveal (MODES5-01).

A payload is produced only for the version that was shown/answered (`shown_fingerprint`); a revised, removed or
version-unknown item is withheld with the saved verdict. No Streamlit import; no evidence, mastery or policy logic.
tests/test_reveal_gate.py scans web_app.py, test_sessions.py and the rest of src for any other producer.
"""
from __future__ import annotations

from security_plus_engine import evidence, test_sessions as ts, web_service as ws

SessionError = ts.SessionError

WITHHELD_NOTES = {
    ("revised", True): "This item was revised after you answered it, so its answer review is withheld (the current "
                       "version could contradict how your answer was scored). Your saved result stands as recorded.",
    ("revised", False): "This item was revised after it was planned or shown, so its content is withheld here.",
    ("removed", True): "This item is no longer in the question bank, so its content is withheld. Your saved result "
                       "stands as recorded.",
    ("removed", False): "This item is no longer in the question bank, so its content is withheld.",
}


# --------------------------------------------------------------------------- pure builders (no writes)
# MODES7-04: PRIVATE. They return keys and record nothing, so pages may never call them; only the recording entry
# points below (question_feedback, pbq_feedback, session_item_feedback, session_review, mock_review) are public.
# test_sessions (the service layer) builds its pre-commit payloads with them, then commits through the gate.

def _prepare_question(q, chosen):
    """The full feedback for one MCQ answer (pure): key, every option's explanation, BEST/MOST note, lesson pointer,
    the prompt shown."""
    if not isinstance(chosen, int) or isinstance(chosen, bool) or not 1 <= chosen <= len(q.options):
        raise SessionError("Invalid answer reference.")
    return {**ws.feedback(q, chosen), "prompt": q.prompt, "question_id": q.question_id}


def _prepare_pbq(result):
    """A graded PBQ result as displayed (pure): it must have the structure the renderer reads."""
    if not ts._pbq_result_ok(result):
        raise SessionError("The PBQ result cannot be shown (malformed).")
    return result


def _content_row(q, chosen, confidence):
    """The full answer-review row for one MCQ (pure): key, the explanation of EVERY option, BEST/MOST note."""
    explanations = list(q.option_explanations)
    return {"kind": "mcq", "id": q.question_id, "objective_id": q.objective_id, "concept_id": q.concept_id,
            "prompt": q.prompt, "options": list(q.options), "chosen": chosen, "confidence": confidence,
            "correct_answer": q.correct_answer, "correct": chosen == q.correct_answer if chosen else None,
            "explanation": q.explanation, "option_explanations": explanations,
            "every_option_explained": len(explanations) == len(q.options) and all(
                isinstance(e, str) and e.strip() for e in explanations),
            "selection_explanation": q.selection_explanation or None}


def _review_entry(ref, questions_by_id=None):
    """A displayable review row for a verdict-only reference (pure). The verdict is always the SAVED one; content is
    attached only when the bank's current version equals the saved/shown fingerprint, else withheld."""
    by_id = questions_by_id or ws.questions_by_id()
    q = by_id.get(ref["id"])
    answered = bool(ref["answered"])
    status = "removed" if q is None else (
        "revised" if not ref.get("saved_fingerprint") or evidence.content_fingerprint(q) != ref["saved_fingerprint"]
        else None)
    if status:
        row = {k: ref[k] for k in ("kind", "id", "objective_id", "concept_id", "answered", "chosen", "confidence",
                                   "correct")}
        row.update(withheld=status, note=WITHHELD_NOTES[(status, answered)])
        if status == "revised" and answered:
            row["revised_since_answered"] = True
        return row
    row = _content_row(q, ref["chosen"] if answered else None, ref["confidence"])
    row.update(answered=answered, correct=ref["correct"], objective_id=ref["objective_id"],
               concept_id=ref["concept_id"])
    return row


def _review_rows(refs, saved_pbq_results=None, regrade_pbq=None, questions_by_id=None):
    """Displayable rows for a whole review (pure). PBQ rows get their saved grade (sessions) or a regrade of the
    learner's saved input at the version shown (mocks); otherwise they are withheld."""
    rows = []
    for ref in refs:
        if ref["kind"] == "pbq":
            row = dict(ref)
            result = (saved_pbq_results or {}).get(ref.get("index"))
            if result is None and regrade_pbq is not None:
                result = regrade_pbq(ref)
            if result is not None:
                row["result"] = _prepare_pbq(result)
            elif ref.get("answered"):
                row.update(withheld="revised", note="This PBQ's solutions are withheld: the version you answered "
                                                    "can no longer be reconstructed.")
            else:  # MODES7-01: never a silent row
                row.update(note="Not answered, so there is no graded result to review. Practise it in PBQ Practice "
                                "(graded with every task explained) to see its solutions.")
            rows.append(row)
        else:
            rows.append(_review_entry(ref, questions_by_id))
    return rows


# --------------------------------------------------------------------------- commit

def record_reveal(where, sitting, items, *, reveal_kind=None):
    """Record the reveal-time exposure for [(ref, item_id, kind)] (the commit step; raises on failure). Round 14 (A3):
    the caller declares the reveal kind ("immediate" answer feedback, "results" page, "mock_review")."""
    return ts.reveal_exposure(where, sitting, items, ts.minute_bucket(), reveal_kind=reveal_kind)


# --------------------------------------------------------------------------- entry points: build, then record, then return

def question_feedback(question_id, chosen, *, where, sitting, ref, shown_fingerprint=None, attempt_id=None,
                      reveal_kind=None):
    """Feedback for one MCQ answer. `shown_fingerprint` (the version answered) is required for assessment items; a
    different current version is refused (it would describe another question). Knowledge checks (never evidence)
    record nothing. Round 11 (C1): the reveal row names the answer it reveals (`attempt_id`, default `ref` when it is
    an attempt id string) and the version shown."""
    q = ws.questions_by_id().get(question_id)
    if q is None:
        raise SessionError(f"{question_id} is no longer in the question bank; its feedback is withheld.")
    assessment = getattr(q, "purpose", "assessment") == "assessment"
    if assessment and (shown_fingerprint is None or evidence.content_fingerprint(q) != shown_fingerprint):
        raise SessionError(f"{question_id} was revised after it was answered (or the version shown is unknown); its "
                           "feedback is withheld (your saved result stands).")
    payload = _prepare_question(q, chosen)
    if assessment:
        owner = attempt_id if attempt_id is not None else (ref if isinstance(ref, str) else None)
        record_reveal(where, sitting, [(ref, q.question_id, "mcq", owner, shown_fingerprint)], reveal_kind=reveal_kind)
    return payload


def pbq_feedback(pbq_id, responses, *, where, sitting, ref, shown_fingerprint=None, reveal_kind=None):
    """The graded result of a PBQ submission, regraded from the learner's saved INPUT at the version shown."""
    from security_plus_engine import pbq as pbq_engine
    item = ts.load_pbqs().get(pbq_id)
    if item is None:
        raise SessionError(f"{pbq_id} is no longer available; its feedback is withheld.")
    if shown_fingerprint is None or shown_fingerprint not in evidence.pbq_fingerprints(item):  # MODES8-01
        raise SessionError(f"{pbq_id} was revised after it was answered (or the version shown is unknown); its "
                           "feedback is withheld.")
    payload = _prepare_pbq(pbq_engine.grade(item, responses if isinstance(responses, dict) else {}))
    record_reveal(where, sitting, [(ref, pbq_id, "pbq", ref if isinstance(ref, str) else None, shown_fingerprint)],
                  reveal_kind=reveal_kind)
    return payload


def session_item_feedback(mode, session_id, index):
    """Feedback for an answered item of a fixed-form session, from the SAVED session: the MCQ key for the version
    answered, or the saved PBQ grade. Refused before the end in end-of-session-feedback mode (MODES5-02)."""
    state = ts.load_session(mode)
    if not state or state["session_id"] != session_id:
        raise SessionError("This session is no longer the saved one; nothing is shown.")
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(state["items"]):
        raise SessionError("Invalid item.")
    if state["settings"]["feedback"] == "end" and state["status"] == "in_progress":
        raise SessionError("Feedback for this session comes at the end.")
    resp = state["responses"].get(str(index))
    if resp is None:
        raise SessionError("This item has not been answered; nothing is revealed.")
    it = state["items"][index]
    if it["kind"] == "mcq":
        return question_feedback(it["id"], resp["answer"], where=f"{mode}_immediate", sitting=session_id, ref=index,
                                 shown_fingerprint=resp.get("content_fingerprint"),
                                 attempt_id=ts._answered_attempt(state, index), reveal_kind="immediate")
    payload = _prepare_pbq(resp["result"])
    record_reveal(f"{mode}_immediate", session_id, [(index, it["id"], "pbq", ts._answered_attempt(state, index),
                                                     resp.get("content_fingerprint"))], reveal_kind="immediate")
    return payload


def session_review(state):
    """A session's results with the full answer review: verdicts computed from the saved session, every display row
    built (pure), then the reveal of every item recorded, then returned. Refused for an unfinished end-of-session-
    feedback session (MODES6-04)."""
    saved = ts.load_session(state.get("mode")) if isinstance(state, dict) else None
    if not saved or saved["session_id"] != state.get("session_id"):
        raise SessionError("This session is no longer the saved one; nothing is shown.")
    if saved["settings"]["feedback"] == "end" and saved["status"] == "in_progress":
        raise SessionError("This session's answers are revealed only when it is finished.")
    result = ts.score_session(saved)
    saved_results = {int(k): r["result"] for k, r in saved["responses"].items()
                     if saved["items"][int(k)]["kind"] == "pbq"}
    rows = _review_rows(result["review"], saved_pbq_results=saved_results)
    ts.record_review_reveal(saved)
    return {**result, "review": rows, "withheld": sum(1 for r in rows if r.get("withheld"))}


def mock_review(record):
    """A submitted mock's weak concepts, full review (MCQs and, MODES6-03, PBQ solutions/debrief regraded from the
    learner's saved input at the form's shown version) and the missed list: built first, then every reveal
    recorded, then returned."""
    from security_plus_engine import pbq as pbq_engine
    refs = ts.mock_review(record)
    inputs = record.get("pbq_inputs") or {}
    pbqs = ts.load_pbqs()

    def regrade(ref):
        saved = inputs.get(str(ref.get("index")))
        item = pbqs.get(ref["id"])
        if not saved or item is None or not saved.get("content_fingerprint") \
                or saved["content_fingerprint"] not in evidence.pbq_fingerprints(item):  # MODES8-01
            return None
        if not isinstance(saved.get("responses"), dict):
            return None  # MODES7-01: an unanswered PBQ gets an explicit note in _review_rows (no misleading regrade)
        return pbq_engine.grade(item, saved["responses"])
    rows = _review_rows(refs["review"], regrade_pbq=regrade)
    missed = [r for r in rows if r["kind"] == "mcq" and r["correct"] is not True]
    ts.record_mock_reveal(record)
    return {"weak_concepts": refs["weak_concepts"], "review": rows, "missed": missed}


for _name in ("question_feedback", "pbq_feedback", "session_item_feedback", "session_review", "mock_review",
              "record_reveal"):
    globals()[_name] = ts._boundary(globals()[_name])  # the same pre-commit boundary
del _name
