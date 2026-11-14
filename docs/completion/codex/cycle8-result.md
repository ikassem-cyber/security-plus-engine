Snapshot audited: **`snap-m7-c8-20261109-1805`**.

**Six OPEN findings: two high, three medium, one low.** No files were modified, no Git writes occurred, and no `data/user/` contents were accessed. Planner functionality was excluded.

I read `CLAUDE.md`, engine notes §9–§19, policy v7, the adaptive-policy documentation, and the independence standard. The named snapshot manifest was **absent from this copy**, so I could not verify its hashes.

The following are the exact results from rerunning the six original cycle-7 reproduction blocks, unchanged, with their shared setup:

```text
CYC7-01
before_start False 0 ['item_inconsistent_record', 'not_fresh']
during_sitting False 0 ['item_inconsistent_record', 'not_fresh']
interleaved_pbq {} 0
CYC7-02
valid ([None, None], 'demonstrated', 'supported', 2, 2)
missing_answer (['inconsistent_record', 'inconsistent_record'], 'absent', 'learning', 0, 0)
wrong_answer (['inconsistent_record', 'inconsistent_record'], 'absent', 'learning', 0, 0)
wrong_concept (['concept_mismatch', 'concept_mismatch'], 'absent', 'learning', 0, 0)
CYC7-03
purposes ['knowledge_check', 'knowledge_check']
blockers ['not_assessment', 'not_assessment']
feedback learning 0
mastery_contains False
knowledge_check_mock 90 False ['item_not_assessment']
CYC7-04
malformed False blockers ['revealed_repeat', 'revealed_repeat'] support learning mastery absent
malformed True blockers ['exposure_unknown_time', 'exposure_unknown_time'] support learning mastery absent
CYC7-05
all_guess qualifying False guess_share 100.0 rejected ['item_inconsistent_record', 'guess_majority']
guesses_marked_unanswered qualifying False guess_share 0.0 rejected ['item_inconsistent_record', 'contradictory_answered']
provisional_mock qualifying False guess_share 0.0 rejected ['item_provisional']
CYC7-06
bank_pair Q1733 Q1734 5.4-C16 foundational demonstrated
bank_pair Q2474 Q6502 3.4-C08 advanced demonstrated
identical_content True distinct_ids True advanced emerging
```

| Cycle-7 finding | Re-verification |
|---|---|
| CYC7-01 | **STILL OPEN:** original reproduction now blocked; native mock-served PBQ records retain an intra-sitting bypass, CYC8-02. |
| CYC7-02 | **VERIFIED-FIXED:** missing/contradictory answers and concept mismatches supply no positive evidence. |
| CYC7-03 | **VERIFIED-FIXED:** knowledge checks neither establish support nor qualify as assessments. |
| CYC7-04 | **STILL OPEN:** original loader reproduction fixed; readiness subsequently loses malformed-exposure information, CYC8-01. |
| CYC7-05 | **VERIFIED-FIXED:** original answered/provisional flag reproductions rejected. Other malformed mocks remain accepted, CYC8-03. |
| CYC7-06 | **STILL OPEN:** identical-content fallback works without families; live scenario pairs remain separate, and adding families can split identical-content units, CYC8-04/05. |

I also reran the mock timing check with valid `chosen` fields: a clean mock qualified, while before-start and during-sitting reveals produced zero fresh items and `not_fresh`. Thus the MCQ timing repair works beyond the original reproduction’s schema rejection.

All new reproductions below use this shared setup:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cyc8-nonexistent-784567 python3 -B -
```

```python
import json
from pathlib import Path
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, mastery, readiness, pbq
from security_plus_engine import web_service as ws

T = datetime(2026, 11, 9, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}

def answer(q, when, **extra):
    return dict(
        question_id=q.question_id, concept_id=q.concept_id,
        answer=q.correct_answer, correct=True, confidence="sure",
        timestamp=when.isoformat(),
        content_fingerprint=evidence.content_fingerprint(q), **extra,
    )

