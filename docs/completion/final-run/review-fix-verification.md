# Independent verification of the final-run fixes (2026-11-08)

Verifier: an independent AI agent working read-only. I did not write the fixes. This file is the only one I changed.

Method:
- I re-ran each finding's original evidence against the current code. Every run used a fresh `mktemp -d` working
  directory, `SPE_DATA_DIR` set to a fresh temp directory, and `PYTHONPATH=<repo>/src` (plus `<repo>/tools` for the
  tools). Web probes used `.venv-web/bin/python` with `streamlit.testing.v1.AppTest`.
- I did not open `data/user/`, made no commits and installed nothing. Probe scripts live in the session scratchpad,
  outside the repo.
- **Mutation check (would the new tests fail on the old code?):** I copied the repo to a temp dir, leaving out `.git`,
  `.venv*` and `/data`. For each fix I reverted only the fix line in the copy and ran the fix's new tests. "Killed"
  below means the new test failed once the fix was reverted.

Verdicts:
- **VERIFIED** means the original repro no longer reproduces and nothing regressed.
- **PARTIAL** means part of the finding remains.
- **NOT FIXED** means the original repro still reproduces.
- **REGRESSION** means the fix broke something that worked before.

## Code and security findings (review-code-security.md)

| ID | Verdict | What I ran | Result |
|---|---|---|---|
| CS-01 | VERIFIED | I copied the live PBQ-0001 as PBQ-9999 and removed deny flow F08 (internet→web_server http; the old "#7"). Then I ran `new_pbqs.check` with `permitted_extra_allows` set to `[0]`, `[1]`, `[None]`, `"x"` and `[["internet","web_server"]]`, each with rationale `"n/a"`. | Without a permitted list, the gate reports `T2: 1 extra allow rules keep full marks, e.g. [('internet','web_server','http')]`. Every malformed list now gives `passed=False`, with `permitted_extra_allows entry 0 must name a known concrete [source, destination, service]` and probe status `malformed`. A *valid* permitted list that covers the leak passes, as intended. All 6 live rule tables are `probed`. Mutation: killed (7 failures). |
| CS-02 | VERIFIED | I used `ws.record_attempt` on draft Q0001 plus a reviewed item of the same concept, with the timestamps shifted 2 days apart. I ran `ws.concept_evidence` and `ws.dashboard`, then repeated with a legacy (unflagged) draft row. | Draft rows are saved with `provisional: True`; reviewed rows carry no flag. Status is `learning` and `supported_concepts=0`, both for flagged rows and for legacy unflagged rows (`distinct_sure_correct=1`). Mutation: the `learning.py`, `web_service.py` and `main.py` parts are each killed. See the challenge below and FV-01. |
| CS-03 | **PARTIAL** | First: `SPE_DATA_DIR=<canary> python3 -m unittest discover -s <repo>/tests -t <repo> -p test_b1_integrity.py`. Second: the same command **without `-t`**, which is the form README.md:110 and CLAUDE.md document (`python -m unittest discover -s tests -v`). | With `-t <repo>`: OK, and the canary stays empty. Without `-t`: **`FAILED (failures=26)`, and the canary held `study_history.json`, `mock_cli_in_progress.json` and `.study_history.lock`.** The cause: without `-t`, `tests` is the top-level directory rather than a package, so `tests/__init__.py`, which holds the `os.environ.pop`, never runs. The fix protects only the `-t` invocation from docs/phase3/final-report.md §9. See FV-03. |
| CS-04 | VERIFIED | `printf '²\n1\nsure\n' \| python3 -m security_plus_engine.main --limit 1` | `Please enter a number from 1 to 4.`, then a normal finish (exit 0, no traceback). `study.py:52` and `curriculum.py:612` use `isascii() and isdigit()`. Mutation: all 3 call sites killed. |
| CS-05 | VERIFIED | `new_pbqs.install` with `PBQ_DIR`, `MANIFEST` and `SUBSKILLS` patched to temp paths, and these targets: `../../escaped_outside_pbq_dir.txt`, `../../pbq_x.json`, `/tmp/pbq_x.json`, plus a symlink `pbq_link.json` that points outside. I also ran `new_items._safe_target("../x.json")`. | All refused with `ValueError`. Nothing was written outside the directory and no manifest was created. Mutation: killed. |
| CS-06 | VERIFIED | `replace_pbq._atomic_write` and `relabel_difficulty._atomic_write` on 0644 and 0664 files, and on a new file. Then `find src docs tools tests -type f ! -perm -o=r`. | The mode is kept (0644→0644, 0664→0664). New files are created 0644. No temp files are left. **No repo file under src/, docs/, tools/ or tests/ lacks world-read, so none is 0600.** Learner files stay 0600 by design (documented in `history.atomic_write_text`). Mutation: killed. |
| CS-07 | VERIFIED | I symlinked `mock_exam_in_progress.tmp` to `victim.txt` and called `ws.save_mock_progress({"a":1})`. | The victim still reads `keep`. Progress is written via an O_EXCL unique temp file, fsync and replace (mode 0600). The `generation.py` writers use the same helper. Mutation: killed. |
| CS-08 | VERIFIED | Malformed-row fuzz: `question_id` given as a list or a dict, across `mastery.concept_mastery`, `readiness.validated_attempts`, the full `readiness.readiness`, `adaptive_session.start`, `learning_state`, `due_question_ids`, `progress.build_report`, `ws.dashboard`, `ws.review_queue`, `ws.adaptive_queue`, `get_adaptive_question_order` and `study_plan.build_plan`. | None crash. Mutation: killed. (A list-valued `confidence` still crashes; see FV-02.) |
| CS-09 | VERIFIED (core) | `pbq._number` over 22 inputs. `_validate_numeric` with `tolerance=inf` and with `answer=nan`. `_grade_numeric` with `"inf"`. | `nan`, `inf`, `-inf`, `Infinity`, `1e400`, float inf/nan and `True` all give None. The validator rejects inf and nan. The `"inf"` answer is graded `incomplete`. Residual (low, not part of the stated fix): `$1,2,3` still parses as 123, and `2027/02-16` is still accepted. Mutation: killed. |

