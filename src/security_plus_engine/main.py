import argparse
from io import StringIO
from unittest.mock import patch
from dataclasses import dataclass, field
import json
from pathlib import Path

from security_plus_engine.history import (
    create_attempt_record,
    load_history,
    save_history,
    calculate_historical_concept_performance,

)

from security_plus_engine.question_bank import load_question_bank
from security_plus_engine.learning import order_for_review, learning_state, due_question_ids, next_review_time
from security_plus_engine import coverage, curriculum, progress, study, workflow

@dataclass
class Question:
    question_id: str
    domain: str
    objective_id: str
    concept_id: str
    difficulty: str
    question_type: str
    prompt: str
    options: list[str]
    correct_answer: int
    explanation: str
    source: str
    option_explanations: list[str] = field(default_factory=list)
    selection_explanation: str = ""
    content_review: dict = field(default_factory=dict)
    purpose: str = "assessment"


DOMAINS = {
    "1.0": {
        "name": "General Security Concepts",
        "weight": 12,
    },
    "2.0": {
        "name": "Threats, Vulnerabilities, and Mitigations",
        "weight": 22,
    },
    "3.0": {
        "name": "Security Architecture",
        "weight": 18,
    },
    "4.0": {
        "name": "Security Operations",
        "weight": 28,
    },
    "5.0": {
        "name": "Security Program Management and Oversight",
        "weight": 20,
    },
}


QUESTION_BANK_DIRECTORY = (
    Path(__file__).resolve().parent
    / "data"
    / "questions"
)

QUESTIONS = load_question_bank(
    QUESTION_BANK_DIRECTORY,
    Question,
)

def calculate_domain_performance(
    questions: list[Question],
    user_answers: list[int],
) -> dict:
    """Calculate quiz accuracy for each exam domain."""

    performance = {
        domain_id: {
            "correct": 0,
            "total": 0,
            "accuracy": 0.0,
        }
        for domain_id in DOMAINS
    }

    for question, answer in zip(questions, user_answers):
        performance[question.domain]["total"] += 1

        if check_answer(question, answer):
            performance[question.domain]["correct"] += 1

    for domain_data in performance.values():
        if domain_data["total"] > 0:
            domain_data["accuracy"] = (
                domain_data["correct"] / domain_data["total"]
            ) * 100

    return performance


def load_valid_concept_ids() -> set[str]:
    """Load mapped concept IDs from the SY0-701 objectives database."""

    path = (
        Path(__file__).resolve().parent
        / "data"
        / "sy0_701_objectives.json"
    )

    data = json.loads(path.read_text(encoding="utf-8"))

    return {
        concept["concept_id"]
        for domain in data["domains"]
        for objective in domain["objectives"]
        for concept in objective["concepts"]
    }


def calculate_concept_performance(
    questions: list[Question],
    user_answers: list[int],
) -> dict:
    """Calculate quiz accuracy for each attempted concept."""

    if len(questions) != len(user_answers):
        raise ValueError(
            "Questions and answers must have matching lengths."
        )

    performance = {}

    for question, answer in zip(questions, user_answers):
        concept_id = question.concept_id

        if concept_id not in performance:
            performance[concept_id] = {
                "correct": 0,
                "total": 0,
                "accuracy": 0.0,
            }

        performance[concept_id]["total"] += 1

        if check_answer(question, answer):
            performance[concept_id]["correct"] += 1

    for results in performance.values():
        results["accuracy"] = (
            results["correct"] / results["total"]
        ) * 100

    return performance



def select_adaptive_questions(
    questions: list[Question],
    concept_performance: dict,
) -> list[Question]:
    """Prioritize questions from weaker concepts."""

    def priority(question: Question) -> tuple:
        results = concept_performance.get(question.concept_id)

        if results is None or results["total"] == 0:
            return (0, 0)

        return (1, results["accuracy"])

    return sorted(questions, key=priority)



def get_adaptive_question_order(
    questions: list[Question],
    history: list[dict],
) -> list[Question]:
    """Order questions using historical concept performance."""

    valid_concept_ids = load_valid_concept_ids()

    valid_questions = [
        question
        for question in questions
        if question.concept_id in valid_concept_ids
        and question.concept_id.startswith(
            f"{question.objective_id}-"
        )
    ]

    performance = calculate_historical_concept_performance(
        history,
        valid_concept_ids,
    )

    return order_for_review(valid_questions, history, performance)


