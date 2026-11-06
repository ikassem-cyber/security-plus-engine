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


def load_question_bank(
    directory: Path,
    question_class,
    objectives_path: Path | None = None,
) -> list:
    """Load questions and validate mappings against the bundled or supplied blueprint.

    Existing two-argument callers use the bundled blueprint. An explicit
    objectives_path supports custom banks without bypassing mapping validation.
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

    return questions
