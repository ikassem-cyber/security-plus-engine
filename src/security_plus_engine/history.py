import os
import tempfile
import json
from pathlib import Path

from datetime import datetime, timezone

LEARNING_POLICY_VERSION = 1

HISTORY_PATH = Path("data/user/study_history.json")


def load_history(path: Path = HISTORY_PATH) -> list[dict]:
    """Load previous question attempts from local JSON storage."""

    if not path.exists():
        return []

    with path.open("r", encoding="utf-8") as file:
        history = json.load(file)

    if not isinstance(history, list):
        raise ValueError("Study history must contain a list.")

    return history



def save_history(
    history: list[dict],
    path: Path = HISTORY_PATH,
) -> None:
    """Atomically save question attempts to local JSON storage."""

    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".study_history_",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)

            json.dump(history, file, indent=2)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temporary_path, path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)



def create_attempt_record(
    question,
    answer: int,
    correct: bool,
    confidence: str | None = None,
) -> dict:
    """Create a timestamped record of a question attempt."""

    if confidence not in {None, "sure", "unsure", "guess"}:
        raise ValueError("Confidence must be sure, unsure, guess, or unknown (None).")

    record = {
        "confidence": confidence,
        "mastery_evidence": {"policy_version": LEARNING_POLICY_VERSION, "sure_correct": correct is True and confidence == "sure"},
        "question_id": question.question_id,
        "objective_id": question.objective_id,
        "concept_id": question.concept_id,
        "difficulty": question.difficulty,
        "answer": answer,
        "correct": correct,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    revision = load_history_compatibility()["semantic_revisions"].get(question.concept_id)
    if revision is not None:
        record["concept_revision"] = revision
    return record


def load_history_compatibility() -> dict:
    """Read explicit identity/revision policy; never infer equivalence from names."""
    path = Path(__file__).resolve().parent / "data/sy0_701_objectives.json"
    return json.loads(path.read_text(encoding="utf-8"))["history_compatibility"]


def summarize_historical_evidence(
    history: list[dict],
    valid_concept_ids: set[str],
    compatibility: dict | None = None,
) -> dict:
    """Summarize current and legacy meanings without altering raw attempts.

    Each row contributes once, to exactly one bucket. Equivalent IDs are folded
    into the current identity; different semantic revisions are never merged.
    """
    rules = load_history_compatibility() if compatibility is None else compatibility
    equivalents = rules.get("equivalent_concept_ids", {})
    revisions = rules.get("semantic_revisions", {})
    buckets = {"current": {}, "legacy": {}}
    for attempt in history:
        raw_id = attempt["concept_id"]
        concept_id = equivalents.get(raw_id, raw_id)
        if concept_id not in valid_concept_ids:
            continue
        revision = revisions.get(concept_id)
        matches_revision = type(attempt.get("concept_revision")) is int and attempt["concept_revision"] == revision
        kind = "legacy" if revision is not None and not matches_revision else "current"
        result = buckets[kind].setdefault(concept_id, {"correct": 0, "total": 0, "accuracy": 0.0})
        result["total"] += 1
        result["correct"] += bool(attempt["correct"])
    for bucket in buckets.values():
        for result in bucket.values():
            result["accuracy"] = result["correct"] / result["total"] * 100
    return buckets


def calculate_historical_concept_performance(
    history: list[dict],
    valid_concept_ids: set[str],
) -> dict:
    """Return current-meaning accuracy used by adaptive ordering."""
    return summarize_historical_evidence(history, valid_concept_ids)["current"]