def check_answer(question: Question, answer: int) -> bool:
    """Return True only when the answer is valid and correct."""
    if not 1 <= answer <= len(question.options):
        return False

    return answer == question.correct_answer


def run_quiz(
    adaptive: bool = False,
    limit: int | None = None,
    objective: str | None = None,
    question_ids: list[str] | None = None,
) -> None:
    score = 0
    user_answers = []
    session_attempts = []

    history = load_history()

    # Knowledge checks belong to lessons (--study); quizzes and spaced review use the rest.
    pool = [q for q in QUESTIONS if getattr(q, "purpose", "assessment") != "knowledge_check"]
    if question_ids is not None:  # an explicit set, e.g. a module's objective assessment
        wanted = set(question_ids)
        pool = [q for q in pool if q.question_id in wanted]

    if adaptive:
        quiz_questions = get_adaptive_question_order(
            pool,
            history,
        )
    else:
        quiz_questions = pool

    if objective is not None:
        quiz_questions = [q for q in quiz_questions if q.objective_id == objective]

    if not quiz_questions:
        print("No validated questions are available for this quiz mode.")
        return

    if limit is not None:
        if limit < 1:
            raise ValueError("Quiz limit must be at least 1.")

        quiz_questions = quiz_questions[:limit]

    print("\n=== Security+ SY0-701 Study Engine ===")
    print(f"You have {len(quiz_questions)} questions.\n")

    for number, question in enumerate(quiz_questions, start=1):
        domain_name = DOMAINS[question.domain]["name"]

        print(f"Question {number}: {domain_name}")
        print(f"Objective: {question.objective_id}")
        print(f"Concept: {question.concept_id}")
        review_status = question.content_review.get("status")
        print("Content review: " + (curriculum.STATUS_LABELS[review_status] if review_status
                                    else "not recorded (question predates review tracking)"))
        print(question.prompt)

        for index, option in enumerate(question.options, start=1):
            print(f"  {index}. {option}")

        while True:
            answer = input(f"Your answer (1-{len(question.options)}): ").strip()

            if answer.isdigit() and 1 <= int(answer) <= len(question.options):
                break

            print(f"Please enter a number from 1 to {len(question.options)}.")

        while True:
            confidence_input = input("Confidence (1 = sure, 2 = unsure, 3 = guess): ").strip().lower()
            confidence = {"1": "sure", "2": "unsure", "3": "guess"}.get(
                confidence_input, confidence_input
            )
            if confidence in {"sure", "unsure", "guess"}:
                break
            print("Please enter 1, 2, 3, sure, unsure, or guess.")

        user_answers.append(int(answer))
        attempt = create_attempt_record(
            question,
            answer=int(answer),
            correct=check_answer(question, int(answer)),
            confidence=confidence,
        )
        session_attempts.append(attempt)
        history.append(attempt)
        save_history(history)


        if check_answer(question, int(answer)):
            print("Correct!")
            score += 1
        else:
            correct = question.options[question.correct_answer - 1]
            print(f"Incorrect. Correct answer: {correct}")

        print(f"Explanation: {question.explanation}")
        for index, reason in enumerate(question.option_explanations, start=1):
            print(f"  {index}. {question.options[index - 1]}: {reason}")
        if question.selection_explanation:
            print(f"Selection: {question.selection_explanation}")
        evidence = learning_state(history, {question.concept_id}).get(question.concept_id)
        if evidence:
            print(f"Concept evidence: {evidence['status']}; review due {evidence['due'].isoformat()}")
        print()



    percentage = score / len(quiz_questions) * 100

    print("=== Quiz Results ===")
    print(f"Score: {score}/{len(quiz_questions)}")
    print(f"Percentage: {percentage:.1f}%")


    print("\n=== Domain Performance ===")

    domain_results = calculate_domain_performance(quiz_questions, user_answers)

    for domain_id, results in domain_results.items():
            domain_name = DOMAINS[domain_id]["name"]

            if results["total"] == 0:
                print(f"{domain_name}: Not attempted")
            else:
                print(
                    f"{domain_name}: "
                    f"{results['correct']}/{results['total']} correct "
                    f"({results['accuracy']:.1f}%)"
                )


    print("\n=== Validated Concept Performance ===")


    validated_questions = []
    validated_answers = []

    valid_concept_ids = load_valid_concept_ids()

    for question, answer in zip(quiz_questions, user_answers):
        if question.concept_id in valid_concept_ids:
            validated_questions.append(question)
            validated_answers.append(answer)


    concept_results = calculate_concept_performance(
        validated_questions,
        validated_answers,
    )

    if not concept_results:
        print("No validated concepts attempted.")
    else:
        for concept_id, results in sorted(concept_results.items()):
            print(
                f"{concept_id}: "
                f"{results['correct']}/{results['total']} correct "
                f"({results['accuracy']:.1f}%)"
            )





