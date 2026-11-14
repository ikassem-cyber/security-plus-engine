# Phase 3 — Remediation, content quality, verification: persistent checklist

Brief: Phase 3 prompt (2026-11-08). Sources: `docs/audit-phase2/gate5-findings.md` and gate reports.
Rules: no reset/clean/commit/push, no learner-record rewrite, no renumbering, no paid APIs. Learner data hashes in
`baseline-hashes.md`; question identity guard `tests/test_question_identity.py` (baseline JSON in this folder).

## Safety gate
- [x] Git: HEAD e2a0ca0, 152 status entries (151 Phase 1 + `docs/audit-phase2/`); nothing reset or discarded
- [x] Dependencies: stdlib only for core; `.venv-web` Streamlit 1.65.0 (no installs performed)
- [x] Tests at start: 644 OK (22 skipped); web 19 OK (Phase 2 baseline)
- [x] Hashes: learner data + 39 bank/curriculum files → `baseline-hashes.md`
- [x] Question identity baseline (2,611) + guard test
- [x] Audit probes preserved → `docs/audit-phase2/probes/` (61 files)
- [x] Defects confirmed: each High/Medium was reproduced in Phase 2 by the audit lead; each batch re-reproduces its
      defects as failing tests before fixing

## Batches
- [ ] B1 Learner-data integrity
- [ ] B2 Adaptive intelligence
- [ ] B3 Readiness validity
- [ ] B4 PBQ integrity
- [ ] B5 Reliability and UX
- [ ] B6 Reporting and coverage accuracy
- [ ] C1 Curriculum and factual verification
- [ ] C2 Assessment improvement
- [ ] C3 Expert-review preparation (human gate stays pending without a qualified reviewer)

## Evidence log
(entries appended per batch: changed files, defect → fix → test, review result, limitations)

### B1 — implemented 2026-11-08; independent review running
- Defects → fixes:
  - H1/G4 D1 CLI quiz lost updates → `history.append_record` (locked re-read, idempotent `attempt_id`) via
    `main.save_quiz_attempt`; records now carry `attempt_id`, `interface: "cli"`.
  - M7/G4 D3 `--pbq` lost attempts → histories validated before work; save via `ws.record_pbq_attempt(interface="cli")`.
  - CLI `--mock` saves → `ws.record_pbq_attempt` + `ws.append_mock_record` (locked, idempotent).
  - M8/G4 D4 entries not type-checked → `history.load_history` rejects non-list/non-object/invalid JSON/non-UTF-8
    (`HistoryFormatError`); web `HistoryError` subclasses it; `_read_json_list` reuses it (incl. OSError).
  - M9/G4 D5, G4 D9 tracebacks → `main.main()` wrapper (history error, PermissionError, EOF/Ctrl-C).
  - G1 D7 → CLI adaptive session catches ValueError/OSError on save and reload.
  - G1 D12 → `learning.utc_time` accepts `Z`; OverflowError → None.
  - One lock (`history.locked`) shared by CLI and web writers.
- Test safety: tests that patched `main.save_history` now patch `main.save_quiz_attempt` (`save_history` removed from
  `main` so a stale patch fails loudly). All suites now run from a temp cwd (relative data paths).
- Tests: `tests/test_b1_integrity.py` (11: 4-process concurrent appends, CLI-vs-web interleave, idempotent retry,
  malformed-file matrix × 6 modes × 3 files, PBQ validate-before-work, interrupt, Z/offset timestamps).
  Full 656 OK (22 skipped); web 19 OK.

### B2 — implemented 2026-11-08; independent review running
- H2 → `learning.due_review_queue` (most overdue first) + block of the last 4 questions attempted within 30 min.
- M3 → `prior_levels` (mastery before the answer) passed to `decide`; move_on needs advanced demonstrated before.
- M11 → `start()` priority: domain deficit vs target share (exam weight × (1 + recent miss rate), 30-day window),
  then at-risk, least-practised objective, stage, attempts; progress actions with no item left hand off to `start()`
  instead of drifting to related concepts (remediation still uses related concepts).
