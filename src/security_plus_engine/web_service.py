"""Framework-independent service layer for the web interface (web_app.py).

Learning logic lives in the existing engine; this module only composes it:
  ordering and spaced review  -> main.get_adaptive_question_order, learning.order_for_review / due_question_ids
  evidence and progress       -> learning.learning_state, progress.build_report
  content coverage            -> coverage.item_status / summarize
  lessons                     -> curriculum

Persistence rules for attempts recorded from the browser:
  * The history file is re-read from disk under an exclusive lock immediately before every
    append, so attempts saved by another session are never dropped by a stale copy.
  * Each presented question carries a random attempt_id. Recording the same attempt_id
    twice (double click, Streamlit rerun, resubmitted form) returns the stored record
    instead of appending a duplicate.
  * Unreadable or non-list history raises an error and nothing is written.
  * Writes reuse history.save_history (temporary file, fsync, atomic replace).
Knowledge checks answered in the web Study page are practice only and are not saved.
"""
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from security_plus_engine import coverage, curriculum, history, learning, main as engine, progress

# Looked up at call time so tests (and only tests) can point it at a temporary file.
HISTORY_PATH = history.HISTORY_PATH

DOMAINS = engine.DOMAINS
CONFIDENCE_LABELS = {"sure": "Sure", "unsure": "Unsure", "guess": "Guess"}


class HistoryError(history.HistoryFormatError):
    """Study history cannot be used safely; nothing was written."""


def history_path() -> Path:
    return Path(HISTORY_PATH)


def questions_by_id():
    return {q.question_id: q for q in engine.QUESTIONS}


def assessment_pool(objective=None):
    """Servable assessment questions: knowledge checks and retired items (O-3) excluded."""
    return [q for q in engine.QUESTIONS if q.purpose != "knowledge_check" and not learning.is_retired(q)
            and (objective is None or q.objective_id == objective)]


def read_history(path=None) -> list:
    path = Path(path or history_path())
    try:
        return history.load_history(path)
    except (ValueError, OSError) as exc:  # includes json.JSONDecodeError
        raise HistoryError(f"Could not read study history at {path.resolve()} ({exc}). Nothing was changed.") from exc


def _locked(path):
    return history.locked(Path(path))  # one lock shared with the CLI writers


def new_attempt_id() -> str:
    return uuid.uuid4().hex


def record_attempt(question, answer: int, confidence: str, attempt_id: str, path=None, extras=None, timestamp=None,
                   interface="web"):
    """Append one attempt exactly once. Returns (record, created)."""
    if not isinstance(attempt_id, str) or not attempt_id:
        raise ValueError("attempt_id is required.")
    if question.purpose == "knowledge_check":
        raise ValueError("Knowledge checks are lesson practice and are never saved to quiz history.")
    if not isinstance(answer, int) or not 1 <= answer <= len(question.options):
        raise ValueError(f"Answer must be 1-{len(question.options)}.")
    if confidence not in CONFIDENCE_LABELS:
        raise ValueError("Choose a confidence (sure, unsure or guess) before the answer is revealed.")
    path = Path(path or history_path())
    with _locked(path):
        current = read_history(path)
        for record in current:
            if isinstance(record, dict) and record.get("attempt_id") == attempt_id:
                return record, False
        if learning.unreviewed_question_ids([question]):  # final-run CS-02: unreviewed items are provisional practice
            extras = {**(extras or {}), "provisional": True}
        record = history.create_attempt_record(question, answer=answer,
                                               correct=engine.check_answer(question, answer), confidence=confidence,
                                               extras=extras, timestamp=timestamp)
        record["attempt_id"] = attempt_id
        record["interface"] = interface
        history.save_history(current + [record], path)
    return record, True


def feedback(question, answer: int) -> dict:
    """Everything shown after the reveal; remediation points at the lesson section if one exists."""
    remedy = None
    if not engine.check_answer(question, answer):
        remedy = lesson_section(question.concept_id)
    return {
        "correct": engine.check_answer(question, answer),
        "chosen": answer,
        "correct_answer": question.correct_answer,
        "options": list(question.options),
        "explanation": question.explanation,
        "option_explanations": list(question.option_explanations),
        "selection_explanation": question.selection_explanation,
        "remediation": remedy,
    }


