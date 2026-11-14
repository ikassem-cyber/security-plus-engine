# Adaptive learning policy v1

The current milestone uses the existing 33 questions. It adds no questions, exam mode, PBQs, external service or dependencies. This is a transparent study heuristic, not a calibrated prediction of exam readiness.

After selecting an option, the prompt is `Confidence (1 = sure, 2 = unsure, 3 = guess):`. Enter `1`, `2` or `3`, or the case-insensitive alternatives `sure`, `unsure` or `guess`, before correctness or explanations appear. Both forms normalize to the existing stored text values. Invalid confidence is reprompted. An interruption before confidence leaves that answer incomplete; previously completed answers remain saved. Each completed answer writes confidence, correctness, question/concept identity, UTC timestamp, semantic revision where required, and a versioned `mastery_evidence` observation in the same existing atomic history replacement. A failed save propagates before feedback. There is no separate mastery file that can drift out of sync. Evidence is replayed from raw observations; the version marker records how the observation was collected rather than overriding correctness/confidence during replay.

Old list-format history loads unchanged. Missing confidence remains unknown (`None` only in derived state); no old rows are rewritten, and accuracy reports still include them. HTTPS equivalence and C15 revision isolation apply equally to scheduling and accuracy. Records with missing, malformed, naive or future timestamps contribute to historical accuracy when otherwise eligible but cannot establish dated mastery or a schedule. They receive immediate review priority. No timestamps or confidence are guessed.

## Review schedule

Scheduling is per question, with UTC-aware times injected into `learning_state` and `order_for_review` for deterministic tests. Records replay chronologically, with file order breaking equal-time ties. Due means `due <= now`.

| Answer | Next interval | Question stage |
|---|---|---|
| Wrong at any confidence | 10 minutes | Reset to 0 |
| Correct guess | 10 minutes | Reset to 0 |
| Correct unsure or unknown | 1 day | Reset to 0 |
| Correct sure, first or at/after due time | 1, 3, 7, 14, then 30 days | Advance one stage, capped at 5 |
| Correct sure before due | Keep previous due date and stage | No advancement or refreshed strong-evidence time |
| Any answer before due | Earlier of the normal interval (rows above) and the existing due date | Never postpones an existing review |

Intervals run from the qualifying answer time. A new sure success following an unsure/guess/wrong response starts at one day when eligible. Early sure practice can restore a strong observation after a non-strong response but cannot advance the schedule. Wrong/guess answers always shorten review to ten minutes. An answer given before the current due time can shorten but never postpone that review: an early unsure, unknown or sure correct answer after a wrong one keeps the ten-minute review (corrected 2026-11-05; previously an early unsure answer moved it to one day, later than an early sure answer). A session presents each available question at most once; it never loops to fill the ten-minute interval.

**What can be due (FV-01, 2026-11-08).** Only independently reviewed (or human-verified), non-retired assessment items are ever put in the spaced-review queue (`learning.schedulable_questions`, used by `due_question_ids`, `due_review_queue`, `next_review_time`, `--review`, the Spaced Review page, the study plan and the progress report's due lists). An attempt on an unreviewed item, whether flagged `provisional` or an older row written before that flag existed, never makes the item due, so it can no longer sit in the queue forever. The attempt itself is kept in history and still appears in `learning_state`; nothing is rewritten. A retired item (`"retired": true` on its question record, O-3) is never served by quizzes, adaptive selection, spaced review or mock exams, but its historical attempts keep counting toward mastery for the concept it was mapped to when answered (evidence is never moved). Hand-edited attempt fields used as keys (`confidence`, `answer`, `source`, IDs, `pbq_id`, `mode`, ...) that hold a list or object are treated as missing in memory (FV-02, `history.clean_attempt`) instead of crashing; the file is left as it is.

`--adaptive` prioritizes unseen question variants, then due items, then not-yet-due items. Within due items, weaker concept accuracy comes first, then older due time. Future items sort by due time, then accuracy. Ties preserve bank order. Undated legacy evidence retains the previous unseen-concept/weak-concept priority; it does not create invented schedules. All questions remain available even if none are due. `--limit` continues to cap the session. Ordinary mode retains bank order while collecting the same evidence and feedback.

## Concept evidence

`learning` means insufficient current evidence. `supported` requires latest sure/correct evidence on at least two distinct question IDs for the same current concept meaning, with those observations separated by at least 24 hours and each within the last 30 days. Wrong, unsure, guess, or unknown responses remove the strong observation for that question. Early sure repeats do not refresh an existing strong observation. One question can advance its own schedule indefinitely while its concept remains `learning`. These are evidence labels, not a declaration of mastery or readiness; the CLI reports the label and earliest concept review date.

The current bank has only 22 concepts across four objectives. Most concepts cannot reach the breadth threshold with this bank. Different IDs are only a proxy for variation: near-duplicate items still need editorial review. No confidence calibration, difficulty weighting, statistical mastery probability, or validated forgetting model is claimed.

## Option explanations and review

`option_explanations` contains one rationale per existing option in the same order. `selection_explanation` explains BEST/MOST/FIRST cues when present. All production questions have the former; every applicable question has the latter. The loader accepts older custom records without the added fields and validates them when supplied. The original IDs, prompts, options, correct answers, explanations and source strings are preserved. Feedback prints every rationale after confidence and a successful save.

The complete 33-question review is recorded in [question review](question-review.md). Automated checks enforce completeness and selected technical distinctions, not the truth of arbitrary prose. Altering option order requires moving the corresponding explanation with it; options are not shuffled in this milestone.
