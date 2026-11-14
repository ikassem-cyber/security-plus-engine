Snapshot audited: **`snap-c10-20261110`**.

**Six OPEN medium findings.** Three affect valid, writer-shaped histories; two require malformed/imported records; one concerns a valid PBQ content change.

I read `CLAUDE.md`, the repair notes, policy v7 and independence standard. No files were modified, no Git writes occurred, and `data/user/` was not accessed. The specified `docs/completion/codex/snap-c10-20261110.MANIFEST.sha256` was absent, so I could not verify snapshot hashes.

**Cycle-9 reproductions, executed first**

I extracted and executed the original Python blocks from `cycle9-result.md`, preserving their shared setup. The wrapper caught exceptions so subsequent reproductions could continue.

| ID | Original reproduction | Broader status |
|---|---|---|
| CYC9-01 | **VERIFIED-FIXED** | STILL FIXED |
| CYC9-02 | **VERIFIED-FIXED** | STILL FIXED |
| CYC9-03 | **VERIFIED-FIXED** | REOPENED — additional score-integrity bypasses, CYC10-04 |
| CYC9-04 | **VERIFIED-FIXED** | STILL FIXED |
| CYC9-05 | **VERIFIED-FIXED** | STILL FIXED |

Exact output:

```text
CYC9-01
context exposure_unknown_time readiness None
direct_ledger MalformedExposure
MalformedExposure: An exposure row is not an exposure record; exposure cannot be established.
CYC9-02
normal ['revealed_repeat', 'revealed_repeat'] absent
future_shown ['invalid_shown_time', 'invalid_shown_time'] absent
pbq normal revealed_repeat
pbq future_shown invalid_shown_time
CYC9-03
blank score_sum 0.0 mean 0.0 competencies 8 pbq_gate False
fraction_only score_sum 0.0 mean None competencies 0 pbq_gate False
zero_overall score 0 fraction 0 advanced emerging pbq none
CYC9-04
Q6502 revisions 0 blocker unverified_version unseen_sure None
Q1194 revisions 1 blocker unverified_version unseen_sure None
CYC9-05
complete 718 of 718
understanding units 1 needed 2 reachable True level emerging
```

The exception from CYC9-01 is the expected fail-closed behavior. CYC9-05’s original two-item family still supplies only one opportunity; the installed inventory now supplies the additional opportunity.

All new reproductions below use:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cyc10-nonexistent-784567 python3 -B -
```

Shared setup:

```python
import copy
from datetime import datetime, timedelta, timezone
from security_plus_engine.main import QUESTIONS
from security_plus_engine import evidence, mastery, readiness, pbq
from security_plus_engine import readiness_tracker as rt

T = datetime(2026, 11, 12, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}

def answer(q, t, **extra):
    return dict(
        question_id=q.question_id, concept_id=q.concept_id,
        answer=q.correct_answer, correct=True, confidence="sure",
        timestamp=t.isoformat(),
        content_fingerprint=evidence.content_fingerprint(q), **extra,
    )

def showing(q, t, owner=None):
    r = dict(record_type="exposure", item_id=q.question_id,
             timestamp=t.isoformat())
    if owner:
        r.update(context="adaptive_open", owner_attempt_id=owner)
    return r
```

**CYC10-01 — medium — OPEN: Readiness and mock freshness ignore family-member reveals**

A sibling answer rejected by the evidence context still receives confident first-attempt credit in readiness. The tracker consequently reports zero positive evidence while counting that answer in its benchmark comparison inputs.

Evidence:

- `src/security_plus_engine/readiness.py:166` calls `first_attempt` without family eligibility.
- `src/security_plus_engine/evidence.py:461` checks only the item under `first_attempt`; the family rule is in the other branch at `:480`.
- `src/security_plus_engine/readiness.py:526` reconstructs mock freshness using only the exact item ID.
- `src/security_plus_engine/readiness_tracker.py:671` consumes readiness’s domain buckets.

Reproduction:

```python
a, b = B["Q3830"], B["Q0090"]
rows = [answer(b, T-timedelta(hours=1))]
led = [showing(a, T-timedelta(hours=2))]

ctx = evidence.build_context(QUESTIONS, rows, ledger=led, now=T)
r = readiness.readiness(
    QUESTIONS, rows, [], [], {b.domain: 100}, T,
    exposure_ledger=led, session_showings=[],
)
tr = rt.build_tracker(
    QUESTIONS, rows, [], [], led,
    now=T, session_showings=[], matrix={},
)
print("context", ctx.verdict(rows[0]).blocker,
      "unseen_sure", r["mcq"].get("unseen_sure"))
