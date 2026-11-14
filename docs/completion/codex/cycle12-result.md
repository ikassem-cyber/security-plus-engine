Snapshot audited: **`snap-c12-20261111`**.

**Five medium findings and one low finding remain OPEN.** All six original cycle-11 reproductions are VERIFIED-FIXED; broader probes expose the residuals below.

I read `CLAUDE.md`, the architecture investigation, authoritative evidence specification, repair traceability, policy and requested historical scope. No files were modified, no Git writes occurred, and `data/user/` was not read. The named `docs/completion/codex/snap-c12-20261111.MANIFEST.sha256` is absent, so snapshot hashes could not be verified.

**Original cycle-11 reproductions — executed first**

I extracted and executed the original Python setup and reproduction blocks from `cycle11-result.md`, unchanged.

| ID | Original reproduction |
|---|---|
| CYC11-01 | **VERIFIED-FIXED** |
| CYC11-02 | **VERIFIED-FIXED** |
| CYC11-03 | **VERIFIED-FIXED**, including mock extension |
| CYC11-04 | **VERIFIED-FIXED** |
| CYC11-05 | **VERIFIED-FIXED** |
| CYC11-06 | **VERIFIED-FIXED** |

Exact output:

```text
CYC11-01
none [None, None, None] demonstrated retention demonstrated
reveal_only [None, None, None] demonstrated retention demonstrated
adaptive_showing_and_reveal [None, None, None] demonstrated retention demonstrated
CYC11-02
other_owner blockers ['revealed_repeat', 'revealed_repeat'] understanding absent unseen_sure None tracker_positive 0
forged_owner blockers ['inconsistent_record', 'inconsistent_record'] understanding absent unseen_sure None tracker_positive 0
duplicated_attempt_id False evidence revealed_repeat first prior_exposure
duplicated_attempt_id True evidence inconsistent_record first inconsistent_record
CYC11-03
plain targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} tracker_positive 2
unrelated_session targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} tracker_positive 2
different_version targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} tracker_positive 2
CYC11-03 mock
plain qualifying False fresh 0 rejected ['not_fresh']
reveal_study qualifying False fresh 0 rejected ['not_fresh']
CYC11-04
graded score 7.0667 problem None blocker None advanced demonstrated pbq demonstrated readiness {'PBQ-0002': 70.7}
tiny score 0.003 problem None blocker inconsistent_record advanced emerging pbq none readiness {}
near_full score 9.97 problem None blocker inconsistent_record advanced emerging pbq none readiness {}
CYC11-05
clean last_blocker None mastery demonstrated support supported 2 readiness_supported 1 tracker_negative 0 tracker_supported True planner_supported 1
unknown last_blocker unverified_version mastery demonstrated support supported 2 readiness_supported 1 tracker_negative 0 tracker_supported True planner_supported 1
CYC11-06
superseded last_blocker superseded_version mastery demonstrated support supported 2 readiness_supported 1 tracker_negative 0 tracker_supported True planner_supported 1
```

The original seven-day boundary control also retained its documented behavior:

```text
seven_days_plus_seconds 0 ['revealed_repeat', 'revealed_repeat'] none
seven_days_plus_seconds 2 [None, None] demonstrated
```

**Shared setup for my new reproductions**

Run from the snapshot root:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-c12-absent-918234 python3 -B -
```

```python
import copy
from datetime import datetime, timedelta, timezone
from security_plus_engine.main import QUESTIONS
from security_plus_engine import (
    evidence, mastery, readiness, learning, pbq,
    mock_exam, test_sessions as ts,
)
from security_plus_engine import readiness_tracker as rt

T = datetime(2026, 11, 12, tzinfo=timezone.utc)
B = {q.question_id: q for q in QUESTIONS}

def a(q, t, aid, **kw):
    r = dict(
        question_id=q.question_id, concept_id=q.concept_id,
        answer=q.correct_answer, correct=True, confidence="sure",
        timestamp=t.isoformat(),
        content_fingerprint=evidence.content_fingerprint(q),
        attempt_id=aid, session_id="S",
    )
    r.update(kw)
    return r
