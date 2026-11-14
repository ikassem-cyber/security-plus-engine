# Independent code and security review: final run (2026-11-08)

Reviewer: an independent AI agent working read-only. I did not write this code. The only file I changed is this one.
Method: I read the source. I ran Python only from scratchpad temp directories (`PYTHONPATH=<repo>/src`), with
`SPE_DATA_DIR` set to temp directories that held only synthetic data. I never opened `data/user/`. I made no commits.
Labels: **[RUN]** means I reproduced the finding by running code, and the evidence is quoted. **[REASONED]** means I
found it by reading code only.

## Findings

### CS-01 (medium) [RUN] A malformed `permitted_extra_allows` turns off the extra-allow gate, and the probe still reports "probed"
- `src/security_plus_engine/pbq.py:487` (`permitted = {tuple(x) for x in ...}` inside the broad `try`, lines 479-497).
- `pbq.py:500-513` (`extra_allow_probe_status` never looks at `permitted_extra_allows`).
- `tools/new_pbqs.py:121-130`.
- The F-D01 fix only covers column sets that are malformed or not applicable. A *permitted* list holding a non-iterable entry
  (for example `[0]`, `[1]` or `[None]`) raises `TypeError`. `undetected_extra_allows` catches that error and returns `[]`, so
  it reports "no undetected extra allows". `extra_allow_probe_status` still returns `"probed"`, and the
  rationale check only needs a truthy string. Nothing in `validate_pbq` checks the shape of `permitted_extra_allows`.
- Evidence: I copied the live PBQ-0001 as PBQ-9999 and removed deny test flow #7. `new_pbqs.check` then
  correctly fails it with `T2: 1 extra allow rules keep full marks, e.g. [('internet', 'web_server', 'http')]`. When I
  added `permitted_extra_allows=[0]` and `permitted_extra_allows_rationale="n/a"`, `check` returned
  `passed: True, problems: {}`. The gate fails open.
- Fix: validate `permitted_extra_allows` in `_validate_rules_unsafe`. It must be a list of 3-item lists of known
  concrete source, destination and service values. Build `permitted` outside the `try`. Have the gate treat any
  exception from the probe as a failure (for example `undetected_extra_allows(..., strict=True)` raising, or returning
  `None`). Add a regression test with `[0]`.

### CS-02 (medium) [RUN] Unreviewed (`agent_draft`) MCQs build spaced-review "supported" evidence through Adaptive Quiz, Spaced Review and the CLI quiz
- `src/security_plus_engine/learning.py:48-51` excludes only `G-` IDs and records flagged `provisional`.
- `web_service.py:46-48` (`assessment_pool` includes `agent_draft`).
- `web_app.py:317` (`record_attempt` with no `provisional` extra).
- `main.py:295-303` (CLI quiz, same gap).
- CLAUDE.md states that unreviewed attempts never count toward review evidence. `mastery.py:143` and `readiness.py:63-68,85`
  check the question's review status. `learning.learning_state` (dashboard "supported", Progress, `--progress`) does not.
- Evidence: the bank has 2,560 assessment items, of which 33 are `agent_draft`. I recorded, through
  `ws.record_attempt`, one sure-correct answer on draft Q0001 and one on a reviewed item of the same concept two days later.
  With both answers the concept status is `supported`, and the dashboard shows `supported_concepts = 1`. With the reviewed
  answer alone it is `learning`. Both saved records have `provisional: None`.
- Fix: in `learning_state`, also skip attempts whose bank question is not in VALIDATED. This needs the bank, or a
  `validated_ids` argument passed by callers. Alternatively, set `provisional: True` in `record_attempt` and the CLI quiz
  when the question is unreviewed (the second option does not fix older rows). Add a test.

### CS-03 (medium) [RUN] The test suite writes into whatever `SPE_DATA_DIR` points at
- `history.py:14,17` (path bound at import from the environment).
- `tests/test_b1_integrity.py:23-35,44-56`. The other suites also rely on `chdir` alone.
- The tests keep real data safe only by `chdir`-ing to a temp dir. That works only while the default path is *relative*.
  `tools/pilot_demo.py:4,92` tells users to run with `SPE_DATA_DIR=...`. If that variable is still exported (or points at
  real learner data) when tests run, history appends go to that directory.
- Evidence: I pointed `SPE_DATA_DIR` at an empty canary dir and ran
  `python3 -m unittest discover -p test_b1_integrity.py`. Result: `FAILED (failures=27)`. The canary dir then held
  `study_history.json` (103 synthetic rows) and `mock_cli_in_progress.json`. With a real absolute path, private progress
  would have been polluted.
