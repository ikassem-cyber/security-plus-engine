# Gate 1 — Implementation and regression audit (read-only)

Reviewer: independent read-only AI agent. Probes ran in temp directories and in the session scratchpad, never in the
repository. The audit lead reproduced the starred (★) findings.

## Test runs (reviewer and audit lead agree)
- `PYTHONPATH=src python3 -m unittest discover -s tests`: Ran 644, OK (skipped=22).
- `.venv-web/bin/python -m unittest tests.test_web_app tests.test_web_phase1`: Ran 19, OK.

## Requirement matrix

| Req | Status | Evidence |
|---|---|---|
| A audit/plan | PASS | `docs/phase1-architecture.md`; baseline in `docs/phase1-checklist.md` |
| B coverage matrix + 7-dimension mastery, derived (no migration) | PASS | `coverage_matrix.py`; `mastery.py` (CORE + retention, pbq, calibration); tests `test_coverage_matrix`, `test_mastery`. Content validity of the matrix inputs: see Gate 3 (labels inflate "applied") |
| C 18 categories, modifiers, explanations, configurable policy | PASS | `adaptive_policy.py:31-39` rejects a policy without exactly 18 categories and forbids advancing on a correct guess/unsure; modifiers `:89-140`; `data/adaptive_policy_v1.json`. Behavioural verification: Gate 2 |
| D sourcing | PASS | `sourcing.py:80-178`. Order: validated unseen → relaxed → cooled-down → cache → generation (if enabled) → nearest tier → related concept → draft (provisional) → none |
| E optional generation | PASS | `generation.py:56` `enabled=False`; strict JSON bool; credentials rejected in config; no network imports in `src` |
| F outcomes → mastery/sourcing/readiness | PARTIAL | PBQ subskills and provisional exclusion work. Gaps: readiness `pbq_evidence` has no review-status or fraction validation (D9); the mock gate does not check form provenance or length |
| G Streamlit | PARTIAL | Pages and tests pass; crashes D4, D5, D6, D8 below |
| H simulations | PASS | `tests/test_simulations.py` (8 profiles, no-loop, inventory, disk resume, provisional inflation). No crash-between-decision-and-save test |
| Preserve IDs / learner data / versioned schema | PASS (caveats) | See question-bank diff; new fields optional; `Z` timestamps dropped (D12) |
| CLI history robustness | FAIL | D1, D2, D3, D7 |

## Question-bank diff vs HEAD `e2a0ca0`
- HEAD has 2,216 IDs; the working tree has 2,611. **0 removed**, 395 added, no duplicate IDs.
- **0 `correct_answer` changes**, no concept or objective changes, no option reordering. Historical answer indices keep their meaning.
- 581 pre-existing items had option text edited:
  - 502 changed distractors only.
  - 79 reworded the correct option. Four differ substantially: Q0263, Q0267, Q1331, Q1451.
  - No old correct text became a distractor.
  - The spot-checked edits are documented in `docs/reviews/2026-11-07/`, so they are judged intentional.
- 159 difficulty downgrades, consistent with the hard-bank review.

## Legacy records
- These load everywhere: no confidence, no optional fields, and the legacy concept 4.1-C01. The 4.1-C01 records fold into 4.5-C01.
- Q0001–Q0033 have no `content_review`, so every attempt on them is excluded from mastery and readiness.
- In practice, a learner's entire pre-Phase-1 history contributes nothing to mastery or readiness. This is documented and consistent, but worth telling the learner.

## Confirmed defects

