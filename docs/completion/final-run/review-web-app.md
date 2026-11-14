# Independent review: Streamlit web app (2026-11-08)

Reviewer: independent AI agent (Claude Code subagent), read-only. I did not write this code. The only file I changed is this
review. Nothing was committed or deployed, and no learner data (`data/user/`) was read or written.

**No real browser was used.** `which chromium chromium-browser google-chrome firefox` found nothing, and `import playwright`
fails in `.venv-web`. Everything below comes from `streamlit.testing.v1.AppTest` (Streamlit 1.65.0), from calling
`web_service` directly, and from reading the code. AppTest runs the script and inspects the element tree. It does **not**
render HTML or CSS, run the frontend JavaScript, or show what a screen reader would announce.

## Method

- Scope: `docs/web-interface.md`, `src/security_plus_engine/web_app.py` (859 lines), `web_service.py` (419 lines),
  `tests/test_web_app.py`, `tests/test_web_phase1.py` and `tests/test_web_service.py`.
- Every probe ran from a fresh temp working directory, with `SPE_DATA_DIR` set to a fresh temp directory and
  `PYTHONPATH=<repo>/src`. The interpreter was `.venv-web/bin/python`. The probe script is outside the repo, in the
  session scratchpad (`probe.py`).
- Baseline: the existing web tests pass (`tests.test_web_app`, `tests.test_web_phase1` and `tests.test_web_service`:
  44 tests, OK, 53.7 s). The temp data directory was still empty afterwards.
- Full bank: 3,282 MCQs, all with 4 options, and 59 PBQs. The PBQ tasks are 81 match, 52 multi_select, 16 order,
  10 numeric and 4 rule_table.
- I started the server once, from a temp cwd, with `--server.address 127.0.0.1 --server.port 8765 --server.headless true`:
  - `/_stcore/health` returned `ok`.
  - `ss -ltn` showed it listening only on `127.0.0.1:8765`.
  - I stopped it with `kill <pid>` and confirmed no streamlit process was left.

## Findings

No critical or high findings. Severity scale: Critical > High > Medium > Low.

| ID | Severity | Location | Summary |
|---|---|---|---|
| WA-01 | Medium | web_app.py:568-583, 572 | PBQ Practice grades and saves partially blank PBQs with no warning. |
| WA-02 | Medium | web_app.py:534-544 | Rule-table text is parsed loosely. Typos and format errors are scored 0 and saved, and extra tokens are silently dropped. |
| WA-03 | Medium | web_app.py:682, 697-699 | The mock-exam timer is static. Answers given after the deadline are silently discarded, with no "time expired" message. |
| WA-04 | Low | mock_exam.py:90; web_app.py:643 | 10- and 30-item mocks get the full 90-minute duration. |
| WA-05 | Low | docs/web-interface.md:22-30, 38, 74-76 | The web interface doc is stale and contradicts the app's own sidebar. |
| WA-06 | Low | .streamlit/config.toml; docs/web-interface.md:15-17 | The localhost bind and the telemetry opt-out only apply when the server is launched from the repo root. |
| WA-07 | Low (a11y) | web_app.py:523-527, 532, 543 | PBQ inputs have generic, duplicated labels, and numeric labels end in an empty "()". |
| WA-08 | Low | web_app.py:575-583 | With a corrupt study history, a PBQ attempt is saved but its result is never shown. |
| WA-09 | Low | web_app.py:706 | The mock-exam MCQ radio is hard-coded to 4 options. |
| WA-10 | Low | web_app.py:627-631 | Mock review lists only missed MCQs. PBQs are not reviewed, and nothing marks unanswered items as unanswered. |
| WA-11 | Low (perf) | web_app.py:815-838 (no `st.cache_data` anywhere) | Objective Mastery recomputes everything on every rerun (about 2 s). |
| WA-12 | Info | web_app.py:81-82, 425 | The caption and the "Why this question" text name the concept ID before the answer. |

### WA-01: partially blank PBQs are graded and saved (Medium)

- **Where:** `web_app.py:572`. `_blank(responses)` blocks only a response where every task is blank. If one task is
  answered and the others are empty, the whole attempt is graded, with the empty tasks marked `incomplete`. It is then
  saved through `record_pbq_attempt` and fed to `adaptive_session.after_pbq`. The mock exam asks the learner to confirm
  before submitting with unanswered items. PBQ Practice does not.
- **Reproduction:** PBQ-0002 (match + multi_select + order), filled with deliberately wrong or partial input, then
  confidence "guess" and Submit. Result: `T3: ('incomplete', 0.0)`. No warning was shown and the attempt was saved.
