Snapshot audited: **`snap-c13-20261111`**.

**Five medium findings remain OPEN.** No files were modified, no Git writes occurred, and `data/user/` was not read. I read `CLAUDE.md` and the requested investigation, specification, traceability, compatibility, measurement and test documents.

The named `docs/completion/codex/snap-c13-20261111.MANIFEST.sha256` is absent. Snapshot hashes therefore remain unverified.

**The original cycle-12 reproductions were executed first.** Their specific defects are fixed; broader identity and ownership obligations remain open below.

| Original reproduction | Result |
|---|---|
| CYC12-01 | **VERIFIED-FIXED** |
| CYC12-02 | **VERIFIED-FIXED** |
| CYC12-03 | **VERIFIED-FIXED** |
| CYC12-04 | **VERIFIED-FIXED** |
| CYC12-05 | **VERIFIED-FIXED** |
| CYC12-06 | **VERIFIED-FIXED** |

Exact output from the original Python blocks:

```text
real_grade 0.7067 original {}
changed_score {}
mock_qualifying False rejected ['item_pbq_unverifiable']
native_blocker inconsistent_record

explicit_bad_fp conflicts [] target revealed_repeat first prior_exposure
legacy_bad_fp conflicts [] target revealed_repeat first prior_exposure
explicit_bad_session conflicts [] target revealed_repeat first prior_exposure

correct_first True conflicts ['D0', 'D1'] targets ['revealed_repeat', 'revealed_repeat'] understanding absent
correct_first False conflicts ['D0', 'D1'] targets ['revealed_repeat', 'revealed_repeat'] understanding absent

clean blocker None correct True advanced demonstrated support supported 2
null_answer blocker inconsistent_record correct None advanced demonstrated support supported 2
non_option blocker inconsistent_record correct None advanced demonstrated support supported 2

clean added_blocker None final_blocker None strong_at 2026-10-31T00:00:00+00:00 support supported 2 mastery demonstrated tracker_supported True readiness_supported 1
unverified_added added_blocker unverified_version final_blocker None strong_at 2026-10-31T00:00:00+00:00 support supported 2 mastery demonstrated tracker_supported True readiness_supported 1
revealed_repeat_added added_blocker revealed_repeat final_blocker None strong_at 2026-10-31T00:00:00+00:00 support supported 2 mastery demonstrated tracker_supported True readiness_supported 1

blocker revealed_repeat unit_previous_gap 1:00:00
repeated_after_gap None
```

The original CLI interception stub returned `{}`, which now stops at `KeyError: 'attempt_id'` because the repaired caller uses the saved attempt ID. Updating only that stub contract and intercepting persistence produced:

```text
cli_exit 0 writer_calls 1 responses_passed True fingerprint_passed True
```

I also exercised the fixed-form writers and the real completed Custom Quiz page with in-memory storage replacing filesystem persistence:

```text
MODES11-02 objective_test linked True sibling None
MODES11-02 domain_test linked True sibling None
MODES11-02 mixed_practice linked True sibling None
MODES11-02 custom_quiz linked True sibling None
MODES11-01 real page review_revealed True evidence revealed_repeat first prior_exposure
```

These verify service/page behavior, not filesystem locking or durability.

The following is the shared setup for **my new reproductions**, all executed with:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-c13-nonexistent python3 -B -
```

```python
import dataclasses
from datetime import datetime, timedelta, timezone
from security_plus_engine.main import QUESTIONS
from security_plus_engine import (
    evidence as e, learning as l, mastery as m,
    readiness as r, pbq, history,
)

B = {q.question_id: q for q in QUESTIONS}
T = datetime(2026, 11, 12, tzinfo=timezone.utc)

def a(q, t, k, **kw):
    z = dict(
        question_id=q.question_id, concept_id=q.concept_id,
        answer=q.correct_answer, correct=True, confidence="sure",
        timestamp=t.isoformat(), content_fingerprint=e.content_fingerprint(q),
        attempt_id=k, session_id="S",
    )
    z.update(kw)
    return z
