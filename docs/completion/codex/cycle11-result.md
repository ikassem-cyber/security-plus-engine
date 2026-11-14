Snapshot audited: **`snap-c11-20261110`**.

**Six medium findings remain OPEN.** All six original cycle-10 reproductions are VERIFIED-FIXED, but broader probes expose residual defects.

I read `CLAUDE.md`, the repair notes, policy v7, the independence standard and the requested audit scope. No files were modified, no Git writes occurred, and `data/user/` was not accessed. The named `docs/completion/codex/snap-c11-20261110.MANIFEST.sha256` is absent from this copy; snapshot hashes could not be verified.

**Cycle-10 reproductions — executed first**

I extracted and executed the original shared setup and Python reproductions from `cycle10-result.md`, unchanged, catching exceptions between blocks.

| ID | Original reproduction |
|---|---|
| CYC10-01 | **VERIFIED-FIXED** |
| CYC10-02 | **VERIFIED-FIXED** |
| CYC10-03 | **VERIFIED-FIXED** |
| CYC10-04 | **VERIFIED-FIXED** |
| CYC10-05 | **VERIFIED-FIXED** |
| CYC10-06 | **VERIFIED-FIXED** |

Exact output:

```text
CYC10-01
context revealed_repeat unseen_sure None
tracker_positive 0 benchmark_first_attempts 0
all_family_revealed_mock False fresh 0 rejected ['not_fresh']
CYC10-02
before_expiry None None
after_expiry None None
without_ledger [None, None] demonstrated
adaptive_ledger [None, None] demonstrated
CYC10-03
no_ledger first None sibling None
own_showing first None sibling None
CYC10-04
full problem None verdict None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 100.0}
low_score problem task T1 subitem results contradict its score verdict inconsistent_record advanced emerging pbq none readiness {}
nonfinite problem score/max invalid verdict inconsistent_record advanced emerging pbq none readiness {}
CYC10-05
clean [None, None, None, None] demonstrated
provisional ['provisional', 'revealed_repeat', 'provisional', 'revealed_repeat'] absent
unknown_version ['unverified_version', 'revealed_repeat', 'unverified_version', 'revealed_repeat'] absent
wrong_concept ['concept_mismatch', 'revealed_repeat', 'concept_mismatch', 'revealed_repeat'] absent
CYC10-06
validation [] []
fingerprints_equal False legacy_equal True
original fields ['source', 'destination', 'service'] problems [] first_rule {'action': 'allow', 'source': 'internet', 'destination': 'web_server', 'service': 'https'} score 8
reordered fields ['destination', 'source', 'service'] problems [] first_rule {'action': 'allow', 'destination': 'internet', 'source': 'web_server', 'service': 'https'} score 0
session_detects_revision True
evidence_blocker unverified_version
```

The new reproductions below use this command and shared setup:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-cyc11-nonexistent-918234 python3 -B -
```

```python
import copy
from datetime import datetime, timedelta, timezone
from security_plus_engine.main import QUESTIONS
from security_plus_engine import (
    evidence, mastery, readiness, pbq, learning, planner, curriculum
)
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

**CYC11-01 — medium — OPEN: Adaptive own showings disable delayed retrieval’s spacing credit**

The shared verdict correctly exempts the answer’s own showing. Mastery subsequently flattens all unit exposures into timestamps and checks delayed spacing against that map. The current answer’s own showing, thirty seconds earlier, therefore prevents its delayed-retrieval mark.

This affects honest learners whose first two sure-correct answers were too close together. Their valid delayed answer remains eligible and establishes retention, but cannot repair the original spacing.

Evidence:

- `src/security_plus_engine/mastery.py:324–342`: delayed spacing uses `_previous_exposure` without ownership exclusions.
- `src/security_plus_engine/mastery.py:739–742`: unit exposure timestamps include owner-tagged showings.
- `src/security_plus_engine/mastery.py:831`: that map determines the dimension level.
- `src/security_plus_engine/web_service.py:379–388`: ordinary adaptive showings carry these owner tags.

Reproduction:

```python
qs = [B["Q6502"], B["Q6960"]]
t = T - timedelta(days=10)
h = [
    answer(qs[0], t, attempt_id="A"),
    answer(qs[1], t + timedelta(minutes=5), attempt_id="B"),
    answer(qs[0], t + timedelta(days=8), attempt_id="C"),
]

for label in ["none", "reveal_only", "adaptive_showing_and_reveal"]:
    led = []
    for r in h:
        q = B[r["question_id"]]
        at = datetime.fromisoformat(r["timestamp"])
        if label != "none":
            led.append(dict(
                showing(q, at + timedelta(seconds=1)),
                context="reveal_adaptive_session", sitting=r["attempt_id"],
            ))
        if label == "adaptive_showing_and_reveal":
            led.append(showing(
                q, at - timedelta(seconds=30), r["attempt_id"]
            ))
    ctx = evidence.build_context(qs, h, ledger=led, now=T)
    m = mastery.concept_mastery(
        qs, h, now=T, exposures=ctx.exposures, pbqs=[]
    )[qs[0].concept_id]
    print(label, [ctx.verdict(r).blocker for r in h],
          m["advanced"]["level"], "retention", m["retention"]["level"])
```

Exact output:

```text
none [None, None, None] demonstrated retention demonstrated
reveal_only [None, None, None] demonstrated retention demonstrated
adaptive_showing_and_reveal [None, None, None] emerging retention demonstrated
```

Expected: the identifiable own showing must receive the same exemption when deciding spacing as when deciding eligibility. The eight-day retrieval should restore the pair.

The zero adaptive-memorizer result also contains a separate timing artefact. I instrumented the real fourteen-day objective-1.1 simulation, retaining every returned answer. With page exposures, none of its 196 sure answers exercised eligible delayed retrieval. Without page exposures, forty did:

```text
page steps 248 sure 196 end_promotions 0 repeat_counts [(('gap_lt7d', 'revealed_repeat'), 196)] samples []
no_page steps 248 sure 196 end_promotions 2 repeat_counts [(('gap_ge7d', 'None'), 40), (('gap_lt7d', 'revealed_repeat'), 156)] samples [('Q0034', '7 days, 0:00:00', None), ('Q0035', '7 days, 0:00:00', None), ('Q3162', '7 days, 0:00:00', None)]
```

The instrumentation was:

```python
import sys
from pathlib import Path
from collections import Counter
from security_plus_engine.learning import utc_time
sys.path.insert(0, str(Path.cwd() / "tools"))
import mastery_validity_sim as s

bank = s.Bank()
original_answer = s.session.after_answer
original_ledger = s.ledger_exposures

with s.memoized_static_loaders():
    for shape in ["page", "no_page"]:
        captured = []
        def spy(*args, **kwargs):
            rec, nxt = original_answer(*args, **kwargs)
            captured.append(rec)
            return rec, nxt

        s.session.after_answer = spy
        s.ledger_exposures = (
            original_ledger if shape == "page" else lambda led, now: {}
        )
        result = s.adaptive_run(bank, "1.1", "memorizer", days=14)
        h, page = s.page_rows(captured, "adaptive_session")
        now = max(utc_time(a["timestamp"]) for a in h) + timedelta(minutes=1)
        led = page if shape == "page" else []
        ex = evidence.collect_exposures(h, ledger=led, now=now)
        ctx = evidence.build_context(bank.questions, h, ledger=led, now=now)
        counts, samples = Counter(), []
        for a in h:
            if a["confidence"] != "sure":
                continue
            at = utc_time(a["timestamp"])
            prev = evidence.previous_exposure(
                ex, a["question_id"], at, evidence.own_tags(a)
            )
            v = ctx.verdict(a)
            delayed = prev is not None and at - prev >= s.GAP
            counts[("gap_ge7d" if delayed else "gap_lt7d", str(v.blocker))] += 1
            if delayed and len(samples) < 3:
                samples.append((a["question_id"], str(at - prev), v.blocker))
        print(shape, "steps", result["steps"],
              "sure", sum(a["confidence"] == "sure" for a in h),
              "end_promotions",
              len(result["checkpoints"]["end"]["demonstrated"]),
              "repeat_counts", sorted(counts.items()), "samples", samples)

s.session.after_answer = original_answer
s.ledger_exposures = original_ledger
```

