import argparse
import uuid
from io import StringIO
from unittest.mock import patch
from dataclasses import dataclass, field
import json
from pathlib import Path

from security_plus_engine.history import (
    HISTORY_PATH,
    HistoryFormatError,
    append_record,
    create_attempt_record,
    load_history,
    calculate_historical_concept_performance,

)

from security_plus_engine.question_bank import load_question_bank
from security_plus_engine.learning import order_for_review, learning_state, due_question_ids, next_review_time, \
    unreviewed_question_ids, is_retired
from security_plus_engine import coverage, curriculum, progress, study, workflow


def _evidence_context(history):
    """CDX3: the CLI's evidence context: evidence.load_context over `history` plus the data dir's PBQ history, mock
    history and exposure ledger (the one helper; never a partial context)."""
    from datetime import datetime, timezone
    from security_plus_engine import evidence
    return evidence.load_context(QUESTIONS, history, now=datetime.now(timezone.utc))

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
    retired: bool = False  # O-3: never served; historical attempts still count (question_bank.py)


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


def save_quiz_attempt(session_history, attempt) -> None:
    """Persist one quiz attempt: a locked re-read-and-append (history.append_record), idempotent on attempt_id, so
    attempts saved meanwhile by the web UI or another CLI session are never overwritten. `session_history` (the
    in-memory list including `attempt`) is accepted for callers and tests; only `attempt` is written."""
    append_record(attempt, HISTORY_PATH)
    _record_cli_reveal(attempt)  # round 11 (C1): the key is printed right after the save; that reveal is an exposure


def _record_cli_reveal(attempt) -> None:
    """Round 11 (C1): the CLI quiz prints the key and explanations after every answer; record that reveal in the
    exposure ledger next to the history file (the reveal gate's row shape, naming the attempt and the version), so a
    later answer is measured from it as on the web. Never credit. A ledger that cannot be written is reported and the
    quiz continues (the CLI has no fail-closed display path)."""
    from datetime import datetime, timezone
    from security_plus_engine import evidence
    try:
        row = {"record_type": "exposure", "item_id": attempt["question_id"], "kind": "mcq",
               "context": "reveal_cli_quiz", "sitting": attempt["attempt_id"],
               "exposure_id": f"reveal_cli_quiz:{attempt['attempt_id']}:{attempt['attempt_id']}:"
                              f"{attempt['question_id']}",
               "attempt_id": attempt["attempt_id"], "timestamp": datetime.now(timezone.utc).isoformat(),
               "reveal_kind": "immediate"}  # round 14 (A3): the writer declares the kind
        if isinstance(attempt.get("content_fingerprint"), str):
            row["content_fingerprint"] = attempt["content_fingerprint"]
        evidence.record_exposures([row], evidence.ledger_path_near(HISTORY_PATH))
    except (OSError, ValueError) as exc:
        print(f"(The exposure ledger could not be updated: {exc})")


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
    pool = [q for q in QUESTIONS if getattr(q, "purpose", "assessment") != "knowledge_check"
            and not is_retired(q)]  # O-3: retired items are never served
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

    # CX-2: the mastery spacing hold applies to quizzes too (adaptive, plain, review and module assessments): an unseen
    # item is kept for a later sitting when its concept/dimension had a first sure-correct answer < 12 h ago, or
    # when an earlier unseen item of that concept/dimension is already in this quiz.
    from security_plus_engine import mastery as _mastery
    quiz_questions, held_ids = _mastery.filter_spacing_holds(quiz_questions, QUESTIONS, history)
    if held_ids:
        print(f"{len(held_ids)} unseen question(s) kept for a later sitting (mastery spacing rule: two different "
              "questions of a concept must be first answered at least 12 h apart).")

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

            if answer.isascii() and answer.isdigit() and 1 <= int(answer) <= len(question.options):  # CS-04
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
            # final-run CS-02: an unreviewed (agent_draft) item is provisional practice, never review evidence
            extras={"provisional": True} if unreviewed_question_ids([question]) else None,
        )
        attempt["attempt_id"] = uuid.uuid4().hex
        attempt["interface"] = "cli"
        session_attempts.append(attempt)
        history.append(attempt)
        save_quiz_attempt(history, attempt)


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
        try:
            evidence = learning_state(history, {question.concept_id}, unreviewed_ids=unreviewed_question_ids(QUESTIONS),
                                      context=_evidence_context(history)).get(question.concept_id)
        except HistoryFormatError as exc:  # a malformed PBQ/mock/ledger file: no caption rather than partial evidence
            print(f"Concept evidence unavailable ({exc}).")
            evidence = None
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
        rows = coverage.item_status(matrix, QUESTIONS, history=history, context=_evidence_context(history))
    except ValueError as exc:
        print(exc)
        return 1
    print(coverage.render_report(rows, None if objective == "ALL" else objective, include_evidence=True))
    return 0


