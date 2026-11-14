# Seven learning/testing modes — implementation (2026-11-09)

Implementation agent: Claude Code (worker W-O). AI-agent work; not SME or human verification. Spec:
`docs/completion/modes/spec.md`. Nothing was committed.

## Design in one paragraph
One new module, `src/security_plus_engine/test_sessions.py` (no Streamlit import), holds the logic for the four
fixed-form modes and for Sequential Learning. It never writes study or PBQ history itself: every answer goes through
`web_service.record_attempt` / `record_pbq_attempt` (idempotent on a per-item `attempt_id`), the same writers the
Adaptive Quiz and PBQ Practice pages use. So mastery (policy v7), the exposure ledger, content fingerprints, the
revealed-repeat rule and retired/provisional blocking judge these attempts exactly as every other attempt. No
threshold, policy rule, readiness gate or the v2 preview was changed. "Seen" comes from the shared evidence context
(`web_service.evidence_context`: study, PBQ and mock history plus the exposure ledger; a damaged file raises and the
page stops, fail closed). The mastery spacing hold (`mastery.filter_spacing_holds` at build time,
`mastery.spacing_holds` when each item is served) is respected in every mode and explained with its release time.

## What each mode does
| # | Mode (page) | Behaviour |
|---|---|---|
| 1 | Sequential Learning (new page) | Objectives in official order 1.1 -> 5.6 (`curriculum.load_blueprint()` order). Per objective: the existing lesson (`render_lesson`) must be marked read, then questions at foundational -> understanding -> application -> advanced, using the item's REVIEWED evidence level only (`evidence.cognitive_level` basis `evidence_level`; label fallbacks are never used). A level is passed after `LEVEL_TARGET` = 2 correct non-guess answers, or the learner moves on when the level is exhausted (no unseen reviewed item left) or held. After a wrong answer the page shows the key and every distractor's explanation (plus the lesson section) and queues ONE remediation item: an unseen item of the same concept at a lower reviewed level (highest lower level first); when nothing easier exists (e.g. a foundational miss) another unseen item of the same concept at the same level; when neither exists, an honest note and the level continues. Held items are never served; a level where every unseen item is held shows "held for spacing until <time>" and a "Move on" button. The learner can revisit any objective or skip ahead (each keeps its own level) and restart an objective's progression. Progress (current objective, per-objective level/counters, the served item and its attempt_id) is saved in `sequential_progress.json`, so a refresh or restart resumes the same item. Level progress is a place in the path, not mastery evidence (stated on the page). |
| 2 | Objective Test (new page) | Any of the 28 objectives, a count (1-200), immediate or end feedback. Results: accuracy, per-concept table, weak concepts, full answer review. |
| 3 | Domain Test (new page) | One domain; questions spread round-robin across its objectives (freshest first), shuffled. Results by domain and objective (and concept). |
| 4 | Mixed Practice (new page) | All five domains; balanced (equal per domain) or exam-weighted (published weights from `data/exam_profile_sy0_701.json`, largest-remainder apportionment). |
| 5 | Adaptive Mastery (existing Adaptive Session page) | Behaviour unchanged. The page now says it is the Adaptive Mastery mode and, when the engine returns a spacing hold (`decision.reason == "spacing_hold"`), shows an explicit "Held for spacing: N item(s) wait until <time> UTC. This is not a sign of weakness ..." message next to the engine's own explanation. |
| 6 | Full Mock Exam (existing Mock Exam page) | Confirmed defaults: 90 items, 90 minutes (profile `max_questions` / `duration_minutes`; Length defaults to 90), MCQ + 3 PBQs, domain quotas from the published weights, navigation, flagging, submit, no reveal during the exam, resume, abandoned/invalid sittings handled by the existing readiness rules (unchanged). Added: the note that CompTIA scoring and PBQ count/distribution are not reproduced; a "Review and jump" list (answered / flagged / unanswered, jump to any item); after submission, weak concepts and a full answer review with every option explained (`test_sessions.mock_review`, read only). Scoring, records and readiness inputs are unchanged. |
| 7 | Custom Quiz (new page) | One or more domains and/or objectives (union), count, difficulty label (or any), optional PBQs (about 1 in 10 items, reviewed PBQs whose objectives intersect the scope), immediate or end-of-session review. |

Shared by modes 2, 3, 4 and 7 (`build_session` -> `start_session` -> `answer_mcq` / `answer_pbq` -> `score_session`):
- Eligible pool: reviewed (independent_agent_reviewed / human_verified), non-retired assessment items in scope (and
  reviewed, non-retired PBQs if included), matching the difficulty if set. Knowledge checks, drafts, generated items
  and retired items (Q2285, Q2341) are never served. An item that becomes ineligible after the build is skipped as
  "withdrawn" and never recorded.
- Order: never-shown items first (random, seeded), then least recently shown; no duplicate inside a session; a repeat
  is counted and the page says a correct repeat within 7 days is practice, not evidence.
- Spacing: `filter_spacing_holds` keeps at most one unseen item per concept and level per session, and drops unseen
  items whose sibling was answered sure-correct < 12 h ago. Items that become held later are skipped at serving time
  with the release time.
- Shortfall: when fewer items are eligible than requested, the plan carries `{requested, available,
  held_for_spacing, eligible_pool, pbqs, message}`; `start_session` raises `ShortfallError` until the learner accepts
  the shorter session (page button "Start the shorter session (N questions)"). Nothing is padded.
- Feedback: "immediate" shows the key, every option's explanation and the BEST/MOST note after each answer; "end"
  shows nothing until all items are answered (or "Finish now"). In both, each answer is saved and locked when
  submitted.
- Scoring: overall, per-domain, per-objective and per-concept accuracy over answered MCQs; PBQ points separately;
  weak concepts (accuracy < 70% or any sure-but-wrong answer); a review row for EVERY item with the key,
  `option_explanations` (one per option, `every_option_explained` flag), the main explanation and
  `selection_explanation`. Unanswered items are neither right nor wrong.
- Persistence: `test_sessions.json` next to the study history; one record per mode, at most one in progress
  (another start raises unless the learner abandons it). Writes take the shared history lock, re-read the file, and
  replace it atomically (`history.atomic_write_text(..., preserve_mode=True)`: a new file is 0600, an existing
  file keeps its mode). A malformed file raises `SessionError` and is never overwritten. Answering checks that the
  saved session is still this in-progress one BEFORE recording, so an abandoned or replaced session records nothing.
