# UAT launch guide (B-18) — for the owner

Prepared 2026-11-11 by Claude Code (AI agent). This guide explains how to start the engine for your own acceptance
testing. It does not start a pilot. Nothing in it has been accepted by a human yet; acceptance is your call, made with
`manual-checklist.md`.

Sources: `tools/run_web.sh`, `docs/web-interface.md`, `README.md`, `src/security_plus_engine/history.py`
(`data_dir()`), `.streamlit/config.toml`. Behaviour marked "observed" was seen on 2026-11-11 against a throwaway data
directory, never against `data/user/`.

## 0. Before you start: where your progress lives

All learner data sits in **one directory**:

- `data/user/` **relative to the directory you start from** (default), or
- the directory in the `SPE_DATA_DIR` environment variable, when it is set (`history.data_dir()`).

Always start from the repository root (`cd ~/projects/security-plus-engine`). If you run the CLI from another
directory without `SPE_DATA_DIR`, it uses a `data/user/` under *that* directory, and your real history will look empty.
`tools/run_web.sh` always changes to the repository root first, so the web app is not affected by this.

Files that can appear in the data directory (each is created only when the feature first saves something):

| File | Written by |
|---|---|
| `study_history.json` | every MCQ answer (CLI quizzes, Adaptive Session/Quiz, Spaced Review, the mode pages) |
| `pbq_history.json` | PBQ attempts (PBQ Practice, PBQs inside sessions) |
| `mock_exam_history.json`, `mock_exam_in_progress.json` | web Mock Exam (`mock_cli_in_progress.json` for the CLI `--mock`) |
| `exposure_ledger.json` | which questions you were shown (used so repeats do not count as new evidence) |
| `test_sessions.json` | in-progress Objective/Domain Test, Mixed Practice and Custom Quiz sessions |
| `sequential_progress.json` | Sequential Learning position |
| `learning_progress.json` | the CLI guided `--study` workflow |
| `external_benchmarks.json` | the benchmark log (Readiness Tracker form or `--benchmark-add`) |

Your current `data/user/` holds `progress.json` and `study_history.json` (file names only; contents were not read).
No file in `src/` refers to a plain `progress.json`, so it looks like an older file. Keep it in your backup anyway.

The web sidebar always shows the full path of the history file in use. Check it before every test session.

## 1. Back up your progress before testing

Stop any running CLI or web session first. Then, from the repository root, run **one** of these. They only copy; they
change nothing in `data/user/`. (These are instructions for you. The agent did not run them on `data/user/`.)

```bash
cd ~/projects/security-plus-engine
mkdir -p ~/spe-backups
cp -a data/user ~/spe-backups/user-$(date +%Y%m%d-%H%M%S)                                 # plain copy
tar -czf ~/spe-backups/user-$(date +%Y%m%d-%H%M%S).tar.gz -C data user                    # or one archive
sha256sum data/user/* > ~/spe-backups/user-$(date +%Y%m%d-%H%M%S).sha256                  # optional fingerprint
```

To restore later, stop the app, then copy the backup back:
`cp -a ~/spe-backups/user-YYYYMMDD-HHMMSS/. data/user/`.

Keep the backup outside the repository (as above), so it can never be committed by accident.

## 2. Recommended order: test with a throwaway learner first

Run the whole checklist once with an empty, temporary data directory. Your real history is not touched:

```bash
cd ~/projects/security-plus-engine
export SPE_DATA_DIR="$(mktemp -d)"        # one throwaway learner for this terminal
echo "$SPE_DATA_DIR"                      # note it; the persistence check reuses it after a restart
```

Use the **same terminal** (same `SPE_DATA_DIR`) for every restart in the checklist. Run `unset SPE_DATA_DIR` to go
back to your real `data/user/`.

## 3. Web interface (Streamlit)

One-time setup (already done on this machine: `.venv-web` exists): see `docs/web-interface.md`
(`python3 -m venv .venv-web` and `.venv-web/bin/pip install -e ".[web]"`).

