# Real-browser end-to-end test report (2026-11-08)

**REAL BROWSER TESTING: PASS.** All 20 journeys passed in headless Chromium against the running Streamlit app.
First pass: two full runs of `tools/run_e2e.sh`, 18/18 tests OK each time; after the 2026-11-08 fix pass, 19/19 OK
(see "Rerun after the UI fixes"). In every run: no console errors, no failed network requests,
and `data/user/` unchanged. The limits are listed below: headless Chromium only, no screen reader, and keyboard
checks only on the Adaptive Session page.

## What was tested and how

- **Suite:** `tests_e2e/` (standard-library `unittest` + `playwright.sync_api`).
  - `support.py`: server and browser helpers. This is a plain module, not a pytest conftest.
  - `test_journey.py`: one learner journey on an empty data directory.
  - `test_mock_exam.py`: timed mock exam, including a full server restart.
  - `test_seeded_and_edge.py`: seeded spaced review, malformed files and edge inputs.
- **Runner:** `tools/run_e2e.sh`. It:
  1. hashes `data/user/`, recording names and sha256 values only;
  2. picks a free port;
  3. starts the app through `tools/run_web.sh`, which binds `127.0.0.1`, with a fresh `mktemp` `SPE_DATA_DIR`;
  4. waits for `/_stcore/health`;
  5. runs `.venv-web/bin/python -m unittest discover -s tests_e2e -t <repo>` from a temporary working directory;
  6. stops the server and deletes the temporary data;
  7. re-hashes `data/user/` and exits non-zero on any test failure or hash change.
- **Server per test class:** each test class that needs prepared data, or needs to stop and restart the server, starts
  its own server. Each one has its own temporary `SPE_DATA_DIR`, also through `tools/run_web.sh` on `127.0.0.1`.
- **Real interactions only:** every step is a real click, typed text or key press in Chromium.
- **No fixed sleeps:** waits use Playwright auto-waiting and `expect(...)`. "Run finished" is detected from Streamlit's
  `data-test-script-state` attribute. The countdown test waits for the timer text to change, with a 45-second limit.
  The only polling loop is the HTTP health check while the server starts.
- **Deterministic data:**
  - Empty data for the journey.
  - The spaced-review test writes `study_history.json` before the server starts. It contains one reviewed 1.2 item
    missed with "sure" 10 days ago.
  - The mock expiry test rewrites `started_at` in the in-progress file so the deadline is 25 seconds away.
  - Answer keys are read from the question bank inside the test process.
- **Evidence on failure:** a screenshot, a Playwright trace (`.trace.zip`) and a console/network log are saved as
  `docs/completion/browser/FAIL-<Class>.<test>.*`. There are none from the final runs.
- **Captured on every test:** console errors, page errors, failed requests and HTTP ≥ 400 responses. Each test asserts
  that this list is empty. The combined log is `docs/completion/browser/logs/console-and-network.log`, which is empty.

## Setup (exact commands and versions)

Environment used: Windows 11 + WSL2 Ubuntu 22.04 (jammy), Python 3.10. Setup was already in place and user-authorised.

| Component | Version / location |
|---|---|
| Playwright (Python) | 1.64.1 in `.venv-web` (`.venv-web/bin/pip install playwright`) |
| Chromium headless shell | 156.0.8078.4 (`chromium_headless_shell-1248`) in `~/.cache/ms-playwright` (`.venv-web/bin/python -m playwright install chromium`) |
| Streamlit | 1.65.0 in `.venv-web` |
| Missing system libraries | libnss3, libnspr4, libasound2 extracted without root from the official Ubuntu jammy .debs into `~/.cache/spe-browser-libs/root` |

Library extraction without root or sudo, and without a system-wide install:

```bash
mkdir -p ~/.cache/spe-browser-libs/debs && cd ~/.cache/spe-browser-libs/debs
apt-get download libnss3 libnspr4 libasound2
for f in *.deb; do dpkg-deb -x "$f" ~/.cache/spe-browser-libs/root; done
# Chromium only launches with:
export LD_LIBRARY_PATH=$HOME/.cache/spe-browser-libs/root/usr/lib/x86_64-linux-gnu
```

### Running on Windows 11 + WSL2

1. Open an **Ubuntu** terminal and run `cd ~/projects/security-plus-engine`.
2. One-time setup:
   - `.venv-web/bin/pip install -e ".[web]" playwright`
   - `.venv-web/bin/python -m playwright install chromium`
   - extract the three libraries as shown above. Alternatively, `sudo .venv-web/bin/python -m playwright install-deps`
     works if administrator rights are acceptable; it was not used here.
