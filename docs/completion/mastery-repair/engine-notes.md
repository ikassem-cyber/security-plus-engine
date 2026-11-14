# Mastery repair — engine notes (policy v5 and readiness fixes, 2026-11-08)

Implementation agent: Claude Code. AI-agent work, **not** SME or human verification. Design:
`docs/completion/mastery-repair/design.md`. Readiness findings: `docs/completion/mastery-repair/review-readiness.md`.

## 1. Mastery policy v5 (`mastery.py`, `data/mastery_policy_v1.json`)

### What changed
- **Reviewed evidence levels.** `mastery.load_evidence_levels()` reads the optional
  `src/security_plus_engine/data/evidence_levels.json`:
  `{"policy", "items": {qid: {"level", "reviewer", "batch", ...}}, "concepts": {cid: {"advanced_applicable", "reviewer", "reason", ...}}}`.
  `dimension_for(q, policy, evidence_levels=None)` returns the item's reviewed level when `use_evidence_levels` is on
  and the item has one; otherwise the v4 label mapping (`dimension_of`, now also `label_dimension()`).
  `dimension_basis()` says which was used. All callers (adaptive session, adaptive policy, reachability, tests)
  go through `dimension_for`, so they agree. The file does not exist yet (the coordinator creates it). Until it
  does, every item uses the fallback.
- **Validation** (`question_bank.validate_evidence_levels`, run by `load_question_bank` for the bundled bank or an
  explicit `evidence_levels_path`). These are errors: an unknown question or concept ID, an invalid level, a
  retired item, a knowledge check, a missing reviewer, batch or reason, and a non-boolean `advanced_applicable`.
  Extra keys are allowed, for example a reason for a disagreement. The bank fails to load on any error.
- **PBQ core evidence** (`pbq_core_evidence`). For each concept mapped to its tasks in `data/pbq_subskills.json`,
  the FIRST attempt on a reviewed PBQ supplies at most ONE item (its PBQ ID) per dimension. The score is computed
  from `task_scores` over those tasks:
  - score ≥ `pbq_demonstrated_fraction` (0.8) with confidence "sure" counts as a sure-correct item;
  - score < `pbq_emerging_fraction` (0.5) counts as a miss;
  - any other result counts as nothing.

  The PBQ counts for **application** always. It counts for **advanced** only if the PBQ difficulty is `hard` (scored
  over all mapped tasks), or if a mapped task is `rule_table`/`order` with ≥ 6 points (scored over those tasks
  only). These things never count: later attempts, attempts without task scores, the whole-PBQ fraction, and
  unreviewed PBQs.
- **Intended levels.** Every concept intends foundational, understanding and application. It intends advanced
  only when `advanced_applicable` is true. If the flag is false or missing, advanced is not intended.
  `reachability()` now adds these fields:
  - per concept: `intended_dimensions`, `advanced_applicable`, `complete` (every intended dimension reachable) and
    `incomplete_dimensions`;
  - per dimension: `intended`, `not_applicable`, `mcq_items`, `pbq_items` and `fallback_items`.

  `concept_mastery` output adds `intended_dimensions`, `intended_complete`, `intended_demonstrated` and a per-dimension
  `intended` flag. `intended_summary()` feeds `tools/acceptance_matrix.py` (summary key `mastery_intended`).

### Rules kept (no threshold lowered)
- A dimension needs ≥ 2 distinct reviewed items, with their first sure-correct answers spaced ≥ 12 h apart.
- The FR-01 fresh-evidence at_risk rule still applies.
- Foundational is still implied by a demonstrated higher dimension.
- Guesses, unsure answers and unknown confidence never count.
- Retired, unreviewed, provisional and generated items never count.
- The retention, PBQ-dimension and calibration rules are unchanged.

`policy_v4` (and `policy_v3`, `policy_v2`, `previous_policy`, now with both v5 flags false) reproduces the earlier
policies.

### UI, readiness, reports
- `web_app.dimension_text` shows "Not expected for this concept (reviewed)" for an advanced dimension reviewed as
  not applicable. It never shows "Cannot be demonstrated yet" there.
- The Objective Mastery detail table adds a "bank covers intended levels" column.
- An unreviewed flag still shows the bank gap.
- Readiness and progress do not use the mastery stage or advanced, so they needed no v5 change.
- `docs/adaptive-policy.md` was regenerated with `tools/adaptive_policy_doc.py`.
- `docs/content-backlog.*` was regenerated with `tools/content_backlog.py`, because PBQ evidence changes the
  reachability counts.
- `docs/completion/acceptance-coverage.*` was **not** regenerated. Those files are coordinator-owned; run
  `PYTHONPATH=src python3 tools/acceptance_matrix.py`.

### Live bank now (no `evidence_levels.json` yet; 718 concepts; 2,999 reviewed items, all on label fallback)
| dimension | v4 reachable | v5 reachable | concepts with a PBQ item |
|---|---|---|---|
| foundational | 677 | 707 | — |
| understanding | 50 | 50 | 0 |
| application | 646 | 700 | 542 |
| advanced | 40 | 142 | (not intended until flags exist) |

- Concepts that cannot reach any core dimension: 41 → 11 when v5 was introduced. Content batches that were being
  installed at the same time then cut this to 4. The count is now pinned to `docs/content-backlog.json`, not to a
  literal.
- Concepts that can reach every intended level (F/U/A): 45. Understanding is the bottleneck until reviewed levels
  exist.

### Compatibility: histories need no migration (confirmed)
Mastery is derived from history on every read (`concept_mastery`). No level, stage or policy version is written to
any history file, and the engine never reads one back. So existing histories are reinterpreted on the next read:
- An answer counts for its item's reviewed level instead of its label.
- A first PBQ attempt with task scores can add one application/advanced item, or one miss.
- Adaptive decisions already logged keep the category they were made under.

v4 → v5 is **not** only more conservative:
- A dimension can become demonstrated where v4 said emerging. Example: a PBQ plus one MCQ, or an item moved into the
  dimension by its reviewed level.
- A dimension can become at_risk because of a failed first PBQ attempt.
- A demonstrated v4 dimension can drop if a reviewer moves its items to another level.

## 2. Readiness fixes (`readiness.py`, `exam_cli.show_readiness`, `web_app.page_readiness`)
| Finding | Fix |
|---|---|
| RM-01 | Mock freshness is recomputed at `started_at` from study, PBQ and earlier mock history. A mock is rejected (`not_fresh`) if > 20% of its MCQs were seen in the previous 14 days or < 72 MCQs were never seen. `unseen_percent` is the recomputed score on never-seen MCQs. |
| RM-02 | New gate `mock_domain_floor`: each domain ≥ 80% on each counted mock. Domains with < 8 items on a form are pooled over the counted mocks. Computed from the items. |
| RM-03 | Mocks count only if ≤ 30 days old (`stale` otherwise), and the newest must be ≤ 14 days old. First attempts, calibration and retention use only the last 60 days. Older first attempts still make an item "seen" (`stale_first_attempts`). PBQ first attempts also use only the last 60 days. |
| RM-04 | ≥ 3 counted mocks on ≥ 2 days, mean ≥ 85%, each ≥ 80% overall and ≥ 75% on never-seen items. |
| RM-05 | ≥ 8 PBQ first attempts from ≥ 6 competencies; the sure-weighted mean must be ≥ 85%. |
| RM-06 | A PBQ served in a mock has its first attempt in the mock (the mock item's points/max). A later practice attempt is a repeat. |
| RM-07 | The top verdict is `bank_targets_met_external_criteria_not_verified`. The report has `scope`, `not_measured` (protocol criteria 5 and 6) and `counts`. The CLI and the Readiness page print the scope note, the unmeasured criteria, the qualifying fresh mocks n/3 and the domains covered. Still EXPERIMENTAL. |
| RM-08 | New gate `difficulty_mix`: medium/hard ≥ 40% of first attempts at ≥ 75% confident accuracy, and ≥ 10 hard first attempts at ≥ 70%. `by_difficulty` is reported. |
| RM-09 | `guess_heavy` flags (does not reject) a mock where > 15% of correct MCQs were guesses. |
| RM-10 | A mock is rejected (`over_time_or_untimed`) if it is untimed or over 90 min + 1 min. |
| RM-11 | Percentages are recomputed from `items[].points/max`. A mock is rejected (`summary_mismatch`) if its stored overall percent or MCQ correctness disagrees. |
| RM-12 | `readiness()` drops retired items itself, so the CLI and the web give the same result. |

Tests:
- `tests/test_readiness_rm.py`: one test per finding (P-probes from the review).
- `tests/test_b3_readiness.py`: the control learner was strengthened to meet the protocol targets: 3 fresh timed
  mocks, 8 varied PBQs at 90%, and the hardest items per concept. Its assertions are unchanged, apart from the
  renamed verdict constant and a 3-mock same-day case.

## 9. Codex audit CX-1..CX-4, CX-6, CX-7 (mastery policy v6, 2026-11-08)

Implementation agent: Claude Code (AI-agent work; not SME/human verification). Regression tests:
`tests/test_codex_fixes.py`. Each was checked to FAIL on a temp copy of the repository with the root-cause fixes
reverted (21 of 32 tests failed there, every finding covered) and to pass on the live tree. Policy v6 is recorded in
`data/mastery_policy_v1.json`; `policy_v5` reproduces v5. History files are never modified.

### CX-1 PBQ whole-task credit (high) - REPRODUCED
- Reproduction: PBQ-0073 T1 answered with every item right except F2 scores 11/12 (`task_scores` T1 = [4.5833, 5]);
  under v5 every concept mapped to T1 in `pbq_subskills.json` (16, incl. 2.2-C04 whose own subitem F2 was wrong and
  2.2-C16 Bluetooth that no subitem tests) got a sure-correct application item. Test
  `test_reproduction_task_score_credited_every_mapped_concept_under_v5`, `test_pbq_0073_wrong_f2_never_credits_its_concept`.
- Root cause: the evidence unit was the task score; attempts recorded no per-subitem correctness.
- Fix: `pbq.subitem_results` -> new attempts store `item_results` {task: {subitem: bool}} (match items, multi-select
  choices, order steps, numeric fields, rule-table flows; voided when incomplete/over-selected/critical failure).
  Engine reads the reviewed map from **`src/security_plus_engine/data/pbq_subitems.json`** (exact coordinator shape
  `{"items": {pbq: {task: {subitem: {"concepts": [...], "level": "application"|"advanced"}}}}}`; empty concepts =
  unmapped); `mastery.validate_subitem_map` validates it (the staged reviewed file validates with 0 errors, 1,789
  mapped subitems). Evidence (core dimensions AND the pbq dimension) only from mapped subitems at their level; no map /
  no `item_results` = no concept evidence. Task map kept for remediation and v5 reproduction. Documented in
  `docs/pbq-framework.md`.
- Tests: `CX1PbqSubitemEvidenceTests` (8 + 2 validity checks).

### CX-2 spacing exhaustion and start() bypass (high) - REPRODUCED (both parts)
- Reproduction: two items of a concept/dimension first answered sure-correct one minute apart stay `emerging` under v5
  even after a sure-correct answer 9 days later; `start()` returned the held item from its second pass
  (`test_start_second_pass_never_serves_a_held_item`; the existing test `test_hold_never_traps...` asserted the bypass).
- Root cause: spacing used each item's FIRST sure-correct time only; the hold was checked only when `fresh_only`.
- Fix: a later sure-correct answer counts as spaced evidence when >= retention_gap_days (7) after that item's previous
  exposure (any attempt, provisional included, or mock/ledger showing); thresholds unchanged (2 different items,
  12 h). One shared hold `mastery.spacing_holds` (unseen items only) enforced in both start() passes, after_answer
  (remediation included), after_pbq, CLI quizzes/review/module assessments and web queues
  (`mastery.filter_spacing_holds`). Intended test changes: `test_hold_never_traps...` (now: never served before the
  spacing, served after), `test_repeats_of_one_item...` (delayed retrieval on day 19 now re-establishes the pair; a
  quick-repeat control stays emerging), web/1.3 queue order tests (filtered order). `_met_at_some_prefix` makes the
  check linear (the 10,000-row test now ~0.2 s).
- Tests: `CX2SpacingTests` (6).

### CX-3 content versions and retired items (high) - REPRODUCED
- Reproduction: an attempt on Q1194's old key (same ID and index) kept full credit; retired items counted in mastery.
- Fix: `evidence.content_fingerprint` (stem, options, key text) recorded on new attempts; ledger
  `data/content_revisions.json` (25 rows, generated by `tools/seed_content_revisions.py` from APPLIED batches whose
  key text changed; 18 invalidate incl. Q1194, the 8 contradictions-batch items and 3 consistency2 items; 7 legacy
  length-cue edits and Q1204 do not; judgements are the engine agent's, NOT reviewed; revised_at = batch file mtime,
  conservative). `evidence.evidence_blocker` (provisional, unreviewed, retired, superseded_version) is used by mastery,
  spacing holds and readiness, so blocked attempts are exposure only. A test fails when an applied batch changes a key
  without a ledger row. Intended test change: `test_historical_attempts_keep_counting...` (v5 reproduction kept).
- Tests: `CX3ContentVersionTests` (6).

### CX-4 exposure dropped with eligibility (high) - REPRODUCED
- Reproduction: a provisional attempt revealing an item, then a validated sure-correct attempt, counted as an unseen
  first attempt in readiness.
- Fix: `evidence.exposure_times` from every attempt/mock/ledger row; readiness `mcq_evidence`, mastery spacing,
  `sourcing.choose(exposures=)`, adaptive start/after_answer (`exposures=`, wired in CLI and web) and mock assembly use it.
- Tests: `CX4ExposureTests` (3).

### CX-6 heuristic vs reviewed levels (medium) - REPRODUCED
- Fix: one accessor `evidence.cognitive_level` (reviewed level, else flagged `label_fallback`) behind
  `mastery.dimension_for`; claims of applied coverage/readiness use `evidence.applied_claim_level` (same reviewed
  level; a label fallback is capped by the text heuristic so labels alone never pass the application gate, keeping
  review A1/B6). Readiness reports `mcq.cognitive_level_basis`; coverage matrix reports `level_basis` /
  `cognitive_level_basis`; acceptance matrix `reviewed_by_level` / `reviewed_item_level_basis`.
- Tests: `CX6CognitiveLevelTests` (3).

### CX-7 abandoned mocks leave no trail (medium) - REPRODUCED
- Fix: exposure ledger `exposure_ledger.json` in the data dir (locked, idempotent on exposure_id); written by
  `web_service.save_mock_progress` (shown + answered items, CLI and web), by the CLI keep-aside archive and when an
  unresumable progress file is set aside. Read by readiness (unseen tracking + mock freshness), mock assembly and
  adaptive selection. No credit is ever given from it.
- Tests: `CX7ExposureLedgerTests` (3).

### Reachability and the PBQ change (`synthetic_full_levels` helper, every reviewed item levelled by its label)
| rule | complete concepts | application reachable (via PBQ) | advanced reachable (via PBQ) | no core dimension |
|---|---|---|---|---|
| v5 task map | 90 | 714 (542) | 213 (179) | 0 |
| v6, no subitem map installed | 50 | 693 (0) | 135 (0) | 2 |
| v6, staged reviewed subitem map | 87 | 712 (508) | 194 (152) | 0 |
With the staged evidence levels instead (read only): v5 709 complete, v6 without map 700, v6 with the reviewed map 707.
Until `data/pbq_subitems.json` is installed, PBQs give no concept evidence (conservative).

### Not reproduced / open
- Final core run: `Ran 1019 tests` / `FAILED (failures=6, errors=1, skipped=47)`. All 7 also fail on the pre-change
  baseline or on the reverted copy with the current content (content-driven by concurrent batches): hard_bank
  batches, workflow near-copies, content_independence 3.3, BidirectionalDifficulty (item count), Under/Overconfident
  scenarios, SpacedSecondItem (a new CID3 item). Web: `Ran 61 tests` OK. Browser: `Ran 19 tests` OK, data/user unchanged.
- Pending: the coordinator installs `data/pbq_subitems.json` and `data/evidence_levels.json`.

## 10. Real reviewed levels installed: 14 failing tests, verifier follow-ups (2026-11-08)

Implementation agent: Claude Code (AI-agent work; not SME/human verification). After the coordinator installed
`data/evidence_levels.json` and `data/pbq_subitems.json`, 14 core tests failed. Each was reproduced from a temp cwd.
No engine defect was found among them: every failure was a fixture that assumed label-derived levels or specific
items, an intended v6 consequence, or a content issue. Fixtures now pick items by reviewed level, so they still test
the same behaviour.

### Per-test causes and changes
| test | cause | change |
|---|---|---|
| final_learner BidirectionalDifficulty | CID3 4.8-C04 now has 5 medium items over 3 reviewed levels | CID3 = first concept (4.8-C04 first) with 1 easy, 3 medium of one reviewed level, 2 advanced hard; items() orders by level; review test uses CID3's objective; "no unseen hard" uses all hard items |
| final_learner SpacedSecondItem | concept has unseen items of other dimensions, which the engine may serve first | pool restricted to the dimension under test |
| final_learner EvidenceEdge (exposed by new CID3) | asserted "application" by label | uses dimension_for(m1) |
| final_learner Underconfident | guess_streak depended on a lucky 3-guess run in the seeded trace | every per-concept 3-guess run must teach; plus a direct always-guess run |
| final_learner ImprovingLearner | see weakened assertion 1 | |
| acceptance AtRisk real-bank repro | Q0036 is now reviewed understanding | first real application pair (Q0036/Q3163 first) |
| b1 concurrent quiz save | Q0770 is application like Q0769 -> correctly held (CX-2) | second item = reviewed live assessment of another concept |
| b2 confirm_transfer/move_on, relearn | label-picked "hard"/"medium scenario" items not advanced/application | picked by dimension_for |
| b3 application gate | CX-6 (intended): reviewed level used as is | recall items must also be reviewed below application; count asserted |
| web_br PolicyVersionWording (2) | 1.1-C01's next item is another dimension, so no hold message | first objective whose session reaches the hold (1.1 first) |
| hard_bank batches | Q2519 etc. revised by mastery-repair batches | divergence allowed for applied revisions in docs/completion/**/revisions-*.json whose review file records an approving verdict for that item; exact after-values; chains resolved; regression test with fake batches |
| web_br readiness unreachable (web suite) | 718/718 reachable, so the page rightly shows no gap; asserted before the skip | asserts no gap claim, then checks the wording with a patched synthetic unreachable concept |
| e2e test_17 Objective Mastery (browser) | 4.5-C01 is now reachable | asserts the gap text for a live unreachable dimension if one exists, otherwise that the 4.5-C01 row claims no gap |
| content_independence 3.3, workflow near-copy | content (reported, not edited) | none |

### Weakened assertions (intended change: v6 on the installed reviewed levels)
1. `ImprovingLearnerTests.test_evidence_rises_roughly_monotonically`: `counts[-1] >= 0.75*max(counts)` and
   `counts[-1] > counts[0]` on demonstrated levels became the same checks on established levels (demonstrated +
   at_risk). Reason: run is [0,0,2,4,0,0] demonstrated. Day 4 misses put both established concepts at_risk. FR-01
   correctly keeps 4.5-C16 application at_risk: Q2316 was missed on day 1, so its day-4 sure-correct answer is not fresh.
   The demonstrated-trend check (`sum(second half) > sum(first half)`) and the at_risk-explained check are unchanged.
   For the same reason, `staged[-1] > staged[0]` (staged run [0,0,1,2,0,0]) now counts concepts with a stage OR a core
   dimension at_risk.
2. `UnderconfidentLearnerTests` guess_streak: the "appears in this seeded trace" check became "every 3-guess run in
   the trace teaches, plus a deterministic always-guess run must show it". This is stricter about the rule, but no
   longer requires the seed to produce such a run.

### Verifier follow-ups (review-codex-fixes.md)
- CX-2 residual: the web Readiness stage counts, Objective Mastery and Today pages now call `web_service.concept_mastery`
  / `study_plan.build_plan(exposures=ws.exposure_map())`. These pass the same mock and ledger exposures as the adaptive
  engine. Tests: `CX2DisplayExposureTests` (Q0025/Q1045 with a ledger showing on day 6: the display gives emerging,
  the same as the engine; the plain call gives demonstrated). `mastery_v2.compare_with_v1` (inactive) is unchanged.
- CX-6 residual: the acronym "applied" gate now feeds readiness through `acronym_entries`, so it uses
  `evidence.applied_claim_level`. Result: 323/327 meet. DoS, ECDSA, OVAL and TOU drop to gap_recall_only, because their
  only heuristic-"applied" items (Q1326, Q2330, Q2274, Q1193) are reviewed understanding. Content debt: these need a
  reviewed application item. Reports were regenerated.
- content_revisions: `tools/seed_content_revisions.py` now applies `data/content_revisions_overrides.json`, which
  has 7 reviewed entries. Overrides replace the seeded judgement, keep it as `seeded_judgement`, and add rows for
  stem-only revisions. Ledger: 29 rows, 18 invalidating. Test: `test_reviewed_overrides_are_applied_to_the_ledger`.

### Content issues reported (not edited)
- `curriculum/objective_3_3.json`, 3.3-C11 example "Employees' home addresses are seen only by HR." overlaps Q2081 by
  0.75. Proposed: "Staff salary records are visible only to the payroll team." (overlap 0.00 with Q2081/Q2082).
- Q2040 (knowledge check, 3.2-C10) has Jaccard 0.55 with assessment Q1989. Proposed prompt: "An IDS sensor only receives
  duplicated frames, so it can alert on an attack but cannot drop the packets. How is it deployed?" (0.07/0.13 vs
  Q1989, 0.05/0.12 vs Q1990; no "tap" cue in the stem).