def mock(qs):
    return dict(
        record_type="mock_exam",
        started_at=(T-timedelta(hours=2)).isoformat(),
        submitted_at=(T-timedelta(hours=1)).isoformat(),
        minutes_used=60,
        overall=dict(percent=100, items=len(qs)),
        unseen=dict(percent=100),
        items=[
            dict(
                id=q.question_id, kind="mcq", points=1, max=1,
                correct=True, answered=True, chosen=q.correct_answer,
                confidence="sure", domain=q.domain,
                content_fingerprint=evidence.content_fingerprint(q),
            ) for q in qs
        ],
    )

def assess(m, qs, study=()):
    return readiness.mock_evidence(
        [m], T, validated_ids={q.question_id for q in qs},
        questions=qs, study_history=study, duration_minutes=90,
    )["results"][0]
```

**CYC8-01 — high — OPEN: Readiness loses exposure metadata and credits revealed answers as unseen evidence**

`readiness.mcq_evidence` merges external timestamps by assigning dictionary values, without merging their tags or tainted-item set. With a normal `attempt_id`, the verdict searches the incomplete tagged map and misses the external exposure. `readiness()` additionally converts its exposure object into a plain dictionary, losing malformed-time markers.

Open-session showings are also absent from readiness’s inputs, although the web evidence context includes them.

Evidence:

- `src/security_plus_engine/readiness.py:150` — timestamp-only merge.
- `src/security_plus_engine/evidence.py:216` — tagged lookup when own-showing exclusions exist.
- `src/security_plus_engine/readiness.py:655` — exposure reconstruction and metadata loss.
- `src/security_plus_engine/web_app.py:1061` — readiness receives the ledger, without open-session showings.

Reproduction:

```python
q = B["Q1733"]
a = answer(q, T-timedelta(days=1), attempt_id="ANSWER-1")

for label, stamp in (
    ("valid", (T-timedelta(days=1, hours=1)).isoformat()),
    ("malformed", {}),
):
    ledger = [
        dict(record_type="exposure", item_id=q.question_id, timestamp=stamp)
    ]
    ctx = evidence.build_context([q], [a], ledger=ledger, now=T)
    r = readiness.readiness(
        [q], [a], [], [], {q.domain: 100}, T, exposure_ledger=ledger
    )
    print(label, ctx.verdict(a).blocker, r["mcq"].get("unseen_sure"))

row = dict(
    item_id=q.question_id,
    shown_at=(T-timedelta(days=1, hours=1)).isoformat(),
    owner_attempt_id="OTHER",
)
with (
    patch.object(ws, "read_pbq_history", return_value=[]),
    patch.object(ws, "read_mock_history", return_value=[]),
    patch.object(ws, "read_exposure_ledger", return_value=[]),
    patch.object(evidence, "open_session_showings", return_value=[row]),
):
    ctx = ws.evidence_context([a], now=T)
    r = readiness.readiness([q], [a], [], [], {q.domain: 100}, T)
    print("open_session", ctx.verdict(a).blocker,
          r["mcq"].get("unseen_sure"))
```

Exact output:

```text
valid revealed_repeat {'correct': 1, 'total': 1, 'accuracy': 100.0}
malformed exposure_unknown_time {'correct': 1, 'total': 1, 'accuracy': 100.0}
open_session revealed_repeat {'correct': 1, 'total': 1, 'accuracy': 100.0}
```

Expected: none of these answers may contribute to confident unseen-answer accuracy, domain/objective coverage, application evidence, or retention seeding. Every readiness consumer must preserve the complete exposure object and use open-session showings.

**CYC8-02 — high — OPEN: A PBQ exposed during a mock can still promote mastery**

For `use="evidence"`, the verdict checks exposure before `shown_at`, without checking intervening exposure before the answer. For `use="first_attempt"`, an absent `answered_at` defaults to `shown_at` instead of the attempt timestamp.

The native PBQ writer records `shown_at` for mock attempts but does not record `answered_at`. A correctly scored record in that native shape therefore bypasses both checks.

Evidence:

- `src/security_plus_engine/evidence.py:361` — first-attempt cutoff defaults to showing time.
- `src/security_plus_engine/evidence.py:373` — evidence branch only checks exposure before showing.
- `src/security_plus_engine/web_service.py:322` — native PBQ record gains `shown_at`, without `answered_at`.
- `src/security_plus_engine/mastery.py:904` — PBQ subitem evidence uses the affected verdict.

Reproduction:

```python
p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0002")
rec = pbq.create_pbq_attempt(
    p,
    pbq.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]}),
    "sure", "mock_exam",
    timestamp=(T-timedelta(hours=1)).isoformat(),
)
rec.update(
    shown_at=(T-timedelta(hours=2)).isoformat(),
    attempt_id="PBQ-ANSWER",
)
seen = evidence.collect_exposures(
    ledger=[dict(
        record_type="exposure", item_id=p["pbq_id"],
        timestamp=(T-timedelta(hours=1, minutes=30)).isoformat(),
    )], now=T,
)

