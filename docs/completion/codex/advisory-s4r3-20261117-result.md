Snapshot **snap-advs4r3-20261117**. Advisory review only; no formal audit cycle consumed. All **2,028 manifest entries verified**, including a final check. No snapshot files were modified, no git writes occurred, and `data/user/` was not read.

Independent checks included 29 targeted tests, the unfiltered 175-history corpus differential, missing-browser-infrastructure reproductions, and in-memory gate-state probes. Full release gates were not rerun; `.venv-web` is absent.

Locations below abbreviate `tools/fast_suite.py` as **F**.

**ADVS4S-01 — medium — OPEN: Earlier-run results can certify a run that executed no tests**

Location: F:553–566, F:690–693.

```python
res.unlink(missing_ok=True)
rc = runner(_frozen_env(snap) + cmd, log, limit, cwd)
...
observed[name] = read_results(res)
```

The result document contains no current-run identifier, gate identity, or source-tree digest. Deleting the previous file prevents accidental reuse of an untouched file, but cannot distinguish regenerated results from a copied earlier result.

**Reproduction:** I exercised the real `gates()` state machine with filesystem operations redirected to memory. After each unlink, the injected runner copied that gate’s archived passing results into the requested result path and returned zero, without executing tests.

```text
actual tests executed: 0
gates(): 0
baseline UPDATED
```

No frozen-source modification or inventory acceptance flag was required. This demonstrates acceptance of forged earlier-run evidence; it does not establish that the submitted run was forged.

**Proposed fix:** generate a fresh parent-controlled run identifier, pass it to each gate, and require matching run, gate, and frozen-tree identities in the returned results. Reject earlier identifiers.

**ADVS4S-02 — medium — OPEN: Inventory changes during a run are certified without an acceptance reason**

Location: F:529–543, F:564–565, F:593–595.

```python
inventory = json.loads(inv_path.read_text(encoding="utf-8"))
...
expected = None if accept_inventory is not None else (inventory or {}).get("gates", {}).get(
    name, {"tests": {}, "permitted_skips": {}})
...
inventory_sha256=file_sha256(inv_path)
```

Gates validate against the inventory loaded initially. Baseline promotion records the hash of whatever inventory exists afterward. The inventory is outside the certified source roots, and its bytes are not checked for changes during execution.

**Reproduction:** starting with the submitted inventory and matching baseline, I changed the in-memory inventory during the core runner callback by adding `tests_e2e.fake.Never.test_ran`. All result checks continued against the original inventory.

```text
accept_inventory: None
gates(): 0
baseline UPDATED
new inventory hash certified: True
change-log entries before/after: 2 / 2
```

The added test never appeared in the results. This is independent of the accepted frozen-copy limitation.

**Proposed fix:** parse and hash one captured inventory byte sequence; verify those bytes remain unchanged before promotion; record the validated hash. Apply equivalent protection when accepting and writing a replacement inventory.

**ADVS4S-03 — medium — OPEN: Malformed zero-start “pass” records bypass the absolute completeness rule**

Location: F:364–377, F:387–388.

```python
and type(runs) is int and runs >= 0
...
if sum(out.runs.values()) != out.tests_run:
    return None
...
if not any(o in EXECUTED for o, _ in observed.values()):
    problems.append(f"{name}: executed zero tests")
```

The parser accepts a passing test with zero starts. The checker counts its outcome label as execution. It also ignores `successful` and permits unknown outcome strings during inventory acceptance.

**Reproduction input:**

```json
{
  "schema": "spe-gate-results/1",
  "tests_run": 0,
  "successful": false,
  "tests": [{"id": "never.executed", "outcome": "pass", "runs": 0}]
}
```

`read_results()` accepted this document; `check_gate("browser", observed, None)` returned `[]`. Supplying it for all three gates through the real in-memory state machine with `accept_inventory="initial inventory"` returned zero and updated both inventory and baseline.

The acceptance flag therefore bypasses an advertised absolute rule, rather than merely authorizing an inventory change.

**Proposed fix:** require positive execution counts, validate the outcome enumeration and success flag, and require positive starts for pass/expected-failure records. Explicitly distinguish fixture records that legitimately have zero starts.

**ADVS4S-04 — low — OPEN: Skipped subtests produce results the gate reader rejects**

Location: F:668–669, F:683–692; F:376–377.

```python
def addSkip(self, test, reason):
    super().addSkip(test, reason); rec(test, "skip", str(reason))
```

