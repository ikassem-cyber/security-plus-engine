Snapshot: **snap-advv4-20261112**. Advisory review only. All 1,800 manifest entries match. No files were modified; `data/user` was not accessed. Filesystem probes used in-memory adapters because this sandbox also blocks temporary writes.

**ADV4-01 — medium — OPEN: DIFF-04 misses Sequential selection regressions after the foundational level**

Location: `tools/diff04_selection_pin.py:85`.

The pin marks lessons read but never advances Sequential progress. Its golden contains 513 foundational selections and nine recorded exceptions; it contains no later-level selections.

Own reproduction: replace `_candidates` in memory with this plausible regression, then run `_pin_one` across the complete corpus and compare against the golden:

```python
original = ts._candidates

def mutant(oid, level=None, concept_id=None, below=None):
    return original(
        oid, level=ts.LEVELS[0] if level else level,
        concept_id=concept_id, below=below)
```

Separately compare `sequential_next("1.1", ...)` with a valid lesson-read, application-level progress document and empty history/exposures.

Exact output:

```text
histories: 175 selection differences under mutant: 0
differences sample: []
candidate level arguments in pin: ['foundational']
memory writes: 174 all confined: True
application next before: Q0039
application next under mutant: Q0035
```

Reachability: the guard used for subsequent refactor stages remains green despite changing what an application-level learner receives. Add progressed, remediation, and saved-current-item states.

**ADV4-02 — medium — OPEN: shadow ingest loses duplicate rows when event construction fails**

Locations: `src/security_plus_engine/evidence_schema.py:197`, `src/security_plus_engine/evidence_ingest.py:308`.

`freeze()` exhausts recursion on JSON nesting that the existing acceptance path handles. The exception fallback then emits one rejection for the collapsed payload, discarding its `copies` count.

Own reproduction: create a full-reference PBQ-0002 attempt with `create_pbq_attempt`, attach its current fingerprint, and add this unused response field:

```python
nested = "leaf"
for _ in range(400):
    nested = {"nested": nested}
record["responses"]["unused"] = nested
record = json.loads(json.dumps(record))
```

Pass `[record, record]` to both `evidence.accept_rows` and `evidence_ingest.ingest`, with the current PBQ catalog and revisions.

Exact output:

```text
freeze error: RecursionError
production accepted: 1 rejected: 0
shadow accepted: 0 rejected: 1
shadow rejections: [('decode.unreadable', 'malformed_field')]
input rows: 2 accounted rows: 1
```

This creates an unregistered differential and violates row accounting.

Reachability: direct shadow ingestion of imported JSON containing duplicate attempts. No production consumer currently imports the new modules.

**ADV4-03 — low — OPEN: a baseline/output path collision installs items without roots**

Locations: `tools/new_items.py:233`, `tools/new_pbqs.py:232`.

Neither installer rejects `baseline_path == target`. Their writes dictionary replaces the baseline entry with the bank-file entry, and installation succeeds without writing roots.

Own reproduction, entirely in memory: approve the valid Q9001 fixture and a PBQ-0900 fixture derived from PBQ-0007, redirect their auxiliary paths, and call each installer with its bank output path as `baseline_path`. Gates remained active.

Exact output:

```text
MCQ installed: 1 baseline JSON type: list
MCQ unrooted: ['Q9001: installed MCQ has no root version in the content baseline']
PBQ installed: 1 baseline JSON type: list
PBQ unrooted: ['PBQ-0900: installed PBQ has no root version in the content baseline']
```

Reachability: programmatic non-live installs with colliding paths. The normal live baseline path is distinct and protected. Reject overlapping resolved output paths before constructing the writes dictionary.

**ADV4-04 — low — OPEN: prerequisite tests still assume the pre-revision live bank**

Locations: `tests/test_pbq_prerequisites.py:116`, `tests/test_pbq_prerequisites.py:160`.

One test forbids every live `must_precede` declaration. Another expects the old PBQ-0065 defect before testing its repair, but its fixture now already contains `required_endpoint`.

Own reproduction: inspect PBQ-0071/T2, then grade PBQ-0065 with the test’s unrelated-host deny rule prepended to its reference solution. Remove `required_endpoint` only from an in-memory copy and repeat.

Exact output:

```text
no-live-prerequisites assertion: FAIL PBQ-0071/T2
host-firewall defect assertion: expected correct, got incorrect
with pre-feature fixture restored: correct
```

The prerequisite module currently runs 15 tests with two failures and zero errors.

Reachability: normal test discovery fails on this snapshot. Use explicit pre-feature fixtures and verify live declarations against their recorded revisions.

Per-area verdicts:

- **A — PASS, with runtime limitation.** Ordinary module execution draws nothing; execution as `__main__` enters `run()`. Landing is Study. No production importer expects drawing as an import side effect. Streamlit/AppTest were unavailable here.
- **B — FAIL.** Finding ADV4-03. The 12 root tests passed with memory-backed file operations, including root preservation, live-baseline protection, and rollback.
- **C — FAIL.** Finding ADV4-01. The full instrumented run stayed within redirected learner paths and preserved the golden under the demonstrated mutation.
- **D — FAIL for tests.** Finding ADV4-04. Across 8,158 grading probes, no crashes or score/regrade inconsistencies occurred. Another 1,032 order cases without the new fields matched the prior algorithm.
- **E — PASS.** All 22 live records exactly equal staging; subskills match. Integrity, orphan, and baseline checks pass. All 62 accepted old fingerprint forms classify as superseded. Honest current attempts on all 77 PBQs were accepted.
- **F — FAIL.** Finding ADV4-02. The actual differential passed on 175 histories, 885 input rows, and 568 mutant cases. I2 labels are independent of production acceptance; the existing totality/order/neutrality tests passed. No consumer imports the shadow modules.

**Overall verdict: FAIL**