q = B["Q2526"]
m = mastery.concept_mastery(
    QUESTIONS, [answer(q, T-timedelta(days=3))], [rec], T,
    exposures=seen,
)
print("advanced", m[q.concept_id]["advanced"]["level"],
      "pbq", m[q.concept_id]["pbq"]["level"])
print("pbq_readiness",
      readiness.pbq_evidence([rec], T, exposures=seen)["by_pbq"])

for explicit in (False, True):
    r = dict(rec, **({"answered_at": rec["timestamp"]} if explicit else {}))
    print("explicit_answer_time", explicit, [
        (use, evidence.attempt_verdict(
            p, r, kind="pbq", use=use, positive=True,
            exposures=seen, now=T,
        ).blocker)
        for use in ("evidence", "first_attempt")
    ])
```

Exact output:

```text
advanced demonstrated pbq demonstrated
pbq_readiness {'PBQ-0002': 100.0}
explicit_answer_time False [('evidence', None), ('first_attempt', None)]
explicit_answer_time True [('evidence', None), ('first_attempt', 'prior_exposure')]
```

Expected: the intervening reveal must invalidate positive PBQ evidence. This example promotes **4.9-C04 advanced mastery** using the contaminated PBQ. Adding an explicit answer time fixes first-attempt rejection but still leaves the mastery evidence bypass.

The `pbq_readiness` result above tests native PBQ history independently; when corresponding mock history is supplied, its separately reconstructed record can reject the attempt.

**CYC8-03 — medium — OPEN: Incomplete mock validation accepts wrong answers and impossible answer times**

Mock validation copies the selected answer into its pseudo-attempt only when the item contains `correct`. Removing that field suppresses answer validation, while positive stored points remain valid.

Separately, freshness trusts `answered_at` without checking that it falls within the sitting. A timestamp 200 days before the sitting hides during-sitting reveals.

Evidence:

- `src/security_plus_engine/readiness.py:446` — correctness-field-dependent answer validation.
- `src/security_plus_engine/readiness.py:481` — score consistency check is likewise conditional.
- `src/security_plus_engine/readiness.py:504` — unbounded answer-time cutoff.

Reproduction:

```python
qs = [
    q for q in QUESTIONS
    if q.purpose == "assessment" and not q.retired
    and q.content_review.get("status") in evidence.VALIDATED
][:90]

for mode in ("valid", "missing_correct_wrong_choice", "invalid_answer_time"):
    m, study = mock(qs), []
    if mode == "missing_correct_wrong_choice":
        for it, q in zip(m["items"], qs):
            it.pop("correct")
            it["chosen"] = q.correct_answer % 4 + 1
    if mode == "invalid_answer_time":
        for it in m["items"]:
            it["answered_at"] = (T-timedelta(days=200)).isoformat()
        study = [
            dict(
                answer(q, T-timedelta(hours=1, minutes=30)),
                correct=False, answer=q.correct_answer % 4 + 1,
                provisional=True,
            ) for q in qs
        ]
    r = assess(m, qs, study)
    print(mode, r["qualifying"], r["fresh_items"], r["rejected"])