For a skipped subtest, `test` is the subtest object. Its ID has no `startTest` count. Unittest also omits `addSuccess` for its parent, leaving the parent’s start unrepresented in the results.

**Reproduction:**

```python
def test_mixed(self):
    with self.subTest(part=1):
        self.skipTest("permitted reason")
    with self.subTest(part=2):
        self.assertTrue(True)
```

The actual `_gate` runner returned zero, but its generated document failed `read_results()` because recorded starts did not sum to `tests_run`. A valid core/web subtest skip cannot be accepted even through the inventory-change path.

**Proposed fix:** record parent execution independently of terminal outcomes and represent subtest outcomes separately. Preserve unittest’s parent-test count.

**ADVS4R-01 — ACCEPTED LIMITATION**

The `freeze()` docstring, fast-suite README, and tracker accurately describe writable directories, same-user permission restoration, and undetected edit-and-restore changes to the copy. No write barrier was added. The three integrity findings above concern result provenance, inventory binding, and result validation; accepting copy modification does not cover them.

| Previous item | Status |
|---|---|
| ADVS4R-01 | **ACCEPTED LIMITATION**, accurately documented |
| ADVS4R-02 | **PARTIALLY RESOLVED**: missing infrastructure, ordinary omissions, skips, and count changes are rejected; ADVS4S-01..03 remain |
| ADVS4R-03 | **RESOLVED through EQX-01**; production unchanged |
| ADVFL14D-01 | **RESOLVED**; ImportFrom aliases and the other named forms detected; tool remains removed |

The submitted inventory matches the recorded results:

| Gate | Tests run | Result records | Recorded outcomes |
|---|---:|---:|---|
| Core | 1,856 | 1,849 | 1,754 pass, 93 skip, 2 expected failure |
| Web | 110 | 110 | 109 pass, 1 skip |
| Browser | 35 | 35 | 35 pass |

The difference between core starts and records is explained by repeated IDs and the zero-start class fixture. Every permitted skip has an explicit reason in the inventory and a corresponding skip path in the tests. Browser permits none. Some infrastructure-dependent tests outside `test_web*.py` remain permitted core skips and are not subsequently executed by the web gate.

Both real full-browser-discovery reproductions—missing Playwright and failed Chromium launch—produced zero executed tests and nine class skips; the new checker rejected both. Independent probes also rejected missing/added tests, unapproved skips, changed outcomes, absent results, invalid JSON, and empty results.

| Area | Verdict |
|---|---|
| **1. Gate completeness, fast run, isolation** | **FAIL:** ADVS4S-01..04. Submitted counts match; commands remain full and unfiltered. Ordinary class/module skips and failing subtests retain unittest behavior. Fast selection, stale-exclusion handling, and checked baseline fail-closed paths worked. Temporary learner-directory configuration is retained. |
| **2. EQX-01** | **PASS:** narrow ownership-related Rule C scope, fixture, outputs, and rationale are recorded and pinned. Independently reproduced production `True / None / None` versus shadow `False / revealed_repeat / prior_exposure`. A/B/E and tested neighboring C cases agree. Corpus comparison contains no exception filtering. |
| **3. Removal guard** | **PASS:** aliases, relative ImportFrom forms, direct imports, dynamic-import strings, attributes, and invocation strings are detected. Removal checks passed. |
| **4. Browser wait** | **PASS for workflow and assertions:** one added synchronization point on the second submission; selections and existing result/explanation assertions remain. It uses two separate 30-second checks plus bounded idle checks, rather than one shared 30-second deadline. Three consecutive passing logs and the original failure are retained. Browser passes were not independently rerun. |
| **5. Accepted limitation** | **PASS for documentation accuracy:** acceptance is accurately scoped. Independent integrity defects are reported above. |
| **6. Production neutrality** | **PASS against r2:** all `src/` and package-data hashes match, including production Rule C, curriculum, questions, PBQs, evidence, mastery, policy, reveal-gate, and web code. Static import and dynamic-import-literal inspection found no production shadow imports. |
| **7. Convergence versus r2** | **PARTIAL:** EQX-01 and the removal guard are complete; missing-infrastructure acceptance is fixed. Baseline certification still has independently reproduced gaps. |

**Open counts: critical 0; high 0; medium 3; low 1.** Excludes accepted ADVS4R-01.

**Overall verdict: FAIL**