- Acronyms DoS, ECDSA, OVAL and TOU each need a reviewed application-level assessment.

### Results
- Core suite: `Ran 1017 tests`, `FAILED (failures=2, skipped=46)`. Both remaining failures are the reported content
  issues (content_independence 3.3 and the workflow near-copy).
- Web suite: `Ran 61 tests`, `OK (skipped=1)`. The skip is the existing "no unreachable concept left" case.
- Browser: `Ran 19 tests`, `OK`; data/user unchanged.
- CLAUDE.md still says 327/327 acronym rows meet the gate. The figure is now 323 (not edited here).

## 11. Attainability through the real engine (2026-11-08)

Implementation agent: Claude Code (AI-agent work; simulated behaviour, not learning outcomes). Report:
`docs/completion/mastery-repair/attainability.md` / `.json` (tool `tools/attainability_sim.py`); old-code baseline
`attainability-before-fix.json`.
- Question: can an honest learner, studying one objective at 2 sittings/day x 20 questions with the real
  `adaptive_session` (review queue and spacing hold included), demonstrate every intended dimension of every concept?
- Before: strong learner 2314/2314; improving learner (15% misses on day 1, falling to 0 by day 10) 2272/2314 in 30
  days. All 42 misses had one STRUCTURAL cause. After a miss on item A, sibling B is answered sure-correct, and A's
  review then gives A its first sure-correct < 12 h after B's. The v6 rescue (a sure-correct answer >= 7 days after
  the item's previous exposure) never came, because `start()`'s second pass re-served both seen items as extra
  practice every 1-5 days.
- Fix: `adaptive_session._rescue_guard`, applied in `start()`'s second pass only. Due reviews are unchanged and no
  threshold changed. Regression tests: `tests/test_attainability.py` (`DelayedRetrievalRescueTests`; the reduced
  `AttainabilityTests` run of 1.1, 4.2 and 4.9 in about 100 s).
- After: see attainability.md (every intended dimension reached by both variants).
- Rejected alternative: holding an unseen sibling while a just-missed item is pending. It was faster (day 20 vs
  25), but it removed the teach-then-different-item remediation step that `test_b2_adaptive` and
  `RepeatedFailureTests` require. This is an open decision.
- `tests/test_final_learner_scenarios.ImprovingLearnerTests` adds four continuation sittings at the ramp's final
  90% accuracy and asserts that demonstrated > 0 and above the six-day peak. The six-day run itself ends with 0
  demonstrated: its day-4 levels turn at_risk after misses on days 5-6.

### 11.1 Intended assertion changes from the final-audit fixes (policy v7, 2026-11-08; details in section 12)
None weakens a mastery threshold. Each one follows from FA-03 (a sure-correct answer within retention_gap_days of a
previous exposure of the same item is exposure only) or from the policy version bump.
| test | change | reason |
|---|---|---|
| test_mastery PolicyV2Tests, test_mastery_v5 PolicyFileTests, test_acceptance_review_fixes AtRiskClearingTests (policy record) | `policy_version` 6 -> 7 | FA-02/FA-03 bump; `policy_v6` reproduces v6 |
| test_mastery calibration explanation; test_mastery_v5 / test_acceptance_review_fixes generated-doc checks | "policy v6" -> "policy v7" | text follows `policy_version` |
| test_mastery `test_demonstrated_needs_two_spaced...` (regained) | the old sequence, where M1 is re-answered 2.9 d after it was revealed, is now asserted **at_risk**. The "a different item clears" case now uses M1 first answered 10 d earlier | FA-03. This is stricter: the old fixture cleared at_risk through a revealed repeat |
| test_mastery_v5 `test_fresh_evidence_rule_kept` | U1 re-answered 59 h after it was revealed is now asserted **at_risk**. The clearing case uses U1 first answered 9 d earlier | FA-03 (stricter) |
| test_acceptance_review_fixes `test_different_reviewed_item_of_the_dimension_clears` | M3 (never seen) is unchanged. M1 is now answered first 9 d earlier, and a new assertion says that M1 re-answered 71 h after it was revealed stays at_risk | FA-03 (stricter) |
| test_acceptance_review_fixes `test_v4_is_only_more_conservative_than_v3` | compares v3 with the **policy_v4 reproduction**, not with the live policy | the test's subject is v4. Live v7 adds FA-03, which can also give none/emerging; that rule has its own property test (`FA03...test_v7_is_only_more_conservative_than_v6`) |
| test_simulations `ProvisionalInflationTests` | "mixing provisional records changes nothing" is asserted under the **policy_v6 reproduction** (unchanged equality). Under v7 the new assertions are: every level is <= the real-only level, and every evidence row is a validated attempt | the fake records reuse real IDs, so each provisional attempt revealed that item's key. Under FA-03 this can only LOWER levels, never inflate them. The audit asked for this explicitly ("a provisional reveal") |

## 12. Final release audit FA-02..FA-05 (mastery policy v7, 2026-11-08)

Implementation agent: Claude Code. This is AI-agent work, not SME or human verification. Regression tests are in
`tests/test_final_audit_fixes.py` (19 tests). Each FA-02/FA-03 test also runs under the `policy_v6` reproduction
and shows the audit's behaviour there. With each fix disabled (mutation run), the tests fail: FA-02 6/7, FA-03 6/7,
FA-04 2/2. The FA-05 tests fail 2/3 on the pre-fix selection code (temp copy). Policy file: `policy_version` 7, new
flags `pbq_subitem_omission_never_positive` and `evidence_excludes_revealed_repeats` (with notes), and a
`policy_v6` record. Both flags are set false in every older reproduction record. History files are never modified;
existing histories are reinterpreted on read.

### FA-02 (high): omission rewarded as PBQ evidence. REPRODUCED
- Reproduction: PBQ-0007 `{"T2": ["ticket"]}`, "sure". T2 scores 0/3, `item_results` T2 has cvss True and waf True.
  With one sure-correct 4.3-C17 application MCQ 3 days earlier, application was **demonstrated** (v6) and is
  **emerging** under v7.
- Root cause: `mastery.pbq_subitem_results` treated every subitem marked correct as positive evidence. For a
  should-not-select choice or a deny-expected flow, "correct" only means "left alone".
- Fix (the simplest, most conservative option):
  - New helper `pbq.omission_subitems(pbq)`: multi-select choices outside the solution, and rule-table flows
    expected deny.
  - Under v7 such a subitem is **never positive**. It is left out when right, and it is still a miss when wrong
    (distractor selected, flow allowed).
  - A positive subitem marked right inside a task whose `task_scores` score is 0 (select-everything,
    allow-everything / deny-everything with no critical breach, a Kendall-0 order) is also left out. Only a task
    with a score > 0 counts as a genuine attempt.
  - Wrong positive subitems remain misses, so a blank task is still a miss for its mapped concepts, as before.
  - Numeric and match items left blank were already false.
  - The same rule applies in `reachability` (`_concept_subitem_levels`), in the PBQ dimension and in remediation
    fractions (`after_pbq` passes the PBQ).
- Exposure: 656 mapped omission subitems (224 multi-select, 432 rule-table deny flows) over 173 concepts. Static
  reachability is unchanged: 718/718 complete, fallback_items 0. PBQ items counted: application 772 -> 742,
  advanced 188 -> 180.

### FA-03 (medium): an answer just after its own reveal counted. REPRODUCED
- Reproduction: Q2593 wrong, Q2593 sure-correct 1 min later, Q3140 sure-correct 13 h later. This gave
  **demonstrated** under v6 and gives **emerging** under v7, with only Q3140 as evidence.
- Fix: `mastery.revealed_repeat_rule`. In `concept_mastery`, a sure-correct answer that comes less than
  retention_gap_days (7) after a previous exposure of the same item is dropped from **all** evidence: core
  dimensions, retention, calibration and the first-strong time.
  - What counts as a previous exposure: any attempt (provisional included), a mock showing or a ledger row.
  - The engine cannot tell what was revealed, so it conservatively treats every exposure as revealing.
  - The dropped answer neither adds evidence nor replaces the item's earlier evidence. Misses always count. First
    exposures are unaffected.
  - Misconception signals still see the answer, because they are not evidence.
  - `spacing_holds` ignores revealed repeats.
  - Property test: over 300 random histories, v7 is never above v6 on any core or retention level.
- Attainability, first full run (both learners, 28 objectives, 30 days):
  - strong 2314/2314 (by day 12);
  - improving **2280/2314**.
  - Structural cause of the 34 misses: once an objective's unseen items ran out, seen items were re-served
    almost daily. This happened through start()'s second pass for **at_risk** dimensions (the guard covered only
    none/emerging) and through the after_answer follow-up, which falls back to the concept's seen item when
    start(exclude=concept) finds nothing.
  - Under FA-03 every such re-answer restarts the 7-day gap, so the missed item could never count. Trace:
    4.2-C10 understanding, Q4451 re-served on 20 of 26 days.
- Fix of that cause. The rule was not relaxed and no threshold changed.
  - `_rescue_guard` under v7 guards a seen item of any **not demonstrated** dimension (at_risk included) that was
    shown less than 7 d ago, whether or not the item already has evidence.
  - `after_answer` no longer serves such a guarded seen item as its follow-up. It hands over to start().
  - Due reviews are untouched.
- Attainability after the fix (`attainability.md/.json` regenerated): strong **2314/2314** (all by day 12, 0
  no-item steps), improving **2304/2314** in 30 days (37 no-servable-item steps over 27,131, each now with the
  FA-05 reason). Before v7 the result was 2314/2314 for both, but some of that rested on revealed repeats.
- Remaining misses: 10, all emerging with "2+ sure-correct items but spacing not met". They are 2-item dimensions
  where BOTH items were missed.
  - Their only countable answers are review-queue answers >= 7 d after the previous exposure. Example: 4.8-C03
    Q0389 and Q5634 counted on day 20 21:18 and day 21 09:00, 11.7 h apart (< 12 h). The next review cycle is
    14 days later, past day 30.
  - So this is a time window, not a structural gap. Re-run of the 6 affected objectives (1.2, 1.4, 3.1, 3.2, 4.6
    and 4.8) with `--days 50`, improving learner: **645/645** reached, all by day 35 (31-35). Nothing is
    unattainable.

### FA-04 (low): majority-guess mocks qualified. REPRODUCED
- `readiness.mock_evidence` now rejects a mock with reason `guess_majority` when more than
  `THRESHOLDS["mock_max_guess_share"]` = **50%** of its answered MCQs are marked "guess". It reports `guess_share`.
- RM-09 `guess_heavy` (> 15% of correct MCQs were guesses) still only flags.
- All-"unsure" mocks are deliberately not rejected: unsure-but-correct is weaker evidence, not a guess. This is
  an open decision.
- Tests: an all-guess mock is rejected, a 40%-guess mock still qualifies and is flagged, and three all-guess mocks
  give 0 qualifying mocks and no top verdict.

### FA-05 (low): unexplained empty step. REPRODUCED (code + test)
- `start()` now retries sourcing without each held or guarded item it skips, so one guarded item no longer hides
  the concept's other servable items.
- When nothing at all is servable and something was skipped for spacing, start() returns
  `Step("none", decision={"reason": "spacing_hold", "held_items", "release_at"})` with the explanation
  "all remaining items are held for spacing until <earliest release>". The release time is the hold's first
  sure-correct time + 12 h, or the guard's last showing + 7 d (`held.release_at` / `guarded.release_at`).
- The CLI and web already print `step.explanation`.

