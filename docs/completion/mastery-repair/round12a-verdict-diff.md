# Repair round 12a: old-vs-new consumer diff for the K4 migration (2026-11-11)

Implementer: Claude Code (AI agent; not SME or human verification; nothing here is independently verified).
"Old" = a copy of `src/` taken before any round-12a edit (session scratchpad); "new" = the round-12a tree. Tool:
`tools/round12a_consumer_diff.py`. Synthetic data and test fixtures only; data/user was never read.

What K4 changed: every evidence consumer takes its exposures, units and de-duplication from ONE shared constructor,
`evidence.consumer_context` (or an existing `EvidenceContext` and its accessors `unique`, `previous_exposure`,
`unit_previous_exposure`, `mate_revealed`, `units`, `unit_index`), instead of assembling them itself. Migrated:
`mastery.concept_mastery`, `mastery.spacing_holds`, `readiness.validated_attempts` / `mcq_evidence` / `pbq_evidence`
/ `_exposure_times` / `mock_evidence` (its local `others()` replaced by the context's previous exposure) /
`acronym_evidence`, `readiness_tracker.build_tracker`, `planner.plan_for_data_dir`, `mastery_v2._eligible` /
`concept_states` / `compare_with_v1`, `web_service.exposure_map`, `exam_cli.run_adaptive_session`. The only intended
behaviour change is CYC12-06: readiness's report-only `repeated_after_gap` bucket now uses the UNIT's previous
non-own exposure (`ctx.unit_previous_exposure`), as the verdict does. Not changed (owner question Q7, flagged):
`readiness.pbq_evidence`'s first-attempt tie-break `(shown_at, mode != "mock")`, which prefers the reconstructed mock
record over the native row with responses at the same `shown_at`.

## 1. 48 page-written histories (the round-11 final validity run's kept histories)

Every consumer output was dumped under both trees (`dump` per tree, then `compare`): `mastery.concept_mastery` (every
concept, every field), `readiness.readiness` (the whole result, including MCQ / PBQ / mock / acronym evidence and the
gate), the tracker's evidence accounting and `learning_state` support.

Result: `48 dirs compared, 70 differing figures`, all in `/readiness/mcq/repeated_after_gap` (29 dirs: `total` and
`correct` in 29, `accuracy` in 12). Bucket total over the 48 dirs: **1,721 -> 1,220 (501 rows leave the bucket)**:
exactly the 501 rows root-cause investigation #2 (appendix A4) counted as having a unit mate exposed less than 7 days
before. Reason: CYC12-06 (intended). No mastery level, no other readiness figure, no tracker count and no support status
changed.

## 2. Every existing test fixture

Every call of the migrated consumers made by the 101 core test modules (in-process hook, `suite`) was re-run by the
PRE-round-12a consumer function with the same arguments (it uses the current evidence core, so the comparison isolates
the consumer migration). 13,009 calls compared (concept_mastery 11,746; mcq_evidence 297; pbq_evidence 326;
mock_evidence 297; validated_attempts 278; acronym_evidence 25; mastery_v2.concept_states 40); 0 errors.

| Test | Calls differing | Figures | Reason |
|---|---|---|---|
| test_round12a Cyc1206RepeatedAfterGapTests | 2 | `repeated_after_gap` (1 -> absent; 2 -> 1) | CYC12-06 (intended; the test's own scenario) |
| test_simulations LearnerProfileTests | 1 | `repeated_after_gap/total` 12 -> 11 | CYC12-06 (intended): one same-item repeat had a family mate shown less than 7 d before |
| test_web_br_fixes PolicyVersionWordingTests | 7 | `policy_version` 7 -> 77 and the explanation text | hook artefact, not a change: the test patches the NEW module's `load_policy` to a v77 policy; the old module loaded beside it still reads the bundled v7 |

No other figure changed. (One test module, test_final_learner_scenarios, failed DURING this hook run: the first CLI
adaptive writer wrote its showing row before the prompt, so a terminal session closed at the prompt created a ledger
file. That writer was corrected to write the showing, stamped with the display time, once the learner responds; the
module then passed. The final suite run is in engine-notes section 24.)