```

**CYC13-01 — medium — OPEN: Non-conforming records remain available to consumers and can crash them**

`EvidenceContext.rejected` identifies malformed records lazily; normalization does not quarantine their payloads. `_sitting_answers` subsequently reads every raw record and constructs a set containing `session_id` before validating its type. One already-rejected record can therefore crash evaluation of an unrelated valid answer.

PBQ readiness likewise sorts raw `shown_at` and `mode` values before running the verdict. Malformed rows can crash that sort.

Evidence: `src/security_plus_engine/evidence.py:1402`, `:1586`, `:1009–1012`; `src/security_plus_engine/readiness.py:337–349`.

Reachability: hand-edited/imported  
Root-cause category: RX-1

Reproduction:

```python
q, b = B["Q3830"], B["Q0090"]
t = T - timedelta(hours=2)
bad = a(B["Q6502"], t - timedelta(hours=1), "X",
        session_id=["invalid"])
h = [bad, a(q, t, "A"), a(b, t + timedelta(minutes=5), "B")]
led = [dict(
    record_type="exposure", item_id=q.question_id,
    timestamp=(t + timedelta(seconds=1)).isoformat(),
    context="reveal_study", sitting="A", attempt_id="A",
    content_fingerprint=e.content_fingerprint(q),
)]
c = e.build_context(QUESTIONS, h, ledger=led, now=T)
print("bad_verdict", c.verdict(bad).blocker,
      "raw", c.rejected[0]["record"]["session_id"])

for name, f in [
    ("context", lambda: c.verdict(h[-1])),
    ("readiness", lambda: r.mcq_evidence(
        QUESTIONS, h, T, exposures=c.exposures)),
    ("learning_state", lambda: l.learning_state(
        h, {q.concept_id}, T, context=c)),
]:
    try:
        f()
        print(name, "OK")
    except Exception as ex:
        print(name, type(ex).__name__, str(ex))

p = next(x for x in pbq.load_pbqs() if x["pbq_id"] == "PBQ-0002")
responses = {z["task_id"]: z["solution"] for z in p["tasks"]}
native = pbq.create_pbq_attempt(
    p, pbq.grade(p, responses), "sure",
    timestamp=t.isoformat(), responses=responses,
)
for field, value in [("shown_at", "bad"), ("mode", ["x"])]:
    try:
        r.pbq_evidence(
            [native, dict(native, attempt_id="BAD", **{field: value})], T)
    except Exception as ex:
        print("pbq", field, type(ex).__name__, str(ex))
```

Exact output:

```text
bad_verdict malformed_field raw ['invalid']
context TypeError unhashable type: 'list'
readiness TypeError unhashable type: 'list'
learning_state TypeError unhashable type: 'list'
pbq shown_at TypeError '<' not supported between instances of 'NoneType' and 'datetime.datetime'
pbq mode TypeError '<' not supported between instances of 'list' and 'str'
```

Expected: preserve raw records for diagnostics, but expose only their permitted bare-exposure representation to consumers. Malformed rows must never cause an unhandled exception.

**CYC13-02 — medium — OPEN: Review scheduling bypasses cross-record and showing-time validation**

`learning.conforming_rows` calls the per-row `conforming()` predicate directly. That predicate does not perform identity-conflict or showing-time validation. Consequently, records rejected by the evidence context still create schedules and due reviews.

Evidence: `src/security_plus_engine/learning.py:73–97`; showing-time validation is separately implemented at `src/security_plus_engine/evidence.py:750–760`.

Reachability: hand-edited/imported  
Root-cause category: RX-2

Reproduction:

```python
q = B["Q6502"]
good = a(q, T - timedelta(hours=1), "A")
bad = dict(good, answer=q.correct_answer % 4 + 1, correct=False)

for name, h in [
    ("empty", []),
    ("duplicate", [good, bad]),
    ("invalid_shown", [dict(good, shown_at="invalid")]),
]:
    c = e.build_context(QUESTIONS, h, now=T)
    print(
        name, "blockers", [c.verdict(z).blocker for z in h],
        "scheduled", bool(l.review_schedule(h, {q.concept_id}, T)),
        "due", l.due_question_ids([q], h, T),
    )
