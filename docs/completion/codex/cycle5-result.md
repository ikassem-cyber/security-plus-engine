**FAIL. Both cycle-4 findings are VERIFIED-FIXED, but one new medium finding remains: mock scoring can misidentify the content version answered.**

No files were modified or `data/user/` contents read. Probes used synthetic in-memory histories, `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, and a nonexistent `SPE_DATA_DIR`, restored after fixture imports.

**Previous findings**

I extracted and executed the original cycle-4 reproduction code:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx5-nonexistent-938428 python3 -B - <<'PY'
import re
from pathlib import Path

p = Path('docs/completion/codex/cycle4-result.md').read_text()
blocks = re.findall(r"python3 -B - <<'PY'\n(.*?)\nPY", p, re.S)
for i, code in enumerate(blocks):
    print('CYCLE4 REPRO', i + 1)
    try:
        exec(code)
    except Exception as exc:
        print(type(exc).__name__ + ':', str(exc))
PY
```

Exact output:

```text
CYCLE4 REPRO 1
unknown strict/context: unknown_item unknown_item
unknown feedback: learning
unknown progress: learning
CYCLE4 REPRO 2
full ledger: absent
HistoryError: malformed ledger
```

CDX4-01 now rejects unknown IDs consistently. CDX4-02 propagates the history error instead of removing exposure. A separate injected malformed-mock-history error also propagated.

I reran the cycle-1/2 reproduction blocks, preserving the prior absence-safe result lookups. Their output remained:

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

For cycle 3, I reran its reproduction with only the now-required evidence contexts added:

```text
CDX3-01 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-01 coverage: False
CDX3-01 feedback: learning 0
CDX3-01 readiness: 0
CDX3-02 blockers: ['revealed_repeat', 'revealed_repeat']
CDX3-02 progress: learning 0
CDX3-02 readiness: 0
```

| Finding | Status |
|---|---|
| CDX4-01 — unknown IDs establish displayed support | VERIFIED-FIXED |
| CDX4-02 — malformed exposure history fails open | VERIFIED-FIXED |
| CDX3-01/02 — display/context exposure bypasses | VERIFIED-FIXED |
| CDX2-01/02/03 — retention window, v2 corrections, planner exposure | VERIFIED-FIXED |
| CDX1-06/07/08/09 | VERIFIED-FIXED in original reproductions |

**CDX5-01 — medium — REPRODUCED, OPEN: mock scoring stamps the submission-time version as the version answered**

Locations: [mock_exam.py:96](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mock_exam.py:96), [mock_exam.py:169](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mock_exam.py:169), [mock_exam.py:178](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mock_exam.py:178). Acceptance shortcut: [evidence.py:108](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:108).

The mock form stores item IDs without original fingerprints. When scoring, `score_session` uses the supplied current bank for both correctness and the recorded fingerprint.

A mock resumed after a content revision can therefore score an earlier response against the revised key and label it as answering the current version. `superseded` accepts that fingerprint even though the sitting began before an invalidating revision.

The reproduction creates a full 90-item mock. Its first response is wrong against the original key. After a synthetic key revision during the sitting, scoring marks that response correct and the mock qualifies. Replacing only its recorded fingerprint with the original fingerprint correctly rejects the mock.

This inflates mock qualification; I did not demonstrate that this finding alone satisfies every overall readiness gate.

Exact reproduction:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx5-nonexistent-938428 python3 -B - <<'PY'
import os
from dataclasses import replace
from datetime import timedelta
from tests.test_codex_fixes import NOW, Q
from security_plus_engine import evidence, mock_exam, readiness

os.environ['SPE_DATA_DIR'] = '/tmp/spe-cdx5-nonexistent-938428'
qs = [Q(f'M{i}') for i in range(90)]
p = mock_exam.load_profile()
form = mock_exam.assemble_form(
    qs, [], [], [], p, 7, total_items=90, pbq_count=0
)
s = mock_exam.MockExamSession(form, NOW - timedelta(hours=2))
old = {q.question_id: q for q in qs}
for i, it in enumerate(form['items']):
    s.responses[i] = old[it['id']].correct_answer
    s.confidence[i] = 'sure'