`tools/mastery_validity_sim.py:499–501` adds feedback at answer time plus one second. A repeat exactly seven days after the answer is consequently one second short of seven days after the reveal. This independent boundary probe confirms that the policy allowance still permits memorizer promotion just beyond that boundary:

```python
for extra_seconds in [0, 2]:
    h, led = [], []
    for i, q in enumerate(qs):
        at = t + timedelta(hours=13*i)
        h.extend([
            dict(answer(q, at), correct=False,
                 answer=q.correct_answer % 4 + 1, confidence="guess"),
            answer(q, at + timedelta(days=7, seconds=extra_seconds)),
        ])
        led.append(dict(
            showing(q, at + timedelta(seconds=1)),
            context="reveal_adaptive_session",
        ))
    ctx = evidence.build_context(qs, h, ledger=led, now=T)
    m = mastery.concept_mastery(
        qs, h, now=T, exposures=ctx.exposures, pbqs=[]
    )[qs[0].concept_id]
    print("seven_days_plus_seconds", extra_seconds,
          [ctx.verdict(r).blocker for r in h[1::2]],
          m["advanced"]["level"])
```

```text
seven_days_plus_seconds 0 ['revealed_repeat', 'revealed_repeat'] none
seven_days_plus_seconds 2 [None, None] demonstrated
```

Thus the committed zero is **not evidence that delayed memorization was eliminated**. The sampled adaptive history stops exercising that allowance; separately, ordinary own showings break its later spacing-repair path.

**CYC11-02 — medium — OPEN: Forged or reused attempt IDs suppress unrelated exposure**

Ownership is accepted solely from matching strings. The engine does not establish that the owner belongs to this item, session and unique answer. A sibling showing can therefore be hidden by giving it the target answer’s ID. Reusing an ID also hides a previous wrong answer to the same item.

These are malformed/imported-history probes; ordinary UUID-producing writers were not demonstrated creating these collisions.

Evidence:

- `src/security_plus_engine/evidence.py:348–363`: constructs global ownership exclusions.
- `src/security_plus_engine/evidence.py:334–345`: excludes matching tags without validating ownership.
- `src/security_plus_engine/evidence.py:631–633`: applies those exclusions to other family members.
- `src/security_plus_engine/evidence.py:663–677`: deduplication uses item/time, not conflicting attempt IDs.

Reproduction:

```python
for label, forge in [("other_owner", False), ("forged_owner", True)]:
    rows, led = [], []
    for i, (aid, bid) in enumerate([
        ("Q3830", "Q0090"), ("Q5027", "Q0091")
    ]):
        a, b = B[aid], B[bid]
        at = T - timedelta(days=3) + timedelta(hours=13*i)
        rows.append(answer(
            b, at, attempt_id=f"B{i}", session_id="ANSWER_SESSION"
        ))
        led.append(dict(
            showing(a, at - timedelta(minutes=1),
                    f"B{i}" if forge else f"OTHER{i}"),
            sitting="OTHER_SESSION",
        ))
    ctx = evidence.build_context(QUESTIONS, rows, ledger=led, now=T)
    m = mastery.concept_mastery(
        QUESTIONS, rows, now=T, exposures=ctx.exposures, pbqs=[]
    )
    r = readiness.readiness(
        QUESTIONS, rows, [], [], {"1.0": 100}, T,
        exposure_ledger=led, session_showings=[],
    )
    tr = rt.build_tracker(
        QUESTIONS, rows, [], [], led,
        now=T, session_showings=[], matrix={},
    )
    print(label, "blockers", [ctx.verdict(a).blocker for a in rows],
          "understanding",
          m.get("1.2-C19", {}).get("understanding", {}).get("level", "absent"),
          "unseen_sure", r["mcq"].get("unseen_sure"),
          "tracker_positive",
          tr["evidence_accounting"]["mcq"]["positive_evidence"])

q = B["Q6502"]
at = T - timedelta(days=1)
for same in [False, True]:
    r = answer(q, at, attempt_id="A")
    miss = dict(
        r, correct=False, answer=q.correct_answer % 4 + 1,
        timestamp=(at - timedelta(minutes=1)).isoformat(),
        attempt_id="A" if same else "OTHER",
    )
    ctx = evidence.build_context(QUESTIONS, [miss, r], now=T)
    print("duplicated_attempt_id", same,
          "evidence", ctx.verdict(r).blocker,
          "first", ctx.verdict(r, use="first_attempt").blocker)
```

