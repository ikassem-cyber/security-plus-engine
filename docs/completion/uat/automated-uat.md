# Automated UAT-style checks (B-18) — results, 2026-11-11

**These are automated checks run by Claude Code (AI agent). They are not human acceptance.** They show that the pages
render, that the existing browser journeys pass and that saved answers survive a restart, on synthetic empty learners
only. They do not judge usability, content accuracy, learning effect or exam readiness. Human acceptance is the owner's
`manual-checklist.md`.

Environment: WSL2 Ubuntu; `.venv-web` with Streamlit 1.65.0, Playwright 1.64.1 and headless Chromium 156.0.8078.4. The
app was started through `tools/run_web.sh` (binds 127.0.0.1) with a fresh temporary `SPE_DATA_DIR` each time. No
`src/` file and no existing test was changed.

## 1. Existing real-browser suite: `bash tools/run_e2e.sh`

Run with `TMPDIR` pointed at the session scratchpad, so that the suite's temporary data dirs and working dir were
created there. Exact result lines:

```
app: http://127.0.0.1:50615/  SPE_DATA_DIR=<scratchpad>/uat/tmp/spe-e2e-main-az0pDv
Ran 27 tests in 203.573s
OK
data/user unchanged: 2 file(s), sha256 identical before and after
```

- Exit code: 0. All 27 tests ran and passed, with none skipped.
- The tests cover the learner journey (tests 01–19), the mock countdown and expiry, the 6 mode tests, the planner,
  seeded and edge cases (malformed history, malformed mock progress, numeric input) and the tracker plus benchmark.
- An earlier run the same day, without `TMPDIR` (temporary dirs under the system `/tmp`, removed by the script), gave
  the same lines: `Ran 27 tests in 207.614s`, `OK`, and data/user unchanged.
- Side effect, by design of the script: it rewrites its screenshots and logs in `docs/completion/browser/`, which is
  untracked in git.

## 2. Laptop and mobile page render: `tools/uat_viewports.py` (new)

```
.venv-web/bin/python -I tools/uat_viewports.py --out <scratchpad>/uat/run3
```

- **Pages:** all 18 entries of `PAGES` (read from `web_app.py`) at **1366×768** (laptop) and **390×844** (mobile),
  on an empty temporary learner.
- **Navigation:** pages are opened through the sidebar. At mobile width the script opens the collapsed sidebar, picks
  the page and closes the sidebar again, as a user would.
- **Recorded per page:**
  - page-level horizontal overflow (document width greater than the viewport);
  - unclipped elements past the right edge;
  - boxes that scroll sideways inside themselves;
  - Streamlit exceptions and red error alerts;
  - console errors, page errors, failed or HTTP ≥ 400 requests;
  - whether the page heading is visible, and the amount of main text.
- **Screenshots:** saved under the scratchpad (`run3/screenshots/`, 38 PNGs), not in the repository. Streamlit scrolls
  inside its main container, so the script temporarily grows the viewport to the content height for each screenshot.
  The measurements are taken first, at the real viewport size.

### Results

| Check (36 page renders) | Laptop 1366×768 | Mobile 390×844 |
|---|---|---|
| Heading visible, page rendered | 18/18 | 18/18 |
| Page-level horizontal overflow (document 1366 / 390 px wide) | 0 | 0 |
| Unclipped elements past the right edge | 0 | 0 |
| Streamlit exceptions / red error alerts | 0 / 0 | 0 / 0 |
| Console errors, page errors, failed requests | 0 | 0 |
| Boxes that scroll sideways inside themselves | 1 page (Study Planner) | 8 pages (below) |

Boxes that scroll sideways inside themselves. The rest of the page does not scroll, so these are not page overflow,
but a reader must swipe inside the box to see the hidden columns:

| Viewport | Page | Box (content width / visible width, px) |
|---|---|---|
| laptop | Study Planner | weekly calendar table 1052 / 870 |
| mobile | Dashboard | "Exam domains" and "All 28 objectives" tables 1291 / 356 and 1176 / 356. On the screenshot the "Exam weight" column header is cut to "Exam v" and the objective titles are truncated |
| mobile | Objective Mastery | 2 tables, 659 and 553 / 356 |
| mobile | Study, Sequential Learning | 2 code blocks each, 600 and 544 / 358 |
| mobile | Progress Analytics | 1 table, 644 / 356 |
| mobile | Readiness Tracker | 3 tables, 863, 551 and 426 / 356 |
| mobile | Study Planner | 4 tables, 524, 580, 754 and 1052 / 356 or 322 |

