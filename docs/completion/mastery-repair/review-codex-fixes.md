# Independent verification of the Codex CX-1..CX-4, CX-6, CX-7 fixes (2026-11-08)

Verifier: an independent, read-only Claude Code agent. It did not write these fixes. This is AI-agent verification,
not SME or human verification. The only file it edited is this one. Every script ran from a fresh `mktemp -d`
working directory, with `SPE_DATA_DIR` set to a fresh temporary directory and
`PYTHONPATH=/home/kassemi/projects/security-plus-engine/src`. `data/user/` was not read. Nothing was committed or
installed. The verifier used its own synthetic histories (scripts in the session scratchpad: `cx1.py`, `cx2.py`,
`cx2b.py`, `cx2c.py`, `cx3.py`, `cx4.py`, `cx6.py`, `cx7.py`, `reach.py`), not `tests/test_codex_fixes.py`. The
installed `evidence_levels.json` (4,226 items, 718 concepts) and `pbq_subitems.json` (77 PBQs) were used.

## Verdicts

| ID | Verdict | Summary |
|---|---|---|
| CX-1 | VERIFIED | Concept credit now comes only from correct, mapped subitems. |
| CX-2 | PARTIAL | The rule and every selection path are fixed. Some display-only mastery callers do not pass mock and ledger exposures. |
| CX-3 | VERIFIED (mechanism) | The ledger audit below finds disagreements on which revisions should invalidate. |
| CX-4 | VERIFIED | Provisional exposure marks an item as seen in readiness, mocks and adaptive selection. |
| CX-6 | VERIFIED | Mastery, readiness and coverage use one accessor and agree on all 4,226 items. There is one residual heuristic user. |
| CX-7 | VERIFIED | Abandoned mock items are written to the exposure ledger and are not unseen afterwards. |

### CX-1: PBQ-0073, T1 all correct except F2 (installed map, default arguments)
- `task_scores T1 [4.5833, 5, 'partial']` and `item_results T1 F2: False`.
- 2.2-C04 (image-based) gets `application False` and a pbq-dimension fraction of 0.0. That is a miss, not credit.
- 2.2-C13 (Bluetooth) has no entry. No subitem maps to it.
- v6 credited: 2.2-C02, C05, C06, C08, C10, C12, C16, C29.
- The v5 reproduction credited 2.2-C01, C03, C04 and C13 (the original defect).
- Concepts whose T2 subitems were left unanswered (C07, C11, C14, C15) get a miss. This is conservative.
- `after_pbq` uses subitem fractions for remediation only.
- Doc slip: engine-notes §9 calls 2.2-C16 "Bluetooth". 2.2-C16 is Managed service providers; Bluetooth is 2.2-C13.

### CX-2: Q0025 and Q1045 (both understanding) answered one minute apart
- With the pair alone the level is `emerging`.
- Repeats that do not supply spacing leave it `emerging`: a repeat on day 1; repeats every 6 days; an unsure answer
  on day 9; a provisional showing on day 6 followed by a sure-correct answer on day 9.
- A sure-correct answer on day 9 (genuine delayed retrieval) gives `demonstrated`. Under the v5 reproduction the same
  history stays `emerging`.
- So understanding can now be demonstrated by delayed retrieval, and only that way, **when exposures are passed**.
  - With a mock showing on day 6 passed as `exposures=`, the result is `emerging`, which is correct.
  - With the default `exposures=None`, the result is `demonstrated`. Mock answers are not written to study history,
    so the mock showing is invisible.
- Callers that omit exposures:
  - `web_app.py:928` (Readiness page stage counts);
  - `web_app.py:977` (Objective Mastery page);
  - `study_plan.py:49` (Today plan).
- Effect: those pages can show a dimension as demonstrated where the adaptive engine, which passes exposures,
  does not. **PARTIAL.**
