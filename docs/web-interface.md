# Web interface (Streamlit) — updated 2026-11-09 (seven learning/testing modes; earlier: 2026-11-08 final run)

A local browser interface over the existing engine. The CLI still works without it. Nothing is deployed publicly.

## Windows 11 + Ubuntu (WSL2): install once

Open an **Ubuntu** terminal (Start menu → Ubuntu), then:

```bash
cd ~/projects/security-plus-engine
python3 -m venv .venv-web                  # separate environment for the web UI
.venv-web/bin/pip install -e ".[web]"      # installs Streamlit (free, open source; one-time download)
```

## Start

```bash
cd ~/projects/security-plus-engine
tools/run_web.sh                               # your own study history (data/user/)
SPE_DATA_DIR="$(mktemp -d)" tools/run_web.sh   # a throwaway synthetic learner; your real files are not touched
```

Then open **http://localhost:8501** in a Windows browser (Edge/Chrome/Firefox). WSL2 forwards `localhost` from Windows
to Ubuntu automatically. Stop the server with **Ctrl+C** in the Ubuntu terminal.

- `tools/run_web.sh` always runs from the repository root and passes `--server.address 127.0.0.1` and
  `--browser.gatherUsageStats false` explicitly, so the app is never reachable from other machines and sends no
  telemetry, whatever directory you start it from (WA-06). Running `streamlit run` by hand from another directory
  skips `.streamlit/config.toml` and would use Streamlit's network-wide defaults — use the script.
- If `localhost:8501` does not open from Windows, run `wsl --update` in Windows PowerShell, or use the address
  printed by Streamlit.
- No API keys, accounts or external services are used.
- The sidebar shows the exact history file in use. Writes are locked, idempotent appends shared with the CLI.

## Study Release (2026-11-11; default ON; FIXED-LOCALLY, pending independent verification)

`SPE_STUDY_RELEASE` (default ON; `0`/`false`/`off`/`no` turns it off). Details and the spacing-hold explanation are in
`docs/completion/study-release.md`.

- `tools/run_web.sh` starts the Study Release; `SPE_STUDY_RELEASE=0 tools/run_web.sh` gives the previous UI unchanged.
- Sidebar: the reliable study pages first (Study, Sequential Learning, Objective Test, Domain Test, Mixed Practice,
  Custom Quiz, PBQ Practice, Mock Exam), then the experimental pages, each marked "(experimental)". Page names are
  unchanged and every page stays reachable.
- **EXPERIMENTAL — UNVERIFIED** banner (top of an experimental page) or label (next to a figure inside a page): its
  mastery, adaptive-selection, review-schedule, readiness or planner figure is not independently verified; do not
  use it to decide what or when to study. Grading, explanations and saved answers are unaffected. Embedded labels:
  the Mock Exam readiness qualification (its raw % and review are reliable), the PBQ "Next step" suggestion, and the
  concept-evidence caption after an Adaptive Quiz / Spaced Review answer.
- Labelling and navigation only: no selection rule (including the spacing holds), score, mastery credit or review
  schedule changes.

## Pages (16) and the seven learning/testing modes (2026-11-09)

Seven modes (spec `docs/completion/modes/spec.md`, implementation `docs/completion/modes/implementation.md`):
Sequential Learning, Objective Test, Domain Test, Mixed Practice and Custom Quiz are new pages (logic in
`test_sessions.py`); **Adaptive Mastery** is the existing Adaptive Session page and **Full Mock Exam** is the existing
Mock Exam page (page names kept so existing links and tests stay valid; both now say which mode they are). Every answer
in every mode is saved through the same writers as before (`web_service.record_attempt` / `record_pbq_attempt`), so
mastery, the exposure ledger and content-version rules are unchanged.

| Mode page | What it does |
|---|---|
| Sequential Learning | Objectives 1.1 -> 5.6; lesson first, then foundational -> understanding -> application -> advanced items (reviewed evidence levels, 2 correct non-guess answers per level). A wrong answer shows every option's explanation, then an easier item on the same concept (or another same-level item when nothing easier exists). Spacing holds are respected and explained. Revisit/skip ahead; progress saved in `sequential_progress.json` |
| Objective Test / Domain Test / Mixed Practice / Custom Quiz | Fixed sessions built from reviewed, non-retired items (unseen first); balanced or exam-weighted sampling; optional PBQs and difficulty (Custom Quiz); immediate or end-of-session feedback; an honest shortfall must be accepted before a shorter session starts; results by domain/objective/concept, weak concepts and a full answer review (every option explained). One in-progress session per mode, saved in `test_sessions.json` and resumed after a refresh or restart |