```

Exact output:

```text
empty blockers [] scheduled False due []
duplicate blockers ['inconsistent_record', 'inconsistent_record'] scheduled True due ['Q6502']
invalid_shown blockers ['invalid_shown_time'] scheduled True due []
```

Expected: both rejected histories produce no schedule and no due item, matching the empty-history counterfactual. This directly violates Q2.

**CYC13-03 — medium — OPEN: Different IDs bypass the same-item/time collision rule and make support depend on file order**

The specification rejects different payloads sharing either an attempt identity **or the same item and time**. `Exposures.add_record` implements only the attempt-key comparison. Different IDs therefore bypass the second condition.

Both contradictory records remain eligible. Learning-state replay breaks timestamp ties using their input positions, so reversing them changes support and the readiness supported-concept count.

Evidence: `src/security_plus_engine/evidence.py:1586–1594`; `src/security_plus_engine/learning.py:130–140`; `docs/completion/mastery-repair/evidence-spec.md:57–58`.

Reachability: hand-edited/imported  
Root-cause category: RX-1

Reproduction:

```python
q, o = B["Q3283"], B["Q6506"]
good = a(q, T - timedelta(days=1), "G")
bad = dict(good, attempt_id="M",
           answer=q.correct_answer % 4 + 1, correct=False)
other = a(o, T - timedelta(days=3), "O")

for name, h in [
    ("good_bad", [other, good, bad]),
    ("bad_good", [other, bad, good]),
]:
    c = e.build_context(QUESTIONS, h, now=T)
    s = l.learning_state(h, {q.concept_id}, T, context=c)[q.concept_id]
    print(name, "blockers", [c.verdict(z).blocker for z in h],
          "support", s["status"], "distinct", s["distinct_sure_correct"])

for name, h in [
    ("good_bad", [other, good, bad]),
    ("bad_good", [other, bad, good]),
]:
    z = r.readiness(
        QUESTIONS, h, [], [], {"4.0": 100}, T, session_showings=[])
    print(name, "concepts_supported", z["concepts_supported"])
```

Exact output:

```text
good_bad blockers [None, None, None] support learning distinct 1
bad_good blockers [None, None, None] support supported distinct 2
good_bad concepts_supported 0
bad_good concepts_supported 1
```

Expected: reject both conflicting same-item/time records, regardless of their IDs or order. Neither should supply support.

**CYC13-04 — medium — OPEN: Conflicting reveal metadata uses the first row and can grant unsupported mastery**

Exposure metadata is keyed by `(item, timestamp, tag)` and populated with `setdefault`. Two rows naming the same event but contradicting its fingerprint therefore retain whichever metadata appeared first. The tagged exposures survive, but their individual contradictions disappear.

Reversing the same ledger changes sibling verdicts, first-attempt accounting and demonstrated understanding.

Evidence: `src/security_plus_engine/evidence.py:1763–1768`; the same first-value behavior also exists during merging at `:1625–1626`. `owner_of` consumes the retained metadata at `:866–874`.

Reachability: hand-edited/imported  
Root-cause category: RX-3

Reproduction:

```python
h, good, bad, targets = [], [], [], []
for i, (left, right) in enumerate([
    ("Q3830", "Q0090"), ("Q5027", "Q0091")
]):
    q, b = B[left], B[right]
    t = T - timedelta(days=2) + timedelta(hours=13 * i)
    h.extend([
        a(q, t, "A" + str(i)),
        a(b, t + timedelta(minutes=5), "B" + str(i)),
    ])
    targets.append(h[-1])
    x = dict(
        record_type="exposure", item_id=q.question_id,
        timestamp=(t + timedelta(seconds=1)).isoformat(),
        context="reveal_study", sitting="A" + str(i),
        attempt_id="A" + str(i),
        content_fingerprint=e.content_fingerprint(q),
    )
    good.append(x)
    bad.append(dict(x, content_fingerprint="sha256:bad"))

for name, led in [
    ("good_first", good + bad), ("bad_first", bad + good)
]:
    c = e.build_context(QUESTIONS, h, ledger=led, now=T)
    mm = m.concept_mastery(
        QUESTIONS, h, now=T, exposures=c.exposures, pbqs=[])
    print(
        name, "targets", [c.verdict(z).blocker for z in targets],
        "understanding", mm["1.2-C19"]["understanding"]["level"],
        "unseen_sure",
        r.mcq_evidence(QUESTIONS, h, T,
                       exposures=c.exposures).get("unseen_sure"),
    )
