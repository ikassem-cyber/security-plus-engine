Snapshot: **`snap-removal-fl14-20261116`**. Independent removal review; **not a formal mastery audit cycle**.

No snapshot files were modified, no git writes occurred, and `data/user/` was not accessed. Probes used `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`. All **1,991 manifest entries matched**, including the final recheck.

**ADVFL14D-01 — low — OPEN: Removal guard misses imported aliases**

Location: [tests/test_fl14_lessons.py:471](/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/snapshots/snap-removal-fl14-20261116/tests/test_fl14_lessons.py:471), with the same omission in its self-check at line 485.

Exact code:

```python
(isinstance(node, ast.ImportFrom) and REMOVED_TOOL in (node.module or ""))
```

This checks the source module but ignores `node.names`. Consequently, this prohibited dependency passes the guard:

```python
from tools import apply_lesson_depth
```

**Reproduction:** substitute an in-memory virtual `.py` file containing that line into `AuthoringToolRemovedTests._files()`, with `Path.is_file()` returning true and `Path.read_text()` returning its contents. Run `test_no_executable_code_imports_or_invokes_it()`: it passes. The same probe correctly rejects `import apply_lesson_depth`, `import tools.apply_lesson_depth`, and literal `importlib.import_module()` invocations. The sample source was never installed or executed.

**Proposed fix:** inspect imported aliases in both `ImportFrom` checks, and add regression cases for qualified imports and aliases.

**A/B/C impact:** none in this frozen snapshot—the missed import is absent, and the implementation is independently verified absent. This is a regression-guard defect.

| Condition | Confirmed (YES/NO) | Evidence |
|---|---|---|
| **A. Production isolation** | **YES** | Inspected code/configuration across the complete tree, including 302 Python files, nine shell scripts, documentation scripts, packaging metadata, tests and fixtures. Searched implementation behavior as well as names. Neither compressed artifact contains the implementation; no bytecode, executable copy, vendored fragment or surviving entry point was found. Historical source excerpts remain non-executable audit evidence; using them would require reconstruction outside this review’s scope. Other writers are reported below. |
| **B. Evidence integrity** | **YES** | All ten approved Domain 3/5 lessons are byte-identical to the r6 manifest. Independently replayed **41/41 ledger before-and-after hashes** from `pre-fl14-reference/` and staged inputs, retaining historical review entries; all ten reconstructed final files match exactly. Every staged path exists and its hash matches. Row identities, nested definition records and per-objective chains agree; all six nested definition changes equal their standalone records. Existing Codex evidence remains unchanged. All ten lessons remain `agent_draft`, with verification false and AI-written/not-human-verified caveats. |
| **C. Risk containment** | **YES** | The four findings’ implementation and transaction/recovery paths are absent. From `/tmp`, all **28 lessons** validated through the web-service loader, rendered through the CLI renderer, and entered the study workflow and knowledge checks. Instrumented probes attempted neither learner-data access nor writes nor an import of the removed dependency. No remaining path exposes the removed tool’s split-ledger, journal-collision, relative-recovery or containment-bypass mechanisms. |

Other code can still write these paths when explicitly invoked:

- **Governed lesson writer:** `tools/apply_c1_batch.py`, through its CLI or `apply()`, can change Domain 3/5 definitions and source metadata. It writes its own `applied-<tag>.json` verification record, not the FL-14 ledger, and has no FL-14 transaction/recovery machinery. It is unchanged and remains classified as `lessons_only`.
- **Generic Python writers:** `content_versions.commit()` / `atomic_write()`, `history.atomic_write_text()` and `workflow.save_progress()` accept destination paths and can overwrite a lesson or ledger when explicitly supplied that destination. These unchanged primitives do not implement FL-14 staging, journal recovery or containment.
- **Explicit-output tools:** `application_gap`, `relabel_difficulty candidates`, `scenario_families`, `round11_b27_measure`, `round11_verdict_diff`, `round12a_consumer_diff`, `round14_consumer_diff`, `diff04_selection_pin`, `attainability_sim` and `mastery_validity_sim` accept output destinations. The historical `docs/completion/cx8/scripts/totext.py` also accepts a destination. Such destinations can name approved files; these are ordinary output-writing capabilities, not surviving FL-14 authoring entry points.

Under the supplied rule, these pre-existing capabilities do **not** breach A: they neither reproduce the removed authoring tool nor expose its four open failure mechanisms.

The removal’s non-documentation changes are limited to deleting `tools/apply_lesson_depth.py`, updating `tests/test_fl14_lessons.py`, and removing its registry entry from `content_versions.py`. **No lesson, question, PBQ, reveal-gate, mastery or web code changed.**

I reconstructed the historical r6 test source **in memory** and verified its manifest hash. Every retained content, accuracy, structural, honesty, definition-lock and ledger-match test is AST-identical after accounting for frozen constant references; those constants also match their historical values. The deleted tests belong to `ToolTests`. Two ledger tests and five removal tests were added.

The guards detect the original filename, ordinary imports and literal invocations, but D-01 exposes an alias omission. Their filename/string checks also cannot establish absence of a renamed implementation stripped of the original name; an inert renamed behavior fragment passed that scan. Independent inspection found no such implementation here.

**Independent validation:** 58 targeted tests passed. The preserved 540-file baseline and its tree digest match current bytes. Recorded full gates report core 1,827, web 110 and browser 35 passing; those suites were not rerun during this review. The earlier browser failure and subsequent successful attempt are both preserved.

The following remain **OPEN against the removed implementation**, separately from new findings:

- **ADVFL14U-01 — medium:** split ledgers and journal-temporary collision.
- **ADVFL14U-02 — medium:** invocation-relative recovery paths.
- **ADVFL14C-01 — high:** symlink-plus-`..` containment bypass.
- **ADVFL14C-02 — low:** generator exhaustion during preflight.

New findings only: **critical 0 | high 0 | medium 0 | low 1**.

**Removal verdict: CONFIRMED (A, B and C)**