```

**CYC12-01 — medium — OPEN: Mock PBQ reconstruction discards stored responses and bypasses regrading**

`pbq_mock_attempts` reconstructs PBQ evidence from aggregate points without carrying `pbq_inputs`. Mock qualification likewise submits a PBQ pseudo-record containing neither responses nor scores to the shared validator.

Consequently, a mock retaining genuine partial responses remains qualifying after its PBQ score is inflated to 100%. Readiness accepts that score, although the equivalent native PBQ record is rejected.

Evidence: `src/security_plus_engine/readiness.py:281–293`, `:458–470`; native regrading is implemented at `src/security_plus_engine/evidence.py:298–337`.

Reproduction:

```python
p = next(p for p in pbq.load_pbqs() if p["pbq_id"] == "PBQ-0002")
full = {t["task_id"]: copy.deepcopy(t["solution"]) for t in p["tasks"]}
responses = copy.deepcopy(full)
responses["T1"].append("L00")
responses["T2"]["A1"] = "benign"
responses["T3"][-2:] = responses["T3"][-2:][::-1]

profile = mock_exam.load_profile()
form = mock_exam.assemble_form(
    QUESTIONS, [p], [], [], profile, 42, total_items=90, pbq_count=1
)
s = mock_exam.MockExamSession(form, T - timedelta(hours=2))
s.submitted_at = T - timedelta(hours=1)
for i, it in enumerate(form["items"]):
    s.responses[i] = responses if it["kind"] == "pbq" else B[it["id"]].correct_answer
    s.confidence[i] = "sure"

r = ts.mock_display_record_with_inputs(
    mock_exam.score_session(s, B, {p["pbq_id"]: p}, profile),
    form, {str(k): v for k, v in s.responses.items()},
)
print("real_grade", pbq.grade(p, responses)["fraction"],
      "original", readiness.pbq_evidence([], T, mock_history=[r])["by_pbq"])

row = next(x for x in r["items"] if x["kind"] == "pbq")
row.update(points=row["max"], correct=True)
r["overall"]["percent"] = round(
    100 * sum(x["points"] for x in r["items"])
    / sum(x["max"] for x in r["items"]), 1
)
print("changed_score", readiness.pbq_evidence([], T, mock_history=[r])["by_pbq"])

mr = readiness.mock_evidence(
    [r], T, questions=QUESTIONS, validated_ids=set(B), duration_minutes=90
)["results"][0]
print("mock_qualifying", mr["qualifying"], "rejected", mr["rejected"])

native = pbq.create_pbq_attempt(
    p, pbq.grade(p, full), "sure",
    timestamp=(T - timedelta(hours=1)).isoformat(), responses=responses,
)
print("native_blocker",
      evidence.attempt_verdict(p, native, kind="pbq", now=T).blocker)
```

Exact output:

```text
real_grade 0.7067 original {'PBQ-0002': 70.7}
changed_score {'PBQ-0002': 100.0}
mock_qualifying True rejected []
native_blocker inconsistent_record
```

Expected: every consumer must validate available PBQ responses against the claimed result before accepting its score. Reconstruction must preserve that provenance.

CLI provenance also remains incomplete: `exam_cli.py:150` and `:282–285` omit `responses=` when calling the production PBQ writer. I intercepted the practice call in memory:

```python
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from security_plus_engine import exam_cli, web_service as ws, adaptive_session

calls = []
def writer(*args, **kwargs):
    calls.append(kwargs)
    return {}, True

with patch.object(exam_cli, "collect_task",
                  lambda t, *args: full[t["task_id"]]), \
     patch.object(exam_cli, "ask_confidence", lambda *args: "sure"), \
     patch.object(ws, "record_pbq_attempt", writer), \
     patch.object(adaptive_session, "after_pbq",
                  lambda *args, **kw: SimpleNamespace(explanation="done")):
    rc = exam_cli.run_pbq(
        "PBQ-0002", out=lambda *args: None,
        history_path=Path("/tmp/spe-c12-absent-918234/pbq.json"),
        study_history_path=Path("/tmp/spe-c12-absent-918234/study.json"),
    )
print("cli_exit", rc, "writer_calls", len(calls),
      "responses_passed", "responses" in calls[0])