## Web findings (review-web-app.md), with AppTest under .venv-web

| ID | Verdict | What I ran | Result |
|---|---|---|---|
| WA-01 | VERIFIED | PBQ-0002 (match, multi_select and order tasks), one match field set, confidence `guess`, then Submit. | A warning says the tasks are "blank or incomplete" and **nothing is saved (0 rows)**. A checkbox labelled "I understand T1, T2, T3 are blank or incomplete…" appears. After ticking it, 1 row is saved. Mutation: killed (2 tests in `test_web_phase1`). |
| WA-02 | VERIFIED | PBQ-0001 T2 with three inputs: a reference rule plus `EXTRA TOKENS`; the same rule comma-separated; and `garbage line here`. Confirmation ticked, then Submit. | Each shows "fix these rule lines…" and saves 0 rows. Mutation: killed. |
| WA-03 | VERIFIED (AppTest scope) | I started a 10-item mock, rewrote `started_at` so 2 s remained, ran the page, waited 3 s, chose an answer and confidence, and clicked Save. | It shows `Time left: 0:00:01` and "Less than 5 minutes left…". After the click there is no exception, then "Time expired at HH:MM UTC… not counted". The progress file is removed and 1 mock-history row is written. `st.fragment(run_every=15)` exists, so a real browser should count down, but AppTest cannot show the passage of real time. Mutation: killed. |

## Learner-path and defect-register items

