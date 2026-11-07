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
import fcntl
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from security_plus_engine import coverage, curriculum, history, learning, main as engine, progress

# Looked up at call time so tests (and only tests) can point it at a temporary file.
HISTORY_PATH = history.HISTORY_PATH

DOMAINS = engine.DOMAINS
CONFIDENCE_LABELS = {"sure": "Sure", "unsure": "Unsure", "guess": "Guess"}


class HistoryError(RuntimeError):
    """Study history cannot be used safely; nothing was written."""


def history_path() -> Path:
    return Path(HISTORY_PATH)


def questions_by_id():
    return {q.question_id: q for q in engine.QUESTIONS}


def assessment_pool(objective=None):
    return [q for q in engine.QUESTIONS if q.purpose != "knowledge_check"
            and (objective is None or q.objective_id == objective)]


def read_history(path=None) -> list:
    path = Path(path or history_path())
    try:
        return history.load_history(path)
    except (ValueError, OSError) as exc:  # includes json.JSONDecodeError
        raise HistoryError(f"Could not read study history at {path.resolve()} ({exc}). Nothing was changed.") from exc


@contextmanager
def _locked(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.parent / ".study_history.lock"
    with open(lock_path, "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def new_attempt_id() -> str:
    return uuid.uuid4().hex


def record_attempt(question, answer: int, confidence: str, attempt_id: str, path=None):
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
        record = history.create_attempt_record(question, answer=answer,
                                               correct=engine.check_answer(question, answer), confidence=confidence)
        record["attempt_id"] = attempt_id
        record["interface"] = "web"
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


def concept_evidence(concept_id, hist, now=None):
    return learning.learning_state(hist, {concept_id}, now).get(concept_id)


# --- question queues (ordering is the engine's, unchanged) --------------------------------

def adaptive_queue(hist, objective=None, limit=None):
    queue = engine.get_adaptive_question_order(assessment_pool(), hist)
    if objective:
        queue = [q for q in queue if q.objective_id == objective]
    ids = [q.question_id for q in queue]
    return ids[:limit] if limit else ids


def review_queue(hist, objective=None, limit=None, now=None):
    pool = assessment_pool(objective)
    due = set(learning.due_question_ids(pool, hist, now))
    if not due:
        return []
    ordered = engine.get_adaptive_question_order([q for q in pool if q.question_id in due], hist)
    ids = [q.question_id for q in ordered]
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

def dashboard(hist, now=None):
    now = now or datetime.now(timezone.utc)
    report = progress.build_report(engine.QUESTIONS, hist, curriculum.load_blueprint(), now=now,
                                   lesson_ids=set(lesson_ids()))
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


def coverage_summary(hist):
    """Per-objective content coverage (mapped/taught/assessed/reviewed) plus learner evidence."""
    matrix = coverage.load_matrix()
    errors = coverage.validate_matrix(matrix, curriculum.load_blueprint())
    if errors:
        raise ValueError("The coverage matrix failed validation: " + "; ".join(errors[:5]))
    rows = coverage.item_status(matrix, engine.QUESTIONS, history=hist)
    return coverage.summarize(rows)