def assessment_pool() -> list[Question]:
    """Servable assessment questions: knowledge checks and retired items (O-3) excluded."""
    return [q for q in QUESTIONS if getattr(q, "purpose", "assessment") != "knowledge_check" and not is_retired(q)]


def show_progress() -> int:
    """Learner progress across all 28 objectives. History is read, never written."""
    try:
        history = load_history()
    except (ValueError, OSError) as exc:  # includes json.JSONDecodeError
        print(f"Could not read study history ({exc}); nothing was changed.")
        return 1
    lesson_ids = {entry["objective_id"] for entry in curriculum.load_index()["modules"]}
    try:
        context = _evidence_context(history)
    except (ValueError, OSError) as exc:
        print(f"Could not read PBQ/mock/exposure history ({exc}); nothing was changed.")
        return 1
    try:
        report = progress.build_report(QUESTIONS, history, curriculum.load_blueprint(), lesson_ids=lesson_ids,
                                       context=context)
    except (AttributeError, KeyError, TypeError) as exc:
        print(f"Study history contains a malformed record ({exc!r}); nothing was changed.")
        return 1
    print(progress.render_report(report))
    return 0


def show_plan(minutes=None, exam_date=None, directory=None, now=None, out=print) -> int:
    """Personalised daily study plan + calendar to the exam (planner.py). ADVISORY: reads history, never writes it."""
    from security_plus_engine import planner
    try:
        minutes = planner.check_minutes(minutes)
        exam_date = planner.parse_exam_date(exam_date)
    except planner.PlanInputError as exc:
        out(str(exc))
        return 2
    try:
        plan = planner.plan_for_data_dir(QUESTIONS, directory, minutes=minutes, exam_date=exam_date, now=now)
    except (ValueError, OSError) as exc:  # includes HistoryFormatError / MalformedExposure
        out(f"Could not read study, PBQ, mock or exposure history ({exc}); nothing was changed.")
        return 1
    out(planner.render_plan(plan))
    return 0


def show_tracker(directory=None, now=None, out=print) -> int:
    """Student Readiness Tracker (readiness_tracker.py, issue #2). Reads learner files, never writes them."""
    from security_plus_engine import readiness_tracker
    try:
        tracker = readiness_tracker.tracker_for_data_dir(QUESTIONS, directory, now=now)
    except (ValueError, OSError) as exc:  # includes HistoryFormatError / MalformedExposure: fail closed
        out(f"Could not read study, PBQ, mock, exposure or session history ({exc}); nothing was changed and no "
            "tracker is shown.")
        return 1
    out(readiness_tracker.render_tracker(tracker))
    return 0