```

Exact output:

```text
valid True 90 []
missing_correct_wrong_choice True 90 []
invalid_answer_time True 90 []
```

Expected: contradictory or incomplete scored records must be rejected, and answer times must be validated against the sitting. These require malformed/imported histories; I did not demonstrate ordinary writers creating them.

**CYC8-04 — medium — OPEN: Known same-family bank pairs still satisfy distinct-item mastery**

There is no installed family file. The pending D1/D4 proposal also omits the two explicit SAME examples in the permanent standard, from Domains 3 and 5. Both remain capable of demonstrating a dimension.

Evidence:

- `src/security_plus_engine/evidence.py:526` — absent family file means no grouping.
- `src/security_plus_engine/mastery.py:828` — resulting units determine mastery distinctness.
- `docs/completion/independence/standard.md:38` — explicit SAME examples.
- `src/security_plus_engine/data/questions/domain_5_objective_5_4.json:967` and `:997`.
- `src/security_plus_engine/data/questions/domain_3_hard_d3.json:654`.
- `src/security_plus_engine/data/questions/domain_3_mastery_h06.json:65`.

Concrete pairs:

| Pair | Concept/dimension | Assessment |
|---|---|---|
| Q1733 / Q1734 | 5.4-C16 / foundational | Same retailer–mailing-firm scenario, asking controller versus processor. |
| Q2474 / Q6502 | 3.4-C08 / advanced | Related recovery-site setup; explicitly classified SAME by the permanent standard. Q6502 adds a tighter RPO decision. |

Reproduction:

```python
P = Path("docs/completion/independence/ruleb-d1d4/families-final-v5.json")
block = json.loads(P.read_text())["install_format"]
proposed = {
    q: f for f, ids in block["families"].items() for q in ids
}

for ids in (("Q1733", "Q1734"), ("Q2474", "Q6502")):
    qs = [B[i] for i in ids]
    h = [answer(q, T-timedelta(days=2-i)) for i, q in enumerate(qs)]
    cid, dim = qs[0].concept_id, evidence.cognitive_level(qs[0])[0]
    for label, f in (
        ("installed", None),
        ("proposed", proposed),
        ("pair_grouped", {i: "PAIR" for i in ids}),
    ):
        m = mastery.concept_mastery(
            qs, h, now=T, pbqs=[], subitems={}, families=f
        )
        print(*ids, label, dim, m[cid][dim]["level"])
```

Exact output:

```text
Q1733 Q1734 installed foundational demonstrated
Q1733 Q1734 proposed foundational demonstrated
Q1733 Q1734 pair_grouped foundational emerging
Q2474 Q6502 installed advanced demonstrated
Q2474 Q6502 proposed advanced demonstrated
Q2474 Q6502 pair_grouped advanced emerging
```

Expected: each pair supplies one independent opportunity. This does **not** authorize installing unapproved groupings; it means the snapshot’s independence repair remains incomplete.

**CYC8-05 — medium — OPEN: Adding a family can split identical-content evidence and increase mastery**

Family membership takes precedence over content identity. Consequently, one clone inside a family and an identical clone outside it become two units. Adding a grouping can therefore raise mastery, contradicting the claimed “only merges” safeguard.

Evidence: `src/security_plus_engine/evidence.py:555` returns the family unit before checking the fingerprint.

Reproduction:

```python
q = B["Q6502"]
clone = replace(q, question_id="AUDIT-CLONE")
h = [
    answer(q, T-timedelta(days=2)),
    answer(clone, T-timedelta(days=1)),
]

for label, f in (
    ("no_family", {}),
    ("one_member_grouped", {"Q6502": "F", "Q2474": "F"}),
):
    m = mastery.concept_mastery(
        [q, clone, B["Q2474"]], h, now=T,
        pbqs=[], subitems={}, families=f,
    )
    print(
        label, "units",
        len(set(evidence.unit_map([q, clone], f).values())),
        "advanced", m[q.concept_id]["advanced"]["level"],
    )
