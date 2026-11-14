**Overall verdict: FAIL.** Both cycle-3 findings are VERIFIED-FIXED. Two new medium findings remain.

No files were modified or `data/user/` contents read. Probes used synthetic in-memory histories, `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, and nonexistent `SPE_DATA_DIR` paths. Fixture imports clear that variable; probes restored it before evaluation.

**Previous findings**

I reran the prior audit’s own reproduction code. Cycle-3’s original calls now reject missing context. Adding only the required context argument to the same reproduction produced:

```text
CDX3-01 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-01 coverage: False
CDX3-01 feedback: learning 0
CDX3-01 readiness: 0
CDX3-02 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-02 progress: learning 0
CDX3-02 readiness: 0
```

| Findings | Status |
|---|---|
| CDX3-01: coverage/feedback eligibility bypass | VERIFIED-FIXED |
| CDX3-02: progress lacks external exposure | VERIFIED-FIXED |
| CDX2-01: stale retention seed | VERIFIED-FIXED |
| CDX2-02: revealed corrections restore v2 retention | VERIFIED-FIXED |
| CDX2-03: planner removes provisional exposure | VERIFIED-FIXED |
| CDX1-06/07/08/09 | VERIFIED-FIXED |
| CDX0-02/05/06/07/08 spot checks | VERIFIED-FIXED |

Cycle-1/2 reproduction output:

```text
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

**CDX4-01 — medium — OPEN: unknown items establish displayed support**

Location: [evidence.py:306](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:306).

`EvidenceContext.verdict` unconditionally selects `unknown="no_review_info"`. Consequently, an ID absent from the bank receives evidence eligibility, bypassing the normal `unknown_item` blocker. Two such history entries establish “supported” feedback and progress for a current concept.

This can preserve unsupported claims from removed or otherwise unresolvable items. I did not establish an overall readiness-gate bypass.

Exact reproduction:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx4-nonexistent-938428 python3 -B - <<'PY'
import os
from datetime import timedelta
from tests.test_codex_fixes import NOW, Q, att
from security_plus_engine import evidence, progress, web_service

os.environ['SPE_DATA_DIR']='/tmp/spe-cdx4-nonexistent-938428'
qs=[Q('BANK')]
cid=qs[0].concept_id
h=[
    att(Q('REMOVED1'),at=NOW-timedelta(days=3)),
    att(Q('REMOVED2'),at=NOW-timedelta(days=1)),
]
ctx=evidence.build_context(qs,h,now=NOW)
print('unknown strict/context:',
      evidence.attempt_verdict(None,h[0],now=NOW).blocker,
      ctx.verdict(h[0]).blocker)
print('unknown feedback:',
      web_service.concept_evidence(cid,h,NOW,context=ctx)['status'])
bp={'1.1':{'domain':'1.0','title':'t','concepts':{cid:{}}}}
print('unknown progress:',progress.build_report(
    qs,h,bp,NOW,compatibility={},context=ctx
)['objectives'][0]['status'])
PY
```

Exact output:

```text
unknown strict/context: unknown_item None
unknown feedback: supported
unknown progress: supported
```

The legacy exception should distinguish a known object lacking review metadata from an ID absent from the catalog.

**CDX4-02 — medium — OPEN: malformed exposure history fails open in web mastery**

Location: [web_service.py:347](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:347), also the mock-history handler at line 351. Mastery caller: [web_service.py:338](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:338).

`exposure_map` catches `HistoryError` and replaces malformed ledger or mock history with an empty list. This removes exposures needed by `attempt_verdict`. Answers that should be rejected as revealed repeats can then demonstrate application mastery.

The probe injects the reader’s error without creating or reading a learner file.

Exact reproduction:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx4-nonexistent-938428 python3 -B - <<'PY'
import os
from datetime import timedelta
from unittest.mock import patch
from tests.test_codex_fixes import NOW, Q, att
from security_plus_engine import evidence, mastery, web_service

os.environ['SPE_DATA_DIR']='/tmp/spe-cdx4-nonexistent-938428'
qs=[Q('C1'),Q('C2')]
cid=qs[0].concept_id
h=[att(q,at=NOW-timedelta(days=d)) for q,d in zip(qs,(3,1))]
ledger=[{
    'record_type':'exposure',
    'item_id':q.question_id,
    'timestamp':(NOW-timedelta(days=d,hours=1)).isoformat(),
} for q,d in zip(qs,(3,1))]

def level(shown):
    return mastery.concept_mastery(
        qs,h,(),NOW,exposures=shown
    ).get(cid,{}).get('application',{}).get('level','absent')

print('full ledger:',level(evidence.all_exposures(ledger=ledger)))
with patch.object(
    web_service,'read_exposure_ledger',
    side_effect=web_service.HistoryError('malformed ledger')
), patch.object(web_service,'read_mock_history',return_value=[]):
    print('malformed ledger:',level(web_service.exposure_map()))
PY
```

Exact output:

```text
full ledger: absent
malformed ledger: demonstrated
```

The helper should propagate malformed-history errors so callers cannot make mastery claims using incomplete exposure.

**Brief requirement recheck**

I ran **97 regression tests**, all passing, across `test_cdx0_evidence`, `test_codex_fixes`, `test_final_audit_fixes`, and `test_readiness_rm`. Five tests using temporary directories were excluded before execution.

| Requirement | Result |
|---|---|
| FA-02 / CX-1: PBQ blank/partial evidence | Selected omission, distractor, selection, rule-table, ordering and mapping tests pass. |
| FA-03: revealed repeats | Original reproductions pass; additional exposure-loss path is CDX4-02. |
| FA-04: guess-heavy mocks | Qualification and top-verdict regression tests pass. |
| FA-05 / CX-2: spacing holds | Selection, explanation and delayed-retrieval recovery tests pass. |
| CX-3: revisions/retirement | Reproductions and regression tests pass, including revisions during mocks. |
| CX-4: exposure independent of eligibility | Normal paths pass; malformed-history residual is CDX4-02. |
| CX-5: intended-level reachability | 718/718 concepts complete. |
| CX-6: shared cognitive levels | Selected accessor and consumer tests pass. |
| CX-7: abandoned mocks | Synthetic exposure-consumption tests pass; persistence-writing tests excluded. |

The readiness branches at [readiness.py:732](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:732) remain:

```text
insufficient_evidence
bank_targets_met_external_criteria_not_verified
not_yet
```

The genuine top-verdict control passed. No branch returns “exam ready.”

**Attainability**

`mastery.reachability` reports all **718 concepts complete**. Its 484 unreachable advanced dimensions are explicitly non-intended; they are not attainment failures.

I ran `tools.attainability_sim.simulate` in memory with memoized static loaders, the strong learner, and a five-day limit:

| Objective | Intended dimensions reached | Day all reached | Never reached |
|---|---:|---:|---:|
| 1.1 | 31/31 | 2 | 0 |
| 4.2 | 31/31 | 2 | 0 |

| Summary | Result |
|---|---|
| Cycle-3 findings | 2 VERIFIED-FIXED |
| Cycle-1/2 spot checks | VERIFIED-FIXED |
| CDX4-01 | Medium, OPEN |
| CDX4-02 | Medium, OPEN |
| Selected regression tests | 97 passed |
| Filesystem-dependent tests | 5 excluded |
| Attainability regressions observed | None |
| Overall verdict | **FAIL** |