print("tracker_positive",
      tr["evidence_accounting"]["mcq"]["positive_evidence"],
      "benchmark_first_attempts",
      tr["benchmarks"]["internal"][b.domain]["first_attempts"])
```

Exact output:

```text
context revealed_repeat unseen_sure {'correct': 1, 'total': 1, 'accuracy': 100.0}
tracker_positive 0 benchmark_first_attempts 1
```

The same omission admits an entire mock whose 90 scenario families were revealed beforehand:

```python
ui = evidence.UnitIndex(QUESTIONS)
qs, mates, used = [], [], set()
for q in QUESTIONS:
    if q.purpose != "assessment" or q.retired:
        continue
    if (q.content_review or {}).get("status") not in evidence.VALIDATED:
        continue
    if not ui.mates(q.question_id) or ui.units[q.question_id] in used:
        continue
    qs.append(q)
    mates.append(ui.mates(q.question_id)[0])
    used.add(ui.units[q.question_id])
    if len(qs) == 90:
        break

m = dict(
    record_type="mock_exam",
    started_at=(T-timedelta(hours=2)).isoformat(),
    submitted_at=(T-timedelta(hours=1)).isoformat(),
    minutes_used=60, overall=dict(percent=100, items=90),
    unseen=dict(percent=100),
    items=[
        dict(id=q.question_id, kind="mcq", points=1, max=1,
             correct=True, answered=True, chosen=q.correct_answer,
             confidence="sure", domain=q.domain,
             content_fingerprint=evidence.content_fingerprint(q))
        for q in qs
    ],
)
led = [
    dict(record_type="exposure", item_id=i,
         timestamp=(T-timedelta(hours=3)).isoformat())
    for i in mates
]
r = readiness.mock_evidence(
    [m], T, questions=QUESTIONS, validated_ids=set(B),
    exposure_ledger=led, duration_minutes=90,
)["results"][0]
print("all_family_revealed_mock", r["qualifying"],
      "fresh", r["fresh_items"], "rejected", r["rejected"])
```

Exact output:

```text
all_family_revealed_mock True fresh 90 rejected []
```

Expected: family-contaminated answers must not supply confident readiness credit or qualify as unfamiliar mock evidence. Sharing exposure inputs is insufficient when consumers apply different eligibility rules.

**CYC10-02 — medium — OPEN: Twelve-hour expiry retrospectively invalidates completed adaptive answers**

Expiry changes every old owner-tagged ledger row into an unowned exposure, including rows whose owner already answered. The completed answer then sees its own showing as a previous reveal.

Evidence:

- `src/security_plus_engine/evidence.py:1023` expires rows solely by age.
- `src/security_plus_engine/evidence.py:285` exempts owner tags; expiry removes the tag needed for that exemption.
- `src/security_plus_engine/web_service.py:391` recognizes answered owners when closing orphans, but that information is absent from expiry handling.

Reproduction:

```python
q = B["Q6502"]
t = T-timedelta(hours=2)
row = answer(q, t, attempt_id="A")
led = [showing(q, t-timedelta(minutes=1), "A")]

for label, now in (
    ("before_expiry", t+timedelta(hours=1)),
    ("after_expiry", t+timedelta(hours=13)),
):
    ctx = evidence.build_context(
        QUESTIONS, [row], ledger=led, now=now
    )
    print(label, ctx.verdict(row).blocker,
          ctx.verdict(row, use="first_attempt").blocker)

qs = [B["Q6502"], B["Q6960"]]
rows = [
    answer(q, T-timedelta(hours=15-13*i), attempt_id=str(i))
    for i, q in enumerate(qs)
]
led = [
    showing(q, T-timedelta(hours=15-13*i, minutes=1), str(i))
    for i, q in enumerate(qs)
]
for label, ledger in (("without_ledger", []), ("adaptive_ledger", led)):
    ctx = evidence.build_context(
        QUESTIONS, rows, ledger=ledger, now=T
    )
    m = mastery.concept_mastery(
        QUESTIONS, rows, now=T, pbqs=[], subitems={},
        exposures=ctx.exposures,
    )
    print(label, [ctx.verdict(r).blocker for r in rows],
          m[qs[0].concept_id]["advanced"]["level"])
