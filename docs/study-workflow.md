# Guided study workflow

`python -m security_plus_engine.main --study 1.2`

**Learn section → immediate knowledge checks → feedback and remediation → next section → objective assessment → adaptive spaced review.**

## Pieces

| Piece | Role |
|---|---|
| Lesson `sections` (`data/curriculum/objective_*.json`) | Short groups of 1–5 concepts. Each has 2–5 `knowledge_checks`, and every concept gets at least one. |
| Question `purpose` | `knowledge_check` for immediate checks; `assessment` (the default, and every legacy question) for objective assessment and spaced review. |
| `workflow.StudySession` | A pure state machine with no input or output. Phases: `learn → check → feedback → … → retry → retry_feedback → section_summary → (next section) → assessment → complete`. A future visual interface drives the same object. |
| `study.run_study` | Text adapter: prints each step, reads answers and confidence, saves after every step. |
| `data/user/learning_progress.json` | Private resume state and knowledge-check results. Atomic replace; never committed. |

## Rules

- **Two separate pools.** The validator rejects a knowledge check that appears in a module's `check_questions`, and an assessment question that appears in a section. Quizzes (`run_quiz`, `--adaptive`, `--objective`) skip knowledge checks entirely. A test also rejects knowledge checks that restate a same-concept assessment prompt.
- **History is untouched.** Knowledge-check answers are saved only in `learning_progress.json`. They never enter `study_history.json`, so they cannot affect spaced review, concept evidence or the adaptive order. The assessment at the end is an ordinary adaptive quiz on the objective, saved to study history as before.
- **Feedback.**
  - Every answer shows the explanation and a rationale for each option.
  - A wrong first answer also shows a remediation block: the concept's definition, its common mistakes and an exam cue.
  - The question is queued for one retry at the end of the section, with the options rotated. Retries are recorded separately from first tries.
- **Scoring.** For each section: first-try correct out of answered, retries correct, and "sure but wrong" (a calibration warning).
- **Resume.** What is pending is derived from the recorded answers, never from stored positions:
  - The next check is the first one in the section with no first-try answer.
  - The retry queue is the checks answered wrong on the first try with no retry yet.
  - State is saved before feedback is shown, so an interruption never loses an answer; the next run re-shows the same feedback.
- **When a module changes.**
  - Sections are found again by id.
  - Answers to questions removed from a section are archived (`archived`), never dropped, and an answer is archived before it could be overwritten.
  - Checks added anywhere, including earlier sections or a finished path, are asked on the next run, and nothing already answered is repeated.
- **Unusable files.** An unreadable or unusable progress file is reported and left unchanged. This covers an unknown phase, wrong field types and malformed answer records.
- **The assessment** asks the module's assessment questions explicitly and can be resumed. Only questions not answered since the assessment started are asked, and the path is marked complete when none remain. Older saved states without a start time count only answers given from then on.

## Not yet

- No spacing for knowledge checks themselves. Spaced review uses assessment questions only.
- No per-learner adaptation of section order.
- Only objectives 1.1 and 1.2 have sections.