def evidence_context(hist, now=None, near=None):
    """The web's evidence context (CDX3): evidence.build_context over the stored study history `hist`, PBQ history,
    mock history, exposure ledger AND open test-session showings (evidence.open_session_showings; MODES6-02/CYC7: the
    owner attempt stays exempt). A malformed file or session document raises HistoryError (fail closed)."""
    from security_plus_engine import evidence
    try:
        return evidence.build_context(engine.QUESTIONS, hist, read_pbq_history(), read_mock_history(),
                                      read_exposure_ledger(near), now=now or datetime.now(timezone.utc),
                                      session_showings=_open_showings())
    except evidence.MalformedExposure as exc:
        raise HistoryError(str(exc)) from exc


def _open_showings():
    """Open test-session showings for the shared exposure source; malformed session documents raise HistoryError so
    every page shows the error and withholds evidence (never an empty substitute)."""
    from security_plus_engine import evidence
    try:
        return evidence.open_session_showings()
    except evidence.MalformedExposure as exc:
        raise _open_sessions_error()(str(exc)) from exc


def readiness_report(questions, hist, pbq_history, mock_history, weights, now=None, exposure_ledger=None, **kwargs):
    """CYC8-01: the web's readiness report, judged against the SAME exposure source as evidence_context: the stored
    histories, the exposure ledger (default: read here) and open test-session showings. A malformed ledger or session
    document raises HistoryError (pages show it and withhold readiness; fail closed)."""
    from security_plus_engine import evidence, readiness
    ledger = read_exposure_ledger() if exposure_ledger is None else exposure_ledger
    try:
        return readiness.readiness(questions, hist, pbq_history, mock_history, weights,
                                   now or datetime.now(timezone.utc), exposure_ledger=ledger,
                                   session_showings=_open_showings(), **kwargs)
    except evidence.MalformedExposure as exc:
        raise HistoryError(str(exc)) from exc


_OPEN_ERR = []


def _open_sessions_error():
    """An error that is BOTH a HistoryError (pages show it and withhold evidence) and test_sessions.SessionError (the
    modes' documented refusal: nothing written)."""
    if not _OPEN_ERR:
        from security_plus_engine import test_sessions as ts

        class OpenSessionsError(HistoryError, ts.SessionError):
            """Open test-session documents cannot be read; evidence is withheld (fail closed)."""
        _OPEN_ERR.append(OpenSessionsError)
    return _OPEN_ERR[0]


def concept_evidence(concept_id, hist, now=None, *, context):
    """Answer-feedback caption evidence (CDX3-01): `context` (evidence_context) is REQUIRED."""
    return learning.learning_state(hist, {concept_id}, now or context.now,
                                   unreviewed_ids=learning.unreviewed_question_ids(engine.QUESTIONS),
                                   context=context).get(concept_id)


# --- question queues (ordering is the engine's, unchanged) --------------------------------

def _spacing_filtered(ordered, hist, now=None):
    """CX-2: drop items held by the mastery spacing rule (mastery.filter_spacing_holds), as every selection path."""
    from security_plus_engine import mastery
    return mastery.filter_spacing_holds(ordered, engine.QUESTIONS, hist, now, exposures=exposure_map())[0]


def adaptive_queue(hist, objective=None, limit=None):
    queue = engine.get_adaptive_question_order(assessment_pool(), hist)
    if objective:
        queue = [q for q in queue if q.objective_id == objective]
    ids = [q.question_id for q in _spacing_filtered(queue, hist)]
    return ids[:limit] if limit else ids


def review_queue(hist, objective=None, limit=None, now=None):
    pool = assessment_pool(objective)
    due = set(learning.due_question_ids(pool, hist, now))
    if not due:
        return []
    ordered = engine.get_adaptive_question_order([q for q in pool if q.question_id in due], hist)
    ids = [q.question_id for q in _spacing_filtered(ordered, hist, now)]  # due items are seen: never held
    return ids[:limit] if limit else ids


def next_review(hist, objective=None, now=None):
    return learning.next_review_time(assessment_pool(objective), hist, now)


# --- lessons --------------------------------------------------------------------------------

def lesson_ids():
    return [entry["objective_id"] for entry in curriculum.load_index()["modules"]]