| ID | Verdict | What I ran | Result |
|---|---|---|---|
| LT-01 | VERIFIED | `learning.canonical_attempts` on rows whose `concept_id` is a list, a dict or a valid string. I also ran the fuzz from CS-08 with `concept_id` as a list or dict. | Only the valid row is yielded, and no engine path crashes. Mutation: killed (`MalformedRecordTests.test_unhashable_concept_id_is_ignored_not_a_crash`). |
| LT-02 | VERIFIED | `progress.build_report` with two wrong knowledge-check attempts on Q0132, then with one assessment attempt added. | The first gives attempts 0, `not_started`, no weak concepts and nothing due. The second gives attempts 1, correct 1, so assessment rows still count. Mutation: killed. |
| F-D01 | VERIFIED | `extra_allow_probe_status` on all live rule tables and on the malformed cases from CS-01. I also ran the gate with the probe patched to raise. | Live tables: 6/6 `probed`. Malformed tables: `malformed`, and the gate fails. When the probe raises, the gate reports "extra allow probe failed" (`test_gate_fails_closed_when_the_probe_raises`). Note: reverting `strict=True` in `new_pbqs.check` alone is **not** caught by any test, because the validator rejects malformed lists first. That is defence in depth, not a gap. |
| F-D02 | VERIFIED | `_number` on `2027-02-30`, `2023-02-29`, `0000-01-01`, `2024-02-29` and `2027-02-16`. | The three impossible dates give None. `2024-02-29` gives 20240229 and `2027-02-16` gives 20270216. Mutation: killed. |
| F-D03 | VERIFIED | Covered by CS-06 above. I also ran `test_new_pbqs.AtomicReplaceTests`. | The writes are atomic (temp file, fsync, replace, temp cleanup on failure) and the mode is preserved. |
| F-D04 | VERIFIED | PBQ-0002 copied as PBQ-9997. I appended "(see R#)" for each T1 solution ID to T2's choice labels, then ran `new_pbqs.check`. | The baseline shows no leak problem. The modified copy reports `T2 names rows that answer T1 (selecting them scores 4.00/4)`. Mutation: killed. CS-11 (the scan's narrow scope, and a `None` label raising `TypeError`) remains open. It was not in scope. |
| F-D05 | VERIFIED | Ran `test_b2_adaptive.StalledAdvanceRecencyTests`, then read the code. | A 90-day-old sure-correct answer no longer ends the concept early. A 1-day-old one still hands over. Mutation: killed. |
| F-D06 | VERIFIED (12 h version) | Current code, `REVIEW_ALTERNATION_WINDOW = 12 h`. Previous attempt was a review, with a due miss older still. I ran `adaptive_session.start` at gaps of 5 min, 1 h, 11 h, 13 h and 120 days. | Results: `question` at 5 min, 1 h and 11 h (alternation holds); `review` at 13 h and 120 days (it does not). `test_phase1_persistence.ReviewAlternationTests` passes. Mutation (removing the window): killed by `ReviewAlternationAfterAbsenceTests`. Cosmetic: the line-116 comment still names `RECENT_REVIEW_WINDOW` for the separate repeat-block window, which is correct. |
| F-D07 | VERIFIED | `mock_exam.assemble_form(QUESTIONS, ...)` on the unfiltered bank, at sizes 90, 30 and 10 with seeds 1, 7 and 99. | Every form fills to its full length (90 = 87 MCQ + 3 PBQ, 30 = 27 + 3, 10 = 9 + 1). There are 0 duplicates, 0 unreviewed items, and every domain quota is met exactly. The form is identical to one built from a pre-filtered reviewed pool. The callers (`web_app`, `exam_cli`, `pilot_demo`) already pre-filter, so their behaviour is unchanged. Mutation: killed. |

## Challenges

- **Does CS-02 keep reviewed evidence unchanged?** Yes. Two reviewed sure-correct answers a day apart give the same
  `learning_state` with and without the `unreviewed_ids` filter, and the concept is `supported`. The filter only
  drops unreviewed question IDs from `strong_times`.
  - Side effect: new draft attempts are now flagged `provisional`, and `learning_state` skips provisional rows
    entirely. So the draft's *review schedule* is no longer updated by new answers. A legacy unflagged draft row
    keeps its schedule.
  - Together, these two behaviours cause FV-01.
- **Mastery v1 or v2 semantics:** the only mastery change is CS-08 (`isinstance(qid, str)`). Unhashable IDs were
  previously a crash, so v1 results for valid history are unchanged. `mastery_v2.STATUS == "preview_inactive"`. v2
  is used only in the preview column on the Objective Mastery page, as before.
