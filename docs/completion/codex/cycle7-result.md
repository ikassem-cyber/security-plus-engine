Found **six open findings: one high and five medium**. The earlier PASS does not hold for the expanded adversarial scope.

I read `CLAUDE.md`, engine notes §9–§18, policy v7, and `docs/adaptive-policy.md`. No files were modified, no Git writes occurred, and no `data/user/` contents were read. Python probes used an audit hook blocking filesystem mutations and access to `data/user/`.

The malformed-record findings below require corrupt or imported histories; I did not demonstrate ordinary answer writers creating those records. The timing finding concerns overlapping study and mock activity.

All reproduction snippets below use this shared setup, followed by the relevant snippet in the same Python process:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cyc7-nonexistent-784567 python3 -B -
```

```python
import io, json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from dataclasses import replace
from unittest.mock import patch
from security_plus_engine.main import QUESTIONS
from security_plus_engine import (
    evidence, history, learning, mastery, readiness, pbq, web_service,
)

T = datetime(2026, 11, 9, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}

def attempt(q, when, correct=True, confidence="sure", **extra):
    return dict(
        question_id=q.question_id, concept_id=q.concept_id,
        answer=q.correct_answer if correct else q.correct_answer % 4 + 1,
        correct=correct, confidence=confidence, timestamp=when.isoformat(),
        content_fingerprint=evidence.content_fingerprint(q), **extra,
    )

def pair(ids):
    qs = [B[i] for i in ids]
    return qs, [
        attempt(q, T-timedelta(days=2-i)) for i, q in enumerate(qs)
    ]

def snapshot(qs, rows, cid=None):
    cid = cid or qs[0].concept_id
    ctx = evidence.build_context(qs, rows, now=T)
    m = mastery.concept_mastery(
        qs, rows, now=T, pbqs=[], subitems={}
    )
    s = learning.learning_state(
        rows, {q.concept_id for q in qs}, now=T, context=ctx
    )
    r = readiness.mcq_evidence(qs, rows, T).get("unseen_sure", {})
    return (
        [ctx.verdict(a).blocker for a in rows],
        m.get(cid, {}).get("foundational", {}).get("level", "absent"),
        s.get(cid, {}).get("status"),
        r.get("correct", 0), r.get("total", 0),
    )

def make_mock(qs):
    items = [
        dict(
            id=q.question_id, kind="mcq", points=1, max=1,
            correct=True, answered=True, confidence="sure", domain=q.domain,
            content_fingerprint=evidence.content_fingerprint(q),
        ) for q in qs
    ]
    return dict(
        record_type="mock_exam",
        started_at=(T-timedelta(hours=2)).isoformat(),
        submitted_at=(T-timedelta(hours=1)).isoformat(),
        minutes_used=60,
        overall=dict(percent=100, items=len(items)),
        unseen=dict(percent=100), items=items,
    )

def assess(m, qs, study=()):
    return readiness.mock_evidence(
        [m], T, validated_ids={q.question_id for q in qs},
        questions=qs, study_history=study, duration_minutes=90,
    )["results"][0]
```

**CYC7-01 — high — OPEN: Answer exposure during an open mock does not invalidate fresh evidence**

Mock freshness checks only exposures **before the sitting starts**. Practice attempts revealing answers during the sitting are ignored. PBQ first-attempt selection likewise sorts and judges mock attempts at `shown_at`, allowing a later mock submission to displace an intervening practice attempt.

Evidence: [readiness.py:502](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:502), [readiness.py:278](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:278), [readiness.py:322](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:322), [evidence.py:230](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:230).

```python
qs = [
    q for q in QUESTIONS
    if q.purpose == "assessment" and not q.retired
    and q.content_review.get("status") in evidence.VALIDATED
][:90]
m = make_mock(qs)

for label, minutes in (("before_start", -1), ("during_sitting", 20)):
    when = learning.utc_time(m["started_at"]) + timedelta(minutes=minutes)
    reveals = [attempt(q, when, False, provisional=True) for q in qs]
    r = assess(m, qs, reveals)
    print(label, r["qualifying"], r["fresh_items"], r["rejected"])