- **Why it matters:** an accidental early click becomes PBQ evidence. Readiness uses the first-attempt mean
  (`readiness.py`, "first-attempt mean").
- **Fix:** before grading, list the tasks that are blank or incomplete. Require a confirmation checkbox, as the mock
  exam does (web_app.py:754). Alternatively, block submission until every task has at least one entry.

### WA-02: loose rule-table parsing; malformed lines are scored and saved (Medium)

- **Where:** `web_app.py:544`. `dict(zip(fields, line.split()))` has two problems:
  - Extra tokens are dropped silently.
  - A comma-separated line, or a line in the wrong order, becomes one invalid rule.
  The engine reports the problems (for example "rule 2: action must be one of ['allow', 'deny']") only *after* the
  attempt is graded and saved.
- **Reproduction:** PBQ-0001 T2, with:
  - line 1 = a reference rule plus `EXTRA TOKENS`, accepted with no problem reported;
  - line 2 = the same rule comma-separated, rejected on all four fields.
  The task was saved as `incorrect`, 0 points. Typing `garbage line here` alone was also saved as `incorrect`, 0 points.
- **Fix:**
  - Validate every line before grading, in the widget layer: field count and allowed values. Show the problems and save
    nothing, as is already done for a missing confidence.
  - Alternatively, replace the text area with one selectbox row per rule (`st.data_editor` with selectbox column config).

### WA-03: static mock timer; post-deadline answers silently discarded (Medium)

- **Where:**
  - `web_app.py:697-699`. "time left" is computed once per rerun. Nothing reruns the page while the learner is
    reading, so the timer does not count down.
  - `web_app.py:682`. `session.expired()` is checked before the Save, Next or Submit handlers run. A click after the
    deadline therefore auto-submits *without* the answer just chosen.
- **Reproduction:**
  1. Start a 10-item mock.
  2. Rewrite `started_at` in the temp in-progress file so that 2 s remain. The caption showed `time left 0:00:01`.
  3. Wait 3 s, choose the correct answer and confidence, and click **Save answer**.
  4. Result: the exam was submitted, `overall points 0.0`, and no warning or "time expired" message was shown.
- **Also verified:** opening the page after expiry auto-submits (`minutes_used 90.0 of 90`), and the progress file is
  removed. That behaviour is correct.
- **Fix:**
  - Add a client-side countdown. One option is a `st.fragment(run_every="30s")` that reruns only the timer.
  - Show a warning in the last 5 minutes.
  - On a submit caused by expiry, show "Time expired at HH:MM; answers entered after the deadline were not counted".
    `score_session` already has `minutes_used`, and a flag can be passed through.

### WA-04: short mocks get the full 90 minutes (Low)

- **Where:** `mock_exam.py:90`. `duration_minutes` comes from the published facts no matter what `total_items` is.
- **Reproduction:** start a 10-item mock. The caption read `Item 1 of 10 · time left 1:29:59`.
- **Why it matters:** the page header says "Timed, domain-weighted practice exam", but 10 items in 90 minutes gives no
  practice under time pressure.
- **Fix:** scale the duration with the item count (`ceil(90 * total_items / 90)` minutes), or label short mocks
  "untimed practice".

### WA-05: stale web documentation (Low)

- **Where:** `docs/web-interface.md`.
  - The Pages table lists 5 pages. The app has 11: Today, Objective Mastery, Adaptive Session, PBQ Practice, Mock Exam
    and Readiness are missing.
  - It says lessons exist for "1.1 and 1.2".
  - The "Known gaps" section says practice exams, PBQs and readiness are not implemented.
  - The "Limit" section says the CLI quiz does not take the lock. The app's own sidebar (`web_app.py:851-852`) says the
    opposite, and `main.py:215-218` now uses `history.append_record` (a locked append).
  - Test counts are out of date (9 AppTest tests; 15 service tests).
- **Reproduction:** read the doc against the `PAGES` tuple (`web_app.py:35-36`) and against `main.py`.
- **Fix:** regenerate the Pages table from `PAGES`, delete the stale known gaps and the CLI-lock limit, and update the
  test counts.

### WA-06: safe server defaults depend on the working directory (Low)

- **Where:** `.streamlit/config.toml` sets `address = "localhost"` and `gatherUsageStats = false`. Streamlit reads that
  file only from `<cwd>/.streamlit/` (or `~/.streamlit/`).