- G2 D6 → explanations state the scheduler's actual due time. G2 D5 → generation request keeps an offline fallback.
- Evidence (90-step all-objective sessions): balanced learner D1–D5 = 14/23/18/29/16% vs weights 12/22/18/28/20;
  weak-D3 learner gives D3 28%; confirm_transfer now occurs. `tests/test_b2_adaptive.py` (10). Full 666 OK; web 19 OK.

### B1/B2 review findings processed (2026-11-08)
- B1 review: H1, M7, D7, D9, D12 verified (255-record multi-process stress: no loss, no duplicates). Open findings fixed:
  directory/permission history paths (load_history wraps OSError; main() catches OSError), records missing
  concept_id, mock progress OSError left in place, Start refuses to overwrite an unreadable progress path,
  non-list mock `items`, mock result saved before PBQ attempts, clearer mid-quiz message. Reviewer matrices rerun:
  CLI 300 cases 0 tracebacks; web 468 cases 0 exceptions.
- B2 review: H2, M3, M11, D5, D6 verified; 18 categories + all modifiers reachable in sessions; scope holds (28
  objectives). Open findings fixed: breadth (`SourceChoice.unseen`; start() first pass = concepts with unseen items;
  progress hand-off when the item is seen) — 30-day run: concepts 61→174, non-review repeats 234/397→0/431;
  remediation keeps its teaching (no hand-off when decision.teach; no cross-concept lesson); relearn text uses prior
  level; truthful "most overdue of N not attempted in this sitting".
- Open concerns (documented, not fixed): weak-domain breadth is review-heavy; start() worst case ~5 s when every item
  is inside its 24 h cooldown; `generation_request` has no consumer yet.

### B3 — implemented; verification review running
- Readiness: first attempts count only when sure-correct; retention on fresh items of concepts sure-correct >= 7 days
  earlier; calibration on first attempts; mock gate = full-length (>= 90) validated mocks, last two qualifying on
  different days; PBQ gate = reviewed PBQs, valid fraction, non-sure first attempt scores 0; new
  `independent_concepts` gate (>= 30 supported); EXPERIMENTAL flag/note; "n/a" not "None%". No threshold lowered.
- Web: stale `mock-submit` flag always consumed (M6); start screen clears it.
- Tests: `tests/test_b3_readiness.py` (control reaches top verdict; 8 adversarial variants do not) + 2 web tests.

### B4 — implemented; review running
- M4: seeded per-attempt shuffle of match items/choices, multi-select choices, order items (<= 1 pre-placed);
  500-seed check: match monotone 6.4% (chance), multi top-k 5%.
- L2: `permitted_generalizations*` added to SECRET_KEYS.
- M5: `critical` flows (PBQ-0001 F09/F10/F11, data change documented); allowing one scores the task 0 with a note;
  validator requires critical flows to be expected deny. Over-permissive set 61% → 0; reference 10/10; partial credit
  kept for honest omissions.
- Mapping: 2.5-C11 → PBQ-0001 T2, 4.3-C18 → PBQ-0007 T1 (PBQ gaps 95 → 93). `tests/test_b4_pbq_integrity.py` (11).
- Totals: core 693 OK (24 skipped), web 21 OK.

### B5 — implemented; review pending
- G1 D5/D14: page uses `learning.utc_time` (same as the validator); far-future/overflowing `started_at` unresumable.
- G1 D13: progress keys must be canonical ASCII indexes.
- G4 D6/M10: past mock results listed from mock history on the Mock Exam page (survive refresh/restart).
- G4 D7: CLI mock persists after every command to `mock_cli_in_progress.json` (separate from the web file); resume
  offered; declining keeps the old sitting aside (`.abandoned-<ts>`, never deleted); removed only after the result is saved.
