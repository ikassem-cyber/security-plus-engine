# Independent review: acceptance-phase changes (2026-11-08)

Reviewer: an independent AI agent working read-only. It did not write these changes. This is not SME verification.
Method: every Python run used a fresh `mktemp -d` cwd, a fresh `SPE_DATA_DIR` and `PYTHONPATH=<repo>/src`. Probe
scripts were kept in the session scratchpad, outside the repository. `data/user/` was not read. Only this file was edited.

**Result: 0 critical, 0 high, 2 medium (AC-01, AC-02), 3 low (AC-03..AC-05) defects, plus 4 concerns.**

## 6. Test suites (run first)
| Suite | Command | Result |
|---|---|---|
| Core | `python3 -m unittest discover -s <repo>/tests -t <repo>` | `Ran 913 tests in 378.110s` / `OK (skipped=35)` |
| Web | `.venv-web/bin/python -m unittest discover -s <repo>/tests -t <repo> -p 'test_web*.py'` | `Ran 50 tests in 67.415s` / `OK` |

There were no failures, so nothing can be attributed to the concurrent browser-E2E agent.

## 1. Mastery policy v3
- **VERIFIED: mastery is derived on read.** `mastery.py`, `readiness.py` and `sourcing.py` never write anything.
  History rows carry only per-attempt facts. No level, stage or mastery-policy version is stored, so real histories
  need no migration.
- **VERIFIED: synthetic histories** (real bank, concept 1.1-C02, reviewed items Q0036, Q3163 and Q3164):
  - Two distinct guess/unsure-correct answers, spaced over days → `emerging`. Lucky guesses never demonstrate.
  - The same item answered sure-correct 6 times over 3 days → `emerging`.
  - Two distinct items 1 h apart, with one repeated 13 h later → `emerging`. A repeat never supplies the spacing.
  - Two distinct items 13 h apart → application `demonstrated`, and foundational `demonstrated` with `basis: implied`.
  - A later miss → `at_risk`, not erased. A guess-correct afterwards does not clear it.
  - A foundational miss after the implying evidence → foundational `at_risk` while application stays `demonstrated`.
  - After 60 days → `at_risk`.
- **VERIFIED: a perfect learner is not trapped.** In 4 sittings 13 h apart on 1.1, they reached 6 concepts at
  application and 1 at advanced, with 20 holds. With the hold disabled the same run reached only 1 concept, so the
  hold helps progression. On the whole bank, 4×30 answers touched 69 concepts; 3 reached a stage (breadth first).
- **VERIFIED: reachability recomputed** on 2,999 reviewed, non-retired items over 718 concepts: foundational 0 own /
  677 implied, understanding 50, application 646, advanced 40, 41 concepts with no reachable dimension. These match
  `docs/adaptive-policy.md` exactly.
- **VERIFIED: unreviewed and retired items are never due.** Q0002 (unreviewed) and Q2285/Q2341 (retired) give
  `due_question_ids == []` and `next_review_time is None`.
- **Judgement: understanding reachable for only 50 concepts is NOT a blocking defect.** The stage is the highest
  demonstrated dimension. `START_TIER` sends none, foundational and understanding all to medium. Adaptive decisions
  are made per answer, with no gate requiring understanding. It is a reporting and content-debt concern: about 668
  concepts will always show understanding `none`.
- **DEFECT AC-01 (medium; pre-existing semantics, encoded by `test_mastery` `regained`).** `at_risk` caused by a miss
  is cleared by re-answering the same, just-revealed item. The scheduler makes a missed item due again after 10 min.
  - Repro: Q0036 and Q3163 answered sure-correct 13 h apart; Q0036 missed on day 1, then answered sure-correct 11 min
    later. Result: application `demonstrated` and stage `application`.
  - This contradicts the v2 rationale that a revealed item is not evidence. In normal review flow it makes `at_risk`
    last minutes.
  - Fix: only a sure-correct answer on a *different* item, or on the same item at least
    `demonstrated_min_spacing_hours` after the miss, clears `at_risk`. Update `regained`.
- **DEFECT AC-02 (medium).** 41 concepts can never demonstrate any core dimension, because each has only 1 reviewed
  item per dimension. They include 4.5-C01 (HTTPS), 4.5-C03 and 13 concepts in 1.2. A perfect learner stays at stage
  `None` on them forever.
  - The policy note says this is "reported, not hidden", but no engine output, `content-backlog`, `remaining-work` or
    `defect-register` entry surfaces it. Only the prose count in `adaptive-policy.md` mentions it.
  - Fix: compute reachability in `content_audit` / `coverage_matrix`, show "cannot be demonstrated with the current
    bank" in progress, add a backlog entry, and add one reviewed item to a single-item dimension for each of the 41.
- **DEFECT AC-05 (low, docs).** The policy `change_note` says "levels can only become more conservative". That holds
  only from v1 to v2. Under v3, foundational is `demonstrated` where v1 and v2 reported `none` (repro: two application
  items only). Fix: reword the note to say v3 relaxes foundational only.