3. Run `tools/run_e2e.sh`. Extra arguments go to `unittest discover`, for example
   `tools/run_e2e.sh -p 'test_mock*'`.
4. Results are written to `docs/completion/browser/logs/unittest.log`. Screenshots go in `docs/completion/browser/`.
   The browser is headless, so no window opens on Windows. Open a `.trace.zip` with
   `.venv-web/bin/python -m playwright show-trace <file>`.
5. If Playwright or Chromium is missing, every test class reports *skipped* with the reason instead of failing. This
   was checked with system `python3` (4 classes skipped) and with the libraries removed from the path ("Chromium
   unavailable").

## Results

Final runs: `tools/run_e2e.sh` on 2026-11-08, run twice. Each run: `Ran 18 tests ... OK`, about 115 s, and
"data/user unchanged: 2 file(s), sha256 identical before and after".

| # | Journey | Test | Result |
|---|---|---|---|
| 1 | First launch with empty data | `test_journey.test_01_first_launch_empty_data`: Dashboard shows "Answers saved" 0, "Reviews due now" 0 and "No answers saved yet."; the sidebar shows the temp history path; Spaced Review says "No reviews are due. Answer some questions first."; Today page renders; browsing creates no history file. The app has no separate onboarding wizard, so first launch means the empty-state pages. | PASS |
| 2 | All 11 pages | `test_02_navigate_all_pages`: sidebar clicks open each page; each shows its h2 heading, with no `stException` box, no error alert, no console error and no failed request. Screenshots `02-page-01…11`. | PASS |
| 3 | Start an Adaptive Session | `test_03`: objective 1.1 chosen in the selectbox, then "Start adaptive session"; the "Why this question" text and the question are shown. | PASS |
| 4 | Select and submit MCQ answers | `test_04`, `test_08`–`test_10`, `SpacedReviewSeeded`: radio clicks, then "Submit answer"; each attempt saved exactly once with the chosen confidence. | PASS |
| 5 | Confidence required before reveal | `test_03`: before submission, the correct-answer explanation, every option explanation, "Every option:" and "Next step:" are **absent from the page HTML**. Submitting with an answer but no confidence shows "Choose an answer and a confidence rating first. Nothing has been revealed or saved."; nothing is revealed and no history file is written. | PASS |
| 6 | Correct-answer explanation | `test_04`: "Correct!", the explanation text, and the "(your answer)" marker on one option. | PASS |
| 7 | Explanation for every incorrect option | `test_04` (after a correct answer) and `test_09` (after a wrong answer: "Not quite. The best answer is N"): every option's explanation text is visible. | PASS |
| 8 | Difficulty goes up after a sure-correct streak | `test_08`: Q0034 (medium, sure, correct) → decision `advance` at hard; Q0036 (medium, sure, correct) → `advance` at hard. | PASS |
| 9 | Difficulty goes down after repeated misses | `test_09`: Q0039 (medium, unsure, wrong) → `teach` at medium; Q3165 (same concept, medium, unsure, wrong) → "repeated_failure: 2 misses in a row at medium" → `change_strategy` at **easy**; the next question served, Q0038, is easy. | PASS |
| 10 | Difficulty stable when appropriate | `test_10`: Q0038 (easy, unsure, correct) → `confirm` at easy (same tier). Full decision log: `browser/logs/adaptive-decisions.json`. | PASS |
| 11 | Complete an interactive PBQ | `test_11`: PBQ-0001. Typed into the multiselect, picked R1 and R3, typed the 7 reference rules, chose a confidence and submitted → "Score 10/10 (100%)" and a Debrief; one PBQ record saved. | PASS |
| 12 | Partial credit and invalid input | `test_12`: **WA-01**: T2 left blank → a confirmation checkbox appears, and submitting without ticking it shows "Task(s) T2 are blank or incomplete…"; nothing saved. **WA-02**: rule lines with 3 values or an unknown destination → per-line errors, then "Some rule lines are invalid… Nothing has been graded or saved."; nothing saved. **Partial**: two valid rules → score strictly between 0 and the maximum; saved. | PASS |
| 13 | Timed mock exam: countdown and expiry | `test_mock_exam.test_13a`: 10-item mock started; "Time left: 1:29:5x" shown and decreasing (the 15-second timer refresh, observed). `test_13b`: deadline seeded 25 s away → "Less than 5 minutes left" warning, then an automatic submission with "Time expired at HH:MM UTC, so the exam was submitted automatically…", the Result heading, one mock-history record, and the in-progress file removed. | PASS |
| 14 | Dashboard and Progress update after answers | `test_14`: "Answers saved" equals the number of saved records (5); "No answers saved yet." is gone; the Progress Analytics calibration line matches the file (Sure 2/2, Unsure 1/3). | PASS |
| 15 | Spaced Review shows due items | `SpacedReviewSeeded.test_15`: seeded old miss → Dashboard "Reviews due now" 1; Spaced Review serves exactly that item ("Question 1 of 1"); answering it saves a second record and keeps the seeded one. | PASS |
| 16 | Browser refresh keeps progress | `test_16`: after a reload, the Dashboard count, PBQ history and Readiness ("PBQs: 1 distinct attempted") persist. `test_13a`: the reloaded mock resumes on the same item with "answered 1". | PASS |
| 17 | Full server restart | `test_13a`: the server process is stopped and a new one started on a new port with the **same** `SPE_DATA_DIR`. The mock resumes at the same item with "answered 1" and the countdown running; "Previous" shows the earlier answer as "Saved ✓". | PASS |
| 18 | Empty, malformed and edge inputs | `MalformedAndEdgeInputs`: history set to invalid JSON, a non-list, a list of non-objects, or an empty file → Dashboard, Today, Objective Mastery, Progress Analytics, Readiness and Adaptive Session start all show the readable "Could not read study history at … Nothing was changed." with no traceback, and the file's sha256 is unchanged. A corrupt in-progress mock is moved aside byte-for-byte to `.corrupt-*` with a readable warning, and "Start mock exam" is still available. Number input set to 0, 100000 or −5 is flagged invalid (`aria-invalid`), not used, and causes no crash. | PASS |
| 19 | Keyboard, labels and headings | `test_19`: Tab reaches "Your answer" radios, the confidence radios, "Submit answer" and "End session". Every focused control (input, button or link) has an outline or box-shadow focus indicator by computed style. Every input, combobox and button in the main area and sidebar has an accessible name (aria-label, label or radiogroup label). An h1 (sidebar title) and an h2 (page heading) are present. Details: `browser/logs/a11y-focus.json`. | PASS |
| 20 | Console errors and failed requests | Checked in every test; `browser/logs/console-and-network.log` is empty after the full run. | PASS |

## Defects and observations

No defect in the web UI or engine blocked a journey. (First pass: no source files were changed. The 2026-11-08 fix pass below changed `web_app.py` and the explanation
strings in `adaptive_session.py`, with regression tests.) The existing web suite was run anyway:
`.venv-web/bin/python -m unittest discover -s tests -t <repo> -p 'test_web*.py'` from a temporary working
directory → `Ran 50 tests … OK`.

| ID | Severity | Finding | Reproduction | Status |
|---|---|---|---|---|
| BR-01 | Low (cosmetic, web UI) | The mock-exam result tables showed unformatted floats such as `0.0000` in the points and percent columns. | Finish any mock (screenshot `13-mock-time-expired.png`). | **FIXED 2026-11-08.** `page_mock` formats points rounded (≤2 decimals) and percentages as `72.5%` (`-` when none), also in the subheader and past-results table. Regression: `tests/test_web_br_fixes.py::test_mock_result_tables_are_rounded_percentages` (AppTest) and `test_mock_exam.test_13b` (no cell with ≥3 decimals; percentage cells present). |
| BR-02 | Low → **test-harness artefact** | In headless Chromium a Playwright `click()` on the PBQ multiselect did not open its option list. | PBQ Practice → `locator.click()` on the combobox while it is below the fold. | **INVESTIGATED 2026-11-08, no app change.** Same result on the combobox input, its wrapper and the "Open" chevron, and in headless shell, new-headless Chromium and a **headed** Chromium window (WSLg). Root cause: the box was off screen; Playwright scrolls it into view during the click, and react-aria closes a just-opened popover on scroll. With the box scrolled into view first, **one** mouse click opens the list every time (3/3), and the same is true for an off-screen `st.selectbox` (Objective Mastery). A person scrolls and then clicks, so this does not affect mouse users. Regression: `test_journey._multiselect` now selects every PBQ option with a single real mouse click (no typing) and asserts the list opened; `support.pick_select` scrolls first. Still worth one manual check in a Windows browser. |
| BR-03 | Info (framework) | Streamlit's scrollable main `<section>` is in the Tab order and had no visible focus ring. | Tab through the Adaptive Session page. | **FIXED 2026-11-08.** A style-only `st.html` block adds a 3 px `:focus-visible` outline to the main container. Regression: `test_19` now includes `SECTION` in the focus-ring check (`logs/a11y-focus.json`: SECTION reached, `no_visible_ring` empty); AppTest `test_focus_ring_css_is_injected`. |
| BR-04 | Info (design) | Browser refresh ends an in-progress **Adaptive Session**, Adaptive Quiz or PBQ attempt, because that state is per-browser-session. Every submitted answer is already on disk and is kept. Mock exams do resume. | Answer in Adaptive Session → reload → the page shows "Start adaptive session" again. | Matches the documented design ("every answer is saved immediately"); no data loss. |

| BR-05 | Low (accessibility, web UI) | Option status glyphs (✅/❌/⚠️, "Saved ✓") rendered as empty boxes in headless Chromium on WSL (no emoji font). | Submit any answer; view a PBQ result. | **FIXED 2026-11-08.** Status words with colour: `[Correct]` (green), `[Wrong]` (red), `[Problem]` (orange), "(your answer)", PBQ "(you selected it)", and "Saved: this answer and confidence are stored". The word carries the meaning, so it is not colour-only. Regression: AppTest `test_feedback_status_is_text_not_glyphs`, `test_pbq_result_status_is_text_not_glyphs`; e2e `test_04` (`[Correct]` once, `[Wrong]` for every other option, no glyphs) and `test_11`. |

Fixed at the same time (acceptance review, `docs/completion/final-run/review-acceptance-changes.md`):
- **AC-02 (UI part):** Objective Mastery has a "cannot be demonstrated yet" column, an explanation that this is a
  question-bank gap and not a weakness, and a per-concept table. Each dimension reads either the learner's level or
  "Cannot be demonstrated yet: not enough reviewed questions (n of m)". Readiness lists the same concepts. Regression:
  AppTest tests in `tests/test_web_br_fixes.py` and e2e `test_17`.
- **AC-04:** verified. `sourcing.choose` builds recency, anchor and similarity from the `questions` it receives, so
  passing `ws.assessment_pool()` dropped retired-item history. PBQ remediation now receives
  `list(ws.questions_by_id().values())`. Regression: AppTest spy asserts that the retired Q2285 and Q2341 reach
  `after_pbq`.
- **Policy wording:** the adaptive explanation and the Objective Mastery captions read the mastery policy version
  from `mastery_policy_v1.json` (now "mastery policy v4") and the review policy version from `learning.POLICY_VERSION`
  ("review policy v1"). Regression: `PolicyVersionWordingTests` (a patched v77 / v5 appears).

All new AppTest regressions were also run against a copy of the package with these fixes reverted: 10 of 11 fail. The
11th is a unit test of the new `dimension_text` helper.

No engine or content defects were found by these journeys. The difficulty decisions matched adaptive policy v1
exactly. `mastery_v2` was not activated or changed.

## Rerun after the UI fixes (2026-11-08)

- Browser: `bash tools/run_e2e.sh`, started 20:11:51 UTC and ended 20:13:56 UTC.
  - `Ran 19 tests in 122.574s` / `OK`; `data/user unchanged: 2 file(s), sha256 identical before and after`.
  - No `FAIL-*` artifacts; `logs/console-and-network.log` is empty (0 bytes).
  - One new journey test was added: `test_17` (Objective Mastery reachability).
  - An earlier run in this session failed only on test-locator issues: an off-screen selectbox, a virtualised
    option list, and markdown turning "->" into "→" in a checkbox label. These were fixed in the tests, not by
    weakening any assertion.
- Web: `.venv-web/bin/python -m unittest discover -s <repo>/tests -t <repo> -p 'test_web*.py'` gave
  `Ran 61 tests` / `OK`.
- Core: `python3 -m unittest discover -s <repo>/tests -t <repo>` from a temporary working directory, 20:14:08 to
  20:22:01 UTC, gave `Ran 943 tests in 471.864s` / `OK (skipped=44)`.

## Screenshots (`docs/completion/browser/`)

- **First launch:** `01-first-launch-dashboard.png`, `01-first-launch-today.png`.
- **All pages:** `02-page-01-dashboard.png` … `02-page-11-progress-analytics.png`, one per page.
- **Adaptive Session:**
  - `03-adaptive-before-submit.png`
  - `05-confidence-required-warning.png`
  - `06-correct-answer-explanations.png`
  - `07-incorrect-answer-explanations.png`
  - `08-difficulty-up.png`, `09-difficulty-down.png`, `10-difficulty-stable.png`
- **PBQ:**
  - `11-pbq-filled.png`, `11-pbq-graded-full.png`
  - `12-wa01-blank-confirmation.png`, `12-wa02-malformed-rules.png`, `12-pbq-partial-credit.png`
- **Mock exam:**
  - `13-mock-countdown-start.png`
  - `13-mock-last-minutes-warning.png`
  - `13-mock-time-expired.png`
  - `16-mock-after-refresh.png`, `17-mock-resumed-after-restart.png`
- **Progress and review:**
  - `14-dashboard-after-answers.png`, `14-progress-after-answers.png`
  - `15-dashboard-review-due.png`, `15-spaced-review-due-item.png`
  - `16-after-refresh.png`
- **Malformed and edge inputs:**
  - `18-malformed-history-{not-JSON,not-a-list,list-of-non-objects,empty-file}.png`
  - `18-malformed-mock-progress.png`
  - `18-edge-number-out-of-range.png`, `18-edge-inputs.png`
- **Keyboard:** `19-keyboard-focus.png`.
- **Objective Mastery reachability:** `17-objective-mastery-unreachable.png`.
- **Logs (`logs/`):**
  - `unittest.log`
  - `console-and-network.log` (empty)
  - `adaptive-decisions.json`
  - `a11y-focus.json`
  - the server log for each server started

## Limitations

- **Headless Chromium only.** Firefox, WebKit/Safari and Edge were not tested, and nothing was run in a headed window.
  Layout was checked only by looking at the screenshots at 1400×1000; no mobile viewport was tested.
- **No screen reader** (NVDA/JAWS/VoiceOver) was used.
  - Accessible names were checked from DOM attributes (aria-label, label, radiogroup label).
  - Focus visibility was checked with a computed-style heuristic (outline or box-shadow), not by a person looking at
    it.
  - Colour contrast was not measured.
- **Keyboard checks covered one page** (Adaptive Session question view). Other pages were reached by mouse.
- **Timer checks used seeded state.** The countdown was observed decreasing for one 15-second refresh. Expiry was
  tested by seeding a near deadline, not by waiting 90 minutes.
- **One browser tab only.** The known two-tab mock limitation CS-13 was not re-tested.
- **Answer-key dependency.** The PBQ full-credit test uses PBQ-0001's reference solution; if that item is replaced,
  update the test.
- **Mock answers were arbitrary.** The mock result's percentage is not checked for correctness, because option 1 was
  picked without regard to the answer key.
- **No human review.** These results are AI-agent-run browser checks, not a human usability review.

## Data safety

- **data/user/ untouched:**
  - Never read or written by the suite. Every server used a fresh `mktemp` `SPE_DATA_DIR`, deleted afterwards.
  - `tools/run_e2e.sh` compared sha256 of all files under `data/user/` (2 files) before and after each run: identical
    both times.
- **No external traffic:** servers bound to `127.0.0.1` only, and no network services or paid services were used.
- **No system changes:** nothing was installed system-wide and sudo was not used.
- **No commits** were made.

## Coordinator re-verification on the FINAL application state (2026-11-08 20:22–20:34 UTC)
Run by the coordinator after the last UI change (web_app.py 15:05 EST) and after the web-UI worker had exited (no test
processes running). Commands: `bash tools/regenerate_reports.sh`, then core, web and `bash tools/run_e2e.sh` in
sequence from empty temporary working directories.
- Browser: **Ran 19 tests in 119.693 s — OK**; `data/user unchanged: 2 file(s), sha256 identical before and after`.
- Web: Ran 61 — OK. Core: Ran 943 — OK (skipped 44: 41 Streamlit-only, run in the web suite; 2 "Part A only";
  1 needs the official PDF).
- Learner-file hashes compared by the coordinator before and after the whole sequence: identical.
Verdict stands: **REAL BROWSER TESTING: PASS** for headless Chromium 156 (Playwright 1.64.1). Not covered: other
browsers, headed/visual review by a person, screen readers, touch devices; BR-02 needs one manual mouse check in a
Windows browser.