```

```text
cli_exit 0 writer_calls 1 responses_passed False
```

Root-cause category: RC-5

**CYC12-02 — medium — OPEN: Reveal ownership checks discard legacy version and recorded session contradictions**

Legacy reveal resolution retains candidate owner strings but discards the row’s fingerprint. Explicit reveal links retain the fingerprint but always supply `session=None`. `owner_of` then accepts the recovered owner based on item identity and the incomplete conflict set.

Thus contradictory legacy versions and explicitly mismatched sessions still exempt contaminated sibling answers, including first-attempt use.

Evidence: `src/security_plus_engine/evidence.py:700–704`, `:718–729`, `:1418–1427`.

Reproduction:

```python
q, b = B["Q3830"], B["Q0090"]
h = [
    a(q, T - timedelta(days=3), "old"),
    a(b, T - timedelta(days=1), "target"),
]
for label in ["explicit_bad_fp", "legacy_bad_fp", "explicit_bad_session"]:
    r = dict(
        record_type="exposure", item_id=q.question_id,
        timestamp=(T - timedelta(days=2)).isoformat(),
        context="reveal_adaptive_session", sitting="S",
        exposure_id=f"reveal_adaptive_session:S:old:{q.question_id}",
        content_fingerprint="sha256:bad",
    )
    if label != "legacy_bad_fp":
        r["attempt_id"] = "old"
    if label == "explicit_bad_session":
        r.update(content_fingerprint=evidence.content_fingerprint(q),
                 session_id="OTHER", sitting="OTHER")
    c = evidence.build_context(QUESTIONS, h, ledger=[r], now=T)
    print(label, "conflicts", sorted(evidence.conflicting_ids(c.exposures)),
          "target", c.verdict(h[-1]).blocker,
          "first", c.verdict(h[-1], use="first_attempt").blocker)
```

Exact output:

```text
explicit_bad_fp conflicts ['old'] target revealed_repeat first prior_exposure
legacy_bad_fp conflicts [] target None first None
explicit_bad_session conflicts [] target None first None
```

Expected: recovered and explicitly recorded ownership must pass the same available item, session and version checks. Detectable contradictions must not establish exemptions.

These are imported/corrupted-record probes; ordinary writers were not demonstrated creating these contradictions.

Root-cause category: RC-2

**CYC12-03 — medium — OPEN: Conflicting same-time attempt payloads evade duplicate-ID validation**

`Exposures.add_record` detects a reused ID only when item or timestamp differs. Opposite responses with the same ID, item and time remain non-conflicting. The first record controls family exemptions, while `unique_attempts` silently drops the second payload.

Reordering the same contradictory records changes mastery from `none` to `demonstrated`.

Evidence: `src/security_plus_engine/evidence.py:1254–1259`, `:885–902`.

Reproduction:

```python
for correct_first in [True, False]:
    rows, targets = [], []
    for i, (qa, qb) in enumerate([
        ("Q3830", "Q0090"), ("Q5027", "Q0091")
    ]):
        q, b = B[qa], B[qb]
        at = T - timedelta(days=2) + timedelta(hours=13*i)
        good = a(q, at, f"D{i}")
        bad = dict(good, answer=q.correct_answer % 4 + 1, correct=False)
        z = a(b, at + timedelta(hours=1), f"Z{i}")
        rows.extend(([good, bad] if correct_first else [bad, good]) + [z])
        targets.append(z)

    c = evidence.build_context(QUESTIONS, rows, now=T)
    m = mastery.concept_mastery(QUESTIONS, rows, now=T, pbqs=[])
    print("correct_first", correct_first,
          "conflicts", sorted(evidence.conflicting_ids(c.exposures)),
          "targets", [c.verdict(z).blocker for z in targets],
          "understanding",
          m.get("1.2-C19", {}).get("understanding", {}).get("level", "absent"))
```

Exact output:

```text
correct_first True conflicts [] targets [None, None] understanding demonstrated
correct_first False conflicts [] targets ['revealed_repeat', 'revealed_repeat'] understanding none
```

Expected: exact duplicate records may collapse; contradictory responses must invalidate the shared attempt identity and its exemptions independently of input order.

This is an imported/merged-history consistency defect.

Root-cause category: RC-2

**CYC12-04 — medium — OPEN: Malformed MCQ misses still become negative evidence**

Unknown-version misses are now rejected correctly. However, response validity is still enforced asymmetrically: a null or out-of-range answer marked incorrect receives an eligible negative verdict.

These malformed records demote demonstrated mastery and erase displayed support.

Evidence: `src/security_plus_engine/evidence.py:496–505`; downstream negative consumption at `src/security_plus_engine/mastery.py:748–749`.

Reproduction:

```python
q, o = B["Q3283"], B["Q6506"]
base = [
    a(q, T - timedelta(days=3), "A"),
    a(o, T - timedelta(days=1), "B"),
]
for label, choice in [
    ("clean", None), ("null_answer", None), ("non_option", 99)
]:
    h = base + ([] if label == "clean" else [
        a(q, T - timedelta(hours=1), "C", answer=choice, correct=False)
    ])
    c = evidence.build_context(QUESTIONS, h, now=T)
    v = c.verdict(h[-1])
    m = mastery.concept_mastery(QUESTIONS, h, now=T)[q.concept_id]
    s = learning.learning_state(h, {q.concept_id}, T, context=c)[q.concept_id]
    print(label, "blocker", v.blocker, "correct", v.correct,
          "advanced", m["advanced"]["level"],
          "support", s["status"], s["distinct_sure_correct"])