def load_lesson(objective_id):
    """A validated module, or raises ValueError with the validation problems (never shown unvalidated)."""
    module = curriculum.load_module(objective_id)
    errors = curriculum.validate_module(module, curriculum.load_blueprint(), engine.QUESTIONS)
    if errors:
        raise ValueError("Lesson failed validation and is not shown: " + "; ".join(errors[:5]))
    return module


def lesson_section(concept_id):
    objective_id = concept_id.split("-")[0]
    if objective_id not in lesson_ids():
        return None
    try:
        module = load_lesson(objective_id)
    except (ValueError, OSError):
        return None
    for concept in module["concepts"]:
        if concept["concept_id"] == concept_id:
            return {"objective_id": objective_id, **concept}
    return None


def knowledge_checks(module):
    """[(section, [questions])] in lesson order, using the module's own section lists."""
    by_id = questions_by_id()
    return [(section, [by_id[qid] for qid in section["knowledge_checks"] if qid in by_id])
            for section in module.get("sections", [])]


# --- dashboard and analytics ----------------------------------------------------------------

def dashboard(hist, now=None, context=None):
    """`context`: evidence_context(hist, now) when the caller already has one; otherwise it is built here from the
    stored PBQ, mock and ledger history (never a partial context)."""
    now = now or datetime.now(timezone.utc)
    context = context or evidence_context(hist, now)
    report = progress.build_report(engine.QUESTIONS, hist, curriculum.load_blueprint(), now=now,
                                   lesson_ids=set(lesson_ids()), context=context)
    domains = []
    for domain_id, info in DOMAINS.items():
        rows = [o for o in report["objectives"] if o["domain"] == domain_id]
        attempts = sum(o["attempts"] for o in rows)
        correct = sum(o["correct"] for o in rows)
        domains.append({
            "domain": domain_id, "name": info["name"], "weight": info["weight"],
            "objectives": len(rows),
            "objectives_with_questions": sum(o["questions"] > 0 for o in rows),
            "objectives_with_lessons": sum(o["has_lesson"] for o in rows),
            "concepts": sum(o["concepts"] for o in rows),
            "concepts_with_questions": sum(o["concepts_with_questions"] for o in rows),
            "supported_concepts": sum(o["supported_concepts"] for o in rows),
            "attempts": attempts, "correct": correct,
            "accuracy": correct / attempts * 100 if attempts else None,
            "weak_objectives": [o["objective_id"] for o in rows if o["status"] == "weak"],
            "due": sum(len(o["due"]) for o in rows),
        })
    report["domains"] = domains
    report["next_steps"] = web_next_steps(report)
    return report


def web_next_steps(report, limit=5):
    """The same priorities as progress.next_steps, phrased for the web pages."""
    steps = []
    due = sum(len(o["due"]) for o in report["objectives"])
    if due:
        steps.append(f"Spaced Review: {due} question(s) are due, weakest concepts first.")
    weak = sorted((o for o in report["objectives"] if o["status"] == "weak"),
                  key=lambda o: (-len(o["weak_concepts"]), o["accuracy"] if o["accuracy"] is not None else 0))
    for o in weak:
        lesson = f"reread its lesson in Study, then " if o["has_lesson"] else ""
        steps.append(f"Objective {o['objective_id']} is weak ({len(o['weak_concepts'])} concept(s)): "
                     f"{lesson}take an Adaptive Quiz filtered to {o['objective_id']}.")
    for o in report["objectives"]:
        if o["status"] == "learning" and o["concepts_unanswered"]:
            steps.append(f"Objective {o['objective_id']}: {o['concepts_unanswered']} concept(s) with questions not yet "
                         f"answered. Take an Adaptive Quiz filtered to {o['objective_id']}.")
    for o in report["objectives"]:
        if o["status"] == "not_started":
            how = "read the lesson in Study, then take" if o["has_lesson"] else "take"
            steps.append(f"Start objective {o['objective_id']} ({o['questions']} question(s)): {how} an Adaptive Quiz.")
    return steps[:limit]


def coverage_summary(hist, context=None):
    """Per-objective content coverage (mapped/taught/assessed/reviewed) plus learner evidence (judged against
    evidence_context: full exposure, the shared rule; CDX3-01)."""
    matrix = coverage.load_matrix()
    errors = coverage.validate_matrix(matrix, curriculum.load_blueprint())
    if errors:
        raise ValueError("The coverage matrix failed validation: " + "; ".join(errors[:5]))
    rows = coverage.item_status(matrix, engine.QUESTIONS, history=hist, context=context or evidence_context(hist))
    return coverage.summarize(rows)


