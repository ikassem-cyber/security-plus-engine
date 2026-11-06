"""Text interface for the guided study workflow (python -m security_plus_engine.main --study 1.2).

All decisions live in workflow.StudySession; this module only displays steps and reads
input, so a future visual interface can replace it without changing the learning logic.
"""
import textwrap

from security_plus_engine import curriculum, workflow

WIDTH = curriculum.WRAP_WIDTH
CONFIDENCE_PROMPT = "Confidence (1 = sure, 2 = unsure, 3 = guess): "


def _wrap(text, indent=""):
    return textwrap.fill(text, WIDTH, initial_indent=indent, subsequent_indent=indent + "  ")


def concept_text(concept):
    lines = [f"--- {concept['name']} ({concept['concept_id']}) ---", _wrap("Definition: " + concept["definition"]), "",
             _wrap(concept["explanation"]), "", "Examples:"]
    lines += [_wrap("- " + e, "  ") for e in concept["examples"]]
    lines += ["Common mistakes:"] + [_wrap("- " + m, "  ") for m in concept["misconceptions"]]
    lines += ["Exam cues:"] + [_wrap("- " + c, "  ") for c in concept["exam_cues"]]
    if concept.get("definition_basis") == "official_term_only":
        lines.append(_wrap("Note: this definition is written from common usage; the official objectives name the term "
                           "but do not define it."))
    return "\n".join(lines)


def feedback_text(feedback):
    lines = ["Correct!" if feedback["correct"] else
             f"Not quite. The best answer is: {feedback['options'][feedback['correct_answer'] - 1]}",
             _wrap("Why: " + feedback["explanation"])]
    for number, (option, reason) in enumerate(zip(feedback["options"], feedback["option_explanations"]), start=1):
        mark = "*" if number == feedback["correct_answer"] else "-"
        lines.append(_wrap(f"{mark} {option}: {reason}", "  "))
    if feedback["selection_explanation"]:
        lines.append(_wrap("Reading the question: " + feedback["selection_explanation"]))
    remedy = feedback["remediation"]
    if remedy:
        lines += ["", f"Review before moving on: {remedy['name']}", _wrap("Definition: " + remedy["definition"], "  ")]
        lines += [_wrap("Watch out: " + m, "  ") for m in remedy["misconceptions"]]
        lines += [_wrap("Exam cue: " + c, "  ") for c in remedy["exam_cues"][:1]]
        if not feedback["retry"]:
            lines.append("You will see this question again, with the options reordered, at the end of the section.")
    return "\n".join(lines)


def _choice(input_func, print_func, prompt, count):
    while True:
        raw = input_func(prompt).strip()
        if raw.isdigit() and 1 <= int(raw) <= count:
            return int(raw)
        print_func(f"Please enter a number from 1 to {count}.")


def _confidence(input_func, print_func):
    while True:
        raw = input_func(CONFIDENCE_PROMPT).strip().lower()
        value = {"1": "sure", "2": "unsure", "3": "guess"}.get(raw, raw)
        if value in workflow.CONFIDENCE:
            return value
        print_func("Please enter 1, 2, 3, sure, unsure, or guess.")


