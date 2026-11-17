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

## S4 round r3 (2026-11-16, owner decision; bounded, final for S4 before S5 planning)

| Item | Disposition | Regression check (fails before, passes now) |
|---|---|---|
| ADVS4R-02 gate completeness | gate runner `_gate` records every outcome; `check_gate` refuses zero executed, failures, any browser skip, unpermitted or changed skips, missing or added tests, changed outcomes; the inventory is kept beside the baseline (sha256 recorded); it changes only via `--accept-inventory-change REASON` (logged) | `GatesRecordBaselineTests` (8 new), `test_the_gate_runner_records_every_outcome`, `test_gate_commands_are_the_full_unfiltered_suites`; real reproduction: browser suite without Playwright gives `Ran 0 tests OK (skipped=9)` rc 0 and is refused |
| ADVS4R-03 Rule C | production NOT changed; registered exception **EQX-01** in contract §1.7 (fixture, both outputs, rationale; production alignment deferred to P-4) | `RuleCEquivalenceExceptionTests` (both outputs pinned; same fixture equivalent under A/B/E; four out-of-scope Rule C neighbours equivalent) |
| ADVS4R-01 | **ACCEPTED LIMITATION** (owner): concurrent modification of the frozen copy is out of scope under the single-operator threat model; no write barrier added; `freeze` docstring, README and tracker describe it exactly | (none by design) |
| ADVFL14D-01 | removal guard detects `ImportFrom` aliases (`from tools import apply_lesson_depth`, `as` forms, relative) via the shared `removed_tool_references` | `test_the_detector_finds_every_import_form` (the old logic missed 4 of 13 forms) |
| Intermittent browser test | `test_modes.LearningModes.test_04_end_of_session_review`: one bounded wait (30 s) for the second answer's selections to register (checked) and the app to be idle before submitting; no assertion or learner step changed | 3 consecutive passes: `docs/completion/s4r3/test_modes-run-{1,2,3}.log`; original failure kept in `docs/completion/fl14/gate-logs-removal-attempt1-browser-flake/` |

The initial inventory is generated from this round's passing gate run (`--accept-inventory-change`).

Count validation (added before review). The first r3 gate run passed and recorded test ids, outcomes and skips. It
also showed core running 1,855 tests under 1,848 distinct ids: seven ids run twice. An id-keyed inventory alone would
not notice one of those runs disappearing. The gate runner now records each id's run count (at test start) and the
total; the inventory stores both, and `check_gate` refuses any change
(`test_a_reduced_or_changed_test_count_fails`). The counts were added to the inventory by a second, logged
`--accept-inventory-change` run, so its `changes` log has two entries. The first gate run's logs are kept in
`docs/completion/s4r3/gate-logs-run1/`.

## Independent re-review advisory-s4r3-20261117: FAIL (2026-11-17); S4 NOT accepted; stopped

Resolved: **ADVS4R-03 via EQX-01** (production unchanged) and **ADVFL14D-01**. **ADVS4R-01 is the ACCEPTED
LIMITATION**; the reviewer found its documentation accurate. **ADVS4R-02 is PARTIALLY RESOLVED**: missing
Playwright/Chromium, omissions, unpermitted skips and count changes are rejected, but the new results and inventory
machinery has gaps. The bounded browser wait passed review (workflow and assertions intact). Production neutrality
passed. Open:

| Finding | Sev. | Class | Mechanism (reviewer reproduction) | Root cause |
|---|---|---|---|---|
| ADVS4S-01 | med | release-control (gate certification) integrity | a runner that copies an earlier run's passing results file into the requested path after the unlink, executing nothing, certifies the baseline | results carry no parent-issued run id, gate name or frozen-tree digest, so freshness is not bound |
| ADVS4S-02 | med | release-control integrity | the inventory changed DURING a run (an added test) is certified without an acceptance reason: checks use the inventory read at the start, while the baseline records the hash of the file at the end | inventory bytes are parsed once but hashed later; the validated bytes are not the recorded bytes |
| ADVS4S-03 | med | release-control integrity | a results file with `tests_run: 0`, `successful: false` and a "pass" record with 0 starts is accepted; with `--accept-inventory-change` all three gates certify | the parser validates labels, not execution: zero starts allowed for pass records, `successful` and the outcome enumeration unchecked; acceptance bypasses an absolute rule |
| ADVS4S-04 | low | gate-runner correctness | a skipped subTest is recorded under the subtest's id (no start count) and the parent's start is lost, so the gate's own results file is rejected | outcomes keyed by terminal events instead of recording parent execution separately |

