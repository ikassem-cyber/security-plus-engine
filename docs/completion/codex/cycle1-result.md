**Overall verdict: FAIL.** All five requested cycle-0 findings are VERIFIED-FIXED. Four additional evidence-inflation paths remain, including three medium-severity findings.

No files were modified or `data/user/` contents read. Probes used synthetic in-memory histories, `PYTHONPATH=src`, disabled bytecode, and a nonexistent `SPE_DATA_DIR`.

The cycle-1 IDs below map the prior findings and identify the new findings.

| ID | Prior finding | Severity | Current location | Status |
|---|---|---|---|---|
| CDX1-01 | CDX0-02: revealed PBQ evidence | medium | [mastery.py:793](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:793) | VERIFIED-FIXED |
| CDX1-02 | CDX0-05: PBQ readiness ignores exposure | high | [readiness.py:319](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:319) | VERIFIED-FIXED |
| CDX1-03 | CDX0-06: revealed/stale acronym evidence | medium | [readiness.py:582](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:582) | VERIFIED-FIXED |
| CDX1-04 | CDX0-07: superseded mock versions | high | [readiness.py:449](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:449) | VERIFIED-FIXED |
| CDX1-05 | CDX0-08: retired PBQ dimension | low | [mastery.py:777](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:777) | VERIFIED-FIXED |

I reran the reproduction code from the prior audit itself. The unmodified code stopped at CDX0-08 with `KeyError: 'A-C1'`, because retirement now removes the concept row entirely. I then changed only that result lookup to report its absence and reran all five:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx1-nonexistent-91462 python3 -B - <<'PY'
import re
from pathlib import Path

code = re.findall(
    r"python3 -B - <<'PY'\n(.*?)\nPY",
    Path("docs/completion/codex/cycle0-fa-result.md").read_text(),
    re.S,
)[1]
code = code.replace(
    "subitems=SUB_MAP)['A-C1']",
    "subitems=SUB_MAP).get('A-C1', "
    "{'application':{'level':'absent'},'pbq':{'level':'absent'}})",
)
exec(code)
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
```

**CDX1-06 — medium — NEW, OPEN: revealed corrections still seed readiness retention.**

Location: [readiness.py:209](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:209), consumed at line 203.

`mcq_evidence` uses `first_attempt` eligibility for its buckets but appends **every** sure-correct result to `concept_strong`. That includes a correction which `attempt_verdict(use="evidence")` explicitly rejects as `revealed_repeat`.

A later fresh answer therefore receives retention credit without any eligible earlier strong evidence. This inflates the readiness retention gate; the reproduction does not claim that this alone satisfies every readiness gate.

**CDX1-07 — medium — NEW, OPEN: the displayed v2 preview bypasses the shared eligibility rule.**

Location: [mastery_v2.py:65](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery_v2.py:65). Display caller: [web_app.py:978](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:978).

`mastery_v2._eligible` independently checks review status and provisional flags. It does not call `attempt_verdict` or exclude retired/superseded items. Eight sure-correct answers on retired items produce `retained`, while current mastery correctly produces no evidence.

The impact is the displayed **v2 preview**. It does not control adaptive scheduling or overall readiness.

**CDX1-08 — medium — NEW, OPEN: mock PBQ conversion changes the version-check timestamp.**

Location: [readiness.py:272](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:272).

`pbq_mock_attempts` sets the converted attempt’s timestamp to submission time. Its `shown_at` preserves sitting start, but that field is used for exposure checks—not content-version checks.

If an invalidating revision occurs during a sitting, the PBQ gate accepts the earlier version because submission occurred after the revision. Judged at sitting start, the shared rule correctly returns `superseded_version`. This is a controlled revision scenario, not a claim about an actual learner sitting.

**CDX1-09 — low — NEW, OPEN: identical earliest-timestamp rows multiply first-attempt evidence.**

Locations: [evidence.py:174](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:174), [readiness.py:187](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:187).

`previous_exposure` considers only strictly earlier timestamps, and `mcq_evidence` does not deduplicate the earliest attempt per item. Forty copies of one attempt therefore count as forty unseen/application attempts.

This requires duplicated/imported history rows. The normal `append_record` writer deduplicates by attempt ID; I did not establish a normal writer path that creates these duplicates.

The exact reproduction for CDX1-06 through CDX1-09 was:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cdx1-nonexistent-91462 python3 -B - <<'PY'
import os
from datetime import timedelta
from security_plus_engine import evidence, readiness, mastery_v2, pbq
from tests.test_codex_fixes import NOW, Q, att, master
from tests.test_b3_readiness import NOW as RN, VARIED_PBQS

os.environ["SPE_DATA_DIR"] = "/tmp/spe-cdx1-nonexistent-91462"

# CDX1-06: an ineligible revealed correction seeds retention.
a, b = Q("R1"), Q("R2")
t = NOW - timedelta(days=8)
h = [
    att(a, False, "unsure", at=t),
    att(a, at=t + timedelta(minutes=1)),
    att(b, at=NOW),
]
v = evidence.attempt_verdict(
    a, h[1], exposures=evidence.all_exposures(h), now=NOW
)
r = readiness.mcq_evidence([a, b], h, NOW, compatibility={})
print("CDX1-06:", v.blocker, r["retained"])

# CDX1-07: retired items still establish v2 retained status.
qs = [Q("V" + str(i), retired=True) for i in range(8)]
h = [
    att(q, at=NOW - timedelta(days=8 if i < 4 else 1))
    for i, q in enumerate(qs)
]
s = mastery_v2.concept_states(qs, h, NOW, compatibility={})[
    qs[0].concept_id
]
print("CDX1-07:", master(qs, h), s["status"], s["state"], s["attempts"])

# CDX1-08: revision during a mock sitting.
pid = VARIED_PBQS[0]
start = RN - timedelta(days=1, hours=2)
end = start + timedelta(minutes=80)
m = {
    "record_type": "mock_exam",
    "started_at": start.isoformat(),
    "submitted_at": end.isoformat(),
    "items": [{
        "kind": "pbq", "id": pid,
        "points": 9, "max": 10, "confidence": "sure",
    }],
}
rev = {pid: [{
    "revised_at": start + timedelta(minutes=40),
    "invalidates_prior_evidence": True,
    "invalidated_fingerprints": [],
}]}
p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == pid)
v = evidence.attempt_verdict(
    p, {"timestamp": start.isoformat()},
    kind="pbq", use="status", revisions=rev,
)
print(
    "CDX1-08:", v.blocker,
    readiness.pbq_evidence(
        [], RN, mock_history=[m], revisions=rev
    )["by_pbq"],
)

# CDX1-09: duplicate earliest attempts inflate first-attempt counts.
q = Q("D1")
a = att(q)
for n in [1, 40]:
    r = readiness.mcq_evidence(
        [q], [dict(a) for _ in range(n)], NOW, compatibility={}
    )
    print("CDX1-09:", n, r["unseen"]["total"], r["application"]["total"])
PY
```

