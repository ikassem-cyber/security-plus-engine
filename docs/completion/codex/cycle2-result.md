**Overall verdict: FAIL.** All four cycle-1 findings are VERIFIED-FIXED in their original reproductions. Two medium-severity inflation paths remain.

No files were modified or `data/user/` contents read. Histories were synthetic and in memory. Python ran with `PYTHONPATH=src`, bytecode disabled, and a nonexistent `SPE_DATA_DIR` restored after fixture imports.

**Prior reproductions**

I extracted and executed my reproduction code directly from `cycle1-result.md`. The original code stopped because rejected evidence now removes result keys. I changed only those lookups to report absence:

```python
import re
from pathlib import Path

blocks = re.findall(
    r"python3 -B - <<'PY'\n(.*?)\nPY",
    Path("docs/completion/codex/cycle1-result.md").read_text(),
    re.S,
)
exec(blocks[0])  # Original cycle-0 rerun.

code = blocks[1].replace(
    'r["retained"]',
    'r.get("retained", {"correct":0,"total":0})',
).replace(
    ')[\n    qs[0].concept_id\n]',
    ').get(qs[0].concept_id, '
    '{"status":"absent","state":"absent","attempts":0})',
)
exec(code)
```

Exact output:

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
```

| Prior finding | Status |
|---|---|
| CDX1-06: revealed corrections seed readiness retention | VERIFIED-FIXED |
| CDX1-07: retired items establish v2 retained status | VERIFIED-FIXED |
| CDX1-08: revision during mock accepted at submission time | VERIFIED-FIXED |
| CDX1-09: duplicate earliest rows multiply evidence | VERIFIED-FIXED |
| CDX0-02/05/06/07/08 | VERIFIED-FIXED |

**CDX2-01 — medium — OPEN: stale answers seed readiness retention**

Location: [readiness.py:214](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:214).

The retention-seed verdict omits `window_start`. A 70-day-old answer is correctly classified as a stale first attempt, but still seeds retention credit for a fresh answer today. This contradicts the documented 60-day retention evidence window.

Exact reproduction:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx2-nonexistent-874341 python3 -B - <<'PY'
import os
from datetime import timedelta
from security_plus_engine import readiness
from tests.test_codex_fixes import NOW, Q, att

os.environ["SPE_DATA_DIR"] = "/tmp/spe-cdx2-nonexistent-874341"
a, b = Q("S1"), Q("S2")
h = [
    att(a, at=NOW - timedelta(days=70)),
    att(b, at=NOW),
]
r = readiness.mcq_evidence(
    [a, b], h, NOW, compatibility={},
    window_start=NOW - timedelta(days=60),
)
print("STALE SEED:", r.get("retained"), r.get("stale_first_attempts"))
PY
```

Exact output:

```text
STALE SEED: {'correct': 1, 'total': 1, 'accuracy': 100.0} {'correct': 0, 'total': 1, 'accuracy': 0.0}
```

Impact: inflates the readiness retention gate. This reproduction does not claim to satisfy every readiness gate.

**CDX2-02 — medium — OPEN: revealed corrections restore v2 “retained”**

Location: [mastery_v2.py:72](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery_v2.py:72). Display consumer: [web_app.py:978](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:978).

The retired-item fix works, but v2 requests `use="status"`, allowing revealed-repeat corrections to become strong evidence. Eight earlier successes followed by eight misses and immediate corrections produce `retained`, even though the shared evidence rule rejects those corrections.

Exact reproduction:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx2-nonexistent-874341 python3 -B - <<'PY'
import os
from datetime import timedelta
from security_plus_engine import evidence, mastery_v2
from tests.test_codex_fixes import NOW, Q, att

