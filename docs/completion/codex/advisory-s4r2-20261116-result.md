Snapshot **snap-advs4r2-20261116**. Advisory re-review only; no formal audit cycle consumed. All **2,004 manifest entries verified**, including a final check. No snapshot files were modified; `data/user/` was not read.

Independent checks included 23 S4 tests and three fast-suite repository checks, with disk-dependent setup adapted to memory; all passed. Additional seeded probes made **134,688 verdict comparisons across 700 histories** and **10,508 own-showing comparisons**, finding no additional differences. Full release gates were not rerun: disposable disk writes are prohibited and `.venv-web` is absent.

Locations below abbreviate `src/security_plus_engine/evidence_queries.py` as **Q**, production `evidence.py` as **E**, and `tools/fast_suite.py` as **F**.

| Original finding | Status | Current code and rerun result |
|---|---|---|
| ADVS4-01 | **RESOLVED** | Q:150: `slot = (kind, event.source.sha256)`. Identical MCQ/PBQ payload returns `retired` / `None`, matching production in both query orders. |
| ADVS4-02 | **RESOLVED** | Q:273 accepts `positive=None, window_start=None`; Q:324 returns `"stale"` when appropriate. Original PBQ reproduction now returns `revealed_repeat` in both paths with `positive=True`; nine-day-old MCQ returns `stale` in both paths with a seven-day window. |
| ADVS4-03 | **RESOLVED** | Q:162: `return row.get("confidence") if isinstance(row, dict) else None`; Q:303 compares that stored value with policy. Required confidence `None` / `"unknown"` / `"sure"` produces `revealed_repeat` / eligible / eligible in both paths. |
| ADVS4-04 | **PARTIALLY RESOLVED** | Q:247 uses `self.is_own(s, own)`; Q:251 routes recursion through `exempt(...)`. Original contradictory-owner reproduction now correctly prevents shadow qualification. Production Rule C still qualifies it, breaking the unchanged equivalence contract; see ADVS4R-03. |
| ADVS4-05 | **PARTIALLY RESOLVED** | F:419 runs commands against the copy. Original **live-tree** edit/revert reproduction now executes A/A/A and safely certifies A. Editing and restoring the **copy** reproduces the same false certification; see ADVS4R-01. |
| ADVS4-06 | **RESOLVED** | F:122 catches `RecursionError` and `MemoryError`. Original 1,200-level JSON reproduction returns `baseline unreadable (RecursionError)`; `make_plan()` selects full gates. |

**ADVS4R-01 — medium — OPEN: Reverted edits to the frozen copy still permit false certification**

Location: F:339–357, F:424–435.

The copy is writable through its directories. `freeze()` removes write permissions only from files:

```python
for dirpath, dirnames, filenames in os.walk(dest / top):
    for name in filenames:
        p = Path(dirpath) / name
        if not p.is_symlink():
            p.chmod(p.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
```

Certification still compares endpoint byte manifests:

```python
"frozen copy changed during the run" if after_snap != frozen else
"tree changed during the run" if before != after else None
```

I executed `freeze()` against an in-memory filesystem: copied directories remained `0755`; files became `0444`. A file can therefore be replaced through its writable parent, and its owner can also restore write permission.

Executing the real `gates()` state machine with in-memory tree contents produced:

```text
live tree before/after: A / A
frozen tree before/after: A / A
executed: core:B, web:A, browser:A
rc: 0
baseline_updated: True
certified manifest: A
```

This repeats ADVS4-05’s root cause: endpoint equality cannot establish what executed between endpoints. The existing persistent-copy-tampering test does not cover restoration.

**Proposed fix:** protect the execution copy with an actual write barrier, or detect intervening writes/replacements rather than comparing only final bytes. Add the reverted-copy reproduction as a regression test.

**ADVS4R-02 — medium — OPEN: A browser gate that executes zero tests can update the baseline**

Locations: `tests_e2e/support.py:137–146`, `tools/run_e2e.sh:46–57`, F:419–435.

Browser setup treats missing infrastructure as a successful unittest skip:

```python
if sync_playwright is None:
    raise unittest.SkipTest("playwright is not installed in this interpreter")
```

Chromium launch failure similarly raises `SkipTest`. The shell returns unittest’s status:

```bash
status=${PIPESTATUS[0]}
...
exit "$status"
```

`gates()` records that zero return code and requires only three command results:

```python
results[name] = {"rc": rc, ...}
...
"a gate failed or did not run" if rc != 0 or len(results) != 3 else ...
```

Independent in-memory reproduction using the complete browser discovery, with `support.sync_playwright = None`:

```text
Ran 0 tests in 0.000s
OK (skipped=9)
wasSuccessful(): True
```

Supplying that browser result to the real gate state machine produced:

```text
browser summary: Ran 0 tests | OK (skipped=9)
rc: 0
baseline_updated: True
```

With Streamlit installed but Playwright unavailable, the shell’s initial health check can succeed while every browser test class skips. None of the required browser assertions executes.

The submitted browser log shows **35 tests actually ran**; this finding does not establish that its recorded run was vacuous.

**Proposed fix:** make missing Playwright/Chromium fail the release browser gate, and require explicit evidence that mandatory browser tests executed. Development-only skip behavior can remain separately available.

**ADVS4R-03 — medium — OPEN: Rule C’s disclosed divergence remains outside the S4 equivalence contract**

Locations: Q:247–251; E:1332; `docs/completion/evidence-refactor/contract.md:214–227`.

The corrected shadow says:

```python
if not (shown - self.gap < s.at < cutoff) or (m == e.item_id and self.is_own(s, own)):
    continue
...
if s.owner == key or not exempt(s, owner, self, rule, before=stamp):
    return False
```

Production retains:

```python
if not (shown - gap < x < cutoff) or (m == ident and tag in own):
    continue
```

Original reproduction rerun:

1. Sure-correct Q0009 answer A at `t`.
2. Reveal at `t−1 minute`, naming A but carrying `content_fingerprint="sha256:bad"`.
3. Sure-correct sibling Q0023 at `t+7 days−30 seconds`.

Results:

```text
reveal owner: None
qualifies(A, C): production=True, shadow=False

sibling evidence:     production=None, shadow=revealed_repeat
sibling first_attempt: production=None, shadow=prior_exposure
```

Rules A, B and E agreed in this reproduction.

The divergence is **accurately disclosed and correctly limited to shadow Rule C** in the remediation document. No production module imports the shadow, and installed rule A remains `status_valid`; this change therefore causes no current learner-facing outcome change.

Nevertheless, contract §1.7 requires the blocker production gives and offers all four rules. The pending owner decision does not itself create an equivalence exception. The ownership repair is correct, but universal equivalence is currently false.

**Proposed fix:** formally register and test this narrowly defined, owner-approved exception to equivalence, or align production through its authorized change process. Include the contradictory-owner fixture in the differential and contract rather than relying on the corpus lacking it.

All requested mutants were reapplied in memory. ADVS4-02 was split into its two independent inputs:

| Mutant | Result | Killing test |
|---|---|---|
| Remove immediate-reveal TTL | **Killed** | `SurvivingMutantTests.test_immediate_reveal_ttl_boundary` |
| Include future answers in query index | **Killed** | `SurvivingMutantTests.test_future_answers_are_not_in_the_sitting_index` |
| Owner validation becomes tag-only | **Killed** | `RuleCOwnershipTests.test_a_contradictory_reveal_is_not_excused_as_own_under_rule_c` |
| Disable while-open detection | **Killed** | `OwnershipTests.test_a_reveal_while_the_item_was_open_blocks_the_answer` |
| Equal-instant showing counts as previous | **Killed** | `CorpusDifferentialTests` — 188 differences |
| Ignore PBQ session IDs | **Killed** | `OwnershipTests.test_sitting_answers_read_a_pbq_rows_session_id_as_production` |
| Remove Rule C taint check | **Killed** | `CorpusDifferentialTests` — three differences |
| Revert ADVS4-01 cache namespace | **Killed** | `StatusCacheTests` |
| Revert ADVS4-02 caller positivity | **Killed** | `PerCallInputTests.test_pbq_positivity_passed_by_the_caller` |
| Revert ADVS4-02 window handling | **Killed** | `PerCallInputTests.test_window_start_makes_old_evidence_stale_in_both_uses` |
| Revert ADVS4-03 stored confidence | **Killed** | `UnknownConfidenceTests` |
| Revert ADVS4-04 owner-aware exclusion | **Killed** | `RuleCOwnershipTests` |

The archived PBQ-session mutation recipe references an undefined `kind`, producing a `NameError`. I also applied a valid semantic version that ignores only PBQ session IDs; the named ownership test kills it by assertion failure.

The additional probes used seed **20261116**, covering ties, future records, shared and legacy keys, PBQs, taint, shown/answered times, TTL/gap boundaries, B/C recursion, per-call positivity/windows, and policies including null/unknown required confidence. They found no counterexample beyond the crafted Rule C divergence. The 175-history corpus and real-page T1–T6 rule table also passed with persistence redirected to memory. Finite probes do not prove universal equivalence.

For gate behavior, persistent live/copy edits, failed probes, nonzero gates, partial sequences and simulated crashes did not update the baseline. Missing/corrupt baselines, bad schema/roots/digests and failed/partial gate metadata selected full gates. Symlink/incomplete manifests cannot be certified; `freeze()` can abort rather than finish the fallback run.

The absolute frozen `PYTHONPATH` replaces inherited values and correctly gives precedence over ordinary editable installs. The current-interpreter provenance probe passed. Its guarantee is narrower than browser runtime attestation: it checks package initialization in two `python -c` processes, while the browser launcher executes `.venv-web/bin/streamlit`. Neither the second interpreter nor the actual Streamlit import path could be independently executed here. No wrong-source browser import was demonstrated.

The fast plan matched the recorded 541-file baseline, excluded exactly three tests, and fired DIFF-04 for the inspected evidence/mastery/package-data triggers. Full gate commands remain unfiltered. Temporary learner directories remain configured; the browser script additionally hashes live learner files before/after as its existing integrity check. I did not execute that script.

| Review area | Verdict |
|---|---|
| **1. Original ADVS4-01..06** | **FAIL:** four resolved; -04 and -05 partially resolved. |
| **2. Mutations** | **PASS:** all 12 concrete mutations killed; neither former survivor remains. |
| **3. Universal equivalence** | **FAIL:** known Rule C counterexample; no additional differences found. |
| **4. Rule C scope/disclosure/contract** | **FAIL:** scope and disclosure correct; installed A unaffected; equivalence exception remains unregistered. |
| **5. Fast-suite gates** | **FAIL:** reverted-copy certification and zero-test browser acceptance remain. |
| **6. Production neutrality** | **PASS for S4 remediation:** independent static/dynamic-import scan found no production shadow imports. Against `snap-removal-fl14-20261116`, the only changed `src/` file is `evidence_queries.py`. The older November 14 snapshot also differs in intervening production/UI/curriculum work, so whole-snapshot byte neutrality against that older reference would be inaccurate. |
| **7. Convergence** | **FAIL:** original ownership/contract and certification roots remain partially open; both survivor gaps closed. Zero-test browser acceptance is newly identified, pre-existing gate-completeness behavior, not a new production regression. |

**Open counts: critical 0; high 0; medium 3; low 0.**

**Overall verdict: FAIL**