### Docs
- `docs/adaptive-policy.md` was regenerated (`tools/adaptive_policy_doc.py`: a v7 section).
- `docs/pbq-framework.md` has a v7 note.
- Committed reports were regenerated with `tools/regenerate_reports.sh`: content backlog, coverage matrix (stale
  after FA-01's levels install), content status and acronym coverage.
- `docs/completion/mastery-repair/attainability.md/.json` was regenerated for v7.

### Results (final, from a fresh temp cwd)
- Core: `python3 -m unittest discover -s <repo>/tests -t <repo>` gave `Ran 1044 tests in 857.022s` / `OK (skipped=46)`.
- Web: `.venv-web/bin/python -m unittest discover ... -p 'test_web*.py'` gave `Ran 61 tests in 94.300s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh` gave `Ran 19 tests in 125.754s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
- Not done here: the CX ledger rows still marked IN PROGRESS, and `docs/completion/acceptance-coverage.*`, which is
  coordinator-owned. Nothing was committed.

## 13. Codex cycle-0 audit CDX0-02, CDX0-05..CDX0-08: one shared eligibility verdict (2026-11-09)

Source: `docs/completion/codex/cycle0-fa-result.md` (verdict FAIL). Root cause: each consumer decided evidence
eligibility on its own. Every finding was REPRODUCED first with the Codex code (pre-fix output identical to the audit:
`CDX0-02: demonstrated demonstrated`, `CDX0-08: none demonstrated`, `CDX0-05: 8 90.0 <top>`, `CDX0-06: 0/100
demonstrated`, `CDX0-07: 270 3 <top>`). After the fix: `emerging attempted`, no row, `0 None not_yet`, `weak` /
`no_evidence`, `270 0 insufficient_evidence`.

### The shared rule
`evidence.attempt_verdict(item, attempt, kind=mcq|pbq, use=status|evidence|first_attempt, ...)` returns
`(eligible_as_evidence, blocker_reason, counts_as_exposure)`. Blockers: no_timestamp, future, unknown_item,
provisional, unreviewed, retired, superseded_version (status); revealed_repeat (use "evidence": a POSITIVE result
< retention_gap_days after a previous showing of the same item; misses always count); prior_exposure (use
"first_attempt": any earlier showing in any mode); stale (before `window_start`). `evidence.all_exposures` merges
study, PBQ, mock and ledger showings. Consumers routed through it:
- mastery MCQ dimensions and `spacing_holds` (use "evidence"); PBQ attempts now also count as PBQ exposures;
- mastery PBQ dimension (status for every attempt, CDX0-08; revealed-repeat rows are kept flagged `blocked` so the
  true first attempt stays first but never counts as strong/best) and PBQ core subitem / v5 task evidence (CDX0-02);
- readiness `mcq_evidence` (first_attempt + window), `validated_attempts` (evidence when exposures are given; the
  independent_concepts gate), `pbq_evidence` (first_attempt over study+PBQ+mock+ledger showings; a mock PBQ is judged
  at its sitting start, so the sitting's own ledger rows are not prior; CDX0-05), `acronym_evidence` (evidence +
  RM-03 window; PBQ scores from pbq_evidence; CDX0-06), `mock_evidence` (status per item for the version answered:
  sitting time + recorded `content_fingerprint`; rejected `item_<blocker>`, `ineligible_items`; CDX0-07).
- `mock_exam.score_session` now records each MCQ row's `content_fingerprint` (additive field).
- CLI/web pages call these engine functions (readiness with the exposure ledger, concept_mastery with
  `exposure_map`), so they inherit the rule; no page decides eligibility itself.
- Legacy convention kept inside the verdict (`unknown="no_review_info"`, PBQ dimension only): a PBQ ID outside the
  bundle carries no review information (as `unreviewed_pbq_ids`). Under policy v6+ such a PBQ yields no score anyway.

### Tests
`tests/test_cdx0_evidence.py`: one Codex-reproduction test per finding (all fail on the pre-fix copy: 6 failures,
plus errors for tests that use new API) with passing controls, and a cross-consumer consistency test (12 random
synthetic worlds: unreviewed/retired/superseded items, provisional attempts, ledger rows, reviewed/unreviewed/retired
PBQs) asserting that MCQ mastery, PBQ core, PBQ dimension, readiness unseen/stale, readiness PBQ, acronym, supporting
attempts and mock item rejection all equal the verdict. Mutation check: breaking acronym, PBQ core or readiness PBQ
routing makes it fail.

### Intended assertion changes
None. No assertion was changed or weakened; no threshold was touched. (Three test_mastery tests first failed because
unknown PBQ IDs were blocked; resolved by the documented legacy convention above, not by editing the tests.)

### Results (fresh temp cwd)
- Core: `Ran 1057 tests in 795.565s` / `OK (skipped=46)`.
- Web: `Ran 61 tests in 125.639s` / `OK (skipped=1)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 19 tests in 149.492s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical".
- Attainability (`tools/attainability_sim.py --jobs 12 --out <scratch>`, all 28 objectives, both learners):
  strong 2314/2314, improving 2304/2314 (4618/4628): identical per-objective reached counts to the committed report;
  no drop, so serving was not changed. The committed attainability report was not regenerated (unchanged numbers).

## 14. Codex cycle-1 audit CDX1-06..CDX1-09: remaining bypasses of attempt_verdict (2026-11-09)

Source: `docs/completion/codex/cycle1-result.md` (CDX1-01..05 = the five CDX0 fixes, VERIFIED-FIXED). All four new
findings were REPRODUCED with the Codex code before the fix (output identical: `revealed_repeat {... total 1}`,
`{} preview_inactive retained 8`, `superseded_version {'PBQ-0001': 90.0}`, `40 40 40`). After: retained absent;
v2 state absent; `superseded_version {}`; `40 1 1`.

- CDX1-06 (readiness.py `mcq_evidence`): a sure-correct answer seeds `concept_strong` (retention credit for a later
  fresh item) only when `attempt_verdict(use="evidence")` accepts it, so a revealed-repeat correction seeds nothing.
- CDX1-07 (mastery_v2.py `_eligible`): replaced the private review/provisional check by `attempt_verdict(use=
  "status")` (`concept_states(..., exposures=, revisions=)`); retired, superseded, unreviewed and provisional answers
  are never v2 evidence. v2 keeps its documented repeat design (repeats count but are not "fresh"); ledger showings
  now also end freshness. (use "evidence" was tried first: it broke test_mastery_v2's documented "learning" state
  for mock-revealed items, so it was not adopted; no assertion edited.) `web_app.page_objective_mastery` passes the ledger
  exposures. v2 stays `preview_inactive` (nothing else reads it).
- CDX1-08 (evidence.py): the verdict uses the moment the item was SHOWN (`shown_at` argument or the record's own
  `shown_at`, which `pbq_mock_attempts` sets to the sitting start) for the content-version check as well as for
  exposure; the submission timestamp is still used for the RM-03 window.
- CDX1-09 (low): `evidence.unique_attempts` drops exact duplicates of an earlier row's (item id, timestamp[, PBQ
  mode]); applied in concept_mastery (MCQ and PBQ), mcq_evidence, validated_attempts, acronym_evidence,
  pbq_evidence and mastery_v2. The review scheduler (`learning.learning_state`) is not changed by it.

### Codebase sweep (other eligibility logic)
Searched src for review-status, provisional, retired and evidence_blocker checks on ATTEMPTS. Routed:
- `progress.build_report`: "supported" now counts only answers `attempt_verdict(use="evidence")` accepts, via a new
  optional `learning_state(..., evidence_ok=)` (every attempt still shapes the review schedule; default None =
  unchanged behaviour for scheduling callers);
- `adaptive_session` recent-attempt context and `study_plan` remediation misses: `attempt_verdict(use="status")`.
Left as is (not evidence): item serving/selection filters (sourcing, schedulable_questions, assessment pools), the
30-day practice-share counter in adaptive_session (exposure/coverage balance), exam_cli's provisional notice,
reachability (static content, no attempts).

### Tests
`tests/test_cdx0_evidence.py`: CDX106/CDX107/CDX108/CDX109 classes (reproduction + control; all four reproductions
fail on the pre-cycle-1 copy), and SweepProgressReportTests (retired answers never make progress "supported";
fails on the pre-cycle-1 copy). The cross-consumer consistency test now also covers readiness retention seeding
(with a planted revealed correction per world), mock-served PBQ conversion (with a PBQ revised during its sitting),
the v2 preview, and imported duplicate rows. Mutation check: reverting the retention-seed filter or the v2 routing
fails it.

### Intended assertion changes
None; no threshold touched.

### Results (fresh temp cwd)
- Core: `Ran 1064 tests in 1010.188s` / `OK (skipped=46)`.
- Web: `Ran 61 tests in 128.506s` / `OK (skipped=1)`.
- Browser: `Ran 19 tests in 157.494s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (all 28 objectives, both learners): strong 2314/2314, improving 2304/2314, per-objective reached
  counts identical to the committed report; serving unchanged. Nothing committed.

## 15. Codex cycle-2 audit CDX2-01..CDX2-03 (2026-11-09)

Source: `docs/completion/codex/cycle2-result.md` (CDX1-06..09 VERIFIED-FIXED). All three findings REPRODUCED with
the Codex code before the fix (`STALE SEED: {... total 1}`, `V2 CORRECTION: revealed_repeat retained 24`,
`RAW: emerging / PLAN: demonstrated 2`). After: `STALE SEED: None`, `revealed_repeat learning 16`, `PLAN: emerging 3`.

- CDX2-01 (readiness.py `mcq_evidence`): the retention-seed verdict now passes `window_start`, so an answer older
  than the RM-03 evidence window seeds no retention credit.
- CDX2-02 (mastery_v2.py `_eligible`): coordinator decision: the displayed v2 preview applies the engine's rule,
  `attempt_verdict(use="evidence")` (revealed repeats are exposure only; misses always count). v2 stays
  `preview_inactive`.
- CDX2-03 (study_plan.py): mastery and the review queue now get EVERY well-formed past attempt (provisional
  included, as exposure); the verdict / learning_state decide eligibility. Counts the plan labels as validated
  attempts (remediation misses, attempted concepts, per-domain/objective counts) use `attempt_verdict(use="status")`
  instead of a private provisional filter.

### Sweep (history filtered before attempt_verdict)
Searched src and tools for provisional / retired / review-status filters on attempts outside evidence.py. Only the
planner (CDX2-03) passed pre-filtered history into an evidence consumer. Remaining filters are not evidence
decisions: item-serving pools (sourcing, schedulable_questions, mock assembly, web pools), the 30-day practice-share
counter in adaptive_session, learning_state's scheduler (provisional never schedules; its "supported" evidence is
routed via `evidence_ok` / validated_attempts), readiness() dropping retired ITEMS from the bank (attempts on them
are then `unknown_item`, still blocked and still exposure), tools/item_statistics.py (item difficulty statistics,
not learner evidence), and display notices.

### Intended assertion change (recorded per the rules)
- `tests/test_mastery_v2.py::StateTests::test_items_revealed_by_a_mock_are_not_fresh`: expected state "learning" ->
  "not_started". Reason: a preview shown to the learner must not count evidence the engine rejects; the two answers
  came 3 and 1 days after the mock that revealed them, so under the shared rule they are exposure only and the
  concept has no eligible attempt. The test's intent (mock-revealed items are never fresh evidence) is kept and is
  stricter. No threshold changed; no other assertion changed. This supersedes the section-14 note that v2 keeps
  use "status".

### Tests
`tests/test_cdx0_evidence.py`: CDX201 (with in-window control), CDX202, CDX203; all three fail on the pre-cycle-2
copy. The consistency test now checks the retention seed with the window, the v2 preview against use "evidence",
and that the planner hands mastery every past attempt (fails on the pre-cycle-2 copy).

### Results (fresh temp cwd)
- Core: `Ran 1068 tests in 1016.866s` / `OK (skipped=46)`.
- Web: `Ran 61 tests in 129.872s` / `OK (skipped=1)`.
- Browser: `Ran 19 tests in 156.075s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (28 objectives, both learners): strong 2314/2314, improving 2304/2314; per-objective reached counts
  identical to the committed report. Nothing committed.

## 16. Codex cycle-3 audit CDX3-01/CDX3-02: a REQUIRED evidence context (2026-11-09)

Source: `docs/completion/codex/cycle3-result.md` (CDX2-01..03 VERIFIED-FIXED). Both findings REPRODUCED with the
Codex code on a pre-cycle-3 copy (`coverage: True`, `feedback: supported 2`, `progress: supported 1` while readiness
says 0). On the fixed code the same context-free calls are refused (ValueError/TypeError); with a context the
displays report not supported.

### Structural fix (this class cannot recur silently)
- `evidence.EvidenceContext`: bank, every showing (study, PBQ, mock history, exposure ledger), content revisions,
  policy, now. Constructed ONLY by `evidence.build_context(...)` (a private token makes direct construction raise);
  `evidence.load_context(questions, study_history, now=)` reads the data dir's PBQ/mock/ledger files and calls it (a
  malformed file raises; exposure is never silently dropped). `context.ok(attempt)` = `attempt_verdict(use=
  "evidence")` with the full exposure map.
- No permissive defaults: `learning.learning_state(..., *, context)` (keyword-only, required; None raises),
  `progress.build_report(..., *, context)`, `web_service.concept_evidence(..., *, context)`, and
  `coverage.item_status(..., context=)` required whenever `history` is given (static coverage without history needs
  none). The old optional `evidence_ok` callback was removed.
- Scheduling-only callers use the new `learning.review_schedule(...)`, which returns the review schedule WITHOUT
  "status"/"distinct_sure_correct", so it cannot be shown as evidence (due queues, next review time, the adaptive
  explanation of the next review).
- Callers build the context with the one helper: CLI `main._evidence_context` (load_context: quiz feedback caption,
  --coverage, --progress; a malformed file prints a message instead of partial evidence), web
  `web_service.evidence_context` (build_context over the web's own readers: answer feedback caption, dashboard,
  coverage summary), readiness (build_context over its inputs for the independent_concepts gate).
- learning_state also keeps an item's earlier ACCEPTED sure-correct time when a later sure-correct answer is
  rejected (a revealed repeat no longer erases genuine evidence).

### Tests
- `tests/test_cdx0_evidence.py`: CDX301 (coverage and feedback caption: the Codex calls now raise; with a context
  they are not supported; control supported), CDX302 (progress with ledger, and with a mock showing: 0 supported;
  control 1), EvidenceContextRequiredScanTests (AST scan of src, tools and tests: every learning_state /
  concept_evidence / progress.build_report / item_status-with-history call passes `context=`, and EvidenceContext /
  _learning_state are not used outside their modules; only 4 marked deliberate negative calls are exempt, and must
  still exist), missing-context raises. All fail on the pre-cycle-3 copy.
- Consistency test: learning_state, coverage, the feedback caption and progress are judged from ONE context per
  random world and must agree; every "supported" concept must rest on >= 2 distinct verdict-accepted sure-correct
  answers >= 1 day apart within 30 days.
- `tests/evidence_ctx.py`: test helper that builds the context via build_context; existing tests that call these
  APIs now pass one (call-site change only).

### Intended assertion change (recorded per the rules)
- `tests/test_learning.py::test_concept_requires_distinct_questions_separated_in_time`: re-answering Q0024 ONE day
  after its key was shown used to supply the spread for "supported"; under the shared rule that is a revealed
  repeat (exposure only), so the expectation at day 1 is now "learning", and the test adds a genuine delayed
  retrieval at day 8 (>= retention_gap_days), where "supported" is expected; the 30-day expiry (day 32) and the
  guess reset (now day 9) are unchanged. Same reason as section 15: a display must not count evidence the engine
  rejects. No threshold changed; no other assertion changed.
- Web pages: Dashboard and Progress Analytics build the context with `load_evidence_context` (a damaged PBQ/mock/
  ledger file shows st.error and stops the page, as the other loaders do; test_web_phase1's corrupt-file test
  caught the first version, which raised).

### Results (fresh temp cwd)
- Core: `Ran 1074 tests in 1029.097s` / `OK (skipped=46)` (run before the web_app-only loader edit; the core suite
  does not import web_app, and test_cdx0_evidence, which scans it, was re-run after the edit: OK).