- Selection paths were checked with a pool of {Q0025 seen 1 minute ago, Q1045 held}:
  - `start()` returns `none`, not Q1045 (second pass fixed).
  - `after_answer` returns `none`.
  - `filter_spacing_holds` (CLI quiz, review and `--study` module assessment, through `run_quiz`) drops Q1045.
  - The web `adaptive_queue` keeps only Q0025.
  - The web `review_queue` serves due (seen) items only.
  - After 12 h 5 min, `start()` serves Q1045.
  - The web Study page serves only unsaved knowledge checks.
  - `after_pbq` and the CLI quiz filter omit exposures. This only adds holds, so it is conservative.

### CX-3: content versions and retired items
- Q1194 old version: the fingerprint of the old version is listed in the ledger, and `revised_at` is
  2026-11-08T22:25:41Z.
- A legacy sure-correct row with no fingerprint, before `revised_at`, gets blocker `superseded_version`. It gives no
  mastery evidence and is not in `readiness.validated_attempts`.
- A row carrying the old fingerprint after `revised_at` is also blocked.
- A later answer to the current version counts in mastery. Readiness reports it as `repeated`, not unseen, so the
  old exposure is still respected.
- Retired Q2285 (2.3-C01): its attempt is absent from mastery evidence (only Q3072 is listed). `readiness()` counts
  1 unseen attempt, Q3072 only.

### CX-4: a provisional, revealed attempt on Q0025, then a validated sure-correct attempt
- `mcq_evidence` and `readiness()` both report unseen 0 and repeated 1.
- `assemble_form` marks the item `unseen: False`.
- `sourcing.choose` picks Q1045 instead.
- `unseen_inventory` drops Q0025 (medium 5 → 4).

### CX-6: one accessor for mastery, readiness and coverage
- All 4,226 eligible items have a reviewed level. There are 0 label fallbacks and 0 levels for ineligible items.
- `mastery.dimension_for`, `readiness._level` and `coverage_matrix.item_level` (object and dict forms) agree on
  4,226/4,226 items.
- Residual: `acronym_coverage.py:219` still classifies "applied" acronym items with `assessment_demand.classify`.
  `readiness._demand` is report-only.

### CX-7: an abandoned web mock
- The learner saves three times (positions 0, 1, 2; item 1 answered) and never submits.
- The ledger holds exactly the 3 items that were shown. No row has a credit field.
- `exposure_map` is the same set of 3 items.
- A new form marks all 3 as `unseen: False`.
- Readiness counts a later study attempt as repeated 1 and unseen 0 (the control without the ledger gives unseen 1).
- `sourcing.choose` and `start()` avoid the shown item.
- The CLI keep-aside path and the set-aside path for corrupt files also record exposures (code read). The CLI and
  web readiness both pass the ledger.

## Reachability with the installed files (`mastery.reachability(main.QUESTIONS)`)
- 718 concepts. 4.1-C01 is a reserved historical ID.
- 718/718 are complete for their intended levels.
- `fallback_items` = 0, and there are no concepts without a core dimension.
- Every intended own-basis dimension has at least 2 MCQ items: understanding 718, application 718, advanced
  160/160 intended.
- No dimension depends on a PBQ or on the label fallback.
- Foundational is "implied" for 592 concepts, which is the existing v3 rule.
- `validate_subitem_map` returns 0 errors.

## content_revisions.json audit
The ledger has **17** invalidating rows, not 18. Engine-notes §9 and the brief both say 18: 4 final + 1 acceptance +
1 Q1194 + 8 contradictions + 3 consistency2 = 17. Each applied revision's before and after text was read.

Agreements:
- Invalidating, agreed: Q1194, Q5212, Q1728, Q1303, Q2117, Q3473, Q6138, Q6224, Q0691, Q2269, Q2066, Q2808,
  Q2809, Q3283.
- Not invalidating, agreed: Q1204, Q0014, Q0016, Q0023, Q0025, Q0029, Q0031, Q0033. These are wording-only key
  edits.