- Fix: unset `SPE_DATA_DIR` before any `security_plus_engine` import, for example with `os.environ.pop("SPE_DATA_DIR", None)`
  in a `tests/__init__.py` or a `load_tests` hook. The subprocess tests should pass `env` without it. Or refuse to run when
  it is set.

### CS-04 (low) [RUN] The CLI quiz crashes with a traceback on Unicode digits such as "²"
- `main.py:280`. The same pattern is in `study.py:52` and `curriculum.py:612` (reasoned).
- `str.isdigit()` is True for "²", but `int("²")` raises `ValueError`. `main()` catches only `HistoryFormatError`, `OSError`,
  `EOFError` and `KeyboardInterrupt`.
- Evidence: `printf '²\n' | python3 -m security_plus_engine.main --limit 1` gives a traceback ending
  `ValueError: invalid literal for int() with base 10: '²'`. Answers given before the crash were already saved, so no data
  was lost.
- Fix: use `answer.isascii() and answer.isdigit()`, or the `exam_cli._numbers` try/except pattern.

### CS-05 (low) [RUN] The staged `target` in `new_pbqs.install` and `new_items.install` can escape the data directory
- `tools/new_pbqs.py:185-187,207` and `tools/new_items.py:191,214`.
- `target = PBQ_DIR / staged["target"]` is not checked. A `../` or absolute value writes outside the directory. A name that
  does not match `*.json` (or `domain_*.json` for MCQs) is never loaded, but the manifest and `pbq_subskills.json` still
  record the items as installed.
- Evidence: I pointed `PBQ_DIR`, `SUBSKILLS` and `MANIFEST` at temp files and used `target: "../../escaped_outside_pbq_dir.txt"`.
  The file was written outside `PBQ_DIR`. `pbq.load_pbqs(PBQ_DIR)` returned `[]`, and the manifest recorded `installed: ['PBQ-9998']`.
- Fix: require `re.fullmatch(r"pbq_[a-z0-9_]+\.json", target)` (or `domain_\d_[a-z0-9_]+\.json`) and check
  `target.resolve().parent == PBQ_DIR.resolve()`.

### CS-06 (low) [RUN] Atomic writers silently change file modes to 0600, including on tracked repository content
- `tools/replace_pbq.py:29` (`mkstemp`), `history.py:97` and `workflow.py:66` (`NamedTemporaryFile`).
- `mkstemp` and `NamedTemporaryFile` create 0600 files, and `os.replace` keeps that mode. This is good for learner
  history, but `replace_pbq` applies it to tracked content.
- Evidence: a 0644 temp file came out 0600 after `_atomic_write`. In the working tree, `data/pbqs/pbq_completion_c6.json`,
  `data/pbq_subskills.json` and `docs/completion/installed-pbqs.json` are now `-rw-------`, while every other PBQ file is
  `-rw-r--r--`. Git does not record this, but the files are unreadable to other local users or a service account.
- Fix: in `_atomic_write`, `os.chmod(tmp, stat.S_IMODE(path.stat().st_mode))` when the target exists, or use 0o644.
  Keep 0600 for learner files, and document that choice.

### CS-07 (low) [RUN] `save_mock_progress` uses a fixed, predictable temp name, follows symlinks, and has no fsync
- `web_service.py:285-288`.
- `path.with_suffix(".tmp")` is always `mock_exam_in_progress.tmp`, and `write_text` follows a symlink at that name.
- Evidence: I symlinked `mock_exam_in_progress.tmp` to `victim.txt`. After `save_mock_progress({"a":1})`, `victim.txt`
  contained `{"a": 1}`. This needs write access to the data dir, so the attack value is low. The missing fsync and the
  inconsistency with `history.save_history` are the practical problem: after a power loss the resume file can be empty
  or truncated. It would then be moved aside as corrupt, not lost.
- Fix: reuse `history.save_history`'s NamedTemporaryFile, fsync and replace pattern. The same applies to
  `generation.py:209-211,306-308` (`.{pid}.tmp`).

### CS-08 (low) [RUN] Engine code paths crash on an unhashable `question_id` in history
- `mastery.py:140`, which is reached from the Readiness, Objective Mastery, Adaptive Session and Today pages and the CLI
  adaptive session.
- `load_history` checks only that rows are objects. A hand-edited row such as `{"question_id": ["x"], ...}` gives
  `TypeError: unhashable type: 'list'`, which Streamlit shows as a traceback. Over 17 malformed-row shapes (bad
  timestamps, types, far-future dates and so on), only this one crashed (dashboard, readiness, review queue, study plan
  and mock assembly all survived).
- Fix: `qid = attempt.get("question_id"); q = by_id.get(qid) if isinstance(qid, str) else None` (and the same in
  `adaptive_session.start`).