- Web: `Ran 61 tests in 130.053s` / `OK (skipped=1)`.
- Browser: `Ran 19 tests in 155.665s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (28 objectives, both learners): strong 2314/2314, improving 2304/2314, per-objective reached counts
  identical to the committed report. Nothing committed.

## 17. Codex cycle-4 audit CDX4-01/CDX4-02: fail CLOSED (2026-11-09)

Source: `docs/completion/codex/cycle4-result.md` (CDX3-01/02 VERIFIED-FIXED). Both REPRODUCED with the Codex code
before the fix (`unknown strict/context: unknown_item None`, `unknown feedback: supported`, `unknown progress:
supported`; `malformed ledger: demonstrated`). After: `unknown_item unknown_item`, `learning`, `learning`; the
malformed ledger raises HistoryError.

- CDX4-01 (evidence.py): an ID absent from the catalog (item None) is ALWAYS `unknown_item` (exposure only, never
  evidence), for every `use` and every `unknown=` setting. `unknown="no_review_info"` now only lets a KNOWN object
  without a content_review field (a test double) skip the review check; it can no longer produce evidence for an
  unknown ID. Consequence (intended): the legacy PBQ-dimension convention "a PBQ ID outside the bundle carries no
  review information" is REMOVED: such attempts give no PBQ-dimension evidence (sections 13 notes superseded).
- CDX4-02 (web_service.exposure_map): no longer catches HistoryError and substitutes []: a malformed ledger or mock
  history raises. Web pages fail closed through `load_exposure_map()` / `guarded(...)` / `load_evidence_context()`
  (st.error + st.stop: no mastery, readiness, plan or selection from incomplete exposure): Adaptive Session,
  quiz/review queues, Readiness, Objective Mastery, Today. The Readiness page used to `st.warning` and continue with
  `ledger = []`; it now errors and withholds readiness.
- Sweep (other silent degradations): `mastery_v2.compare_with_v1` gave v1 no mock/ledger exposures (now both sides
  get them); `readiness`'s PBQ catalog / pbq catalog load errors already fail closed via unknown_item; CLI paths
  already propagate HistoryFormatError to a message (`main`, `exam_cli`), and `main._evidence_context` refuses to
  report progress/coverage on a malformed file. Remaining `except` blocks are lesson/profile lookups or write paths.

### Tests
`tests/test_cdx0_evidence.py`: CDX401 (Codex reproduction: unknown IDs never show support; unknown PBQ gives no PBQ
dimension), CDX402 (malformed ledger or mock history: exposure_map and web concept_mastery raise; malformed PBQ/mock/
ledger files: load_context raises). Scanner extended: product-code calls of mastery.concept_mastery /
mastery_v2.concept_states must pass `exposures=`, readiness.readiness `exposure_ledger=`; no `except HistoryError`
handler in src may assign an empty list. Consistency worlds now include attempts on removed IDs. All new tests fail
on the pre-cycle-4 copy (load_context's malformed-file test already passed there).

### Intended fixture change (no assertion changed)
- `tests/test_mastery.py`: the synthetic PBQ IDs (PBQ-X, PBQ-Y, P1..P3) are now declared in a reviewed stand-in
  catalog (`STUB_PBQS`) passed as `pbqs=`; previously they relied on the removed unknown-PBQ convention. Every
  assertion value is unchanged.

### Results (fresh temp cwd)
- Core: `Ran 1079 tests in 997.731s` / `OK (skipped=46)`.
- Web: `Ran 61 tests in 130.369s` / `OK (skipped=1)`.
- Browser: `Ran 19 tests in 156.452s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (28 objectives, both learners): strong 2314/2314, improving 2304/2314, per-objective reached counts
  identical to the committed report. Nothing committed.

## 18. Codex cycle-5 audit CDX5-01: mocks are judged on the version SHOWN (2026-11-09)

Source: `docs/completion/codex/cycle5-result.md` (CDX4-01/02 VERIFIED-FIXED). REPRODUCED with the Codex code before
the fix (`form stores original fingerprint: False`, `stamped current: True True`, submission-bank fingerprint
`(True, [])`: the mock qualified). After: `True`, `True False`, `(False, ['item_superseded_version'])`.

- `mock_exam.assemble_form`: every MCQ item stores `content_fingerprint` of the version shown; it is persisted with
  the form, so a resumed sitting keeps it.
- `mock_exam.score_session`: each row records the FORM's fingerprint (never the scoring-time bank's) and
  `version_changed_since_shown` when the current item differs. A form without fingerprints (older saved state)
  records none, so readiness judges the item by the sitting start under the shared rule (fail closed: a revision
  during or after the sitting start supersedes it). Readiness then rejects the mock `item_superseded_version`
  through the existing per-item verdict; the item is exposure only.
- `evidence.superseded`'s "fingerprint equals current" shortcut is kept and documented: every writer now records
  the SHOWN version (study history at answer time, mock forms at assembly), so equality means the shown version is
  current.
- Mock-served PBQs written to PBQ history (web and CLI) now carry `shown_at` = the sitting start, so mastery and
  readiness judge their version and exposure at the moment shown (same as pbq_mock_attempts, CDX1-08).

### Tests
`tests/test_cdx0_evidence.py`: CDX501 (Codex reproduction; an old saved state without fingerprints fails closed;
mock PBQ attempts record shown_at); all fail on the pre-cycle-5 copy. Consistency test: the mock items now mix
recorded shown fingerprints and none, and the per-item blockers must equal the verdict on the recorded version.

### Intended assertion change (recorded per the rules)
- `CDX007MockVersionTests::test_new_mock_records_carry_the_answered_version` (my section-13 test): it built a form
  item without a fingerprint and expected the row to carry the CURRENT bank fingerprint, which is exactly the
  CDX5-01 defect. It now expects the form's shown fingerprint, and no fingerprint for a form that has none.

### Results (fresh temp cwd)
- Core: `Ran 1082 tests in 1008.584s` / `OK (skipped=46)`.
- Web: `Ran 61 tests in 130.837s` / `OK (skipped=1)`.
- Browser: `Ran 19 tests in 155.998s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (28 objectives, both learners): strong 2314/2314, improving 2304/2314, per-objective reached counts
  identical to the committed report. Nothing committed.

## 19. Codex cycle-7 (high-effort) re-audit CYC7-01..CYC7-06: root-cause repair of the evidence core (2026-11-09)

Source: `docs/completion/codex/cycle7-result.md` (FAIL). Every probe REPRODUCED first with the audit's code on a
pre-cycle-7 copy (outputs identical to the audit: `during_sitting True 90 []`, `interleaved_pbq {'PBQ-0001': 90.0}`,
`missing_answer/wrong_answer/wrong_concept ... 'demonstrated', 'supported', 2, 2`, `knowledge_check_mock 90 True`,
`malformed True blockers [None, None] support supported`, `guesses_marked_unanswered/provisional_mock qualifying
True`, `identical_content ... advanced demonstrated`). Root causes fixed ONCE in evidence.py:

1. One strict exposure parser: `evidence.collect_exposures(study_history, pbq_history, mock_history, ledger,
   session_showings, now) -> Exposures` (THE function for open test-session showings; `exposure_times` /
   `all_exposures` / `build_context(..., session_showings=)` / `load_context(..., session_showings=)` route through
   it; readiness's private copy was removed). Exposures = {id: times} + `tagged` {id: [(time, tag)]} + `tainted` +
   `malformed`. A row that names an item but has no valid time TAINTS the item (verdict "exposure_unknown_time":
   never positive or first-attempt evidence); a ledger / session / mock-item row that names no item raises
   `MalformedExposure` (a HistoryFormatError: no context is built). Non-object study/PBQ rows are counted.
   Contract for session showings (W-O): rows shaped like ledger rows; a showing that led to an answer must carry that
   answer's `attempt_id` (or the sitting's `sitting`): it is then the answer's OWN showing, the only exposure a
   verdict ignores; any other showing before the answer counts.
2. The verdict re-derives instead of trusting the record (`Verdict` now also carries `correct` and `concept_id`):
   purpose (a knowledge check is "not_assessment"); concept (the stored concept folded by the explicit compatibility
   rules must equal the bank item's, else "concept_mismatch"; consumers attribute to the bank concept); correctness
   (`derived_correctness`: the recorded answer against the key of the version shown; a correct=True record without
   a supporting answer is "inconsistent_record"; a recorded fingerprint different from the current item without any
   revision-ledger row is "unverified_version"; a stored miss stays a miss). Mastery, readiness (first attempts,
   retention seed, acronyms) and the v2 preview use the verdict's correctness and concept.
3. Freshness against exposures up to each item's ANSWER time: mock MCQ freshness / recent share count every showing
   of the item in any other mode before its `answered_at` (else the submission), excluding only the sitting's own
   ("sitting", start) showings; PBQ first attempts (practice and mock-served) use `first_attempt` with the answer-time
   cutoff and own-showing exclusion, so an interleaved practice attempt leaves neither a first attempt. Mock item
   validation keeps item and sitting provisional flags and re-checks the recorded `chosen` against the key; an item
   marked unanswered that carries points / correct / a choice rejects the mock ("contradictory_answered").
4. Distinctness = independence units (`evidence.independence_unit`): the scenario family from
   `data/scenario_families.json` ({"families": {"FAM-id": [question ids]}}, validated: an ID in two families is an
   error; absent file = no families), else the CONTENT fingerprint, so different IDs with identical content are one
   question; items outside every family are their own family. Used by mastery dimensions (incl. same-unit spacing,
   repeats and miss clearing), reachability, spacing holds, learning_state support (spread between two different
   units), acronym readiness and the v2 preview. The reviewed family data is W-P's; the mechanism is tested with
   synthetic families.

### Tests
`tests/test_cyc7_evidence.py` (12 tests; every Codex probe as a regression with a passing control; families,
fail-closed parsing, own-showing contract): all fail on the pre-cycle-7 copy (11 failures, 8 errors). Consistency
test (`test_cdx0_evidence.py`): mock items now carry choices (some contradicting the key) and the per-item blockers
must equal the verdict; with every concept's items in one synthetic family no MCQ dimension or concept support is
ever demonstrated.

### Intended assertion / fixture changes (recorded per the rules)
- Fixtures now record the learner's answer, as every writer does (a correct=True row without an answer is never
  positive evidence): `tests/test_learning.py` `row()` adds `answer`; `tests/test_b3_readiness.py` `mock()` rows add
  `chosen`; `tests/test_cdx0_evidence.py` mock fixtures add `chosen`, and its own-sitting ledger row carries
  `sitting` (as `evidence.mock_state_exposures` writes it). No assertion values changed by these.
- `tests/test_b3_readiness.py::test_odd_typed_records_never_crash`: a PBQ row naming PBQ_IDS[0] with
  `timestamp: None` used to be ignored, so the control still reached the top verdict; under fail-closed parsing that
  PBQ has an exposure at an unknown time and is withheld. The test now asserts the PBQ is withheld and that the top
  verdict is reached when only rows naming no item are odd. Reason: malformed exposure must never be silently
  dropped (CYC7-04).
- `readiness._exposure_times` is kept only as an alias of collect_exposures (a test imports it).

### Not changed
No threshold. Bank check: 4,955 items, 4,955 content units (no identical-content duplicates), and no family file
yet, so attainability cannot change until W-P's reviewed families are installed (then re-run and report).

### Open test-session showings (MODES6-02, W-O's `test_sessions.open_showing_exposures`)
- `collect_exposures(..., session_showings=rows)` accepts W-O's rows {item_id, kind, shown_at, sitting,
  owner_attempt_id, context} (or ledger-shaped rows). The showing is tagged ("attempt", owner_attempt_id): the
  owner's own first answer stays eligible; every other attempt sees it. A row naming no item raises
  MalformedExposure; an invalid shown_at taints the item.
- `evidence.open_session_showings(directory=None)` reads the open sessions / Sequential documents through W-O's
  validated readers; a malformed document raises MalformedExposure. `load_context` (CLI) includes them by default.
- NOT wired (files I do not own): `web_service.evidence_context` and `web_service.exposure_map` still build exposure
  without open showings; they should pass `session_showings=evidence.open_session_showings()` (one line each) so the
  web uses the same source. Raised with the coordinator.
- Tests: `test_cyc7_evidence.OpenSessionShowingTests` (owner exemption, other attempt blocked, taint, malformed rows,
  malformed session file fails load_context closed, real open_showing_exposures rows consumed).
- Two more fixtures recorded an answer inconsistent with their stored correctness and were fixed the same way
  (no assertion changed): `tests/test_coverage.py::test_evidence_from_history_without_writing` (no answer) and
  `tests/test_acceptance_review_fixes.py::test_real_bank_repro_same_item_eleven_minutes_later_stays_at_risk`
  (answer always 1).

### Independence ≠ mastery (owner requirement; docs/completion/independence/standard.md)
The family mechanism affects ELIGIBILITY counting only: `independence_unit` maps items to units used where mastery,
reachability, spacing holds, learning_state, acronyms and the v2 preview count "distinct questions". It never
creates or edits attempts, review events, schedules or retention history (all derived from stored attempts, which it
does not touch). Units can only MERGE items: with no family file every item is its own content unit (the finest
partition); a family groups items, so adding or reclassifying families can only keep or lower distinct counts, never
raise mastery or readiness without new activity. Two wrong answers in different families give nothing (misses are
never positive evidence); repeated answers within one family count as one unit and are revealed repeats within the
gap; exposed answers are not fresh (shared verdict). Readiness gates are unchanged (coverage is reported separately
from demonstrated evidence).

### Results (fresh temp cwd, stable tree after W-O finished)
- Core: `Ran 1242 tests in 3299.322s` / `OK (skipped=61)`.
- Web: `Ran 76 tests in 179.069s` / `OK (skipped=1)`.
- Browser: `Ran 19+6 = 25 tests in 189.811s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (28 objectives, both learners): `total 4618/4628 intended dimensions reached; 1386 s`; strong
  2314/2314, improving 2304/2314, per-objective counts identical to the committed report (no family file, and no
  identical-content items in the bank, so dedupe changes nothing yet). Nothing committed.

### Web wiring of open showings (coordinator-approved web_service edit)
- `web_service.evidence_context` and `web_service.exposure_map` now pass `session_showings=evidence.open_session_showings()`
  (owner exemption kept). A malformed session document, or a malformed exposure row, raises `ws.HistoryError`, so
  pages show st.error and withhold evidence (fail closed).
- Tests: `tests/test_web_open_showings.py` (core: showings included, owner exempt, malformed documents raise; AppTest:
  the Readiness page shows the error and leaves the file untouched). 3 of 4 fail without the wiring.

### G-RB condition C-2: independence integration tests
- `evidence.families_from_edges(pairs)` builds families as connected components over BINDING edges (SAME_FAMILY,
  GROUPED, GROUPED_AMBIGUOUS; any unknown class binds; only INDEPENDENT does not), in the scenario_families.json
  format. `load_families` also accepts a review artefact whose installable block is under "install_format".
- `tests/test_independence_gate.py`: the 5 family-construction tests and the 5 "Independence != mastery" tests of
  docs/completion/independence/standard.md, plus the proposed real file (families-final-v5.json, install_format)
  loaded from a temp dir: it validates, every member is a bank question, it is NOT installed, units only merge,
  no concept/dimension gains eligible opportunities, and mastery never rises under it.
- Owner addendum (links): `load_families` accepts the extra "links" / "link_class_note" keys and validates links
  (binding class only, both members inside the named family); SAME_FAMILY and GROUPED_AMBIGUOUS both bind for
  eligibility. `evidence.family_metadata(path)` preserves the distinction: "confirmed_dependency" only when every link
  is SAME_FAMILY, else "precautionary_grouping" (never presented as confirmed duplicates). Test:
  `test_independence_gate.LinkClassTests` (synthetic file and the proposed real file).
- Open-showing semantics refined after the full suite: open-session showings are tagged ("open", owner) and an
  attempt's own_tags include ("open", attempt_id) (owner exemption). `evidence.seen_ids(exposures)` treats an item
  that is only ON SCREEN in an open session as not yet seen for selection and spacing holds, so a saved Sequential /
  test item that became held is still dropped or refused (test_modes_repair1.SequentialResume03Tests);
  `mastery.spacing_holds` now builds its map with `evidence.all_exposures` (tags kept). A malformed session document
  raises web_service's OpenSessionsError, which is both ws.HistoryError (pages withhold evidence) and
  test_sessions.SessionError (the modes' documented refusal; test_modes_repair5's exhaustive property test).

### Results after the web wiring + C-2 tests (fresh temp cwd)
- Core: `Ran 1261 tests in 3575.035s` / `OK (skipped=62)`.
- Web: `Ran 80 tests in 170.601s` / `OK (skipped=1)`. Browser: `Ran 25 tests in 191.505s` / `OK`;
  "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability: `total 4618/4628 intended dimensions reached; 1397 s`, per-objective counts identical. Nothing
  committed; families-final-v5.json NOT installed.

## 20. Codex cycle-8 re-audit CYC8-01..CYC8-06: one exposure object, one answer-time cutoff, monotone units (2026-11-09)