- G4 D11: a tab whose exam position was moved elsewhere shows a warning.
- G1 D10: `--adaptive-session` objective validated; `--limit` accepted. G1 D11: accurate blank-entry message.
- Suspected LaTeX rendering: `$` escaped in all Streamlit text calls and option labels (`web_app.md`).
- Tests: `tests/test_b5_reliability.py` (5) + 2 web tests.

## HANDOFF (2026-11-08, usage limit reached) — resume here
State: core 703 tests, 1 KNOWN FAILURE `tests.test_coverage_matrix.CoverageMatrixTests.test_levels` (asserts the old
label-based levels; B6 deliberately switched `coverage_matrix.concept_level` to measured demand — update that test's
fixtures to demand-classified prompts, do NOT revert). Learner data hashes unchanged (5bc5c31d…, aa06d385…).
Nothing committed or pushed. Always run tests from a temp cwd (relative data paths):
`T=$(mktemp -d); cd $T && PYTHONPATH=<repo>/src:<repo> python3 -m unittest discover -s <repo>/tests -t <repo> < /dev/null`
and web: `<repo>/.venv-web/bin/python -m unittest tests.test_web_app tests.test_web_phase1` (same cwd/env).

- B1 done + reviewed + verified. B2 done + reviewed; review findings fixed and verified (B3 reviewer).
- B3 done + reviewed; review findings fixed (mock-revealed items count as repeats via `readiness.mock_exposures`;
  odd-typed records ignored; stored item list must be full length; reviewed-PBQ/fraction validation in acronym
  evidence; CLI "n/a" + confident_mean; web EXPERIMENTAL warning; gate text names the 75%-unseen rule and UTC days).
  Tests: test_b3_readiness 12 OK. Not yet re-verified independently.
  Open concerns (documented): clock-manipulated timestamps can reorder "first" attempts; UTC-day boundary;
  `independent_concepts` uses learning_state (latest strong answer); first-attempt gates have no recency window
  (possible lock-out); sourcing/adaptive sessions do not know mock exposures.
- B4 done + reviewed; review findings NOT yet fixed (next step):
  D1 Medium: critical set too narrow — e.g. extra `allow internet mgmt_lan any` still 8/8. Plan: task field
     `critical_pairs` [[internet, user_lan|mgmt_lan|mail_server|db_server], [web_server|mail_relay, user_lan|mgmt_lan]];
     `_grade_rules` probes every non-"any" service for each pair (skip expected-allow test flows) via `evaluate_flow`;
     any allow → 0 with note; also mark F20 (internet→mail_relay ssh) and an internet→web_server rdp flow critical;
     fix `critical_rule` wording (web_server is screened, not internal); add validator + tests.
  C1: PBQ-0002 T2 labels ("Lines L01-L05 …") reveal T1's answers → relabel ("Activity from 203.0.113.45", …).
  C2: show `critical_rule` to learners (web caption / CLI line). C3: order shuffle — uniform, reject identity only
     (the "<=1 pre-placed" rule is a reverse cue); change test to a statistical fixed-point check.
  C4: order feedback shows raw ids → map to labels (web_app ~593, exam_cli ~111). C5: disclose match chance credit.
- B5 implemented (tests test_b5_reliability 5 OK + 2 web); independent review NOT yet run.
- B6 implemented (assessment_demand.py heuristic; demand-based coverage levels: applied+deep 307/718, scenario
  diversity gap 411, 382 scenario-labelled recall items; content_audit counts not_recorded as unreviewed → 4
  objectives complete_unreviewed; backlog uses demand: foundational 163, hard 577, PBQ 93). Needs: fix test_levels,
  tests for assessment_demand (calibration examples), CLAUDE.md count fix (2,611 questions), phase1-checklist
  sourcing-order doc fix, independent review.
- C1–C3 not started. C3 human/SME gate must stay PENDING without a genuine qualified reviewer.

