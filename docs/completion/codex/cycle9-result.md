Snapshot audited: **`snap-c9-m7b-20261110`**.

**Five OPEN medium findings.** All six original cycle-8 reproductions are fixed, but additional malformed-history paths still admit evidence. The installed bank also leaves one intended dimension unreachable.

I read `CLAUDE.md`, engine notes §9–§20, policy v7, the adaptive-policy documentation and independence standard. No files were modified, no Git writes occurred, and no `data/user/` contents were read. The requested `snap-c9-m7b-20261110.MANIFEST.sha256` is absent; snapshot hashes could not be verified.

The first four findings require malformed/imported histories. I did not demonstrate ordinary writers producing those records.

**Cycle-8 re-verification**

I first executed the original Python blocks from `docs/completion/codex/cycle8-result.md`, including their original shared setup, unchanged.

| Finding | Result |
|---|---|
| CYC8-01 | **VERIFIED-FIXED** — original ledger, malformed-time and open-session probes receive no unseen credit. |
| CYC8-02 | **VERIFIED-FIXED** — intervening PBQ exposure blocks both verdict uses. |
| CYC8-03 | **VERIFIED-FIXED** — wrong choices and impossible answer times reject mocks. |
| CYC8-04 | **VERIFIED-FIXED** — installed families group both named pairs. |
| CYC8-05 | **VERIFIED-FIXED** — family membership no longer splits identical content. |
| CYC8-06 | **VERIFIED-FIXED** — the original artifact loads without exception. |

Exact output:

```text
CYC8-01
valid revealed_repeat None
malformed exposure_unknown_time None
open_session revealed_repeat None
CYC8-02
advanced emerging pbq attempted
pbq_readiness {}
explicit_answer_time False [('evidence', 'revealed_repeat'), ('first_attempt', 'prior_exposure')]
explicit_answer_time True [('evidence', 'revealed_repeat'), ('first_attempt', 'prior_exposure')]
CYC8-03
valid True 90 []
missing_correct_wrong_choice False 90 ['item_inconsistent_record']
invalid_answer_time False 0 ['invalid_answer_time', 'not_fresh']
CYC8-04
Q1733 Q1734 installed foundational emerging
Q1733 Q1734 proposed foundational demonstrated
Q1733 Q1734 pair_grouped foundational emerging
Q2474 Q6502 installed advanced emerging
Q2474 Q6502 proposed advanced demonstrated
Q2474 Q6502 pair_grouped advanced emerging
CYC8-05
no_family units 1 advanced emerging
one_member_grouped units 1 advanced emerging
CYC8-06
block_valid [] []
```

The explicitly supplied old D1/D4 proposal still omits the Domain 3/5 examples; the installed file contains their groupings.

I also reran all six original cycle-7 blocks. **CYC7-01..06 are VERIFIED-FIXED on those reproductions.** Exact output:

```text
CYC7-01
before_start False 0 ['item_inconsistent_record', 'not_fresh']
during_sitting False 0 ['item_inconsistent_record', 'not_fresh']
interleaved_pbq {} 0
CYC7-02
valid ([None, None], 'emerging', 'learning', 2, 2)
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
bank_pair Q1733 Q1734 5.4-C16 foundational emerging
bank_pair Q2474 Q6502 3.4-C08 advanced emerging
identical_content True distinct_ids True advanced emerging
```

**New reproductions**

All following snippets use this shared setup:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cyc9-nonexistent-784567 python3 -B -
```

```python
from datetime import datetime, timedelta, timezone
from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, mastery, readiness, pbq

# Synthetic time after the installed revision timestamps.
T = datetime(2026, 11, 12, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}

def answer(q, when, **extra):
    return dict(
        question_id=q.question_id, concept_id=q.concept_id,
        answer=q.correct_answer, correct=True, confidence="sure",
        timestamp=when.isoformat(),
        content_fingerprint=evidence.content_fingerprint(q), **extra,
    )

def level(qs, rows):
    m = mastery.concept_mastery(
        qs, rows, now=T, pbqs=[], subitems={}
    )
    return m.get(qs[0].concept_id, {}).get(
        evidence.cognitive_level(qs[0])[0], {}
    ).get("level", "absent")