- **Weakened assertions in tracked tests (`git diff -- tests/`):**
  - Most hunks are mechanical: `save_history` became `save_quiz_attempt`, and bank counts are now derived from the
    install manifests.
  - Two older hunks removed "hard"-label minimums (`test_objective_1_2_curriculum` `mix["hard"] >= 5`, and
    `test_objective_1_3_curriculum` `hard >= 15`). Both cite the documented relabel decision of 2026-11-07.
  - One hunk changed an exact heading count to `>= 16`, with an exact recount on the bank minus the batches.
  - `test_workflow` now ignores the lock file.
  - None of these touch the fixes under review, and I judge each to be justified, not a weakening of a fix check.
  - In `test_web_phase1`, the PBQ tests gained a confirmation step and assert the new warning. That makes them
    stronger.
  - The fix tests themselves are in untracked files, so git cannot show earlier versions of them. I judged them by
    mutation instead.
- **New tests are meaningful:**
  - Every fix test I mutated failed once its fix was reverted: 20 of 20 targeted reverts across the CS, WA, LT and
    F-D fixes.
  - The one exception is the redundant `strict=True` flag noted under F-D01.
  - CS-03's own test passes only under `-t`. Run the documented way with `SPE_DATA_DIR` set, it would not protect
    anything (see FV-03).

## New findings

| ID | Severity | Finding | Repro |
|---|---|---|---|
| FV-01 | Low | A learner's *legacy* (unflagged) attempt on one of the 33 unreviewed items stays due in Spaced Review forever. New answers on that item are saved `provisional`, and `learning_state` ignores provisional rows, so the old schedule is never advanced. This affects web Spaced Review and CLI `--review`, because both review pools include unreviewed items. | Write one legacy row on Q0001, 5 days old and sure-correct. `ws.review_queue` contains Q0001. Call `ws.record_attempt(Q0001, correct, "sure")` 3 times; Q0001 is **still due**. Fix: drop unreviewed items from the review pools (as `adaptive_session` already does), or let provisional rows advance the schedule without counting as evidence. |
| FV-02 | Low | The CS-08 / LT-01 hardening is incomplete. A hand-edited row with a list-valued `confidence` still raises `TypeError: unhashable type: 'list'`. The cause is `confidence in {"sure", ...}` at `learning.py:107` and `mastery.py:153`. It crashes `learning_state`, `progress.build_report`, `ws.dashboard`, `ws.review_queue`, `adaptive_session.start`, `readiness.readiness` and `study_plan.build_plan`. The bug predates the fixes (it is present in HEAD). | Take a valid row and replace `confidence` with `["sure"]`, then call `ws.dashboard([row])`. Fix: `isinstance(c, str) and c in {...}`. |
| FV-03 | Medium (CS-03 residual) | The project's documented test command (`python -m unittest discover -s tests -v`, README.md:110 and CLAUDE.md) never imports `tests/__init__.py`. A pre-set `SPE_DATA_DIR` therefore still receives test writes. | See the CS-03 row. Fix: also pop the variable in each suite's module prelude or a shared helper that every test file imports, or document and enforce `-t <repo>`, for example with a guard that fails the run when `SPE_DATA_DIR` is set. |

## Full test suite

- Command: `cd $(mktemp -d) && env -u SPE_DATA_DIR PYTHONPATH=<repo>/src:<repo> <repo>/.venv-web/bin/python -m unittest discover -s <repo>/tests -t <repo> < /dev/null`
- Result: **`Ran 857 tests in 267.793s` and `OK (skipped=3)`**. The run uses the web venv, so the AppTest suites were
  included.
- The mutations were made only in a copy of the repo in a system temp directory. Each mutated file was restored
  after its run, and the real repo was never mutated.

## Counts

There are 21 items in all. VERIFIED 20 (including CS-09 core, WA-03 within AppTest's scope, and F-D06 at 12 h) · PARTIAL 1 (CS-03) · NOT FIXED 0 ·
REGRESSION 0. New findings: FV-01 (low), FV-02 (low), FV-03 (medium, CS-03 residual).