```

Exact output:

```text
before_expiry None None
after_expiry revealed_repeat prior_exposure
without_ledger [None, None] demonstrated
adaptive_ledger ['revealed_repeat', None] emerging
```

Expected: expiry may mark an unanswered showing as spent for selection, while preserving a completed answer’s ownership exemption. Valid evidence must not disappear merely because the report is read twelve hours later.

**CYC10-03 — medium — OPEN: An honest correct answer’s persisted showing blocks its sibling**

The family exemption recognizes a confident answer only at its answer timestamp. Its earlier owner-tagged showing remains a reveal when evaluating a sibling.

This occurs before expiry and is separate from CYC10-02.

Evidence:

- `src/security_plus_engine/evidence.py:1001` indexes confident claims by `(item_id, answer_time)`.
- `src/security_plus_engine/evidence.py:521` looks up that exact exposure timestamp.
- `src/security_plus_engine/web_service.py:379` records the earlier adaptive showing with its owner ID.

Reproduction:

```python
a, b = B["Q3830"], B["Q0090"]
t = T-timedelta(hours=2)
rows = [
    answer(a, t, attempt_id="A"),
    answer(b, t+timedelta(minutes=5), attempt_id="B"),
]
for label, led in (
    ("no_ledger", []),
    ("own_showing", [showing(a, t-timedelta(minutes=1), "A")]),
):
    ctx = evidence.build_context(QUESTIONS, rows, ledger=led, now=T)
    print(label, "first", ctx.verdict(rows[0]).blocker,
          "sibling", ctx.verdict(rows[1]).blocker)
```

Exact output:

```text
no_ledger first None sibling None
own_showing first None sibling revealed_repeat
```

Expected: the documented exemption for an honest sure-correct answer must include that answer’s identifiable own showing. Adding its ordinary persistence record must not change an honest sibling answer into contaminated evidence.

**CYC10-04 — medium — OPEN: PBQ integrity checks still admit impossible scores and task results**

The new validator accepts infinite scores/maxima. It also accepts all-correct subitems with tiny task scores when `__task__` is changed to false. Both records promote advanced and PBQ mastery.

These are malformed/imported-history reproductions; I did not demonstrate ordinary graders writing them.

Evidence:

- `src/security_plus_engine/evidence.py:192` accepts non-finite floats as numbers.
- `src/security_plus_engine/evidence.py:207` permits infinite score/max pairs; subsequent arithmetic comparisons involving NaN do not reject them.
- `src/security_plus_engine/evidence.py:228` checks full-task consistency only when `__task__ is True`.
- `src/security_plus_engine/mastery.py:227` subsequently trusts individual subitem flags once the task has any positive score.

Reproduction:

```python
p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0002")
good = pbq.create_pbq_attempt(
    p, pbq.grade(p, {
        task["task_id"]: task["solution"] for task in p["tasks"]
    }),
    "sure", timestamp=(T-timedelta(days=1)).isoformat(),
)
good["content_fingerprint"] = evidence.pbq_fingerprint(p)

low = {
    **good, "score": .003,
    "fraction": round(.003/good["max"], 4),
    "task_scores": {
        k: [.001, v[1], "incorrect"]
        for k, v in good["task_scores"].items()
    },
    "item_results": {
        k: {**v, "__task__": False}
        for k, v in good["item_results"].items()
    },
}
inf = {
    **good, "score": float("inf"), "max": float("inf"),
    "fraction": 1.0,
    "task_scores": {
        k: [float("inf"), float("inf"), "correct"]
        for k in good["task_scores"]
    },
}
q = B["Q2526"]
a = answer(q, T-timedelta(days=3))
for label, r in (("full", good), ("low_score", low), ("nonfinite", inf)):
    m = mastery.concept_mastery(
        QUESTIONS, [a], [r], T
    )[q.concept_id]
    print(
        label, "problem", evidence.pbq_score_problem(r),
        "verdict", evidence.attempt_verdict(p, r, kind="pbq", now=T).blocker,
        "advanced", m["advanced"]["level"], "pbq", m["pbq"]["level"],
        "readiness", readiness.pbq_evidence([r], T)["by_pbq"],
    )