### CS-09 (low) [RUN] Numeric PBQ grading accepts non-finite values
- `pbq.py:174` (validator) and `pbq.py:413-438` (`_number`, `_grade_numeric`).
- The validator accepts `tolerance: Infinity` or a NaN `answer`, which Python's `json` parses. A field with an infinite
  tolerance accepts any input, including "inf".
- Learner input "nan", "inf" or "1e400" parses as a number, so the task reports "incorrect" rather than "incomplete".
- `$1,2,3` parses as 123, and mixed separators such as `2027/02-16` are accepted.
- The F-D02 change works: `2027-02-30` and `0000-01-01` give None, and `2027-02-16` gives 20270216.
- Evidence: I ran `_number` over 18 inputs, and `_validate_numeric` returned `[]` for `tolerance=inf`. The "inf" input then
  scored 1/1.
- Fix: require `math.isfinite` on answer and tolerance in the validator, and return None for non-finite learner input.

### CS-10 (low) [REASONED] Installs and replacements are not transactional across their three files
- `tools/replace_pbq.py:75-77`, `tools/new_pbqs.py:207-214`, `tools/new_items.py:214-218`.
- F-D03 makes each write atomic, but a crash between the replaces leaves the live PBQ updated while `pbq_subskills.json` or
  the manifest is stale. `new_pbqs`/`new_items` write with plain `write_text`, so they are not even atomic per file.
- `replace_pbq` also raises a bare `StopIteration` when the `pbq_id` is not live (line 57), and a `KeyError` when the
  revision has no `content_review` (line 55).
- Fix: write subskills and the manifest first and the live file last (the live file is the commit point). Use
  `_atomic_write` in `new_pbqs`/`new_items`. Raise clear errors.

### CS-11 (low) [REASONED] The F-D04 cross-task choice-label leak check is narrow
- `tools/new_pbqs.py:131-148`.
- It only detects IDs that match `\b[A-Z]{1,3}\d{1,3}\b`, and only in other tasks' `items[].label` and `choices[].label`.
  It misses lower-case or descriptive choice IDs, IDs named in another task's `prompt`, scenario text or exhibits, and
  leaks *into* match tasks (only multi_select is the target).
- Also, `it.get("label", "")` raises `TypeError` when a label is null.
- I found no live leak. The `public_view` key-leak scan over all 64 PBQs found no SECRET_KEYS, and the suspicious choice-ID
  scan gave false positives only.
- Fix: also scan `prompt`, scenario and exhibits text for the target task's exact choice IDs and labels. Coerce the label
  with `str(... or "")`.

### CS-12 (low) [REASONED] Generation storage ignores `SPE_DATA_DIR`, and its cache appends can lose updates
- `generation.py:30-32` and `generation.py:~283-286` with `_save_cache` at 300-308.
- `USER_DIR` is anchored to the repository's `data/user`, so a pilot or demo with `SPE_DATA_DIR` writes generated
  cache and usage into the real learner directory.
- `request` reads the cache outside the lock, then `_save_cache(cache + [record])` writes under the lock. Two concurrent
  sessions drop one item.
- A corrupt cache reads as `[]` and is then overwritten. Generation is disabled by default and no provider is bundled,
  so the impact today is low.
- Fix: derive the paths from `history.data_dir()`, re-read the cache inside the lock, and refuse to overwrite an
  unreadable cache.

### CS-13 (low) [REASONED] Concurrent web tabs can lose an in-progress mock answer
- `web_service.py:280-288` and `web_app.py:637,724-749`.
- Each rerun loads the progress file under the lock, releases it, mutates the state in memory and saves the whole state
  later. Two tabs answering at the same moment lose the earlier save. The position-mismatch warning covers navigation,
  not answers.
- Fix: merge on save. Under one lock, re-read, apply only this tab's `responses[pos]`/`confidence[pos]`/flag delta, then
  write.

### CS-14 (low) [REASONED] Local-only Streamlit binding depends on the launch directory
- `.streamlit/config.toml` (`address = "localhost"`) is read only when Streamlit starts from the repository root. If it
  starts from any other cwd, Streamlit falls back to binding all interfaces, and `data/user` resolves relative to that cwd.
  Anyone on the LAN (in WSL mirrored-networking mode) could then read progress and append attempts.
- Fix: have `web_app.run()` (or a launcher script) refuse to start unless the server address is loopback, with
  `st.get_option("server.address")`. Or document `--server.address localhost` in every launch command.

### CS-15 (info) [RUN] Small input-validation gaps
- `web_service.record_attempt` (line 74) accepts `answer=True` (bool is an int). It stores `"answer": true` with
  `correct: False`. The UI never sends a bool. Add `not isinstance(answer, bool)`.
