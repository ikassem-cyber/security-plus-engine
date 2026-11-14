Snapshot: **snap-advs3-20261113**. Advisory review only; no formal audit cycle consumed. All **1,828 manifest entries match**. No files were modified, and `data/user` was not accessed. Probes used `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, redirected learner paths, and in-memory persistence adapters.

All **22 S2 tests** and **27 S3 tests** passed under those adapters. Adversarial probes nevertheless found the following issues.

**ADVS3-01 — medium — OPEN: same-start mock records disagree on PBQ qualification**

Locations: `src/security_plus_engine/evidence_ingest.py:725`, `:837`; production comparison: `src/security_plus_engine/evidence.py:2074`.

Production aggregates PBQ problems by `(started_at, PBQ id)` across mock records. Shadow qualification uses each record’s individual native-link result.

Own probe: generate an honest 90-item mock with native PBQ responses, then duplicate it with the same start, a different seed, and one PBQ’s points changed to zero. Recompute the duplicate’s summary.

```text
full 90-item same-start production [(False, ['item_inconsistent_record']), (False, ['item_inconsistent_record'])]
full 90-item same-start shadow [(7, True, ()), (8, False, ('item_inconsistent_record',))]
```

Reachability: imported or merged histories containing different records for the same sitting start. The shadow permits qualification that production withholds. This is unregistered.

Proposed fix: preserve production’s aggregation across records during shadow qualification, or explicitly register and test an intentional change to sitting identity.

**ADVS3-02 — medium — OPEN: future answers change ownership of past showings**

Locations: `src/security_plus_engine/evidence_ingest.py:516`, `:522`, `:575`.

The shadow owner index includes future answer records. Production `collect_exposures(now=...)` excludes those records before resolving ownership. Filtering timestamps later in `previous_showing` cannot repair an owner already resolved incorrectly.

Own probe: a past MCQ answer and a future PBQ answer share attempt id `shared`; an earlier Adaptive showing names that MCQ answer.

```text
future cross-kind identity production shared_ids [] owner shared
future cross-kind identity shadow owner None
previous at now production None
previous at now shadow 2026-11-11 00:00:00+00:00
```

The shadow query explicitly received `now=T`.

Reachability: merged or imported histories with future-dated identities. The shadow treats the answer’s own past showing as prior exposure.

Proposed fix: resolve ownership using the same temporal view as production. Keep the unbounded view needed by mock qualification explicit and separate.

**ADVS3-03 — medium — OPEN: submission ties change which mocks enter the latest-results calculation**

Locations: `src/security_plus_engine/evidence_ingest.py:597`; production comparison: `src/security_plus_engine/readiness.py:448`, `:768`.

Production preserves input order for equal submission timestamps. Shadow sorts ties by payload hash. The differential converts results into `Counter`s, hiding this difference.

Own probe: four qualifying 90-item forms with tied starts and submissions, distinct seeds, and percentages 100, 0, 50 and 80. Use the default three-mock suffix:

```text
tie input ['A', 'B', 'C', 'D'] min_items 90 min_mocks 3
production qualifying [True, True, True, True] percentages [100.0, 0.0, 50.0, 80.0] latest mean 43.3
shadow qualifying [True, True, True, True] percentages [0.0, 100.0, 80.0, 50.0] latest mean 76.7
```

A separate tied-results probe confirmed:

```text
tie supplied oracle equal True
```

Reachability: histories containing equal submission instants. Switching consumers would change reported latest-mock statistics.

Proposed fix: establish one tie rule across both paths and register its behavioral consequences. Compare ordered, identified sittings in the differential.

**ADVS3-04 — medium — OPEN: an oversized JSON integer crashes shadow qualification**

Locations: `src/security_plus_engine/evidence_ingest.py:843`, `:897`.

The numeric check accepts integers too large for the later float accumulation. Qualification has no row-level exception boundary.

Own probe: otherwise valid MCQ item, `points=1`, `max=10**400`, with stored overall percentage zero:

```text
production OverflowError: int too large to convert to float
shadow OverflowError: int too large to convert to float
overflow terminal frame evidence_ingest.py 897 row[1] += it.max
```

This is an inherited production defect, rather than a differential. It still violates S3’s totality requirement: a valid JSON row raises an undocumented exception instead of receiving an accounted outcome.

Reachability: direct ingestion of imported or hand-edited mock JSON.

Proposed fix: use shared, overflow-safe numeric bounds before arithmetic; give unsupported scores an explicit outcome. Add extreme integers and overflowing aggregates to totality tests.

**ADVS3-05 — medium — OPEN: the reviewed suites miss shared-validator regressions and qualification fields**

Locations: `tests/test_refactor_s3_typing.py:99`, `:106`, `:131`; shared validation call: `src/security_plus_engine/evidence_ingest.py:834`.

Two concrete mutants survived:

1. Replace the production retirement predicate used by evidence validation:

   ```python
   evidence.is_retired = lambda _: False
   ```

   Exact output:

   ```text
   S3 production retired-check-disabled mutant (all tests, memory persistence) run 27 failures 0 errors 0 seconds 126.93
   original production [(False, ['item_retired'])] shadow [(False, ('item_retired',))]
   retirement mutant production [(True, [])] shadow [(True, ())]
   ```

2. Replace every populated `Qualification.mcq_items` with zero. All 27 S3 tests passed across the in-memory runs:

   ```text
   surviving mutant production mcq_items 87 shadow 0 differential []
   ```

The first survives because both sides share the changed rule without an independent retired-mock expectation. The second survives because both comparison keys omit `mcq_items`.

Reachability: plausible changes to production validation or qualification materialization can leave the reviewed suites green.

Proposed fix: independently assert retired, superseded and unknown-item mock outcomes; compare every qualification field and associate each result with its source sitting.

**ADVS3-06 — low — OPEN: empty owner indexes change previous-exposure behavior**

Locations: `src/security_plus_engine/evidence_ingest.py:200`; production comparison: `src/security_plus_engine/evidence.py:970`.

Production retains tag-only exclusion when its answer-record index is empty. Shadow always requires a resolved owner.

Own probe: an accepted ledger showing names orphan owner `orphan`, no answers exist, and the exclusion set contains `("open", "orphan")`.

```text
orphan previous production None shadow 2026-11-11 00:00:00+00:00
```

Reachability: direct previous-exposure queries over ledger-only histories. The shadow is more conservative, but this is another unregistered difference.

Proposed fix: preserve the compatibility fallback or explicitly register its removal, with tests for empty and populated owner indexes.

**ADVS3-07 — low — OPEN: the contract does not describe the implemented S3 boundary**

Locations: `docs/completion/evidence-refactor/contract.md:12`, `:102`, `:149`, `:158`; `docs/completion/evidence-refactor/design.md:279`, `:319`, `:501`.

The relevant mismatches are:

- The contract still says no code reads §1.3–1.5 through the new path.
- §1.3 describes production filtering and qualification, without documenting shadow record rejections or the registered typed-id and typed-kind differences.
- §1.4–1.5 describe production exceptions, without documenting shadow rejection plus `withheld` behavior.
- The S3 row’s referenced `MockSitting` design includes `form` and `auto_submitted`; neither exists. MOCK-05’s specified `auto_submitted=True` assertion is therefore absent.
- The design and `ShowingKind` documentation promise that `LEGACY_UNKNOWN` is unowned. A matching attempt tag can still acquire an owner.

Own probe output:

```text
typed fields form False auto_submitted False
unknown context kind/owner [('legacy_unknown', 'a')]
contract names S3_RECORD_RULES False QUALIFY_RULES False
```

Reachability: these documents guide subsequent consumer migration and describe guarantees that callers cannot currently assume.

Proposed fix: document production and shadow outcomes separately, reconcile the unknown-kind ownership guarantee, and explicitly implement or defer missing S3 fields and exit assertions. The S3 row correctly leaves pseudo-record deletion scheduled for later.

Per-area verdicts:

1. **Differential fidelity — FAIL.** ADVS3-01, -02, -03 and -06. Independent retired/superseded controls agreed; exact duplicate sittings remained counted consistently.
2. **Row accounting and totality — FAIL.** Non-crashing ledger/session rejection and taint probes were accounted correctly; ADVS3-04 breaks totality.
3. **Test strength — FAIL.** ADVS3-05 demonstrates surviving mutants; ADVS3-03 demonstrates an ordering blind spot.
4. **Neutrality — PASS.** No production module references either shadow module. S3 remains disconnected from learner-visible consumers.
5. **Contract accuracy — FAIL.** ADVS3-07.

**Summary: 7 OPEN findings — 0 critical, 0 high, 5 medium, 2 low.**

**Overall verdict: FAIL**