# Personalised daily study planner (QUEUED #2 item 2)

Module `src/security_plus_engine/planner.py` (no Streamlit import), CLI `--plan`, web page **Study Planner** (last
entry of the sidebar). Tests: `tests/test_planner.py` (core + AppTest), `tests_e2e/test_planner.py` (Playwright).

## What it is

An ADVISORY plan for today plus a calendar to the exam date. It never records attempts, never changes mastery and
never writes any file (tests compare every learner file byte-for-byte and check that no file is created).

```
python3 -m security_plus_engine.main --plan [--minutes N] [--exam-date YYYY-MM-DD]
```
`--minutes` (10-720, default 60) is the study time available per day; `--exam-date` defaults to 2027-01-11. Both
are rejected without `--plan`. On the web the same two inputs are a number field and a date field.

## Inputs and where each judgement comes from (no parallel calculation)

| Need | Engine source |
|---|---|
| Evidence eligibility | `evidence.build_context` (the one EvidenceContext constructor) over study, PBQ, mock, exposure-ledger history and open test-session showings — the inputs `evidence.load_context` reads; the web uses `web_service.evidence_context`. Every answer is judged by `context.verdict`. |
| Mastery (policy v7) | `mastery.concept_mastery` with the exposures every web page passes (`web_service.exposure_map`; CLI: `evidence.collect_exposures((), (), mocks, ledger, showings, now)`) → "at risk" concepts. |
| Objective progress | `progress.build_report(context=...)` → supported concepts per objective/domain. |
| Overdue reviews | `learning.due_review_queue` (review policy v1) over reviewed, non-retired items, most overdue first. |
| Readiness | `readiness.readiness` → verdict and qualifying fresh mocks (shown as experimental context only). |
| Domain weights | `data/exam_profile_sy0_701.json` (`published_facts.domain_weights`). |

"Started" concepts and "currently missed" items use only answers whose verdict has no status blocker (provisional,
unreviewed, retired, superseded, knowledge check, concept mismatch, inconsistent record, ...). A correct answer that
the engine calls a revealed repeat never clears a weakness. Tests cover provisional, retired, unreviewed, revealed
repeats and exposure-ledger showings.

## Today's blocks (priority order)

1. **Overdue spaced reviews** (Spaced Review / `--review`): at most 50% of the day while other work is pending; the
   rest carries over with a warning.
2. **Weak-concept remediation** (lesson section in Study, then Objective Test / Adaptive Session;
   `--lesson OBJ` then `--adaptive-session OBJ`): at-risk concepts (mastery v7) first, then sure-wrong answers, then
   most missed items in the last 30 days; ties go to the higher-weight domain. At most 30% of the day (at least one
   concept when 10 minutes remain).
3. **New material** (Sequential Learning / Study; `--study OBJ`): not-yet-started concepts in official objective
   order, paced so they finish 15 days before the exam. If official order cannot finish in time, the plan switches
   to highest-weight domains first and says so.
4. **Mixed practice / mock** as the date nears: from 42 days out a daily 15-minute domain-weighted mixed block
   (Mixed Practice); full mocks (Mock Exam / `--mock`, ~105 min) 28, 21, 14, 7 and 3 days before the exam (the
   readiness gates need 3 qualifying fresh mocks within 30 days, the last within 14). No mock within 2 days of a
   submitted one; a mock day with less than 105 minutes gets a warning instead.
5. **PBQ** (PBQ Practice): a reviewed, untried PBQ (weak objectives first), else the weakest eligible first attempt;
   every third day in the build phase, every day later when time allows.

Phases: build (> 42 days), consolidation (15-42), final (1-14), exam day (light review only, ≤ 30 min, no new
material), past (warning; reviews and weak concepts only; no calendar).

## Calendar and honest warnings

The calendar has one row per day until the day before the exam (max 366): phase, new concepts and objectives, mixed
/ mock flags, behind-pace days, planned minutes. Later days keep 25% free for reviews that cannot be predicted.
Warnings state, with numbers: concepts that would not be reached by the exam (by domain) and the minutes per day
that would finish them (binary search over the same simulation), finishing after the target date, too few mock days,
review/remediation backlog, and too few days for a final-review phase.

## Assumptions (not measurements)

1.5 min per review question, 10 min per weak concept, 6 min per new concept, 15 min per mixed block, 105 min per
mock (90 timed + review); dates are UTC calendar days. These are planning heuristics (Claude Code, 2026-11-09), not
validated study-time data, and the plan is not an exam-readiness estimate.