```

Exact output:

```text
good_first targets [None, None] understanding demonstrated unseen_sure {'correct': 4, 'total': 4, 'accuracy': 100.0}
bad_first targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0}
```

Expected: conflicting metadata must retain the contradiction and fail closed. File order must never choose an ownership exemption.

**CYC13-05 — medium — OPEN: An old revision row permits later unrecorded content changes and preserves old mastery credit**

`revision_integrity` accepts an existing revision row whose `fingerprint_after` equals the baseline fingerprint. That row describes the earlier transition **into** the baseline; it does not document a subsequent edit.

For Q3283, the existing revision consequently waives both a new graded edit and a new display edit. The graded edit also preserves prior mastery because `known_version` recognizes the old fingerprint through that same historical row.

Evidence: `src/security_plus_engine/evidence.py:90–108`, `:456–463`, `:639–647`; the Q9 mutation test uses Q6502 and an empty revision ledger at `tests/test_round13.py:285–301`, missing this case.

Reachability: production  
Root-cause category: NEW

The affected records are ordinary production records: `history.create_attempt_record` at `src/security_plus_engine/history.py:139`, called by `web_service.record_attempt` at `src/security_plus_engine/web_service.py:87`. The trigger is a later content-maintenance edit; no learner record is hand-edited.

Reproduction:

```python
q, o = B["Q3283"], B["Q6506"]
h = [
    dict(history.create_attempt_record(
        x, x.correct_answer, True, "sure",
        timestamp=(T - timedelta(days=d)).isoformat()),
        attempt_id=k)
    for x, d, k in [(q, 3, "Q"), (o, 1, "O")]
]

for name, edited in [
    ("graded", dataclasses.replace(
        q, prompt=q.prompt + " UNRECORDED EDIT")),
    ("display", dataclasses.replace(
        q, explanation=q.explanation + " UNRECORDED EDIT")),
]:
    bank = [edited if x.question_id == q.question_id else x
            for x in QUESTIONS]
    c = e.build_context(bank, h, now=T)
    print(
        name,
        "fingerprint_changed",
        e.content_fingerprint(edited) != e.content_fingerprint(q),
        "integrity_problems",
        e.revision_integrity(
            e.load_content_baseline(), bank, [],
            e.load_content_revisions()),
        "old_answer_blocker", c.verdict(h[0]).blocker,
        "advanced",
        m.concept_mastery(
            bank, h, now=T, pbqs=[])[q.concept_id]["advanced"]["level"],
    )
```

Exact output:

```text
graded fingerprint_changed True integrity_problems [] old_answer_blocker None advanced demonstrated
display fingerprint_changed False integrity_problems [] old_answer_blocker None advanced demonstrated
```

Expected: both unrecorded edits fail revision integrity. The graded edit must void evidence on the preceding graded version. A display-only edit requires a revision row while preserving grading evidence.

The owner-decision audit therefore has the following result:

| Decision | Result |
|---|---|
| Q1 | **Incomplete:** rejected payloads remain accessible and can crash consumers, CYC13-01. |
| Q2 | **Failed:** standalone schedules and due queues bypass complete validation, CYC13-02. |
| Q3 | Original schedule/support coupling fixed. Identity collision ordering still changes support, CYC13-03. |
| Q4 | Same-sitting bounds and reopened-results rejection pass the targeted controls. Conflicting metadata can bypass ownership, CYC13-04. |
| Q5 | Stored-answer contradictions in both directions and unusable answers are rejected. Cross-record closure remains incomplete. |
| Q6 | Exact legacy answer reference works; index-only reference remains unowned. Targeted compatibility controls pass. |
| Q7 | Native PBQ response records now determine mock PBQ evidence; forged mock/native disagreement is rejected. Raw PBQ sorting remains unsafe, CYC13-01. |
| Q8 | Applied here: imported-only crashes, schedule changes and unsupported credit are classified by their demonstrated impact. |
| Q9 | **Failed:** historical revision rows waive subsequent unrecorded changes, CYC13-05. |
| Stored wrong-answer rule | **Verified:** stored incorrect plus keyed answer is rejected, gives no credit or penalty, and remains available diagnostically. |

**The architecture does not yet provide one validated consumer object.** The low-level-builder AST allowlist passes, but it does not establish the stronger claim.

- `consumer_context` assembles raw records and exposures; it does not perform the promised quarantine.
- Scheduling calls `conforming()` independently, losing time and cross-record checks.
- Status-only callers remain in `study_plan.py:45`, `:59` and `adaptive_session.py:376`, without context identity validation.
- Inactive `mastery_v2.py:103–125` retains its own first-exposure map and reads stored correctness after eligibility filtering.
- The AST allowlist detects named builder calls, not these parallel validity paths or raw-field reads.

Post-history evaluation-time invariance passed the supplied P7 controls. **Record-order invariance fails** in CYC13-03 and CYC13-04. The seven-day policy itself remains unchanged.

The property tests provide useful but narrower protection than the acceptance claims:

| Test | Audit result |
|---|---|
| P1 | Runs 1,000 seeded MCQ mutations. Its outputs omit standalone `review_schedule` and due queues, PBQ consumers and most malformed provenance fields. CYC13-01/02 escape it. |
| Schema sensitivity | Detects removal of each enumerated **MCQ** schema row on the recorded seed. It does not test PBQ schema rows, showing-time validation or cross-record rules. |
| P2 | Permutes one contradictory same-ID answer and otherwise consistent ledger rows. It misses distinct-ID same-time conflicts and conflicting metadata. |
| P3 | Checks selected aggregate counts, rather than complete verdict/consumer equivalence. |
| P4 | Property-generated histories cover quiz/Adaptive MCQs. The separate writer-closure tests broaden mode coverage. |
| P5 | Uses production `owner_of` and `own_answer_exempt` in its oracle at `tests/test_round13_properties.py:276–280`; a shared regression can affect both sides. |
| P6 | Checks support fields, excluding standalone schedule/queue neutrality. |
| P7 | Checks legitimate recorded histories at later evaluation times; useful, but not malformed-record or order invariance. |

A concrete sensitivity experiment removed **all PBQ schema checks** in memory while preserving the original property-test seed and production record builders:

```python
with patch.object(evidence, "PBQ_SCHEMA", ()):
    unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([
        p.P1NeutralityTests(
            "test_P1s_deleting_any_schema_row_is_detected")
    ]))