| # | Sev | Defect | Location | Evidence |
|---|---|---|---|---|
| D1 | Medium | CLI `--pbq` grades and shows feedback, then crashes before saving if study or PBQ history is unreadable or malformed; the attempt is lost | `exam_cli.py:142-146` | Reviewer repro in a temp cwd (feed answers to `main.py --pbq PBQ-0003` with a corrupt `data/user/study_history.json` under that temp cwd) |
| ★ D2 | Medium | Plain CLI quiz and `--review` save their in-memory history, loaded once at start, after each answer, unlocked. This overwrites attempts appended meanwhile by the web UI or the CLI adaptive session | `main.py:221`, `main.py:293` | `scratchpad/audit/g1/quiz_overwrite.py` → `concurrent attempt present: False` (reproduced) |
| D3 | Med-Low | `--pbq`, `--mock`, `--readiness` and `--adaptive-session` print raw tracebacks on corrupt or malformed history; `--coverage` and `--review` do too on `[1,"x"]`. No file is written | `main.py:503-514` (only EOFError/KeyboardInterrupt caught) | `scratchpad/audit/g1/cli_corrupt.sh` / `.out` |
| D4 | Med-Low | Study history with non-object entries (`[1,"x"]`) crashes Dashboard, Progress Analytics, Adaptive Session start, Mock Exam start and Readiness | `web_service.py:53-58` (`read_history` lacks the non-object check that `_read_json_list` has) | `scratchpad/audit/g1/web_probe2.py` |
| ★ D5 | Low | The overflow check runs on the UTC-converted time; the page uses raw `fromisoformat`. `started_at="9999-12-31T23:00:00+14:00"` passes validation, then the Mock Exam page raises "date value out of range" on every load and the file is never moved aside | `web_service.py:333` vs `web_app.py:624` | `scratchpad/audit/g1/web_probe.py`; validator acceptance reproduced (`utc_time` returns 9999-12-31 09:00 UTC) |
| D6 | Low | OSErrors other than FileNotFoundError are not handled (progress path is a directory → IsADirectoryError on the page) | `web_service.py:258`, `:383` | `scratchpad/audit/g1/svc_probe.py` |
| D7 | Low | CLI adaptive session catches only HistoryError/ValueError around save/reload; a PermissionError from the lock or temp file gives a traceback. Contradicts the checklist claim "CLI adaptive save errors are caught" | `exam_cli.py:367-377` | code + probe |
| D8 | Low | A mock history record with non-list `items` (`{"items": 5}`) crashes mock assembly (web start and CLI `--mock`) | `mock_exam.py:57-58` | `scratchpad/audit/g1/web_probe2.py` |
| D9 | Low | `readiness.pbq_evidence` does not validate `fraction` or `pbq_id`: fraction 7 → 700% mean (can satisfy the PBQ gate); a string raises TypeError | `readiness.py:127-136` | probe (hand-edited files only) |
| D10 | Low | `--adaptive-session 9.9` is accepted ("no concepts left"); session limit fixed at 20; `--limit` conflict message omits the mode | `main.py:488-491` | probe |
| D11 | Low | CLI mock says "item stays unanswered" when a blank re-entry keeps an earlier answer | `exam_cli.py:196-198` | code read |
| ★ D12 | Low (pre-existing) | On Python 3.10, `learning.utc_time` returns None for `...Z`. Learning state, mastery, readiness, progress and alternation silently drop such records, while sourcing treats them as seen. The engine never writes `Z` | `learning.py:10` | reproduced: `utc_time('2026-11-01T10:00:00Z') → None` |
| D13 | Low | Validator accepts keys like `"00"` or `"٠"` (`str.isdigit`); the page shows the item unanswered while scoring counts it | `web_service.py:356` | probe |
| D14 | Suspected | A future `started_at` is accepted, so `minutes_used` would be negative | validator | not run |

Interface/idempotency labelling:
- CLI `--pbq`/`--mock` PBQ records carry neither `interface` nor `attempt_id`, and neither does any mock result record.
- CLI `--pbq`/`--mock` saves are unlocked read-modify-write, as already documented.

## Final Phase 1 fix round: re-review result
- **Working:**
  - PBQ value shape checks.
  - The structural validator, except D5 and D13.
  - The lock, the `os.link` move-aside and uuid copy names.
  - FileNotFoundError races.
  - Blank PBQs scored as unanswered (`{}`, empty tasks, whitespace).
  - `is_blank_response`.
  - Widget-restore guards.
  - CLI `run_pbq`/`run_mock` blank handling.
  - Validated-only CLI mock.
- **Gaps:** D5 (time-offset bypass) and D7 (OSError in the CLI adaptive session).

## Untested behaviours
- `os.link` OSError branch, the `kept.exists()` branch, and FileNotFoundError after the lock.
- `run_adaptive_session` save/reload error branches.
- Every CLI mode except `--progress`/`--study` against corrupt or malformed history.
- CLI mock blank re-prompt; CLI mock save while PBQ history is corrupt (possible partial save, inferred from code).
- Accept paths of `_pbq_task_value_ok`.
- Non-UTC or future `started_at`.
- Web mock expiry auto-submit, the Flag button, and numeric/rule-table widget restore.
- Readiness with malformed PBQ fractions.
- `read_history` with non-object entries.
- CLI quiz concurrent with a web or adaptive writer.