Source: `docs/completion/codex/cycle8-result.md` (FAIL; audited snapshot snap-m7-c8-20261109-1805). Implementation
agent: Claude Code (W-E; AI-agent work, not SME/human verification). Every probe was REPRODUCED first with the audit's
code on a pre-cycle-8 copy; the output was identical to the audit (`valid revealed_repeat {'correct': 1, ...}`,
`advanced demonstrated pbq demonstrated`, `pbq_readiness {'PBQ-0002': 100.0}`, `missing_correct_wrong_choice True 90
[]`, `invalid_answer_time True 90 []`, `one_member_grouped units 2 advanced demonstrated`, `AttributeError: 'int'
object has no attribute 'items'`). After the fix: `valid/malformed/open_session ... None` (no unseen credit),
`advanced emerging pbq attempted`, `pbq_readiness {}`, both verdict uses blocked with and without an answer time,
`missing_correct_wrong_choice False ['item_inconsistent_record']`, `invalid_answer_time False 0
['invalid_answer_time', 'not_fresh']`, `one_member_grouped units 1 advanced emerging`, `loaded 495`.

### Root causes and the single mechanisms
1. CYC8-01 (readiness had a second exposure interpretation). `readiness.readiness` now builds ONE
   `evidence.build_context(questions, study, PBQ, mock, ledger, session_showings=...)` and passes `ctx.exposures` (the
   tagged, taint-carrying `Exposures`) to every part: MCQ first attempts / domains / objectives / application /
   retention seeds (`mcq_evidence`), PBQ first attempts, mock freshness (`mock_evidence(..., exposures=)`), concept
   support (`validated_attempts` + `learning_state(context=ctx)`) and acronyms. `mcq_evidence` merges any given
   exposures with `Exposures.merged` (tags and taint kept) instead of a timestamp-only dict copy. `session_showings`
   defaults to `evidence.open_session_showings()` exactly as `load_context`; the web calls the new
   `web_service.readiness_report` (ledger + `_open_showings()`, MalformedExposure -> HistoryError) through
   `guarded`, so a damaged session document shows an error and withholds readiness (one-line change in
   `web_app.page_readiness`). Found while testing: `Exposures.merged` dropped the taint of an EMPTY map (`other or
   {}`), so an exposure object whose only content was a malformed row lost it in every `all_exposures(..., extra)`
   merge (mastery included); fixed (`{} if other is None else other`).