# --- Phase 1 G: PBQ practice, mock exams, adaptive sessions (no Streamlit import) --------------------------------

PBQ_HISTORY_PATH = history.data_dir() / "pbq_history.json"
MOCK_HISTORY_PATH = history.data_dir() / "mock_exam_history.json"
MOCK_PROGRESS_PATH = history.data_dir() / "mock_exam_in_progress.json"


def _read_json_list(path):
    """A JSON list of objects (PBQ / mock history). Unreadable or malformed files raise HistoryError; nothing is written."""
    path = Path(path)
    try:
        return history.load_history(path)
    except (ValueError, OSError) as exc:
        raise HistoryError(f"Could not read {path} ({exc}). It was left untouched.") from exc


def record_pbq_attempt(pbq_item, result, confidence, attempt_id, mode="practice", path=None, interface="web",
                       shown_at=None, content_fingerprint=None, responses=None):
    """Append one PBQ attempt exactly once (idempotent on attempt_id). Returns (record, created). `shown_at` (CDX5,
    mock PBQs): the sitting start, recorded so the shared rule judges the version and exposure at the moment the PBQ
    was shown, not at submission."""
    from security_plus_engine import pbq as pbq_engine
    if not isinstance(attempt_id, str) or not attempt_id:
        raise ValueError("attempt_id is required.")
    if confidence not in CONFIDENCE_LABELS:
        raise ValueError("Choose a confidence before submitting.")
    path = Path(path or PBQ_HISTORY_PATH)
    with _locked(path):
        current = _read_json_list(path)
        for record in current:
            if isinstance(record, dict) and record.get("attempt_id") == attempt_id:
                return record, False
        # round 11 (C1, CYC11-04): the learner's own input is stored, so the record can be regraded (never trusted)
        record = pbq_engine.create_pbq_attempt(pbq_item, result, confidence, mode, responses=responses)
        record["attempt_id"] = attempt_id
        record["interface"] = interface
        if shown_at is not None:
            record["shown_at"] = shown_at
        if content_fingerprint is not None:  # MODES7-02: the version SHOWN (the verdict checks it)
            record["content_fingerprint"] = content_fingerprint
        history.save_history(current + [record], path)
    return record, True


def read_pbq_history(path=None):
    return _read_json_list(path or PBQ_HISTORY_PATH)


def read_mock_history(path=None):
    return _read_json_list(path or MOCK_HISTORY_PATH)


def save_mock_progress(state, path=None):
    """Persist an in-progress mock exam (form, start time, responses, flags) atomically so a refresh can resume it.
    CX-7: the item now shown (position) and every answered item are also appended, idempotently, to the exposure
    ledger next to the progress file, so an exam abandoned or archived later still leaves an exposure trail."""
    path = Path(path or MOCK_PROGRESS_PATH)
    with _locked(path):
        # final-run CS-07: unique O_EXCL temp name (no symlink following), fsync, os.replace
        history.atomic_write_text(path, json.dumps(state), prefix=".mock_exam_in_progress_")
    record_mock_exposures(state, path)


def exposure_ledger_path(near=None):
    """The exposure ledger in the same data directory as `near` (default: the mock progress file's directory)."""
    from security_plus_engine import evidence
    return evidence.ledger_path_near(near or MOCK_PROGRESS_PATH)


def record_mock_exposures(state, near=None, context="mock_exam"):
    """Append exposure rows for a mock state (shown + answered items); never credit. Returns rows written."""
    from security_plus_engine import evidence
    rows = evidence.mock_state_exposures(state, datetime.now(timezone.utc).isoformat(), context)
    return evidence.record_exposures(rows, exposure_ledger_path(near))


