# Phase 1 (adaptive mastery engine) — persistent milestone checklist

Started 2026-11-07. Update this file at the end of every milestone. Status: [x] done and gated, [~] partial,
[ ] not started. "Gated" = relevant tests pass + independent read-only review findings addressed + docs updated.

## Baseline (recorded before any Phase 1 change)
- Git: branch `wip/phase2-recovery-2026-11-05`, HEAD `e2a0ca0` (protected), 116 uncommitted paths from earlier
  QA work (preserved; nothing committed or pushed).
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests` → 532 OK, 13 skipped (12 Streamlit-only, 1 needs
  the official PDF). Web: `.venv-web/bin/python -m unittest tests.test_web_app` → 10 OK.
- Learner data (never read; hash only): `data/user/progress.json` 5bc5c31d…57ec,
  `data/user/study_history.json` aa06d385…750a. No pbq/mock history files exist yet.
- Inventory: 2,611 questions (assessment: 20 foundational, 93 easy, 1,629 medium, 147 hard; knowledge checks:
  692 foundational, 30 easy); 28 objectives; 719 blueprint concepts (718 taught — 4.1-C01 is a reserved
  historical ID); 797 official items = 797 transcription rows; 327 acronym rows = 327 transcription rows.
  Transcriptions are agent-made from the official v5.0 PDF (checksum recorded); the PDF re-extraction test is
  skipped because the PDF is not in the repo, so the counts are consistent but not re-verified here.
- Known debt carried forward (status to be re-verified per milestone, not assumed): ~580 lesson definitions with
  `definition_basis: official_term_only` (no primary source); 34 acronym rows ambiguous (22) or unresolved (12);
  hard-bank shortfall (136 of 150 target; thin objectives 4.9, 1.1, 4.7, 5.6, 2.1, 3.4, 4.2); no SME review.

## Milestones
- [x] A — Repository audit, architecture plan, dependency map (this file + `docs/phase1-architecture.md`)
- [x] B — Coverage matrix by difficulty tier/MCQ/PBQ + multidimensional mastery model (derived, no migration)
- [x] C — Adaptive decision engine: 18 categories, history-aware modifiers, explanations, configurable policy
- [x] D — Adaptive question sourcing: validated bank first, similarity/exposure aware, generation trigger + offline fallback
- [x] E — Optional provider-independent generation (disabled by default; no paid calls without opt-in)
- [x] F — MCQ/PBQ outcomes feeding mastery and sourcing (PBQ subskills)
- [x] G — Streamlit learner experience (adaptive session, PBQ, mock, readiness, review)
- [x] H — Independent validation, learner simulations, handoff (last fix round not re-reviewed; see log)

## Milestone log
(append one entry per milestone: date, what was delivered, tests, review findings, remaining defects)

### 2026-11-07 — A (gated)
Baseline recorded above; architecture plan and dependency map in `docs/phase1-architecture.md`. No behaviour change.

### 2026-11-07 — B, C, D implemented; independent reviews pending
- B: `coverage_matrix.py` + `tools/coverage_matrix.py` → `docs/coverage-matrix.{json,md}`; `mastery.py` +
  `data/mastery_policy_v1.json` (derived from history; no migration). Findings: 718 concepts / 797 items, levels
  basic 3, applied 573, deep 142; 576 concepts without a hard item (candidates); 612 without an easy/foundational
  assessment item (knowledge checks cover all 718); 95 PBQ-family concepts without a PBQ; 0 missing per-option
  explanations; 658 terse summary explanations (advisory); 580 `official_term_only` definitions (debt confirmed).
- C: `adaptive_policy.py` + `data/adaptive_policy_v1.json` + `docs/adaptive-policy.md` (18 categories + modifiers).
- D: `sourcing.py` (bank unseen → relaxed similarity → cooled-down → cache → generation request if enabled → nearest
  tier → related concept → provisional draft last). [Order corrected 2026-11-08 per Phase 2 audit; the code was
  always in this order.]
- Tests: 562 OK, 13 skipped (new: test_coverage_matrix, test_mastery, test_adaptive_policy, test_sourcing).
- Next: apply review findings for B and C/D; then E (provider-independent generation, disabled by default).

### 2026-11-07 — B, C, D gated after independent review and verification
- Review B (mastery/coverage): 8 confirmed defects (guess restoring demonstrated, decay from first answer, single-miss
  calibration, PBQ confidence/regression/ordering, PBQ IDs bypassing compatibility, malformed records, O(n^2) retention,
  naive `now`) + design issues (unreachable thresholds, retention without prior success, signals never clearing,
  levels without scenario diversity). All fixed; verification pass found 3 residual PBQ issues + retention decay +
  docstring/deep-rule mismatch — fixed and regression-tested.
- Review C/D: 9 confirmed defects (timestamp parsing, similarity filter starving the pool, drafts before cache,
  provisional items counted by mastery, move_on not moving, inventory after concept switch, off-by-one thresholds,
  wrong relearn dimension, missing prompts) — all fixed; verification found 1 minor (untimed sightings) — fixed.
- Resulting levels: concepts basic 62, applied 526, deep 130 (stricter: applied needs >= 2 distinct applied scenarios).
- Tests: 575 OK before E; E adds tests/test_generation.py.
- Known limits: foundational/advanced "demonstrated" needs 1 question (sparse bank; weaker evidence); thresholds are
  unvalidated heuristics; similarity is lexical; misconception "confident_errors" signals do not expire.

### 2026-11-07 — E implemented; independent review pending
- `generation.py`: disabled by default; config outside repo ($SPE_GENERATION_CONFIG or ~/.config/...); no provider
  bundled (plug-in "module:factory"; key from env var named in config; credentials in config rejected); session/day
  limits, per-concept cooldown, usage counted before the call, wall-clock timeout, bounded retries; mechanical
  validation (schema, alignment, difficulty claims, duplicates, cues) → `generated_unreviewed`; `mark_reviewed` →
  `generated_reviewed` (practice-eligible, always provisional, excluded from mastery/readiness).

### 2026-11-07 — E gated after independent review and verification
- Review E: 9 confirmed defects (string "false" enabling generation, sourcing request missing objective_id, malformed
  output raising, provider load failures raising, usage file reset on corruption, retries not charged, abandoned
  threads on timeout, generated attempts counted by learning_state, provisional/unreviewed items counted by
  readiness) + security concerns (arbitrary provider import from an unchecked config, key leakage in errors, weak
  credential check, prompt injection, unlocked relative-path writes). All fixed; verification found 4 minor issues
  (list-shaped usage/config files, None output reason, case-insensitive reviewer check, unlocked cache writes) — fixed.
- Documented limitations: one hung provider thread can delay process exit (its result is discarded); fcntl locking is
  POSIX-only (Linux/WSL target); no real provider is bundled.
- Deliberate behaviour changes (documented, tested): `learning.learning_state` skips "G-" and provisional attempts;
  `readiness.mcq_evidence` counts only validated questions. Known inconsistency to resolve in F/G: readiness
  `concepts_supported` (from learning_state) and `acronym_evidence` still include older attempts on unreviewed bank
  items, which carry no `provisional` flag.
- Tests: 588 OK, 13 skipped; web 10 OK. Learner-data hashes unchanged; no files added to data/user/.

### 2026-11-07 — F gated after independent review and verification
- Implemented: optional `provisional`/`source`/`adaptive_decision`/`session_id` on NEW attempt records only
  (`history.ATTEMPT_EXTRAS`); `adaptive_session.py` (start/after_answer/after_pbq); PBQ task→concept map
  `data/pbq_subskills.json` + `mastery.pbq_concept_fractions`; CLI `--adaptive-session`; readiness uses
  `readiness.validated_attempts` for mcq evidence, learning_state and acronym evidence (inconsistency resolved).
- Review F: 7 confirmed defects (future-dated record, related-concept objective leakage, after_pbq not wired, wrong
  interrupt message, any non-number ended the CLI session, unlocked CLI saves, misplaced test guard) — all fixed and
  verified. Verification minors fixed: CLI timestamp now the session clock, `interface="cli"`, stable per-step CLI
  attempt_id, after_pbq reports the weakest concept when none has a question.

### 2026-11-07 — G implemented, reviewed, defects fixed
- Pages: Adaptive Session, PBQ Practice, Mock Exam (persisted, resumable, timed), Readiness; UI tests
  `tests/test_web_phase1.py`.
- Review G (read-only, AppTest probes): 8 confirmed defects, all fixed with regression tests:
  D1 mock PBQ answer not restored / wiped on re-save; D2 blank PBQ saved and recorded as "sure" evidence (now
  unanswered; mock PBQ evidence only with the learner's own confidence); D3 MCQ choice lost without Save, confidence
  not restored (auto-kept on navigation, restored); D4 corrupt history files crashed pages (clear errors; non-object
  entries rejected; malformed mock records ignored); D5 unresumable `mock_in_progress.json` silently overwritten or
  crashing (renamed to `*.corrupt-<ts>`, warning, never overwritten); D6 repeat mocks reported as unseen
  (`assemble_form(mock_history=...)`); D7 PBQ selection reset on page switch; D8 silent Submit without confirmation.
- Open UX concerns (not defects, not fixed): timer only refreshes on interaction (an expired exam auto-submits on the
  next interaction); mock result not reopenable after refresh; mock MCQ answers are not mastery evidence while mock
  PBQs are (deliberate: mock MCQs are exam simulation, PBQs have no other practice record) — documented here; one
  shared in-progress file (two tabs overwrite each other); thin match/numeric PBQ debrief.

### 2026-11-07 — H implemented (simulations); independent review in progress
- `tools/simulate_learners.py` → `docs/learner-simulations.md`; `tests/test_simulations.py` (8 profiles, no-loop
  check, reproducibility, interrupted session persisted through web_service with a retried save, provisional
  inflation with a validated control); `tests/test_phase1_persistence.py`.
- Defects found BY the simulations and fixed (bounded, tested):
  1. `adaptive_session.start` served due reviews of the concept it was told to exclude, and reviews pre-empted all new
     work; missed items fall due after 10 minutes, so a struggling learner ping-ponged between two missed questions
     (uneven profile: 36 of 40 steps). Now excluded concepts are skipped and reviews alternate with new material,
     falling back to a review only when nothing new is available.
  2. `mastery._level` measured the 12 h spread only over each question's FIRST sure-correct answer, so a learner who
     answered all of a concept's 2–3 items correctly on day 1 and again on day 2 could never demonstrate application.
     The spread is now measured over all sure-correct answers to the N distinct questions (still >= N distinct, still
     sure-correct only; guesses and provisional records never count).
- Observed limitations (documented, not fixed): with objective "All", a weak area absorbs the session and a strong
  area is not revisited within 40 steps; many 4.5 concepts have few items per tier, so most next steps come from the
  fallback tier (inventory modifier on most steps); the "confident_errors" modifier also fires on a repeated wrong
  option with unsure confidence (as documented in the policy).
- Tests: 638 OK, 22 skipped (Streamlit cases skip outside `.venv-web`); `.venv-web` web suites 19 OK.
  Learner-data hashes unchanged; no new files in data/user/.

### 2026-11-07 — H independent review processed
- Review H (read-only; G fixes + H): 6 confirmed defects, all fixed with regression tests:
  1. unresumable mock progress structures still crashed the page (validator now checks item shape, form keys,
     response/confidence/flag keys and values; any structural exception counts as unresumable);
  2. corrupt copies could overwrite each other within one second (microsecond + uuid name, os.link never
     overwrites, a race returns None);
  3. blank PBQ graded/saved on PBQ Practice and CLI (`pbq.is_blank_response`; never graded or saved);
  4. CLI `--mock` drew unreviewed questions and ignored earlier mocks (validated only; `mock_history` passed);
  5. spacing change allowed a memorised re-answer after a miss to supply the spread (threshold now established only
     at a prefix where >= N distinct items' LATEST attempt is sure-correct; once established the reviewed at_risk
     contract is unchanged);
  6. after_pbq concept mismatch when nothing is available.
  Concerns also fixed: alternation uses the latest timestamp, not file order; the submit confirmation counts a complete
  unsaved current answer as answered; CLI adaptive save errors are caught.
- Concerns left open (documented): a saved mock answer cannot be cleared; `_read_json_list` does not catch OSError;
  readiness counts short (10-item) mocks toward the mock gate; PBQ evidence has no review-status filter (all 7 PBQs are
  reviewed today); CLI `--pbq`/`--mock` saves are unlocked; some simulation assertions are near-structural (the
  meaningful ones: provisional inflation + mixed-history equality, forgetting, fails_hard, duplicate retry, disk
  recompute); the interrupted-session test does not resume mid-sitting from a crash between decide and save.
- Tests: 643 OK, 22 skipped; `.venv-web` web suites 19 OK. Learner-data hashes unchanged; no new files in data/user/.
- Verification of these fixes (read-only, 643 OK / web 19 OK): all 6 verified; 4 further edge cases in hand-edited or
  older progress files confirmed and fixed with tests (overflowing duration/started_at, item without `unseen`,
  non-string PBQ values crashing widget restore, blank PBQ in a resumed file scored as answered — now unanswered in
  `mock_exam.score_session`); minors fixed: link OSError leaves the file in place with a clear error, the
  load/move-aside runs under the file lock, CLI adaptive reload errors are caught. This last round was NOT re-reviewed
  independently. Remaining minors: O(n^2) worst case in the mastery prefix check (0.3 s at 2,000 rows on one
  concept; typical histories ~1 ms); a miss with exactly the same timestamp as the latest sure-correct answer is not
  at_risk; CLI mock PBQ evidence lacks the web's explicit confidence filter (unreachable today).
- Final tests: 644 OK, 22 skipped; web suites 19 OK. Learner-data hashes unchanged; no new files in data/user/.

## Next (resume here)
Phase 1 milestones A–H are implemented and reviewed (AI-agent review, not SME). Before a next audit: (1) optional
independent re-review of the final fix round (mock-progress validator, `score_session` blank PBQ, CLI reload);
(2) the open concerns listed in the G and H log entries; (3) content debt in `docs/content-backlog.md` (priority
4.6, 4.5, 4.3, 2.4); (4) user decision on committing — nothing has been committed or pushed. Commands:
`PYTHONPATH=src python3 -m unittest discover -s tests`; `.venv-web/bin/python -m unittest tests.test_web_app
tests.test_web_phase1`; `PYTHONPATH=src python3 tools/simulate_learners.py`.