p = pbq.load_pbqs()[0]
practice = dict(
    record_type="pbq_attempt", pbq_id=p["pbq_id"], mode="practice",
    timestamp=(T-timedelta(hours=1, minutes=40)).isoformat(),
    fraction=0, confidence="sure",
)
pm = dict(
    m,
    items=m["items"] + [
        dict(id=p["pbq_id"], kind="pbq", points=0.9, max=1, confidence="sure")
    ],
    overall=dict(percent=round(100*90.9/91, 1), items=91),
)
r = readiness.pbq_evidence([practice], T, mock_history=[pm])
print("interleaved_pbq", r["by_pbq"], r["first_seen_in_mock"])
```

Exact output:

```text
before_start False 0 ['not_fresh']
during_sitting True 90 []
interleaved_pbq {'PBQ-0001': 90.0} 1
```

Expected: an answer revealed through another mode before the scored response must contaminate that response. The engine needs to distinguish the sitting’s own showings from other exposures during the sitting; using its start as the universal exposure cutoff loses that distinction.

**CYC7-02 — medium — OPEN: Malformed attempts can demonstrate mastery and credit an unrelated concept**

The verdict validates status and time but does not validate the selected answer or the relationship between `question_id` and `concept_id`. Consumers trust `correct: true`; canonicalization accepts any currently valid concept ID.

Consequently, missing answers and answers contradicting the current fingerprint’s key receive positive credit. Changing only `concept_id` redirects mastery and displayed support from data-controller questions to a zero-trust concept.

Evidence: [evidence.py:219](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:219), [learning.py:36](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/learning.py:36), [mastery.py:731](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:731), [mastery.py:748](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:748).

```python
qs, base = pair(("Q1733", "Q1734"))

for mode in ("valid", "missing_answer", "wrong_answer", "wrong_concept"):
    rows = [dict(a) for a in base]
    used, cid = qs, qs[0].concept_id

    if mode == "missing_answer":
        for a in rows:
            a.pop("answer")
    if mode == "wrong_answer":
        for a, q in zip(rows, qs):
            a["answer"] = q.correct_answer % 4 + 1
    if mode == "wrong_concept":
        used, cid = qs + [B["Q0084"]], B["Q0084"].concept_id
        for a in rows:
            a["concept_id"] = cid

    print(mode, snapshot(used, rows, cid))
```

Exact output; tuple fields are blockers, foundational level, support status, readiness correct, readiness total:

```text
valid ([None, None], 'demonstrated', 'supported', 2, 2)
missing_answer ([None, None], 'demonstrated', 'supported', 2, 2)
wrong_answer ([None, None], 'demonstrated', 'supported', 2, 2)
wrong_concept ([None, None], 'demonstrated', 'supported', 2, 2)
```

Expected: inconsistent records must supply no positive evidence. Concept attribution must agree with the catalog and compatibility rules. Answer consistency should be checked against the version actually answered, without silently regrading legitimate historical versions.

**CYC7-03 — medium — OPEN: Knowledge checks establish displayed support and qualify as mock assessments**

The shared verdict does not exclude `purpose="knowledge_check"`. Mastery and readiness’s MCQ-history path have local purpose checks, but feedback support and mock qualification do not.

Evidence: [evidence.py:120](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:120), [web_service.py:121](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:121), [learning.py:155](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/learning.py:155), [readiness.py:655](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:655).

```python
qs, rows = pair(("Q0141", "Q0142"))
ctx = evidence.build_context(QUESTIONS, rows, now=T)
s = web_service.concept_evidence(
    qs[0].concept_id, rows, now=T, context=ctx
)
print("purposes", [q.purpose for q in qs])
print("blockers", [ctx.verdict(a).blocker for a in rows])
print("feedback", s["status"], s["distinct_sure_correct"])
print(
    "mastery_contains",
    qs[0].concept_id in mastery.concept_mastery(
        QUESTIONS, rows, now=T, pbqs=[], subitems={}
    ),
)

kcs = [
    q for q in QUESTIONS
    if q.purpose == "knowledge_check"
    and q.content_review.get("status") in evidence.VALIDATED
][:90]
r = assess(make_mock(kcs), kcs)
print("knowledge_check_mock", len(kcs), r["qualifying"], r["rejected"])
```

Exact output:

```text
purposes ['knowledge_check', 'knowledge_check']
blockers [None, None]
feedback supported 2
mastery_contains False
knowledge_check_mock 90 True []
```

Expected: knowledge checks remain exposure or instructional activity across every evidence consumer, including displayed support and mock qualification.

**CYC7-04 — medium — OPEN: Semantically malformed exposure files fail open**

`load_history` validates only a list of objects. An exposure object with an invalid timestamp survives loading; `exposure_times` silently drops it. `load_context` then constructs a usable context and reports positive evidence.

This reopens the broader malformed-exposure fail-closed claim. Invalid JSON and non-object rows remain rejected.

Evidence: [history.py:45](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/history.py:45), [evidence.py:347](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:347), [evidence.py:365](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:365), [evidence.py:381](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:381).

The probe injects JSON through in-memory file handles and executes the real loader:

```python
qs, rows = pair(("Q1733", "Q1734"))
base = Path("/tmp/spe-cyc7-virtual")
real_exists, real_open = Path.exists, Path.open

