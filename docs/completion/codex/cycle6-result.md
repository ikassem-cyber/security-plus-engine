**CDX5-01 is VERIFIED-FIXED. No new CDX6 finding was demonstrated. Overall verdict: PASS for the requested evidence/mastery/readiness scope.**

No files were modified or `data/user/` contents read. Probes used synthetic in-memory histories, `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, and nonexistent `SPE_DATA_DIR` paths. A Python audit hook also prohibited filesystem mutations and access to `data/user/`.

I reran my original cycle-5 reproduction directly from the audit document:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx6-nonexistent-983428 python3 -B - <<'PY'
import re
from pathlib import Path

blocks = re.findall(
    r"python3 -B - <<'PY'\n(.*?)\nPY",
    Path("docs/completion/codex/cycle5-result.md").read_text(),
    re.S,
)
exec(blocks[1])
PY
```

Exact output:

```text
form stores original fingerprint: True
scored correct / stamped current: True False
submission-bank fingerprint: (False, ['item_superseded_version'])
original shown fingerprint: (False, ['item_superseded_version'])
```

The fix at [mock_exam.py:96](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mock_exam.py:96) preserves the assembled form’s fingerprint, and [mock_exam.py:178](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mock_exam.py:178) carries it into the scored record. The response still scores against the current key, but the shared eligibility rule rejects the superseded version, preventing mock qualification. **Status: VERIFIED-FIXED.**

I also executed the earlier audit reproductions. Cycle-1/2 output:

```text
CDX0-02: emerging attempted
CDX0-08: absent absent
CDX0-05: 0 None not_yet
CDX0-06: 0 weak
CDX0-06: 100 no_evidence
CDX0-07: 270 0 insufficient_evidence
CDX1-06: revealed_repeat {'correct': 0, 'total': 0}
CDX1-07: {} absent absent 0
CDX1-08: superseded_version {}
CDX1-09: 1 1 1
CDX1-09: 40 1 1
STALE SEED: None {'correct': 0, 'total': 1, 'accuracy': 0.0}
V2 CORRECTION: revealed_repeat learning 16
RAW: emerging
PLAN: emerging 3
```

Cycle-3’s original reproduction, with only the required evidence contexts supplied:

```text
CDX3-01 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-01 coverage: False
CDX3-01 feedback: learning 0
CDX3-01 readiness: 0
CDX3-02 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-02 progress: learning 0
CDX3-02 readiness: 0
```

Cycle-4’s original reproductions:

```text
unknown strict/context: unknown_item unknown_item
unknown feedback: learning
unknown progress: learning
full ledger: absent
HistoryError: malformed ledger
```

These continue to reject unknown items and propagate malformed exposure-history errors.

**103 selected regression tests passed**, covering `test_cdx0_evidence`, `test_codex_fixes`, `test_final_audit_fixes`, and `test_readiness_rm`. Seven tests requiring filesystem writes were excluded before execution. Persistence behavior therefore received source inspection and synthetic consumption checks, rather than write-based verification.

| Requirement | Recheck |
|---|---|
| FA-02 / CX-1 — PBQ blank/partial evidence | Passing grading/mapping regressions. Independently graded all 77 PBQs blank: **0 positive fractions, 0 positive mapped subitems**. |
| FA-03 — revealed repeats | Original reproductions and cross-mode regression checks remain fixed. |
| FA-04 — guess-heavy mocks | Majority-guess rejection and overall readiness controls pass. |
| FA-05 / CX-2 — spacing holds | Selection, hold explanations, and delayed-retrieval recovery checks pass. |
| CX-3 — revisions/retirement | Original reproductions pass, including CDX5-01 and legacy mock forms without fingerprints. |
| CX-4 — exposure independent of eligibility | Provisional, unreviewed, retired, superseded and external-exposure checks pass. |
| CX-5 — intended-level reachability | All 718 concepts and 2,314 intended dimensions reachable; zero fallback items. |
| CX-6 — shared cognitive levels | Selected shared-accessor and consumer checks pass. |
| CX-7 — abandoned mocks | Synthetic ledger-consumption checks pass; write-dependent lifecycle tests excluded. |

The additional consumer review covered mastery dimensions, PBQ subitem evidence, acronym readiness, mock qualification, v2 previews, progress, coverage, feedback, planner exposure, and spacing holds. I found no additional demonstrated path that inflates evidence or bypasses `attempt_verdict`.

The genuine top-readiness control returned:

```text
bank_targets_met_external_criteria_not_verified
```

The verdict branches at [readiness.py:730](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:730) remain `insufficient_evidence`, that explicitly limited bank verdict, and `not_yet`. No branch returns “exam ready.”

Mastery remains attainable. `mastery.reachability` reports **718/718 complete concepts**, including **160/160 intended advanced dimensions**, with zero incomplete concepts. I also ran `tools.attainability_sim.simulate` in memory with memoized static loaders, the strong learner, and a five-day limit:

| Objective | Intended dimensions reached | All reached by | Never reached |
|---|---:|---:|---:|
| 1.1 | 31/31 | Day 2 | 0 |
| 4.2 | 31/31 | Day 2 | 0 |

| Summary | Result |
|---|---|
| CDX5-01 | **VERIFIED-FIXED** |
| Cycles 1–4 reproduction checks | Remain fixed |
| New CDX6 findings | None demonstrated |
| Remaining critical/high/medium findings in requested scope | 0 |
| Selected regressions | 103 passed; 7 write-dependent tests excluded |
| Attainability regressions | None observed |
| Overall verdict | **PASS** |

**Overall verdict: PASS.** This verdict covers the requested evidence and attainability audit; it does not resolve the ledger’s separate CX-8/CX-9 content-validity and originality limitations.