Pages with no finding at either width: Today, Objective Test, Domain Test, Mixed Practice, Custom Quiz, Adaptive
Session, Adaptive Quiz, Spaced Review, PBQ Practice, Mock Exam and Readiness.

These checks only cover the first view of each page on an empty learner. Pages after answering, the PBQ widgets,
mock-exam items and result tables were not measured at mobile width.

## 3. Persistence round trip (same script)

On a fresh temporary data dir, at laptop width:

1. Adaptive Session, objective 1.1: answer Q0034 (option 1, confidence "Sure") and submit.
   `study_history.json` has 1 row (Q0034); the Dashboard shows "Answers saved" 1.
2. **Stop the server process**, with history sha256 `1498dad8…6c52`.
3. Start a **new server process** on the same data dir and open it in a new browser context. The Dashboard shows
   "Answers saved" 1, the history sha256 is identical (`1498dad8…6c52`) and the sidebar shows the same history-file
   path. No browser errors.

Result line: `persistence round trip: PASS`. Restart-resume of the mock exam, mode sessions and Sequential Learning is
covered by the e2e suite (`test_13a_start_countdown_refresh_restart`,
`test_02_objective_test_feedback_results_and_refresh_resume`, `test_05_sequential_lesson_wrong_answer_and_refresh`).

Final script lines: `data/user unchanged: True (2 file(s))` and exit code 0.

## 4. Candidate defects found (not fixed; `src/` is out of scope for this task)

| ID (proposed) | Severity (proposed) | Evidence | Note |
|---|---|---|---|
| UAT-01 | low (usability) | At 390 px, wide `st.table` / `st.dataframe` content on Dashboard, Objective Mastery, Progress Analytics, Readiness Tracker and Study Planner is cut at the right edge and must be swiped inside the box (table above; screenshot `mobile-01-dashboard.png`) | No page overflow and no content loss, but the hidden columns are not obvious on a phone. An owner judgement, checklist H2 |
| UAT-02 | low (consistency) | Study Planner, empty learner, 60 min/day, exam 2027-01-11 (laptop screenshot `laptop-18-study-planner.png`). The calendar header lists "Mock dates: 2026-12-14, 2026-12-21, 2026-12-28, 2027-01-04, 2027-01-08", while the warning says "Only 0 full mock(s) fit before the exam at 60 min/day" and every week's `mock_dates` cell is empty. Reproduced read-only with `planner.plan_for_web`: `pacing.mock_dates` has 5 dates, no calendar day has `mock_exam` true, `weekly_summary` gives "-" for all 9 weeks | `docs/planner.md` says "a mock day with less than 105 minutes gets a warning instead", which may explain the empty calendar. But the header still lists 5 mock dates that the calendar and the warning do not show. The owner or the planner maintainer should decide which is intended |
| UAT-03 | cosmetic | Same screenshot: the weekly table's "-" placeholder (`planner.weekly_summary`, `"-"` when a week has no mock) is rendered by `st.table` as a Markdown bullet "•" | A display artefact of Markdown rendering in table cells |

None of these blocks the automated checks. They are recorded here for the owner and the defect register. They have
not been added to `blocking-defects.md`.

## 5. Safety record

- `data/user/` digests (taken without reading or printing the contents):
  - before work: `progress.json` 5bc5c31d…7ec, `study_history.json` aa06d385…750a;
  - after all runs: identical (see the final hash check in the hand-off).
- `tools/run_e2e.sh` and `tools/uat_viewports.py` each compared the data/user digests before and after their runs and
  reported them unchanged.
- Every app server started for these checks was stopped: by the e2e script's trap, and by `Server.stop()` (process
  group SIGTERM) in `uat_viewports.py`.
- Temporary data dirs:
  - `uat_viewports.py` data dirs stay under `<scratchpad>/uat/run*/` as evidence (synthetic learners only);
  - `<scratchpad>` = `/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad`.