def add_benchmark(provider, taken_on, score, domains=None, notes=None, directory=None, now=None, out=print) -> int:
    """Record one third-party practice exam RESULT in the learner's benchmark log (benchmark_log.py). Only scores are
    stored (never question content); the study, PBQ, mock and exposure files are not touched."""
    from security_plus_engine import benchmark_log
    try:
        record = benchmark_log.make_record(provider, taken_on, score, domains or [], notes, now=now)
        stored, created = benchmark_log.append_benchmark(record, benchmark_log.benchmark_path(directory))
    except benchmark_log.BenchmarkError as exc:
        out(f"Benchmark not recorded: {exc}")
        return 2
    except (ValueError, OSError) as exc:  # a malformed log is left untouched
        out(f"Benchmark not recorded: the benchmark log could not be used ({exc}); it was left untouched.")
        return 1
    doms = ", ".join(f"{d} {v}%" for d, v in stored["domains"].items()) or "no domain scores"
    out(f"Recorded {stored['provider']} ({stored['taken_on']}): {stored['score_percent']}% ({doms})."
        + ("" if created else " (already recorded)"))
    out(benchmark_log.UNCALIBRATED_NOTE)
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
    """Dispatch CLI modes with one safe error path: an unreadable or malformed history file stops the mode with a clear
    message (the file is never modified); Ctrl-C ends a quiz after keeping every answer already saved."""
    try:
        return _main(args)
    except HistoryFormatError as exc:
        print(f"A history file could not be used: {exc}")
        print("The file was not modified (answers saved before this point were kept). Fix or move it aside, then "
              "run again.")
        return 1
    except OSError as exc:  # permission, directory, disk: a message, never a traceback
        print(f"A data file could not be read or written ({type(exc).__name__}: {exc}). Answers saved before this "
              "point were kept; the unsaved answer was not recorded.")
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Every answer already given was saved.")
        return 1


