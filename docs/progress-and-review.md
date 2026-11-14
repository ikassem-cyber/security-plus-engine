# Progress report and due-only review (2026-11-06)

Two learner-facing modes built on the existing policy v1 evidence (`docs/adaptive-learning.md`).
No questions, lessons or scheduling rules were changed; no history schema change.

```bash
python -m security_plus_engine.main --progress               # read-only report, all 28 objectives
python -m security_plus_engine.main --review                 # only items whose review time has arrived
python -m security_plus_engine.main --review --limit 10 --objective 1.2
```

## `--progress` (reads history, never writes it)

For every official objective it shows: status, assessment questions in the bank, answered
(correct/attempts), weak concepts, supported concepts out of concepts that have questions,
reviews due now, and whether a lesson module exists. Below the table it lists the weakest
concepts with the question IDs to revisit, confidence calibration (how often "sure",
"unsure" and "guess" answers were correct), sure-but-wrong counts, objectives that cannot be
practised here yet, and up to five concrete next commands.

Objective status, first matching rule wins:

| Status | Rule |
|---|---|
| weak | Some concept's latest answer to a question was wrong, or correct but guessed |
| untested (no questions yet) | The bank has no assessment questions for the objective (content gap, not a learner gap) |
| not started | Questions exist, none answered |
| supported | Every concept that has questions shows policy-v1 `supported` evidence |
| learning | Otherwise |

Details:
- "Latest" is per question, in stored (append-only, chronological) history order. A later sure, correct answer to the same question clears that weakness.
- A sure but wrong latest answer is flagged as a likely misconception, and such concepts are listed first.
- Knowledge checks are lesson material and are excluded, as in quizzes.
- Only independently reviewed questions (`independent_agent_reviewed` or `human_verified`) build `supported` evidence (final-run CS-02). Answers to unreviewed (`agent_draft`) questions still count as attempts and still schedule their own review, but never make a concept `supported`. New answers to such questions are saved with `provisional: true`.
- HTTPS 4.1-C01 attempts are counted under 4.5-C01, and 1.2-C15 attempts from other revisions are ignored. These are the same rules as `learning.py`, now shared through `canonical_attempts`.
- Records with future timestamps or unknown concepts are ignored. Unreadable or malformed history is reported, and nothing is changed.
- **Supported is not mastery or readiness.** For an objective, it covers only the concepts that have questions. For example, 1.4 shows `0/1` because only one of its 43 concepts has a question.

Next-step order: due reviews, then weak objectives (reread the lesson if one exists, then an adaptive objective quiz), then concepts not yet answered in objectives in progress, then objectives not started (`--study` if a lesson exists).

## `--review`

It asks only assessment questions whose policy-v1 review time has arrived:
- After a wrong answer or a guess: 10 minutes.
- After a correct but unsure answer: 1 day.
- After sure successes: 1, 3, 7, 14, 30 days.

Due items are ordered by the existing `order_for_review`, so concepts with the lowest current-meaning accuracy come first, then the earliest due. Answers are saved exactly as in a normal quiz: confidence before reveal, atomic save, all-option explanations. If nothing is due, it prints the next review time and asks nothing. `--limit` and `--objective` apply. Non-positive `--limit` values are now rejected with exit code 2 instead of a traceback.

## Complete versus missing (evidence as of this change)

| Requirement | State | Evidence / gap |
|---|---|---|
| Structured learning across SY0-701 | **Partial** | Lessons + guided `--study` for 1.1 and 1.2 only (L3 agent-reviewed, not SME). 26 objectives have no lesson. Concept maps exist for all 28 (797/797 official items mapped). |
| Why each option is right/wrong; BEST/FIRST/MOST cues | **Complete for the current bank** | All 183 questions have one rationale per option. All 70 prompts containing BEST/FIRST/MOST/PRIMARILY/LEAST have a selection explanation (checked 2026-11-06). |
| Confidence before reveal; adaptive mastery | **Software complete (policy v1)** | Confidence is required before feedback, and evidence is saved atomically. Mastery is a documented heuristic, not calibrated. |
| Spaced repetition from demonstrated weakness | **Complete for assessment questions** | Due-only `--review`, weakest first. Knowledge checks are still not spaced-reviewed. |
| Progress: covered / weak / untested objectives | **Complete (this change)** | `--progress`. Content coverage dimensions remain in `--coverage`. |
| Question coverage | **Major gap** | 131 assessment questions, in 5 objectives (1.1: 20, 1.2: 79, 1.4: 1, 2.1: 30, 4.5: 1). 23 objectives have none. The roadmap needs about 1,440. |
| Practice exams, PBQs, readiness | Missing | Roadmap M4/M7. |
| Human/SME verification | Missing | No content is L4. |

## Tests

`tests/test_progress.py` has 28 tests: synthetic blueprint and bank, an injected clock, the production HTTPS alias, all 28 production objectives, and the CLI with mocked history I/O. Mutation-checked on a scratch copy by:
- treating guesses as strong
- counting answered-but-not-due items as due
- reporting partial support as `supported`
- reviewing items before their due time

Each of these mutations fails the tests.