Exact output:

```text
other_owner blockers ['revealed_repeat', 'revealed_repeat'] understanding absent unseen_sure None tracker_positive 0
forged_owner blockers [None, None] understanding demonstrated unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} tracker_positive 2
duplicated_attempt_id False evidence revealed_repeat first prior_exposure
duplicated_attempt_id True evidence None first None
```

Expected: contradictory ownership must fail closed. An ID attached to a different item/session, or conflicting answer records, cannot establish the own-showing exemption.

**CYC11-03 — medium — OPEN: Reveal exemptions lack answer, session and version provenance**

A `reveal_*` row is exempted whenever the latest preceding non-reveal timestamp for that item matches any valid sure-correct answer. The reveal need not identify that answer or session. Its recorded fingerprint is ignored.

Consequently, unrelated later reveals inherit an old answer’s exemption and contaminate mastery, readiness, tracker accounting and mock freshness.

Evidence:

- `src/security_plus_engine/evidence.py:594–610`: `_covered` uses timestamps rather than reveal ownership/version.
- `src/security_plus_engine/evidence.py:1142–1143`: reveal classification retains only `(item_id, time)`.
- `src/security_plus_engine/test_sessions.py:163–175`: real reveal rows contain sitting/reference information that the exemption does not validate.

Reproduction:

```python
pairs = [("Q3830", "Q0090"), ("Q5027", "Q0091")]

for label in ["plain", "unrelated_session", "different_version"]:
    rows, led = [], []
    for i, (aid, bid) in enumerate(pairs):
        a, b = B[aid], B[bid]
        at = T - timedelta(days=3) + timedelta(hours=13*i)
        rows += [
            answer(a, T - timedelta(days=9) + timedelta(minutes=i),
                   attempt_id=f"old{i}", session_id="OLD"),
            answer(b, at, attempt_id=f"new{i}", session_id="NEW"),
        ]
        r = dict(
            record_type="exposure", item_id=a.question_id,
            timestamp=(at - timedelta(minutes=1)).isoformat(),
            context="plain" if label == "plain" else "reveal_study",
            sitting="UNRELATED",
            exposure_id=f"reveal_study:UNRELATED:another-ref:{a.question_id}",
        )
        if label == "different_version":
            r["content_fingerprint"] = "sha256:0000000000000000"
        led.append(r)

    ctx = evidence.build_context(QUESTIONS, rows, ledger=led, now=T)
    m = mastery.concept_mastery(
        QUESTIONS, rows, now=T, exposures=ctx.exposures, pbqs=[]
    )["1.2-C19"]
    r = readiness.readiness(
        QUESTIONS, rows, [], [], {"1.0": 100}, T,
        exposure_ledger=led, session_showings=[],
    )
    tr = rt.build_tracker(
        QUESTIONS, rows, [], [], led,
        now=T, session_showings=[], matrix={},
    )
    print(label, "targets",
          [ctx.verdict(a).blocker for a in rows[1::2]],
          "understanding", m["understanding"]["level"],
          "unseen_sure", r["mcq"].get("unseen_sure"),
          "tracker_positive",
          tr["evidence_accounting"]["mcq"]["positive_evidence"])
```

Exact output:

```text
plain targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} tracker_positive 2
unrelated_session targets [None, None] understanding demonstrated unseen_sure {'correct': 4, 'total': 4, 'accuracy': 100.0} tracker_positive 4
different_version targets [None, None] understanding demonstrated unseen_sure {'correct': 4, 'total': 4, 'accuracy': 100.0} tracker_positive 4
```

The ninety-item mock extension:

```python
ui = evidence.UnitIndex(QUESTIONS)
qs, mates, used = [], [], set()
for q in QUESTIONS:
    if (q.purpose != "assessment" or q.retired
        or q.content_review.get("status") not in evidence.VALIDATED
        or ui.units[q.question_id] in used):
        continue
    candidates = [
        B[i] for i in ui.mates(q.question_id)
        if B[i].purpose == "assessment" and not B[i].retired
        and B[i].content_review.get("status") in evidence.VALIDATED
    ]
    if not candidates:
        continue
    qs.append(q)
    mates.append(candidates[0])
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
h = [
    answer(q, T-timedelta(days=9),
           attempt_id=f"OLD{i}", session_id="OLD")
    for i, q in enumerate(mates)
]
for context in ["plain", "reveal_study"]:
    led = [
        dict(record_type="exposure", item_id=q.question_id,
             timestamp=(T-timedelta(hours=3)).isoformat(),
             context=context, sitting="UNRELATED",
             exposure_id=f"reveal_study:UNRELATED:OTHER:{q.question_id}")
        for q in mates
    ]
    r = readiness.mock_evidence(
        [m], T, questions=QUESTIONS, validated_ids=set(B),
        study_history=h, exposure_ledger=led, duration_minutes=90,
    )["results"][0]
    print(context, "qualifying", r["qualifying"],
          "fresh", r["fresh_items"], "rejected", r["rejected"])
```

```text
plain qualifying False fresh 0 rejected ['not_fresh']
reveal_study qualifying True fresh 90 rejected []
```

Expected: exempt only feedback established to belong to the valid answer and its version, including identifiable rerenders. A context prefix and an earlier matching timestamp do not establish that relationship. The different-version case is a malformed/imported-record probe; no ordinary page flow was demonstrated writing that fingerprint field.

**CYC11-04 — medium — OPEN: Partial PBQ score/result contradictions still pass integrity validation**

The validator checks full-score equivalence, task IDs, maxima and totals. It does not check whether a partial score agrees with the subitem results and grading rule.

Starting with a genuine partial grader record, changing only its partial scores passes validation. One variant retains mastery with effectively zero recorded points; another inflates PBQ readiness from 70.7% to 99.7%.

Evidence:

- `src/security_plus_engine/evidence.py:266–289`: checks full versus partial, but not partial-score consistency.
- `src/security_plus_engine/pbq.py:367–402`, `:633–642`: defines calculable match/multi-select scores.
- `src/security_plus_engine/mastery.py:188–193`, `:227–238`: any positive task score permits mapped positive subitem evidence.

Reproduction:

```python
p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0002")
responses = {
    task["task_id"]: copy.deepcopy(task["solution"])
    for task in p["tasks"]
}
responses["T1"].append("L00")
responses["T2"]["A1"] = "benign"
responses["T3"][-2:] = responses["T3"][-2:][::-1]

good = pbq.create_pbq_attempt(
    p, pbq.grade(p, responses), "sure",
    timestamp=(T-timedelta(days=1)).isoformat(),
)
good["content_fingerprint"] = evidence.pbq_fingerprint(p)

for label in ["graded", "tiny", "near_full"]:
    r = copy.deepcopy(good)
    if label != "graded":
        for row in r["task_scores"].values():
            row[0] = .001 if label == "tiny" else row[1] - .01
        r["score"] = round(sum(x[0] for x in r["task_scores"].values()), 4)
        r["fraction"] = round(r["score"] / r["max"], 4)

    q = B["Q2526"]
    m = mastery.concept_mastery(
        QUESTIONS, [answer(q, T-timedelta(days=3))], [r], T
    )[q.concept_id]
    print(label, "score", r["score"],
          "problem", evidence.pbq_score_problem(r, p),
          "blocker", evidence.attempt_verdict(
              p, r, kind="pbq", now=T
          ).blocker,
          "advanced", m["advanced"]["level"],
          "pbq", m["pbq"]["level"],
          "readiness", readiness.pbq_evidence([r], T)["by_pbq"])
```

Exact output:

```text
graded score 7.0667 problem None blocker None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 70.7}
tiny score 0.003 problem None blocker None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 0.0}
near_full score 9.97 problem None blocker None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 99.7}
```

Expected: reject contradictory partial records before consumption. Preserve genuine concept-specific partial credit. These are imported-record mutations, not demonstrated grader outputs.

**CYC11-05 — medium — OPEN: Unknown-version misses are admitted as negative evidence**

Fingerprint verification is conditional on the stored `correct` flag being true. An unknown-version record marked incorrect receives an eligible negative verdict, demotes established mastery and enters tracker negative-evidence accounting.

Evidence:

- `src/security_plus_engine/evidence.py:401–404`: unknown fingerprint returns no blocker when `stored` is false.
- `src/security_plus_engine/mastery.py:750–756`: consequently admits that record.
- `src/security_plus_engine/mastery.py:435–439`: the admitted miss triggers `at_risk`.

The following helper also reproduces CYC11-06:

```python
def negative_probe(label, fingerprint):
    q, other = B["Q3283"], B["Q6506"]
    rows = [
        answer(q, T-timedelta(days=3)),
        answer(other, T-timedelta(days=1)),
    ]
    if fingerprint:
        rows.append(dict(
            answer(q, T-timedelta(hours=1)),
            answer=q.correct_answer % 4 + 1, correct=False,
            content_fingerprint=fingerprint,
        ))

    ctx = evidence.build_context(QUESTIONS, rows, now=T)
    m = mastery.concept_mastery(QUESTIONS, rows, now=T)[q.concept_id]
    support = learning.learning_state(
        rows, {q.concept_id}, T, context=ctx
    )[q.concept_id]
    r = readiness.readiness(
        QUESTIONS, rows, [], [], {q.domain: 100}, T,
        session_showings=[],
    )
    tr = rt.build_tracker(
        QUESTIONS, rows, [], [], [],
        now=T, session_showings=[], matrix={},
    )
    plan_state = planner._learner_state(
        QUESTIONS, rows, [], [], [], ctx,
        evidence.collect_exposures(now=T), T,
        curriculum.load_blueprint(), {q.domain: 100}, [],
    )
    print(label,
          "last_blocker", ctx.verdict(rows[-1]).blocker,
          "mastery", m["advanced"]["level"],
          "support", support["status"], support["distinct_sure_correct"],
          "readiness_supported", r["concepts_supported"],
          "tracker_negative",
          tr["evidence_accounting"]["mcq"]["negative_evidence"],
          "tracker_supported", tr["concepts"][q.concept_id]["supported"],
          "planner_supported", plan_state["supported"][q.objective_id])

negative_probe("clean", None)
negative_probe("unknown", "sha256:0000000000000000")
```

Exact output:

```text
clean last_blocker None mastery demonstrated support supported 2 readiness_supported 1 tracker_negative 0 tracker_supported True planner_supported 1
unknown last_blocker None mastery at_risk support learning 1 readiness_supported 0 tracker_negative 1 tracker_supported False planner_supported 0
```

Expected: an unverified version must be exposure only, regardless of its claimed outcome. Unknown-version misses must not cause regression or remediation claims.

**CYC11-06 — medium — OPEN: Rejected superseded misses erase displayed support**

Even when the shared verdict rejects a miss, `learning_state` clears the item’s previous accepted support. Its eligibility callback is applied only to strong answers; preservation of earlier evidence is likewise conditional on the new answer being strong.

Mastery and readiness correctly exclude the superseded miss. Tracker and planner support consequently disagree with them on the same history.

Evidence:

- `src/security_plus_engine/learning.py:138–146`: validates/preserves strong evidence only for strong incoming answers.
- `src/security_plus_engine/learning.py:147–157`: a blocked miss replaces `strong_at` with `None`.
- `src/security_plus_engine/progress.py:96`: consumes the resulting support.
- `src/security_plus_engine/readiness_tracker.py:429`: displays it.
- `src/security_plus_engine/planner.py:188–191`: consumes progress support.

Reproduction, using the helper above and Q3283’s installed invalidated fingerprint:

```python
negative_probe("superseded", "sha256:3652b580d9e9d03c")
```

Exact output:

```text
superseded last_blocker superseded_version mastery demonstrated support learning 1 readiness_supported 1 tracker_negative 0 tracker_supported False planner_supported 0
```

Expected: a status-blocked miss must not erase accepted learner evidence. Schedule changes and evidence support must remain separate.

**Other verification**

The ownership-expiry repair retained its intended behavior. A different owner’s orphaned showing remained `revealed_repeat` / `prior_exposure` at 11, 13 and 72 hours. Completed answers retained their own-showing exemption after expiry.

Legacy PBQ checks produced:

```text
{'rule_tables': 6, 'rule_legacy_accepted': 0, 'nonrule_legacy_accepted': 142, 'changed_points_accepted': 0}
reachability 718
label_fallbacks 0
blank_positive_mapped_subitems 0 rule_cap 0.5
```

