Snapshot **snap-advs4r4-20261117**. Advisory review only; no formal audit cycle consumed. All **2,041 manifest entries verified**, including a final check. No snapshot files or git state were modified; `data/user/` was not read.

Independent evidence included in-memory executions of the real `gates()` and `_gate()` control flow, malformed-result probes, the unfiltered 175-history corpus differential, EQX-01 checks, and the FL-14 removal checks. Of 29 selected repository tests, 28 passed directly; one import-time temporary allocation was blocked by the sandbox, then its test passed with that unused allocation substituted in memory. Full release gates were not independently rerun.

**ADVS4T-01 — medium — OPEN: Ordinary overlapping gate runs can bind a baseline to an inventory they did not validate**

Location: `tools/fast_suite.py:556–570, 596–598, 618–628`; `docs/completion/fast-suite/README.md:95–101`.

Exact code:

```python
inventory = json.loads(inv_path.read_text(encoding="utf-8"))
...
expected = None if accept_inventory is not None else (inventory or {}).get("gates", {}).get(
    name, {"tests": {}, "permitted_skips": {}})
...
inventory_sha256=file_sha256(inv_path)
```

Validation uses the initially loaded inventory, but promotion hashes the inventory currently on disk. Another ordinary `gates --accept-inventory-change` invocation can change that file through the supported interface while the first run remains active. No process needs to discover or replace private results, modify frozen sources, or manually edit the inventory.

**Reproduction:** I exercised the real `gates()` state machine with filesystem operations redirected to memory:

1. Run A loads inventory I0, expecting one passing core test.
2. While A runs, run B completes against an unchanged synthetic source manifest, recording a second optional test with an explicit acceptance reason.
3. A resumes and validates its original results against I0.
4. A promotes its baseline using I1’s current hash.

Different inventories can arise from environment-dependent discovery in an unchanged tree.

Observed:

```text
B overlaps A: rc=0; inventory UPDATED; baseline UPDATED
A resumes with original inventory: rc=0; baseline UPDATED
A result contains optional test: False
final inventory contains optional test: True
final baseline binds changed inventory: True
A results vs final inventory:
  missing core.test_optional
  test count changed: 1 run (expected 2)
```

B’s reason is logged correctly. The defect is A certifying inventory bytes it never validated. This ordinary overlap exceeds the owner’s acceptance of deliberate concurrent interference.

**Proposed fix:** hash and parse one captured inventory byte sequence, reject an intervening inventory change before promotion, and record the captured validated hash. Serialize inventory/baseline promotion between gate runs, including acceptance runs. Add a regression using overlapping supported invocations.

**ADVS4T-02 — low — OPEN: Message-labelled skipped subtests make valid runs fail**

Location: `tools/fast_suite.py:703–706, 729–738`; regression coverage at `tests/test_fast_suite.py:642–674`.

Exact code:

```python
parents = {sid.split(" (", 1)[0] for sid in subtest_skips}
...
records[tid] = ("pass", None) if tid in parents else (
    "error", "started but no outcome was recorded")
```

A subtest ID with a message contains `[message]`. Splitting on `" ("` therefore fails to recover its parent ID, both with and without keyword parameters.

**Reproduction:**

```python
def test_mixed(self):
    with self.subTest("optional backend"):
        self.skipTest("permitted reason")
    with self.subTest("available backend"):
        self.assertTrue(True)
```

The real `_gate()` runner produced:

```text
successful: true
tests_run: 1
parent outcome: error
reason: started but no outcome was recorded
_gate return code: 1
```

`self.subTest("optional backend", part=1)` fails identically. The submitted keyword-only example passes. Permitting the subtest skip cannot repair the falsely recorded parent error.

**Proposed fix:** record `test.test_case.id()` directly when `addSkip()` receives a `_SubTest`; avoid reconstructing ownership from display text. Extend coverage to message-only, message-plus-parameters, and nested subtests.

**ADVS4R-01 — ACCEPTED LIMITATION — ACCURATELY SCOPED**

