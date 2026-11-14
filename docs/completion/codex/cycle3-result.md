**Overall verdict: FAIL.** All three cycle-2 findings are VERIFIED-FIXED, and the cycle-1 reproductions remain fixed. Two medium-severity display evidence bypasses remain.

No files were modified or `data/user/` contents read. Probes used synthetic in-memory histories, disabled bytecode, and nonexistent `SPE_DATA_DIR` paths. Fixture imports clear that variable, so probes restored it afterward.

**Prior findings**

I executed the reproduction code from the prior audit itself:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx3-nonexistent-934287 python3 -B - <<'PY'
import re
from pathlib import Path

p = Path("docs/completion/codex/cycle2-result.md").read_text()
blocks = re.findall(r"```(?:bash|python)\n(.*?)```", p, re.S)
for b in blocks:
    if b.startswith("import re"):
        exec(b)
    elif b.startswith("PYTHONPATH="):
        exec(b.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0])
PY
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
STALE SEED: None {'correct': 0, 'total': 1, 'accuracy': 0.0}
V2 CORRECTION: revealed_repeat learning 16
RAW: emerging
PLAN: emerging 3
```

| Finding | Status |
|---|---|
| CDX2-01: stale answers seed readiness retention | VERIFIED-FIXED |
| CDX2-02: revealed corrections restore v2 retained | VERIFIED-FIXED |
| CDX2-03: planner discards provisional exposure | VERIFIED-FIXED |
| CDX1-06/07/08/09 | VERIFIED-FIXED |
| CDX0-02/05/06/07/08 spot checks | VERIFIED-FIXED |

**CDX3-01 — medium — REPRODUCED, OPEN: coverage and answer feedback bypass shared eligibility**

Locations: [coverage.py:175](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/coverage.py:175), [web_service.py:114](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:114).

Both consumers call `learning_state` without its `evidence_ok` callback. Consequently, immediate sure-correct corrections after misses can establish “supported” evidence although `attempt_verdict` rejects those corrections as `revealed_repeat`.

User-visible consumers include coverage’s “Your evidence supported” column at [web_app.py:440](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:440) and answer feedback’s “Concept evidence: supported” caption at [web_app.py:397](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:397).

The reproduction below produces coverage support and feedback support from two rejected corrections. Readiness correctly reports zero supported concepts. This inflates displayed evidence; it does not establish an overall readiness-gate bypass.

**CDX3-02 — medium — REPRODUCED, OPEN: progress ignores mock/ledger exposure**

Location: [progress.py:82](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/progress.py:82). Dashboard caller: [web_service.py:188](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:188).

Progress now calls `attempt_verdict`, but builds its exposure map exclusively from study history:

```python
shown = shared.all_exposures(history, (), (), (), None, now)
```

Its API accepts neither mock history nor ledger exposure. Sure-correct answers shortly after an abandoned mock showing can therefore mark an objective “supported” in progress while readiness rejects the same answers.

This is distinct from CDX3-01: the shared rule is invoked, but required exposure context is absent.

**Exact reproduction for CDX3-01 and CDX3-02**

The coverage fixture replaces only static teaching metadata; the evidence evaluation remains unchanged.

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx3-nonexistent-934287 python3 -B - <<'PY'
import os
from datetime import timedelta
from unittest.mock import patch
from tests.test_codex_fixes import NOW, Q, att
from security_plus_engine import coverage, evidence, progress, readiness, web_service

os.environ['SPE_DATA_DIR']='/tmp/spe-cdx3-nonexistent-934287'
qs=[Q('C1'),Q('C2')]
cid=qs[0].concept_id
h=[]
for q,d in zip(qs,(3,1)):
 t=NOW-timedelta(days=d)
 h += [att(q,False,'unsure',at=t),
       att(q,at=t+timedelta(minutes=1))]

print('CDX3-01 blockers:',[
 evidence.attempt_verdict(
  q,h[i],exposures=evidence.all_exposures(h),now=NOW
 ).blocker for q,i in zip(qs,(1,3))
])
m={'items':[{
 'item_id':'1.1-T01','objective_id':'1.1','text':'test',
 'mapping_basis':'manual','concept_ids':[cid]
}]}
idx=(
 {cid:'1.1'},
 {'1.1':'independent_agent_reviewed'},
 {cid:['independent_agent_reviewed']},
 {}
)
with patch.object(coverage,'_teaching_index',return_value=idx):
 print('CDX3-01 coverage:',
       coverage.item_status(m,qs,h,NOW)[0]['evidence_supported'])
with patch.object(web_service.engine,'QUESTIONS',qs):
 s=web_service.concept_evidence(cid,h,NOW)
 print('CDX3-01 feedback:',s['status'],s['distinct_sure_correct'])
print('CDX3-01 readiness:',readiness.readiness(
 qs,h,[],[],{'1.0':100},NOW,
 acronym_entries=[],compatibility={}
)['concepts_supported'])

h=[att(q,at=NOW-timedelta(days=d)) for q,d in zip(qs,(3,1))]
ledger=[{
 'record_type':'exposure','item_id':q.question_id,
 'timestamp':(NOW-timedelta(days=d,hours=1)).isoformat()
} for q,d in zip(qs,(3,1))]
seen=evidence.all_exposures(h,ledger=ledger)
print('CDX3-02 blockers:',[
 evidence.attempt_verdict(q,a,exposures=seen,now=NOW).blocker
 for q,a in zip(qs,h)
])
bp={'1.1':{
 'domain':'1.0','title':'test','concepts':{cid:{}}
}}
s=progress.build_report(qs,h,bp,NOW,compatibility={})['objectives'][0]
print('CDX3-02 progress:',s['status'],s['supported_concepts'])
print('CDX3-02 readiness:',readiness.readiness(
 qs,h,[],[],{'1.0':100},NOW,
 acronym_entries=[],compatibility={},exposure_ledger=ledger
)['concepts_supported'])
PY
```