for malformed in (False, True):
    ledger = [
        dict(
            record_type="exposure", item_id=a["question_id"],
            timestamp={} if malformed else (
                learning.utc_time(a["timestamp"])-timedelta(hours=1)
            ).isoformat(),
        ) for a in rows
    ]
    files = {
        str(base/"pbq_history.json"): "[]",
        str(base/"mock_exam_history.json"): "[]",
        str(base/"exposure_ledger.json"): json.dumps(ledger),
    }

    def exists(p):
        return str(p) in files or real_exists(p)

    def opened(p, *args, **kw):
        return (
            io.StringIO(files[str(p)]) if str(p) in files
            else real_open(p, *args, **kw)
        )

    with patch.object(Path, "exists", exists), patch.object(Path, "open", opened):
        ctx = evidence.load_context(qs, rows, now=T, directory=base)
        s = learning.learning_state(
            rows, {qs[0].concept_id}, now=T, context=ctx
        )
        m = mastery.concept_mastery(
            qs, rows, now=T, pbqs=[], subitems={}, exposures=ctx.exposures
        )

    print(
        "malformed", malformed,
        "blockers", [ctx.verdict(a).blocker for a in rows],
        "support", s[qs[0].concept_id]["status"],
        "mastery", m.get(qs[0].concept_id, {}).get(
            "foundational", {}
        ).get("level", "absent"),
    )
```

Exact output:

```text
malformed False blockers ['revealed_repeat', 'revealed_repeat'] support learning mastery absent
malformed True blockers [None, None] support supported mastery demonstrated
```

Expected: malformed exposure records must withhold evidence reporting or conservatively block affected items, rather than remove their exposure history.

**CYC7-05 — medium — OPEN: Mock validation accepts contradictory answered flags and loses provisional flags**

An all-guess mock qualifies when its positive-scoring items are marked `answered: false`. Those items remain in scoring, while the guess denominator excludes them.

Separately, mock item validation reconstructs an attempt containing only timestamp and fingerprint, discarding provisional flags on both the item and sitting.

Evidence: [readiness.py:456](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:456), [readiness.py:489](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:489), [readiness.py:526](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:526).

```python
qs = [
    q for q in QUESTIONS
    if q.purpose == "assessment" and not q.retired
    and q.content_review.get("status") in evidence.VALIDATED
][:90]

for mode in ("all_guess", "guesses_marked_unanswered", "provisional_mock"):
    m = make_mock(qs)
    for it in m["items"]:
        it["confidence"] = "guess" if mode != "provisional_mock" else "sure"
        if mode == "guesses_marked_unanswered":
            it["answered"] = False
        if mode == "provisional_mock":
            it["provisional"] = True
    if mode == "provisional_mock":
        m["provisional"] = True

    r = assess(m, qs)
    print(
        mode, "qualifying", r["qualifying"],
        "guess_share", r["guess_share"], "rejected", r["rejected"],
    )
```

Exact output:

```text
all_guess qualifying False guess_share 100.0 rejected ['guess_majority']
guesses_marked_unanswered qualifying True guess_share 0.0 rejected []
provisional_mock qualifying True guess_share 0.0 rejected []
```

Expected: contradictory score/answered records must be rejected; provisional status must survive conversion into the shared eligibility check.

**CYC7-06 — medium — OPEN: ID distinctness does not enforce question independence**

Distinctness is determined by `question_id`, without fingerprint or scenario-family deduplication. Different IDs carrying identical content can demonstrate a dimension. The live bank also contains a concrete same-scenario pair accepted as two items.

Evidence: [mastery.py:367](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:367), [mastery.py:602](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/mastery.py:602).

| Live pair | Shared concept/dimension | Sample assessment |
|---|---|---|
| [Q1733](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/data/questions/domain_5_objective_5_4.json:967) / [Q1734](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/data/questions/domain_5_objective_5_4.json:997) | 5.4-C16 / foundational | Same retailer and mailing-firm scenario; asks controller versus processor. Q1733’s feedback explicitly explains the processor relationship subsequently asked by Q1734. |
| [Q2474](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/data/questions/domain_3_hard_d3.json:654) / [Q6502](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/data/questions/domain_3_mastery_h06.json:65) | 3.4-C08 / advanced | Closely related warm-site scenario: 24-hour RTO, nightly backups, rejected hot-site funding, two-week cold-site provisioning. Q6502 changes RPO to four hours, introducing a meaningful additional decision; this is a related-scenario candidate, not a proven equivalent question. |

```python
for ids in (("Q1733", "Q1734"), ("Q2474", "Q6502")):
    qs, rows = pair(ids)
    dim = evidence.cognitive_level(qs[0])[0]
    m = mastery.concept_mastery(
        qs, rows, now=T, pbqs=[], subitems={}
    )[qs[0].concept_id]
    print("bank_pair", *ids, qs[0].concept_id, dim, m[dim]["level"])