```

**CYC9-01 — medium — OPEN: Readiness discards malformed exposure-bearing records before strict parsing**

`collect_exposures` conservatively taints IDs named by malformed list-valued identifiers. `readiness()` filters those records out before constructing its context. Consequently, readiness reports unseen success where a context built from the original history rejects positive evidence.

Evidence:

- `src/security_plus_engine/readiness.py:678` — PBQ history filtered before exposure collection.
- `src/security_plus_engine/readiness.py:679` — study history filtered before exposure collection.
- `src/security_plus_engine/readiness.py:681` — non-object ledger rows discarded.
- `src/security_plus_engine/evidence.py:855` and `:860` — original list-valued IDs would taint the named items.

Reproduction:

```python
q = B["Q6502"]
a = answer(q, T-timedelta(days=1))
malformed = dict(
    question_id=[q.question_id], timestamp={}, provisional=True
)

ctx = evidence.build_context([q], [malformed, a], now=T)
r = readiness.readiness(
    [q], [malformed, a], [], [], {q.domain: 100}, T,
    session_showings=[],
)
print("context", ctx.verdict(a).blocker,
      "readiness", r["mcq"].get("unseen_sure"))

try:
    evidence.build_context([q], [a], ledger=[None], now=T)
except evidence.MalformedExposure as exc:
    print("direct_ledger", type(exc).__name__)

r = readiness.readiness(
    [q], [a], [], [], {q.domain: 100}, T,
    exposure_ledger=[None], session_showings=[],
)
print("readiness_ledger", r["mcq"].get("unseen_sure"))
```

Exact output:

```text
context exposure_unknown_time readiness {'correct': 1, 'total': 1, 'accuracy': 100.0}
direct_ledger MalformedExposure
readiness_ledger {'correct': 1, 'total': 1, 'accuracy': 100.0}
```

Expected: construct exposure information from the original inputs before sanitizing evidence candidates. Preserve taint or withhold reporting. The list-ID object can survive the real history loader; the non-object ledger example demonstrates an additional public-API inconsistency—the file loader itself rejects non-object rows.

**CYC9-02 — medium — OPEN: Future showing times bypass the revealed-repeat rule and demonstrate mastery**

The verdict validates the attempt timestamp but accepts `shown_at` without checking its relationship to the attempt timestamp or `now`. A future showing makes a recent reveal appear more than seven days old.

Evidence:

- `src/security_plus_engine/evidence.py:347` — validates the attempt timestamp.
- `src/security_plus_engine/evidence.py:357` — accepts the showing timestamp without chronological validation.
- `src/security_plus_engine/evidence.py:393` — measures the retrieval gap from that showing.
- `src/security_plus_engine/mastery.py:749` — consumes the resulting verdict.

Reproduction:

```python
qs = [B["Q6502"], B["Q6960"]]

for label, future in (("normal", False), ("future_shown", True)):
    h = []
    for i, q in enumerate(qs):
        when = T-timedelta(days=3-i)
        h.append(dict(
            answer(q, when-timedelta(minutes=1)), provisional=True
        ))
        extra = (
            {"shown_at": (T+timedelta(days=100)).isoformat()}
            if future else {}
        )
        h.append(answer(q, when, attempt_id=q.question_id, **extra))

    ctx = evidence.build_context(qs, h, now=T)
    print(label, [ctx.verdict(a).blocker for a in h[1::2]], level(qs, h))
```

Exact output:

```text
normal ['revealed_repeat', 'revealed_repeat'] absent
future_shown [None, None] demonstrated
```

The same bypass affects PBQs:

```python
p = next(x for x in pbq.load_pbqs() if x["pbq_id"] == "PBQ-0002")
rec = pbq.create_pbq_attempt(
    p, pbq.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]}),
    "sure", timestamp=(T-timedelta(days=1)).isoformat(),
)
seen = evidence.collect_exposures(ledger=[dict(
    record_type="exposure", item_id=p["pbq_id"],
    timestamp=(T-timedelta(days=1, minutes=1)).isoformat(),
)], now=T)

for label, r in (
    ("normal", rec),
    ("future_shown", dict(
        rec, shown_at=(T+timedelta(days=100)).isoformat()
    )),
):
    print("pbq", label, evidence.attempt_verdict(
        p, r, kind="pbq", positive=True, exposures=seen, now=T
    ).blocker)