def record_adaptive_showing(session_id, attempt_id, question_id, near=None, timestamp=None):
    """MODES7-03: the Adaptive Session item now ON SCREEN, written to the shared exposure ledger before it is displayed
    (idempotent per attempt), tagged with its owner attempt: that attempt's own answer stays eligible, every other
    attempt and mode sees the showing (revealed-repeat / prior-exposure rules, mock "unseen"), and it survives a
    refresh or an abandoned browser session. Never credit."""
    from security_plus_engine import evidence
    row = {"record_type": "exposure", "exposure_id": f"adaptive_shown:{session_id}:{attempt_id}:{question_id}",
           "item_id": question_id, "kind": "mcq", "context": "adaptive_open", "owner_attempt_id": attempt_id,
           "timestamp": timestamp or datetime.now(timezone.utc).isoformat()}  # round 12a: the CLI passes its display time
    # round 11 (C1): the session and the version shown, recorded at write time
    if isinstance(session_id, str) and session_id:
        row["session_id"] = session_id
    q = questions_by_id().get(question_id)
    fp = evidence.content_fingerprint(q) if q is not None else None
    if fp:
        row["content_fingerprint"] = fp
    return evidence.record_exposures([row], exposure_ledger_path(near))


def close_orphaned_adaptive_showings(hist, near=None):
    """MODES8-04: at an Adaptive start, every earlier Adaptive showing still "open" (its owner attempt was never
    answered and never closed, e.g. after a refresh) gets its closing row: spent for selection, like End session.
    Returns the number of rows written. Never credit."""
    from security_plus_engine import evidence
    answered = {a.get("attempt_id") for a in hist if isinstance(a, dict)}
    ledger = read_exposure_ledger(near)
    closed = {r.get("exposure_id", "").replace("adaptive_unanswered:", "", 1) for r in ledger
              if isinstance(r, dict) and r.get("context") == "adaptive_unanswered"}
    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for r in ledger:
        if not (isinstance(r, dict) and r.get("context") == "adaptive_open"):
            continue
        key = str(r.get("exposure_id", "")).replace("adaptive_shown:", "", 1)
        if r.get("owner_attempt_id") in answered or key in closed:
            continue
        rows.append({"record_type": "exposure", "exposure_id": f"adaptive_unanswered:{key}", "item_id": r["item_id"],
                     "kind": "mcq", "context": "adaptive_unanswered", "sitting": key.split(":", 1)[0],
                     "timestamp": now})
    return evidence.record_exposures(rows, exposure_ledger_path(near)) if rows else 0


def record_adaptive_unanswered(session_id, attempt_id, question_id, near=None):
    """MODES7-03: an Adaptive Session item that was displayed and then left unanswered (End session / Choose another
    question): a closing exposure row (the item is now spent for selection, like Sequential's drop). Never credit."""
    from security_plus_engine import evidence
    row = {"record_type": "exposure", "exposure_id": f"adaptive_unanswered:{session_id}:{attempt_id}:{question_id}",
           "item_id": question_id, "kind": "mcq", "context": "adaptive_unanswered", "sitting": session_id,
           "timestamp": datetime.now(timezone.utc).isoformat()}
    return evidence.record_exposures([row], exposure_ledger_path(near))


def read_exposure_ledger(near=None):
    """Exposure-ledger rows ([] when absent); a malformed ledger raises HistoryError and is left untouched."""
    return _read_json_list(exposure_ledger_path(near))


def concept_mastery(questions, history, pbq_history=(), now=None, near=None, mock_history=None, **kwargs):
    """The ONE mastery call for every web display (Readiness stage counts, Objective Mastery, Today plan): the same
    exposure inputs the adaptive engine gets (exposure_map: stored mocks + the exposure ledger), so a page can never
    show "demonstrated" where the engine would not (independent verification of CX-2, review-codex-fixes.md)."""
    from security_plus_engine import mastery
    return mastery.concept_mastery(questions, history, pbq_history, now,
                                   exposures=exposure_map(near, mock_history), **kwargs)


def exposure_map(near=None, mock_history=None):
    """{item_id: [times]} from the exposure ledger and stored mocks, for adaptive selection and mastery (CX-4/CX-7).
    CDX4-02: fails CLOSED: a malformed ledger or mock history raises HistoryError (never an empty substitute, which
    would drop exposures and let revealed repeats count); pages show the error and withhold evidence."""
    from security_plus_engine import evidence
    ledger = read_exposure_ledger(near)
    mocks = read_mock_history() if mock_history is None else mock_history
    # MODES6-02/CYC7: open test-session showings join the one exposure source (owner attempt exempt; fail closed)
    try:
        return evidence.consumer_context((), mock=mocks, ledger=ledger, session_showings=_open_showings(),
                                         now=datetime.now(timezone.utc)).exposures  # round 12a (K4)
    except evidence.MalformedExposure as exc:
        raise HistoryError(str(exc)) from exc