2. CYC8-02 (PBQ intra-sitting bypass). `evidence.answer_cutoff(attempt, shown, stamp)`: an `answered_at` inside
   [shown, timestamp], else the record's timestamp (the latest possible answer moment; never the showing time). The
   verdict applies it to every use and kind: "first_attempt" -> `prior_exposure`, "evidence" -> a positive result is
   `revealed_repeat` when any non-own showing lies between the showing and the answer. So every PBQ record (practice,
   test-session, native mock-served with only `shown_at`, or readiness's reconstructed mock record) goes through the
   same exposure-aware check keyed by its shown time. MCQ study attempts (shown = timestamp) are unaffected. For an
   untagged plain {id: times} map the own showing at `shown` cannot be told apart, so there only showings strictly
   after `shown` count (tagged maps, which every engine path builds, use [shown, cutoff) minus own tags).
3. CYC8-03 (mock validation). A mock MCQ item's pseudo-attempt carries the stored `correct`, else `points > 0`, and
   always the recorded `chosen`: a scored row with a missing or wrong choice is `item_inconsistent_record` whatever
   fields it omits. A recorded `answered_at` that is unparseable or outside [started_at, submitted_at] rejects the
   mock (`invalid_answer_time`); freshness then uses `answer_cutoff` (falls back to the submission).
4. CYC8-04/05 (distinct units). `evidence.unit_map` is THE distinct-unit function: connected components over the
   bank with edges = content identity (same fingerprint) UNION family membership; labels `family:<smallest family
   id>` / `content:<fp>` / `item:<id>`. Adding a family, a member or an identical clone can only merge components
   (monotone; property-tested). `independence_unit` = `unit_map([item])`. Mastery, reachability, spacing holds,
   learning_state, acronym readiness and the v2 preview already consume `unit_map`, so nothing else changed.
   CYC8-04 is a DATA gap, not an engine one: with the pairs grouped (here via `families_from_edges` over the proposed
   artefact's links plus the standard's two SAME examples, loaded from a TEMP file) each pair is one opportunity
   (`emerging`); the proposal itself (Domains 1/4 only) does not contain the Domain 3/5 pairs, and no families file
   is installed (`src/security_plus_engine/data/scenario_families.json` absent), so the live bank still counts
   Q1733/Q1734 and Q2474/Q6502 separately until reviewed families are installed by their owner.
5. CYC8-06 (loader). `_installable_block`: whenever "install_format" is an object it is the family data (the
   artefact's top-level "families": 211 is a summary count); `_family_problems` validates links only for a
   structurally valid file, and `validate_family_links` tolerates non-object families, so malformed files are a
   controlled ValueError in `load_families` and `family_metadata`.

### Tests
`tests/test_cyc8_evidence.py` (21 tests: every Codex probe as a regression with a passing control; own-sitting and
own-open-showing exemptions; retention seeding; fail-closed session documents; impossible answer times; monotone
unit property; artefact loaded from a temp copy). On the pre-cycle-8 copy 18 of 21 fail (10 failures, 8 errors; the
3 that pass are label/mechanism controls). No existing test or threshold was changed; one product call site was
adapted to the CDX4 scanner (the wrapper passes `exposure_ledger=` explicitly).

### MODES7-01..06 (independent Claude seven-mode review, docs/completion/codex/modes7-claude-review.md)
Folded into this round at the coordinator's request. Every probe was REPRODUCED first with the reviewer's own scripts
on the pre-repair copy (exact output as in the review: `page_mock raised: KeyError 'score'`, `PBQ rows with result:
0`, `score_session PBQ row flags version change: False`, `ledger rows for item: 0 | in exposure_map: False`, `mock
labels it unseen: True`, `later first answer blocker: None`, the draft served three rounds, `PBQs served ...
eligible_pbq [False, False, False]`, 9 of the 10 scanner forms missed). After: `page_mock rendered OK` / `render 0
closed`, `PBQ rows with result: 0` for the unanswered scenario (each with its note), `flags version change: True | has content_fingerprint: True`, `ledger rows for
item: 2 | in exposure_map: True`, `mock labels it unseen: False`, `later first answer blocker: revealed_repeat`,
no draft served (honest "only independently reviewed" note), `PBQs served: []` when none is eligible, every
scanner form reported.
- MODES7-01 (high): `show_review_row` reads a mock row's saved `points` when it has no `score` and shows a PBQ row's
  note; an UNANSWERED mock PBQ row carries an explicit note (no regrade of an empty input, which would mark every
  "do not select" item as correctly handled); an answered PBQ that cannot be reconstructed is withheld with a note.
- MODES7-02 (medium; the same mechanism as CYC8-02: one shown-version rule for PBQs): `evidence.pbq_fingerprint`
  (the single definition; `ts.pbq_fingerprint` delegates). PBQ attempts record `content_fingerprint` (the version
  SHOWN: mock form, PBQ Practice `shown_fp`, fixed-form item); the verdict's PBQ status check returns
  `unverified_version` when a recorded version differs from the current PBQ without a revision-ledger row.
  `mock_exam.score_session` grades only the shown version: a PBQ changed during the sitting scores 0, keeps no result,
  is marked `version_changed_since_shown`, and neither the web nor the CLI records a PBQ attempt from it (readiness
  then rejects that mock, `item_unverified_version`; reconstructed mock PBQ records carry the shown fingerprint too).
  PBQ Practice refuses to grade a PBQ revised after it was shown ("not graded or saved").
- MODES7-03 (medium): before an Adaptive Session item is displayed, `web_service.record_adaptive_showing` writes a
  ledger row tagged with its owner attempt (`owner_attempt_id` -> tag ("open", owner), the same semantics as an open
  test-session showing: the owner's answer is exempt, every other attempt/mode sees it, selection and spacing holds
  treat it as not yet spent). Leaving it unanswered (End session / Choose another question) writes a closing row
  (`record_adaptive_unanswered`: spent). A refresh or abandoned tab keeps the open row (exposure for evidence and the
  mock's "unseen"); only the "spent for selection" closing row is lost in that case (residual, documented).
- MODES7-04 (low): the gate's pure builders are private (`_prepare_question`, `_prepare_pbq`, `_content_row`,
  `_review_entry`, `_review_rows`; test_sessions uses them internally before committing through the gate). The scanner
  (`tests/test_reveal_gate.py`) counts only the five recording entry points as gated and now scans every function
  (nested, methods, async), module-level code, renderer aliases, vars()/__dict__ dumps, computed getattr names,
  `st.write/json/dataframe` of a whole object and producers referenced inside renderers.
- MODES7-05 (low): Adaptive Mastery selects (start, reselect and the next step) from eligible reviewed items only;
  exhaustion says so ("serves only independently reviewed, non-retired questions").
- MODES7-06 (low): mock assembly serves only eligible PBQs (page filter with `ts.eligible_pbq`, and
  `mock_exam.assemble_form` itself filters reviewed, non-retired PBQs).
Tests: `tests/test_modes7_repairs.py` (11 tests, the reviewer's probes through the real page functions with a
recording Streamlit stand-in): all 11 fail on the pre-repair copy (4 failures, 7 errors). `tests/test_reveal_gate.py`
+2 tests (the 10 scanner forms; private builders): the old scanner misses 9 of the 10 forms; the privacy test fails on
the old source. Intended fixture change: `tests/test_test_sessions.py` calls `gate._content_row` (renamed private).
`web_app.py` edits are limited to page_readiness (one call), page_adaptive, page_pbq's submit, page_mock's
submit/start and `show_review_row`; the Study Planner page (W-PL) was not touched.
Second intended fixture change: `tests/test_modes_repair6.AdaptiveHarness` extracts page_adaptive's helpers by
name; it now also extracts `_adaptive_pool`, `_adaptive_leave` and `ADAPTIVE_POOL_NOTE` (no assertion changed).

### Results (fresh temp cwd; final tree)
- Core: `Ran 1330 tests in 3539.610s` / `FAILED (errors=1, skipped=64)`; the one error was the harness extraction
  above (`NameError: _adaptive_pool`); after the fixture fix `tests.test_modes_repair6`: `Ran 16 tests` / `OK`. The full
  core suite was not re-run after that one-line fixture change.
- Web (`test_web_app test_web_modes test_web_br_fixes test_web_final_fixes test_web_phase1 test_web_open_showings
  test_web_service test_modes7_repairs test_reveal_gate`, .venv-web): `Ran 104 tests in 245.767s` / `OK (skipped=1)`.
- Browser: `Ran 26 tests in 222.801s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Attainability (scratchpad --out; committed report untouched): `total 4618/4628 intended dimensions reached`; the
  JSON equals the committed report except runtime_seconds (counts unchanged; no family file, no identical content).
- data/user sha256 before/after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged). Nothing
  committed; families-final-v5.json NOT installed.

## 21. Repair round 9: Codex cycle 9, Claude M7 re-review (MODES8), B-21, MV-01 (2026-11-10)

Sources: `docs/completion/codex/cycle9-result.md` (snapshot snap-c9-m7b-20261110), `docs/completion/codex/
modes7b-claude-review.md`, `docs/completion/mastery-validity/report.md`. Implementation agent: Claude Code (W-E;
AI-agent work, not SME/human verification). Every finding was REPRODUCED first on a pre-round-9 copy with the
auditor's / reviewer's own code; the output was identical to the reports (`context exposure_unknown_time readiness
{'correct': 1, ...}`, `readiness_ledger {'correct': 1, ...}`, `future_shown [None, None] demonstrated`, `pbq future_shown
None`, `fraction_only ... mean 100.0 ... pbq_gate True`, `zero_overall ... advanced demonstrated pbq demonstrated`,
`Q1194 revisions 1 blocker None unseen_sure {...}`; MODES8: `verdict after metadata-only review upgrade:
unverified_version`, `qualifying_count 0 ... item_unverified_version`, `resumed mock ... displayed: ['PBQ-0014'] |
warnings: []`; MV-01 T8c/T8e `demonstrated`). After: `readiness None`, `readiness_ledger raised MalformedExposure`,
`future_shown ['invalid_shown_time', 'invalid_shown_time'] absent`, `pbq future_shown invalid_shown_time`,
`fraction_only ... mean None ... pbq_gate False`, `zero_overall ... advanced emerging pbq none`, `Q1194 ... blocker
unverified_version unseen_sure None`; MODES8: `... metadata-only review upgrade: None`, `qualifying_count 1, rejected
[]`, `resumed mock ... displayed: [] | warnings: ['PBQ-0005 was withdrawn or changed ...']`; T8c/T8e ok. No threshold
changed; mastery v2 stays inactive; C2 / C9 (policy questions) untouched.

### Fixes (smallest change each)
- CYC9-01: `readiness.readiness` builds its EvidenceContext from the ORIGINAL histories/ledger (raw inputs); only
  evidence candidates are sanitized afterwards. A list-ID study row taints its item; a non-object ledger row raises
  MalformedExposure (fail closed), as `build_context` does.
- CYC9-02: the verdict rejects a showing time that is unparseable, later than the answer or after `now`:
  `invalid_shown_time` (a status blocker: exposure only, never positive or first-attempt evidence).
- CYC9-03: `evidence.pbq_score_problem(record)` (fraction range; 0 <= score <= max, max > 0, fraction = score/max;
  task rows valid and summing to score/max; a task marked fully correct has its full score; tolerance 1e-3; only the
  fields present are checked). A contradictory PBQ record is `inconsistent_record` in the PBQ status check, so readiness
  (PBQ first attempts), mastery (PBQ dimension, subitem evidence) and the planner never credit it. Every grader output
  over the 77 PBQs (blank and full) passes it (tested).
- CYC9-04: `evidence.known_version(revisions, item, fp)`: a recorded non-current fingerprint is accepted only when a
  revision row OF THAT ITEM names that exact fingerprint (previous_fingerprint / fingerprint_after / invalidated);
  used for MCQs (derived_correctness) and PBQs. Any other row no longer exempts an unknown version.
- CYC9-05: not changed (Q7190 installed after the snapshot): `tests.test_final_audit_fixes` FA02 passes on the current
  tree (see results); the cycle-9 probe now prints `complete 718 of 718`.
- MODES8-01 (B-20): `evidence.pbq_fingerprint` hashes only the learner-visible / graded content (PBQ_CONTENT_KEYS:
  pbq_id, title, scenario, constraints, exhibits, tasks incl. solutions and explanations, debrief); review metadata,
  difficulty, timing, source and mappings are excluded. `evidence.pbq_fingerprints(p)` = {content fp, legacy whole-
  record fp} is accepted at every comparison (verdict, reveal gate, mock scoring, session revision check), so records
  written by the MODES7-02 writers on an unchanged PBQ stay valid. A review-status change alone voids nothing; a
  content or grading change still does (tested).
- MODES8-02: a mock PBQ changed during the sitting is left out of the score's maximum (`max 0`, no result, flagged);
  the in-sitting page shows a "withdrawn or changed" notice instead of the changed PBQ.
- MODES8-03: `tests/test_reveal_gate.py` scanner resolves module aliases and from-imported producers, reports repr /
  `!r` / asdict / astuple dumps, key-field names computed from constants, and (per function, renderers exempt) producer
  output or a raw `load_pbqs()` / `questions_by_id()` record handed to any `st.*` call. Its docstring now states the
  limit (a guard following data flow one assignment deep, not a proof). The live web_app scans clean.
- MODES8-04: an Adaptive open ledger row (tag ("open", owner)) older than `evidence.OPEN_LEDGER_ROW_TTL` (12 h) is
  treated as spent; "Start adaptive session" first writes closing rows for every earlier open showing whose owner was
  never answered (`web_service.close_orphaned_adaptive_showings`, idempotent). Residual: within 12 h of a refresh, and
  before the next Adaptive start, the orphaned item is still "on screen" (not spent for selection).
- MODES8-05: a resumed mock does not display a PBQ retired / unreviewed / changed since assembly (notice instead), and
  `mock_exam.score_session` leaves it out of the maximum; its evidence was already blocked.
- B-21: `planner.plan_for_data_dir` passes the directory's open-session showings to readiness
  (`build_plan(..., session_showings=)` -> `readiness(..., session_showings=)`); the web path keeps readiness's
  default (the learner data dir).
- MV-01 (B-22): `evidence.UnitIndex` (unit_map + members) and `attempt_verdict(..., units=)`: under use "evidence" a
  positive MCQ result is a `revealed_repeat` when ANOTHER member of its independence unit was shown in (shown -
  retention_gap_days, answer) - a guess, a miss, a mock / ledger / session showing, or a showing at an unknown time.
  A member's own sure-correct study answer is not a reveal, but only when its recorded answer matches that member's key
  (`Exposures.confident` keeps the claim; the verdict re-checks it); provisional or forged rows count as reveals.
  Wired at every evidence-use call site: EvidenceContext.verdict (learning_state, progress, planner, feedback),
  mastery.concept_mastery and spacing_holds, readiness validated_attempts / retention seeds / acronyms, and the inactive
  v2 preview. The same-item rule is unchanged. `tests/test_mastery_validity.py` KnownDefectTests now passes (the
  expectedFailure pin was removed); every other validity test passes, including the honest transfer learner reaching
  every reachable intended dimension (the exemption for a member's own sure-correct answer is what keeps honest
  progression; the tool's stricter counterfactual removed it).

### Tests
`tests/test_round9_repairs.py` (18 tests): every one fails on the pre-round-9 copy (`FAILED (failures=18, errors=2)`, subtests counted), all pass on
the final tree. `tests/test_reveal_gate.py` +1 test (the re-review's 8 forms; the review shows the old scanner missed
7 of them). `tests/test_mastery_validity.py`: expectedFailure removed (it now passes). No other test or threshold
changed.
Intended fixture / text changes: `tests/test_codex_fixes.CX1PbqSubitemEvidenceTests` (v5 reproduction) now forges a
task score that is CONSISTENT with the record's aggregate (score 5/5) - its point (v5 credits a concept whose own
subitem was wrong) is unchanged, but a contradictory record is no longer evidence; `readiness_tracker.BLOCKER_TEXT`
gains plain text for `invalid_shown_time` (its completeness test requires one per blocker).

### Results (fresh temp cwd; final tree)
- Core: `Ran 1412 tests in 3835.897s` / `OK (skipped=70)` (incl. `test_final_audit_fixes` FA02 installed bank complete:
  CYC9-05 confirmed). An earlier full run before the two changes above: `Ran 1412` / `FAILED (failures=1, errors=1)`.
- Web (.venv-web, 10 modules incl. test_round9_repairs): `Ran 123 tests in 282.020s` / `OK (skipped=1)`.
- Browser: `Ran 27 tests in 247.073s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- Reports: `tools/regenerate_reports.sh` -> "reports regenerated" (content status / backlog / coverage matrix /
  acronym coverage).
- Mastery validity (`tools/mastery_validity_sim.py --out` scratchpad; committed report not overwritten because the
  tool's static MV-01 paragraph still says "NOT fixed" and needs its owner's update): inappropriate promotions
  familiar scripted 36 -> 0, familiar_ledger 41 -> 0, adaptive familiar 29 -> 15 (MV-01 0, L-1 15: the C9 delayed-
  same-item policy allowance), memorizer adaptive 8 (L-1 8) unchanged, all others 0; T8c/T8e ok; C8 PARTIAL -> PASS;
  C2 and C9 still PARTIAL (owner policy questions, unchanged). Honest learners: transfer scripted 2313/2314 and
  adaptive 294/294 unchanged; improver consolidated 2313/2314 (ramp_end 379 -> 279), adaptive improver 144 -> 143/294;
  definitions foundational 123 -> 94; random-'sure' guesser 189 -> 134 lucky pairs.
- Attainability (`--out` scratchpad): `total 4619/4628 intended dimensions reached` (committed report, older bank:
  4616/4628). Same-bank control on the pre-round-9 copy over the objectives whose counts moved (1.2, 4.1, 4.3, 5.1):
  strong unchanged (438/438 both); improving 1.2 116 -> 114, 4.1 111 -> 112, 4.3 108 -> 110, 5.1 97 -> 97 (870 -> 871).
- data/user sha256 before and after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged).
  Nothing committed.

## 22. Repair round 10: Codex cycle 10 (CYC10-01..06) and the Claude M7 re-review (MODES9-01..04) (2026-11-10)

Sources: `docs/completion/codex/cycle10-result.md`, `docs/completion/codex/modes9-claude-review.md` (snapshot
snap-c10-20261110). Implementation agent: Claude Code (W-E; AI-agent work, not SME/human verification). Every finding was
REPRODUCED first on a pre-round-10 copy with the auditor's / reviewer's own code; outputs identical to the reports
(`context revealed_repeat unseen_sure {'correct': 1, ...}`, `tracker_positive 0 benchmark_first_attempts 1`,
`all_family_revealed_mock True fresh 90 rejected []`, `after_expiry revealed_repeat prior_exposure`, `adaptive_ledger
['revealed_repeat', None] emerging`, `own_showing ... sibling revealed_repeat`, `low_score/nonfinite problem None ...
advanced demonstrated`, `unknown_version/wrong_concept ... demonstrated`, `fingerprints_equal True ...
session_detects_revision False evidence_blocker None`; MODES9: `web evidence_context verdict at +13h:
revealed_repeat`, `a_sure_correct ... B verdict: revealed_repeat`, `parse_score('750/900') -> accepted (83.3, ...)`,
7 scanner forms `[]`). After: `unseen_sure None`, `tracker_positive 0 benchmark_first_attempts 0`,
`all_family_revealed_mock False fresh 0 ['not_fresh']`, `after_expiry None None`, `adaptive_ledger [None, None]
demonstrated`, `own_showing ... sibling None`, `low_score ... inconsistent_record ... advanced emerging`,
`nonfinite ... inconsistent_record`, `unknown_version/wrong_concept [..., 'revealed_repeat', ...] absent`,
`fingerprints_equal False ... session_detects_revision True evidence_blocker unverified_version`; MODES9: every
verdict `None` at +13h / +3d, `a_sure_correct ... B: None` (a_wrong / a_guess_correct / a_mock_shown still
`revealed_repeat`), `750/900` refused, every scanner form caught, live web_app.py `[]`.

### Fixes
- CYC10-02 = MODES9-01 (high): the 12 h TTL no longer rewrites an owner tag. `collect_exposures` keeps ("open",
  owner) and only records an orphaned row past the TTL in `Exposures.expired_open`; `seen_ids` (selection and spacing
  holds) treats those as spent. Verdicts never read `expired_open`, so a completed answer keeps its own-showing
  exemption forever and every consumer agrees whether it collects with `now` (context, mastery, planner, tracker) or
  `now=None` (readiness `_exposure_times` / `mock_evidence`). Another attempt still sees an orphaned showing.
- CYC10-03 = MODES9-02: the family exemption covers the showings that BELONG to a member's own valid sure-correct
  answer (`evidence._covered`): the answer row, its own showing (tagged with its attempt id, at or before it), and a
  reveal-gate feedback row (`reveal_*` context, never a mock review; recorded in `Exposures.reveals`) whose most
  recent preceding non-reveal event of that member is the valid answer (the reveal that directly follows it,
  re-renders included). Any other showing blocks: a guess, a miss, an unsure answer, an invalid record, a different
  member, a mock showing or review, a plain ledger row.
- CYC10-05: only a VALID claim qualifies (`evidence._valid_confident_answers`): confidence "sure" and the shared
  status verdict eligible with re-derived correctness True (reviewed item, the shown / a ledger-known version, the
  bank's concept, valid timestamps incl. shown_at, not provisional). `Exposures.confident` was replaced by
  `Exposures.answers` (every study row, judged only when an exemption is considered).
- CYC10-01: the unit-wide rule also applies to use "first_attempt" (a member revealed less than retention_gap_days
  before -> `prior_exposure`) and to mock freshness (`readiness.mock_evidence`: an item whose family member was
  revealed in the gap before its answer is neither fresh nor unseen and counts as recently seen). Readiness first
  attempts (`mcq_evidence`) pass the unit index, so readiness, the tracker's benchmark inputs and mastery agree.
- CYC10-04: `pbq_score_problem(record, item)`: finite numbers only (inf / nan rejected); the grader's invariants
  (checked over 2,310 graded attempts on all 77 PBQs): every scored subitem correct <=> full task score <=>
  `__task__` true, status "correct" => full score; with the PBQ definition: task_scores name exactly its tasks, each
  task max = its points, max = total points, item_results name only its tasks. The definition check is applied when
  the record is on the current version (a changed version stays `unverified_version`).
- CYC10-06: `pbq_fingerprint` adds `_input_order`: the key order of every mapping inside the tasks (rule-table
  columns define the order of the typed fields), so a reorder changes the version. Older order-blind fingerprints
  (round-9 content form, MODES7-02 whole-record form) identify the current version only for PBQs without a rule table
  (documented residual for the other 71 PBQs: none of their mappings drives input parsing).
- MODES9-03: `benchmark_log.parse_score` refuses x/900 and any denominator above 200 ("looks like a scaled score");
  raw counts such as 68/90 and 150/200 are kept.
- MODES9-04: the scanner follows plain re-assignments to a fixed point (two-hop producer laundering), tracks raw bank
  / PBQ records assigned from `load_pbqs()` / `questions_by_id()` (incl. comprehensions and subscripts) and reports a
  WHOLE raw record (bare, `str()`, f-string, or through a key-holding field such as ['tasks']) handed to `st.*`,
  resolves `import pkg.module` dotted references, and folds `''.join([...])`. Field reads (q.prompt, p['title']) are
  not dumps. Docstring keeps "guard, not proof". Live web_app.py scans clean.
- Validity tool (`tools/mastery_validity_sim.py`): histories now carry the page's real rows (`page_rows`: a
  `reveal_<where>` row one second after every answer; Adaptive answers preceded by their owner-tagged showing and fed
  back as the page's exposure map); the MV-01 paragraph is computed from the measured T8c/T8e and familiar counts.
  `tests/test_round9_repairs.py` MV-01 tests use the same page-shaped histories (`page_shaped`).

### Tests
`tests/test_round10_repairs.py` (14 tests): on the pre-round-10 copy `FAILED (failures=14, errors=6)` (subtests
counted; every test fails); all pass on the final tree. `tests/test_reveal_gate.py` +1 test (7 forms; the
pre-round-10 scanner misses 7 of 7). `tests/test_round9_repairs.py` MV-01 tests are now page-shaped (the honest-answer
test fails on the pre-round-10 copy: MODES9-02). No threshold or other test changed.

### Found while re-measuring on page-shaped histories: the Adaptive page's own showing vs the spacing hold
With the real rows in the simulation, the HONEST adaptive transfer learner dropped from 294/294 to 277/294 intended
dimensions. Diagnosis (1.1-C03 application, Q0039 / Q3165 served one minute apart): `adaptive_session.after_answer`
judged the just-given answer on a record WITHOUT the page's attempt_id, so the Adaptive page's owner-tagged showing of
that item (written before display since round 8, MODES7-03) counted as a prior reveal; the answer was not eligible, the
12 h spacing hold found no first sure-correct answer, and a never-shown sibling of the same concept/dimension was
served minutes later (its first answer spent without spaced evidence). This affected the shipped page, not only the
simulation. Fix: `after_answer(..., attempt_id=)` stamps the page's attempt id on the record it judges, and
`page_adaptive` passes `state["attempt_id"]` (the id `ws.record_attempt` stores). Re-measured: 1.1 31/31 and 4.2 31/31
(were 29/31), inappropriate 0. Test: `test_round10_repairs.AdaptiveOwnShowingInAfterAnswerTests` (the hold fires for
the sibling; the pre-round-10 record shape is the control; fails on the old code with
`TypeError: ... unexpected keyword argument 'attempt_id'`). `tools/attainability_sim.py` never passes attempt_id or
owner rows, so this change is inert there (its round-10 run, made before this fix, is the final attainability figure).

### Results (fresh temp cwd; final tree)
- Core: `Ran 1428 tests in 4675.319s` / `OK (skipped=70)`. (An earlier full run, before the CX-1 fixture change
  below and the after_answer fix: `Ran 1427` / `FAILED (errors=1)`, the v5 reproduction fixture.)
- Web (.venv-web, 12 modules incl. test_round9/10_repairs): `Ran 146 tests in 264.601s` / `OK (skipped=1)`.
- Browser: `Ran 27 tests in 219.124s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- `tools/regenerate_reports.sh`: "reports regenerated".
- Mastery validity (committed `docs/completion/mastery-validity/report.{md,json}` refreshed; page-shaped histories):
  inappropriate promotions 0 for every learner, scripted and adaptive (round 9: adaptive familiar 15, memorizer 8,
  both attributed to L-1; why the page-shaped histories remove them was not separately diagnosed - C9 policy is
  unchanged); honest transfer scripted 2313/2314, adaptive 294/294; improver adaptive 137/294; T8c/T8e ok; C8 PASS; C2 and
  C9 PARTIAL (owner policy questions, unchanged). The MV-01 paragraph now states the measured status.
- Attainability (`--out` scratchpad, run before the after_answer fix, which is inert for this tool):
  `total 4619/4628 intended dimensions reached` (identical per objective to round 9).
- Intended fixture change: `tests/test_codex_fixes.CX1PbqSubitemEvidenceTests` (v5 reproduction) now uses a GENUINE
  grader record (a 10-item, 4-choice variant of PB-X with only S2 wrong: chance-corrected T1 score ~0.87 >= the 0.8 v5
  threshold) instead of a forged task score, which CYC10-04 rejects; its assertion (v5 credits A-C2 although its own
  subitem was wrong) is unchanged.
- data/user sha256 before and after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged).
  Nothing committed.

## 23. Repair round 11: root-cause correction C1-C5 (Codex cycle 11, Claude M7 MODES10, investigation U1) (2026-11-10)

Sources: `architecture-investigation.md` (RC-1..RC-9, C1-C5), `evidence-spec.md`, `docs/completion/codex/cycle11-
result.md`, `docs/completion/codex/modes10-claude-review.md`. Implementation agent: Claude Code (AI-agent work, not
SME/human verification; nothing here is independently verified). Traceability: `round11-traceability.md`; verdict diff:
`round11-verdict-diff.md`; B-27 numbers for the owner: `round11-b27-measurements.md`. No threshold changed; mastery v2
stays inactive; C2, C9, Option B and B-27 untouched (B-27: the current rule A stays installed, see below).

### Tests first
`tests/test_round11_workflows.py` + `tests/round11_harness.py`: a controlled clock (every engine `datetime.now()`), a
temp data dir, and the PRODUCTION writers in each page's order; Adaptive answers go through the real
`web_app.page_adaptive` under the recording Streamlit stand-in. On the pre-round-11 tree: `Ran 29 tests ... FAILED
(failures=27, errors=1)` (the error was a test bug, fixed and re-run on the old tree: `AssertionError: True is not
false`); every open finding's test failed, the honest timelines T3-T6 and the scenario tests passed. Exact failing lines
per finding are in the traceability table.

### Changes
- **C1 write-time provenance (additive fields only).** Reveal rows name the attempt they reveal and the version shown
  (`test_sessions._ledger_row(attempt_id=, content_fingerprint=)`, `reveal_exposure` 4/5-tuples, `reveal_gate.
  question_feedback(attempt_id=)` defaulting to an attempt-id `ref`, `pbq_feedback`, `session_item_feedback`,
  `record_review_reveal` via `test_sessions._answered_attempt`). `ws.record_adaptive_showing` records `session_id` and
  `content_fingerprint`. `page_adaptive` persists the record `after_answer` judged (`timestamp=record["timestamp"]`, U5).
  PBQ records store the learner's `responses` (`pbq.create_pbq_attempt(responses=)`, `ws.record_pbq_attempt`,
  PBQ Practice, mock submit, session PBQs). The CLI quiz records its printed key as a `reveal_cli_quiz` row
  (`main.save_quiz_attempt` -> `_record_cli_reveal`, next to the history file). `record_attempt` does NOT add
  `shown_at` (the owner-tagged Adaptive showing already carries that provenance, and a new `shown_at` would move the
  verdict window).
- **C2 one normaliser / validator.** `evidence.collect_exposures` now records every answer under its attempt key
  (`evidence.row_key`: attempt_id, else a legacy key from item + time) and every RECORDED owner link; reveal rows are
  tagged `("reveal", attempt)` (recorded) or `("reveal", ref, sitting)` (legacy: the exposure_id ref, else the sitting,
  resolved lazily by `evidence.owner_of` against the merged records, so a ledger-only exposure map merged later still
  resolves). `owner_of` accepts a link only to an existing, non-conflicting answer on the SAME item;
  `evidence.conflicting_ids` = ids on two answers, or linked from another item / session / version; such a record is
  `inconsistent_record` (exposure only) and its links are void (CYC11-02). `derived_correctness`: an unidentified
  version is `unverified_version` whatever outcome is claimed (CYC11-05). PBQs: `evidence.pbq_regrade_problem` regrades
  records that store responses and, for legacy records (`pbq_provenance` "legacy_derived"), recomputes the match /
  numeric task scores and caps multi-select scores from item_results (CYC11-04).
- **C3 one unit pass.** `_valid_confident_answers`, `_covered` and the timestamp adjacency are gone; `evidence.
  unit_mate_revealed` (old private name kept as an alias) excuses a mate's showing only when its validated owner
  qualifies under ONE predicate, `evidence.EXEMPTION_RULE` (`_qualifies`, computed per unit in time order and cached;
  installed: `status_valid` = rule A, the current authorised behaviour; `evidence` / `key_honest` / `none` exist for the
  owner's measurement). The attempt's own owner tags exclude showings of its OWN item only. `evidence.
  unit_previous_exposure` is the one "previous non-own exposure": mastery's delayed-retrieval mark
  (`concept_mastery` -> `prev_exposure` on each row -> `_spaced_evidence_marks`, CYC11-01), readiness
  `repeated_after_gap` (own tags excluded, X2) and mock freshness (`unit_mate_revealed`) consume it. Deleted:
  `mastery.revealed_repeat_rule` (no caller in src, tools or tests). Kept: `mastery._previous_exposure` (fallback for
  callers that pass bare rows to `_level`).
- **C4 symmetric consumers.** `learning.learning_state` asks the shared verdict for EVERY row; a status-blocked row
  shapes the review schedule only and never changes the item's evidence (CYC11-06). `readiness.validated_attempts` no
  longer accepts "future". `adaptive_session.after_pbq(exposures=)` (hold and sourcing) and `page_pbq` passes the
  exposure map (U8/X8). `planner._pick_pbq`: a PBQ shown in any mode is never "not tried yet"; its first attempt is the
  readiness one (X7).
- **C5 simulation on production writers.** `tools/mastery_validity_sim.py`: adaptive learners are page-written
  (`page_world`: temp data dir + controlled clock; `page_answer`: showing -> after_answer -> record_attempt with the
  judged time -> reveal gate; a new Adaptive session per sitting, earlier open showings closed); scripted learners
  keep in-memory histories but their reveal rows come from the production row builder; new `chain_memorizer` learner
  (MODES10-01 model) and an in-gap-acceptance metric; the evidence-class classifier no longer counts an answer's own
  showing as "previous" (it labelled every page-written answer `revealed_repeat`).
- **Lows.** MODES10-03: `benchmark_log.validate_record` rejects a stored scaled score (x/900 or a total above 200).
  MODES10-02: `tests/test_reveal_gate.py` follows `.get/.values/.items/...` accessors, loop / comprehension / walrus
  targets, `%` / `.format` / `json.dumps` / `__str__` renders and raw records stored in session_state (X8, a raw record
  passed to a helper's parameter, is still not followed; the docstring's "guard, not proof" stands).
- Not changed: units are still computed per consumer call (H-2 refuted on the installed bank); MODES8-01 legacy PBQ
  fingerprints (fail closed, documented); selection-only re-implementations (`seen_ids`, rescue guard).

### Where the investigation / spec were not followed (code evidence)
- Investigation C3 defines `prev_foreign` as excluding showings "owned by an earlier key-honest answer"; used for the
  delayed-retrieval mark that would make a sibling answered 2 days after its mate a "delayed" mark. Spec section 8.2
  says "previous NON-OWN exposure"; that (own excluded, excused mate showings still count) is what was implemented.
- Spec 7.2 says a contradictory id "taints the item"; taint would block the item and its whole unit forever. Implemented:
  the id's links are void and its record is `inconsistent_record` (fail closed for the contradictory records only).
- Spec section 2 also makes a stored MISS whose recorded answer is the key `inconsistent_record`; that contradicts the
  existing CYC7-02 test (`test_cyc7_evidence ... derived_correctness`, "kept as a miss") and no registered finding needs
  it, so it was not implemented (listed for the owner).
- Investigation migration: legacy reveal owners via `exposure_id.rsplit(":", 3)` misparses refs without a minute bucket
  and sittings containing ":"; implemented a prefix / suffix strip plus the sitting fallback (Adaptive Quiz and PBQ
  Practice write sitting = the attempt id).

### B-27 interim rule (owner condition: use C only if it blocks 0 honest answers)
Measured on the 48 page-written runs (round11-b27-measurements.md): rule C blocks 96 honest answers (improver 94,
forgetter 2; transfer 0, definitions 0), so **rule A stays installed**. T1/T2 (MODES10-01, U1) are `expectedFailure`
under A and pass under B/C/E (`FamilyChainRuleOptionsTests`). Totals: honest accepted A 2,409 / B 2,055 / C 2,313 / E
1,881; memoriser in-gap acceptances A 14 / 28 / 26 (memorizer / familiar / chain_memorizer), B and C 2 / 3 / 3, E 0.
E: 528 honest answers blocked, 205 only duplicating a credited unit, 323 a unit's first credit; 132 honest
demonstrated pairs lost, 10 new at_risk (FR-01 clearing blocked), retention 141 -> 128, readiness first attempts
1,392 -> 1,123.

### Verdict diff (round11-verdict-diff.md)
Test fixtures: 19,972 row verdicts judged old vs new; 18 differ, all registered (CYC11-02 / -03 / -05 IMPORTED rows,
one hook artefact). Page-written histories (48 runs, 26,887 rows): 0 verdicts, 0 mastery levels, 0 support statuses and
0 readiness figures differ.

### Results (fresh temp cwd; final tree)
- Core: `python3 -m unittest discover -s <repo>/tests -t <repo>`: `Ran 1459 tests in 5965.408s` / `OK (skipped=70,
  expected failures=2)` (the 2 expected failures are T1/T2 under rule A, B-27). Before the expectedFailure marks, a
  per-module parallel run of all 100 modules (with the old-vs-new verdict hook) had every module OK except
  test_round11_workflows (exactly T1/T2).
- Web (.venv-web, 13 modules: the 8 test_web*, test_round9/10/11, test_modes7_repairs, test_reveal_gate): `Ran 177 tests in 283.779s` / `OK (skipped=1, expected failures=2)`.
- Browser: `bash tools/run_e2e.sh`: `Ran 27 tests in 212.300s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
- `tools/regenerate_reports.sh`: "reports regenerated".
- Attainability (`tools/attainability_sim.py --jobs 12 --out` scratchpad): `total 4619/4628 intended dimensions
  reached` (same total as rounds 9 and 10; the tool passes no owner rows, so the ownership changes are inert there).
- Mastery validity (committed `docs/completion/mastery-validity/report.{md,json}` refreshed; page-written adaptive
  histories; 3,119 s): transitions 36/36; C1, C3-C7 PASS; C2 PARTIAL (owner policy question); **C8 PARTIAL** (new:
  page-written adaptive familiar 10 and chain_memorizer 12 inappropriate pairs; round 10's hand-built histories showed
  0); C9 PARTIAL. Honest: transfer scripted 2313/2314, adaptive 294/294; improver adaptive 147/294 (round 10 137/294).
  In-gap acceptances (end checkpoints): memorizer 14, familiar 28, chain_memorizer 26, transfer 257, improver 104,
  forgetter 163, definitions 4. The report attributes the family learners' pairs to L-1/L-1u (their strongest evidence
  class is a delayed same-item re-answer); the B-27 measurement shows 6 familiar and 4 chain_memorizer pairs also need
  in-gap family credit (they disappear under B, C or E). The round-10 "0 inappropriate for every learner" claim does not
  hold on page-written histories: it was the measurement artefact CYC11-01 / RC-7 described.
- data/user sha256 before and after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged).
  Nothing committed.

