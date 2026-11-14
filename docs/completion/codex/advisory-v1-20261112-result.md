Snapshot: **snap-advv1-20261112**. All **1,690 manifest entries matched**. This was an advisory review; no files or git state were changed, and `data/user/` was not read.

The sandbox also denied `/tmp` writes. Write-path reproductions therefore used in-memory copies at temporary paths, with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, and a `/tmp` `SPE_DATA_DIR`. Real filesystem atomicity was not tested.

**ADV-01 — high — OPEN: A failed content write invalidates evidence for unchanged content**

Locations: `tools/apply_revisions.py:113`, `tools/replace_pbq.py:94`; consumer behavior at `src/security_plus_engine/evidence.py:141`.

Both tools commit invalidating rows before replacing content. Contrary to the comments, an orphan row is harmful: explicit invalidation wins even when its source fingerprint remains the current bank version. The integrity check does not detect this state.

Own reproduction: stage a graded Q9 prompt change in an in-memory temporary bank; let the ledger write succeed; raise `OSError("simulated bank replacement failure")` when `atomic_write` reaches the bank. Then classify the unchanged bank fingerprint using the saved ledger.

Exact output:

```text
OSError: simulated bank replacement failure
write_order= ['ledger.json', 'bank.json']
bank_unchanged= True ; ledger_rows= 1
unchanged_current_version_before= current
unchanged_current_version_after= superseded
revision_integrity= []
```

A transactional or recoverable commit protocol is needed; merely reversing write order would create the opposite integrity failure.

Reachability: an interrupted run, permission failure, or failed replacement after the ledger commit. In a multi-file MCQ batch, rows for every pending file have already been committed.

**ADV-02 — high — OPEN: PBQ revisions reject previously accepted fingerprint forms**

Location: `src/security_plus_engine/content_versions.py:105`, `:119`.

The writer records only `pbq_fingerprint(before)`. However, `evidence.pbq_fingerprints(before)` also accepts older fingerprint forms for eligible PBQs. After replacement, those historical forms have neither an invalidation entry nor a graph edge. They become `unknown` and fail schema validation instead of becoming superseded practice that can affect scheduling.

Own reproduction:

```python
import copy
from datetime import datetime, timezone
from security_plus_engine import content_versions as cv, evidence as e, pbq

T = datetime(2026, 11, 12, 12, tzinfo=timezone.utc)
p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0007")
a = copy.deepcopy(p)
a["debrief"] = "REVISED " + a["debrief"]
row = cv.change_row("pbq", p, a, tool="replace_pbq",
                    reason="debrief correction", at=T)
revs = {p["pbq_id"]: [dict(row, revised_at=T)]}

for name, fp in [
    ("canonical", e.pbq_fingerprint(p)),
    ("round9", e._sorted_content_fingerprint(p)),
    ("legacy_whole_record", e._legacy_pbq_fingerprint(p)),
]:
    print(name, "accepted_before=", fp in e.pbq_fingerprints(p),
          "class_after=",
          e.version_class(revs, p["pbq_id"], fp, e.pbq_fingerprints(a)))
```

Exact output:

```text
canonical accepted_before= True class_after= superseded
round9 accepted_before= True class_after= unknown
legacy_whole_record accepted_before= True class_after= unknown
```

A separate call to `evidence.conforming` confirmed:

```text
PBQ canonical schema_blocker= None
PBQ round9 schema_blocker= unverified_version
PBQ whole_record schema_blocker= unverified_version
```

Reachability: replacing a PBQ with historical attempts carrying either supported older fingerprint form. No learner data was inspected to estimate prevalence.

**ADV-03 — medium — OPEN: Non-invalidating, key-preserving PBQ changes still supersede evidence**

Location: `src/security_plus_engine/content_versions.py:123`.

Only MCQ rows receive `key_preserved`. The graph requires both `invalidates_prior_evidence=False` and `key_preserved=True` for a gradable edge. Consequently, the PBQ caller’s explicit non-invalidating decision cannot produce a gradable transition—even when every task and solution is unchanged.

Own reproduction, continuing the PBQ setup above:

```python
row = cv.change_row("pbq", p, a, tool="replace_pbq",
                    reason="debrief correction", invalidates=False, at=T)
revs = {p["pbq_id"]: [dict(row, revised_at=T)]}
print("PBQ noninvalidating debrief-only: invalidates=",
      row["invalidates_prior_evidence"],
      "key_preserved=", row.get("key_preserved"),
      "class=", e.version_class(revs, p["pbq_id"],
                                e.pbq_fingerprint(p),
                                e.pbq_fingerprints(a)))
```

Exact output:

```text
PBQ noninvalidating debrief-only: invalidates= False key_preserved= None class= superseded
```

Reachability: `replace_pbq` with `invalidates_prior_evidence:false` for a reviewed, solution-preserving correction. Its documented override currently fails to preserve credit.

**ADV-04 — medium — OPEN: Two stale generators bypass retirement and registry enforcement**

Locations: `tools/pbq_source_network_and_incident.py:150`, `tools/pbq_source_controls_and_resilience.py:221`; registry at `src/security_plus_engine/content_versions.py:37`.

These generators execute an unconditional top-level `json.dump(..., open(sys.argv[1], "w"))`. Neither is registered or guarded. Both can overwrite existing PBQ files with stale definitions, without revision rows. Design §3.2 explicitly requires stale PBQ source tools to be classified as retired.

Own reproduction: execute each script with `runpy.run_path(..., run_name="__main__")`, passing a temporary output filename; intercept `open` with `StringIO`; spy on `change_row` and `retired_tool_guard`; compare generated fingerprints with the corresponding bank records.