def parse_rule_lines(task_view, text):
    """Final-run WA-02: parse rule-table text strictly, before anything is graded or saved.

    One rule per non-blank line: action then every match field, separated by spaces. Each line must have exactly that many values, each one allowed for its column. Returns
    (rules, problems); `problems` lists every bad line in plain language and is empty when the input is usable."""
    fields = ["action"] + list(task_view.get("match_fields") or [])
    columns = task_view.get("columns") or {}
    rules, problems = [], []
    lines = [line for line in str(text or "").splitlines() if line.strip()]
    for n, line in enumerate(lines, 1):
        tokens = line.split()
        if len(tokens) != len(fields):
            problems.append(f"line {n} ('{line.strip()}') has {len(tokens)} values; expected {len(fields)} separated "
                            "by spaces: " + " ".join(fields))
            continue
        bad = [f"{f} '{v}' (allowed: {', '.join(columns.get(f, []))})" for f, v in zip(fields, tokens)
               if v not in columns.get(f, [])]
        if bad:
            problems.append(f"line {n} ('{line.strip()}'): unknown " + "; ".join(bad))
            continue
        rules.append(dict(zip(fields, tokens)))
    limit = task_view.get("max_rules")
    if isinstance(limit, int) and len(lines) > limit:
        problems.append(f"{len(lines)} rules entered; at most {limit} are allowed")
    return rules, problems


def incomplete_pbq_tasks(view, responses):
    """Final-run WA-01: task IDs that are blank or only partly answered (a match item or numeric field left empty,
    or no selection / no rule at all). The PBQ page asks for confirmation before grading such a submission."""
    responses = responses if isinstance(responses, dict) else {}
    out = []
    for task in view.get("tasks", []):
        value = responses.get(task["task_id"])
        kind = task["kind"]
        if kind == "match":
            done = isinstance(value, dict) and all(value.get(i["id"]) for i in task.get("items", []))
        elif kind == "numeric":
            done = isinstance(value, dict) and all(str(value.get(f["id"]) or "").strip() for f in task.get("fields", []))
        elif kind == "order":
            done = isinstance(value, list) and len(value) == len(task.get("items", []))
        else:  # multi_select, rule_table
            done = isinstance(value, list) and bool(value)
        if not done:
            out.append(task["task_id"])
    return out


def _pbq_task_value_ok(value):
    """Shapes the PBQ widgets produce: list of ids, {item: id}, {field: text} or a list of {column: value} rules."""
    if isinstance(value, dict):
        return all(isinstance(k, str) and isinstance(v, str) for k, v in value.items())
    if isinstance(value, list):
        return all(isinstance(x, str) for x in value) or all(
            isinstance(x, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in x.items()) for x in value)
    return False


