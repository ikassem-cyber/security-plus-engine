import os
import tempfile
import json
from contextlib import contextmanager
from pathlib import Path

from datetime import datetime, timezone

LEARNING_POLICY_VERSION = 1

def data_dir() -> Path:
    """Learner-data directory: data/user (default, relative to the working directory) or SPE_DATA_DIR when set.
    SPE_DATA_DIR exists so demos, pilots and tests can run against a separate directory of synthetic data."""
    return Path(os.environ.get("SPE_DATA_DIR") or "data/user")


HISTORY_PATH = data_dir() / "study_history.json"


class HistoryFormatError(ValueError):
    """A history file is unreadable or malformed; it is left untouched and nothing is written."""


def load_history(path: Path = HISTORY_PATH) -> list[dict]:
    """Load previous attempts from local JSON storage. The file must be a JSON list of objects; anything else raises
    HistoryFormatError (a ValueError) before any work starts, and the file is never modified."""

    path = Path(path)
    if not path.exists():
        return []

    try:
        with path.open("r", encoding="utf-8") as file:
            history = json.load(file)
    except json.JSONDecodeError as exc:
        raise HistoryFormatError(f"{path} is not valid JSON ({exc}); it was left untouched.") from exc
    except UnicodeDecodeError as exc:
        raise HistoryFormatError(f"{path} is not UTF-8 text; it was left untouched.") from exc
    except FileNotFoundError:
        return []  # removed between the check and the read
    except OSError as exc:  # a directory, no permission, I/O error: say so instead of a traceback
        raise HistoryFormatError(f"{path} cannot be read ({type(exc).__name__}: {exc.strerror or exc}); "
                                 f"it was left untouched.") from exc

    if not isinstance(history, list):
        raise HistoryFormatError(f"{path} must contain a JSON list; it was left untouched.")
    bad = [i for i, entry in enumerate(history) if not isinstance(entry, dict)]
    if bad:
        raise HistoryFormatError(f"{path} has {len(bad)} entr{'y that is' if len(bad) == 1 else 'ies that are'} not JSON objects "
                                 f"(first at position {bad[0]}); it was left untouched.")

    return history


@contextmanager
def locked(path: Path):
    """Exclusive advisory lock shared by every writer of the files in path's directory (CLI and web alike)."""
    import fcntl
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.parent / ".study_history.lock", "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def append_record(record: dict, path: Path = HISTORY_PATH, key: str = "attempt_id"):
    """Append one record under the lock, re-reading the file first so concurrent appends are never lost.
    Idempotent: if a record with the same `key` value exists, nothing is written. Returns (record, created)."""
    path = Path(path)
    ident = record.get(key)
    if not isinstance(ident, str) or not ident:
        raise ValueError(f"record needs a non-empty {key!r} for an idempotent append")
    with locked(path):
        current = load_history(path)
        for existing in current:
            if existing.get(key) == ident:
                return existing, False
        save_history(current + [record], path)
    return record, True



def save_history(
    history: list[dict],
    path: Path = HISTORY_PATH,
) -> None:
    """Atomically save question attempts to local JSON storage."""
    atomic_write_text(path, json.dumps(history, indent=2), prefix=".study_history_")