Exact output:

```text
CDX3-01 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-01 coverage: True
CDX3-01 feedback: supported 2
CDX3-01 readiness: 0
CDX3-02 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-02 progress: supported 1
CDX3-02 readiness: 0
```

Both fixes require these displays to evaluate support with `attempt_verdict` and the complete study/mock/ledger exposure map.

**Brief ledger recheck**

| Requirement | Result |
|---|---|
| FA-02 / CX-1: PBQ blank/partial submissions | Regression checks pass. All 77 blank PBQs produced zero positive mapped subitems. |
| FA-03: revealed repeats | Main mastery/readiness and v2 fixes pass; display residuals are CDX3-01/02. |
| FA-04: majority-guess mocks | Regression checks pass; all-guess mocks cannot qualify. |
| FA-05 / CX-2: spacing holds | Selection, explicit hold explanations, and delayed-retrieval rescue checks pass. |
| CX-3: revisions and retired items | Original reproductions and shared-consumer checks pass, including revisions during mocks. |
| CX-4: eligibility-independent exposure | Main consumers pass; progress lacks external exposure context, CDX3-02. |
| CX-5: intended-level reachability | 718/718 concepts complete; zero fallback items. |
| CX-6: shared cognitive levels | Targeted accessor and coverage/readiness checks pass. |
| CX-7: abandoned mocks | Synthetic ledger-consumption checks pass. Persistence-writing tests omitted. |

The final selected regression run passed **92 tests** across the Codex fixes, shared-evidence, readiness, final-audit fixes, and delayed-retrieval checks. Four filesystem-dependent tests were excluded. An earlier run encountered one of these tests and stopped its temporary-directory operation under the read-only environment.

The genuine readiness control returned:

```text
bank_targets_met_external_criteria_not_verified
```

The verdict branches at [readiness.py:737](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:737) remain `insufficient_evidence`, that bank-only verdict, or `not_yet`. I found no branch returning “exam ready.”

**Attainability**

I ran `mastery.reachability` against installed content and `tools.attainability_sim.simulate` with the strong learner, five-day limit, and memoized static loaders. No report files were written.

| Objective | Intended dimensions reached | Day all reached | Never reached |
|---|---:|---:|---:|
| 1.1 | 31/31 | 2 | 0 |
| 4.2 | 31/31 | 2 | 0 |

Static reachability reports all **718 concepts** complete, including all **160 intended advanced dimensions**, with **zero fallback items**. These checks found no new attainability regression.

| Summary | Result |
|---|---:|
| Cycle-2 findings VERIFIED-FIXED | 3 |
| Cycle-1 findings VERIFIED-FIXED | 4 |
| New critical/high findings | 0 |
| CDX3-01 — display consumers bypass eligibility | Medium, OPEN |
| CDX3-02 — progress omits external exposure | Medium, OPEN |
| Selected regression tests passed | 92 |
| Filesystem-dependent tests excluded | 4 |
| Overall verdict | **FAIL** |