```

Exact output:

```text
full problem None verdict None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 100.0}
low_score problem None verdict None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 0.0}
nonfinite problem None verdict None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 100.0}
```

Expected: reject non-finite scores and impossible task/subitem combinations before evidence consumption. Legitimate concept-specific partial credit should remain available.

**CYC10-05 — medium — OPEN: Invalid sure-correct claims suppress family exposure**

The family exemption checks whether a stored answer matches the current key, without checking whether the record can establish correctness for its recorded version or concept. Thus an `unverified_version` or `concept_mismatch` record still exempts its exposure and allows its sibling to promote mastery.

Evidence:

- `src/security_plus_engine/evidence.py:999` records confident claims without version/concept validation.
- `src/security_plus_engine/evidence.py:523` exempts them using only current-key equality.

Reproduction:

```python
for label in ("clean", "provisional", "unknown_version", "wrong_concept"):
    rows = []
    for i, (a, b) in enumerate(zip(
        [B["Q3830"], B["Q5027"]],
        [B["Q0090"], B["Q0091"]],
    )):
        t = T-timedelta(days=3)+timedelta(hours=13*i)
        r = answer(a, t)
        if label == "provisional":
            r["provisional"] = True
        if label == "unknown_version":
            r["content_fingerprint"] = "sha256:0000000000000000"
        if label == "wrong_concept":
            r["concept_id"] = "AUDIT-WRONG"
        rows += [r, answer(b, t+timedelta(minutes=5))]

    ctx = evidence.build_context(QUESTIONS, rows, now=T)
    m = mastery.concept_mastery(
        QUESTIONS, rows, now=T, pbqs=[], subitems={}
    )
    level = m.get(b.concept_id, {}).get(
        evidence.cognitive_level(b)[0], {}
    ).get("level", "absent")
    print(label, [ctx.verdict(r).blocker for r in rows], level)
```

Exact output:

```text
clean [None, None, None, None] demonstrated
provisional ['provisional', 'revealed_repeat', 'provisional', 'revealed_repeat'] absent
unknown_version ['unverified_version', None, 'unverified_version', None] demonstrated
wrong_concept ['concept_mismatch', None, 'concept_mismatch', None] demonstrated
```

Expected: invalid records remain exposure. They must not qualify for an exemption intended for established honest correctness. The provisional control already behaves conservatively.

**CYC10-06 — medium — OPEN: PBQ fingerprints miss changes to the rule-input grammar**

Reordering a valid rule table’s `columns` changes the learner-visible field order and interpretation of entered text. Both fingerprints remain identical because their JSON serialization sorts dictionary keys.

The same valid input text changes from eight points to zero, while session revision detection reports no change.

Evidence:

- `src/security_plus_engine/evidence.py:175` and `:181` use `sort_keys=True`.
- `src/security_plus_engine/pbq.py:351` derives `match_fields` from dictionary insertion order.
- `src/security_plus_engine/web_service.py:457` parses text using that order.
- `src/security_plus_engine/exam_cli.py:72` uses the same ordered grammar.
- `src/security_plus_engine/test_sessions.py:930` consequently accepts the changed PBQ as unchanged.

Reproduction:

```python
from security_plus_engine import web_service as ws
from security_plus_engine import test_sessions as ts

p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0001")
changed = copy.deepcopy(p)
task = next(t for t in p["tasks"] if t["kind"] == "rule_table")
edited = next(t for t in changed["tasks"] if t["kind"] == "rule_table")

keys = list(task["columns"])
i, j = keys.index("source"), keys.index("destination")
keys[i], keys[j] = keys[j], keys[i]
edited["columns"] = {k: edited["columns"][k] for k in keys}

print("validation", pbq.validate_pbq(p), pbq.validate_pbq(changed))
print(
    "fingerprints_equal",
    evidence.pbq_fingerprint(p) == evidence.pbq_fingerprint(changed),
    "legacy_equal",
    evidence._legacy_pbq_fingerprint(p)
    == evidence._legacy_pbq_fingerprint(changed),
)

text = "\n".join(
    " ".join(str(r[k]) for k in
             ["action", "source", "destination", "service"])
    for r in task["reference_solution"]
)
for label, item in (("original", p), ("reordered", changed)):
    view = pbq.public_view(item)
    public_task = next(t for t in view["tasks"] if t["kind"] == "rule_table")
    rules, bad = ws.parse_rule_lines(public_task, text)
    score = pbq.grade(
        item, {task["task_id"]: rules}
    )["tasks"][task["task_id"]]["score"]
    print(label, "fields", public_task["match_fields"],
          "problems", bad, "first_rule", rules[0], "score", score)

planned = dict(kind="pbq", id=p["pbq_id"],
               content_fingerprint=evidence.pbq_fingerprint(p))
