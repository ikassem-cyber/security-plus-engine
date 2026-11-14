Snapshot: **snap-advs3fix2-20261113**. All **1,840 manifest entries match**. Read-only advisory review; no formal audit cycle consumed. No files modified; `data/user/` was not accessed.

All **22 S2 tests** and **36 S3 tests** pass using in-memory persistence.

**ADVS3G-01 — low — OPEN: boolean-score coverage still misses `False`**

Locations: `tests/test_refactor_s3_typing.py:1198`, `:1205`; shared predicate: `src/security_plus_engine/readiness.py:406`.

The independent assertions cover `True` only. A mutant that permits `False` as numeric zero survives both reviewed suites. Own probe used an otherwise consistent mock with one incorrect MCQ’s `points=False`:

```text
baseline:
  production (False, ['unscored_items'])
  shadow     (False, ('unscored_items',))

False-is-zero mutant:
  production (True, [])
  shadow     (True, ())

S2 mutant: 22 tests, 0 failures, 0 errors
S3 mutant: 36 tests, 0 failures, 0 errors
```

Reachability: a future boolean-guard regression could admit malformed imported scores without failing these suites. Current production correctly rejects them.

Proposed fix: independently test both boolean values in both score fields and both numeric predicates. Include an otherwise consistent zero-point incorrect answer.

**ADVS3G-02 — low — OPEN: tie tests do not independently enforce ascending hash order**

Locations: `tests/test_refactor_s3_typing.py:1098`, `:1112`; ordering implementations: `src/security_plus_engine/readiness.py:473`, `src/security_plus_engine/evidence_ingest.py:605`.

The tests enforce agreement and permutation invariance, but do not pin the documented ascending hash order. A coordinated two-site mutant reversing hash order passes all 36 S3 tests.

Own probe used four qualifying tied sittings with consistent choices and scores:

```text
ascending hash:
  production/shadow [52.0, 6.2, 96.8, 79.1]
  latest-three mean 60.7

descending-hash mutant:
  production/shadow [79.1, 96.8, 6.2, 52.0]
  latest-three mean 51.7

all four qualify in both runs
S3 mutant: 36 tests, 0 failures, 0 errors
```

Reachability: a coordinated ordering regression could change which tied sittings readiness and tracker count while preserving differential agreement. Current production uses the documented rule.

Proposed fix: independently calculate expected hashes and ordered sitting identities; assert that every fixture qualifies and pin the counted suffix and mean.

The original functional probes now behave correctly:

| Finding | Status | Own verification |
|---|---|---|
| ADVS3-04 | **RESOLVED** | Oversized MCQ points/max and overflowing aggregates produce `unscored_items`; shadow accounts for each record without crashing. |
| ADVS3F-01 | **RESOLVED** | PBQ points/max of `10**400` produce `item_inconsistent_record, unscored_items` in both paths; each record is accounted. |
| ADVS3F-02 | **RESOLVED** | Rebuilt production-written rounding fixture: stored **46.3%**, original readiness **46.3%**, current readiness **46.3%**, qualifying. |
| ADVS3F-03 | **NOT RESOLVED** | The original `True`-accepting mutant is killed, but the `False` variant survives; see ADVS3G-01. |

Honest-data neutrality: restoring the original S3 predicates, summation and timestamp-only ordering in memory produced **zero mock-output differences across 175 histories containing 112 mock records**. There were no submission ties in that corpus. Readiness, tracker, dashboard and stored mock results also showed **zero differences across 44 corpus histories and seven fresh honest fixtures**, including the rounding fixture. No regression was observed for finite, non-tied, honest histories.

**Summary: 2 OPEN findings — 0 critical, 0 high, 0 medium, 2 low.**

**Overall verdict: PASS**