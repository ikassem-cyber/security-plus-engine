import json
from pathlib import Path

from security_plus_engine.question_validation import (
    load_objective_mappings,
    validate_question_mapping,
)


QUESTION_FIELDS = {
    "question_id",
    "domain",
    "objective_id",
    "concept_id",
    "difficulty",
    "question_type",
    "prompt",
    "options",
    "correct_answer",
    "explanation",
    "source",
}

DEFAULT_OBJECTIVES_PATH = Path(__file__).resolve().parent / "data" / "sy0_701_objectives.json"
BUNDLED_QUESTION_DIRECTORY = Path(__file__).resolve().parent / "data" / "questions"
# Mastery policy v5: reviewed evidence level per item and advanced_applicable per concept (optional file).
DEFAULT_EVIDENCE_LEVELS_PATH = Path(__file__).resolve().parent / "data" / "evidence_levels.json"
EVIDENCE_LEVELS = ("foundational", "understanding", "application", "advanced")
VALID_QUESTION_TYPES = {"MCQ", "scenario", "PBQ", "short_answer"}

CONTENT_REVIEW_STATUSES = {"agent_draft", "independent_agent_reviewed", "human_verified"}
# knowledge_check: immediate checks inside lessons (never used in quizzes, assessments or
# spaced review). assessment: objective assessment and review questions (the default).
QUESTION_PURPOSES = {"knowledge_check", "assessment"}

VALID_DIFFICULTIES = {
    "foundational",
    "easy",
    "medium",
    "hard",
}


