# Web interface (Streamlit) — 2026-11-06

A local browser interface over the existing engine. The CLI is unchanged and still works without it.

## Install and start

From the repository root:

```bash
python3 -m venv .venv-web                  # separate environment; .venv (CLI/tests) is untouched
.venv-web/bin/pip install -e ".[web]"      # installs Streamlit (free, open source; one-time download)
.venv-web/bin/streamlit run src/security_plus_engine/web_app.py
```

Open the printed URL (default http://localhost:8501).
- **Launch it from the repository root.** Study history is `data/user/study_history.json`, relative to the working directory, which is the same file the CLI uses. The sidebar shows the exact file in use.
- `.streamlit/config.toml` binds the server to `localhost` only and disables Streamlit usage telemetry.
- No API keys, accounts or external services are used.
- Stop the server with Ctrl+C.

## Pages

| Page | What it does | Engine code reused |
|---|---|---|
| Dashboard | Shows demonstrated evidence (answers, due reviews, weak and supported objectives) separately from content coverage (lessons and questions out of 28). It also has a table for the 5 domains with exam weights, a table for all 28 objectives, weak concepts with misconception flags, and next steps. | `progress.build_report` |
| Study | Lets you browse all 28 objectives and read the validated lessons (1.1 and 1.2). You can answer each section's knowledge checks with confidence and full option feedback. Objectives without a lesson are labelled as such and list only official concept names. | `curriculum.load_module` / `validate_module`, module `sections` |
| Adaptive Quiz | Choose an objective filter and a session length. You must give an answer and a confidence rating before anything is revealed. Feedback shows why each option is right or wrong, the BEST/FIRST/MOST reading, a lesson remediation when you're wrong, and your concept evidence with the next review time. | `main.get_adaptive_question_order`, `check_answer`, `learning.learning_state` |
| Spaced Review | Same session flow, limited to due questions, weakest first. If nothing is due, it shows the next review time. | `learning.due_question_ids`, `order_for_review` |
| Progress Analytics | Shows confidence calibration, accuracy by objective (chart and table), official-item coverage (mapped, taught, assessed, reviewed, your evidence), and untested areas. | `progress`, `coverage.item_status` / `summarize` |

`web_service.py` composes these functions and has no Streamlit import. `web_app.py` only draws the pages.

## Persistence guarantees (and their limits)

- **Saved after each answer.** Every Adaptive Quiz or Spaced Review answer is appended immediately, using the CLI's atomic `save_history` (temporary file, fsync, replace). Records match the CLI's records, plus `attempt_id` and `interface: "web"`. Existing readers ignore the extra fields.
- **No duplicates from reruns or refreshes.**
  - Each presented question gets a random `attempt_id`, and recording an ID that is already stored returns the stored record instead of appending.
  - The answer is recorded only on the submit event, so redrawing the feedback screen never saves again.
  - Refreshing the browser starts a new Streamlit session at the start screen. Saved answers stay saved, and nothing is replayed.
- **No lost writes from stale copies.** The file is re-read under an exclusive `fcntl` lock (`data/user/.study_history.lock`) immediately before each append.
- **Corrupt or invalid history is never overwritten.** A history file that is not valid JSON, or not a list, produces an error message, and nothing is written.
- **Knowledge checks on the Study page are practice only.** They are not saved, not counted as evidence, and do not advance the CLI's `--study` progress.
- **Limit:** the CLI quiz holds its own in-memory copy for the session and does not take the lock. Running a CLI quiz and the web app at the same time can still lose whichever answers the CLI overwrites. Use one at a time.

## Tests

- `tests/test_web_service.py` has 15 standard-library tests that run in `.venv`. They cover:
  - idempotent recording
  - preservation of existing and concurrently added records
  - four parallel writer processes (32 unique records)
  - corrupt history left untouched
  - invalid submissions writing nothing
  - engine-order reuse, due-only review, and feedback completeness
  - domain aggregation
- `tests/test_web_app.py` has 9 Streamlit AppTest tests, run with `.venv-web/bin/python -m unittest tests.test_web_app`. They skip, with a stated reason, under `.venv`. They cover:
  - every page rendering without writing anything
  - confidence required before reveal
  - a single save across reruns, and a browser refresh creating no duplicates
  - review asking only due questions
  - corrupt history reported in the UI
  - knowledge checks not saved, and missing lessons not fabricated
  - analytics showing untested areas

Six deliberate mutants were each detected by these tests:
- dedup removed
- lock removed
- confidence check removed
- attempt ID reused
- due filter broken
- knowledge checks saved

## Known gaps

- No account or multi-user support. It is a single local learner tool.
- There is no web version of the guided `--study` state machine (resumable sections with retry queues), and no classification exercises. Use the CLI for those.
- Practice exams, PBQs and readiness assessment are not implemented.
- Visual styling is Streamlit's default.