def run_study(module, questions_by_id, progress_path=workflow.PROGRESS_PATH, input_func=None, print_func=None,
              assessment_remaining=None):
    """Drive one objective. Returns 'assessment' when the learner chooses to start the
    objective assessment now, 'paused' when they stop at the assessment prompt, or
    'complete' when the path was already finished. Progress is saved after every step."""
    input_func = input_func or input
    print_func = print_func or print
    progress = workflow.load_progress(progress_path)
    oid = module["objective_id"]
    session = workflow.StudySession(module, questions_by_id, progress["objectives"].get(oid))
    progress["objectives"][oid] = session.state
    workflow.save_progress(progress, progress_path)  # persist reconciliation (e.g. a fresh assessment start time)

    def save():
        progress["objectives"][oid] = session.state
        workflow.save_progress(progress, progress_path)

    if session.state["phase"] != "learn" or session.state["section_index"] or session.state["results"]:
        print_func(f"Resuming objective {oid} where you left off.")
    while True:
        view = session.current()
        phase = view["phase"]
        if phase == "learn":
            print_func(f"\n=== Section {view['section_number']}/{view['section_count']}: {view['section_title']} ===")
            for diagram in view.get("diagrams", []):
                print_func(f"--- Diagram: {diagram['title']} ---\n{diagram['text']}")
                print_func(_wrap("Text description: " + diagram["text_alternative"]) + "\n")
            for concept in view["concepts"]:
                print_func(concept_text(concept) + "\n")
            for comparison in view.get("comparisons", []):
                print_func(f"--- Compare: {comparison['title']} ---")
                print_func("\n".join(_wrap("- " + point, "  ") for point in comparison["points"]) + "\n")
            input_func("Press Enter when you are ready for the knowledge check. ")
            session.finish_learning()
        elif phase in ("check", "retry"):
            label = "Knowledge check" if phase == "check" else "Retry (options reordered)"
            print_func(f"\n{label} {view['number']}/{view['total']}")
            print_func(_wrap(view["prompt"]))
            for number, option in enumerate(view["options"], start=1):
                print_func(_wrap(f"{number}. {option}", "  "))
            choice = _choice(input_func, print_func, f"Your answer (1-{len(view['options'])}): ", len(view["options"]))
            session.answer(choice, _confidence(input_func, print_func))
            save()  # saved before feedback is shown, like quiz answers
            print_func(feedback_text(session.current()["feedback"]))
            input_func("Press Enter to continue. ")
            session.acknowledge()
        elif phase in ("feedback", "retry_feedback"):  # resumed after an interruption during feedback
            print_func(feedback_text(view["feedback"]))
            input_func("Press Enter to continue. ")
            session.acknowledge()
        elif phase == "section_summary":
            score = view["score"]
            print_func(f"\nSection complete: {score['first_try_correct']}/{score['answered']} correct on the first try"
                       + (f"; {score['retry_correct']}/{score['retried']} correct on retry" if score["retried"] else "")
                       + ".")
            if score["sure_but_wrong"]:
                print_func(f"You were sure about {score['sure_but_wrong']} answer(s) that were wrong; "
                           "those ideas are worth re-reading.")
            input_func("Press Enter to continue. ")
            session.acknowledge()
        elif phase == "assessment":
            save()
            if assessment_remaining is not None and assessment_remaining() == 0:
                return "assessment"  # every assessment question is already answered; nothing to ask
            print_func(f"\n=== All {len(module['sections'])} sections of objective {oid} are done ===")
            for section in view["summary"].values():
                print_func(f"  {section['title']}: {section['first_try_correct']}/{section['answered']} first try")
            print_func(f"The objective assessment uses {len(view['assessment_questions'])} different questions you have "
                       "not seen in the knowledge checks. Its answers feed spaced review. You can stop at any time; "
                       "answered questions are saved and the rest are asked next time.")
            start = input_func("Start (or continue) the objective assessment now? (y/n): ").strip().lower()
            return "assessment" if start in ("y", "yes") else "paused"
        elif phase == "complete":
            print_func(f"Objective {oid} study path is complete. Use --objective {oid} --adaptive for spaced review.")
            return "complete"
        else:
            raise workflow.CorruptProgress(f"Unknown study phase {phase!r}; the progress file was left unchanged.")
        save()


def remaining_assessment(module, history, progress_path=workflow.PROGRESS_PATH):
    """Assessment questions not yet answered since this objective's assessment started.

    Reads study history (the same file quizzes use) and never changes it."""
    progress = workflow.load_progress(progress_path)
    state = progress["objectives"].get(module["objective_id"]) or {}
    started = workflow.parse_time(state.get("assessment_started_at"))
    if started is None:  # not started (or an older save): nothing counts as answered yet
        return list(module["check_questions"])
    answered = set()
    for row in history:
        moment = workflow.parse_time(row.get("timestamp")) if isinstance(row, dict) else None
        if moment is not None and moment >= started:  # rows without a usable timestamp never count
            answered.add(row.get("question_id"))
    return [qid for qid in module["check_questions"] if qid not in answered]


def mark_assessment_done(module, questions_by_id, progress_path=workflow.PROGRESS_PATH):
    progress = workflow.load_progress(progress_path)
    session = workflow.StudySession(module, questions_by_id, progress["objectives"].get(module["objective_id"]))
    if session.state["phase"] == "assessment":
        session.complete_assessment()
        progress["objectives"][module["objective_id"]] = session.state
        workflow.save_progress(progress, progress_path)