def _nonempty(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_evidence_levels(data, questions, concept_ids) -> list[str]:
    """Errors in a mastery-policy-v5 evidence-level file (empty list = valid).

    Format: {"policy": str, "items": {question_id: {"level", "reviewer", "batch", ...}},
    "concepts": {concept_id: {"advanced_applicable": bool, "reviewer", "reason", ...}}}. Errors: unknown question or
    concept IDs, invalid levels, retired items, knowledge checks (never mastery evidence), missing reviewer/batch/
    reason, non-boolean advanced_applicable. Extra keys (for example a disagreement reason) are allowed."""
    if not isinstance(data, dict):
        return ["evidence levels: top level must be a JSON object"]
    errors = []
    if "policy" in data and not _nonempty(data["policy"]):
        errors.append("evidence levels: policy must be nonempty text")
    items, concepts = data.get("items", {}), data.get("concepts", {})
    if not isinstance(items, dict):
        return errors + ["evidence levels: items must be an object"]
    if not isinstance(concepts, dict):
        return errors + ["evidence levels: concepts must be an object"]
    by_id = {q.question_id: q for q in questions}
    for qid, row in sorted(items.items()):
        q = by_id.get(qid)
        if q is None:
            errors.append(f"evidence levels: unknown question {qid}")
            continue
        if not isinstance(row, dict):
            errors.append(f"evidence levels: {qid} must be an object")
            continue
        if row.get("level") not in EVIDENCE_LEVELS:
            errors.append(f"evidence levels: {qid} has invalid level {row.get('level')!r}")
        for key in ("reviewer", "batch"):
            if not _nonempty(row.get(key)):
                errors.append(f"evidence levels: {qid} needs a nonempty {key}")
        if getattr(q, "retired", False):
            errors.append(f"evidence levels: {qid} is retired and must not carry an evidence level")
        if getattr(q, "purpose", "assessment") != "assessment":
            errors.append(f"evidence levels: {qid} is a knowledge check (never mastery evidence)")
    for cid, row in sorted(concepts.items()):
        if cid not in concept_ids:
            errors.append(f"evidence levels: unknown concept {cid}")
            continue
        if not isinstance(row, dict):
            errors.append(f"evidence levels: concept {cid} must be an object")
            continue
        if type(row.get("advanced_applicable")) is not bool:
            errors.append(f"evidence levels: concept {cid} advanced_applicable must be true or false")
        for key in ("reviewer", "reason"):
            if not _nonempty(row.get(key)):
                errors.append(f"evidence levels: concept {cid} needs a nonempty {key}")
    return errors


def load_question_bank(
    directory: Path,
    question_class,
    objectives_path: Path | None = None,
    evidence_levels_path: Path | None = None,
) -> list:
    """Load questions and validate mappings against the bundled or supplied blueprint.

    Existing two-argument callers use the bundled blueprint. An explicit
    objectives_path supports custom banks without bypassing mapping validation.
    The optional evidence-level file (mastery policy v5) is validated against the
    loaded bank: an explicit evidence_levels_path, or the bundled file when the
    bundled question directory is loaded (a missing bundled file is allowed).
    """

    if not directory.is_dir():
        raise FileNotFoundError(
            f"Question-bank directory not found: {directory}"
        )

    questions = []
    seen_ids = set()

    mappings = load_objective_mappings(
        objectives_path if objectives_path is not None else DEFAULT_OBJECTIVES_PATH
    )

    for path in sorted(directory.glob("domain_*.json")):
        try:
            with path.open(encoding="utf-8") as file:
                records = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid question JSON in {path}: {exc}") from exc

        if not isinstance(records, list):
            raise ValueError(
                f"{path.name} must contain a JSON array."
            )

        for number, record in enumerate(records, start=1):
            if not isinstance(record, dict):
                raise ValueError(
                    f"{path.name}, question {number}: "
                    "Expected a JSON object."
                )

            missing = QUESTION_FIELDS - record.keys()

            if missing:
                raise ValueError(
                    f"{path.name}, question {number}: "
                    f"Missing fields: {sorted(missing)}"
                )

            question_id = record["question_id"]

            if not isinstance(question_id, str) or not question_id:
                raise ValueError("Question ID must be a nonempty string.")

            if question_id in seen_ids:
                raise ValueError(
                    f"Duplicate question ID: {question_id}"
                )

            seen_ids.add(question_id)

            for field in sorted(QUESTION_FIELDS - {"options", "correct_answer"}):
                if not isinstance(record[field], str) or not record[field].strip():
                    raise ValueError(
                        f"{path.name}, question {number}: {field} must be a nonempty string."
                    )

            if record["question_type"] not in VALID_QUESTION_TYPES:
                raise ValueError(f"{path.name}, {question_id}: Invalid question type.")

            if record["difficulty"] not in VALID_DIFFICULTIES:
                raise ValueError(
                    f"Invalid difficulty for {question_id}"
                )

            options = record["options"]

            if (
                not isinstance(options, list)
                or len(options) != 4
                or not all(
                    isinstance(option, str) and option.strip()
                    for option in options
                )
            ):
                raise ValueError(
                    f"{question_id} must have four nonempty options."
                )

            answer = record["correct_answer"]

            if type(answer) is not int or not 1 <= answer <= 4:
                raise ValueError(
                    f"Invalid correct answer for {question_id}"
                )

            extras = {}
            if "option_explanations" in record:
                reasons = record["option_explanations"]
                if (not isinstance(reasons, list) or len(reasons) != len(options)
                        or any(not isinstance(reason, str) or not reason.strip() for reason in reasons)):
                    raise ValueError(f"{question_id}: option_explanations must give one nonempty reason per option.")
                extras["option_explanations"] = reasons
            if "selection_explanation" in record:
                if not isinstance(record["selection_explanation"], str) or not record["selection_explanation"].strip():
                    raise ValueError(f"{question_id}: selection_explanation must be nonempty text.")
                extras["selection_explanation"] = record["selection_explanation"]
            if "purpose" in record:
                if not isinstance(record["purpose"], str) or record["purpose"] not in QUESTION_PURPOSES:
                    raise ValueError(f"{question_id}: purpose must be one of {sorted(QUESTION_PURPOSES)}.")
                extras["purpose"] = record["purpose"]
            # An empty object (e.g. a serialized default) means no review metadata.
            if record.get("content_review", {}) != {}:
                review = record["content_review"]
                if (not isinstance(review, dict) or set(review) != {"batch", "status", "independently_verified"}
                        or not isinstance(review["batch"], str) or not review["batch"].strip()
                        or review["status"] not in CONTENT_REVIEW_STATUSES
                        or review["independently_verified"] is not (review["status"] == "human_verified")):
                    raise ValueError(
                        f"{question_id}: content_review must have exactly batch, status and "
                        "independently_verified; status must be a known review status and "
                        "independently_verified must be true only for human_verified."
                    )
                extras["content_review"] = review
            # O-3 support (2026-11-08): optional "retired": true. A retired item is never served (quizzes, adaptive
            # selection, spaced review, mock exams) but stays in the loaded bank, so historical attempts on it keep
            # counting for the concept it was mapped to when answered. Only a literal boolean is accepted.
            if "retired" in record:
                if type(record["retired"]) is not bool:
                    raise ValueError(f"{question_id}: retired must be true or false.")
                if record["retired"]:
                    extras["retired"] = True

            question = question_class(
                **{
                    field: record[field]
                    for field in QUESTION_FIELDS
                },
                **extras
            )

            errors = validate_question_mapping(
                question,
                mappings,
            )

            if errors:
                raise ValueError(
                    f"{path.name}, question {number}: Invalid question mapping "
                    f"against {objectives_path or DEFAULT_OBJECTIVES_PATH}:\n"
                    + "\n".join(errors)
                    + "\nCorrect the question domain/objective/concept IDs or map "
                    "the intended concept in the blueprint."
                )

            questions.append(question)

    questions.sort(key=lambda question: question.question_id)
    
    if not questions:
        raise ValueError("No questions found in the question bank.")

    levels_path = evidence_levels_path
    if levels_path is None and Path(directory).resolve() == BUNDLED_QUESTION_DIRECTORY:
        levels_path = DEFAULT_EVIDENCE_LEVELS_PATH if DEFAULT_EVIDENCE_LEVELS_PATH.is_file() else None
    if levels_path is not None:
        try:
            data = json.loads(Path(levels_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid evidence-level file {levels_path}: {exc}") from exc
        concept_ids = {c for m in mappings.values() for c in m["concepts"]}
        errors = validate_evidence_levels(data, questions, concept_ids)
        if errors:
            raise ValueError(f"Invalid evidence-level file {levels_path}:\n" + "\n".join(errors))

    return questions