def _mock_progress_problem(state, question_ids, pbq_ids):
    """Why an in-progress mock file cannot be resumed, or None if it can."""
    from security_plus_engine.learning import utc_time
    if not isinstance(state, dict):
        return "not a JSON object"
    form = state.get("form")
    items = form.get("items") if isinstance(form, dict) else None
    if not isinstance(items, list) or not items:
        return "no form items"
    if not isinstance(form.get("duration_minutes"), int) or isinstance(form.get("duration_minutes"), bool) \
            or not 0 < form["duration_minutes"] <= 600 or "seed" not in form or "exam_code" not in form:
        return "form is missing duration_minutes (1-600), seed or exam_code"
    if not isinstance(state.get("started_at"), str) or utc_time(state.get("started_at")) is None:
        return "missing or invalid started_at"
    from datetime import timedelta
    start = utc_time(state["started_at"])  # the page uses the same UTC value (audit G1 D5: offsets bypassed this)
    try:
        start + timedelta(minutes=form["duration_minutes"] + 1)
    except OverflowError:
        return "started_at is out of range"
    if start > datetime.now(timezone.utc) + timedelta(minutes=5):
        return "started_at is in the future"
    for name, kind in (("responses", dict), ("confidence", dict), ("flagged", list)):
        if not isinstance(state.get(name), kind):
            return f"missing or invalid {name}"
    n = len(items)

    def index_ok(v):
        return isinstance(v, int) and not isinstance(v, bool) and 0 <= v < n

    pos = state.get("position")
    if not index_ok(pos):
        return "invalid position"
    for it in items:
        if not isinstance(it, dict) or not isinstance(it.get("id"), str) or it.get("kind") not in {"mcq", "pbq"} \
                or not isinstance(it.get("unseen"), bool):
            return f"malformed item {it!r}"
        known = question_ids if it["kind"] == "mcq" else pbq_ids
        if known is not ... and it["id"] not in known:
            return f"item {it['id']} is not in the current bank"
    for name in ("responses", "confidence"):
        for k, v in state[name].items():
            # canonical ASCII indexes only ("1", not "01", "٠" or "１"): the page and the scorer must agree
            if not (isinstance(k, str) and k.isascii() and k.isdigit() and k == str(int(k)) and int(k) < n):
                return f"invalid {name} key {k!r}"
            if name == "confidence" and v not in CONFIDENCE_LABELS:
                return f"invalid confidence {v!r}"
            if name == "responses":
                mcq = items[int(k)]["kind"] == "mcq"
                if mcq and not (isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 4):
                    return f"invalid answer {v!r} for item {int(k) + 1}"
                if not mcq and not (isinstance(v, dict) and all(_pbq_task_value_ok(t) for t in v.values())):
                    return f"invalid PBQ response for item {int(k) + 1}"
    if not all(index_ok(v) for v in state["flagged"]):
        return "invalid flagged entries"
    return None


def load_mock_progress(path=None, question_ids=..., pbq_ids=...):
    """The saved in-progress mock, or None if there is none. An unreadable or unresumable file is never overwritten or
    deleted: it is renamed to <name>.corrupt-<timestamp> and HistoryError explains where it went."""
    path = Path(path or MOCK_PROGRESS_PATH)
    if not path.exists():
        return None
    pending = []  # CX-7: exposure rows of a state moved aside, written after the lock is released
    try:
        with _locked(path):  # a save from another tab cannot land between the check and the move-aside
            return _load_mock_progress_locked(path, question_ids, pbq_ids, pending)
    finally:
        if pending:
            from security_plus_engine import evidence
            try:
                evidence.record_exposures(pending, exposure_ledger_path(path))
            except (ValueError, OSError):
                pass  # a malformed ledger is left untouched; the moved-aside file still holds the items


def _exposure_safe_state(state):
    """MODES6-05 (round 6): the identifiable showings of a MALFORMED in-progress mock, in the shape the exposure
    writer expects (items: a list of {"id": str, "kind"}; responses: a dict; position: an int; started_at and seed as
    found). Every item that can still be identified keeps its exposure trail; anything unusable is dropped instead
    of crashing the recovery (the file itself is kept unchanged and the learner is told)."""
    form = state.get("form") if isinstance(state.get("form"), dict) else {}
    items = form.get("items") if isinstance(form.get("items"), list) else []
    items = [it if isinstance(it, dict) and isinstance(it.get("id"), str) else {} for it in items]
    responses = state.get("responses") if isinstance(state.get("responses"), dict) else {}
    pos = state.get("position")
    return {"form": {"items": items, "seed": form.get("seed") if isinstance(form.get("seed"), (int, str)) else None},
            "started_at": state.get("started_at") if isinstance(state.get("started_at"), str) else None,
            "responses": {k: v for k, v in responses.items() if isinstance(k, str)},
            "position": pos if isinstance(pos, int) and not isinstance(pos, bool) else None}