Exact output:

```text
pbq_source_network_and_incident classified= False changed_existing= ['PBQ-0001', 'PBQ-0002'] guard_or_row_calls= []
pbq_source_controls_and_resilience classified= False changed_existing= ['PBQ-0004', 'PBQ-0005', 'PBQ-0006'] guard_or_row_calls= []
```

The four named retired tools do place their guards before substantive main-block work. The completeness test misses these additional generators because its content-marker strings do not recognize their output pattern.

Reachability: invoking either stale generator with an existing bank filename. `CLAUDE.md` prohibits rerunning them, but the intended executable retirement barrier is absent.

**ADV-05 — medium — OPEN: Tests do not enforce ledger-before-content ordering**

Locations: `tests/test_content_versions.py:98`, `:161`; related edits in `tests/test_apply_revisions.py` and `tests/test_new_pbqs.py:145`.

The tests inspect final state without asserting write order or injecting failure between ledger and content commits.

Own mutation reproduction: compile modified module source in memory, first moving the MCQ bank-write loop before its ledger write, then independently moving the PBQ content write before its ledger write. Run all tests from `test_content_versions`, all `ApplyTests`, and `test_new_pbqs.ReplaceTests`, using the same in-memory temporary-file adapter for baseline and mutants.

Exact output:

```text
baseline: tests=21 failures=0 errors=0
apply_revisions content first: tests=21 failures=0 errors=0
replace_pbq content first: tests=21 failures=0 errors=0
apply_revisions drops ledger: tests=21 failures=1 errors=2
replace_pbq drops ledger: tests=21 failures=0 errors=1
display rows invalidate: tests=21 failures=2 errors=0
```

Thus the tests detect dropped ledger writes and display-only invalidation, but both ordering regressions pass.

Reachability: a routine refactor that moves content writes above ledger writes. The checks also omit the PBQ historical-fingerprint and non-invalidating cases reproduced above.

**ADV-06 — medium — OPEN: Q3110 introduces a false prerequisite for StartTLS protection**

Location: `docs/completion/content-fixes/batch-v1-2026-11-12.json:344`, item **Q3110**, fourth option reason.

The replacement says LDAP on 389 can be protected only when clients use StartTLS **and the DCs require it**. A client can establish and validate TLS before binding even when the server still permits unprotected connections. Server enforcement prevents other clients or fallback paths from using unprotected binds; it is not required for an individual StartTLS connection to be encrypted. [RFC 4513 §§3–3.1.1](https://www.rfc-editor.org/rfc/rfc4513.html#section-3)

Suggested replacement:

> Blocking 636 removes LDAPS but does not fix the clear-text binds already occurring on 389. LDAP on 389 can also use StartTLS; clients must establish TLS before binding, and DCs should reject unprotected simple binds to enforce protection.

The key remains uniquely correct, and the cited RFC supports the intended correction.

Reachability: the inaccurate sentence would be shown after answering Q3110 if this staged batch were applied.

All six `before` records matched the bank, including byte-identical UTF-8 serialization of the extracted records. Every generated row passed `validate_content_revisions`, and each staged transition passed `revision_integrity`.

| id | verdict ACCEPT/REVISE | note |
|---|---|---|
| Q6822 | ACCEPT | Correctly removes the tokenization overclaim. Key 4 remains unique; no new option cue. Effective invalidation **false**. [PCI SSC guidance, §3/§3.1](https://www.pcisecuritystandards.org/documents/Tokenization_Guidelines_Info_Supplement.pdf) supports the distinction. |
| Q1388 | ACCEPT | Correctly distinguishes access duration from privilege scope. Key 1 and all reasons agree. Effective invalidation **false**. [NIST definition](https://csrc.nist.gov/glossary/term/least_privilege) supports it. |
| Q3780 | ACCEPT | Revised distractor specifies offensive intent and resolves the ambiguity. Key 2 remains unique and is shorter than the changed distractor. Default invalidation **true**. [NIST blue-team definition](https://csrc.nist.gov/glossary/term/blue_team) supports the original concern. |
| Q2425 | ACCEPT | Correctly qualifies segmentation’s protection while acknowledging permitted paths. Key 3 and rationales agree. Effective invalidation **false**. [MITRE M1030](https://attack.mitre.org/mitigations/M1030/) supports the correction. |
| Q3110 | REVISE | Key 3 remains unique; correct the new StartTLS prerequisite in ADV-06. Effective invalidation **false**. |
| Q3352 | ACCEPT | Explicit exception authority resolves the policy contradiction. Key 4 and rationales agree; no new option-length cue. Default invalidation **true**. [SonarSource documentation](https://docs.sonarsource.com/sonarqube-community-build/quality-standards-administration/managing-quality-gates/introduction-to-quality-gates) supports the cited new/overall-code distinction; exception authority comes from the scenario. |

The MCQ version semantics checked correctly: display-only rows preserved fingerprinted and legacy evidence; graded changes defaulted to superseded; non-invalidating, key-preserving edges were gradable; old outcomes were checked against their own key. Ordinary live/temp ledger mismatches were rejected.

Own validation probes also confirmed zero writes for dry-run and for missing-reason, invalid-boolean, drift, invalid-ledger, and mixed-path `ValueError` cases. Rejection wrote only the staged outcome annotation, leaving content and ledger unchanged.

Five staged items are acceptable. Q3110 needs a factual correction, and V1 has unresolved failure-ordering, PBQ compatibility, retirement, and test-coverage defects.

**Overall verdict: FAIL**