The 142 acceptances are two unchanged legacy fingerprint forms across 71 non-rule-table PBQs. Both legacy forms were rejected for all six rule-table PBQs. No additional legacy-fingerprint bypass was demonstrated.

The consumer wiring probe for CYC11-01 produced:

```text
planner_tracker_mastery ['emerging', 'emerging'] tracker_positive 3
planner_verdict insufficient_evidence tracker_verdict insufficient_evidence
```

Thus planner and tracker receive the exposure-dependent mastery result; sharing inputs does not repair the spacing defect.

Independence sampling included:

| Pair | Observation |
|---|---|
| Q1733 / Q1734 | Same retailer scenario; one unit; original promotion remains blocked. |
| Q2474 / Q6502 | Installed grouping retained; one advanced opportunity. |
| Q1652 / Q7030 | Separate units; self-review weakness versus why internal audit evidence remains useful. No definite new dependence established. |
| Q3768 / Q7041 | Separate units; fine versus licence loss, then suspension versus revocation. No definite new dependence established. |
| Q0048 / Q0049 | Separate recovery scenarios; shared corrective-control classification alone does not establish dependence. |

The family-construction and “Independence ≠ mastery” integration checks passed. Reclassification creates no attempts or retention events.

The passing policy controls retain two independent items, twelve-hour spacing, confidence exclusions, foundational implication, intended advanced levels, omission neutrality and FR-01 recovery. A genuine later mistake marks an established dimension `at_risk`. There is no separate declining-performance trend threshold; adaptive repeated-failure strategy changes are separate from mastery regression.

No tested consumer returned an exam-readiness claim.

**Historical re-verification**

“REOPENED” denotes a demonstrated residual in the broader behavior. It does not contradict the six fixed original cycle-10 outputs above.