def _load_mock_progress_locked(path, question_ids, pbq_ids, pending=None):
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None  # another tab moved it aside a moment ago
    except ValueError:
        state, problem = None, "not valid JSON"
    except OSError as exc:  # a directory or no permission: cannot be read or safely moved; leave it and say so
        raise HistoryError(f"The saved mock exam at {path} cannot be read ({type(exc).__name__}). It was left in place; "
                           f"fix its permissions or move it aside.") from exc
    else:
        try:
            problem = _mock_progress_problem(state, question_ids, pbq_ids)
        except (ValueError, TypeError, AttributeError, KeyError, OverflowError) as exc:
            problem = f"unexpected structure ({type(exc).__name__})"
    if problem is None:
        return state
    if pending is not None and isinstance(state, dict):
        from security_plus_engine import evidence
        pending.extend(evidence.mock_state_exposures(_exposure_safe_state(state), datetime.now(timezone.utc).isoformat(),
                                                     "mock_exam_set_aside"))
    import uuid
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    kept = path.with_name(f"{path.name}.corrupt-{stamp}-{uuid.uuid4().hex[:8]}")
    if kept.exists():  # never overwrite an earlier kept copy
        raise HistoryError(f"The saved mock exam could not be resumed ({problem}) and was left in place at {path}.")
    try:
        os.link(path, kept)  # link + unlink: fails instead of overwriting an existing target
        path.unlink()
    except FileNotFoundError:
        return None
    except OSError as exc:  # e.g. a filesystem without hard links: leave the file where it is
        raise HistoryError(f"The saved mock exam could not be resumed ({problem}); it was left in place at {path} "
                           f"({type(exc).__name__}).") from exc
    raise HistoryError(f"The saved mock exam could not be resumed ({problem}). It was kept unchanged as {kept}.")


def append_mock_record(result_record, path=None):
    """Append a mock result once (keyed by started_at + seed) under the shared lock. Returns created."""
    path = Path(path or MOCK_HISTORY_PATH)
    with _locked(path):
        current = _read_json_list(path)
        key = (result_record.get("started_at"), result_record.get("seed"))
        if any((r.get("started_at"), r.get("seed")) == key for r in current):
            return False
        history.save_history(current + [result_record], path)
    return True


def finish_mock(result_record, path=None, progress_path=None):
    """Append the mock result once (keyed by started_at + seed) and remove the in-progress file."""
    append_mock_record(result_record, path)
    progress = Path(progress_path or MOCK_PROGRESS_PATH)
    with _locked(progress):  # removal also takes the shared lock (backups list files under it)
        progress.unlink(missing_ok=True)


# --- Readiness Tracker + external benchmark log (issue #2; docs/readiness-tracker.md) -------------------------------

def benchmark_log_path():
    """The learner's external benchmark log, next to the study history (a separate, new file)."""
    from security_plus_engine import benchmark_log
    return history_path().with_name(benchmark_log.FILE_NAME)


def tracker_report(hist, now=None):
    """The Readiness Tracker over the stored histories through the same readers and exposure source every page uses
    (PBQ, mock, exposure ledger, open test-session showings). Malformed evidence files raise HistoryError (fail
    closed); an unreadable guided-study progress file or benchmark log only withholds that section. Writes nothing."""
    from security_plus_engine import benchmark_log, evidence, readiness_tracker as rt, workflow
    now = now or datetime.now(timezone.utc)
    pbq_history, mocks, ledger = read_pbq_history(), read_mock_history(), read_exposure_ledger()
    showings = _open_showings()
    lp, lp_err = rt._read_learning_progress(history_path().with_name("learning_progress.json"), workflow)
    bm, bm_err = rt._read_benchmarks(benchmark_log_path(), benchmark_log)
    try:
        return rt.build_tracker(list(questions_by_id().values()), hist, pbq_history, mocks, ledger, now=now,
                                session_showings=showings, learning_progress=lp, learning_progress_error=lp_err,
                                benchmarks=bm, benchmark_error=bm_err, lesson_ids=set(lesson_ids()))
    except evidence.MalformedExposure as exc:
        raise HistoryError(str(exc)) from exc


def record_benchmark(provider, taken_on, score, domains=None, notes=None, benchmark_id=None, now=None):
    """Append one benchmark record (idempotent on benchmark_id: a rerun or double click stores one record).
    Raises benchmark_log.BenchmarkError for invalid input and HistoryError for a malformed log (left untouched)."""
    from security_plus_engine import benchmark_log
    record = benchmark_log.make_record(provider, taken_on, score, domains or {}, notes, now=now,
                                       benchmark_id=benchmark_id)
    try:
        return benchmark_log.append_benchmark(record, benchmark_log_path())
    except benchmark_log.BenchmarkError:
        raise
    except (ValueError, OSError) as exc:
        raise HistoryError(f"Could not use the benchmark log at {benchmark_log_path()} ({exc}). It was left "
                           "untouched.") from exc