print("session_detects_revision",
      ts._revised(planned, pbqs={p["pbq_id"]: changed}))

r = pbq.create_pbq_attempt(
    p, pbq.grade(p, {task["task_id"]: task["reference_solution"]}),
    "sure", timestamp=(T-timedelta(days=1)).isoformat(),
)
r["content_fingerprint"] = evidence.pbq_fingerprint(p)
print("evidence_blocker",
      evidence.attempt_verdict(changed, r, kind="pbq", now=T).blocker)
```

Exact output:

```text
validation [] []
fingerprints_equal True legacy_equal True
original fields ['source', 'destination', 'service'] problems [] first_rule {'action': 'allow', 'source': 'internet', 'destination': 'web_server', 'service': 'https'} score 8
reordered fields ['destination', 'source', 'service'] problems [] first_rule {'action': 'allow', 'destination': 'internet', 'source': 'web_server', 'service': 'https'} score 0
session_detects_revision False
evidence_blocker None
```

Expected: either make the input grammar canonical across renderers/parsers, or include its meaningful order in the fingerprint. A change that reverses source and destination must not pass unchanged-version checks.

**Other verification results**

The field-change probes passed, but did not cover the order-sensitive case above:

```text
pbq_content_changes_blocked 1078 unchanged_legacy_accepted 77
mock valid hidden False pbq_max 3 overall_max 12 has_result True
mock changed hidden True pbq_max 0 overall_max 9 has_result False
mock retired hidden True pbq_max 0 overall_max 9 has_result False
mock unreviewed hidden True pbq_max 0 overall_max 9 has_result False
```

Thus ordinary content changes, retirement and review withdrawal correctly hide mock PBQs and recompute the maximum. CYC10-06 identifies a content change those comparisons cannot recognize.

Planner and tracker directory wiring passed an in-memory reader/spy probe:

```text
planner_and_tracker_same_showings True
planner_verdict insufficient_evidence tracker_verdict insufficient_evidence tracker_positive 0
top_verdict bank_targets_met_external_criteria_not_verified
other_owner 11 revealed_repeat prior_exposure
other_owner 13 revealed_repeat prior_exposure
```

I did not reproduce twelve-hour expiry laundering another owner’s showing into fresh evidence. Its demonstrated defect is retrospective exclusion of completed answers.

Installed independence and inventory checks produced:

```text
family_validation [] []
families 561 members 1421 links 947
binding_components_match True
complete 718 of 718
validated_assessments 4499 label_fallbacks 0
blank_pbqs 77 positive_mapped_subitems 0 rule_cap 0.5
```

The original CYC8-01..06 and CYC7-01..06 blocks were rerun. Their original reproductions remain blocked or conservatively grouped. Q1733/Q1734 and Q2474/Q6502 remain single opportunities. Sampled ungrouped pairs included Q1652/Q7030 and Q3768/Q7041; I did not establish another definite dependence defect.

The selected policy tests retained the two-unit requirement, twelve-hour spacing, foundational implication, intended advanced levels, confidence exclusions, omission neutrality, delayed retrieval and FR-01 recovery. A later mistake marks an established dimension `at_risk` under the documented policy. There is no separate declining-performance trend threshold; repeated-failure strategy changes are distinct from mastery regression.

Neither readiness, planner nor tracker returned an exam-readiness claim. CYC10-01 nevertheless inflates their underlying readiness inputs.

**Historical re-verification**

“REOPENED” identifies a demonstrated residual in the broader behavior; an original reproduction may still pass.

| Prior ID | Status | Evidence |
|---|---|---|
| CYC8-01 | REOPENED | Original tag/taint probes pass; sibling exposures still omitted from readiness, CYC10-01. |
| CYC8-02 | STILL FIXED | Intervening PBQ reveals block evidence and first-attempt use. |
| CYC8-03 | STILL FIXED | Wrong choices and impossible mock answer times rejected. |
| CYC8-04 | STILL FIXED | Named installed scenario pairs count once. |
| CYC8-05 | STILL FIXED | Families do not split identical-content units. |
| CYC8-06 | STILL FIXED | Original proposed artifact loads. |
| CX-1 | STILL FIXED | Concept-specific subitem attribution; record integrity remains separately CYC10-04. |
| CX-2 | REOPENED | Completed adaptive evidence loses valid spacing support, CYC10-02. |
| CX-3 | REOPENED | Material PBQ input-version change remains undetected, CYC10-06. |
| CX-4 | REOPENED | Family exposure handling remains inconsistent, CYC10-01/05. |
| CX-5 | STILL FIXED | 718/718 statically reachable intended concept sets. |
| CX-6 | STILL FIXED | Shared reviewed levels; zero label fallbacks. |
| CX-7 | STILL FIXED | Original abandoned-mock, same-item exposure controls pass. |
| FA-01 | STILL FIXED | Installed reviewed levels cover all validated assessments. |
| FA-02 | STILL FIXED | Blank/omission and zero-score-task exclusions pass. |
| FA-03 | REOPENED | Family revealed-repeat admission and over-blocking, CYC10-01/03/05. |
| FA-04 | STILL FIXED | Majority-guess and contradictory-unanswered mocks rejected. |
| FA-05 | STILL FIXED | Spacing exhaustion explanations and alternatives pass. |
| CDX0-01 | STILL FIXED | Original FA-02 controls pass. |
| CDX0-02 | STILL FIXED | Original PBQ revealed-repeat controls pass. |
| CDX0-03 | STILL FIXED | Majority-guess rejection passes. |
| CDX0-04 | STILL FIXED | Spacing-hold explanation passes. |
| CDX0-05 | STILL FIXED | PBQ first-attempt ledger controls pass. |
| CDX0-06 | STILL FIXED | Original revealed/stale acronym controls pass. |
| CDX0-07 | STILL FIXED | Original superseded mock-version controls pass. |
| CDX0-08 | STILL FIXED | Retired PBQ evidence excluded. |
| CDX1-01..05 | STILL FIXED | Original PBQ, acronym, version and retirement reproductions pass. |
| CDX1-06 | STILL FIXED | Original revealed-correction retention seed rejected. |
| CDX1-07 | STILL FIXED | Inactive v2 preview excludes retired/revised evidence. |
| CDX1-08 | STILL FIXED | Known during-sitting revision judged at showing time. |
| CDX1-09 | STILL FIXED | Duplicate rows counted once. |
| CDX2-01 | STILL FIXED | Stale retention seeds excluded. |
| CDX2-02 | STILL FIXED | Revealed corrections do not restore v2 retention. |
| CDX2-03 | STILL FIXED | Original planner provisional-exposure regression passes. |
| CDX3-01 | STILL FIXED | Context required; knowledge checks excluded from assessment support. |
| CDX3-02 | STILL FIXED | Progress receives original ledger/mock exposures. |
| CDX4-01 | STILL FIXED | Unknown IDs rejected. |
| CDX4-02 | STILL FIXED | Original malformed-file paths fail closed. |
| CDX5-01 | STILL FIXED | Form fingerprints preserved; original scoring-time stamping defect remains fixed. |

**Read-only test results**

Tests ran from `/tmp`, with bytecode disabled and an audit hook rejecting filesystem mutations and `data/user/` access.

| Run | Exact result |
|---|---|
| Selected evidence, mastery, PBQ, readiness, adaptive, independence, round-9 and benchmark tests | `Ran 363 tests in 622.092s` — `FAILED (errors=7, skipped=1)` |
| Missing-file test rerun with `tempfile.tempdir='/tmp'` | `Ran 1 test in 0.011s` — `OK` |
| Attainability suite | `Ran 7 tests in 284.999s` — `OK` |

The 363-test run had **355 passes, no assertion failures, seven sandbox fixture errors and one optional Streamlit skip**. Six erroring fixtures require file writes. The seventh invoked temporary-directory discovery, which probes write access; supplying `/tmp` directly resolved it without a write.

Twenty-six write-dependent cases were excluded before that run. The full persistence, web and browser suites were not run. The passing synthetic attainability suite does not exercise the persisted adaptive ledger behavior demonstrated in CYC10-02.

| Finding | Severity | Status |
|---|---|---|
| CYC10-01 — Family reveals ignored by readiness/mock freshness | medium | OPEN |
| CYC10-02 — Expiry invalidates completed adaptive evidence | medium | OPEN |
| CYC10-03 — Honest own showing blocks sibling evidence | medium | OPEN |
| CYC10-04 — Impossible PBQ scores/results accepted | medium | OPEN |
| CYC10-05 — Invalid correctness claims exempt family exposure | medium | OPEN |
| CYC10-06 — PBQ input-grammar change keeps both fingerprints | medium | OPEN |

**Overall verdict: FAIL**