q = B["Q6502"]
clone = replace(q, question_id="AUDIT-CLONE")
rows = [
    attempt(q, T-timedelta(days=2)),
    attempt(clone, T-timedelta(days=1)),
]
m = mastery.concept_mastery(
    [q, clone], rows, now=T, pbqs=[], subitems={}
)[q.concept_id]
print(
    "identical_content",
    evidence.content_fingerprint(q) == evidence.content_fingerprint(clone),
    "distinct_ids", q.question_id != clone.question_id,
    "advanced", m["advanced"]["level"],
)
```

Exact output:

```text
bank_pair Q1733 Q1734 5.4-C16 foundational demonstrated
bank_pair Q2474 Q6502 3.4-C08 advanced demonstrated
identical_content True distinct_ids True advanced demonstrated
```

Expected: claims of independent evidence need content/scenario independence controls, not merely different identifiers. This audit establishes the missing control and the examples above; it does not certify independence bank-wide.

The remaining policy checks produced these results:

| Check | Observed result |
|---|---|
| First sure-correct spacing of 11 h 59 min 59 s | `emerging` |
| Spacing of exactly 12 h | `demonstrated` |
| Two correct guesses | `emerging`, never `demonstrated` |
| One later miss in an established dimension | `at_risk` |
| Immediate correction of that miss | Remains `at_risk` |
| Eligible fresh answer on another item of the dimension | Recovers `demonstrated` |
| Established evidence aged beyond 45 days | `at_risk` |
| Genuine same-item delayed retrieval at seven days, with two distinct items present | `demonstrated` |
| Blank grading of all 77 PBQs | **0 positive mapped concept subitems** |
| Reviewed, non-retired assessments | **4,230** |
| Intended reachability | **718/718 concepts; 2,314 intended dimensions** |
| Advanced applicability | **160 intended; 558 explicitly false; 0 flag/intention mismatches** |
| Label fallback items | **0** |
| Revision ledger | **29 rows; 18 invalidating** |
| Top readiness verdict | `bank_targets_met_external_criteria_not_verified` |

Foundational implication, subitem crediting, omission neutrality, zero-task-score exclusion, and the rule-table cap passed the selected regressions. `RULE_TABLE_OVERPERMISSIVE_CAP` remains **0.5** at [pbq.py:586](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/pbq.py:586).

A single mistake can lower the reported stage because the affected established dimension becomes `at_risk`; this is the documented policy, rather than an unexplained threshold change. Guesses may produce `emerging` and calibration data, but do not demonstrate core mastery.

There is **no separate declining-performance trend threshold** in the active mastery policy. Regression uses misses and age; the adaptive policy changes strategy after two consecutive misses at a tier. Recovery can clear multiple historical misses with one qualifying later fresh answer. I did not invent an accuracy or trend threshold absent from the implementation.

The readiness verdict branches remain explicitly limited at [readiness.py:731](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/readiness.py:731); none returns “exam ready.”

For re-verification, **REOPENED** identifies a demonstrated residual in the claimed behavior. Several original reproductions still pass despite those broader residuals.

| Prior ID | Status | Current evidence |
|---|---|---|
| CX-1 | STILL FIXED | Subitem mapping; wrong subitems and zero-score positives excluded. |
| CX-2 | STILL FIXED | Shared spacing holds, delayed retrieval and attainability pass. |
| CX-3 | STILL FIXED | Revision/retirement regressions and shown-fingerprint checks pass. |
| CX-4 | REOPENED | Exposure is retained, but intra-sitting exposure is ignored; malformed rows disappear. CYC7-01/04. |
| CX-5 | STILL FIXED | Numerical intended reachability and zero fallback verified; independence remains CYC7-06. |
| CX-6 | STILL FIXED | Shared reviewed-level accessor checks pass. |
| CX-7 | STILL FIXED | Valid abandoned-mock ledger consumption passes; persistence wiring inspected, write tests excluded. |
| FA-01 | STILL FIXED | Zero fallback items. |
| FA-02 | STILL FIXED | Omission/zero-score regressions pass; all 77 blank PBQs yield zero positive concept subitems. |
| FA-03 | REOPENED | Original immediate-repeat cases pass; active-sitting bypass remains, CYC7-01. |
| FA-04 | REOPENED | Ordinary all-guess rejection passes; contradictory answered flags bypass it, CYC7-05. |
| FA-05 | STILL FIXED | Hold explanation and alternative selection regressions pass. |
| CDX0-01 | STILL FIXED | FA-02 controls pass. |
| CDX0-02 | STILL FIXED | Original PBQ core/dimension revealed-repeat regressions pass. |
| CDX0-03 | REOPENED | FA-04 residual, CYC7-05. |
| CDX0-04 | STILL FIXED | Spacing exhaustion explained. |
| CDX0-05 | REOPENED | PBQ exposure before mock start is honored; intervening practice is bypassed, CYC7-01. |
| CDX0-06 | STILL FIXED | Revealed/stale acronym regressions pass. |
| CDX0-07 | STILL FIXED | Superseded mock-version rejection passes. |
| CDX0-08 | STILL FIXED | Retired PBQ evidence excluded. |
| CDX1-01 | STILL FIXED | Alias of original CDX0-02 regression. |
| CDX1-02 | REOPENED | Alias of CDX0-05; CYC7-01 residual. |
| CDX1-03/04/05 | STILL FIXED | Acronym, mock-version and retired-PBQ regressions pass. |
| CDX1-06 | STILL FIXED | Revealed corrections do not seed retention. |
| CDX1-07 | STILL FIXED | Retired/revised items excluded from v2 preview. |
| CDX1-08 | STILL FIXED | Revision during sitting judged using shown time. |
| CDX1-09 | STILL FIXED | Duplicate-row regression passes. |
| CDX2-01 | STILL FIXED | Stale retention seed excluded. |
| CDX2-02 | STILL FIXED | Revealed corrections do not restore v2 retention. |
| CDX2-03 | STILL FIXED | Planner preserves provisional exposure. |
| CDX3-01 | REOPENED | Required context works; knowledge checks still establish feedback support, CYC7-03. |
| CDX3-02 | STILL FIXED | Progress receives valid mock/ledger exposure. |
| CDX4-01 | STILL FIXED | Unknown IDs rejected. |
| CDX4-02 | REOPENED | Invalid JSON rejected; semantically malformed exposure objects fail open, CYC7-04. |
| CDX5-01 | STILL FIXED | Mock form’s shown fingerprint preserved and revised version rejected. |

Read-only test results:

| Run | Exact result |
|---|---|
| Selected evidence/mastery/readiness/PBQ/adaptive regressions | `Ran 212 tests in 37.166s` — `OK (skipped=2)` |
| Attainability suite | `Ran 7 tests in 101.152s` — `OK` |
| Write-dependent exclusions | **11 tests excluded before the corrected regression run** |

The two skips were unavailable Streamlit and the absence of an unreachable concept fixture. Attainability covered strong learners on 1.1, 4.2 and 4.9, and the improving learner on 4.9.

An initial broader selection ran **214 tests: 0 failures, 3 errors, 2 skips**. Those errors came from temporary-file operations or temporary-directory discovery blocked by the read-only guard. The corrected selection excluded the remaining writers and set `tempfile.tempdir="/tmp"` in memory. No writes succeeded. The full write-dependent core/web/browser suites were not run.

| Finding | Severity | Status | Affected claim |
|---|---|---|---|
| CYC7-01 | high | OPEN | Fresh mock/PBQ evidence after answer exposure |
| CYC7-02 | medium | OPEN | Malformed attempts and concept attribution |
| CYC7-03 | medium | OPEN | Knowledge-check exclusion across consumers |
| CYC7-04 | medium | OPEN | Fail-closed exposure loading |
| CYC7-05 | medium | OPEN | Invalid/all-guess/provisional mock exclusion |
| CYC7-06 | medium | OPEN | Independent distinct-item evidence |

**Overall verdict: FAIL**