- `append_mock_record` (line 407): records without `started_at`/`seed` share the key `(None, None)`, so a second one
  is dropped silently. `mock_record` always sets both keys today. Require them.
- `new_items.check` (line 83) accepts `correct_answer: true`, and a staged `allow_demand: []` turns off the demand gate
  from the staged file itself. Confirm that this is intended.
- `history.load_history`: a dangling symlink reads as `[]`, and the first append replaces the symlink with a regular file
  (verified). Harmless, but surprising.

### CS-16 (info) [REASONED] Dependencies
- `pyproject.toml` has `streamlit>=1.38,<2` with no lock or hash file. The CLI and tests need only the standard library.
- `.venv-web` holds streamlit 1.65.0, pandas 2.3.3, pyarrow 25.0.1, pillow 12.3.0, protobuf 7.36.2, requests 2.34.2 and
  urllib3 2.8.0. I could not check CVEs offline, so I make no claim either way.
- Recommend a `requirements-web.lock` (pip-compile with hashes) for reproducible installs.

## Checked and found sound (not findings)
- Learner-file writes use one shared `fcntl` lock with re-read and idempotent `attempt_id` (`history.append_record`,
  `ws.record_attempt`, `record_pbq_attempt`, `append_mock_record`, `workflow.save_progress`).
- History saves use temp file, fsync and replace. Corrupt or non-list files raise `HistoryFormatError` and are never
  overwritten. A corrupt mock progress file is moved aside with link+unlink under the lock.
- PBQ `public_view` strips SECRET_KEYS at the top, task and field level (I scanned all 64 PBQs). The web and CLI widgets
  are built only from the public view. MCQ feedback is computed only after submission.
- No `unsafe_allow_html` or components anywhere in `web_app.py`.
- Generation config needs the user as owner and no group/world write. Credentials are refused in the config file, and
  error text is redacted.
- The curriculum module path has a traversal guard (`curriculum.py:98`).
- `exam_cli._numbers` bounds-checks all choice numbers.
- `STALLED_ADVANCE_WINDOW` (F-D05): `earlier` is already limited to parseable timestamps at or before `now`, so
  `utc_time(a["timestamp"])` at `adaptive_session.py:288` cannot be None. The 30-day window logic is correct.
- `extra_allow_probe_status` (F-D01) is correct for malformed and non-applicable columns. Its gap is CS-01.

## Test run
- I ran the full suite from a temp cwd with `SPE_DATA_DIR` unset. Result: `Ran 791 tests`, `FAILED (failures=2, errors=7, skipped=32)`.
  - 6 of the errors were `ModuleNotFoundError: No module named 'tests'`. My invocation (`-t tests`) caused them, not the code.
  - The 7th error was `KeyError: 'PBQ-0069'` in `test_new_pbqs`. It did not recur on re-run.
- I re-ran the affected modules with the repository root on `PYTHONPATH`: `Ran 149 tests`, `FAILED (failures=2)`. The 2 failures are
  `test_content_backlog.test_committed_backlog_is_current` and `test_coverage_matrix.test_committed_report_is_current`.
  Both are stale committed reports. The expected values changed between my two runs (for example, PBQ-0073 and then
  PBQ-0079 appeared), so PBQ content was being installed concurrently while I reviewed. Regenerate the reports with
  `tools/regenerate_reports.sh` once the content work settles, then re-run.
- Test reliability: besides CS-03, `test_generation.test_timeout_errors_and_retries_never_raise` asserts
  wall-clock time below 1.8 s against a 2 s sleep. It could be flaky on a loaded WSL host (reasoned only). I found no other
  sleeps or real-time assertions.

## Not reviewed
- `progress.py`, `readiness.py`, `mastery_v2.py`, `study_plan.py`, `coverage*.py`, `curriculum.py` (beyond the input
  parser and path guard) and `workflow.py` (beyond persistence): I only fuzzed their report functions with malformed rows.
  I did not audit their scoring formulas.
- `exam_cli.py` mock flow, beyond persistence and input parsing.
- `sourcing.py` selection logic and `adaptive_policy.py` categories.
- I did not launch the Streamlit UI interactively, so web findings come from code reading plus `web_service` calls.
- Content (question and PBQ technical accuracy), `tools/` other than the three named plus `backup_progress.py`, and the
  stale `tools/pbq_source_*.py`.
- CVE status of dependencies, which I could not check offline.

## Counts by severity
critical 0 · high 0 · medium 3 (CS-01, CS-02, CS-03) · low 11 (CS-04 to CS-14) · info 2 (CS-15, CS-16). Total 16.
Verified by running: CS-01 to CS-09 and CS-15. Reasoned only: CS-10 to CS-14 and CS-16.