def atomic_write_text(path, text: str, prefix: str = ".spe_", preserve_mode: bool = False) -> None:
    """Write `text` to `path` atomically: a uniquely named temp file in the same directory (created with O_EXCL, so
    a planted symlink is never followed), flushed and fsynced, then os.replace().

    Final-run CS-06: the file mode is deliberately 0600 (NamedTemporaryFile's default, kept by os.replace). Learner
    files (study history, lesson progress, mock-exam resume state, generation cache) are private progress, so only
    the owner may read them. Tools that rewrite tracked repository content preserve the live mode instead
    (tools/replace_pbq.py and tools/relabel_difficulty.py).

    preserve_mode (2026-11-09, test_sessions writers): when True and `path` already exists, the replacement keeps the
    existing file's permission bits (a learner who loosened or tightened them keeps that choice); a new file is still
    0600. Default False keeps every existing caller's behaviour unchanged."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=prefix,
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)

            file.write(text)
            file.flush()
            if preserve_mode:
                try:
                    os.fchmod(file.fileno(), path.stat().st_mode & 0o777)
                except FileNotFoundError:
                    pass  # a new file keeps the private 0600 default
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
    extras: dict | None = None,
    timestamp: str | None = None,
) -> dict:
    """Create a timestamped record of a question attempt.

    extras (optional, added only when given; older records simply lack them): provisional (bool), source (str),
    adaptive_decision (dict), session_id (str). content_fingerprint (CX-3, 2026-11-08) is added automatically for
    items with a stem, options and key: evidence.superseded() uses it to tell which version was answered."""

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
        "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
    }

    revision = load_history_compatibility()["semantic_revisions"].get(question.concept_id)
    if revision is not None:
        record["concept_revision"] = revision
    from security_plus_engine.evidence import content_fingerprint
    fingerprint = content_fingerprint(question)  # CX-3: the item version answered (None for test doubles)
    if fingerprint is not None:
        record["content_fingerprint"] = fingerprint
    for key, value in (extras or {}).items():
        if key not in ATTEMPT_EXTRAS:
            raise ValueError(f"Unknown attempt field {key!r}")
        if value is not None:
            record[key] = value
    return record


ATTEMPT_EXTRAS = {"provisional", "source", "adaptive_decision", "session_id"}

# FV-02 (2026-11-08): attempt fields the engine compares with sets or uses as dict keys. A hand-edited list/dict
# (or other non-scalar) value in one of them is unhashable and used to crash most engine paths; it is now treated
# as missing (None) in memory. The file itself is never changed.
SCALAR_ATTEMPT_FIELDS = ("question_id", "concept_id", "objective_id", "difficulty", "confidence", "answer", "source",
                         "session_id", "attempt_id", "interface", "timestamp", "pbq_id", "mode", "record_type")
_SCALARS = (str, int, float, bool, type(None))


def clean_attempt(attempt):
    """Return `attempt` unchanged when every SCALAR_ATTEMPT_FIELDS value is a JSON scalar; otherwise a shallow copy
    with each non-scalar value replaced by None (treated as missing). Non-dict rows are returned as they are, so
    callers keep reporting them as malformed. Never mutates the record."""
    if not isinstance(attempt, dict):
        return attempt
    bad = [k for k in SCALAR_ATTEMPT_FIELDS if k in attempt and not isinstance(attempt[k], _SCALARS)]
    if not bad:
        return attempt
    # round 13 (owner Q1/Q5): the in-memory copy remembers that it was cleaned, so the evidence schema still rejects it
    # (evidence.conforming: "malformed_field") instead of reading the cleaned value as a legitimate "unknown"
    return {**attempt, **{k: None for k in bad}, MALFORMED_MARK: sorted(bad)}


MALFORMED_MARK = "__malformed_fields__"  # never persisted: clean_attempt copies are read-only, in memory


def clean_history(rows):
    """clean_attempt() for every row (a new list; rows that need no cleaning are the same objects)."""
    return [clean_attempt(r) for r in rows]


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
        raw_id = attempt.get("concept_id")
        if not isinstance(raw_id, str):
            continue  # malformed record (no concept): never evidence, never a crash
        concept_id = equivalents.get(raw_id, raw_id)
        if concept_id not in valid_concept_ids:
            continue
        revision = revisions.get(concept_id)
        matches_revision = type(attempt.get("concept_revision")) is int and attempt["concept_revision"] == revision
        kind = "legacy" if revision is not None and not matches_revision else "current"
        result = buckets[kind].setdefault(concept_id, {"correct": 0, "total": 0, "accuracy": 0.0})
        result["total"] += 1
        result["correct"] += attempt.get("correct") is True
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