```

Exact output:

```text
pbq normal revealed_repeat
pbq future_shown None
```

Expected: reject impossible chronology or use a conservative valid cutoff. Invalid showing metadata must never turn a revealed answer into positive evidence.

**CYC9-03 — medium — OPEN: Contradictory PBQ scores can pass readiness and promote mastery**

PBQ readiness checks that the stored fraction lies within `0..1`, then trusts it. Mastery independently trusts stored subitem/task results without checking their consistency with the overall score. Contradictory records therefore receive positive credit.

Evidence:

- `src/security_plus_engine/readiness.py:321` — PBQ record validation omits score consistency.
- `src/security_plus_engine/readiness.py:341` — readiness uses stored fractions.
- `src/security_plus_engine/mastery.py:188` — positive task-score check lacks aggregate consistency validation.
- `src/security_plus_engine/mastery.py:896` — mapped results become core evidence.

Reproduction:

```python
ps = pbq.load_pbqs()
chosen, comps = [], set()
for p in ps:
    c = p.get("competency") or p["pbq_id"]
    if c not in comps:
        chosen.append(p)
        comps.add(c)
    if len(chosen) == 8:
        break

rows = [
    pbq.create_pbq_attempt(
        p, pbq.grade(p, {}), "sure",
        timestamp=(T-timedelta(days=1)).isoformat(),
    )
    for p in chosen
]

for label, rs in (
    ("blank", rows),
    ("fraction_only", [dict(r, fraction=1.0) for r in rows]),
):
    r = readiness.readiness(
        [B["Q6502"]], [], rs, [], {"3.0": 100}, T,
        session_showings=[],
    )
    print(
        label, "score_sum", sum(x["score"] for x in rs),
        "mean", r["pbq"]["recent_confident_mean"],
        "competencies", r["pbq"]["recent_competencies"],
        "pbq_gate", next(g["met"] for g in r["gates"] if g["gate"] == "pbq"),
    )

p = next(p for p in ps if p["pbq_id"] == "PBQ-0002")
rec = pbq.create_pbq_attempt(
    p, pbq.grade(p, {t["task_id"]: t["solution"] for t in p["tasks"]}),
    "sure", timestamp=(T-timedelta(days=1)).isoformat(),
)
rec.update(score=0, fraction=0)
q = B["Q2526"]
m = mastery.concept_mastery(
    QUESTIONS, [answer(q, T-timedelta(days=3))], [rec], T
)[q.concept_id]
print(
    "zero_overall", "score", rec["score"], "fraction", rec["fraction"],
    "advanced", m["advanced"]["level"], "pbq", m["pbq"]["level"],
)
```

Exact output:

```text
blank score_sum 0.0 mean 0.0 competencies 8 pbq_gate False
fraction_only score_sum 0.0 mean 100.0 competencies 8 pbq_gate True
zero_overall score 0 fraction 0 advanced demonstrated pbq demonstrated
```

Expected: validate the internal consistency of PBQ scores, maxima, fractions and task results before any evidence consumer accepts the record. This does not mean using aggregate performance to replace concept-specific subitem attribution.

**CYC9-04 — medium — OPEN: Any revision row exempts an unknown fingerprint from version verification**

An unrecognized fingerprint is rejected for an unrevised item, but accepted when that item has any revision row. A ledger row identifying a different historical change does not establish the version or key represented by an arbitrary fingerprint.

Evidence:

- `src/security_plus_engine/evidence.py:105` — supersession checks listed invalidated fingerprints.
- `src/security_plus_engine/evidence.py:113` — otherwise falls back to time.
- `src/security_plus_engine/evidence.py:267` — any revision row disables the mismatched-fingerprint rejection.

Reproduction:

```python
for qid in ("Q6502", "Q1194"):
    q = B[qid]
    a = answer(q, T-timedelta(days=1))
    a["content_fingerprint"] = "sha256:0000000000000000"
    ctx = evidence.build_context([q], [a], now=T)
    print(
        qid, "revisions", len(ctx.revisions.get(qid, [])),
        "blocker", ctx.verdict(a).blocker,
        "unseen_sure",
        readiness.mcq_evidence([q], [a], T).get("unseen_sure"),
    )
