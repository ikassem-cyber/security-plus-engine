# Test evidence — LATEST: acceptance & pilot-preparation phase (2026-11-08, final state)

All runs from empty temporary working directories; learner-file hashes compared before/after by the coordinator.

| Suite | Command | When (UTC) | Result |
|---|---|---|---|
| Core | `python3 -m unittest discover -s <repo>/tests -t <repo>` | 21:08–21:15 (final; also 20:23–20:31) | **Ran 943, OK** (skipped 44: 41 Streamlit-only → web suite, 2 "Part A only", 1 needs official PDF) |
| Web (Streamlit AppTest) | `.venv-web/bin/python -m unittest discover -s <repo>/tests -t <repo> -p 'test_web*.py'` | 21:04–21:05 (also 20:31–20:32) | **Ran 61, OK** |
| Real browser (Playwright + Chromium) | `bash tools/run_e2e.sh` | 21:05–21:07 (also 20:32–20:34) | **Ran 19, OK**; no console errors/failed requests; `data/user` hashes identical |
| Learner data | `sha256sum data/user/*` before vs after the whole sequence | — | identical (`5bc5c31d…`, `aa06d385…`) |

Environment: Python 3.10.12 (WSL2 Ubuntu 22.04); Playwright 1.64.1; Chromium headless shell 156.0.8078.4;
`libnss3 2:3.98-0ubuntu0.22.04.5`, `libnspr4 2:4.35-0ubuntu0.22.04.1`, `libasound2 1.2.6.1-1ubuntu1.2` extracted
without root into `~/.cache/spe-browser-libs` (`apt-get download` + `dpkg-deb -x`; `sudo` needs a password and was not
used). Install commands: `.venv-web/bin/pip install playwright` → playwright-1.64.1, greenlet-3.5.6, pyee-13.0.1;
`.venv-web/bin/python -m playwright install chromium`.

After the FR-01 fix, the policy doc freshness test failed once because a note was hand-added to a generated doc; the note was moved into `tools/adaptive_policy_doc.py` and the doc regenerated (no assertion changed).

Mid-phase failures and their resolution (none resolved by weakening an assertion; see `defect-register.md`):
retiring Q0002 broke lesson 1.2 and fixtures → retirement rolled back (`final-run/revisions-rollback.json`);
tests pinned to legacy items being unreviewed (Q0001, Q0003) → rewritten to build their own fixtures / assert the
logged reviewed revision; Q3860 "Correct idea…" wording → reviewed revision; web queue test used a pool with retired
items → pool now matches the servable pool and asserts no retired item is queued.
Tests changed for intended policy changes (mastery v2→v4, rule-table cap) are listed in the workers' reports and were
independently checked (`final-run/review-acceptance-changes.md`, `final-run/review-ac-ui-fixes.md`).

---

# Previous: final completion run (2026-11-08)

Every command below was actually run in this session. All suites ran from an **empty temporary working directory**
(data paths are relative), and that directory was still empty afterwards. Learner-file hashes were checked before
and after (see `release-readiness.md` §Learner data).

## Commands
```bash
R=~/projects/security-plus-engine; T=$(mktemp -d); cd "$T"
python3 -m unittest discover -s "$R/tests" -t "$R"                                   # core suite
"$R/.venv-web/bin/python" -m unittest discover -s "$R/tests" -t "$R" -p 'test_web*.py' # web suites (Streamlit AppTest)
C=$(mktemp -d); SPE_DATA_DIR="$C" PYTHONPATH="$R/src" python3 -m unittest discover -s "$R/tests"  # canary, no -t
```

