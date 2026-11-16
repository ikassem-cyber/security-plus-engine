# FL-14 correction cycle r6: dispositions for the re-review advisory-fl14r5-20261115 (2026-11-16)

**Status of every item: FIXED BY THE IMPLEMENTER, NOT CLOSED** until an independent re-review confirms it. All ten
modules stay `agent_draft`. Owner decision (r6 criteria): full PASS preferred; otherwise **CONTENT APPROVED — AUTHORING
TOOL RESTRICTED** only under the conditions the owner listed, as judged by the independent reviewer.

Root causes and how r6 addresses them:
- *Conflicting learner-facing representations missed by the sweep* → content checks now read **every learner-facing
  string** of each module (diagrams and text alternatives, overview, outcomes, prerequisites, sections, caveats, worked
  examples, exercises) **case-insensitively**; all earlier per-finding checks pass under the stricter rule.
- *Exclusion scoped to a chosen record location* → one canonical ledger/journal/lock directory per curriculum;
  any other record location is refused before anything is read or written.
- *Persisted state not covering every transition* → explicit persisted state machine `preparing → prepared →
  committed`, with `rolling_back → rolled_back`; the journal is written before any temporary or backup exists; a
  committed marker is definitive; rollback intent is persisted before any restore; every step is idempotent.
- *Validation not applied to newly emitted records* → definition changes normalised and validated once
  (`normalised_definition_changes`), the same records installed and written; every new row and the combined chain are
  validated before any write.

| Finding | Sev. | Disposition | Change | Regression check (fails on r5 `579596f`, passes now) |
|---|---|---|---|---|
| ADVFL14T-01 | med (a) | fixed | 3.2 "Inline vs tap" diagram text and its text alternative: a tap/monitor sensor sees a copy and cannot drop packets itself, but may trigger resets or request a block elsewhere (NIST SP 800-94 §4.3.3–4.3.4); title unchanged (referenced by section 3.2-S03) | `test_t01_…`; all content checks now cover every field, case-insensitively |
| ADVFL14T-02 | med (b) | fixed | `canonical_state_dir()` / `_require_canonical()`: production curriculum → `docs/completion/fl14/`; any other curriculum → its parent directory; apply and recover refuse any other record location; the lock lives in that canonical directory | `test_t02_…` |
| ADVFL14T-03 | med (b) | fixed | `_resolve()` state machine shared by in-process abort and `recover()`; idempotent restore that tolerates already-restored targets | `test_t03_…`: 132 cases (each of the 22 mutation steps of a two-lesson batch interrupted, plus 110 double interruptions landing in abort/cleanup) all recover to wholly original or wholly committed, ledger consistent, no leftovers |
| ADVFL14T-04 | med (b) | fixed | `normalised_definition_changes()`; new rows checked with `_row_problem` and the combined chain with `_chain_problem` before any write | `test_t04_…` (two tests) |

Unchanged by r6: all definitions (six authorised changes from r4/r5 remain), all exercise and graded answer keys,
all lessons except the 3.2 diagram, scanner and reveal-gate code.

## Outcome of the independent re-review advisory-fl14r6-20261116: FAIL (2026-11-16)

T-01 RESOLVED, T-04 RESOLVED, T-02 and T-03 PARTIALLY RESOLVED. All 26 earlier resolved findings remain resolved; all
ten lessons ACCEPT (6,014 learner-facing strings swept). Open, both **medium, category (b), internal authoring tool only**:

| Finding | Mechanism (reproduced by the reviewer) | Root cause |
|---|---|---|
| ADVFL14U-01 | Canonical check validates only the record *directory*: (1) a second record name in the same directory gives two divergent ledgers; (2) the record name `apply_lesson_depth.journal.json.tmp` collides with the journal's temporary path, leaving a committed lesson with no ledger and a journal `recover()` refuses | Resource identity enforced for the directory, not for each path the transaction uses (ledger, journal, temporaries, backups, targets must be one fixed set of distinct paths) |
| ADVFL14U-02 | Journal stores paths as given; a relative record path plus a recovery from another working directory restores the lesson, deletes the recovery material and leaves the revised ledger | Persisted journal identities are invocation-relative and not validated against the transaction's namespace before restore/delete |

Restricted-approval conditions (reviewer): C1 YES, C2 YES, C3 YES, **C4 NO, C5 NO**; a single-writer rule mitigates
neither finding. Convergence: total 22 -> 17 -> 7 -> 4 -> 2; material 20 -> 12 -> 6 -> 4 -> 2; both remaining are new
counterexamples within the earlier transaction/provenance root, not content errors. Per the owner's r6 decision:
WIP checkpoint, authoring-tool writes disabled (T-03 class remains), stop. No r7, no S4.
