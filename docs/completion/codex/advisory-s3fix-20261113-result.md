Snapshot: **snap-advs3fix-20261113**. Advisory review only; no formal audit cycle consumed. All **1,834 manifest entries match**. No files were modified, and `data/user/` was not accessed. Probes used in-memory persistence and corpus loading.

All **22 S2 tests** and **33 S3 tests** passed. Two functional issues remain.

**ADVS3F-01 — medium — OPEN: oversized PBQ scores still crash both paths**

Locations: `src/security_plus_engine/evidence.py:576`, `:2078`; `src/security_plus_engine/evidence_ingest.py:743`, `:754`.

The hardened readiness predicate does not protect native-PBQ validation, which still calls the overflow-unsafe `evidence._num`.

Own probe: start with a qualifying production-written 90-item mock and accepted native PBQ responses; replace one PBQ field with `10**400`:

```text
PBQ huge points production OverflowError at evidence.py:576
PBQ huge points shadow     OverflowError at evidence.py:576
PBQ huge max production    OverflowError at evidence.py:576
PBQ huge max shadow        OverflowError at evidence.py:576
```

Reachability: imported or hand-edited mock histories. Both ingestion totality and the contract’s score-safety claim remain violated.

Proposed fix: make the shared numeric predicate overflow-safe and use it throughout native-link validation. Add independent PBQ cases covering both fields. An in-memory candidate guard produced `item_inconsistent_record, unscored_items` in both paths, accounted for the row, and passed all six added regression tests.

**ADVS3F-02 — medium — OPEN: finite-total hardening changes honest mock percentages**

Locations: `src/security_plus_engine/readiness.py:420`, `:565`; consumer: `src/security_plus_engine/readiness_tracker.py:353`.

Replacing ordinary summation with `math.fsum` changes rounding for honest histories.

Own probe used production assembly/scoring with seed **1**, 42 correct MCQs, and PBQ points **1.2, 0.0, 1.2**. For PBQ-0014 and PBQ-0021, only task T2 had its solution supplied; PBQ-0036 was blank.

```text
production-written overall: points 44.4, max 96, percent 46.3
previous readiness:         percent 46.3, qualifying True
snapshot readiness:         percent 46.2, qualifying True
```

Actual consumer differences:

```text
readiness: /results[0]/percent
tracker:   /mocks/results[0]/percent
           /gates[7]/detail
           /blockers/learner[7]/detail
```

Reachability: an ordinary, finite, non-tied sitting. Mock results retain **46.3%**, while readiness and tracker report **46.2%**.

Proposed fix: preserve the previous `sum` arithmetic and check its result for overflow/non-finiteness. That in-memory candidate restored **46.3%** while passing the six added regression tests. Add this honest rounding fixture independently of the differential oracle.

**ADVS3F-03 — low — OPEN: shared numeric-validation regressions still survive the suite**

Locations: `tests/test_refactor_s3_typing.py:1116`; shared predicates used at `src/security_plus_engine/readiness.py:559` and `src/security_plus_engine/evidence_ingest.py:807`.

The new independent numeric expectations cover oversized MCQ values, but boolean scores remain protected primarily by the shared implementation.

Own mutant: change `readiness._num` to convert booleans to integers before invoking the original predicate.

```text
MCQ max=True baseline:
  production (False, ['unscored_items'])
  shadow     (False, ('unscored_items',))

shared-numeric mutant:
  production (True, [])
  shadow     (True, ())

S3 bool-is-numeric mutant: run 33, failures 0, errors 0
```

Reachability: a future shared-validator regression could admit malformed imported scores while keeping the suite green. The current implementation correctly rejects this input.

Proposed fix: independently assert rejection of boolean `points` and `max`, alongside the PBQ overflow cases and honest rounding fixture.

Original-finding status:

| Finding | Status | Verification |
|---|---|---|
| ADVS3-01 | **RESOLVED** | Same-start contradiction rejects both records identically. |
| ADVS3-02 | **RESOLVED** | Past showing owner is `shared`; previous exposure is `None` in both paths despite the future cross-kind answer. |
| ADVS3-03 | **RESOLVED** | Both paths return identical ordered results across all three tested permutations. The hash tie rule is explicit and appropriate. |
| ADVS3-04 | **NOT RESOLVED** | Original MCQ integer and aggregate-overflow probes now yield `unscored_items`; PBQ overflow still crashes—ADVS3F-01. |
| ADVS3-05 | **RESOLVED** | Both previous mutants are killed: disabling retirement fails the independent expectation, and zeroing `mcq_items` fails comparison. New coverage gap: ADVS3F-03. |
| ADVS3-06 | **RESOLVED** | Empty indexes exclude the orphan tag; populated unrelated indexes retain its exposure, matching production. |
| ADVS3-07 | **RESOLVED** | Original boundary gaps are documented. P-13 accurately records the unresolved ownership/design mismatch, and the missing fields and assertion are explicitly deferred to S5. |

The P-13 probe still returns `('legacy_unknown', 'a')`, and `MockSitting` still lacks `form` and `auto_submitted`, matching the documented deferrals. The separate score-safety claim in `contract.md:183` remains overbroad because of ADVS3F-01.

Restoring the previous production semantics in memory yielded **zero mock-output differences across 175 round-14 histories containing 112 mock records**. Readiness, tracker, dashboard and stored mock-result comparisons also showed **zero differences across 44 `web_`/`cli_` histories, including stripped variants**. The additional honest fixture demonstrates that this corpus does not cover the rounding regression.

**Summary: 3 OPEN findings — 0 critical, 0 high, 2 medium, 1 low.**

**Overall verdict: FAIL**