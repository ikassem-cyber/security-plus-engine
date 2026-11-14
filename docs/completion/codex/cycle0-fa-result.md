**Overall verdict: FAIL.** FA-02, FA-04 and FA-05 are verified fixed. FA-03 is fixed for MCQ mastery, but PBQ and acronym paths still accept revealed evidence. Additional probes found readiness inflation through abandoned PBQs and superseded mock content.

No files were modified, and no `data/user/` contents were read. Python used `PYTHONPATH=src`, disabled bytecode writes, and used synthetic in-memory histories. **50 read-only regression tests passed.** Four tests requiring temporary-file writes were omitted.

**Findings**

| ID | Severity | Status | Finding and location |
|---|---|---|---|
| CDX0-01 | high | VERIFIED-FIXED | **FA-02:** omissions and positive subitems inside zero-score tasks give no positive concept evidence. [mastery.py:235](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:235) |
| CDX0-02 | medium | NOT FIXED | **FA-03 residual:** PBQ core and PBQ-dimension evidence bypass the revealed-repeat filter. A PBQ answered one hour after exposure still combines with an MCQ to demonstrate application. [mastery.py:873](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:873), [mastery.py:787](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:787) |
| CDX0-03 | low | VERIFIED-FIXED | **FA-04:** majority-guess mocks are rejected with `guess_majority`. [readiness.py:450](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:450) |
| CDX0-04 | low | VERIFIED-FIXED | **FA-05:** selection retries other items; spacing exhaustion explains the hold and release time. [adaptive_session.py:277](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/adaptive_session.py:277) |
| CDX0-05 | high | NEW | **Previously exposed PBQs still satisfy readiness.** The PBQ readiness calculation receives no exposure ledger. Eight PBQs exposed the previous day still count as first attempts and permit the top verdict. [readiness.py:562](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:562) |
| CDX0-06 | medium | NEW | **Acronym “demonstrated” accepts revealed repeats and stale evidence.** It checks latest sure-correct answers without the reveal rule or evidence window. Both immediate corrections and 100-day-old versions demonstrate the acronym. This inflates the acronym report; it does not independently establish the overall top verdict. [readiness.py:518](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:518) |
| CDX0-07 | high | NEW | **Mocks bypass content-version invalidation.** Provenance checks current item IDs, not the versions answered. With all 270 mock MCQ versions invalidated in memory, all three mocks still qualify and readiness retains its top verdict. [readiness.py:393](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:393) |
| CDX0-08 | low | NEW | **Retired PBQs retain PBQ-dimension mastery.** Retirement excludes core evidence but not the separate `pbq` dimension. Synthetic retirement produces application `none`, PBQ `demonstrated`. No installed PBQ is currently retired, limiting present impact. [mastery.py:787](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:787) |

**Exact verification of FA-02..FA-05**

I ran:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
SPE_DATA_DIR=/tmp/spe-audit-nonexistent-20261109 python3 -B - <<'PY'
import os,unittest
from tests import test_final_audit_fixes as t
os.environ['SPE_DATA_DIR']='/tmp/spe-audit-nonexistent-20261109'
for name in ['FA02OmissionNeverPositiveTests','FA03RevealedRepeatTests','FA04GuessMajorityMockTests','FA05SpacingReasonTests']:
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(getattr(t,name))
 result=unittest.TestResult();suite.run(result)
 print(name,result.testsRun,'failures',len(result.failures),'errors',len(result.errors))