os.environ["SPE_DATA_DIR"] = "/tmp/spe-cdx2-nonexistent-874341"
qs = [Q("V" + str(i)) for i in range(8)]
h = [att(q, at=NOW - timedelta(days=8)) for q in qs]
h += [
    att(q, False, "unsure", at=NOW - timedelta(minutes=1))
    for q in qs
]
h += [att(q, at=NOW) for q in qs]
s = mastery_v2.concept_states(qs, h, NOW, compatibility={})[
    qs[0].concept_id
]
v = evidence.attempt_verdict(
    qs[0], h[-8], exposures=evidence.all_exposures(h), now=NOW
)
print("V2 CORRECTION:", v.blocker, s["state"], s["attempts"])
PY
```

Exact output:

```text
V2 CORRECTION: revealed_repeat retained 24
```

The notes explicitly document retaining this v2 repeat design. Nevertheless, it permits the displayed preview to claim retention using evidence the shared rule rejects. Impact is limited to the inactive preview; adaptive mastery and overall readiness use v1.

**CDX2-03 — low — OPEN: planner removes exposure before mastery evaluation**

Locations: [study_plan.py:40](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/study_plan.py:40), [study_plan.py:51](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/study_plan.py:51).

The planner removes provisional attempts before passing history to mastery. Consequently, their exposure disappears, making an immediate correction look fresh.

Exact reproduction:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx2-nonexistent-874341 python3 -B - <<'PY'
import os
from datetime import timedelta
from unittest.mock import patch
from security_plus_engine import study_plan, mastery
from tests.test_codex_fixes import NOW, Q, att

os.environ["SPE_DATA_DIR"] = "/tmp/spe-cdx2-nonexistent-874341"
a, b = Q("P1"), Q("P2")
h = [
    att(a, False, "unsure",
        at=NOW - timedelta(days=2, minutes=1), provisional=True),
    att(a, at=NOW - timedelta(days=2)),
    att(b, at=NOW - timedelta(days=1)),
]
print("RAW:", mastery.concept_mastery(
    [a, b], h, (), NOW
)[a.concept_id]["application"]["level"])
real = mastery.concept_mastery
with patch.object(mastery, "concept_mastery", wraps=real) as spy:
    study_plan.build_plan([a, b], h, now=NOW)
    args, kw = spy.call_args
    print("PLAN:", real(*args, **kw)[
        a.concept_id
    ]["application"]["level"], len(args[1]))
PY
```

Exact output:

```text
RAW: emerging
PLAN: demonstrated 2
```

This establishes an inflated internal mastery result. I did not establish a user-visible mastery claim or readiness-gate effect from this planner discrepancy.

**Brief ledger recheck**

| Requirement | Result |
|---|---|
| FA-02 / CX-1: PBQ blank/partial credit | Tested fixes pass; all 77 blank PBQs yield zero positive mapped subitems. |
| FA-03: revealed repeats | Original MCQ/PBQ fixes pass; v2 residual is CDX2-02. |
| FA-04: majority-guess mocks | Regression checks pass. |
| FA-05 / CX-2: spacing holds | Tested selection, explanation and delayed-retrieval checks pass. |
| CX-3: revisions/retirement | Original and cycle-1 reproductions pass. |
| CX-4: exposure independent of eligibility | Main consumers pass; planner residual is CDX2-03. |
| CX-5: intended-level reachability | 718/718 complete concepts; zero fallback items. |
| CX-6: shared cognitive levels | 4,230 reviewed assessments; zero missing reviewed levels; accessor tests pass. |
| CX-7: abandoned mocks | Synthetic ledger-consumption tests pass; persistence checks omitted. |

The final selected regression run passed **84 tests**. Five tests were omitted. An earlier run encountered one additional write-dependent test: temporary-directory creation was rejected by the read-only environment before its body could write; that test was excluded from the final run.

Attainability results:

| Objective | Dimensions reached | Day all reached | Never reached |
|---|---:|---:|---:|
| 1.1 | 31/31 | 2 | 0 |
| 4.2 | 31/31 | 2 | 0 |

The genuine readiness control returned:

```text
bank_targets_met_external_criteria_not_verified
```

The verdict branches at [readiness.py:729](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:729) remain `insufficient_evidence`, that bank-only verdict, or `not_yet`. No branch returns “exam ready.”

| Summary | Result |
|---|---:|
| Cycle-1 findings VERIFIED-FIXED | 4 |
| Cycle-0 spot checks VERIFIED-FIXED | 5 |
| New critical/high findings | 0 |
| New medium findings remaining | 2 |
| New low findings remaining | 1 |
| Selected regression tests passed | 84 |
| Overall verdict | **FAIL** |