## 24. Repair round 12a: policy-free writer closure (K5) and one evidence context (K4) (2026-11-11)

Source: `root-cause-investigation-2.md` (RX-1..RX-7, K1-K7, Q1-Q9), policy-free scope only. Implementation agent:
Claude Code (AI-agent work; not SME/human verification; nothing here is independently verified). Not started (waiting
for the owner): the convergent K1-K3/K6/K7 round (Q1-Q8); the exemption scope (MODES11-01, Q4; B-27/B-28 pending);
support / schedule coupling (CYC12-05, Q3); the mock PBQ evidence source and `pbq_evidence`'s tie-break (CYC12-01, Q7:
flagged, unchanged). No threshold, policy, existing test or learner file changed.

### Tests first
`tests/test_round12a.py` (18 tests). On the pre-round-12a tree: `Ran 18 tests ... FAILED (failures=14, errors=1)`;
exact lines in `round11-traceability.md` ("Round 12a additions").

### Changes
- **K5 writer closure.** `test_sessions._commit_reveal` (the fixed-form immediate reveal, MODES11-02) and
  `sequential_answer` pass `(index, item, kind, attempt_id, fingerprint)`; `record_mock_reveal` records the versions;
  `reveal_exposure` / `_exposure_rows` take `ledger_path=` so the CLI writes next to its own files. CLI: `run_pbq`
  stores `responses` and the fingerprint and records the printed solutions as an owned reveal; `run_mock` stores the
  mock PBQ `responses` and records the printed review (`record_mock_reveal`) before the report;
  `run_adaptive_session` writes the owned showing (session + fingerprint; written when the learner responds, stamped
  with the display time, so a session closed at the prompt creates no file) and the owned reveal, and passes
  `after_answer(attempt_id=)`. `web_service.record_adaptive_showing(timestamp=)`.
  The closure test enumerates writers BY INSPECTION (AST over src/): every reveal-writer call passes 5-tuples; every
  `record_pbq_attempt` call passes `responses=` and `content_fingerprint=`; every direct `record_exposures` caller is in
  a classified list (a new one fails); every CLI function that displays a key records its reveal (or is listed with
  the reason it needs none). Behaviour tests drive each mode's production writer: the four fixed-form modes
  (immediate), end-feedback review, Sequential, Adaptive (real page), PBQ Practice, the web mock PBQ writer, CLI quiz,
  CLI PBQ, CLI mock, CLI adaptive.
- **K4 one evidence context.** `evidence.consumer_context(questions, study, pbq, mock, ledger, session_showings,
  extra=, now=, families=, dedupe=, passthrough=)` is the one constructor of a consumer's inputs (exposures merged as
  the consumers did, lazy units, CDX1-09 de-duplicated rows); `EvidenceContext` gained `unique`, `previous_exposure`,
  `unit_previous_exposure`, `mate_revealed`, lazy `units` / `unit_index`, `study_rows` / `pbq_rows`. Migrated:
  mastery.concept_mastery / spacing_holds, readiness.validated_attempts / mcq_evidence / pbq_evidence / _exposure_times
  / mock_evidence (local `others()` -> `ctx.previous_exposure`) / acronym_evidence, readiness_tracker, planner,
  mastery_v2, web_service.exposure_map, exam_cli. AST allowlist test: outside evidence.py nothing calls
  collect_exposures / all_exposures / exposure_times / UnitIndex / unit_map / previous_exposure / unique_attempts /
  unit_previous_exposure / unit_mate_revealed / `.merged()`; the one listed exception is
  `mastery.reachability` (static bank analysis). CYC12-06: `repeated_after_gap` uses the unit's previous non-own
  exposure.
- **Crash (q5).** `mastery.concept_mastery` turns answers of incomparable types into a `HistoryFormatError`
  (spec 11.4); `web_app.run` shows any `HistoryFormatError` from a page as an error instead of a traceback.
- Not changed: `mastery._previous_exposure` (fallback for callers that pass bare rows to `_level`); the status-only
  verdict calls without exposures (C4/C16/C17: the conflicting-id rule belongs to K2/K3, Q1/Q2).

### Old-vs-new consumers (round12a-verdict-diff.md)
48 page-written histories: 70 differing figures, all `repeated_after_gap` (1,721 -> 1,220 rows: the 501 the
investigation predicted). Fixtures: 13,009 consumer calls re-run by the old consumer; differences only in the
CYC12-06 bucket (3 calls) and one hook artefact (a test-patched policy version).

### Results (fresh temp cwd; final tree)
- Core: `Ran 1477 tests in 5953.284s` / `OK (skipped=70, expected failures=2)` (the 2 are round 11's T1/T2 under rule A,
  B-27). (The AST allowlist in test_round12a was tightened to its one remaining exception after this run started; the
  tightened test passes.)
- Web (.venv-web, 14 modules: the 8 test_web*, test_round9/10/11/12a, test_modes7_repairs, test_reveal_gate):
  `Ran 195 tests in 347.261s` / `OK (skipped=1, expected failures=2)`.
- Browser: `Ran 27 tests in 222.671s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- `tools/regenerate_reports.sh`: "reports regenerated".
- Attainability (`--jobs 4 --out` scratchpad): `total 4619/4628 intended dimensions reached` (unchanged).
- Mastery validity (committed report refreshed, 4,210 s): transitions 36/36; C1, C3-C7 PASS; C2, C8, C9 PARTIAL;
  every per-learner figure identical to round 11 (the K4 migration changes no mastery figure).
- data/user sha256 before and after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged).
  Nothing committed.

## 25. Repair round 13: the convergent round (owner decisions of 2026-11-11; K1-K7) (2026-11-11)

Sources: docs/completion/resume-checkpoint.md "OWNER DECISIONS — 2026-11-11" (Q1-Q9, the stored-wrong-answer rule,
B-27/B-28 and C2/C9/Option B still pending), `root-cause-investigation-2.md` (RX-1..RX-7, K1-K7, P1-P7).
Implementation agent: Claude Code (AI-agent work; not SME/human verification; nothing here is independently verified).
No threshold changed; mastery v2 stays inactive; `EXEMPTION_RULE` stays "status_valid" (B-27/B-28 undecided).

### Spec first
`evidence-spec.md` encodes the decisions: 2.0/2.1 (closed schema, quarantine, the stored-wrong-answer rule), 5.4 (Q4
scope; reconciles 5.4 with 7.3), 6.4 (Q2/Q3; reconciles 2 with 6.4), 7.2-7.4 (links, Q6, the Q1/Q8 trust boundary), 9.3
(Q7), 10.5 (Q3), 11.4, 12 (status), 13.1 (C9 labels), 16 (decision log), 17 (Q9).

### Tests first
`tests/test_round13.py` (19) and `tests/test_round13_properties.py` (P1-P7 with the schema-row sensitivity check,
seed 20261111, 1,000 P1 cases). Pre-round-13 tree: `Ran 19 tests ... FAILED (failures=15, errors=10)` and `Ran 10
tests ... FAILED (failures=2, errors=4)`; exact lines in `round11-traceability.md` ("Round 13").

### Changes
- **K1/K2 (Q1, Q5, the stored-wrong-answer rule).** `evidence.conforming(item, record, kind)` runs ONE closed schema
  table (`MCQ_SCHEMA`: cleaned, confidence, attempt_id, fingerprint_type, version, concept, answer, outcome,
  derived_sure_correct; `PBQ_SCHEMA`: cleaned, confidence, attempt_id, fingerprint_type, version, scores, regrade).
  `attempt_verdict` runs it FIRST; `NONCONFORMING_BLOCKERS` = inconsistent_record, unverified_version,
  concept_mismatch, invalid_shown_time, malformed_field (new). The stored answer is canonical: a stored outcome that
  disagrees with it in either direction, or an unusable answer, rejects the record; `derived_correctness` now only
  derives. `history.clean_attempt` marks its in-memory copy, so a cleaned non-scalar row stays malformed. A record
  dated before an invalidating revision with an unknown fingerprint is still `superseded_version` (a status).
- **Cross-record (X1/X2, CYC12-02/03).** One identity per record (attempt id, else item + time): exact copies collapse,
  any other payload under one identity rejects all of them, in any order (`Exposures.add_record`, `unique_attempts`).
  `owner_of` validates each LINK against the row's recorded fingerprint and session (`Exposures.meta`); a failed link
  leaves the row unowned and never invalidates the named answer (round 11 had invalidated it). `conflicting_ids` is
  identity only.
- **K3 / Q2.** `learning._learning_state` skips non-conforming rows entirely; `learning.conforming_rows` filters the
  review schedule and every due-queue function (`review_schedule(questions=)`). `EvidenceContext.rejected` keeps the raw
  records for diagnostics (no credit, no penalty).
- **Q3 (CYC12-05).** Support is each item's latest ACCEPTED answer (its own time when sure-correct; an accepted miss
  clears it); non-evidence answers never touch it; no due-date inheritance.
- **Q7 (CYC12-01).** `readiness.pbq_evidence` takes first attempts from native PBQ rows only (the reconstruction and
  the readiness.py tie-break are gone); `mock_evidence` rejects a mock whose PBQ points differ from the native row
  (`item_inconsistent_record`) or whose answered PBQ has none (`item_pbq_unverifiable`).
- **Q6.** A legacy reveal is owned only through the exact exposure_id answer reference (no sitting fallback).
- **K6 / Q4 (MODES11-01).** `evidence.own_answer_exempt(exposures, member, x, tag, owner, units)`: the owner's showing
  (before the answer), its answer row, and only an immediate-feedback reveal in the answer's sitting, after the answer,
  within `OPEN_LEDGER_ROW_TTL`, before any other unit event and before the sitting's next answer. Used by
  `unit_mate_revealed` and the key-honest option; results / review pages never renew it.
- **Q9.** `evidence.display_fingerprint`, `content_baseline`, `load_content_baseline`, `revision_integrity`; committed
  `src/security_plus_engine/data/content_baseline.json` (5,224 MCQs, 77 PBQs) from `tools/content_baseline.py`.
- **C9 labels.** `evidence.evidence_kind` / `EVIDENCE_KIND_TEXT`; tracker accounting `evidence_kinds`; BLOCKER_TEXT
  wording ("spaced-review practice ... not new independent mastery evidence"). The seven-day rule is unchanged.
- Crash fix: `Exposures.add_record` no longer hashes a non-string `mode` (a list-valued PBQ mode crashed mastery).

### Existing tests changed (each contradicted an owner decision; intent kept)
| Test | Decision | Change |
|---|---|---|
| test_cyc7_evidence CYC702 `test_verdict_carries_bank_concept_and_derived_correctness` | stored-wrong-answer rule | a stored miss whose answer is the key: `(True, False)` -> `(False, "inconsistent_record")` |
| test_cyc7_evidence CYC702 `..._malformed_attempts_give_no_evidence` | Q2 | the concept's learning status `"learning"` -> `None` (rejected rows no longer schedule) |
| test_cyc7_evidence CYC701, test_cdx0_evidence CDX005 / CDX108, test_readiness_rm RM06 | Q7 | the mock fixtures carry the native PBQ row the mock submit writes |
| test_learning alias/revision, adaptive order | Q5/K2 | rows on an item of the concept they name; the double's row carries its own key |
| test_mastery large history | CYC12-03 | 10,000 exact copies instead of contradictory same-instant rows |
| test_mastery PBQ odd fields, list-valued confidence | Q1 | malformed rows give no evidence (were "missing") |
| test_progress, test_web_service, test_web_app fixtures | Q5 | the fixtures store the answer every writer stores |
| test_retired_and_review_queue FV-02 non-scalar | Q1/Q2 | outputs equal those of a history without the malformed rows (were: with them "cleaned") |
| test_final_learner_scenarios malformed / corrupted rows | Q1/Q2/Q5 | per-item keys in the fixture; malformed rows never schedule and are never evidence |
| test_round9_repairs `page_shaped` | Q6 | exact exposure_id answer reference (the pages' format) |
| test_round12a string-answer crash | Q5/K3 | the row is rejected before mastery (no crash, no error) |
| test_codex_fixes CX2 same-instant duplicate | CYC12-03 | contradictory same-instant rows are both rejected: `emerging` |
| test_simulations provisional inflation (mixed runs) | CYC12-03 (X1) | the fake rows carry their own attempt ids |

### Diff (round13-verdict-diff.md) and compatibility (round13-compatibility.md)
48 page-written histories: 0 verdict, 0 mastery, 0 readiness changes; 5 support figures (Q3, forgetter); labels.
Legacy-shaped copies: identical (0 attributable to Q6). Fixtures: 100,187 row verdicts, 1,409 differ in 27 tests, all
registered.

### B-27 re-measured (round13-b27-measurements.md)
Under the corrected system (48 runs generated by round 13, and the round-12a runs judged by round 13: identical totals,
equal to round 11's): honest accepted A 2,409 / B 2,055 / C 2,313 / E 1,881 (blocked vs A: 354 / 96 / 528); in-gap
acceptances memorizer / familiar / chain_memorizer A 14 / 28 / 26, B and C 2 / 3 / 3, E 0. T1/T2 still accepted under A.
Q4 alone closed 0 of the Adaptive-page gap (those reveals are same-sitting immediate feedback); it closes the
reopened-results-page path (MODES11-01), which the Adaptive-only simulation cannot size.

### Results (fresh temp cwd; final tree)
- Core: `Ran 1506 tests in 6430.785s` / `OK (skipped=70, expected failures=2)` (the 2: T1/T2 under rule A, B-27).
- Web (.venv-web, 15 modules: the 8 test_web*, test_round9/10/11/12a/13, test_modes7_repairs, test_reveal_gate):
  `Ran 214 tests in 400.233s` / `OK (skipped=1, expected failures=2)` (an earlier run of the same set:
  `FAILED (failures=1)` on a test_web_app fixture without its answer, then updated: listed above).
- Browser: `Ran 27 tests in 249.132s` / `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after".
- `tools/regenerate_reports.sh`: "reports regenerated".
- Attainability (`--jobs 5 --out` scratchpad): `total 4619/4628 intended dimensions reached` (unchanged).
- Mastery validity (committed report refreshed, 6,220 s): C1, C3-C7 PASS; C2, C8, C9 PARTIAL; every per-learner figure
  identical to rounds 11 and 12a.