```

Exact result:

```text
Ran 1 test in 0.893s

OK
```

For existing-test changes, the visible outcome, malformed-field, native-PBQ and legacy-reference fixture changes correspond to the owner decisions. I cannot certify the complete old/new test diff because the pre-round-13 source/test copy is absent. One additional coverage limit is explicit: `tests/test_mastery.py:209–216` now measures duplicate ingestion, not 10,000 distinct accepted records:

```text
large_history_input 10000 distinct_rows_after_dedup 2
```

**Compatibility and figures were checked within the available inputs.**

- The original cycle-8 through cycle-11 reproduction blocks were rerun. One embedded cycle-11 filesystem workflow could not create a temporary directory; the adapted writer workflows exercised that behavior separately.
- Exact-reference legacy ownership, missing/index-only references, stored-answer rejection, native mock PBQ evidence and legacy rule-table fail-closed controls pass their targeted tests.
- All **36 transition rows** and all **12 complete scripted learner results** reproduce the committed JSON exactly.
- Rendering that JSON yields identical lines in a different order: `render_byte_equal False line_multiset_equal True`. No numerical discrepancy was demonstrated.
- B-27 table arithmetic reproduces:

```text
parsed_runs 48 honest_accepted_A_B_C_E [2409, 2055, 2313, 1881] in_gap {'chain_memorizer': [26, 3, 3, 0], 'familiar': [28, 3, 3, 0], 'memorizer': [14, 2, 2, 0]}
```

The retained 48-run histories and pre-round-13 source copy are absent. Therefore **26,887/0**, **100,187/1,409**, the Q6 stripped-history comparison and the complete B-27 replay were **not independently reproduced**. The verdict-diff suite also hooks `build_context` only (`tools/round11_verdict_diff.py:104–129`), so its fixture counts do not cover every `consumer_context` construction.

B-27/T1 and B-28/T2 remain expected failures under `status_valid`, as documented. C2, C9, Option B and MODES8-01 remain owner-pending/documented items; none is reported as a new finding.

Exact test results:

| Run | Result |
|---|---|
| Targeted read-only round-12a/13 selection | `Ran 20 tests in 8.471s` — `OK` |
| Initial broader selection | `Ran 246 tests in 60.337s` — `FAILED (failures=1, errors=3, skipped=1)` |
| Final read-only-compatible selection | `Ran 243 tests in 65.202s` — `OK (skipped=1)` |
| P1–P7, original assertions with in-memory storage/locks | `Ran 10 tests in 50.875s` — `OK` |
| Workflow/page/CLI tests with in-memory storage | `Ran 38 tests in 35.891s` — `FAILED (errors=1, expected failures=2)` |
| Corrected isolated CLI adapter rerun | `Ran 1 test in 0.231s` — `OK` |
| PBQ-schema-removal sensitivity experiment | `Ran 1 test in 0.893s` — `OK` |

The initial broader failures were temporary-file dependencies. The workflow adapter’s sole error was its refusal to access a default `data/user/pbq_history.json` path; redirecting `history.data_dir` to the in-memory location fixed the isolated rerun. No such file was read. Persistence, locking and browser execution remain unverified.

Historical status below distinguishes the **fixed original reproductions** from demonstrated residuals in their broader obligations:

| Prior IDs | Status | Evidence |
|---|---|---|
| CYC12-01, CYC12-04, CYC12-05, CYC12-06 | STILL FIXED | Original outputs above. |
| CYC12-02 | REOPENED | Conflicting exposure metadata, CYC13-04. |
| CYC12-03 | REOPENED | Different-ID same-time collisions, CYC13-03. |
| CYC11-01, CYC11-04, CYC11-05, CYC11-06 | STILL FIXED | Original spacing, regrading and support controls pass. |
| CYC11-02 | REOPENED | Identity closure incomplete, CYC13-03. |
| CYC11-03 | REOPENED | Ownership metadata loses contradictions, CYC13-04. |
| CYC10-01 | REOPENED | Contaminated sibling first-attempt credit, CYC13-04. |
| CYC10-02 through CYC10-06 | STILL FIXED | Original TTL, showing, PBQ integrity, invalid-claim and ordered-fingerprint probes pass. |
| CYC9-01 through CYC9-05 | STILL FIXED | Original parsing, showing-time, PBQ scoring, unknown-version and static-completeness controls pass. |
| CYC8-01 | REOPENED | Exposure normalization discards contradictory metadata, CYC13-04. |
| CYC8-02 through CYC8-06 | STILL FIXED | Original intervention, choice/time, family and artifact probes pass. |
| CX-1, CX-2 | STILL FIXED | PBQ attribution and spacing controls pass. |
| CX-3 | REOPENED | Content-version integrity bypass, CYC13-05. |
| CX-4 | REOPENED | Ownership contradiction bypass, CYC13-04. |
| CX-5, CX-6, CX-7 | STILL FIXED | Static coverage, reviewed levels and exposure controls pass within the stated test limits. |
| FA-01, FA-02, FA-04, FA-05 | STILL FIXED | Level, omission, majority-guess and hold controls pass. |
| FA-03 | REOPENED | Unsupported sibling evidence, CYC13-04. |
| CDX0-01 through CDX0-06, CDX0-08 | STILL FIXED | Corresponding omission, PBQ, acronym, guess and retirement controls pass. |
| CDX0-07 | REOPENED | Broader version-invalidation obligation, CYC13-05; explicit recorded invalidations still work. |
| CDX1-01 through CDX1-03, CDX1-05 through CDX1-09 | STILL FIXED | Original eligibility, retention, showing-time and exact-duplicate controls pass. |
| CDX1-04 | REOPENED | Same version-integrity residual as CDX0-07. |
| CDX2-01 through CDX2-03 | STILL FIXED | Retention-window, v2 correction and planner-exposure controls pass. |
| CDX3-01 | REOPENED | Displayed support depends on contradictory row order, CYC13-03. |
| CDX3-02 | STILL FIXED | Required external-exposure wiring retained. |
| CDX4-01, CDX4-02 | STILL FIXED | Unknown-item and original malformed-file parsing controls pass; malformed-row crashes are CYC13-01. |
| CDX5-01 | STILL FIXED | Shown fingerprint survives submission. |

| Finding | Severity | Reachability | Status |
|---|---|---|---|
| CYC13-01 — Rejected payloads crash consumers | medium | hand-edited/imported | OPEN |
| CYC13-02 — Invalid rows alter review schedules | medium | hand-edited/imported | OPEN |
| CYC13-03 — Same-time collisions change support by order | medium | hand-edited/imported | OPEN |
| CYC13-04 — Conflicting metadata grants mastery by order | medium | hand-edited/imported | OPEN |
| CYC13-05 — Old revision rows waive new content edits | medium | production | OPEN |

**Overall verdict: FAIL**