## 2. PBQ grading
- **VERIFIED: references score full.** All 77 PBQs score full marks in both partial and strict mode.
- **VERIFIED: malformed responses never raise.** No exception across 77 PBQs × each task × 20 junk values ×
  appended/replaced variants × both modes, plus whole-response junk. Junk values included None, lists, dicts, `10**400`,
  NaN, mixed lists and malformed rules. The PS-01..03 examples pass.
- **VERIFIED: the cap closes PS-04/05/06/08/10/18.** Every possible single extra allow, including `any` wildcards, was
  placed before the reference on all 6 rule tables. No forbidden-open submission scores full.
  - The task score is capped at 0.5.
  - The best whole-PBQ fraction with a forbidden flow open is 0.60 / 0.727 / 0.70 / 0.727 / 0.769 / 0.769, all below
    0.8.
  - Concepts mapped only to other tasks stay at 1.0, which is correct.
- **VERIFIED: stored scores are not regraded.** The only `grade()` calls are live submission (CLI, web) and mock
  scoring of the in-progress form. Mastery and readiness read the stored `fraction` and `task_scores`.

## 3. Retired items
- **VERIFIED: served nowhere.** Q2285 and Q2341 have `retired: true` and a reviewed revision
  (`review-revisions-acceptance.json`). The Q0002 rollback is recorded; Q0002 stays unreviewed and is excluded from
  evidence and mocks. Retired items are excluded from:
  - the CLI quiz pool, `--review` and study assessment (the validator rejects retired module and knowledge-check IDs)
  - `web_service` assessment, review and adaptive queues
  - `adaptive_session._validated` and `sourcing`
  - mock pool, `study_plan` and progress due lists
- **VERIFIED: history still counts.** Q2285 + Q1185 → application `demonstrated` with Q2285 in the evidence; same for
  Q2341.
- **DEFECT AC-04 (low).** `web_app.py:601` passes `ws.assessment_pool()`, which excludes retired items, to
  `adaptive_session.after_pbq`. Mastery used for PBQ remediation therefore ignores retired-item history. Fix: pass
  `list(ws.questions_by_id().values())`; sourcing already filters retired items.

## 4. Acronym matcher
- **VERIFIED.**
  - "subject alternative name" is now only in `ENTRY_ALIASES["ACR-240"]`.
  - ACR-239's mentions and taught concepts are 3.4-C10 and 3.4-C21 only, with no 1.4 certificate content.
  - The 3.4 lesson contains the reviewer-edited text ("handled by the storage itself"), not the draft.
  - Q3890 and Q3891 are reviewed 3.4-C21 storage-SAN scenarios.
  - ACR-240 keeps 1.4-C36, Q0356 and its PBQs. 327/327 still meet the gate.
- **DEFECT AC-03 (low).** `acronym_coverage.load_static_content` does not skip retired items. Q2341 still counts as
  applied evidence for ACR-251, and Q2285 for ACR-063. No status changes today: I recomputed without retired and
  unreviewed items and all 327 still meet. Fix: filter `retired` (and unreviewed) items in `analyze`.

## 5. Modified tests
There is no pre-change copy of the untracked test files: the cached `.pyc` files are current. I judged the hunks by
their content and checked them by mutation.
- The changed hunks in test_mastery, test_b2_adaptive, test_final_learner_scenarios, test_simulations, test_pbq,
  test_mock_and_readiness, test_curriculum, test_objective_1_4_curriculum and test_web_service are legitimate
  consequences of the v2/v3 policy, the reviewed legacy revisions (Q0001/Q0003), the retirements and the
  `save_quiz_attempt` rename.
- **CONCERN (weakened but compensated).**
  - test_simulations `test_strong` and `ProvisionalInflationTests`, and test_final_learner `same-but-sure`: the
    "stage reached" assertions became "sure-correct evidence exists" or are now checked under v1. New multi-day and
    1.1 positive controls were added.
  - `test_evidence_rises_roughly_monotonically` went from "+3 demonstrated" to "> first".
  - `test_forgetting` moved its relearn/at_risk checks to `test_forgetting_after_demonstrating`.
  - `test_original_q0003_is_unchanged` now asserts the full record, which is stronger.
- **VERIFIED: new tests fail on the old behaviour (mutation).**
  - Cap set to 1.0 → 391 subtest failures in `test_pbq_scoring_hardening`.
  - `foundational_implied_by = []` → 5 failing tests in `test_mastery`.
  - `is_retired` always false → `test_every_serving_path_skips_retired_items` fails.
  - Hold disabled → 2 failing tests in `test_final_learner_scenarios`.

## Other concerns
- An objective-scoped session (1.1) ends with "no suitable question for any concept in scope" after 7 answers in a
  later sitting. This is pre-existing and the same with the hold disabled.
- The hold is soft: the second pass of `start()` can still serve a held item. That is acceptable because it prevents
  traps.
- Dashboard question counts (`progress.build_report` on the full bank) include the 2 retired items.