```

Exact output:

```text
no_family units 1 advanced emerging
one_member_grouped units 2 advanced demonstrated
```

Expected: content-identity and binding-family relationships must combine conservatively. A family assignment must never split an existing identical-content unit. This is a synthetic catalogue reproduction; the current bank has no identical fingerprints.

**CYC8-06 — low — OPEN: Family loader cannot load the proposed review artifact**

The loader advertises support for an artifact containing `install_format`, but unwraps it only when the top-level `families` key is absent. The proposed artifact contains `"families": 211` as a summary count. Validation then raises an uncaught `AttributeError`.

Evidence:

- `src/security_plus_engine/evidence.py:537` — unwrap condition.
- `src/security_plus_engine/evidence.py:484` — assumes `families` is a dictionary.
- `docs/completion/independence/ruleb-d1d4/families-final-v5.json:8` and `:114`.

Reproduction:

```python
P = Path("docs/completion/independence/ruleb-d1d4/families-final-v5.json")
block = json.loads(P.read_text())["install_format"]
print("block_valid",
      evidence.validate_families(block),
      evidence.validate_family_links(block))
try:
    evidence.load_families(P)
except Exception as exc:
    print(type(exc).__name__ + ": " + str(exc))
```

Exact output:

```text
block_valid [] []
AttributeError: 'int' object has no attribute 'items'
```

Expected: load the documented installable block, or reject the outer format with a controlled validation error. Extracting and loading the block separately works.

The independence checks established the following limits:

| Check | Result |
|---|---|
| Five family-construction integration tests | Passed |
| Five “Independence ≠ mastery” integration tests | Passed |
| Proposed installable block | 211 families, 495 members, 300 links; no validation errors or unknown members |
| Recomputed binding-edge components | Exactly match proposed families |
| Content/family units | 4,955 → 4,671 |
| Concept/dimension opportunity increases under this particular proposal | None |
| Reachable intended dimensions | 2,314 → 2,266 |
| Concepts with every intended dimension reachable | 718 → 675 |

These are **eligibility calculations**, not learner achievement. Empty histories and wrong/guessed attempts gain no mastery from classification. Binding chains, ambiguous grouping, and splitting only after removal of the remaining binding path behaved as specified. CYC8-05 shows that the broader monotonicity claim fails outside this particular proposal.

The policy checks produced these exact observations:

```text
spacing_seconds 43199 emerging
spacing_seconds 43200 demonstrated
guesses emerging
established demonstrated
one_miss at_risk
immediate_correction at_risk
fresh_recovery demonstrated
aged at_risk
delayed_retrieval demonstrated
blank_pbqs 77 positive_mapped_subitems 0 rule_cap 0.5
validated_assessments 4230 label_fallbacks 0
revisions 29 invalidating 18
advanced_intended 160 flag_mismatches 0
```

Foundational implication, PBQ subitem attribution, omission neutrality, zero-score-task exclusion, revision overrides, retirement, unknown-ID rejection, and FR-01 passed the selected regressions. A single later mistake marks an established dimension `at_risk` under the documented policy; immediate corrections do not clear it.

There is **no separate declining-performance trend threshold** in active mastery. Regression uses misses and age; the adaptive strategy modifier reacts after two consecutive misses at a tier. Recovery can clear multiple earlier misses with one qualifying later fresh answer.

The readiness branches at `src/security_plus_engine/readiness.py:740` return only `insufficient_evidence`, `not_yet`, or `bank_targets_met_external_criteria_not_verified`. None returns “exam ready.”

For the historical ledger, **REOPENED** denotes a demonstrated residual in the claimed behavior, even when its original regression passes.

| Prior ID | Status | Evidence |
|---|---|---|
| CX-1 | STILL FIXED | Subitem attribution and zero-score controls pass. |
| CX-2 | STILL FIXED | Spacing, delayed retrieval, holds and attainability pass. |
| CX-3 | STILL FIXED | Revision, retirement and shown-version regressions pass. |
| CX-4 | REOPENED | Readiness loses external exposure metadata; CYC8-01. |
| CX-5 | REOPENED | Independent reachability remains incomplete; CYC8-04. Proposed grouping exposes 48 intended-dimension gaps. |
| CX-6 | STILL FIXED | Shared reviewed-level accessor; zero label fallbacks. |
| CX-7 | REOPENED | Persisted abandoned-mock exposure can be ignored downstream; CYC8-01. |
| FA-01 | STILL FIXED | Reviewed levels installed; zero fallback items. |
| FA-02 | STILL FIXED | All 77 blank PBQs yield zero positive mapped subitems. |
| FA-03 | REOPENED | Mid-sitting PBQ reveal can promote; CYC8-02. |
| FA-04 | STILL FIXED | All-guess and contradictory-unanswered reproductions rejected. |
| FA-05 | STILL FIXED | Spacing exhaustion remains explained. |
| CDX0-01 | STILL FIXED | FA-02 controls pass. |
| CDX0-02 | REOPENED | PBQ evidence cutoff residual; CYC8-02. |
| CDX0-03 | STILL FIXED | Majority-guess rejection passes. |
| CDX0-04 | STILL FIXED | Spacing-hold explanation passes. |
| CDX0-05 | REOPENED | Native mock PBQ history cutoff residual; CYC8-02. |
| CDX0-06 | STILL FIXED | Revealed/stale acronym regressions pass. |
| CDX0-07 | STILL FIXED | Superseded mock-version rejection passes. |
| CDX0-08 | STILL FIXED | Retired PBQ evidence excluded. |
| CDX1-01 | REOPENED | Alias of CDX0-02; CYC8-02. |
| CDX1-02 | REOPENED | Alias of CDX0-05; CYC8-02. |
| CDX1-03/04/05 | STILL FIXED | Acronym, mock-version and retired-PBQ controls pass. |
| CDX1-06 | STILL FIXED | Original revealed-correction retention-seed regression passes. |
| CDX1-07 | STILL FIXED | Inactive v2 preview excludes retired/revised evidence. |
| CDX1-08 | STILL FIXED | Shown-time revision check passes. |
| CDX1-09 | STILL FIXED | Duplicate-row evidence counted once. |
| CDX2-01 | STILL FIXED | Stale retention seeds excluded. |
| CDX2-02 | STILL FIXED | Revealed corrections do not restore v2 retention. |
| CDX2-03 | Not re-audited | Planner functionality explicitly out of scope. |
| CDX3-01 | STILL FIXED | Coverage/feedback require context; knowledge checks rejected. |
| CDX3-02 | STILL FIXED | Progress receives ledger/mock exposure. |
| CDX4-01 | STILL FIXED | Unknown IDs cannot supply evidence. |
| CDX4-02 | REOPENED | Context loading is fixed; readiness aggregation loses taint, CYC8-01. |
| CDX5-01 | STILL FIXED | Shown fingerprint preserved; revised versions rejected. |

Read-only test results:

| Run | Exact result |
|---|---|
| Selected mastery, evidence, readiness, PBQ, adaptive and independence regressions | `Ran 247 tests in 57.466s` — `OK (skipped=2)` |
| Attainability suite | `Ran 7 tests in 223.410s` — `OK` |

The selected runner excluded 21 write-dependent, planner, or broad scanner cases. Tests ran from `/tmp` with bytecode disabled and an audit hook prohibiting filesystem mutations and `data/user/` access. The full write-dependent core, web, and browser suites were not run. The two skips were unavailable Streamlit and the absence of an unreachable-concept fixture.

| Finding | Severity | Status |
|---|---|---|
| CYC8-01 — Readiness exposure metadata loss/omission | high | OPEN |
| CYC8-02 — Mid-sitting PBQ exposure promotes mastery | high | OPEN |
| CYC8-03 — Malformed mocks qualify | medium | OPEN |
| CYC8-04 — Known scenario families remain separate | medium | OPEN |
| CYC8-05 — Families split identical-content units | medium | OPEN |
| CYC8-06 — Proposed artifact loader crashes | low | OPEN |

**Overall verdict: FAIL**