| Prior ID | Status | Evidence |
|---|---|---|
| CYC10-01 | REOPENED | Unrelated reveal exemptions contaminate readiness/mock freshness, CYC11-03. |
| CYC10-02 | STILL FIXED | Expiry preserves completed ownership; other owners remain blocked. |
| CYC10-03 | STILL FIXED | Original honest sibling/showing reproduction passes; delayed spacing is separately CYC11-01. |
| CYC10-04 | REOPENED | Partial PBQ contradictions accepted, CYC11-04. |
| CYC10-05 | STILL FIXED | Original provisional/version/concept claims remain exposure. |
| CYC10-06 | STILL FIXED | Ordered fingerprint detects changed grammar; rule-table legacy forms rejected. |
| CYC9-01 | STILL FIXED | Malformed exposure is preserved or raises `MalformedExposure`. |
| CYC9-02 | STILL FIXED | Impossible showing times rejected. |
| CYC9-03 | REOPENED | Partial score/result integrity residual, CYC11-04. |
| CYC9-04 | REOPENED | Unknown-version negative records accepted, CYC11-05. |
| CYC9-05 | STILL FIXED | 718/718 intended concept sets statically complete. |
| CYC8-01 | REOPENED | Forged ownership/reveal metadata admits contaminated evidence, CYC11-02/03. |
| CYC8-02 | STILL FIXED | Intervening PBQ exposure blocks evidence and first-attempt use. |
| CYC8-03 | STILL FIXED | Wrong-choice and impossible mock-time reproductions rejected. |
| CYC8-04 | STILL FIXED | Named installed pairs count once. Historical proposal remains incomplete, but is not installed. |
| CYC8-05 | STILL FIXED | Adding a family does not split identical-content units. |
| CYC8-06 | STILL FIXED | Proposed artifact loads through the supported block. |
| CX-1 | STILL FIXED | Original concept-specific subitem attribution passes. Record integrity is CYC11-04. |
| CX-2 | REOPENED | Own showing disables delayed spacing repair, CYC11-01. |
| CX-3 | REOPENED | Unknown versions cause negative evidence, CYC11-05. |
| CX-4 | REOPENED | Ownership/reveal exemptions suppress exposure, CYC11-02/03. |
| CX-5 | STILL FIXED | 718/718 statically reachable intended concept sets. |
| CX-6 | STILL FIXED | Shared reviewed levels; zero label fallbacks. |
| CX-7 | STILL FIXED | Original abandoned-mock exposure controls pass. |
| FA-01 | STILL FIXED | Reviewed levels cover validated assessments. |
| FA-02 | STILL FIXED | Blank/omission/zero-score controls pass; zero blank positive mapped subitems. |
| FA-03 | REOPENED | Revealed-repeat exemptions and honest delayed retrieval remain defective, CYC11-01/02/03. |
| FA-04 | STILL FIXED | Majority-guess and contradictory-unanswered mocks rejected. |
| FA-05 | STILL FIXED | Original spacing-hold explanations and alternatives pass. |
| CDX0-01 | STILL FIXED | Original omission-credit controls pass. |
| CDX0-02 | STILL FIXED | Original PBQ revealed-repeat controls pass. |
| CDX0-03 | STILL FIXED | Majority-guess rejection passes. |
| CDX0-04 | STILL FIXED | Spacing-hold explanation passes. |
| CDX0-05 | STILL FIXED | PBQ first-attempt ledger controls pass. |
| CDX0-06 | STILL FIXED | Original revealed/stale acronym controls pass. |
| CDX0-07 | STILL FIXED | Original superseded-mock qualification controls pass. |
| CDX0-08 | STILL FIXED | Retired PBQs excluded. |
| CDX1-01..05 | STILL FIXED | Original PBQ, acronym, version and retirement controls pass. |
| CDX1-06 | STILL FIXED | Revealed correction does not seed retention. |
| CDX1-07 | STILL FIXED | Retired v2-preview evidence absent. |
| CDX1-08 | STILL FIXED | During-sitting revision checked at showing time. |
| CDX1-09 | STILL FIXED | Exact duplicate rows count once. Conflicting reused IDs are CYC11-02. |
| CDX2-01 | STILL FIXED | Stale retention seeds excluded. |
| CDX2-02 | STILL FIXED | Revealed corrections do not restore v2 retention. |
| CDX2-03 | STILL FIXED | Planner retains provisional exposure. |
| CDX3-01 | REOPENED | Blocked negative rows still alter displayed support, CYC11-06. |
| CDX3-02 | STILL FIXED | Original progress context/exposure wiring passes. |
| CDX4-01 | STILL FIXED | Unknown IDs rejected. |
| CDX4-02 | STILL FIXED | Original malformed-file failures propagate. |
| CDX5-01 | STILL FIXED | Shown form fingerprint survives submission. |

The original cycle-9, cycle-8 and cycle-7 blocks were rerun. Earlier CDX reproductions were also rerun; compatibility adaptations supplied now-required contexts and treated omitted result fields as absent. Their original rejection behavior remains intact except for the broader residuals identified above.

**Read-only test results**

Tests ran from `/tmp`, with bytecode disabled and an audit hook denying filesystem mutations and `data/user/` reads.

| Run | Exact result |
|---|---|
| Initial core selection | `Ran 344 tests in 69.917s` — `FAILED (errors=29, skipped=1)` |
| Compatible core selection, including adaptive policy | `Ran 329 tests in 53.081s` — `OK (skipped=1)` |
| Mastery validity and attainability | `Ran 24 tests in 340.595s` — `OK` |

The initial run had **zero assertion failures**. All 29 errors arose from denied filesystem writes in fixture helpers. The final compatible selection excluded 60 write-dependent cases. Its remaining skip was optional Streamlit.

The passing tests do not cover the newly demonstrated counterexamples. Full persistence, web and browser suites were not run.

| Finding | Severity | Status |
|---|---|---|
| CYC11-01 — Own showings disable delayed spacing repair; zero-memorizer measurement loses delayed-path coverage | medium | OPEN |
| CYC11-02 — Forged/reused ownership IDs suppress exposure | medium | OPEN |
| CYC11-03 — Reveal exemption lacks answer/session/version provenance | medium | OPEN |
| CYC11-04 — Contradictory partial PBQ scores accepted | medium | OPEN |
| CYC11-05 — Unknown-version misses become negative evidence | medium | OPEN |
| CYC11-06 — Rejected superseded misses erase displayed support | medium | OPEN |

**Overall verdict: FAIL**