PY
```

Output:

```text
FA02OmissionNeverPositiveTests 7 failures 0 errors 0
FA03RevealedRepeatTests 7 failures 0 errors 0
FA04GuessMajorityMockTests 2 failures 0 errors 0
FA05SpacingReasonTests 3 failures 0 errors 0
```

These include the exact PBQ-0007 → 4.3-C17 reproduction, zero-score/select-all cases, Q2593/Q3140 revealed-repeat reproduction, majority-guess mocks, and spacing exhaustion. The FA-03 tests cover MCQs; CDX0-02 demonstrates the uncovered PBQ path.

**Exact reproductions for the residual and new findings**

The following is the code I ran. Fixture imports supply synthetic records and small synthetic question/PBQ definitions; `control()` supplies a synthetic learner over the installed bank. The content-revision patch changes memory only.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src \
SPE_DATA_DIR=/tmp/spe-audit-nonexistent-20261109 python3 -B - <<'PY'
import os
from datetime import timedelta
from unittest.mock import patch
from security_plus_engine import readiness, evidence
from tests.test_codex_fixes import NOW,Q,att,master,PB,SUB_MAP,pbq_attempt
from tests.test_b3_readiness import control,QUESTIONS,WEIGHTS,NOW as RN
os.environ['SPE_DATA_DIR']='/tmp/spe-audit-nonexistent-20261109'
# PBQ exposure and retirement.
q=Q('A0','A-C1')
r=pbq_attempt({'T1':{'S1':'c1','S2':'c2','S3':'c1'}},hours_ago=1)
s=master([q],[att(q,at=NOW-timedelta(days=3))],[r],pbqs=[PB],subitems=SUB_MAP,
         exposures={'PB-X':[NOW-timedelta(hours=2)]})['A-C1']
print('CDX0-02:',s['application']['level'],s['pbq']['level'])
s=master([q],[],[r],pbqs=[dict(PB,retired=True)],subitems=SUB_MAP)['A-C1']
print('CDX0-08:',s['application']['level'],s['pbq']['level'])
# Abandoned PBQs and readiness.
h,p,m=control()
ledger=[{'record_type':'exposure','item_id':x['pbq_id'],'kind':'pbq',
         'timestamp':(RN-timedelta(days=2)).isoformat()} for x in p]
rpt=readiness.readiness(QUESTIONS,h,p,m,WEIGHTS,RN,exposure_ledger=ledger)
print('CDX0-05:',rpt['pbq']['recent_distinct_pbqs'],rpt['pbq']['recent_confident_mean'],rpt['verdict'])
# Acronym report: revealed repeats, then stale evidence.
a,b=Q('AC1','AC-C1'),Q('AC2','AC-C1')
h=[]
for i,q in enumerate([a,b]):
 t=NOW-timedelta(hours=4-i)
 h.extend([att(q,False,'unsure',at=t),att(q,at=t+timedelta(minutes=1))])
entry={'entry_id':'AC','term':'AC','competency':'apply','applied_assessments':['AC1','AC2'],
       'recall_assessments':[],'pbqs':[]}
for age in [0,100]:
 hist=[dict(x,timestamp=(evidence.utc_time(x['timestamp'])-timedelta(days=age)).isoformat()) for x in h]
 rpt=readiness.readiness([a,b],hist,[],[],{'1.0':100},NOW,acronym_entries=[entry],compatibility={})
 print('CDX0-06:',age,rpt['acronyms']['entries']['AC']['status'])
# Mocks answered before an evidence-invalidating revision.
h,p,m=control()
rev={it['id']:[{'revised_at':RN-timedelta(hours=12),'invalidates_prior_evidence':True,
                'invalidated_fingerprints':[]}] for exam in m for it in exam['items']}
by={q.question_id:q for q in QUESTIONS}
blocked=sum(evidence.evidence_blocker(by[it['id']],{'timestamp':exam['submitted_at']},rev)
            =='superseded_version' for exam in m for it in exam['items'])
with patch.object(evidence,'load_content_revisions',return_value=rev):
 rpt=readiness.readiness(QUESTIONS,h,p,m,WEIGHTS,RN)
print('CDX0-07:',blocked,rpt['mock_exams']['qualifying_count'],rpt['verdict'])
PY
```

Output:

```text
CDX0-02: demonstrated demonstrated
CDX0-08: none demonstrated
CDX0-05: 8 90.0 bank_targets_met_external_criteria_not_verified
CDX0-06: 0 demonstrated
CDX0-06: 100 demonstrated
CDX0-07: 270 3 bank_targets_met_external_criteria_not_verified
```

For CDX0-07, `270` is the number rejected by the shared version blocker, followed by `3` qualifying mocks. This is a controlled revision scenario, not a claim that 270 currently installed items have invalid versions.

**CX-1..CX-7 recheck**

| Prior finding | Result |
|---|---|
| CX-1: PBQ subitem credit | VERIFIED-FIXED, including FA-02 omission/zero-score cases. |
| CX-2: spacing exhaustion and selection holds | VERIFIED-FIXED in tested selection and delayed-retrieval paths. |
| CX-3: content versions and retirement | MCQ study evidence is fixed. Broader coverage remains incomplete: CDX0-07 and CDX0-08. |
| CX-4: exposure independent of eligibility | MCQ path fixed; PBQ consumers remain incomplete: CDX0-02 and CDX0-05. |
| CX-5: intended-level reachability | VERIFIED-FIXED: **718/718 complete concepts; zero fallback items**. |
| CX-6: shared cognitive levels | VERIFIED-FIXED: **zero disagreements across 4,230 reviewed assessments**. |
| CX-7: abandoned-mock exposure | MCQ exposure consumption passed. Writer/CLI wiring reviewed in code; persistence tests omitted because they write files. PBQ consumption fails CDX0-05. |

Blank submissions across the installed PBQ bank produced **zero positive mapped subitems**. Existing targeted tests also passed for quick repetition, provisional/unreviewed exposure, superseded MCQ evidence, retired MCQs, partial PBQ credit and same-item spacing.

**Summary**

| Outcome | Count |
|---|---:|
| VERIFIED-FIXED findings | 3 |
| NOT FIXED residual | 1 |
| NEW findings | 4 |
| Read-only regression tests passed | 50 |
| Write-dependent tests omitted | 4 |

**Overall verdict: FAIL — evidence eligibility is still inconsistent across MCQ mastery, PBQ mastery, acronym reporting and mock readiness.**