Common root cause: the parent trusts result and inventory files as unauthenticated, freshly written inputs. The
check is "a well-formed file exists" rather than "this run, against this tree and this inventory, executed these
tests". No learner-facing or production effect: the shadow is still unused by production; all `src/` hashes match r2.

## S4 round r4 (2026-11-17, owner decision; final S4 round, hard stop after review)

| Item | Disposition | Regression check |
|---|---|---|
| ADVS4S-01 | **Accidental reuse examined first.** A leftover, interrupted or failed run never supplied results: the per-gate unlink plus rc-0-only reading already refused them (`test_a_leftover_results_file_is_never_read` passed before any change). One non-adversarial path existed: two `gates` runs overlapping on the same `--log-dir` read a fixed path there. Smallest fix: results are read only from a new private per-run temp dir and copied to `--log-dir` afterwards. The remaining deliberate-replacement mechanism is an **ACCEPTED LIMITATION** (README). | `test_an_overlapping_run_sharing_the_log_dir_cannot_supply_results` (failed before), `test_a_leftover_results_file_is_never_read`, `test_results_are_kept_in_the_log_dir_as_evidence` |
| ADVS4S-02 | **ACCEPTED LIMITATION** (README): a mid-run edit of the inventory is not detected; changes made outside a run are still refused by the hash bound to the baseline | (none by design) |
| ADVS4S-03 | absolute rules in `check_gate`: `successful is True`; `tests_run > 0` and at least one passed/xfail record with at least 1 start; no pass/xfail record with 0 starts; known outcomes only; never overridden by `--accept-inventory-change` | `test_unsuccessful_zero_run_or_zero_start_results_fail_even_when_accepting`, `test_a_pass_record_with_zero_starts_fails_even_when_accepting`; the reviewer's exact document is refused for 3 reasons |
| ADVS4S-04 | the runner records a skipped subTest in `subtest_skips` (not as a test record); a started test without a terminal outcome is recorded as pass only if it had subtest skips, otherwise as an error; permitted subtest skips are checked against the inventory; the browser permits none | `test_a_skipped_subtest_is_recorded_separately_and_its_parent_still_counts` (the reviewer's sample; the runner's own file is accepted; counts strict) |

No inventory change was needed: no current test skips a subTest, and `permitted_subtest_skips` defaults to none.

Aborted gate attempt (implementer error, 2026-11-17 01:31Z). The first r4 `gates` run was started without
`--accept-inventory-change`, although r4 adds six fast-suite tests. It would have been refused correctly, as "added"
tests. It was stopped after about 10 seconds, during core, before any result was read. The baseline and inventory
were untouched and the learner hashes unchanged. Its scratch log folder name had been reused from an older run, so
its stale web and browser logs were discarded rather than kept as if they were evidence. The run was then redone
with a logged inventory change.

## Final review advisory-s4r4-20261117: FAIL → **S4 SHADOW — NOT ACCEPTED, FROZEN** (2026-11-17); hard stop, no r5

Resolved: **ADVS4S-03** (absolute rules; acceptance never overrides them) and the **accidental part of ADVS4S-01**
(private per-run results directory). **ADVS4R-01** and **ADVS4S-01** are accepted limitations, judged ACCURATELY
SCOPED. **ADVS4S-02** was judged NOT ACCURATELY SCOPED as documented, because of ADVS4T-01. Production, Rule C,
lessons, questions, PBQs, EQX-01 and the FL-14 removal guard are unchanged and verified. Open:

| Finding | Sev. | Mechanism | Root cause |
|---|---|---|---|
| ADVS4T-01 | med | two ordinary overlapping `gates` runs: run B, an `--accept-inventory-change` run, rewrites the inventory while run A is active; A validates against the inventory it read at start but promotes its baseline with the hash of B's inventory | inventory read at start and hashed at end, and inventory/baseline promotion not serialised between runs; the documented ADVS4S-02 assumption ("nothing edits the inventory during a run") is broken by a supported, non-deliberate operation |
| ADVS4T-02 | low | a skipped subTest with a message label (`self.subTest("optional backend")`, with or without parameters) records its parent as an error, so a valid run fails | the parent id is reconstructed from the subtest's display text (`split(" (")`) instead of taken from `test.test_case.id()` |

Neither finding has a learner-facing or production effect. S4 shadow code is frozen at checkpoint 68a0226.