```

Exact output:

```text
clean blocker None correct True advanced demonstrated support supported 2
null_answer blocker None correct False advanced at_risk support learning 1
non_option blocker None correct False advanced at_risk support learning 1
```

Expected: an unusable recorded response is exposure only, regardless of its stored outcome. This finding does not require resolving the separately documented “correct answer stored as a miss” exception.

Root-cause category: RC-4

**CYC12-05 — medium — OPEN: Rejected answers indirectly erase support through the review schedule**

The round-11 fix preserves support when processing a rejected row itself. Nevertheless, that row changes the review stage and due date. A later eligible delayed answer then enters the “before due” branch and inherits an old support timestamp.

This occurs both with an unknown-version record and with an ordinary revealed repeat. Tracker support falls while mastery and readiness remain unchanged. Planner support also falls through the progress report.

Evidence: `src/security_plus_engine/learning.py:122–150`; consumers at `progress.py:84`, `readiness_tracker.py:429`, `planner.py:188–189`. Readiness prefilters its learning-state input at `readiness.py:714–715`.

Reproduction:

```python
S = T - timedelta(days=45)
q, o = B["Q6502"], B["Q6960"]
base = [
    a(q, S + timedelta(days=d), f"q{d}") for d in [0, 1, 4, 11, 33]
] + [a(o, S + timedelta(days=35), "other")]
extra = a(q, S + timedelta(days=25), "extra")
led = [dict(
    record_type="exposure", item_id=q.question_id,
    timestamp=(S + timedelta(days=24)).isoformat(),
)]

for label, row in [
    ("clean", None),
    ("unverified_added", dict(extra, content_fingerprint="sha256:unknown")),
    ("revealed_repeat_added", extra),
]:
    h = base + ([] if row is None else [row])
    c = evidence.build_context(QUESTIONS, h, ledger=led, now=T)
    s = learning.learning_state(h, {q.concept_id}, T, context=c)[q.concept_id]
    m = mastery.concept_mastery(
        QUESTIONS, h, now=T, exposures=c.exposures
    )[q.concept_id]
    tr = rt.build_tracker(
        QUESTIONS, h, [], [], led, now=T, session_showings=[], matrix={}
    )
    r = readiness.readiness(
        QUESTIONS, h, [], [], {q.domain: 100}, T,
        exposure_ledger=led, session_showings=[],
    )
    print(label,
          "added_blocker", c.verdict(row).blocker if row else None,
          "final_blocker", c.verdict(base[4]).blocker,
          "strong_at", s["questions"][q.question_id]["strong_at"].isoformat(),
          "support", s["status"], s["distinct_sure_correct"],
          "mastery", m["advanced"]["level"],
          "tracker_supported", tr["concepts"][q.concept_id]["supported"],
          "readiness_supported", r["concepts_supported"])
