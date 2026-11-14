# Limited browser pilot — rehearsal guide (SYNTHETIC DATA ONLY)

Status: **prepared and tested with synthetic data; NOT launched with real users.** Launching a real-user pilot needs
the owner's approval (see `docs/overnight/report.md`, blocked decisions).

## Rehearse locally
```bash
PYTHONPATH=src python3 tools/pilot_demo.py /tmp/spe-pilot        # new, empty directory; never data/user
SPE_DATA_DIR=/tmp/spe-pilot .venv-web/bin/streamlit run src/security_plus_engine/web_app.py
```
`SPE_DATA_DIR` points every learner file (study, PBQ, mock, mock-in-progress, lesson progress) at that directory.
Without it the app uses `data/user/` exactly as before. The generator refuses `data/user` and non-empty targets.

## What a pilot participant would see
Dashboard; **Today** (planned reviews, remediation with lesson links, new material spread by exam weight, a PBQ, a
lesson); **Objective Mastery** (their evidence vs available content; mastery v2 shown as an inactive PREVIEW);
Study; Adaptive Session; Adaptive Quiz; Spaced Review; PBQ Practice (59 PBQs (count as of 2026-11-08; see docs/completion/metrics.json)); Mock Exam (resumable, timed, past
results); Readiness (EXPERIMENTAL); Progress Analytics.

## Conditions before any real-user pilot (all required)
1. Owner approval (blocked decision B-2).
2. Participants told: content is AI-written and AI-reviewed, not SME-verified; readiness is experimental and not a
   pass prediction; data stays on their own machine.
3. Web interface only (CLI optional); one learner per data directory; local machine only — no public deployment.
4. A backup before use: `python tools/backup_progress.py` (copy-only).
5. Feedback channel for wrong answers/explanations; report issues against question IDs.

## Verified (automated)
- `tests/test_pilot_demo.py`: refuses data/user; generated data loads in readiness, planner, mastery v2.
- `tests/test_web_phase1.py::test_every_page_renders_on_synthetic_pilot_data_without_writing`: all pages render,
  learner files unchanged by viewing.