### Resumed after usage reset (2026-11-08)
- Fixed known failure: `test_coverage_matrix.test_levels` rewritten for measured demand (adds the B6 case: two
  scenario-labelled recall items stay "basic").
- B4 review findings fixed: `pbq.critical_pair_breaches` (probes every concrete service for `critical_pairs`, skips
  required flows) + validator (pairs known; reference opens none); F20 and new F36 critical; corrected `critical_rule`
  text, now shown before submission (web warning, CLI note); PBQ-0002 T2 labels no longer list T1's lines; uniform
  order shuffle (rejects only identity); order feedback shows labels; scoring note discloses match chance credit.
  `tests/test_b4_pbq_integrity.py` 15 OK (11 single-extra-exposure rules and deny-then-broad-allow now score 0).
- B6 completed: `tests/test_assessment_demand.py` (19 calibration items); CLAUDE.md count 2,611; phase1-checklist
  sourcing order corrected. Known classifier miss: Q2226 ("A messaging service must ...") measured recall —
  actor list lacks "service"; to fix after the B6 review confusion matrix.
- Full suites: core 707 OK (26 skipped) before these additions; web 23 OK; learner data unchanged.
- Combined review (B3 fixes, B4 fixes, B5, B6) running.
- C1 started: objective mapping re-verified offline (TSV hash matches recorded; 797 items match the transcription
  1:1 in text and per-objective counts; 0 mappings to unknown or out-of-objective concepts; 85 items without direct
  concepts are all grouping headings covered via children). 580 unverified definitions risk-scored
  (`docs/phase3/c1/definition-risk.json`: 14 high, 56 medium, 510 low); 40-item stratified sample
  (`definition-sample.json`) under primary-source verification by a read-only research reviewer (running).
- C2 started: 8 defective items revised and STAGED (`docs/phase3/c2/revisions-r1.json`; IDs/keys unchanged), under
  independent review. Knowledge-check previews: 35 paraphrase pairs recorded as OPEN (`kc-preview-pairs.json`;
  auto-generated distractors rejected as unsafe; 9 application-demand assessments are top priority).
- C3: `tools/expert_review_package.py` → `docs/phase3/c3/review-package.{md,csv}` (124 items; section C added after
  C1); `tests/test_expert_review_package.py`. Human gate PENDING (no qualified reviewer available).
- C2-R1 applied: independent AI review approved all 8 (5 approve, 3 minor edits — applied). Post-review: Q2028 key
  shortened (objective-level longest-option cue guard tripped at 31.7% > 30%). question_type kept "scenario" for the 5
  recall items (lesson-module schema + type-based mastery mapping) → OPEN DECISION D-1 for the user: re-type recall
  items (changes which mastery dimension historical attempts on them feed) vs keep labels and rely on measured
  demand in reports. Core 712 OK (26 skipped); learner data unchanged.

### Final pass (2026-11-08)
- Combined review (B3 fixes, B4 fixes, B5, B6) findings fixed: readiness application gate and acronym "applied" use
  measured demand; list-typed ids ignored; duplicate-item mocks never qualify; PBQ-0001 F37/F38/F39 + 5 more critical
  pairs, `critical_pairs` hidden, rule text corrected, validator order, web "Your order"; B5 false multi-tab warning,
  lesson `$`, odd mock records, CLI mock interrupt message, resume re-ask; classifier error patterns; coverage
  report header.
- C1 applied: 7 corrections, 18 verified definitions upgraded with fetched primary sources (`docs/phase3/c1/`);
  2026 documents confirmed (addendum in docs/source-verification-2026-11-07.md).
- Final verification (independent AI) confirmed all; its new findings (BEST-fits regression, CALC false positives,
  dropped quotes, unguarded upgrade list, `any` pairs, doc text) fixed with tests; not re-reviewed.
- Final: core 718 OK (28 skipped), web 25 OK; learner data unchanged; nothing committed or pushed.
- Report: `docs/phase3/final-report.md`. Open decision D-1; open KC previews; human gate PENDING.