def list_lessons() -> None:
    rows = curriculum.curriculum_status()
    authored = sum(status != "not_started" for _, _, status in rows)
    print(f"Lesson modules: {authored} of {len(rows)} objectives authored.")
    for objective_id, title, status in rows:
        status, _, partial = status.partition("|")
        suffix = f" [{partial} concepts]" if partial else ""
        label = curriculum.STATUS_LABELS.get(status, f"INVALID status {status!r} (run the tests)")
        print(f"  {objective_id}  {label}{suffix}: {title}")


def run_study_mode(module) -> int:
    """Guided study; an objective assessment is an ordinary (saved) adaptive quiz."""
    by_id = {q.question_id: q for q in QUESTIONS}
    oid = module["objective_id"]
    try:
        outcome = study.run_study(module, by_id,
                                  assessment_remaining=lambda: len(study.remaining_assessment(module, load_history())))
        if outcome == "assessment":
            remaining = study.remaining_assessment(module, load_history())
            if remaining:
                run_quiz(adaptive=True, objective=oid, question_ids=remaining)
            if not study.remaining_assessment(module, load_history()):
                study.mark_assessment_done(module, by_id)
                print(f"Objective {oid} assessment complete. Use --objective {oid} --adaptive for spaced review.")
            else:
                print(f"Assessment paused; run --study {oid} to continue with the remaining questions.")
        elif outcome == "paused":
            print(f"Progress saved. Run --study {oid} again to start the assessment.")
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Your progress is saved; run --study again to resume.")
        return 0
    except ValueError as exc:  # unreadable or unusable progress/history: report, never overwrite
        print(exc)
        return 1
    except OSError as exc:
        print(f"Could not save study progress ({exc}). The last step may not have been saved; nothing else was changed.")
        return 1
    return 0


def show_coverage(objective: str) -> int:
    """Print coverage. Local history is read (never written) for the evidence column."""
    if objective != "ALL" and objective not in curriculum.load_blueprint():
        print(f"Unknown objective {objective}.")
        return 1
    matrix = coverage.load_matrix()
    errors = coverage.validate_matrix(matrix, curriculum.load_blueprint())
    if errors:
        print("The coverage matrix failed validation:")
        print("\n".join(f"  - {e}" for e in errors[:20]))
        return 1
    try:
        history = load_history()
    except (ValueError, OSError) as exc:  # includes json.JSONDecodeError
        print(f"Could not read study history ({exc}); nothing was changed.")
        return 1
    try:
        rows = coverage.item_status(matrix, QUESTIONS, history=history)
    except ValueError as exc:
        print(exc)
        return 1
    print(coverage.render_report(rows, None if objective == "ALL" else objective, include_evidence=True))
    return 0


def assessment_pool() -> list[Question]:
    return [q for q in QUESTIONS if getattr(q, "purpose", "assessment") != "knowledge_check"]


def show_progress() -> int:
    """Learner progress across all 28 objectives. History is read, never written."""
    try:
        history = load_history()
    except (ValueError, OSError) as exc:  # includes json.JSONDecodeError
        print(f"Could not read study history ({exc}); nothing was changed.")
        return 1
    lesson_ids = {entry["objective_id"] for entry in curriculum.load_index()["modules"]}
    try:
        report = progress.build_report(QUESTIONS, history, curriculum.load_blueprint(), lesson_ids=lesson_ids)
    except (AttributeError, KeyError, TypeError) as exc:
        print(f"Study history contains a malformed record ({exc!r}); nothing was changed.")
        return 1
    print(progress.render_report(report))
    return 0


def run_review(limit: int | None = None, objective: str | None = None) -> int:
    """Spaced review: only items whose review time has arrived, weakest concepts first."""
    try:
        history = load_history()
    except (ValueError, OSError) as exc:
        print(f"Could not read study history ({exc}); nothing was changed.")
        return 1
    pool = [q for q in assessment_pool() if objective is None or q.objective_id == objective]
    due = due_question_ids(pool, history)
    if not due:
        upcoming = next_review_time(pool, history)
        print("No reviews are due." + (f" Next review: {upcoming.isoformat(timespec='minutes')} (UTC)."
                                        if upcoming else " Answer some questions first (quiz or --study)."))
        return 0
    run_quiz(adaptive=True, limit=limit, objective=objective, question_ids=due)
    return 0