Exact output:

```text
CDX1-06: revealed_repeat {'correct': 1, 'total': 1, 'accuracy': 100.0}
CDX1-07: {} preview_inactive retained 8
CDX1-08: superseded_version {'PBQ-0001': 90.0}
CDX1-09: 1 1 1
CDX1-09: 40 40 40
```

The brief recheck of the earlier ledger findings produced:

| Finding | Result |
|---|---|
| FA-02 / CX-1: PBQ omissions and partial credit | VERIFIED-FIXED in tested cases. All 77 installed PBQs graded blank produced **zero positive mapped subitems**. |
| FA-03: revealed-repeat evidence | Original MCQ and PBQ reproductions fixed; readiness retention still has CDX1-06. |
| FA-04: majority-guess mocks | VERIFIED-FIXED. |
| FA-05 / CX-2: spacing holds and exhaustion | VERIFIED-FIXED in tested selection paths, explanations and delayed-retrieval cases. |
| CX-3: revisions and retirement | Original reproductions fixed; additional consumers/timing cases remain in CDX1-07 and CDX1-08. |
| CX-4: exposure independent of eligibility | Tested active consumers preserve exposure from provisional, retired and superseded attempts. |
| CX-5: intended-level reachability | **718/718 complete concepts; zero fallback items.** |
| CX-6: shared cognitive levels | Targeted accessor/readiness/coverage tests passed; all **4,230** reviewed assessments have reviewed evidence levels. |
| CX-7: abandoned mocks | Synthetic ledger consumption passed, including PBQs. Persistence-writing tests were excluded; CLI/web wiring was reviewed. |

Across the three targeted regression modules, **63 read-only tests passed**. Four write-dependent tests were omitted.

Mastery remains attainable in the requested simulations. Using `tools.attainability_sim.simulate` with its default strong learner and memoized static loaders:

| Objective | Intended dimensions reached | Day all reached | Never reached |
|---|---:|---:|---:|
| 1.1 | 31/31 | 2 | 0 |
| 4.2 | 31/31 | 2 | 0 |

The readiness control still reaches only:

```text
bank_targets_met_external_criteria_not_verified
```

The verdict branches at [readiness.py:717](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:717) return that value, `not_yet`, or `insufficient_evidence`. I found no branch returning “exam ready.”

| Summary | Count |
|---|---:|
| Requested cycle-0 findings VERIFIED-FIXED | 5 |
| New critical/high findings | 0 |
| New medium findings remaining | 3 |
| New low findings remaining | 1 |
| Read-only regression tests passed | 63 |
| Write-dependent tests omitted | 4 |

**Overall verdict: FAIL — medium-severity evidence inflation and shared-rule bypasses remain.**