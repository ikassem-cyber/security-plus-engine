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

## Independent re-review advisory-s4r2-20261116: FAIL (2026-11-16)

ADVS4-01, -02, -03, -06 **RESOLVED**; ADVS4-04, -05 **PARTIALLY RESOLVED**. Both surviving mutants are now killed.
All 12 mutants were killed. Correction to the mutation record: the archived "ignore PBQ session ids" recipe referenced
an undefined name, so it failed with a NameError rather than an assertion. The reviewer's valid version of that mutant
is killed by `OwnershipTests.test_sitting_answers_read_a_pbq_rows_session_id_as_production`.
No additional equivalence differences were found in 134,688 seeded comparisons. Open (all medium):

| Finding | Mechanism | Root cause |
|---|---|---|
| ADVS4R-01 | `freeze()` makes files read-only but leaves directories writable, so a file in the copy can be replaced and restored between the start and end checks; the gates then certify A after core ran on B | the same root as ADVS4-05: comparing bytes at the start and end cannot show what executed in between; no real write barrier |
| ADVS4R-02 | missing Playwright or Chromium makes every browser test `SkipTest`; `Ran 0 tests ... OK (skipped=9)` returns rc 0 and the baseline is updated (the recorded run actually ran 35 tests) | gate completeness: rc 0 is taken as proof that the browser suite ran (this predates S4) |
| ADVS4R-03 | shadow Rule C is owner-aware; production `evidence._qualifies_now` keeps `tag in own`; contradictory-owner fixture: production None, shadow revealed_repeat (Rule C only) | contract §1.7 requires production's blocker under all four rules; the divergence is disclosed but not registered as an exception |

Installed rule A and learner-facing outcomes are unaffected (no production module imports the shadow).