- Exposure: every answered item is in study/PBQ history, so it is "seen" for all later selection and for mastery. An
  item shown but not answered is not ledgered: nothing about it is revealed before an answer is recorded (writing a
  ledger row at show time would make the learner's own first answer a "revealed repeat").

## Files changed
- `src/security_plus_engine/test_sessions.py` (new): session building, persistence, serving, scoring, Sequential
  Learning, `mock_review`.
- `src/security_plus_engine/web_app.py`: 5 new pages (`page_sequential`, `page_test_mode` for 4 modes) and helpers
  (`show_review_row`, `show_hold_note`, `_session_setup`, `_session_in_progress`, `_session_results`); PAGES now 16;
  sidebar lists the seven modes; Adaptive Session caption + hold note; Mock Exam mode note, review-and-jump list,
  weak concepts and full answer review; the PBQ result renderer was extracted into `show_pbq_result` (same output).
- `src/security_plus_engine/history.py`: `atomic_write_text(..., preserve_mode=False)` opt-in flag (default keeps every
  existing caller unchanged).
- Tests: `tests/test_test_sessions.py` (new, 44), `tests/test_web_modes.py` (new, 11), `tests_e2e/test_modes.py`
  (new, 6).
- Docs: this file; `docs/web-interface.md` (pages and modes).
- Not changed: mastery policy, v7 rules, readiness, mastery_v2, adaptive_session, mock_exam scoring, question
  content (so no report regeneration was needed), anything under `data/user/`.

## Test inventory per mode (all use temporary data dirs)
Core (`tests/test_test_sessions.py`):
- Selection/filtering (all fixed-form modes): `SelectionTests` — reviewed/non-retired only (synthetic retired, draft,
  knowledge-check and generated-status items never served); real retired Q2285/Q2341 never served; difficulty filter;
  no duplicates and one unseen item per concept-level; unseen first, then least recently seen (repeat reported);
  ledger, mock and provisional showings count as seen; malformed ledger fails closed; balanced 10/10/10/10/10 and
  exam-weighted 12/22/18/28/20; Domain Test spreads 2/2/2/2 over 1.1-1.4; Custom Quiz scope union + reviewed PBQs;
  seeded reproducibility.
- Edge cases: `EdgeCaseTests` — invalid scope/count/sampling/feedback/difficulty/mode/seed refused with nothing
  written; empty-scope message; honest shortfall (ShortfallError until accepted); no-eligible-item session cannot
  start; held items left out at build; all held at serving time (release time, "not a sign of weakness"); item
  withdrawn after build skipped and never recorded; invalid answers refused, nothing saved.
- Scoring and explanations: `ScoringTests` — overall/domain/objective/concept counts, weak concepts with
  sure-but-wrong, a review row for every item with key + every option's explanation + BEST/MOST note, unanswered
  neither right nor wrong; PBQ graded, recorded once via record_pbq_attempt (mode practice) and scored; mock review
  explains every option and lists weak concepts (Full Mock Exam).
- Persistence: `PersistenceTests` — resume after a module reload (restart); one in-progress session per mode
  (replace/abandon); concurrent answers recorded once; abandoned/replaced sessions refuse answers; malformed file never
  overwritten; file mode 0600 new / preserved existing; viewing writes nothing.
- Mastery and exposure accounting: `AccountingTests` — one call of the shared writer per answer with source, session
  id and content fingerprint; answered items are seen afterwards; a later repeat is `revealed_repeat` and not
  demonstrated; pre-revision and provisional attempts stay exposure only (verdict blockers); one sitting answering
  everything sure-correct demonstrates nothing (spacing rule).
- Sequential Learning: `SequentialTests` — official order; lesson first, then levels F/U/A/Adv by reviewed level,
  2 per level, complete; wrong answer -> every option explained -> remediation item of the same concept at a lower
  level -> back to the level; guess-correct does not advance; served item resumes and is recorded once; revisit/skip
  ahead/skip level; all held at a level explained with the release time (+11 h for a 1 h old answer); exhausted level;
  malformed progress file fails closed.

Web AppTest (`tests/test_web_modes.py`): pages listed and render without writing; Objective Test (confidence gate,
every-option feedback, saved once across reruns, resume in a new app session, results and weak concepts); Custom Quiz
end-of-session review (nothing revealed until the end); Custom Quiz empty scope and shortfall acceptance; Domain Test
breakdowns and Finish now; Mixed Practice exam-weighted counts and Abandon; Sequential lesson -> wrong answer ->
remediation (or the honest "no easier item" note, depending on the bank) -> resume; Sequential skip ahead; Adaptive
Mastery and Full Mock Exam labels (90/90, NOT reproduced note); honest Adaptive hold message; Mock review-and-jump
list, no reveal during the exam, full answer review after submit, no study-history writes.

Browser (`tests_e2e/test_modes.py`, Chromium, private server and empty temp data dir): every mode page opens without
errors; Objective Test confidence gate, every-option feedback, refresh resume, results; shortfall must be accepted,
then Abandon; end-of-session review; Sequential lesson, wrong answer, remediation note, refresh resumes the same item;
Adaptive Mastery / Full Mock Exam labels.

## Results (fresh `mktemp -d` cwd; exact lines)
- Core: `PYTHONPATH=<repo>/src:<repo> python3 -m unittest discover -s <repo>/tests -t <repo>` gave
  `Ran 1137 tests in 802.305s` / `OK (skipped=57)`. The 11 extra skips are `test_web_modes` (no Streamlit in the
  system interpreter). An earlier run on the same tree failed 1 test: `test_cdx0_evidence` (the AST scanner)
  flagged `test_sessions.item_status(...)` because it has the same name as `coverage.item_status`. It was renamed
  `serve_status` (a serving status, not evidence); the scanner was not changed. The run above came after the rename.
- Web: `.venv-web/bin/python -m unittest discover -s <repo>/tests -t <repo> -p 'test_web*.py'` gave
  `Ran 72 tests in 130.871s` / `OK (skipped=1)` (61 before plus 11 new; the skip is the existing "no unreachable
  concept left" case).
- Browser: `bash tools/run_e2e.sh` gave `Ran 25 tests in 147.307s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after" (19 before plus 6 new).
- Attainability: `tools/attainability_sim.py --jobs 10 --out <scratchpad>/attain` (28 objectives, both learners)
  gave `total 4618/4628 intended dimensions reached`: strong 2314/2314, improving 2304/2314, the same as before.
  The committed report was not regenerated.
- Learner data: `sha256sum data/user/*` was 5bc5c31d... (progress.json) and aa06d385... (study_history.json) before
  and after.

## Known limitations
- Session accuracy is a practice result: it is not a CompTIA score, a readiness estimate or mastery. Mastery is still
  shown only on Objective Mastery / Readiness under policy v7.
- The spacing safeguard limits a fresh learner's Objective Test to one unseen item per concept and level (e.g. 30 of
  51 reviewed items in 1.1); larger requests get the honest shortfall.
- Answers are locked when submitted (also in end-of-session mode); there is no "change answer before the end".
- In a fixed-form session PBQs are placed outside the domain quotas (the MCQ count is apportioned; PBQs are
  extra items of their own domains), so exam-weighted counts with PBQs deviate slightly from the weights.
- The PBQ step in a session refuses a blank submission but does not ask for the PBQ Practice page's "incomplete task"
  confirmation.
- Sequential Learning's remediation and level choice use unseen items only; when an objective's unseen items run
  out the level is reported exhausted rather than re-serving seen items (which would add no evidence).
- Adaptive Session and Mock Exam keep their page names (renaming them would break existing links and the
  existing AppTest/browser tests); the mode names appear on the pages and in the sidebar.
- The mock review-and-jump list and the new result sections are additions; the CS-13 two-tab limitation of the mock
  (docs/web-interface.md) is unchanged.

## Repair round 1 (Codex audit `docs/completion/codex/modes1-result.md`, verdict FAIL, 4 medium findings)

All four findings were REPRODUCED first with Codex's own prelude and reproduction code, on the pre-repair tree.
The output was identical to the audit: `01 ... unseen: True / blocker: None`; `02 ... stores shown fingerprint:
False / recorded correct: True / blocker: None`; `03 ... resume kind: question` (held, then retired);
`04 ... answer error: TypeError ... history rows written before error: 1 / KeyError: 'concept_id'`.

| Finding | Root cause | Fix |
|---|---|---|
| MODES1-01 | Exposure came only from answered attempts. Unanswered items shown on screen, or revealed by the final review, left no trail. | Fixed-form sessions record `shown` (index -> time) when an item is displayed (`mark_shown`). When a session ENDS, rows are written to the shared exposure ledger (`evidence.record_exposures`, locked, idempotent, never credit). Finish writes every unanswered MCQ (the review reveals its key) and every shown unanswered PBQ. Abandon or replace writes the shown unanswered items. A Sequential current item that is dropped (`sequential_drop`) or restarted is also written. While a session is open, its shown items and every Sequential current item count as seen for selection (`open_showings`, selection only). Ledger rows are deliberately NOT written at show time. Mastery judges an answer's revealed repeat and spacing marks at the answer's own timestamp, so a show-time row would make the learner's own first answer a "revealed repeat". End-of-session rows are stamped after every answer of that session. |
| MODES1-02 | Plans and the Sequential current item stored IDs only. Answers were graded and fingerprinted against the bank at submission time. | Every planned item stores `content_fingerprint` (MCQ: `evidence.content_fingerprint`; PBQ: `pbq_fingerprint`, a hash of the whole record). The Sequential current item stores it with `shown_at`. Before display and before ANY write, the current fingerprint must equal the stored one. Otherwise the item is withdrawn ("revised after it was shown"), nothing is graded or recorded, and the Sequential item is dropped and ledgered. A saved plan without a fingerprint fails closed. PBQ attempts carry `shown_at` (the CDX5-01 mock convention), so their version and exposure are judged at the moment shown. |
| MODES1-03 | `sequential_next` returned a saved current item before loading evidence. | The saved item is re-checked before every display (`current_problem`): eligibility (retired / unreviewed / removed), the version shown, and the spacing hold over full exposure. On failure the step is `dropped` with an explanation (and release time for a hold). The page sets the item aside (ledgered) and shows why. `sequential_answer` repeats the check, including the hold, before recording. |
| MODES1-04 | Validation was shallow. | `_session_problem` now checks session_id, settings, every item's required fields (kind, ids, unseen, domain, objective/concept or objective_ids, fingerprint type), every response's shape (MCQ answer/confidence/correct/timestamp; PBQ score/max/fraction/result) and `shown`. `_sequential_row_problem` checks counters, booleans, log, pending remediation and the current item. Answering uses the validated SAVED state, never the caller's copy. Both writers refuse to persist an invalid state. `open_showings` refuses a damaged record. A damaged file raises `SessionError` before any history write and is left byte-for-byte unchanged. The Sequential page shows the error instead of crashing. |

After the repair, Codex's reproductions print: 02 raises `SessionError: ... revised after it was shown ...` (no
row); 03 `dropped` twice; 04 raises `SessionError ... (invalid answered)` on load (no history row). 01 under Codex's
harness still prints `unseen: True`, because that harness stubs `read_exposure_ledger` to `[]`. With the harness's
ledger kept in memory (read and write through the same stub), it prints `unseen: False` and `blocker:
revealed_repeat`. The real-file regression test below asserts the same.

### Regression tests
- `tests/test_modes_repair1.py` (16, real temporary files):
  - Exposure01: Codex reproduction; own first answers stay evidence; shown item seen elsewhere and ledgered on
    abandon; replace ledgers; Sequential current seen elsewhere and ledgered on restart.
  - Version02: Codex reproduction (fixed-form); recorded fingerprint = shown; Sequential revised item; a plan without
    a version fails closed; PBQ `shown_at`.
  - SequentialResume03: Codex reproduction (held, then retired, drop + ledger); answer to a now-held item refused;
    a valid item still resumes.
  - Validation04: Codex reproduction (counter); 8 damaged Sequential fields; 9 damaged quiz fields (each refused on
    load and on answer, no history row, file unchanged).
- `tests/test_web_modes.py` (+2): the Sequential page never re-shows a retired saved item (explained, ledgered);
  "Finish now" ledgers the revealed unanswered items and no row is written while an item is open.
- `tests_e2e/test_modes.py` test_03: the abandoned session's on-screen item is in the exposure ledger.
- Fails on the old behaviour: in a temporary copy, each fix was disabled in turn. Disabling 01 failed 5 tests,
  02 failed 3, 03 failed 3 and 04 failed 17 (subtests) of `test_modes_repair1`.
- Intended fixture change (no assertion weakened): in `test_test_sessions.test_malformed_file_is_never_overwritten`,
  the plan is now built before the damaged file is planted, because building now also fails closed on it. A new
  assertion checks exactly that.

### Results (fresh temp cwd)
- Core: `Ran 1155 tests in 999.968s` / `OK (skipped=59)` (+18: 16 repair tests, 2 web tests skipped without Streamlit).
- Web: `Ran 74 tests in 166.003s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 25 tests in 152.549s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical
  before and after".
- Attainability (28 objectives, both learners, `--out` scratchpad): `total 4618/4628 intended dimensions reached`;
  strong 2314/2314, improving 2304/2314 (unchanged).
- Learner data: `sha256sum data/user/*` = 5bc5c31d... / aa06d385..., identical to the expected values. Nothing committed.

## Repair round 2 (Codex audit `docs/completion/codex/modes2-result.md`: MODES1-01..04 VERIFIED-FIXED; 2 medium + 1 low new)

The three findings were REPRODUCED first with Codex's code (the modes1 `memory` helper loaded by the documented
prelude), on the round-1 tree. The output was identical to the audit: `persisted status: completed / retry ledger
rows: 0 / next session unseen: True / positive evidence blocker: None`; `stored answer correct: True / overall
accuracy: 100.0 / review answer correct: False / review uses revised key: True`; `corrupt kind: TypeError:
unhashable type: 'list'`.

| Finding | Root cause | Fix |
|---|---|---|
| MODES2-01 (medium) | The terminal state was committed first and the ledger rows were written in a separate later step. A failed write lost them, and a retry skipped them because the session was already completed. | Every terminal transition (finish, abandon, replace, Sequential drop/restart) stores its exposure rows in a `pending_exposures` list of the same file, in the SAME atomic write as the new state. `flush_pending` then writes them through the shared idempotent ledger writer and removes exactly those rows only after success. On failure they stay pending and the error is raised (the page shows it; nothing is silently dropped). Retries: any later finish/abandon call, `build_session` (fails closed while the ledger cannot be written), the results view and the Sequential page. While pending, the items count as seen for selection (`open_showings`). `score_session` refuses to build the review (which reveals keys) while its session has pending rows. Pending rows are validated on read. |
| MODES2-02 (medium) | The review rebuilt the prompt, key and verdict from the CURRENT bank, while the score used the saved verdict. | Each MCQ review row compares the saved answer's `content_fingerprint` with the current version. If they differ, the row is `revised_since_answered` and carries only the saved verdict and a note. The current key and options are never shown as if they had been asked. Otherwise the row uses the saved verdict, which agrees with the score. `mock_review` applies the same rule with the mock row's shown fingerprint / `version_changed_since_shown`. |
| MODES2-03 (low) | Set/dict membership was tested before the value's type. | `_one_of` (string-only membership) is used for every enumerated field. Both validators wrap their checks, so any unexpected JSON structure becomes a problem string and a `SessionError`, and the file is left untouched. Caller arguments (mode) are guarded the same way. |
| (found while testing) | A ledger failure during "Finish now" or a Sequential drop/restart raised an uncaught HistoryError on the page. | The page shows the error ("exposure record is still pending; retried automatically; results stay hidden"). |

After the repair, Codex's reproductions print: `retry ledger rows: 1 / next session unseen: False / positive
evidence blocker: revealed_repeat`; `review answer correct: True` (the row carries no revised key: the script's
next `correct_answer` lookup raises KeyError because the key is deliberately withheld); `corrupt kind:
SessionError: ... (item 1: not an item) ... left untouched`.

### Regression tests
- `tests/test_modes_repair2.py` (10, real temporary files):
  - Recovery01: Codex reproduction (finish fails, state committed with pending rows, review withheld, a retry while
    still failing keeps them, a later retry writes them, the next session sees the item, the repeat is blocked);
    pending rows count as seen and are retried by the next build (which fails closed while the ledger fails);
    replace and Sequential restart keep pending rows and flush them; malformed pending rows fail closed.
  - Review02: Codex reproduction (the saved verdict stands, no revised key or options); an unrevised review is
    unchanged; the mock review withholds revised items.
  - Types03: Codex reproduction plus 8 more unhashable/odd types (each refused on load and on answer, file unchanged,
    no history row); unhashable Sequential values and current objective; unhashable caller arguments.
- `tests/test_web_modes.py` (+1): with the ledger failing, "Finish now" shows the pending message (no exception) and
  withholds the review. Once the ledger works, reopening the page writes the row and shows the results.
- Fails on the old behaviour, checked in a temporary copy with each fix disabled. Disabling 01 (rows written after
  the state, no pending, no withholding) failed 2 tests. Disabling 02 failed 2. Disabling 03 (plain membership, no
  wrapper) failed 4 subtests. The Sequential/caller type tests and the replace/restart test still pass under these
  partial mutations: tuple membership does not hash, and the mutation only reverted `_end_session`. They guard the
  other code paths.
- No assertion was weakened and no fixture changed in this round.

### Results (fresh temp cwd)
- Web: `Ran 75 tests in 175.522s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 25 tests in 175.887s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical
  before and after".
- Repair suites (temp cwd): `test_modes_repair2`, `test_modes_repair1`, `test_test_sessions` all `OK`.
- Core (full discover) and attainability were not completed in round 2 (stopped at the coordinator's request; the
  coordinator ran them on the round-2 code). No result is claimed here.
- Learner data: `sha256sum data/user/*` = 5bc5c31d... / aa06d385..., identical. Nothing committed.

## Repair round 3 (Codex audit `docs/completion/codex/modes3-result.md`: MODES2-01..03 VERIFIED-FIXED; 2 medium + 1 low new)

All three were REPRODUCED first with Codex's code on the round-2 tree, with output identical to the audit:
- `before: ... 'accuracy': 50.0 / after: ... 'accuracy': 100.0 / removed review: {... 'answered': False, 'note': 'no longer in the bank'} / weak concepts: 0`;
- `missed review renders current key: True / labels revision: False`;
- `document accepted: True / TypeError: unhashable type: 'list'`.

As the coordinator asked, the fix addresses the CLASS, not only the three instances.

**(a) Results come from what was saved, on every review/score/result path.** Review and result entrypoints were
found by searching for `correct_answer`, `.explanation`, `option_explanations`, `questions_by_id`, `by_id[`,
`score_session` and `mock_review`.
- `test_sessions.review_entry` is the one review-row builder for saved MCQs (fixed-form sessions and mocks):
  - the verdict is always the SAVED one;
  - bank content is shown only when the current fingerprint equals the saved one (the version answered; for an
    unanswered item, the version planned or shown);
  - otherwise the row is `withheld: "revised"` or `"removed"` with a note, and carries no prompt, options or key.
- `score_session` computes overall, domain, objective and concept accuracy and the weak concepts from the saved
  item metadata (objective, domain, concept) and the saved verdicts. A removed or revised item can no longer change
  them. It also re-validates the state.
- PBQ rows use the saved grade.
- `mock_review` builds the weak concepts, the full review and a new `missed` list from the saved mock rows (saved
  objective, concept, verdict, confidence and the form's shown fingerprint). A row without a fingerprint (an older
  form) has an unknown shown version and is withheld (fail closed).
- The mock page's "Review missed items" section now renders `mock_review(...)["missed"]`. It no longer reads the
  live bank.
- The answer path for an already-answered item raises instead of regrading against a revised version.
- The immediate-feedback views (fixed-form sessions and Sequential) now show the prompt saved at answer time instead
  of re-reading the bank. A removed item crashed them; a revised one showed the new text.
- Existing Adaptive Quiz, Adaptive Session and PBQ Practice answer-time feedback is unchanged: it is computed at
  answer time from the version just shown.

**(b) One strict schema for every persisted field.** A single declarative schema (`PENDING_ROW`, `ITEM_MCQ`,
`ITEM_PBQ`, `RESP_MCQ`, `RESP_PBQ`, `SETTINGS`, `SESSION`, `REMEDIATION`, `CURRENT`, `LOG_ENTRY`, `SEQ_ROW`) is
checked by `_check`, which never raises. `_doc_problem` applies it to the whole document: top-level fields, every
session or Sequential row, and every pending-exposure row (record_type, exposure_id, item_id, kind, context,
**sitting**, timestamp). Unknown fields are refused at every level.
- It runs on EVERY read (`_read_doc`) and EVERY write (`_write_doc`). A problem raises `SessionError`, the file is
  left byte-for-byte unchanged, and an invalid document is never written.
- The round-1/2 hand-written validators were replaced by it (`_session_problem` and `_sequential_row_problem` now
  delegate to the schema).
- Consequence (intended, fail closed): a malformed record of one mode now blocks every mode reading that file, until
  the learner moves the file aside (the message says so).

After the repair, Codex's reproductions print:
- `after: {'answered': 2, 'correct': 1, 'planned': 2, 'accuracy': 50.0} / removed review: {... 'answered': True, 'correct': False, 'withheld': 'removed', ...} / weak concepts: 1`;
- `missed review renders current key: False / labels revision: True`;
- `SessionError: ... malformed (pending_exposures[0] is missing kind) ... left untouched`. Codex's row also omits
  kind and context. The regression test uses a row that is complete except for `sitting: []`.

### Regression tests
- `tests/test_modes_repair3.py` (10):
  - SavedResults01:
    - Codex reproduction: scores, breakdowns and weak concepts are identical before and after removal;
    - revised answered and unanswered items are marked and keep scores;
    - the re-answer path never regrades;
    - mock review and missed list come from saved rows;
    - Codex's AST page_mock reproduction;
    - a structural guard: the mock results block and `_session_results` contain no live-bank access.
  - Schema03:
    - class-level fuzz: every leaf field of a real saved sessions file (in-progress session with an answer, shown
      items, pending rows) and of a real Sequential file (current item, log, pending row) is set in turn to an
      unhashable value; each must give `SessionError` with the file unchanged;
    - Codex reproduction (`sitting: []`: `_read_doc`, `score_session` and `flush_all_pending` all refuse);
    - unknown fields refused at top level and in records;
    - an invalid document is never written.
- `tests/test_web_modes.py` (+1): after the missed item is removed from the bank, the results page still shows 50%
  and the weak concept, marks the item, and does not show its content.
- Fails on the old behaviour, checked in a temporary copy with each fix disabled:
  - round-2 scoring/re-answer: 2 failures;
  - round-2 mock missed list / mock weakness: 3 failures;
  - round-2 validation (sitting unchecked, unknown fields allowed, no write check): 8 failures.
- Intended fixture change (no assertion changed): `test_test_sessions.test_mock_review_explains_every_option...`.
  Its synthetic mock rows now carry the shown fingerprint, objective and concept, as real
  `mock_exam.score_session` rows have since CDX5-01. Without a fingerprint the shown version is unknown and the
  review now (correctly) withholds the content.

### Results (fresh temp cwd)
- Core: `Ran 1177 tests in 1091.195s` / `OK (skipped=61)`.
- Web: `Ran 76 tests in 220.752s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 25 tests in 186.847s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical
  before and after".
  - The first browser run of this round failed 1 test (`test_modes.test_03`, `'in_progress' != 'abandoned'`). It ran
    while core and attainability loaded the machine. The failure screenshot shows the Abandon click registered but
    the page had not rerun yet. `wait_idle()` returned before the rerun started, so the test read the file too early.
    A direct service call abandons correctly. Fix (test synchronisation only, no assertion changed): wait for the
    post-abandon "Build session" button before reading the file. The run above came after that change.
- Attainability (28 objectives, both learners, `--out` scratchpad): `total 4618/4628 intended dimensions reached`;
  strong 2314/2314, improving 2304/2314 (unchanged).
- Round 2: core and attainability were stopped unfinished at the coordinator's request (the coordinator ran them on
  the round-2 code).
- Learner data: `sha256sum data/user/*` = 5bc5c31d... / aa06d385..., identical. Nothing committed.

## Repair round 4 (Codex audit `docs/completion/codex/modes4-result.md`: MODES3-01..03 VERIFIED-FIXED; 2 medium new)

Both findings were REPRODUCED first with Codex's prelude and code on the round-3 tree, with output identical to the
audit:
- MODES4-01 A: `document accepted: Q0035 / KeyError: 'concept_id' / history rows after error: 1`;
- MODES4-01 B: `malformed PBQ tasks accepted: [] / AttributeError: 'list' object has no attribute 'items'`;
- MODES4-02: `answer age days: 8 / key revealed now: True / answered item ledgered at finish: False / immediate
  repeat blocker: None`.

As the coordinator asked (the next Codex cycle is the last), the fix targets the CLASS of each finding.

### MODES4-02: every reveal is recorded before it is shown
- Root cause: the code assumed an answered item's exposure was its attempt. That fails whenever the key is revealed
  LATER than the answer.
- Reveal paths, found by searching for `ws.feedback`, `review_row` / `review_entry`, `show_feedback`,
  `show_review_row`, `show_pbq_result`, `mock_review` and `score_session`. Each now writes a reveal-time ledger row
  (context `reveal_*`) through the shared writer (`reveal_exposure` -> `evidence.record_exposures`, idempotent,
  never credit) BEFORE the key is returned or rendered:
  - fixed-form immediate feedback, MCQ and PBQ;
  - the re-answer path (an already-answered item shown again);
  - finish: `_end_exposures` now rows EVERY item's reveal, answered ones included, committed with the terminal
    state and recovered as in round 2;
  - EVERY later results view (`record_review_reveal`, one row per item per minute);
  - the mock results: the full review and "Review missed items" (`record_mock_reveal`, called before any review
    section);
  - Sequential Learning feedback.
- If the reveal cannot be recorded, nothing is revealed: the answer path raises (the answer itself stands), the
  results page shows "Results are withheld", and the mock reviews show an error and stop.
- An end-feedback session refuses the re-answer path (nothing is revealed before the end).
- Each row is stamped after the item's own answer, so the original answer keeps its eligibility. The tests assert
  this.
- Not changed: the existing Adaptive Quiz, Adaptive Session and PBQ Practice pages reveal in the same request as
  the answer (seconds later), so their attempt already marks the reveal. Study knowledge checks are not assessment
  items.
- Per-minute bucketing of repeated results views means the newest recorded reveal can be up to a minute earlier
  than the last view in that minute. That is permissive by under one minute against a 7-day rule (documented).

### MODES4-01: the schema is derived from the consumers, and processing is all-or-nothing
- Required wherever a consumer needs the field:
  - `CURRENT.concept_id` (progression);
  - `REMEDIATION` ids;
  - `correct_at_level` in 0..LEVEL_TARGET-1;
  - `shortfall` / `sampling_deviation` / `scope` now have exact shapes, where earlier they were free-form;
  - `RESP_PBQ.result` is checked by `_pbq_result_ok` / `_pbq_feedback_ok`, written from `show_pbq_result`: every
    field it reads, with types and ranges (score in 0..max, fraction in 0..1).
- Cross-field semantics (`_session_semantics` and the Sequential document checks):
  - item domain = the objective's domain; concept belongs to the objective; PBQ objectives valid and consistent;
  - item and attempt ids unique; items non-empty and no more than the count;
  - status and `ended_at` agree;
  - a saved MCQ verdict must equal the key of the version answered (when that version is current) and the answer
    must be within its options;
  - a PBQ response's score/max/fraction must equal its saved result's, and the result must belong to the item;
  - the Sequential current item belongs to its objective; complete only at the last level.
- All-or-nothing:
  - `answer_mcq` and `answer_pbq` build the response and validate the would-be state (`_ensure_valid_after`)
    BEFORE `record_attempt` / `record_pbq_attempt`;
  - `sequential_answer` dry-runs the pure progression update (`_apply_answer`) for both outcomes and validates the
    resulting document BEFORE recording;
  - the answer range and confidence are checked first.

After the repair, Codex's reproductions print: A, B `SessionError: ... malformed (1.1.current is missing
concept_id)` / `(custom_quiz: invalid response 1.result)` on load (no history row); MODES4-02 `answered item
ledgered at finish: True / immediate repeat blocker: revealed_repeat`.

### Regression tests
- `tests/test_modes_repair4.py` (12):
  - Reveal02, one test per reveal path:
    - Codex reproduction: an end-feedback answer 8 days old, revealed at finish; the immediate repeat is
      `revealed_repeat` while the original answer stays eligible;
    - a later results view is a new reveal;
    - immediate feedback and re-answer record reveals stamped after the answer;
    - end feedback reveals nothing until the end;
    - PBQ immediate;
    - Sequential feedback;
    - mock full review and missed list, via an AST-extracted `page_mock`: rows are recorded before display, the
      repeat is blocked, and a failing ledger withholds every review section;
    - a failed reveal write returns no feedback.
  - Schema01: both Codex reproductions refused before any history write with the file unchanged; an inconsistent
    saved verdict is refused.
  - ConsumerPropertyTests (the property test the coordinator asked for):
    - real saved documents: an in-progress session with MCQ and PBQ answers, shown items, a pending row, and a
      Sequential file with log and current item;
    - EVERY key at every depth, free-form sections included and no key skipped, is mutated to each of 11 invalid
      shapes (delete, None, [], {}, "", "x", -1, 10^6, True, 1.5, a bad date);
    - the real consumers then run: `load_session`, `open_showings`, `score_session`, the actual `show_review_row`
      and `show_pbq_result` renderers (AST-extracted, stub st), `next_item`, `answer_mcq`; `load_sequential`,
      `sequential_overview`, `sequential_next`, `sequential_answer`;
    - every case (more than 1,000) must end in `SessionError` with the history and session files byte-identical,
      or in a correct run. Any other exception fails the test.
- Fails on the old behaviour (a temporary copy with each fix disabled):
  - reveals removed: 6 failures;
  - finish rows only unanswered items: 1 failure;
  - schema holes restored: 2 failures;
  - schema holes restored with the Sequential cross-check also removed: 4 failures, including the property test
    (`('objectives', '1.1', 'current', 'concept_id') = <delete>: KeyError: 'concept_id'`). The first schema
    mutation still had that cross-check, which refused the Codex concept_id case (defence in depth).
  - That run exposed a gap in the property test itself: a session refused while its exposure was pending stopped the
    runner before later modes, so the PBQ renderer was never reached. The runner now drives each mode independently
    and asserts that the PBQ renderer ran more than 100 times. Re-checked: it passes on the real code and fails
    (`('sessions', 'custom_quiz', 'responses', '2', 'result', 'score') = <delete>: KeyError: 'score'`) with only
    the PBQ-result hole restored.
- Intended assertion changes, recorded per the rules (stricter; no threshold touched):
  - `test_modes_repair1.test_own_first_answers_stay_evidence`: "answered items need no row" was exactly the
    assumption MODES4-02 disproved. It now asserts that the answered item HAS reveal rows, all stamped at or after
    its answer, and that the answer stays eligible.
  - `test_web_modes` repair1/repair2 ledger checks: finish plus the results view are two reveals. They now compare
    the item set and assert both contexts (`*_review` and `reveal_*_review`).

### Results (fresh temp cwd)
- Core: `Ran 1189 tests in 2522.325s` / `OK (skipped=61)`. This is the final tree. An earlier run of the same
  product code (`Ran 1189 tests in 1619.358s` / `OK (skipped=61)`) used the property test before its runner fix,
  so it was rerun.
- Web: `Ran 76 tests in 218.016s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 25 tests in 190.289s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
  - The previous browser run failed 1 test (`test_modes.test_04`: `TypeError` from
    `assertIn(snippet(q.explanation), ...)`). `support.snippet` returns None for an explanation with no plain
    20-character run, and the new reveal rows changed which items are unseen, so such an item was picked. The test
    now uses the journey tests' pattern (skip None snippets, minimum 10) and checks the main explanation AND every
    option's explanation, requiring at least one. That is stricter; no product change.
- Attainability (28 objectives, both learners, `--out` scratchpad): `total 4618/4628 intended dimensions reached`;
  strong 2314/2314, improving 2304/2314 (unchanged).
- Learner data: `sha256sum data/user/*` = 5bc5c31d... / aa06d385..., identical before and after. Nothing committed.

## Repair round 5 (structural) — Codex `docs/completion/codex/modes5-result.md` + `docs/completion/modes/root-cause-reveal-and-schema.md`

Codex M5 verified the MODES4 reproductions but found MODES5-01 (medium: cached feedback re-rendered later without a
reveal exposure: fixed-form sessions, Sequential, Adaptive Session), MODES5-02 (low: the PBQ re-answer bypassed
deferred feedback and reveal accounting) and MODES5-03 (low: a `10**400` PBQ max passed the schema and raised
OverflowError in scoring). All three were REPRODUCED first with Codex's prelude and code, with output identical to
the audit:
- `cached feedback rendered: 1 / ledger ages days: [8] / immediate repeat blocker: None`;
- `reanswer returned solution: True created: False / ledger after reanswer: 0`;
- `document accepted: True / OverflowError: int too large to convert to float`.

Both classes had failed at least 3 call-site repairs, so this round implements the STRUCTURAL fixes from the
root-cause document instead of patching the instances.

### A. One reveal gate, the sole producer of displayable feedback
- New module `reveal_gate.py` (no Streamlit): `question_feedback`, `pbq_feedback`, `session_item_feedback`,
  `session_review`, `mock_review`. Each first records a reveal-time exposure through the existing ledger
  (`evidence.record_exposures`; minute-bucket idempotent; never credit), then returns the payload. If recording
  fails it raises and returns nothing (fail closed).
- `session_item_feedback` refuses deferred feedback before the end, and feedback for a version other than the one
  answered.
- Knowledge checks (never evidence) record nothing.
- Pages keep only REFERENCES in `st.session_state`, never a payload:
  - Study: `{chosen}`;
  - Adaptive Quiz / Spaced Review / Adaptive Session: `{chosen, attempt_id, ...}`;
  - PBQ Practice: `{responses}` (input, regraded by the gate);
  - fixed-form sessions: `{index}`;
  - Sequential: `{question_id, chosen, attempt_id, fingerprint, note}`;
  - mock: `ts.mock_display_record`, the compact mock record without PBQ solutions.
- Every render calls the gate through `web_app.revealed(...)`, which shows "Feedback withheld: <reason>" and nothing
  else on failure. So a re-render days later records that later reveal (MODES5-01).
- The service answer paths (`answer_mcq`, `answer_pbq` including the PBQ re-answer (MODES5-02), and
  `sequential_answer`) obtain feedback only from the gate. Their own `reveal_exposure` calls were removed.
- The mock's missed list is rendered by a renderer (`show_missed_row`) from gate output.
- `tests/test_reveal_gate.py` holds the structural guard: an AST scan of web_app.py. Outside the 4 renderers, a page
  may not:
  - read key/explanation fields (`correct_answer`, `option_explanations`, `selection_explanation`, `explanation`,
    `expected`, `solution`, `solution_labels`, `debrief`; adaptive `step`/`nxt` decision text and lesson concepts
    excepted);
  - call `ws.feedback`, `ts.score_session`, `ts.mock_review`, `ts.review_row`, `ts.review_entry`,
    `ts.reveal_exposure`, `ts.record_review_reveal` or `ts.record_mock_reveal`;
  - pass a renderer anything but a gate result (followed through loops);
  - store or `.update(...)` a gate or `mock_exam.score_session` / `pbq.grade` payload into page state. The named
    sanitizer `ts.mock_display_record` is exempt.

  A second test re-introduces each historical bypass (cached payload, direct `ws.feedback`, rendering non-gate
  data, a missed list from the bank, a review without the gate, a PBQ grade rendered or cached, an explanation key,
  an unsanitized mock result) and requires the scanner to report it. A third test requires that no src module
  except the gate produces feedback.

### B. Parse, bound, compute-then-commit, exhaustive property
- Parse: `_read_doc` refuses NaN/Infinity JSON constants (`parse_constant`), validates the whole document against
  the one schema, and returns a fresh, typed copy (`_normalized`: every point/score field a float). Consumers never
  receive the raw JSON objects.
- Bounds:
  - every number is finite and bounded (`_is_num`: within ±1e9 by default; PBQ score/max >= 0; fraction 0..1;
    huge ints are compared exactly, never converted);
  - every integer has explicit lower and upper bounds (`INT_LIMIT` = 2^53, counters 0..10^6, answers 1..10,
    counts 1..200);
  - strings are bounded (20,000; ids 200; times 64).
- Compute-then-commit: every answer path validates its would-be state, or dry-runs the progression, before the
  history write (rounds 4/5).
- `_boundary` wraps every public entry point of `test_sessions` (`PUBLIC_ENTRY_POINTS`) and of `reveal_gate`. Any
  exception other than a documented refusal (SessionError, history format error, OSError) becomes a SessionError.
  This is a safety net under the parser, not a substitute for it.
- Exhaustive property (`tests/test_modes_repair5.py`):
  - EVERY dict key and EVERY list index of real saved documents is mutated to 18 invalid shapes: delete, None,
    [], {}, "", "x", -1, 10^6, True, 1.5, a bad date, 10^400, NaN, +Infinity, -Infinity, 1e308, -1e308, and a
    25,000-character string;
  - the documents are a session with an answered PBQ and MCQ, shown items, another session with a pending row,
    and Sequential progress with a log and a current item;
  - the real consumers run, now including the gate's cached-feedback path (`session_item_feedback` plus the real
    `show_feedback` / `show_pbq_result` / `show_review_row` renderers), plus scoring, serving and answering, and
    Sequential next/answer;
  - each case must end in SessionError with history, sessions file, Sequential file and ledger byte-identical, or
    in a correct run;
  - it runs in forked workers with separate temp dirs (about 8 minutes instead of 46).

After the repair:
- MODES5-02: `SessionError: Feedback for this session comes at the end.`
- MODES5-03: `SessionError: ... malformed (custom_quiz: invalid response 1.max) ... left untouched`.
- MODES5-01: Codex's harness extracts `_session_in_progress` without the page's new gate helpers (NameError). With
  `gate`/`revealed` supplied and a reference in place of the cached payload, it prints `cached feedback rendered:
  1 / ledger ages days: [8, 0] / immediate repeat blocker: revealed_repeat`.

### Tests and intended changes
- New: `tests/test_reveal_gate.py` (9) and `tests/test_modes_repair5.py` (8, including the exhaustive property).
- Harness change (no assertion changed): the AST-extracted `page_mock` in test_modes_repair3/4 now receives the page's
  own dependencies (`revealed`, `show_missed_row`, `gate`).
- Intended assertion change: `test_modes_repair4.test_immediate_feedback_and_re_answer_record_reveals`. The re-answer
  now goes through the gate (one context per item, one row per minute), so the old `reveal_*_reanswer` context no
  longer exists. The test now requires a re-answer in a later minute to add a reveal row.
- Isolation fix (no assertion changed): `tests/test_web_app.py` patched only `HISTORY_PATH`. Its Adaptive Quiz pages
  now go through the gate, which writes reveal rows next to the mock/PBQ files. Those resolved to `data/user/`
  under the working directory (a temp cwd in every run here). There the rows leaked into a later test in the same
  process (`test_web_service.test_adaptive_queue_is_the_engine_order` failed once), and from the repo root they would
  have reached the real `data/user/`. The test now points all four data paths at its temp dir. After the change, a
  full web run wrote 0 files under its cwd.
- Fails on the old behaviour (temporary copy, each fix disabled):
  - fix B removed (unbounded / non-finite numbers, no NaN rejection, boundary only for one exception type): the
    exhaustive property (it independently found the 10^400 cases, `too large to convert to float`), the NaN test,
    the bounds test and the Codex case fail (4);
  - fix A removed (gate records nothing; the fixed-form page caches the payload): the AST scan, the Codex re-render
    case, all 4 per-page re-render checks and the fail-closed test fail (7).

### Results (fresh temp cwd)
- Core: `Ran 1209 tests in 2876.840s` / `OK (skipped=61)`.
- Web: `Ran 76 tests in 134.890s` / `OK (skipped=1)`, after the isolation fix. The run just before it gave
  `Ran 76 tests in 197.916s` / `FAILED (failures=1, skipped=1)`: the leak described above.
- Browser: `bash tools/run_e2e.sh`: `Ran 25 tests in 172.950s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
- Attainability (28 objectives, both learners, `--out` scratchpad): `total 4618/4628 intended dimensions reached`;
  strong 2314/2314, improving 2304/2314 (unchanged).
- Learner data: `sha256sum data/user/*` = 5bc5c31d... / aa06d385..., identical; `data/user/` still holds only those
  two files. Nothing committed.

## Repair round 6 (Codex `docs/completion/codex/modes6-result.md`, high effort: MODES5 verified; 3 medium + 3 low)

All six were REPRODUCED first with Codex's prelude and code on the round-5 tree, with output identical to the audit:
- MODES6-01: `saved correct / shown fingerprint / current fingerprint: True False True / evidence blocker: None /
  saved verdict / cached-page verdict: True False / retired item displayed: True`, and `draft selected:
  Q-AUDIT-DRAFT`;
- MODES6-02: `shared exposure map has item: False / adaptive selects same item: True / mock labels shown item unseen:
  True / other-mode evidence blocker: None`;
- MODES6-03: `gate review MCQs/PBQs: 87 0`;
- MODES6-04: `score_session returns key: True / session_review gate returns key: True`, and all 4 scanner examples
  `[]`;
- MODES6-05: `TypeError: 'int' object is not iterable` / `object of type 'int' has no len()`;
- MODES6-06: `...; nothing was written. / history rows: 1 / saved responses: 1 / ledger rows: 1`.

Files: `test_sessions.py`, `reveal_gate.py`, `web_app.py`, `mock_exam.py`, `web_service.py` (this worker's ownership).
evidence.py / mastery.py / readiness.py / learning.py / history.py were NOT edited (worker W-N, CYC7).

| Finding | Fix (applied uniformly; modes 5 and 6 included) |
|---|---|
| MODES6-01 | Adaptive Session keeps the version shown (`shown_fp`, set at first display) and re-checks the item before EVERY display and before recording, via the same `ts.current_problem` Sequential uses: eligibility (unreviewed / retired / removed: drafts are never served in Adaptive Mastery), version, spacing hold, and (MODES6-02) open in another mode. On a problem the page explains it and offers "Choose another question"; nothing is recorded. Its cached reference keeps `fingerprint` and `saved_correct`. A re-render goes through the gate with the shown version; if the item was revised, the feedback is withheld and the saved verdict shown ("[Wrong] (as recorded)"). Adaptive Quiz/Spaced Review keep the shown version the same way (a changed version is refused before recording). PBQ Practice keeps the PBQ version shown. |
| MODES6-02 | `test_sessions.open_showing_exposures(sessions_doc=None, sequential_doc=None)` is the function for W-N: pure when both documents are passed. It returns every item on screen in an open session: `{item_id, kind, shown_at, sitting, owner_attempt_id, context}`. `owner_attempt_id` (the fixed-form item's attempt id or Sequential's current attempt id) lets the evidence layer count the showing for every OTHER attempt while the learner's own first answer stays eligible. Selection on this side: mock assembly receives them as ledger-shaped rows (`open_showing_ledger_rows`, never written, never evidence); Adaptive Mastery does not serve an open item. The evidence-verdict part (an other-mode positive answer blocked) is W-N's, through the shared evidence function the coordinator will relay. |
| MODES6-03 | Mock forms store each PBQ's shown version (`content_fingerprint` = `pbq_fingerprint`). After submission the page keeps `ts.mock_display_record_with_inputs`: the compact record plus each PBQ's saved INPUT and shown version (references, no grade). `gate.mock_review` regrades the input only at the version shown and returns the PBQ rows with solutions and debrief; a revised or unknown version is withheld. |
| MODES6-04 | `score_session` and `ts.mock_review` now return VERDICT-ONLY references (`review_ref`: no key, explanation, options, prompt or PBQ solution). Display rows are built only in the gate (`content_row`, `review_entry`, `review_rows`). `gate.session_review` refuses an unfinished end-of-session-feedback session. `gate.question_feedback` requires the shown version for every assessment item. The AST scanner is symbol/attribute-based: any key-field NAME outside the renderers (catches `getattr`), any REFERENCE to a producer (catches aliases), renderer arguments gated only when EVERY binding is a gate result (catches overwrites), `.update` / `.setdefault` / `__setitem__` / `append` / `extend` on any state, `st.session_state.update` included. `scan_service` requires that test_sessions.py builds no displayable feedback. Codex's 4 bypass examples are regression subtests. |
| MODES6-05 | `web_service._exposure_safe_state` reduces a malformed in-progress mock to its identifiable showings before the exposure writer runs. Recovery then keeps the document (moved aside, byte-identical, as designed), records the identifiable exposures, and raises the handled `HistoryError`. |
| MODES6-06 | Every answer path builds its feedback in memory first (`gate.prepare_question` / `prepare_pbq`), then commits attempt, session and reveal. Every gate entry point builds before recording. The boundary counts this module's writes: an unexpected error says "nothing was written" only when that is true, and otherwise "some changes had already been saved" (`SessionError.wrote`). A reveal failure after the answer was saved says "Your answer was saved, but its feedback is withheld". Sequential's drop-then-refuse states that the item was set aside (`wrote=True`). |

After the repair, Codex's reproductions print:
- MODES6-02: the page path does not serve the open item;
- MODES6-03: `gate review MCQs/PBQs: 87 3`;
- MODES6-04: `score_session returns key: False`, and `session_review` is refused for the unfinished end session;
- MODES6-05: the handled path; Codex's harness forbids the documented move-aside write;
- MODES6-06: `...; nothing was written. / history rows: 0 / saved responses: 0 / ledger rows: 0`.

### Tests
- New `tests/test_modes_repair6.py` (16: one class per finding, Codex scenarios, real files). Adaptive Session is
  driven through the real AST-extracted `page_adaptive`.
- `tests/test_reveal_gate.py`: Codex's 4 scanner bypasses, plus the service-layer scan.
- Fails on the old behaviour, checked with each fix disabled in a temporary copy:
  - adaptive re-check / version: 5 failures;
  - open showings: 1;
  - mock PBQ regrade: 1;
  - verdict-only service and unfinished-review refusal: 2;
  - malformed-mock recovery: 3;
  - boundary ordering and message: 2.
- Intended test changes (the content producer moved to the gate by design; assertions unchanged unless noted):
  - tests that read review content from `ts.score_session` / `ts.mock_review` / `ts.review_row` now use
    `gate.session_review` / `gate.mock_review` / `gate.content_row`;
  - gate calls pass the shown version;
  - `test_modes_repair4.test_failed_reveal_write_returns_no_feedback` now requires the truthful
    `SessionError("...answer was saved...", wrote=True)` instead of a bare HistoryError (stricter);
  - the mock-review test also requires the PBQ row (MODES6-03);
  - the repair1 ledger check accepts the gate's own review-reveal row (set plus both contexts).

### Results (fresh temp cwd)
- Web: `Ran 76 tests in 184.861s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 25 tests in 189.613s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
- Module tests (test_test_sessions, test_modes_repair1-6, test_reveal_gate, test_mock_and_readiness,
  test_web_service): `Ran 159 tests in 2017.229s` / `OK`.
- An earlier module run that also included `test_cdx0_evidence` showed 14 failures (`inconsistent_record` blockers
  from `evidence.py`). That file was being changed by worker W-N (CYC7) during the 43-minute run. The same tests
  passed afterwards on the live tree, and with this round's `mock_exam` change reverted. That run also showed 1
  scanner finding in this round's own code (a status dict in `web_app._adaptive_problem` naming "explanation"); it was
  fixed by moving that status into `ts.open_elsewhere_problem`.
- The full core suite and attainability are run by the coordinator after both workers finish (not claimed here).
- Learner data: `sha256sum data/user/*` = 5bc5c31d... / aa06d385..., identical; `data/user/` holds only those two
  files. Nothing committed.