```

Exact output:

```text
clean added_blocker None final_blocker None strong_at 2026-10-31T00:00:00+00:00 support supported 2 mastery demonstrated tracker_supported True readiness_supported 1
unverified_added added_blocker unverified_version final_blocker None strong_at 2026-10-09T00:00:00+00:00 support learning 1 mastery demonstrated tracker_supported False readiness_supported 1
revealed_repeat_added added_blocker revealed_repeat final_blocker None strong_at 2026-10-09T00:00:00+00:00 support learning 1 mastery demonstrated tracker_supported False readiness_supported 1
```

The unknown-version variant also produced:

```text
clean planner_supported 1
invalid_added planner_supported 0
```

Expected: scheduling changes may affect review timing, but must not prevent a later eligible answer from supplying its own evidence timestamp. Support must be computed consistently from accepted evidence.

Root-cause category: RC-4

**CYC12-06 — low — OPEN: Readiness’s delayed-repeat bucket still uses a different previous exposure**

Mastery uses the latest non-own exposure across the independence unit. Readiness’s `repeated_after_gap` calculation still checks only the item itself.

The report therefore counts a delayed repeat even when the unit’s key was exposed one hour earlier and the shared evidence verdict rejects the answer.

Evidence: `src/security_plus_engine/readiness.py:190–191`, `:214–215`; compare `src/security_plus_engine/mastery.py:752–753` and `evidence.py:848–861`.

Reproduction:

```python
q, b = B["Q3830"], B["Q0090"]
h = [
    a(b, T - timedelta(days=8), "old"),
    a(b, T - timedelta(hours=1), "new"),
]
led = [dict(
    record_type="exposure", item_id=q.question_id,
    timestamp=(T - timedelta(hours=2)).isoformat(),
)]
c = evidence.build_context(QUESTIONS, h, ledger=led, now=T)
stamp = evidence.utc_time(h[-1]["timestamp"])
prev = evidence.unit_previous_exposure(
    c.exposures, c.unit_index, b.question_id, stamp, evidence.own_tags(h[-1])
)
print("blocker", c.verdict(h[-1]).blocker, "unit_previous_gap", stamp - prev)
print("repeated_after_gap",
      readiness.mcq_evidence(QUESTIONS, h, T, exposures=c.exposures)
      .get("repeated_after_gap"))