- **Behaviour if launched from any other directory** (for example with `SPE_DATA_DIR`): Streamlit's own defaults apply.
  In `streamlit/config.py:1016-1027`, `server.address` is unset, meaning all interfaces. In `config.py:1333-1337`,
  `browser.gatherUsageStats` defaults to `True`.
- **Reasoned only.** I did not start an unbound server, because the brief forbids it.
- **Fix:**
  - Put the flags in the documented launch command:
    `streamlit run ... --server.address 127.0.0.1 --browser.gatherUsageStats false`.
  - Ship a small launcher script that always passes them.
  - Optionally, in `run()`, warn when `st.get_option("server.address")` is not loopback.

### WA-07: PBQ input labels (Low, accessibility)

- **Where:**
  - `web_app.py:523-527`. Every multi_select or order input is labelled only "Select every applicable option" or
    "Select in the correct order". The task prompt is a separate markdown block and is not tied to the input. Five PBQs
    (PBQ-0009, -0018, -0030, -0039, -0041) have two inputs on the same page with identical labels.
  - `web_app.py:532`. Numeric labels render as `R1 SLE ($) ()`, because the fields have no unit.
  - `web_app.py:543`. The rule-table text area is always "Rules (top to bottom)".
- **Reproduction:** the AppTest element labels for PBQ-0028, PBQ-0042 and PBQ-0001.
- **Fix:**
  - Use the label `f"{tid}: {help_text}"`, or the prompt itself, with `label_visibility="visible"`.
  - Omit the parentheses when there is no unit.
- **Positives checked in the code:**
  - Every answer and confidence radio has a visible label.
  - Correct and incorrect are conveyed by text ("Correct!" or "Not quite. The best answer is N") as well as by the
    ✅/❌ emoji. Emoji have accessible names, so the meaning is not carried by colour alone.
  - Diagrams render `text_alternative` (web_app.py:198).
  - The accuracy bar chart has an equivalent table.
  - The progress bar carries text.

### WA-08: corrupt study history hides a saved PBQ result (Low)

- **Where:** `web_app.py:577-581`. `record_pbq_attempt` writes the PBQ attempt first. Then `after_pbq(..., load_history(), ...)`
  hits the corrupt `study_history.json` and `st.stop()`s before `state["result"]` is set.
- **Reproduction:** write `{corrupt` to the temp `study_history.json`, then submit PBQ-0042 correctly. The error message was
  shown, `result shown: False`, and the PBQ history had 1 record. Resubmitting is idempotent, so nothing is duplicated, but the
  learner never sees the grading.
- **Fix:** read both histories *before* `record_pbq_attempt`, or set `state["result"]` before calling the advisory `after_pbq`.

### WA-09: mock MCQ options hard-coded to 4 (Low)

- **Where:** `web_app.py:706`, `list(range(1, 5))`. Every MCQ in today's bank has exactly 4 options, so nothing breaks now.
  A 5-option item would lose an option, and a 3-option item would raise `IndexError`.
  `web_service._mock_progress_problem` (`web_service.py:350`) also hard-codes `1 <= v <= 4`.
- **Fix:** use `range(1, len(q.options) + 1)` and validate against the option count of each item.

### WA-10: incomplete mock review (Low)

- **Where:** `web_app.py:627-631`. The "Review missed items" list shows MCQs only. A missed or partly scored PBQ is
  never reviewed, and unanswered MCQs are listed exactly like wrong ones. Option explanations are not shown.
- **Fix:** add PBQ rows (task status and debrief from `row["result"]`), mark "unanswered" separately, and reuse
  `show_feedback(ws.feedback(q, chosen))`.

### WA-11: no caching; Objective Mastery is the heaviest page (Low, performance)

- **Reproduction:** synthetic history of 5,000 attempts (1.46 MB) over real question IDs. Timings:

  | Page or action | Time |
  |---|---|
  | Objective Mastery, render | 2.13 s |
  | Objective Mastery, plain rerun (any widget click) | 1.82 s |
  | Readiness | 0.68 s |
  | Progress Analytics | 0.65 s |
  | Today | 0.54 s |
  | Dashboard, cold | 0.79 s |
  | Dashboard, warm | 0.34 s |
  | Every other page | ≤ 0.3 s |
  | Quiz start | 0.29 s |
  | Quiz submit | 0.39 s |
  | Adaptive submit | 0.81 s |
  | 90-item mock assembly | 0.14 s |
  | Mock Next | 0.11 s |

  With an empty history, every page renders in under 0.9 s. Study for 4.5 (32 knowledge-check forms) renders in 0.25 s.
