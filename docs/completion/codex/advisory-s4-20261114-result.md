Snapshot **snap-advs4-20261114**. Advisory review only; no formal audit cycle consumed. All **1,852 manifest entries verified**. No files were modified, and `data/user/` was not read.

**ADVS4-01 — medium — OPEN: Status cache crosses MCQ/PBQ record boundaries**

Location: `src/security_plus_engine/evidence_queries.py:149–155`.

Minimal reproduction using `tests.round14_support` fixtures:

```python
t = T + timedelta(days=1)
r = {**prod(B["Q2285"], t, "SHARED"),
     **prod_pbq(PBQS["PBQ-0001"], t, "SHARED")}
r.pop("content_fingerprint")
```

Supply `[r]` as both histories, with `now=T+2 days`. Production and ingest accept one record of each type. Build queries with `status_from(ctx)`.

My probe output, expressed as `(type, production blocker, shadow blocker)`:

```text
MCQ queried first:
('Answer',      'retired', 'retired')
('PBQResponse', None,      'retired')

PBQ queried first:
('PBQResponse', None,      None)
('Answer',      'retired', None)
```

The identical payload has the same SHA across both files, but status depends on record type. Query order can therefore remove a retired-item blocker. This is reachable through accepted imported rows; shared keys do not invalidate either answer.

Fix: namespace the cache by record type and source SHA, and test both query orders.

**ADVS4-02 — medium — OPEN: Verdict cannot represent production’s per-call evidence inputs**

Location: `src/security_plus_engine/evidence_queries.py:266,293`; production caller: `src/security_plus_engine/mastery.py:802`.

Minimal reproduction: create a full-credit, sure PBQ-0002 answer, with a bare showing of that PBQ one hour earlier. Compare production with `positive=True` against the corresponding typed event.

```text
accepted PBQ rows: 1
fraction: 1.0
production, positive=True: revealed_repeat
shadow:                    None
shadow, positive=True:     TypeError: unexpected keyword argument 'positive'
```

This is an existing production call pattern: PBQ mastery supplies positivity derived from concept/subitem results. Ordinary PBQ rows lack `correct`, so the shadow’s default does not reproduce it.

A second omitted input also differs:

```text
nine-day-old accepted MCQ; window_start=now−7 days
production: stale
shadow:     None
```

Fix: support the required per-call inputs, including `positive` and `window_start`, and extend the differential beyond default arguments. This concerns the S4 query interface, independently of deferred consumer rewiring.

**ADVS4-03 — medium — OPEN: Unknown confidence changes policy comparisons**

Location: `src/security_plus_engine/evidence_queries.py:293–294`.

Minimal reproduction: an accepted correct MCQ with `confidence=None`, preceded by a showing one hour earlier. Pass otherwise unchanged policy dictionaries with these confidence requirements:

| `demonstrated_requires_confidence` | Production | Shadow |
|---|---|---|
| `None` | `revealed_repeat` | eligible |
| `"unknown"` | eligible | `revealed_repeat` |

Ingest converts missing/null confidence to `Confidence.UNKNOWN`, whose value is `"unknown"`. Production compares the stored `None`. Both supplied policies are accepted by production’s verdict API.

Fix: preserve the stored confidence comparison semantics, including null, before applying the policy. No exemption-rule recommendation is involved.

**ADVS4-04 — medium — OPEN: Rule C bypasses resolved ownership and the central exemption path**

Location: `src/security_plus_engine/evidence_queries.py:239–245`.

Minimal reproduction:

1. Sure-correct Q0009 answer A at `t`.
2. Its purported reveal at `t−1 minute`, naming A but carrying a contradictory fingerprint.
3. Sure-correct sibling Q0023 at `t+7 days−30 seconds`.

My output:

```text
contradictory reveal owner: None
is_own(reveal, own_links(A)): False
qualifies(A, "C"): True
sibling C verdict, production/shadow: None / None
```

Changing only the raw-link exclusion to `self.is_own(s, own)` in memory produced:

```text
qualifies(A, "C"): False
sibling C verdict: revealed_repeat
```

The `s.link in own` comparison skips an explicitly unowned showing. Once that showing falls outside the sibling’s gap, A’s incorrectly granted qualification excuses its answer showing.

