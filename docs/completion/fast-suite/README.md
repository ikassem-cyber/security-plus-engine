# Fast regression suite (development-time only)

Owner-approved 2026-11-13. Tool: `tools/fast_suite.py`. Tests: `tests/test_fast_suite.py`.

**It does not replace any gate.** You must still run the full core, web and browser suites (`tools/fast_suite.py gates`):
- at every stage exit
- before every evidence-counting Codex review
- after every content batch
- for the final student-readiness report

Release gates, reviews and acceptance criteria are unchanged.

## Commands

```bash
python3 tools/fast_suite.py plan                 # show the decision only; runs no tests
python3 tools/fast_suite.py run --log-dir DIR    # fast core run (or the full gates if it fails closed)
python3 tools/fast_suite.py gates --log-dir DIR  # full core (9000 s), web (3600 s), browser (3600 s); records the baseline
```

Every suite runs as a known child process in its own process group, from a temporary working directory, with a bounded timeout. On timeout it sends SIGTERM, then SIGKILL after 30 s, and the run reports rc 124.

## What it skips, and what brings a test back

The fast run is the whole core suite except these three exhaustive property tests. None of them is edited:

| Excluded test | Brought back when |
|---|---|
| `test_diff04_selection_pin.SelectionPinTests.test_session_plans_match_the_pre_refactor_golden` | **DIFF-04 trigger** (below) |
| `test_modes_repair4.ConsumerPropertyTests.test_every_field_every_invalid_shape` | its own test module, or a `tests/` helper module it imports (`test_test_sessions.py`), changed |
| `test_modes_repair5.ExhaustivePropertyTests.test_every_field_every_index_every_invalid_shape` | same rule, for its own module |

The DIFF-04 trigger fires for any changed, added or deleted path in any of these categories:
- **Named modules.** Evidence, mastery, spaced-review or question-selection modules, named explicitly in `DIFF04_FAMILIES`.
- **Imported modules.** Any package module the DIFF-04 pin imports, directly or transitively. The import graph is computed from the current tree on every run, so a newly added dependency is covered.
- **Package data.** Anything under `src/security_plus_engine/` that is not a top-level module.
- **Unclassified source.** The package `__init__`, a new or deleted module, or any other file under `src/`.
- **DIFF-04's own files.** Its test, its tool, the corpus, and `tests/fixtures/diff04*`.
- **Unreadable import graph.** If the import graph cannot be parsed, every source change counts as a trigger.

Changes that do not fire it include:
- `web_app.py`
- the validation/coverage helpers that the pin does not import
- tests, tools and browser tests outside the paths above

Accepted risk: modes_repair4/5 are not brought back by changes to the modules they exercise. A regression of that kind is caught at the next mandatory full gate.

## Verified baseline

- **Location:** `docs/completion/fast-suite/verified-baseline.json`. It holds `schema`, `roots`, `file_count`, `tree_digest`, `verified_by.gates` (rc, time and summary for each of core, web and browser), and `files` (path → SHA-256).
- **What it covers:** `src/`, `tests/`, `tests_e2e/` and `tools/`. Bytecode caches are excluded, and `data/` (learner data) is never hashed.
- **How changes are detected.** The working tree is walked on the filesystem and compared file by file with the baseline. Modified, added and deleted files are detected, and a rename shows up as a delete plus an add. Staged, unstaged and untracked changes are all seen because git is never consulted.
- **How it is updated.** Only `gates` writes the baseline, and only when all three suites pass and the manifest is complete and identical before and after the runs. Since 2026-11-16 (ADVS4-05) every gate runs against **one frozen copy** of `src/`, `tests/`, `tests_e2e/` and `tools/` in a temporary directory. The copy's files are read-only, but its directories are not, with `PYTHONPATH=<copy>/src` and no bytecode writes. Other top-level entries such as `docs/`, `data/` and `.venv-web` are linked into the copy. A probe confirms that both gate interpreters import the package from the copy, and the baseline records the copy's manifest. The update is also refused if the copy changed during the run or the live tree changed. A baseline the JSON decoder cannot parse, including one nested too deeply to decode (ADVS4-06), fails closed to the full gates.

**Test inventory (ADVS4R-02, 2026-11-16).** Every gate runs through `fast_suite.py _gate`. This is the same full,
unfiltered discovery, recording each test's outcome. The browser gate uses it via `SPE_GATE_RESULTS` in
`tools/run_e2e.sh`; manual `run_e2e.sh` runs are unchanged. A gate fails, and the baseline is not promoted, if:
- it executed zero tests;
- any test failed, errored or unexpectedly passed;
- the browser gate skipped anything (missing Playwright or Chromium is never a pass);
- a skip is not permitted, or its reason differs from the permitted one;
- a test is missing or added compared with `docs/completion/fast-suite/gate-inventory.json`, or its outcome changed;
- the gate's total test count, or the run count of a test ID that runs more than once (a class imported into a
  second module), differs from the inventory; a results file whose total disagrees with its own per-test runs is rejected;
- the inventory does not match the sha256 recorded in the verified baseline (it was changed outside `gates`).

The inventory changes only through `python3 tools/fast_suite.py gates --accept-inventory-change "REASON"`. That run
records the reason and the exact added, removed and changed tests in the inventory's `changes` log for review; the
absolute rules (zero tests, failures, browser skips) still apply.

**Accepted limitation (ADVS4R-01, owner decision 2026-11-16).** The frozen copy is not a write barrier: its
directories are writable, and the same user can restore file permissions. Under the single-operator threat model, a
process that modifies the copy during a run and restores it before the end is out of scope and is not detected; only
persistent changes to the copy or the live tree are. Consequence: the baseline proves that the recorded tree passed
all gates only when nothing else writes into the temporary copy during the run. A failed or partial run leaves the previous baseline byte-identical. The fast run never writes it.
- **When it fails closed and runs the full gates instead:**
  - the baseline is missing, unreadable or invalid JSON
  - its schema or roots don't match
  - the file count or digest doesn't verify
  - an entry is malformed or outside the roots
  - it doesn't record three passing gates
  - the tree contains a symlink or an unreadable file, or a root is missing
  - an exclusion no longer matches a discovered test

  There is no fallback to git HEAD.
- **The initial baseline (535 files)** is the tree that passed the final gates on 2026-11-13: fingerprint `afb8404436a6242b`, unchanged before and after. Its per-file hashes were captured from that tree before any edit. Results: core Ran 1732 OK, web Ran 108 OK, browser Ran 34 OK.