def main(args) -> int:
    """Dispatch CLI modes. Lessons, exercises, coverage and progress never write study history."""
    modes = [name for name in ("lessons", "lesson", "exercise", "coverage", "study", "progress")
             if getattr(args, name, None)]
    review = bool(getattr(args, "review", False))
    quiz_flags = [flag for flag, used in (("--adaptive", args.adaptive), ("--limit", args.limit is not None),
                                          ("--objective", args.objective is not None), ("--review", review)) if used]
    if len(modes) > 1 or (modes and quiz_flags):
        print("Choose one mode: --lessons, --lesson, --exercise, --study, --coverage, --progress, or a quiz "
              "(quiz options --adaptive, --review, --limit and --objective apply only to quizzes).")
        return 2
    if getattr(args, "coverage", None):
        return show_coverage(args.coverage)
    if getattr(args, "progress", False):
        return show_progress()
    lesson_id = None
    try:
        if args.lessons:
            list_lessons()
            return 0
        lesson_id = args.lesson or args.exercise or getattr(args, "study", None)
        if lesson_id:
            module = curriculum.load_module(lesson_id)
    except curriculum.LessonNotFound as exc:
        print(exc.args[0])
        print("Run with --lessons to see which objectives have modules.")
        return 1
    except (ValueError, OSError) as exc:  # includes json.JSONDecodeError and unsafe index paths
        print(f"Lesson module {lesson_id} could not be loaded: {exc}")
        return 1
    if lesson_id:
        errors = curriculum.validate_module(module, curriculum.load_blueprint(), QUESTIONS)
        if errors:
            print(f"Lesson module {lesson_id} failed validation and was not shown:")
            print("\n".join(f"  - {e}" for e in errors))
            return 1
        if args.lesson:
            print(curriculum.render_lesson(module))
            return 0
        if getattr(args, "study", None):
            return run_study_mode(module)
        try:
            for number, exercise in enumerate(module["exercises"], start=1):
                if number > 1:
                    print()
                curriculum.run_exercise(module, exercise["id"])
        except (EOFError, KeyboardInterrupt):
            print("\nExercise ended. Nothing was saved.")
        return 0
    if args.objective is not None and args.objective not in curriculum.load_blueprint():
        print(f"Unknown objective {args.objective}.")
        return 1
    if args.limit is not None and args.limit < 1:
        print("--limit must be at least 1.")
        return 2
    if review:
        return run_review(limit=args.limit, objective=args.objective)
    run_quiz(adaptive=args.adaptive, limit=args.limit, objective=args.objective)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="CompTIA Security+ SY0-701 Study Engine"
    )

    parser.add_argument(
        "--adaptive",
        action="store_true",
        help="Use historical performance to prioritize weaker concepts",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of questions in the quiz session",
    )

    parser.add_argument(
        "--objective",
        default=None,
        help="Only ask questions for one objective, for example 1.1",
    )

    parser.add_argument(
        "--lessons",
        action="store_true",
        help="List lesson modules and their review status for all 28 objectives",
    )

    parser.add_argument(
        "--lesson",
        metavar="OBJECTIVE",
        help="Print the lesson module for an objective, for example 1.1",
    )

    parser.add_argument(
        "--coverage",
        nargs="?",
        const="ALL",
        metavar="OBJECTIVE",
        help="Report official-item coverage (mapped/taught/assessed/reviewed/evidence); "
             "give an objective such as 1.2 for item detail. Reads history, never writes it",
    )

    parser.add_argument(
        "--study",
        metavar="OBJECTIVE",
        help="Guided path: learn each section, answer immediate knowledge checks with feedback, "
             "then take the objective assessment. Progress is saved and resumable",
    )

    parser.add_argument(
        "--progress",
        action="store_true",
        help="Show weak, learning, supported, not-started and untested objectives with next steps. "
             "Reads history, never writes it",
    )

    parser.add_argument(
        "--review",
        action="store_true",
        help="Spaced review: only questions whose review time has arrived, weakest first "
             "(combine with --limit or --objective)",
    )

    parser.add_argument(
        "--exercise",
        metavar="OBJECTIVE",
        help="Run the practice exercise for an objective (results are not saved)",
    )

    args = parser.parse_args()

    raise SystemExit(main(args))
