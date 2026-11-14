# Student Readiness Tracker and external benchmark log (GitHub issue #2)

Modules: `src/security_plus_engine/readiness_tracker.py` (the report; no Streamlit import) and
`src/security_plus_engine/benchmark_log.py` (the learner's record of third-party practice exam results).
Web page: **Readiness Tracker** (sidebar, just before Study Planner). CLI: `--tracker` and `--benchmark-add`.
Implemented by Claude Code (worker W-SRT, 2026-11-09). This is AI-agent work. It has not been checked by a human
reviewer or a subject-matter expert. The implemented-vs-missing inventory it builds on is
`docs/completion/srt/inventory.md`.

## What the tracker shows

| Section | Engine source (reused, never recomputed) |
|---|---|
| Overall status | `readiness.readiness()["verdict"]` shown word for word, with the gates met, `SCOPE_NOTE` and `NOT_MEASURED`. The best possible wording is "Bank targets met; external criteria not verified". |
| Coverage across the 28 objectives | `progress.build_report(context=...)` gives practice status, attempts and supported counts. `coverage.item_status` / `summarize` give official items. |
| Studied vs demonstrated | **Practised**: a concept with any answer the verdict lets through, using the shared weak rule's `started` set. **Lesson studied**: a guided `--study` section whose knowledge checks were all answered (`learning_progress.json`). **Supported**: from `learning.learning_state`. **Demonstrated**: `concept_mastery` reports `intended_demonstrated`. |
| Concept drill-down | `mastery.concept_mastery` (policy v7) gives the level per dimension, intended or not, retention, PBQ, calibration and `explain()`. `mastery.reachability` gives the content gaps. Per concept the tracker also lists the due reviews, the next review and the latest valid evidence. |
| Retained mastery per dimension | Counts of each level (demonstrated / at risk / emerging / none) per core dimension, plus retention and PBQ. These are given overall and by domain. |
| Spaced review, due / overdue | `learning.due_review_queue`, `review_schedule` and `next_review_time` (review policy v1). |
| Weak and at-risk concepts | `readiness_tracker.weak_concepts()` (THE shared weak rule; see below). The at-risk reason is either age (no new sure-correct answer for more than `at_risk_after_days` = 45) or a miss that has not been cleared. |
| Timed mocks, per domain, PBQs | `readiness()["mock_exams"]["results"]`: qualifying, counted (the last 3 qualifying mocks), rejected codes plus plain text, `by_domain`, fresh items and guess share. `readiness()["pbq"]` gives `by_pbq`, the recent counts and `not_first_attempts`. |
| Attempts vs valid evidence | Every unique study answer is judged with `context.verdict(use="evidence")`. The groups are: sure-correct (positive), wrong (negative), correct but not "sure" (recorded, never positive), and excluded, counted by blocker. Identity: `eligible + excluded == unique answers`. Readiness's own first-attempt, repeat and stale counts are shown alongside. |
| Blockers / missing evidence | **Learner blockers** are the readiness gates that are not met. **Content gaps** are unreachable concepts and objectives without questions. **Missing evidence** lists count shortfalls against the approved `readiness.THRESHOLDS` (have / need). |
| Next actions | Due reviews first, then weak concepts, objectives not started, the evidence gates, and finally protocol criteria 5 and 6. |
| Reassessment dates | Taken only from existing parameters: the next review (schedule); when a demonstrated dimension turns at risk (latest sure-correct answer + 45 days); the date by which the newest qualifying mock must be repeated (+ `last_mock_within_days`, 14); when the oldest counted mock leaves the window (+ `mock_window_days`, 30); when the oldest counted first attempt leaves the window (+ `evidence_window_days`, 60). |
| Freshness | Report generation time, the latest valid answer, PBQ and qualifying mock, and the age of the evidence per objective. |
| States | Every section carries a `state` of `available`, `insufficient_data`, `no_content` (no reviewed questions) or `withheld_error`. |
| Metric explanations | `METRIC_HELP` (shown in the page's "What the metrics mean" expander). |

### One weak-concept rule
The rule moved out of `planner._learner_state` into `readiness_tracker.weak_concepts()`. The planner now calls that
function, and `weak_reasons()` supplies the reason text, so both views always agree. The behaviour is unchanged:
- A concept is weak when it is at risk in a core dimension (mastery v7), or when the latest **eligible** answer on one
  of its items in the last 30 days is wrong.
- Answers with a status blocker, and revealed repeats, never count.
- Order: at risk first, then sure-wrong, then most missed, then domain weight, then official order.

Tests: `tests/test_readiness_tracker.py::SharedWeakRuleTests` and all of `tests/test_planner.py`.

### What it never does
- It does not set its own thresholds and does not compute its own readiness percentage.
- It does not map a percentage to CompTIA's 100-900 scale.
- It never says "exam ready" and never predicts a pass. Tests scan the CLI text, the notes, the actions, the mock
  reasons and the page text for such claims.
- It never writes a file. The only exception is the benchmark form or `--benchmark-add`, which appends to the new
  benchmark log.
- A malformed study, PBQ, mock or ledger file, or a malformed session document, stops the whole report (fail closed).
  An unreadable `learning_progress.json` or benchmark log only withholds its own section.

## External benchmark log
- File: `external_benchmarks.json` in the learner data dir (`SPE_DATA_DIR` aware). It is a new file, and no existing
  history file is touched.
- Each record holds: provider, date taken, total score (a percentage or correct/total), optional per-domain scores,
  a note (at most 500 characters) and a recorded time. Unknown fields make a stored row unusable.
- The log stores no question, option, answer or explanation text.
- A scaled score such as 750 is refused: record the percentage of questions answered correctly instead.
- Writes take the shared lock, re-read the file first, are idempotent on `benchmark_id`, and replace the file
  atomically while keeping its permission mode. A new file is created as 0600. A malformed file is left untouched
  and nothing is written.
- **Comparison.** For each recorded domain score the tracker shows the engine's confident first-attempt accuracy
  (`readiness()["mcq"]["by_domain"]`, last 60 days) and the latest counted mock's domain percentage.
  - A difference is shown only when the engine has at least `min_unseen_per_domain` (15) first attempts in that
    domain. Otherwise the engine estimate reads "insufficient data".
  - The whole comparison is labelled uncalibrated. Recording a result makes no readiness claim: protocol
    criterion 6 stays the learner's own judgement (`docs/completion/exam-readiness-protocol.md`).

```
python3 -m security_plus_engine.main --tracker
python3 -m security_plus_engine.main --benchmark-add "Vendor name" --benchmark-date 2026-11-08 \
    --benchmark-score 70/90 --benchmark-domain 1.0=80 --benchmark-domain 4=20/28 --benchmark-notes "timed, first try"
```
The `--benchmark-*` options are refused without `--benchmark-add`. `--benchmark-add` needs both a date and a score.

## Tests
| File | What it covers |
|---|---|
| `tests/test_readiness_tracker.py` (core, 28) | Agreement with readiness, progress, mastery and the review queue. Disallowed evidence gives no credit, each with a passing control: guessed or unsure, revealed repeat, provisional, unreviewed, retired, pre-revision (superseded), malformed (inconsistent or no time), a non-independent pair from the installed scenario-family file, and a mock with an excluded item. Fail-closed sources. Read-only check. Learner simulations: no-mastery start, progressive, forgetting, mock-only, and the control that reaches the top verdict. Benchmark comparison. CLI. |
| `tests/test_benchmark_log.py` (core, 11) | Validation. Idempotent append. 0600 for a new file and the existing mode preserved. 12 concurrent appends. A malformed file is untouched. A failed `os.replace` keeps the old file and leaves no temp file. Stray temp files and invalid rows are ignored. |
| `tests/test_web_tracker.py` (AppTest, `.venv-web`) | Empty and partial learners, the drill-down, mock reasons, the benchmark form (records once, refuses scaled scores), a malformed history file, and the page order (Readiness Tracker sits just before Study Planner). |
| `tests_e2e/test_tracker.py` (Playwright) | The page in Chromium: the drill-down, a short mock's reason, no claim text, a benchmark entered with the keyboard, and the history files unchanged. |

## Limits
- "Lesson studied" reads only the guided `--study` workflow (`learning_progress.json`). Sequential Learning progress
  and web knowledge checks, which are not saved, do not appear in it.
- Non-independence protection is only as good as the installed `scenario_families.json`.
- A PBQ "leaves the evidence window" date is not computed, because readiness exposes no per-PBQ first-attempt times.
- Observation, not changed (outside this task): `planner._learner_state` calls `readiness.readiness` without
  `session_showings`. It therefore reads open sessions from `history.data_dir()` even when `plan_for_data_dir`
  is given another directory. The tracker passes the showings of its own data dir explicitly.