- data/user sha256 before and after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged).
  Nothing committed.

### Still open
B-27/B-28 (A/B/C/E: owner), C2, C9 (beyond labels), Option B; MODES8-01 legacy PBQ fingerprints (fail closed); the
owner's real history was not censused (data/user is never read), so its compatibility effect is unmeasured.

## 26. Repair round 14: one ingest step, the version graph, writer-declared reveal kinds (investigation #3 §9) (2026-11-11)

Sources: `root-cause-investigation-3.md` (R3-1..R3-8, §9 Stage A + Stage B), the resume-checkpoint "OWNER DECISIONS — 2026-11-11"
and, received during the round, the **OQ-1 owner decision 2026-11-11** (evidence-spec §16). Implementation agent: a FRESH Claude
Code implementer (not the rounds 11-13 implementer); AI-agent work, not SME/human verification; everything is FIXED-LOCALLY
(pending independent verification). No threshold changed; mastery v2 stays inactive; `EXEMPTION_RULE` stays "status_valid";
B-27/B-28 (T1/T2 still expectedFailure), C2, C9 (seven-day rule unchanged) and Option B untouched.

### Approach (general rule, not the auditor's instance)
Tests first (`tests/test_round14.py`, `tests/round14_support.py`, `tests/test_web_round14.py`), run on the unchanged tree and
saved before any source change (traceability "Round 14"). The consumer REGISTRY (`round14_support.CONSUMERS`, 15 consumers:
learning_state, review_schedule, due now/+3 d, due queue, next review, concept_mastery, readiness, pbq_evidence, tracker, study
plan, progress, Adaptive start, every accepted record's verdicts in all uses, the web dashboard) drives the neutrality, order
and type-space fuzz oracles; `DIAGNOSTIC_PATHS` lists the only outputs allowed to report rejected rows.

### Stage A
- **A1 (MODES12-01, R3-6).** `mock_exam.pbq_points(weight, fraction)` is THE derivation: `score_session` writes it and
  `evidence.mock_pbq_problems` checks the stored points against it from the accepted native row's STORED fraction (max = the
  PBQ weight; the native max = the PBQ's points). Honest full / partial / blank mocks (web page, web and CLI writers) qualify;
  answering PBQs can no longer turn a qualifying mock into a rejected one.
- **A2 (CYC13-05, MODES12-03, R3-7) + OQ-1.** The version graph (spec §18.1): `version_path`, `version_class`,
  `version_key`, `answered_fingerprint`; every ledger row carries `key_preserved`, `previous_key_index`, `key_index_after`
  (computed from each revision's batch before/after content, fingerprints verified: `tools/revision_key_preserved.py`, and
  `tools/seed_content_revisions.py` writes the same). Integrity is path-based (display chain for display-only edits);
  `tools/content_baseline.py` refuses to write while its check fails. OQ-1 (owner decision received mid-round, 2026-11-11,
  implemented directly; the interim named switch `SUPERSEDED_SCHEDULE_ROLE` was removed): a valid superseded-version record
  is historical practice (schedules by its stored outcome, never mastery, never graded with the current key, checked against
  its own recovered key); unknown versions and own-key contradictions are rejected from both. The round-13 time model for an
  unidentified RECORDED fingerprint is gone; a legacy record without a fingerprint is placed by time
  (`evidence.record_version`); a time-only invalidating row (it names no version) still supersedes legacy records.
- **A3 (MODES12-02, R3-8).** Writers declare `reveal_kind` (immediate / results / mock_review); legacy rows map through the
  closed table `evidence.LEDGER_CONTEXTS`; unknown names fail closed. Completeness tests over every writer and every reveal call.
  String-semantics sites (investigation §7 table): removed at #1 `_immediate_reveal`, #2 `collect_exposures`, #3 the writer
  (`reveal_exposure` now writes the kind), #5 `_row_session` (exact `adaptive_open` context + closed format), #10 PBQ sort key
  (canonical payload). Kept, with reasons: #4 `_legacy_reveal_ref` (parses the one legacy exposure_id format, Q6 exact
  reference); #6/#13 typed tag tuples; #7/#8 the mock sitting convention (exact set membership); #9 the native-row link
  (`attempt_id == mock-<started_at>-<pbq>` OR equal shown_at, both written by the same writer); #11 `G-` generated ids
  (generation.py's id convention); #12 `row_key` synthetic legacy key (HYPOTHESIS-only aliasing, no writer); #14 display text.

### Stage B
- **B1 (CYC13-01/03, N2, fuzz).** `evidence.accept_rows` runs L1 schema (new row `field_types`; item-free rows run without an
  item), L2 time, L3 identity GROUPS (attempt id OR item+instant, union-find, any order; exact copies collapse) once, inside
  `build_context` / `consumer_context` (which now needs the bank: the installed one by default). L4 link facts are grouped
  (`Exposures.add_meta`); L5 mock checks (`mock_pbq_problems`). `EvidenceContext.accepted_study / accepted_pbq / rejected /
  accept() / rejected_count() / judge()`; rejected rows are bare showings (tag `("rejected",)`). Nothing a malformed field
  holds raises.
- **B2 (CYC13-04, N3).** Every keep-first map replaced: meta conflicts are unowned; the PBQ first slot and the learning replay
  break ties by the canonical payload; accepted lists are in canonical time-then-payload order; `Exposures.instants` (dead) gone.
- **B3 (CYC13-02, N1).** Review schedule and due queues, progress (rejected count apart: OQ-2), tracker, study plan, Adaptive
  selection reads, PBQ and mock readiness, the own-reveal sitting logic and mastery read accepted records;
  `learning.conforming_rows` deleted.
- **Found by the 1,000-case neutrality oracle during the round (fixed).** The tracker, planner and study-plan due queues
  and Adaptive selection pre-filtered rows (bad time, non-string concept) BEFORE the ingest step, so an honest row whose
  broken copy shared its attempt id was accepted there but rejected by the context (seed 101: 16, seed 102: 8 violations in
  486 cases each, e.g. `('mcq', 'timestamp', 'tracker', ['/concepts/3.4-C27/due_now', ...])`,
  `('mcq', 'concept_id', 'adaptive_start', ['/explanation', '/question_id', ...])`). Every record now reaches the ingest
  step unfiltered; regression variants `dup_id_bad_timestamp`, `dup_id_int_concept` in `NeutralityTests`.
- **B4.** AST guards: no `attempt_verdict(` outside evidence.py (all consumers through `ctx.verdict` / `ctx.judge`); consumers
  read only record fields the schema types (`evidence.RECORD_FIELDS`); the rejection-rule registry with an honest-acceptance
  test per rule (rules enumerated from the code tables).

### Existing tests changed (each with the decision that requires it; no assertion deleted)
| Test | Decision | Change |
|---|---|---|
| test_round9_repairs `page_shaped` (used by round 9/10 tests) | A3 closed reveal table | default `where` "study" -> "adaptive_quiz" ("study" was never a production writer's context; an unknown name now fails closed). Rows keep the legacy shape |
| test_round10_repairs `Cyc1003...test_real_writer_and_gate_flow` | A3 | `where="study"` -> `"adaptive_quiz"` (a production page context) |
| test_round13 `LinkContradictionTests.test_legacy_reveal_is_owned_only_through_an_exact_answer_reference` | A3 | legacy context `reveal_study` -> `reveal_adaptive_quiz` |
| test_round13 `RevisionIntegrityTests.test_an_unrecorded_content_change_is_detected...` | A2 (a row documents a TRANSITION) | the recording row also carries `fingerprint_after` (naming only the old version no longer waives the change) |
| test_codex_fixes CX3 `revisions()` helper | A2 (unknown `key_preserved` = not preserved) | the synthetic row states `key_preserved: true` |
| test_round13_properties `MUTATIONS` | B4 (new schema row `field_types`) | one operator ADDED (`session_id_int`) so the sensitivity check P1s covers the new row; nothing removed |
| test_progress `CompatibilityTests.test_other_semantic_revisions_never_count` | B1 identity groups (CYC13-03) | the rows get distinct times (three different payloads on one item at one instant are one contradictory group) |
| test_progress `test_production_https_alias_reports_under_4_5` | OQ-2 / Q5 | the fixture row carries the answer every writer stores (a stored miss without its answer is rejected, so no longer practice) |
| test_web_app `test_analytics_lists_untested_areas_and_coverage` | OQ-2 / Q5 | same: the fixture row carries its answer |
| test_simulations `ProvisionalInflationTests` | B1 identity groups | the fake rows are stamped 1 s after the real rows they mirror (same item and instant, different payload = contradiction) |
| test_readiness_tracker `test_status_blocked_answers_are_excluded_by_reason` | OQ-1 owner decision | the pre-revision answer records the DOCUMENTED old fingerprint (an unknown fingerprint is now `unverified_version`, excluded from both) |
| test_test_sessions `test_pre_revision_and_provisional_attempts_stay_exposure_only` | OQ-1 owner decision | same |

### Results (fresh temp cwd; final tree)
- Core (`python3 -m unittest discover -s <repo>/tests -t <repo>`, final tree): `Ran 1549 tests in 5864.475s` /
  `OK (skipped=73, expected failures=2)` (the 2: T1/T2 under rule A, B-27). An earlier full run on the tree before the
  last fix (pre-filters): `Ran 1549 tests in 8227.116s` / `OK (skipped=73, expected failures=2)`.
- Web (`.venv-web/bin/python -m unittest discover ... -p 'test_web*.py'`, final tree): `Ran 90 tests in 396.493s` /
  `OK (skipped=1)`.
- Browser (`bash tools/run_e2e.sh`, final tree): `Ran 27 tests in 238.409s` / `OK`; "data/user unchanged: 2 file(s), sha256
  identical before and after".
- New-test failing-before runs (unchanged tree): test_round14 `Ran 37 tests in 222.801s` / `FAILED (failures=33,
  errors=9)`; test_web_round14 on the pre-round-14 `src/` `FAILED (failures=2, errors=1)`; OQ-1 tests on the pre-round-14
  `src/` `Ran 7 tests ... FAILED (failures=5)`; type-space fuzz `14` crash keys (traceability "Round 14").
- Oracles: type-space fuzz seed 20261111 (in the suite) and fresh seed 777: `calls 2100 unhandled 0`; neutrality + order,
  seeds 101/102 x 500 cases (486 buildable each) x 15 consumers: `violations 0` (first run: 16 / 8, fixed: see above).
- `tools/regenerate_reports.sh`: "reports regenerated".
- Attainability (`tools/attainability_sim.py --jobs 4 --out` scratchpad): `total 4619/4628 intended dimensions reached;
  13433 s` (unchanged).
- Mastery validity (`tools/mastery_validity_sim.py --jobs 6 --keep-histories`, committed report refreshed): C1, C3-C7 PASS;
  C2, C8, C9 PARTIAL; report.json identical to the round-13 snapshot's apart from timing fields.
- B-27 (`tools/round11_b27_measure.py` on the 48 new runs, new tree and pre-round-14 tree: byte-identical outputs): honest
  accepted A 2,409 / B 2,055 / C 2,313 / E 1,881; in-gap memorizer / familiar / chain_memorizer A 14 / 28 / 26, B and C 2 / 3 / 3,
  E 0. UNCHANGED from round 13. `EXEMPTION_RULE` stays "status_valid".
- Consumer-output diff: `round14-verdict-diff.md` (175-history corpus + 48 runs; every change explained).
- The validity / attainability runs started before the last fix (callers' pre-filters); that fix only affects histories
  with a rejected record sharing an identity with an honest one, which no synthetic honest learner writes (the 48 runs have
  0 rejected records in both trees).
- data/user sha256 before and after: 5bc5c31d... progress.json, aa06d385... study_history.json (unchanged; never read).
  Nothing committed.

### Still open
B-27/B-28 (owner), C2, C9 (beyond labels), Option B; MODES8-01 legacy PBQ fingerprints (fail closed); `_legacy_reveal_ref`
remains a parser of the one legacy exposure_id format (ambiguous when a sitting contains ":"; fails closed); the owner's real
history was not censused (data/user is never read), so the real-world effect of OQ-1 / OQ-2 / the stricter type layer on it is
unmeasured. Independent verification of everything above is pending.