def _main(args) -> int:
    """Dispatch CLI modes. Lessons, exercises, coverage and progress never write study history."""
    modes = [name for name in ("lessons", "lesson", "exercise", "coverage", "study", "progress",
                               "pbq", "mock", "readiness", "acronyms", "adaptive_session", "plan", "tracker",
                               "benchmark_add")
             if getattr(args, name, None)]
    plan_options = [flag for flag, used in (("--minutes", getattr(args, "minutes", None) is not None),
                                            ("--exam-date", getattr(args, "exam_date", None) is not None)) if used]
    if plan_options and modes != ["plan"]:
        print(f"{' and '.join(plan_options)} can only be used with --plan.")
        return 2
    bench_options = [flag for flag, name in (("--benchmark-date", "benchmark_date"),
                                             ("--benchmark-score", "benchmark_score"),
                                             ("--benchmark-domain", "benchmark_domain"),
                                             ("--benchmark-notes", "benchmark_notes"))
                     if getattr(args, name, None) is not None]
    if bench_options and modes != ["benchmark_add"]:
        print(f"{' and '.join(bench_options)} can only be used with --benchmark-add.")
        return 2
    review = bool(getattr(args, "review", False))
    quiz_flags = [flag for flag, used in (("--adaptive", args.adaptive), ("--limit", args.limit is not None),
                                          ("--objective", args.objective is not None), ("--review", review)) if used]
    if modes == ["adaptive_session"] and quiz_flags == ["--limit"]:
        quiz_flags = []  # --limit sets the adaptive session length (audit G1 D10)
    if len(modes) > 1 or (modes and quiz_flags):
        print("Choose one mode: --lessons, --lesson, --exercise, --study, --coverage, --progress, --pbq, --mock, "
              "--readiness, --acronyms, --plan, --tracker, --benchmark-add, or a quiz "
              "(quiz options --adaptive, --review, --limit and --objective apply only to quizzes).")
        return 2
    from security_plus_engine import study_release  # labelling only (never read by a calculation)
    cli_mode = modes[0] if modes else "review" if review else "adaptive" if args.adaptive else None
    banner = study_release.cli_banner(cli_mode)
    if banner:
        print(banner + "\n")
    if getattr(args, "coverage", None):
        return show_coverage(args.coverage)
    if getattr(args, "progress", False):
        return show_progress()
    if getattr(args, "plan", False):
        return show_plan(getattr(args, "minutes", None), getattr(args, "exam_date", None))
    if getattr(args, "tracker", False):
        return show_tracker()
    if getattr(args, "benchmark_add", None):
        missing = [flag for flag, name in (("--benchmark-date", "benchmark_date"),
                                           ("--benchmark-score", "benchmark_score"))
                   if getattr(args, name, None) is None]
        if missing:
            print(f"--benchmark-add needs {' and '.join(missing)}.")
            return 2
        return add_benchmark(args.benchmark_add, args.benchmark_date, args.benchmark_score,
                             getattr(args, "benchmark_domain", None), getattr(args, "benchmark_notes", None))
    from security_plus_engine import exam_cli
    try:
        if getattr(args, "pbq", None):
            return exam_cli.run_pbq(args.pbq)
        if getattr(args, "mock", False):
            return exam_cli.run_mock(QUESTIONS)
        if getattr(args, "adaptive_session", None):
            objective = None if args.adaptive_session == "ALL" else args.adaptive_session
            if objective is not None and objective not in curriculum.load_blueprint():
                print(f"Unknown objective {objective}. Use an official objective such as 1.2, or omit it for all.")
                return 2
            if args.limit is not None and args.limit < 1:
                print("--limit must be at least 1.")
                return 2
            return exam_cli.run_adaptive_session(QUESTIONS, objective=objective,
                                                 **({"limit": args.limit} if args.limit else {}))
    except (EOFError, KeyboardInterrupt):
        if getattr(args, "adaptive_session", None):
            print("\nStopped. Every answered question was saved; run --adaptive-session again to continue.")
        elif getattr(args, "mock", False):
            print("\nStopped. Your mock exam progress was saved; run --mock again to resume it.")
        else:
            print("\nStopped. Nothing from this unfinished session was saved.")
        return 1
    if getattr(args, "readiness", False):
        return exam_cli.show_readiness(QUESTIONS)
    if getattr(args, "acronyms", None):
        return exam_cli.show_acronym(args.acronyms)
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

    parser.add_argument(
        "--pbq",
        nargs="?",
        const="LIST",
        metavar="PBQ_ID",
        help="Interactive performance-based question with graded feedback (no ID lists them). "
             "Attempts are saved to data/user/pbq_history.json",
    )

    parser.add_argument(
        "--mock",
        action="store_true",
        help="Timed, domain-weighted mock exam (90 items/90 minutes, PBQs included, no feedback until "
             "submission; raw percentage only, not a scaled score)",
    )

    parser.add_argument(
        "--readiness",
        action="store_true",
        help="Readiness evidence report (unseen vs repeated, retention, PBQ, mock, calibration). "
             "Reads history, never writes it",
    )

    parser.add_argument(
        "--acronyms",
        nargs="?",
        const="ALL",
        metavar="TERM",
        help="Official acronym coverage: overall gate, or one term's concepts, lessons, MCQs and PBQs",
    )

    parser.add_argument(
        "--adaptive-session",
        nargs="?",
        const="ALL",
        metavar="OBJECTIVE",
        help="Adaptive mastery session (confidence before reveal, explained next step, saved after every answer)",
    )

    parser.add_argument(
        "--plan",
        action="store_true",
        help="Personalised daily study plan and calendar to the exam date (advisory; reads history, never writes it)",
    )

    parser.add_argument(
        "--minutes",
        type=int,
        default=None,
        help="With --plan: study minutes available per day (default 60)",
    )

    parser.add_argument(
        "--exam-date",
        default=None,
        metavar="YYYY-MM-DD",
        help="With --plan: exam date (default 2027-01-11)",
    )

    parser.add_argument(
        "--tracker",
        action="store_true",
        help="Student Readiness Tracker: coverage, mastery per dimension, reviews, weak concepts, mocks, PBQs, "
             "blockers and reassessment dates (EXPERIMENTAL; reads history, never writes it)",
    )

    parser.add_argument(
        "--benchmark-add",
        metavar="PROVIDER",
        help="Record a third-party practice exam RESULT (scores only, never questions) in the learner's "
             "external_benchmarks.json; needs --benchmark-date and --benchmark-score",
    )

    parser.add_argument("--benchmark-date", default=None, metavar="YYYY-MM-DD",
                        help="With --benchmark-add: the date you took the practice exam")
    parser.add_argument("--benchmark-score", default=None, metavar="PERCENT|CORRECT/TOTAL",
                        help="With --benchmark-add: total score as a percentage (78) or correct/total (70/90); "
                             "not a scaled score")
    parser.add_argument("--benchmark-domain", action="append", default=None, metavar="DOMAIN=SCORE",
                        help="With --benchmark-add: optional per-domain score, e.g. 1.0=80 or 3=12/15 (repeatable)")
    parser.add_argument("--benchmark-notes", default=None, metavar="TEXT",
                        help="With --benchmark-add: a short note (max 500 characters; no question content)")

    args = parser.parse_args()

    raise SystemExit(main(args))