- **Assessment:** acceptable for one local learner.
- **Fix (optional):** wrap `coverage_matrix.build()` and the bank loads in `st.cache_data`, keyed by file mtime.

### WA-12: concept ID visible before the answer (Info)

- `question_header` (`web_app.py:81-82`) shows `concept 4.1-C02`. The Adaptive Session "Why this question" caption
  (line 425) names the concept too.
- This is not a disclosure of the answer. It could act as a topic hint for a learner who has memorised the IDs.
- No option text, key or explanation was found in the rendered output before submission (see below).
- **Fix (optional):** show the concept ID only after the reveal.

## What was verified by running (AppTest or the real server on 127.0.0.1, with synthetic temp data)

- **Startup and rendering:**
  - The app imports and starts (AppTest, and `streamlit run` health `ok` on 127.0.0.1 only).
  - All 11 pages render with no exception and write no files.
- **Quiz and Adaptive Session:**
  - Answer-only and confidence-only submissions show a warning and reveal and save nothing.
  - A full submit saves exactly one record, with the chosen confidence.
  - Two reruns save nothing extra.
  - Next advances to the following question.
- **Accidental disclosure:**
  - Before submission, none of the question explanation, option explanations, selection explanation or
    "Every option" / "best answer is" text appears in the rendered output (Adaptive Quiz, Adaptive Session).
  - The Adaptive Session `session_state` holds no key, correct-option text or explanation. Quiz session state holds
    question IDs only, and Streamlit session state stays on the server.
  - None of the Study knowledge-check explanations for 1.1, 4.5 or 5.4 (11, 32 and 21 checks) were rendered before
    answering.
  - The mock in-progress file holds only `id`, `kind` and `unseen` per item, with no explanations.
  - PBQ explanations and debriefs are not rendered before submission for PBQ-0042, -0001, -0002 or -0006.
- **PBQs:**
  - PBQ-0042: a blank submit and a no-confidence submit each show a warning and save nothing. A correct submission
    scores 15/15 and saves 1 record, a rerun adds no duplicate, and "Try again" creates a new attempt ID.
  - All five task kinds were graded with both invalid and correct input. Correct input scores full marks, and invalid
    input produces no exception (WA-01, WA-02).
  - Numeric input tolerates `120,000`, `$120,000`, `1.2e5` and spaces. It rejects `abc`, `nan`, `inf` and blank.
- **Mock exam:**
  - 10-item flow: start, then the unanswered-confirmation gate (submit is blocked until ticked), then submit. Result
    shown, progress file removed, history written, and "Past mock results" shown after closing.
  - Timeout: on page load, and on a click after the deadline (WA-03).
- **Resume and isolation:**
  - A fresh AppTest session (a restart) resumes the in-progress mock at the saved item.
  - Quiz and Adaptive sessions do not resume (they start fresh). Saved answers are kept.
  - Two AppTest sessions do not share quiz or PBQ state: different attempt IDs and different PBQ selections. The
    in-progress mock is deliberately shared, as one file for one learner.
- **Malformed files:** invalid JSON, a non-list, a list of non-objects, empty, and odd field types, for each of the
  4 data files, on 10 pages.
  - No exceptions.
  - Each history file was left byte-for-byte unchanged, with a clear `st.error` on the pages that read it.
  - Malformed or future-dated in-progress mocks were moved aside to `*.corrupt-*`, with a warning.
- **Timings:** see WA-11.

## Reasoned only (code reading, not executed)

- The WA-06 default bind and telemetry behaviour (from the Streamlit config source).
- WA-09 failing on items with other than 4 options.
- The lack of a running countdown in a real browser (WA-03). AppTest cannot show the passage of real time.
- The `_install_dollar_escape` monkeypatch is process-wide but stateless, so it is safe across sessions.
- The Adaptive Session "Learn first" panel shows the concept definition before teach-kind questions. This is a deliberate
  teaching step, but it could make the following question easier.

## Visually unverified

- The real-browser layout, styling, wide-layout behaviour, mobile width, colours and contrast.
- Keyboard focus order, and what screen readers actually announce for the radios, emoji and tables.
- How `$` amounts render inside `st.table` exhibit cells and in numeric labels. PBQ-0028, -0029, -0031, -0048, -0049
  and -0060 have `$` in table cells or labels. These calls are not wrapped by the dollar escape. A single `$` should not
  trigger LaTeX, but I have not checked this visually.
- The cross-tab "moved in another tab" warning and the whole real-browser refresh behaviour.
