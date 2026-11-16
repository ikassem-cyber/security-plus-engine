# S4 remediation (2026-11-16): dispositions for advisory-s4-20261114

Owner-authorised after FL-14 reached CONTENT APPROVED — AUTHORING TOOL REMOVED (tracker §C #34). S4 is independent of
the removed tool: no S4 file references it or FL-14 evidence. Original audit verified unchanged since commit 22ac353
before editing. **Status of every item: FIXED BY THE IMPLEMENTER, NOT CLOSED** until the independent S4 re-review.
Production evidence, mastery and policy code is unchanged; the shadow modules are still imported by no production
module (NeutralityTests).

| Finding | Sev. | Change | Regression check (fails before, passes now) |
|---|---|---|---|
| ADVS4-01 | med | `LedgerQueries.status` caches per (record type, source SHA) | `StatusCacheTests` (both query orders) |
| ADVS4-02 | med | `verdict(..., positive=, window_start=)` and `first_attempt(..., window_start=)`: production's per-call inputs; `stale` last, as production | `PerCallInputTests`; `CorpusPerCallTests` (corpus differential with positive True/False and window_start, rules A and C) |
| ADVS4-03 | med | default positivity and Rule B/C base qualification compare the STORED row confidence (`stored_confidence`, null stays null), not the typed `UNKNOWN` | `UnknownConfidenceTests` (policies None / "unknown" / "sure") |
| ADVS4-04 | med | Rule C (`_qualifies_now`): own-showing exclusion is owner-aware (`is_own`); every other showing must be excused through `exempt()` (the one policy) | `RuleCOwnershipTests` |
| ADVS4-05 | med | `tools/fast_suite.py gates`: all gates run against one frozen read-only copy (`freeze`), PYTHONPATH pinned to it and verified (`import_probe`); baseline = the copy's manifest; refused if the copy or the live tree changed | `GatesRecordBaselineTests` (edit-then-revert counterexample, tampered copy, failed probe, default probe, freeze layout) |
| ADVS4-06 | low | `load_baseline` treats `RecursionError` / `MemoryError` as unreadable (full gates) | `FailClosedTests.test_a_deeply_nested_baseline_fails_closed` |
| Surviving mutant: immediate-reveal TTL | — | — (test gap) | `SurvivingMutantTests.test_immediate_reveal_ttl_boundary` (12 h exempt, 12 h + 1 s not; shadow = production) |
| Surviving mutant: future answers in the index | — | — (test gap) | `SurvivingMutantTests.test_future_answers_are_not_in_the_sitting_index` |

Mutation evidence: `docs/completion/s4-remediation-20261116-mutation.txt`. Each mutant was applied to a scratch copy, and
it must make an S4 test fail. The set covers both survivors, the reverts of the four query fixes, and the five mutants
the reviewer had already killed.

**Open for the owner (not changed; production evidence code is outside the S4 shadow scope):** production
`evidence._qualifies_now` (Rule C, not the installed rule; A is interim, P-4 pending) keeps the raw `tag in own`
exclusion the reviewer reported. With the ADVS4-04 fix the shadow is stricter than production on crafted
contradictory-owner histories under Rule C only. The round-14 corpus shows no such difference under any rule.
Aligning production would be a change to production evidence code and needs an owner decision.