| Page | What it does |
|---|---|
| Dashboard | Concept status overview (weak / learning / supported) from your saved answers |
| Today | What to do now: due reviews first, then the adaptive next step |
| Objective Mastery | Per-objective counts and a per-concept table of mastery dimensions (heuristic; the policy version shown is read from `data/mastery_policy_v1.json`). A dimension or concept the reviewed bank cannot demonstrate (fewer reviewed items than the policy needs, `mastery.reachability()`) is shown as "Cannot be demonstrated yet: not enough reviewed questions (n of m)", a content gap, not a learner weakness (AC-02). Readiness lists the same concepts |
| Study | Guided lessons for every objective with immediate knowledge checks (never scored) |
| Adaptive Session | One question at a time chosen by the adaptive engine; confidence is asked before the answer is revealed |
| Adaptive Quiz | Quiz drawn from the assessment pool |
| Spaced Review | Items whose spaced-review interval is due |
| PBQ Practice | Interactive PBQs (match, multi-select, order, numeric, rule table) with partial credit; multi-select and order lists open with one mouse click once on screen (BR-02 was a browser-automation artefact: a click that must first auto-scroll closes the list; see `docs/completion/browser-test-report.md`); status in the result is text ("[Correct]"/"[Wrong]") plus colour, never a glyph (BR-05); a partly blank PBQ needs an explicit confirmation before grading (WA-01); malformed rule lines are rejected before grading and not saved (WA-02) |
| Mock Exam (Full Mock Exam mode) | Timed 90-item, 90-minute form (MCQs + 3 PBQs, independently reviewed items only); live countdown, last-5-minutes warning and an explicit "Time expired" message (WA-03); a review-and-jump list (answered/flagged/unanswered); resumable after a restart; result tables show rounded points and percentages (BR-01), weak concepts and a full answer review. The page states that CompTIA scoring and PBQ distribution are not reproduced |
| Readiness | EXPERIMENTAL, uncalibrated readiness estimate; read-only |
| Progress Analytics | Objective/domain progress, due items, weak concepts |

## Verification status
- Automated: Streamlit `AppTest` suites (`tests/test_web_app.py`, `test_web_phase1.py`, `test_web_service.py`,
  `test_web_final_fixes.py`, `test_web_br_fixes.py`, `test_web_modes.py`) render every page with synthetic data; run with
  `.venv-web/bin/python -m unittest discover -s tests -p 'test_web*.py'` from a temporary working directory.
- A local `tools/run_web.sh` smoke test (2026-11-08) confirmed the server listens only on 127.0.0.1 and serves the
  health endpoint and page (HTTP 200).
- Real-browser checks: `tools/run_e2e.sh` (Playwright + Chromium, `tests_e2e/`); results and limits in
  `docs/completion/browser-test-report.md`. Regression tests for AC-02, AC-04, BR-01, BR-03, BR-05 and the policy-version wording are in
  `tests/test_web_br_fixes.py`; BR-02 is covered by the e2e PBQ journey (single mouse click). A focus ring is added by CSS for Streamlit's focusable main container (BR-03).
  Screen-reader behaviour and colour contrast are unverified. Known low findings (input labels WA-07, mock review
  scope WA-10, no caching WA-11) are listed in `docs/completion/defect-register.md`.

## Known limitations
- **CS-13: one mock exam open in two browser tabs can lose an answer** (assessed 2026-11-08; not fixed). The
  in-progress mock is one shared file (`mock_exam_in_progress.json`) holding the responses, flags and the *current
  item position*. Every rerun re-reads that file, so a click in one tab normally sees the other tab's saved answers.
  Two cases still lose work: (1) tab A is showing item 5 while tab B moves the shared position to item 7; when tab A
  then clicks Save/Next/Flag, the page re-reads position 7 and tab A's unsaved choice for item 5 is discarded (the
  page warns "This exam was moved to item N in another tab or window"); (2) two clicks in different tabs within the
  same instant: each re-reads the file and then saves its whole state, so the later save wins (the read and the
  write are not one locked step). A safe fix needs per-tab positions and per-item merge timestamps (a file-format
  change), which is larger than a small fix, so the limitation is accepted for a single-user local app. Use one tab
  per mock exam.