## Results
| Run | When | Result | Notes |
|---|---|---|---|
| Core baseline | session start | Ran 786, **OK** (skipped 32) | before any change this run |
| Web baseline | session start | Ran 44, **OK** | `test_web*.py` (prior report counted only `test_web_app`: 29) |
| Core, mid-run | after defect fixes + content installs | Ran 855, FAILED (10) → 857, FAILED (6) → FAILED (2) | stale reports, tests pinned to pre-relabel labels, 30-min alternation window; each cause fixed as recorded in `defect-register.md` (no assertion weakened; see below) |
| **Core, final** | end of run | **Ran 857, OK (skipped 35)** | 203 s; temp cwd empty |
| **Web, final** | end of run | **Ran 50, OK** | 58 s |
| Full suite under `.venv-web` (independent verifier) | end of run | Ran 857, OK (skipped 3) | Streamlit-only tests run there |
| Canary (`SPE_DATA_DIR` set, no `-t`) | end of run | canary directory **empty** after 857 tests | proves FV-03 fix; 6 errors are `from tests.…` imports that need `-t` (pre-existing invocation limit, no data effect) |
| `tools/run_web.sh` smoke test | end of run | listening on `127.0.0.1:8765` only; `/_stcore/health` = ok; page HTTP 200 | HTTP only — **no browser rendering** |

Skips in the final core run (35): 32 "Streamlit is not installed in this environment; run with .venv-web/bin/python"
(they run under the web venv), 2 "Part A only", 1 "set SY0701_PDF to the official v5.0 PDF to re-extract".
One known load-dependent timing test (`test_large_history_is_fast`, 5 s threshold) was flaky in the completion run;
it passed in every run here; threshold unchanged.

## Tests added this run
- `tests/test_final_learner_scenarios.py` (33): improving, long-absence (120 days), underconfident, repeated-failure,
  plateau, repeated-PBQ-failure, lucky-guess, same-question-repetition learners; bidirectional difficulty decisions with
  the driving input named; restart persistence; malformed records; knowledge-check separation; mastery v2 never
  called; determinism.
- `tests/test_final_defect_fixes.py`, `tests/test_web_final_fixes.py` (CS-01..09, LT-01/02, WA-01..03).
- `tests/test_new_pbqs.py` `FinalRunDefectTests`, `AtomicReplaceTests` (F-D01..04); `tests/test_b2_adaptive.py`
  `StalledAdvanceRecencyTests`, `ReviewAlternationAfterAbsenceTests` (F-D05, F-D06);
  `tests/test_mock_and_readiness.py` `MockExamReviewedOnlyTests` (F-D07); `tests/test_relabel_difficulty.py`.
- Independent verifier: each new test fails when its fix is reverted in a temp copy (one redundant `strict=True`
  flag excepted) — `final-run/review-fix-verification.md`.

## Existing tests changed (and why none was weakened)
| Test | Change | Why it is not weaker |
|---|---|---|
| `test_new_pbqs.test_every_existing_pbq_would_pass_the_gate` | PBQ-0042 special case removed | now asserts NO gate problems for every PBQ (stricter) |
| `test_assessment_demand.test_labels_overstate_demand` | asserted the defect (> 200 recall items labelled medium) existed | now asserts every remaining mismatch is a reviewer's explicit keep/relabel or a final-run reviewed item (defect fixed, guard added) |
| `test_hard_bank.test_bank_matches_reviewed_batches` | allows divergence only for logged reviewed relabels and applied reviewed revisions, which must match the logged value exactly; `correct_answer` never | every other field still must equal the source batch |
| `test_b2_adaptive.test_relearn_explanation_names_the_level_before_the_answer` | fixture concept chosen from data when 1.2-C04 lost medium items to relabels | behaviour assertions unchanged |
| `test_final_learner_scenarios` (new this run) improving/long-absence assertions | aligned to the documented policy (single-item foundational/advanced evidence; already-at-risk levels) | documented-policy expectations; the weak-evidence policy itself is raised as owner decision O-1 |
| `test_web_phase1` (2 PBQ tests) | tick the new WA-01 confirmation | required by the fix |
| `test_new_items` fixture target `x.json` → `domain_5_scenario_x.json` | CS-05 filename rule | required by the fix |
| all 67 `tests/test_*.py` | one-line `SPE_DATA_DIR` guard at the top | isolation only (FV-03) |