Start:

```bash
cd ~/projects/security-plus-engine
tools/run_web.sh                                  # uses SPE_DATA_DIR if exported, else data/user/
tools/run_web.sh --server.port 8502               # optional: another port if 8501 is busy
```

- Open **http://localhost:8501** in a Windows browser. WSL2 forwards `localhost` to Ubuntu.
- `tools/run_web.sh` binds to 127.0.0.1 only and turns off usage statistics. Do not start Streamlit by hand from
  another directory (`docs/web-interface.md`).
- Stop the app with **Ctrl+C** in the terminal. Every answer is saved as it is submitted, so stopping does not lose
  submitted work.
- For the phone-width check you can use the browser's device toolbar (Edge/Chrome: F12, then Ctrl+Shift+M; choose a
  390 px wide device). The app is local only, so a real phone cannot reach it.

First run, as observed with an empty data directory (also covered by `tests_e2e/test_journey.py` test 01):

- the **Dashboard** opens and shows **Answers saved 0**, **Reviews due now 0** and "No answers saved yet.";
- the sidebar lists 18 pages and shows the history file path;
- browsing the pages creates no history file. Files appear only when you submit something.

### Study Release (default)

The app starts as the **Study Release** (`docs/completion/study-release.md`). In the sidebar the reliable study pages
come first. The experimental pages follow, each marked "(experimental)". An **EXPERIMENTAL — UNVERIFIED** banner or
label marks every mastery, adaptive-selection, review-schedule, readiness or planner figure that has not been
independently verified: do not use those figures to decide what to study. Grading, explanations and saving are
unaffected. To see the previous UI unchanged: `SPE_STUDY_RELEASE=0 tools/run_web.sh`. The sidebar still lists 18
pages.

## 4. Command line (CLI)

The project environment `.venv` already has the package installed (`pip install -e .`, see `README.md`).

```bash
cd ~/projects/security-plus-engine
source .venv/bin/activate
python -m security_plus_engine.main --help                 # every option
python -m security_plus_engine.main --progress             # read-only status
python -m security_plus_engine.main --study 1.1            # guided lesson + knowledge checks
python -m security_plus_engine.main --adaptive-session 1.1 # adaptive mastery session
python -m security_plus_engine.main --review --limit 10    # due spaced reviews only
python -m security_plus_engine.main --pbq                  # list PBQs; --pbq PBQ-0001 runs one
python -m security_plus_engine.main --mock                 # 90-item, 90-minute mock (saves a result)
python -m security_plus_engine.main --tracker              # Readiness Tracker report (read-only)
python -m security_plus_engine.main --plan --minutes 60 --exam-date 2027-01-11   # study planner (read-only)
python -m security_plus_engine.main --benchmark-add "Vendor" --benchmark-date 2026-11-08 --benchmark-score 70/90
```

First run, as observed with an empty temporary data directory:

- `--progress` prints "Answered: 0 assessment attempt(s)" and all 28 objectives as "not started".
- `--tracker` prints "Not enough valid evidence yet to judge the readiness gates [insufficient_evidence]; gates met
  0/10".
- A plain quiz (`python -m security_plus_engine.main --limit 1`) first says how many unseen questions are kept for a
  later sitting (the 12-hour mastery spacing rule), then asks the question. Typing nothing re-asks. At end of input it
  prints "Stopped. Every answer already given was saved."

Do not run a CLI quiz and the web app on the same data directory at the same moment unless you mean to. Writes share
one lock, so answers are not lost (`docs/web-interface.md`), but two views of one mock exam can lose an answer (CS-13).
Use one browser tab per mock exam.

## 5. After testing

- Throwaway learner: close the terminal or `unset SPE_DATA_DIR`. Delete the temporary directory when you no longer
  need it.
- Real learner: compare `sha256sum data/user/*` with your backup fingerprint if you want to confirm what changed.
- Record results in `manual-checklist.md`. Automated results are in `automated-uat.md`; they are **not** human
  acceptance.