```

Exact output:

```text
blocker revealed_repeat unit_previous_gap 1:00:00
repeated_after_gap {'correct': 1, 'total': 1, 'accuracy': 100.0}
```

Expected: report buckets must use the shared previous-exposure semantics. This bucket is informational; no readiness gate consumes it.

Root-cause category: RC-3

**Architecture and backward compatibility**

The round-11 architecture is improved, but **not every consumer obtains ownership, validity and previous exposure through one equivalent path**.

| Area | Audit result |
|---|---|
| Mastery delayed spacing | Original own-showing defect fixed; uses `unit_previous_exposure`. |
| Readiness first attempts | Uses shared verdict and unit rule; inherits ownership residuals above. |
| Readiness delayed-repeat bucket | Item-only parallel calculation remains, CYC12-06. |
| Mock freshness | Retains local `others()` logic plus shared `unit_mate_revealed` at `readiness.py:528–540`. |
| PBQ readiness/mock qualification | Reconstruction drops response provenance, CYC12-01. |
| Planner, tracker, progress | Shared context is present, but scheduling still changes support, CYC12-05. |
| Review queue | Scheduling remains deliberately separate; invalid/non-evidence answers can affect scheduling. |
| Adaptive selection | Shared spacing hold receives exposures; selection-only `seen_ids` and rescue-guard calculations remain. |
| Ownership normalizer | Legacy metadata and same-time payload conflicts remain incomplete, CYC12-02/03. |

The installed `status_valid` path returns directly from `_qualifies`; the chronological `_unit_answers` scan is used for the alternative stricter predicates. Thus “one chronological pass” does not describe all execution under the installed default.

Lazy legacy resolution itself works: an owner absent from a ledger-only exposure object resolves after answer records are merged:

```text
lazy_legacy_owner None A
```

Valid PBQ compatibility checks across all 77 PBQs produced:

```text
valid_response_pbq_checks [(('legacy', 'None'), 1155), (('recorded', 'None'), 1155)]
samples []
{'rule_tables': 6, 'rule_legacy_accepted': 0, 'nonrule_legacy_accepted': 142}
```

The documented rejection of order-blind legacy rule-table fingerprints remains intact. Unrecoverable reveal ownership remains exposure; CYC12-02 concerns contradictory metadata that is recoverable but insufficiently checked.

Post-history evaluation-time invariance passed:

```text
post_history_time_invariance histories 300 verdicts 19200 changed_histories 0
```

These checks evaluated evidence and first-attempt verdicts at four times after every recorded event. Mastery ageing was intentionally excluded from that invariant.

Malformed-history parsing and propagation remained fail closed:

```text
history_parser CLAUDE.md HistoryFormatError
history_parser src/security_plus_engine/data/mastery_policy_v1.json HistoryFormatError
context_propagation HistoryFormatError
web_propagation HistoryError
```

**Simulation fidelity and figures**

The adaptive simulation now calls the production showing writer, `after_answer`, answer writer with the judged timestamp, and reveal gate at `tools/mastery_validity_sim.py:549–567`. Scripted histories remain explicitly in memory, using the production reveal-row builder.

Independent replay established:

- All **36 transition rows** exactly match the committed JSON.
- All **12 complete scripted learner results** exactly match the committed JSON.
- Rendering the committed JSON reproduces `report.md` exactly.
- Bank counts reproduce: **4,499 eligible items, 2,319 planned pairs, 718 concepts**.
- Scripted transfer reproduces **2,313/2,314 intended dimensions**, with 2,344 total demonstrated pairs.

The complete adaptive replay could not run: the sandbox denies temporary-directory creation, including under `/tmp`. Therefore the committed adaptive figures and B-27 totals are **not independently remeasured here**.

The installed interim rule and named pending chains reproduced as documented:

```text
T1 rule status_valid blockers [None, 'revealed_repeat', None] last_first None
T2 rule status_valid blockers [None, 'revealed_repeat', None] last_first None
```

I have not re-reported those owner-pending behaviors as new findings.

**Policy and independence controls**

The passing checks retain two independent units, twelve-hour spacing, confidence exclusions, foundational implication, FR-01 recovery, intended advanced levels, omission neutrality and the rule-table cap.

```text
level_basis {'evidence_level': 4499}
blank_positive_mapped_subitems 0 rule_cap 0.5
```

Concrete sampling confirmed Q1733/Q1734 and Q2474/Q6502 remain grouped. Q6502/Q6960 remain separate: backup freshness versus reserved recovery capacity require different reasoning. No definite new independence defect was established.

There is no separate declining-performance trend threshold in active mastery. Regression remains the documented error/age-based `at_risk` behavior. No tested consumer claimed exam readiness.

**Historical re-verification**

“REOPENED” below identifies a demonstrated residual in the broader obligation. The original cycle-11 outputs above remain VERIFIED-FIXED.

| Prior ID | Status | Evidence |
|---|---|---|
| CYC11-01 | STILL FIXED | Own showing no longer defeats delayed spacing. |
| CYC11-02 | REOPENED | Same-time contradictory payloads, CYC12-03. |
| CYC11-03 | REOPENED | Legacy/session ownership contradictions, CYC12-02. |
| CYC11-04 | REOPENED | Mock reconstruction bypasses PBQ regrading, CYC12-01. |
| CYC11-05 | STILL FIXED | Unknown-version misses rejected. |
| CYC11-06 | REOPENED | Indirect support loss through scheduling, CYC12-05. |
| CYC10-01 | REOPENED | Contaminated first-attempt credit, CYC12-02. |
| CYC10-02 | STILL FIXED | Ownership survives expiry; time-invariance controls pass. |
| CYC10-03 | STILL FIXED | Original honest showing/reveal reproduction passes. |
| CYC10-04 | REOPENED | PBQ integrity bypass through mock reconstruction. |
| CYC10-05 | STILL FIXED | Provisional/version/concept claims remain excluded. |
| CYC10-06 | STILL FIXED | Ordered fingerprint and legacy rule-table controls pass. |
| CYC9-01 | STILL FIXED | Malformed exposure taint preserved; malformed ledger refused. |
| CYC9-02 | STILL FIXED | Impossible showing times rejected. |
| CYC9-03 | REOPENED | PBQ integrity residual, CYC12-01. |
| CYC9-04 | STILL FIXED | Unknown-version positive and negative records rejected. |
| CYC9-05 | STILL FIXED | 718/718 static intended concept sets complete. |
| CYC8-01 | REOPENED | Reveal metadata discarded during normalization, CYC12-02. |
| CYC8-02 | STILL FIXED | Intervening PBQ exposures block credit. |
| CYC8-03 | STILL FIXED | Original MCQ choice and answer-time probes rejected. |
| CYC8-04 | STILL FIXED | Installed named pairs count once. |
| CYC8-05 | STILL FIXED | Family installation does not split identical-content units. |
| CYC8-06 | STILL FIXED | Supported artifact block validates. |
| CX-1 | STILL FIXED | Concept-specific PBQ attribution retained. |
| CX-2 | STILL FIXED | Original spacing/hold and delayed-retrieval controls pass. |
| CX-3 | REOPENED | Contradictory reveal versions accepted, CYC12-02. |
| CX-4 | REOPENED | Ownership residuals suppress exposure, CYC12-02/03. |
| CX-5 | STILL FIXED | Static completeness retained. |
| CX-6 | STILL FIXED | All 4,499 eligible assessments use reviewed levels. |
| CX-7 | STILL FIXED | Original abandoned-mock exposure controls retained. |
| FA-01 | STILL FIXED | Reviewed level coverage retained. |
| FA-02 | STILL FIXED | Blank/omission/zero-task positive credit remains absent. |
| FA-03 | REOPENED | Reveal exemptions and support preservation, CYC12-02/05. |
| FA-04 | STILL FIXED | Majority-guess mocks rejected. |
| FA-05 | STILL FIXED | Hold explanations and alternative selection controls pass. |
| CDX0-01 | STILL FIXED | Omission-credit controls pass. |
| CDX0-02 | STILL FIXED | Native PBQ revealed-repeat controls pass. |
| CDX0-03 | STILL FIXED | Majority-guess rejection retained. |
| CDX0-04 | STILL FIXED | Spacing-hold explanation retained. |
| CDX0-05 | STILL FIXED | Original PBQ exposure-ledger rejection retained. |
| CDX0-06 | STILL FIXED | Revealed/stale acronym controls pass. |
| CDX0-07 | STILL FIXED | Superseded mock-version controls pass. |
| CDX0-08 | STILL FIXED | Retired PBQ exclusion retained. |
| CDX1-01..05 | STILL FIXED | Corresponding original PBQ/acronym/version/retirement controls pass. |
| CDX1-06 | STILL FIXED | Revealed corrections do not seed retention. |
| CDX1-07 | STILL FIXED | Retired evidence excluded from v2 preview. |
| CDX1-08 | STILL FIXED | Revision checked at showing time. |
| CDX1-09 | STILL FIXED | Exact duplicate copies count once; contradictory payloads are CYC12-03. |
| CDX2-01..03 | STILL FIXED | Stale seeds, v2 corrections and planner exposure controls pass. |
| CDX3-01 | REOPENED | Displayed support still changes through rejected rows, CYC12-05. |
| CDX3-02 | STILL FIXED | Required context/external-exposure wiring retained. |
| CDX4-01 | STILL FIXED | Unknown IDs rejected. |
| CDX4-02 | STILL FIXED | Malformed-file parsing and propagation remain fail closed. |
| CDX5-01 | STILL FIXED | Shown fingerprint survives mock submission. |

Cycle-7 through cycle-10 original Python blocks were also rerun. Earlier CDX/CX/FA rows were checked through the regression selection, targeted probes and source inspection; persistence fixtures were limited by the sandbox.

**Test results**

| Run | Exact result |
|---|---|
| Initial broad selection | `Ran 493 tests in 49.928s` — `FAILED (failures=2, errors=221, skipped=3)` |
| First fixture-filtered selection | `Ran 344 tests in 92.200s` — `FAILED (errors=52, skipped=1)` |
| After redirecting captured default session paths in memory | `Ran 344 tests in 117.362s` — `FAILED (errors=2, skipped=1)` |
| Final compatible core selection | `Ran 342 tests in 128.404s` — `OK (skipped=1)` |
| Mastery validity and attainability selection | `Ran 23 tests in 311.858s` — `OK` |

The initial failures/errors arose from denied temporary-file fixtures or the audit guard denying `data/user/` access. The final core selection excluded 112 fixture-dependent cases/helpers. Its remaining skip was optional Streamlit. Production persistence, full web/browser tests and adaptive report replay were not verified in this sandbox.

| Finding | Severity | Status |
|---|---|---|
| CYC12-01 — Mock PBQ reconstruction bypasses regrading | medium | OPEN |
| CYC12-02 — Reveal ownership drops version/session contradictions | medium | OPEN |
| CYC12-03 — Conflicting same-time payloads evade ID validation | medium | OPEN |
| CYC12-04 — Malformed misses become negative evidence | medium | OPEN |
| CYC12-05 — Rejected answers indirectly erase support | medium | OPEN |
| CYC12-06 — Delayed-repeat bucket uses different exposure semantics | low | OPEN |

**Overall verdict: FAIL**