Production has the same Rule C behavior, so this is **not an equivalence difference**. It violates S4’s O-rule and “one exemption policy” requirement: this path reconstructs exemption logic outside `exempt()` and bypasses its ownership check.

Fix: make the own-showing exclusion owner-aware and route recursive exemptions through the central policy. This preserves Rule C’s stated definition without choosing among A/B/C/E.

**ADVS4-05 — medium — OPEN: Reverted edits can certify a tree that did not pass all gates**

Location: `tools/fast_suite.py:343–357`.

I ran `gates()` with an entirely in-memory tree and gate runner. The runner changed tree A to B for core, then restored A for web/browser:

```text
before manifest: A
executed: core:B, web:A, browser:A
after manifest: A
rc: 0
baseline_updated: True
```

Only endpoint manifests are checked. Concurrent edits reverted during a long run can therefore certify A although core passed against B.

Controls behaved correctly:

```text
failed gate:       baseline_updated=False
partial sequence: baseline_updated=False
persistent edit:  baseline_updated=False
```

Fix: execute all gates against one immutable source snapshot, then promote that verified manifest.

**ADVS4-06 — low — OPEN: Deeply nested corrupt baseline bypasses the full-gate fallback**

Location: `tools/fast_suite.py:114–118`.

Minimal in-memory reproduction: supply a baseline reader returning:

```python
"[" * 1200 + "0" + "]" * 1200
```

My output through `make_plan()`:

```text
RecursionError
full_gates_called: False
```

`json.loads()` can raise `RecursionError`, which the corruption handler does not catch. The command aborts instead of selecting full gates. It does not falsely report success.

Fix: handle decoder recursion failures as an unusable baseline and add a fallback regression test.

Per-area verdicts:

1. **FAIL — universal equivalence.** ADVS4-01 through -03 are counterexamples. The 175-history differential passes, as do **14,772 comparisons across 600 additional seeded histories** covering ties, future records, legacy keys, shared keys, PBQs, taint, timing boundaries, and B/C recursion.

2. **FAIL — central policy/ownership.** ADVS4-04 changes a decision through tag comparison. `is_own()` also retains link membership and the empty-record compatibility fallback; tag-type checks elsewhere distinguish showing categories. The consequential unresolved ownership bypass is Rule C’s raw-link exclusion.

3. **PASS for the named S4 acceptance fixtures; mutation coverage incomplete.** CYC14-02 passes. The real Adaptive-page T1–T6 test passes under all four rules with persistence redirected to memory, matching `FamilyChainRuleOptionsTests.EXPECTED`. Wrapper deferral creates no separate unmet criterion under contract §1.7.

   Every following mutant was applied **only in memory** and tested against all nine S4 tests:

   | Mutant | Does a test fail? |
   |---|---|
   | Replace owner validation with tag-only exclusion | Yes |
   | Disable while-open detection | Yes |
   | Treat equal-instant showings as previous | Yes; corpus reports 188 differences |
   | Remove immediate-reveal TTL | **No — survives** |
   | Ignore PBQ session IDs | Yes |
   | Include future answers in the query index | **No — survives** |
   | Remove Rule C’s taint check | Yes; corpus reports 3 differences |

   Fresh probes kill both survivors: the TTL mutant exempts feedback at `12h+1s`; the future-answer mutant adds a future session absent from production’s sitting index. Unmodified code handles both correctly.

4. **PASS — production neutrality.** The import guard passes; production does not import the shadow modules. The PBQ session field remains shadow data. S2/S3 corpus differentials and the nine prior S3 regression tests pass.

5. **FAIL — baseline guarantees.** Byte changes within the declared roots are detected independently of git status, including additions, renames and deletions. Missing baseline, malformed JSON, bad digest, failed-gate metadata and stale exclusions select full gates in my probes. ADVS4-05 and -06 remain exceptions. Full-gate commands remain unfiltered; no exhaustive assertion was weakened. The browser change only adds the bounded visibility wait before the existing assertions.

**28 selected tests passed** using in-memory adaptations. Full release gates and browser execution were not run.

**Summary: critical 0 · high 0 · medium 5 · low 1.**

**Overall verdict: FAIL**