```

Exact output:

```text
Q6502 revisions 0 blocker unverified_version unseen_sure None
Q1194 revisions 1 blocker None unseen_sure {'correct': 1, 'total': 1, 'accuracy': 100.0}
```

Expected: a recorded non-current fingerprint needs an explicitly supported historical-version interpretation. An unrelated revision row must not authorize grading an unknown version against the current key.

**CYC9-05 — medium — OPEN: One intended understanding dimension has only one independent opportunity**

For `5.1-C20`, both reviewed understanding items belong to `FAM-D235-0110`. The engine correctly counts them once, leaving understanding permanently unreachable with the installed inventory.

Evidence:

- `src/security_plus_engine/data/scenario_families.json:1428` — binding family contains Q1487 and Q4750.
- `src/security_plus_engine/data/evidence_levels.json:14476` and `:18532` — reviewed item levels.
- `src/security_plus_engine/mastery.py:605` — reachability counts independent units.
- `tests/test_final_audit_fixes.py:126` — installed completeness assertion fails.

Reproduction:

```python
reach = mastery.reachability(QUESTIONS)
summary = mastery.intended_summary(reach)
print("complete", summary["complete_concepts"], "of", summary["concepts"])

qs = [B["Q1487"], B["Q4750"]]
h = [answer(q, T-timedelta(days=2-i)) for i, q in enumerate(qs)]
print(
    "understanding",
    "units", len(set(evidence.unit_map(qs).values())),
    "needed", reach["5.1-C20"]["understanding"]["needed"],
    "reachable", reach["5.1-C20"]["understanding"]["reachable"],
    "level", level(qs, h),
)
```

Exact output:

```text
complete 717 of 718
understanding units 1 needed 2 reachable False level emerging
```

Expected: supply another independently reviewed understanding item outside the binding family. Preserve the grouping and thresholds. This is a content-inventory gap; the conservative eligibility calculation is correct. The current attainability report already records the limitation.

**Independence and policy checks**

The installed file contains **561 families, 1,421 members and 947 binding links**. Both validators return `[]`. Recomputed binding-edge connected components exactly match the installed families.

| Concrete pair | Observation |
|---|---|
| Q1733 / Q1734 | Same retailer/mailing-firm scenario; grouped; foundational remains `emerging`. |
| Q2474 / Q6502 | Permanent standard’s related recovery-site example; grouped; advanced remains `emerging`. |
| Q1487 / Q4750 | Local/regional regulatory reasoning; grouped; exposes CYC9-05. |
| Q0048 / Q0049 | Sampled similar control-classification items with different scenarios; a common correct answer alone was not treated as proof of dependence. |

Family construction changes eligibility units and recalculates existing evidence. It creates no attempts, review events or retention history. The ten family-construction/“Independence ≠ mastery” integration tests passed within the selected run, including empty histories, wrong/guessed answers, binding chains and exposed answers.

Static calculations, **not learner achievement**:

```text
validated_assessments 4498 label_fallbacks 0
no_families complete 718 reachable_intended 2314
installed complete 717 reachable_intended 2313
installed_mcq_only complete 716 reachable_intended 2312
advanced_intended 160 flag_mismatches 0
```

My additional policy probes produced:

```text
spacing_seconds 43199 emerging
spacing_seconds 43200 demonstrated
guesses emerging
established demonstrated one_miss at_risk immediate_correction at_risk
fresh_recovery demonstrated
aged at_risk
delayed_retrieval demonstrated foundational demonstrated implied retention demonstrated
blank_pbqs 77 positive_mapped_subitems 0 rule_cap 0.5
revisions 30 invalidating 19
```

Thus valid-history controls retain the two-independent-item requirement, spacing, foundational implication, FR-01 recovery, confidence handling and omission neutrality. A later mistake marks an established dimension `at_risk` under the documented policy.

There is **no separate declining-performance trend threshold** in active mastery. Regression uses errors and age; adaptive strategy changes after two consecutive misses at a tier. I found no basis to claim another threshold.

Readiness still returns only `insufficient_evidence`, `not_yet`, or `bank_targets_met_external_criteria_not_verified` (`readiness.py:764`). It never returns “exam ready.”

**Historical re-verification**

“REOPENED” below identifies a demonstrated residual in the broader claim; original regressions may still pass.

| Prior ID | Status | Evidence |
|---|---|---|
| CX-1 | STILL FIXED | Correct subitem attribution; aggregate-record integrity is separately CYC9-03. |
| CX-2 | STILL FIXED | Spacing, delayed retrieval and selection-hold controls pass. |
| CX-3 | REOPENED | Unknown recorded versions accepted for revised items; CYC9-04. |
| CX-4 | REOPENED | Readiness drops malformed exposure-bearing rows; CYC9-01. |
| CX-5 | REOPENED | 717/718 concepts complete; CYC9-05. |
| CX-6 | STILL FIXED | Shared level accessor; zero label fallbacks. |
| CX-7 | STILL FIXED | Valid abandoned-mock exposure controls pass. |
| FA-01 | STILL FIXED | Reviewed levels installed; zero fallbacks. |
| FA-02 | STILL FIXED | All 77 blank PBQs give zero positive mapped subitems. |
| FA-03 | REOPENED | Impossible showing times bypass positive-evidence exclusion; CYC9-02. |
| FA-04 | STILL FIXED | All-guess and contradictory-unanswered mocks rejected. |
| FA-05 | STILL FIXED | Spacing exhaustion explanations and alternatives pass. |
| CDX0-01 | STILL FIXED | FA-02 controls pass. |
| CDX0-02 | REOPENED | PBQ revealed-repeat timing residual; CYC9-02. |
| CDX0-03 | STILL FIXED | Majority-guess rejection passes. |
| CDX0-04 | STILL FIXED | Spacing-hold explanation passes. |
| CDX0-05 | STILL FIXED | PBQ first-attempt ledger controls pass. |
| CDX0-06 | STILL FIXED | Original revealed/stale acronym regressions pass. |
| CDX0-07 | REOPENED | Shared version check admits unknown fingerprints on revised items; CYC9-04. |
| CDX0-08 | STILL FIXED | Retired PBQ evidence excluded. |
| CDX1-01 | REOPENED | Alias of PBQ revealed-repeat residual; CYC9-02. |
| CDX1-02 | STILL FIXED | PBQ first-attempt exposure controls pass. |
| CDX1-03/04/05 | STILL FIXED | Original acronym, superseded-version and retirement reproductions pass. |
| CDX1-06 | STILL FIXED | Original revealed-correction retention-seed regression passes. |
| CDX1-07 | STILL FIXED | Retired/revised v2-preview regressions pass. |
| CDX1-08 | STILL FIXED | Known revision during a sitting uses showing time. |
| CDX1-09 | STILL FIXED | Duplicate rows counted once. |
| CDX2-01 | STILL FIXED | Stale retention seeds excluded. |
| CDX2-02 | STILL FIXED | Revealed corrections do not restore v2 retention. |
| CDX2-03 | STILL FIXED | Planner provisional-exposure regression passes. |
| CDX3-01 | STILL FIXED | Context required; knowledge checks excluded from support. |
| CDX3-02 | STILL FIXED | Progress consumes valid ledger/mock exposure. |
| CDX4-01 | STILL FIXED | Unknown IDs rejected. |
| CDX4-02 | REOPENED | Readiness preprocessing bypasses strict exposure parsing; CYC9-01. |
| CDX5-01 | STILL FIXED | Original shown-version preservation regressions pass. |

**Read-only test results**

| Run | Exact result |
|---|---|
| Final selected core regressions | `Ran 293 tests in 92.686s` — `FAILED (failures=1, skipped=2)` |
| Attainability suite | `Ran 7 tests in 273.041s` — `OK` |

The final core run had **zero errors**. Its single failure was:

```text
tests.test_final_audit_fixes.FA02OmissionNeverPositiveTests.test_installed_bank_stays_complete
AssertionError: 717 != 718
```

This is CYC9-05, not a recurrence of omission credit.

The selection covered mastery, evidence, readiness, PBQ scoring, learning, adaptive policy, historical regressions and independence. It excluded 26 write-dependent tests. The two skips were unavailable Streamlit and a fixture requiring a concept with no reachable core dimension. Preliminary selections encountered denied I/O from test path bindings and temporary-file helpers; no prohibited reads or writes succeeded. Full web/browser suites were not run.

| Finding | Severity | Status |
|---|---|---|
| CYC9-01 — Malformed exposure discarded by readiness | medium | OPEN |
| CYC9-02 — Future showing time admits revealed evidence | medium | OPEN |
| CYC9-03 — Contradictory PBQ scores receive credit | medium | OPEN |
| CYC9-04 — Revision row authorizes unknown fingerprint | medium | OPEN |
| CYC9-05 — Intended understanding dimension unreachable | medium | OPEN |

**Overall verdict: FAIL**