id0 = form['items'][0]['id']
s.responses[0] = 2  # Wrong on the version originally shown.
current = dict(old)
current[id0] = replace(old[id0], correct_answer=2)
s.submitted_at = s.started_at + timedelta(minutes=80)
rev = {id0: [{
    'revised_at': s.started_at + timedelta(minutes=40),
    'invalidates_prior_evidence': True,
    'invalidated_fingerprints': [
        evidence.content_fingerprint(old[id0])
    ],
}]}
r = mock_exam.score_session(s, current, {}, p)
r['record_type'] = 'mock_exam'

def check(record):
    x = readiness.mock_evidence(
        [record], NOW, set(current),
        questions=list(current.values()),
        duration_minutes=90, revisions=rev
    )['results'][0]
    return x['qualifying'], x['rejected']

print('form stores original fingerprint:',
      'content_fingerprint' in form['items'][0])
print('scored correct / stamped current:',
      r['items'][0]['correct'],
      r['items'][0]['content_fingerprint']
      == evidence.content_fingerprint(current[id0]))
print('submission-bank fingerprint:', check(r))
r['items'][0]['content_fingerprint'] = (
    evidence.content_fingerprint(old[id0])
)
print('original shown fingerprint:', check(r))
PY
```

Exact output:

```text
form stores original fingerprint: False
scored correct / stamped current: True True
submission-bank fingerprint: (True, [])
original shown fingerprint: (False, ['item_superseded_version'])
```

Preserve the shown version in persisted mock state. If the current catalog differs on resume or submission, retain the original provenance and withhold qualification rather than stamping the new fingerprint.

**Requirement recheck**

I ran **101 tests**, all passing, across `test_cdx0_evidence`, `test_codex_fixes`, `test_final_audit_fixes`, and `test_readiness_rm`. Six file-writing tests were excluded before execution. A Python audit hook blocked unexpected filesystem mutations and access to `data/user/` during the selected test run.

| Requirement | Result |
|---|---|
| FA-02 / CX-1 — PBQ blank/partial credit | Selected grading/mapping regressions pass. Independently graded all 77 PBQs blank: zero positive fractions and zero positive mapped subitems. |
| FA-03 — revealed repeats | Original reproductions and cross-mode exposure tests pass. |
| FA-04 — guess-heavy mocks | Majority-guess rejection and top-verdict regression tests pass. |
| FA-05 / CX-2 — spacing holds | Selection, exhaustion explanations and delayed-retrieval recovery tests pass. |
| CX-3 — revisions/retirement | Prior reproductions pass; new mock provenance residual is CDX5-01. |
| CX-4 — exposure independent of eligibility | Provisional, unreviewed, retired and superseded exposure regressions pass. |
| CX-5 — intended-level reachability | All 718 concepts complete; all 2,314 intended dimensions reachable. |
| CX-6 — shared cognitive levels | Shared-accessor tests pass; all 4,230 reviewed assessment items use reviewed levels, with zero fallbacks. |
| CX-7 — abandoned mocks | Synthetic ledger-consumption tests pass. Persistence-writing tests excluded; wiring inspected. |

The consumer scan and selected consistency tests found no additional demonstrated eligibility bypass. CDX5-01 supplies incorrect provenance to the shared rule rather than omitting the rule.

Readiness’s branches at [readiness.py:731](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:731) remain:

```text
insufficient_evidence
bank_targets_met_external_criteria_not_verified
not_yet
```

The genuine top-verdict regression passed. No branch returns “exam ready.”

**Attainability**

`mastery.reachability` reports **718/718 complete concepts**, **2,314/2,314 intended dimensions reachable**, including all **160 intended advanced dimensions**, and zero fallback items.

I ran `tools.attainability_sim.simulate` in memory with memoized static loaders, the strong learner, and a five-day limit:

| Objective | Intended dimensions reached | Day all reached | Never reached |
|---|---:|---:|---:|
| 1.1 | 31/31 | 2 | 0 |
| 4.2 | 31/31 | 2 | 0 |

| Summary | Result |
|---|---|
| Cycle-4 findings | 2 VERIFIED-FIXED |
| Cycles 1–3 spot checks | Remain fixed |
| CDX5-01 | Medium, REPRODUCED, OPEN |
| New critical/high findings | 0 |
| Selected regression tests | 101 passed |
| File-writing tests excluded | 6 |
| Attainability failures observed | None |
| Overall verdict | **FAIL — one medium finding remains** |