Disagreements:
1. Rows marked invalidating where the key's meaning did not change (over-conservative):
   - **Q1831**: the key "set (clear) expectations for secure behavior" is unchanged in meaning. Only a distractor was
     replaced.
   - **Q2551**: the same option and the same ALE arithmetic. Only the conclusion's wording was narrowed.
   - **Q4853**: "does not by itself" became "typically does not"; the same answer.
   - Invalidation discards correct answers too. It is also inconsistent: other distractor-fix items, such as Q1705,
     Q1112 and Q5734, were not invalidated.
2. Assessment items **missing** from the ledger, where a stem-only revision changed what the unchanged key asserted.
   The seed tool and the test only look at changes to the key text, so these cannot be caught:
   - **Q2073**: the old version keyed employee personal details as Sensitive. This is the same misclassification
     for which Q2808 and Q2809 were invalidated.
   - **Q2081**: the old Private example mixed in business "internal-only notes".
   - **Q1324**: the old version keyed cryptomining for CPU **and** bandwidth saturation, which contradicts the
     2.4-C36 lesson.
   - **Q1726**: the old version taught that "the strictest rule governs". This is the over-simplification that was
     invalidated in Q1728.
   - Weaker cases: **Q1192** (the old stem asked about time of check, but the key described time of use) and
     **Q2519** (the old goal was only partly met by the key).
3. Knowledge checks Q2121, Q2111 and Q2040 had meaning-changing stem revisions. They are not mastery evidence, so
   this does not matter.

## The §9 test changes
They are legitimate, not weakened:
- `test_hold_never_traps...` is now stricter: the held item is never served, and it is served after 12 h.
- `test_repeats_of_one_item...`: the day-19 repeat is genuinely 7 days after the day-26 showing. The v5 and
  quick-repeat controls are kept.
- `test_historical_attempts_keep_counting...`: v5 is reproduced, and v6 drops the retired item while the live item
  still counts.
- The web and 1.3 queue tests now compute the expected order with the same `filter_spacing_holds`, so they are
  partly self-referential. They still check retired-item exclusion, order and that the filter is non-empty.
- In `test_mastery.py`, several whole-PBQ tests now run only under `POLICY_V5`. The pbq-dimension ladder (at_risk,
  guess) has no equivalent under v6 subitem evidence. That is a coverage gap, not a weakened assertion.

## Policy checks
- `mastery_v2` is inactive. Its only caller is the "v2 preview" column on the web Objective Mastery page. No
  decision, readiness or progress path uses it.
- No threshold was lowered: 2 distinct items per dimension, 12 h spacing, retention gap 7 d, at_risk after 45 d,
  PBQ fractions 0.8 and 0.5, confidence "sure". Readiness `min_pbqs` and `pbq_mean` were raised (RM-05).
- The policy file is untracked in git, so these values were checked against engine-notes, not against a git diff.

## Tests run
Modules run (fresh temp cwd and data dir): `test_codex_fixes`, `test_retired_and_review_queue`,
`test_final_learner_scenarios`, `test_mastery`, `test_mastery_v5`, `test_web_service`, `test_objective_1_3_curriculum`,
`test_acceptance_review_fixes`.

Result: `Ran 190 tests`, `FAILED (failures=4, errors=1, skipped=2)`. All `test_codex_fixes` tests passed. The failures:

| Test | Assessment |
|---|---|
| `BidirectionalDifficultyTests` (ERROR) | The item count changed. Engine-notes lists it as content-driven. |
| `SpacedSecondItemTests` | Engine-notes lists it as content-driven (a new item). |
| `UnderconfidentLearnerTests` | Engine-notes lists it as content-driven. |
| `ImprovingLearnerTests.test_evidence_rises_roughly_monotonically` | **Not** in the engine-notes list. Not investigated. |
| `AtRiskClearingTests.test_real_bank_repro_same_item_eleven_minutes_later_stays_at_risk` | **New since the install.** The installed evidence levels put Q0036 at understanding and Q3163 at application, so the AC-01 real-bank fixture no longer has two items in one dimension. The AC-01 rule is therefore no longer exercised on the real bank. This is a stale fixture, not a CX regression, but it needs re-pointing. |

The full suite was not run.