The description matches `freeze()`: files lose write permissions, directories remain writable, and the same user can restore permissions. Persistent source changes are checked; deliberate edit-and-restore interference remains undetected. No additional defect in this mechanism was established.

**ADVS4S-01 — ACCEPTED LIMITATION — ACCURATELY SCOPED**

The deliberate-replacement mechanism and residual risk match the code. Ordinary result reuse is now separated from it:

- Each invocation allocates a fresh private results directory.
- Gate commands target that directory; validation never reads archived results from `--log-dir`.
- Missing or partial results fail; nonzero and timeout returns prevent promotion even after results were written.
- Independent rerun probes used distinct private directories.
- Normal and exception cleanup runs through `finally`. A hard kill can leave an orphan directory, but subsequent runs do not reuse it.

No additional accidental stale-result acceptance path was established.

**ADVS4S-02 — ACCEPTED LIMITATION, deliberate edits only — NOT ACCURATELY SCOPED as documented**

The read-at-start/hash-at-end mechanism is accurately described. Independent probes confirmed that an outside-run inventory modification is refused, and acceptance requires and logs a nonempty reason. The r4 inventory entry records the six added tests and its reason.

However, ordinary overlapping acceptance runs also reach this mechanism. ADVS4T-01 remains open outside the owner-approved deliberate-interference boundary.

| Previous finding | r4 status |
|---|---|
| ADVS4S-01 | Accidental result reuse resolved; deliberate replacement remains an accurately scoped accepted limitation |
| ADVS4S-02 | Deliberate edits accepted; ordinary overlapping inventory promotion remains open as ADVS4T-01 |
| ADVS4S-03 | **Resolved** |
| ADVS4S-04 | **Partially resolved**; message-labelled subtests remain broken as ADVS4T-02 |

| Review area | Verdict |
|---|---|
| **1. Absolute result rejection** | **PASS.** Unsuccessful or missing success flags, integer `1` instead of `true`, zero runs, zero-start pass/expected-failure records, unknown outcomes, and inconsistent counts were refused. Acceptance does not override these checks. Regression coverage is adequate for this finding. |
| **2. Subtests and strict accounting** | **FAIL, low.** Keyword-only skipped subtests work, but message-labelled variants fail. Independent probes confirmed rejection of subtest failures/errors and started tests without outcomes; browser subtest skips are refused. |
| **3. Accidental stale-result boundary** | **PASS.** Private result paths prevent leftovers and shared-log-directory files from supplying validation results. Failed, timed-out, partial, interrupted, and rerun paths do not establish stale-result acceptance. |
| **4. Inventory binding and reasons** | **FAIL, medium.** Outside-run changes are refused and reasons are logged, but ordinary overlapping acceptance can change the inventory certified by another run. |
| **5. Limitation accuracy** | **FAIL.** ADVS4R-01 and ADVS4S-01 are accurately scoped. ADVS4S-02 would hide ADVS4T-01 under its broader assumption. |
| **6. Production/content neutrality, EQX-01, FL-14** | **PASS.** Manifest comparison shows only `tools/fast_suite.py` and `tests/test_fast_suite.py` changed within certified source roots. Production, Rule C, lessons, questions, PBQs, and browser-test code are unchanged. Independent import scanning found no production shadow imports. EQX-01 reproduced production `True / None / None` versus shadow `False / revealed_repeat / prior_exposure`; neighboring checks and FL-14 removal checks passed. |
| **7. Convergence versus r3** | **Improved, incomplete.** ADVS4S-03 and accidental result reuse are resolved. Subtest handling remains incomplete, and inventory concurrency exceeds the accepted limitation. |

Submitted results independently reconcile with the inventory: **core 1,862 starts / 1,855 records; web 110 / 110; browser 35 / 35**. Their gate checks pass. These results do not eliminate the independently reproduced defects.

**Open findings: critical 0, high 0, medium 1, low 1.** Accepted limitations excluded.

**Overall verdict: FAIL**