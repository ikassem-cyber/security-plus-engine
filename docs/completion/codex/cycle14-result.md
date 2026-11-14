Snapshot audited: **`snap-c14-20261111`**.

**Five medium findings and one low finding remain OPEN.** All 1,637 manifest entries match. No files were modified, no Git writes occurred, and `data/user/` was not read.

I read `CLAUDE.md` and the requested specifications, investigations, repair notes, tests and measurement tools. Persistence-dependent tests used an in-memory filesystem adapter; filesystem locking, durability and real Streamlit execution were not verified.

The original cycle-13 reproduction blocks were executed first. Their decisive outputs are now:

| Probe | Result | Exact decisive output |
|---|---|---|
| CYC13-01 | **VERIFIED-FIXED** | `context OK`; `readiness OK`; `learning_state OK`; `pbq shown_at OK {}`; `pbq mode OK {}` |
| CYC13-02 | **VERIFIED-FIXED** | `duplicate blockers ['inconsistent_record', 'inconsistent_record'] scheduled False due []` |
| CYC13-02, invalid showing | **VERIFIED-FIXED** | `invalid_shown blockers ['invalid_shown_time'] scheduled False due []` |
| CYC13-03 | **VERIFIED-FIXED** | Both orders: `support learning distinct 1`; `concepts_supported 0` |
| CYC13-04 | **VERIFIED-FIXED** | Both orders: `targets ['revealed_repeat', 'revealed_repeat'] understanding emerging` |
| CYC13-05, graded edit | **VERIFIED-FIXED** | `old_answer_blocker unverified_version advanced emerging` |
| CYC13-05, display edit | **VERIFIED-FIXED** | Integrity reports the undocumented display transition; `old_answer_blocker None advanced demonstrated` |

The study-mode writer reproductions and investigation variants produced:

```text
MODES12-01 full native 3 qualifying True rejected []
MODES12-01 partial native 3 qualifying True rejected []
MODES12-01 blank native 0 qualifying True rejected []

MODES12-02 legacy False review None sibling None first None
MODES12-02 legacy True review None sibling None first None

MODES12-03 2 True status inconsistent_record schedule 0 due []
MODES12-03 2 False status superseded_version schedule 1 due ['Q3283']
MODES12-03 1 False status inconsistent_record schedule 0 due []

OQ1 own_key 3 current_key 2 answer 3 stored True status superseded_version rejected [] scheduled True support learning
OQ1 own_key 3 current_key 2 answer 2 stored False status superseded_version rejected [] scheduled True support learning

N1 practice_attempts 4 4 rejected 1 0

N2 control rejected [] sibling None first None
N2 rejected rejected ['inconsistent_record'] sibling None first None
N2 bare rejected [] sibling None first None

N3 mode honest_first rejected ['inconsistent_record', 'malformed_field'] by_pbq {}
N3 mode bad_first rejected ['malformed_field', 'inconsistent_record'] by_pbq {}
N3 mode honest_only rejected [] by_pbq {'PBQ-0002': 100.0}
N3 score honest_first rejected ['inconsistent_record', 'inconsistent_record'] by_pbq {}
N3 score bad_first rejected ['inconsistent_record', 'inconsistent_record'] by_pbq {}
N3 score honest_only rejected [] by_pbq {'PBQ-0002': 100.0}

investigation_crash session_id ['x'] reason malformed_field errors []
investigation_crash attempt_id {} reason malformed_field errors []
investigation_crash attempt_id ['x'] reason malformed_field errors []
```

**MODES12-01/02/03 and N1/N2/N3 are VERIFIED-FIXED for these reproductions.** Under OQ-1, MODES12-03’s original contradictory answer/outcome pairs must remain rejected. The synthetic moving-key control above confirms that honest historical outcomes are checked against their original key and remain schedulable.

The original external MODES12 AppTest scripts and investigation fuzz scripts are absent from this snapshot. I reproduced their published scenarios through production scoring/record builders and targeted probes. The repository’s three real-page tests were skipped because Streamlit is unavailable.

The following shared setup supports my new reproductions. It runs entirely in memory with:

```bash
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-c14-nonexistent python3 -B -
```

```python
import copy
from datetime import datetime, timedelta, timezone
from security_plus_engine.main import QUESTIONS
from security_plus_engine import (
    evidence as e, history, mastery, readiness, mock_exam, pbq,
)
from tests.round14_support import solution_responses

B = {q.question_id: q for q in QUESTIONS}
P = {p["pbq_id"]: p for p in pbq.load_pbqs()}
T = datetime(2026, 11, 12, tzinfo=timezone.utc)
W = {"1.0": 12, "2.0": 22, "3.0": 18, "4.0": 28, "5.0": 20}

def answer(q, t, aid):
    z = history.create_attempt_record(
        q, q.correct_answer, True, "sure",
        timestamp=t.isoformat(), extras={"session_id": "S"})
    return dict(z, attempt_id=aid)

def reveal(q, t, aid):
    return dict(
        record_type="exposure", item_id=q.question_id,
        timestamp=t.isoformat(), context="reveal_adaptive_session",
        reveal_kind="immediate", attempt_id=aid, sitting="S",
        content_fingerprint=e.content_fingerprint(q))

def sit(skip=False, zero=False):
    profile = mock_exam.load_profile()
    form = mock_exam.assemble_form(
        QUESTIONS, list(P.values()), [], [], profile, seed=7)
    start = T - timedelta(days=1)
    s = mock_exam.MockExamSession(form, start)
    skipped = None
    for i, it in enumerate(form["items"]):
        s.go(i)
        if skip and skipped is None and it["kind"] == "mcq":
            skipped = it["id"]
            continue
        response = B[it["id"]].correct_answer if it["kind"] == "mcq" else (
            {t["task_id"]: "WRONG" for t in P[it["id"]]["tasks"]}
            if zero else solution_responses(P[it["id"]]))
        s.answer(response, start + timedelta(seconds=30 * (i + 1)), "sure")
    s.submit(start + timedelta(minutes=80))
    result = mock_exam.score_session(s, B, P, profile)
    rec, natives = mock_exam.mock_record(result), []
    for row in result["items"]:
        if row["kind"] == "pbq" and row["answered"]:
            n = pbq.create_pbq_attempt(
                P[row["id"]], row["result"], "sure", "mock_exam",
                timestamp=s.submitted_at.isoformat(),
                responses=s.responses[row["index"]])
            n.update(
                attempt_id=f"mock-{rec['started_at']}-{row['id']}",
                shown_at=rec["started_at"],
                content_fingerprint=row["content_fingerprint"])
            natives.append(n)
    return rec, natives

def judge_mock(rec, natives):
    return readiness.readiness(
        QUESTIONS, [], natives, [rec], W, T,
        session_showings=[])["mock_exams"]["results"][0]
```

**CYC14-01 — medium — OPEN: An honest mock with one unanswered MCQ is rejected as inconsistent**

`mock_exam.score_session` legitimately writes an unanswered MCQ as `answered=False`, `correct=False`, `chosen=None`, zero points. Readiness converts that item into an answer record and applies the ordinary usable-answer requirement. A 99.0% mock consequently fails qualification.

Evidence: `src/security_plus_engine/mock_exam.py:183`, `:186`; `src/security_plus_engine/readiness.py:483`, `:489`, `:495`; `src/security_plus_engine/evidence.py:764`.

Reachability: production  
Root-cause category: RX-1

Production writer: `mock_exam.mock_record` at `src/security_plus_engine/mock_exam.py:255`, persisted by the Mock Exam page at `src/security_plus_engine/web_app.py:1008`. The page also automatically submits incomplete exams at `:989`.

Reproduction:

```python
for skip in (False, True):
    rec, natives = sit(skip=skip)
    out = judge_mock(rec, natives)
    print("skip", skip, "percent", out["percent"],
          "qualifying", out["qualifying"], "rejected", out["rejected"])
```

Exact output:

```text
skip False percent 100.0 qualifying True rejected []
skip True percent 99.0 qualifying False rejected ['item_inconsistent_record']
```

Expected: a legitimate unanswered MCQ contributes zero points and does not make the mock internally inconsistent. Qualification should then follow the remaining mock requirements.

**CYC14-02 — medium — OPEN: Same-item exposure exclusion ignores failed ownership checks and grants mastery**

`owner_of` correctly rejects a reveal’s contradictory fingerprint or session. However, `previous_exposure` and `_other_between` exclude matching tags directly, without checking that ownership decision. A reveal that owns nothing can therefore disappear from the target answer’s exposure history.

Evidence: `src/security_plus_engine/evidence.py:1209`, `:1214`, `:935`, `:1478`; tag construction at `:963`.

Reachability: hand-edited/imported  
Root-cause category: R3-1

Reproduction:

```python
q, other = B["Q3283"], B["Q6506"]
t = T - timedelta(days=1)
h = [answer(other, T - timedelta(days=3), "O"), answer(q, t, "A")]

for label, aid, extra in [
    ("control", "FOREIGN", {}),
    ("bad_fp", "A", {"content_fingerprint": "sha256:bad"}),
    ("bad_session", "A", {"session_id": "WRONG"}),
]:
    led = reveal(q, t - timedelta(minutes=1), aid)
    led.update(extra)
    c = e.build_context(QUESTIONS, h, ledger=[led], now=T)
    x = e.utc_time(led["timestamp"])
    tag = next(tag for y, tag in c.exposures.tagged[q.question_id] if y == x)
    level = mastery.concept_mastery(
        QUESTIONS, h, now=T, pbqs=[], exposures=c.exposures
    )[q.concept_id]["advanced"]["level"]
    print(label, "owner", e.owner_of(c.exposures, q.question_id, tag, x),
          "evidence", c.verdict(h[-1]).blocker,
          "first", c.verdict(h[-1], use="first_attempt").blocker,
          "advanced", level)
```

Exact output:

```text
control owner None evidence revealed_repeat first prior_exposure advanced emerging
bad_fp owner None evidence None first None advanced demonstrated
bad_session owner None evidence None first None advanced demonstrated
```

Expected: a failed ownership link leaves an unowned exposure. Both contradictory variants must block the positive answer and first-attempt credit, matching the control.

**CYC14-03 — medium — OPEN: A list-valued mock item ID crashes readiness and tracker**

Mock items do not pass through the accepted-row schema. `collect_exposures` accepts a list containing a string ID as a tainted exposure, after which readiness performs set membership using the raw list.

Evidence: `src/security_plus_engine/evidence.py:2166`, `:2275`; `src/security_plus_engine/readiness.py:570`, `:575`.

Reachability: hand-edited/imported  
Root-cause category: R3-2

Reproduction:

```python
rec, natives = sit()
bad = copy.deepcopy(rec)
bad["items"][0]["id"] = [bad["items"][0]["id"]]
try:
    judge_mock(bad, natives)
except Exception as ex:
    print(type(ex).__name__, str(ex))
```

Exact output:

```text
TypeError unhashable type: 'list'
```

The repository’s own fuzz generator also reaches this defect on a fresh seed. I evaluated case 54 from `fuzz_cases(20261112, 55)` against all 15 registered consumers:

```text
seed 20261112 case 54 calls 15 unhandled [('readiness', 'TypeError', "unhashable type: 'list'"), ('tracker', 'TypeError', "unhashable type: 'list'")]
```

Expected: quarantine or controlled `HistoryFormatError`, with no unhandled exception.

**CYC14-04 — medium — OPEN: Early rejection of a missing item ID bypasses identity-group closure**

`accept_rows` removes rows with missing, empty or non-string item IDs before constructing identity groups. Such a row can still carry an existing valid attempt ID. The contradictory group’s surviving member remains accepted, schedulable and mastery-bearing.

Evidence: `src/security_plus_engine/evidence.py:425`, `:428`, `:443`, `:456`.

Reachability: hand-edited/imported  
Root-cause category: R3-4

Reproduction, using `h` and `q` from CYC14-02:

```python
for item in (None, [], ""):
    bad = dict(h[-1], question_id=item)
    c = e.build_context(QUESTIONS, h + [bad], now=T)
    level = mastery.concept_mastery(
        QUESTIONS, h + [bad], now=T, pbqs=[]
    )[q.concept_id]["advanced"]["level"]
    print("item", repr(item),
          "accepted", [a["attempt_id"] for a in c.accepted_study],
          "rejected", [a["reason"] for a in c.rejected],
          "target", c.verdict(h[-1]).blocker, "advanced", level)
```

Exact output:

```text
item None accepted ['O', 'A'] rejected ['malformed_field'] target None advanced demonstrated
item [] accepted ['O', 'A'] rejected ['malformed_field'] target None advanced demonstrated
item '' accepted ['O', 'A'] rejected ['malformed_field'] target None advanced demonstrated
```

Expected: every row sharing attempt identity `A` belongs to the contradictory group. The original `A` must also be rejected, leaving Advanced `emerging` and no schedule from that group.

**CYC14-05 — medium — OPEN: Answered zero-score mock PBQs bypass the native-record requirement**

`mock_pbq_problems` requires a native PBQ row only when mock points are positive. An item explicitly marked answered can therefore qualify without its authoritative response record whenever its stored points are zero.

Evidence: `src/security_plus_engine/evidence.py:2024`, `:2025`; consumption at `src/security_plus_engine/readiness.py:501`.

Reachability: hand-edited/imported  
Root-cause category: R3-6

Reproduction:

```python
rec, natives = sit(zero=True)
print("PBQs", [(a["answered"], a["points"])
               for a in rec["items"] if a["kind"] == "pbq"])
for label, rows in [("native_present", natives), ("native_missing", [])]:
    out = judge_mock(rec, rows)
    print(label, "qualifying", out["qualifying"], "rejected", out["rejected"])
```

Exact output:

```text
PBQs [(True, 0.0), (True, 0.0), (True, 0.0)]
native_present qualifying True rejected []
native_missing qualifying True rejected []
```

Expected under Q7: an answered PBQ without an accepted native response record is `item_pbq_unverifiable`, regardless of its claimed score. A genuinely unanswered, zero-point PBQ remains a separate legitimate case.

**CYC14-06 — low — OPEN: The round-14 report understates reproduced rejection totals**

The prose’s new-tree rejection totals disagree with both the committed machine-readable result and an independent replay of every stored corpus history.

Evidence: `docs/completion/mastery-repair/round14-verdict-diff.md:48`, `:49`.

Reachability: policy  
Root-cause category: NEW

Reproduction:

```python
import json
from pathlib import Path
from collections import Counter

j = json.loads(Path(
    "docs/completion/mastery-repair/round14-verdict-diff.json").read_text())
for side in ("old", "new"):
    counts = Counter()
    for x in j["contexts"].values():
        counts.update(x[side + "_rejected"])
    print(side, dict(counts))
```

Exact output:

```text
old {'inconsistent_record': 1159, 'malformed_field': 51, 'invalid_shown_time': 12}
new {'inconsistent_record': 2038, 'malformed_field': 379, 'no_timestamp': 13, 'unverified_version': 21}
```

The prose reports **1,218**, rather than **2,038**, inconsistent records and **373**, rather than **379**, malformed fields.

Expected: the report’s measurement totals match its stored result and replay.

The owner-decision audit yields:

| Requirement | Result |
|---|---|
| Q1 — validation, quarantine, raw diagnostics | Eager study/PBQ quarantine works for the original probes. Incomplete across mock records and identity groups: CYC14-01/03/04. |
| Q2 — rejected rows never schedule | Original scheduling bypass fixed. CYC14-04 leaves a member accepted when identity closure requires rejection. |
| Q3 — support independent of scheduling | Latest accepted-answer replay and original counterexamples pass. Upstream eligibility remains incomplete. |
| Q4 — bounded own-answer exemption | Same-sitting, next-answer, TTL and reopened-results controls pass. CYC14-02 bypasses ownership through same-item tag exclusion. |
| Q5 — answer authoritative; contradictions rejected | Both contradiction directions pass. The answer requirement is over-applied to legitimate unanswered mock items, CYC14-01. |
| Q6 — exact legacy answer reference | Exact-reference and index-only controls pass; stripped honest corpus histories have no rejected rows. |
| Q7 — native PBQ authority | Scale derivation fixed; reconstruction/tie-break removed. Zero-score exception remains, CYC14-05. |
| Q8 — reachability × impact | Applied to every finding above. |
| Q9 — baseline/revision integrity | Original unrecorded edits fail integrity; documented transitions pass. All 30 revision-key records independently recompute correctly. |
| OQ-1 — historical version practice | Genuine old-version and synthetic moving-key controls pass: historical scheduling, no current mastery credit, original fields retained. |
| OQ-2 — practice excludes rejected rows | Targeted progress/tracker neutrality passes; rejected counts are separate. |
| Stored-wrong-answer rule | Both directions reject, with no credit or penalty and raw records retained diagnostically. |

The architecture is substantially improved, but it does **not** establish the claimed single validated consumer boundary:

- Study/PBQ acceptance is centralized and canonicalized.
- Mock records and mock items remain raw inputs to readiness; CYC14-03 demonstrates an unchecked field read.
- Ownership is validated by `owner_of`, but same-item previous-exposure helpers independently discard tags. CYC14-02 demonstrates disagreement inside the shared module.
- Identity grouping is transitive once rows enter the candidate set; the early item-ID filter defeats that closure.
- The executed permutation and evaluation-time controls pass. This does not prove invariance over arbitrary mock histories.

The test protections remain narrower than their names suggest:

| Protection | Audit result |
|---|---|
| P1–P7 | All ten property tests pass. P1’s schema sensitivity covers MCQ rows; P5 reuses production ownership/exemption helpers in its oracle. |
| Round-14 totality | Recorded 140-case/2,100-call test passes. Fresh seed `20261112`, case 54, crashes two registered consumers. |
| Neutrality/order | The reference is built from production `accepted_*` decisions. An omitted acceptance rule can affect both sides and pass. |
| Consumer registry | Broader than round 13, but does not enumerate every entry point: the calendar `planner`, `mastery_v2`, and adaptive post-answer paths are absent as standalone consumers. |
| Mock monotonicity | Covers full/partial/blank **PBQs** while all MCQs are answered. It misses CYC14-01. |
| Honest-acceptance registry | Checks that named tests exist; it does not establish that each named test exercises its associated rule. |
| B4 field guard | Checks field-name membership, not validation-before-read or ownership dataflow. Mock item `id` is outside its sampled study/PBQ writer-field set. |
| Existing-test changes | The documented changes align with the owner decisions. A complete old/new test diff cannot be certified because the pre-repair source/test tree is absent. The large-history test still collapses 10,000 copies into a tiny accepted history. |

I tested the registry’s sensitivity by removing only the PBQ `regrade` schema row in memory and running its registered rejection test plus registry meta-test:

```python
with patch.object(evidence, "PBQ_SCHEMA", tuple(
        x for x in evidence.PBQ_SCHEMA if x[0] != "regrade")):
    unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([
        t.RejectionRuleRegistryTests(
            "test_every_rule_has_a_rejection_and_an_acceptance_test"),
        t.NeutralityTests("test_pbq_rejected_rows_are_neutral"),
    ]))
```

Exact result:

```text
Ran 2 tests in 13.612s

OK
```

This shows a plausible regression passes those two advertised protections; it does not claim the entire regression suite would pass.

Compatibility and measurement checks produced:

```text
manifest OK 1637 excluded 0 bad []
revision_rows 30 recomputed_field_mismatches []

corpus_histories 175 context_measurement_mismatches 0
rejections {'inconsistent_record': 2038, 'malformed_field': 379, 'no_timestamp': 13, 'unverified_version': 21}
consumer_errors 18 honest_rejections []
mismatch_sample []

corpus_error_classes {'EXC MalformedExposure': 18}
error_histories ['fuzz_052_mock_items', 'fuzz_075_mock_items', 'fuzz_089_led_record_type']
```

All 18 recorded corpus errors are controlled malformed-exposure refusals. No stored honest web/CLI corpus history has a rejected record. Its coverage omits the legitimate unanswered-MCQ case.

The committed JSON contains 175 histories and 172 changed histories. Those arithmetic totals reproduce. The old source tree, raw old/new consumer dumps and 48 Adaptive histories are absent, so the full old-versus-new output comparison and 48-run replay remain **not independently reproducible from this snapshot**.

Exact completed test results:

| Run | Result |
|---|---|
| Round 12a, round 13, P1–P7, round 14, web-round-14 selection; in-memory persistence adapter | `Ran 89 tests in 500.195s` — `OK (skipped=3)` |
| Historical regression selection | `Ran 192 tests in 95.839s` — `FAILED (failures=2, errors=2, expected failures=2)` |
| Four historical adapter-dependent cases rerun after adding in-memory `stat`, rename and copy behavior | `Ran 4 tests in 0.330s` — `OK` |
| Original N2/N3 regression cases | `Ran 2 tests in 1.679s` — `OK` |
| PBQ-regrade-removal sensitivity experiment | `Ran 2 tests in 13.612s` — `OK` |

The four initial historical failures were adapter limitations, not demonstrated engine defects. The original CLI interception probe also needed its obsolete `{}` writer return replaced with a saved `attempt_id`; the adapted result was:

```text
cli_exit 0 writer_calls 1 responses_passed True
```

Historical status below distinguishes fixed original probes from reopened guarantees. **REOPENED** denotes a demonstrated residual above, even where the original exact reproduction now passes.

| Prior IDs | Status | Evidence |
|---|---|---|
| CYC13-01 | **REOPENED** | Original crashes fixed; raw mock item crash remains, CYC14-03. |
| CYC13-02 | **STILL FIXED** | Original rejected-row schedule/due probes pass. |
| CYC13-03 | **REOPENED** | Missing-item rows bypass identity closure, CYC14-04. |
| CYC13-04, CYC13-05 | **STILL FIXED** | Metadata order and revision-transition probes pass. |
| MODES12-01..03 | **STILL FIXED** | Original scale, Spaced Review and historical-key mechanisms pass. |
| CYC12-01 | **REOPENED** | Answered zero-score PBQ can qualify without its native record, CYC14-05. |
| CYC12-02 | **REOPENED** | Contradictory ownership ignored by same-item checks, CYC14-02. |
| CYC12-03 | **REOPENED** | Incomplete identity grouping, CYC14-04. |
| CYC12-04..06 | **STILL FIXED** | Malformed misses, support separation and unit previous-exposure controls pass. |
| CYC11-01, CYC11-04..06 | **STILL FIXED** | Original spacing, regrading, unknown-version and support probes pass. |
| CYC11-02 | **REOPENED** | Same-identity malformed row leaves another member accepted, CYC14-04. |
| CYC11-03 | **REOPENED** | Ownership contradiction still permits credit, CYC14-02. |
| CYC10-01..06 | **STILL FIXED** | Original family freshness, TTL, showing, score and fingerprint controls pass. |
| CYC9-01 | **REOPENED** | Malformed exposure-bearing mock ID reaches an unsafe consumer, CYC14-03. |
| CYC9-02..05 | **STILL FIXED** | Original showing-time, score, version and static-completeness probes pass. |
| CYC8-01 | **REOPENED** | Unowned exposure can still be excluded from readiness, CYC14-02. |
| CYC8-02..06 | **STILL FIXED** | Original intervention, mock contradiction, family and artifact controls pass. |
| CX-1, CX-2, CX-3 | **STILL FIXED** | PBQ attribution, spacing and version controls pass. |
| CX-4 | **REOPENED** | Exposure excluded despite failed ownership, CYC14-02. |
| CX-5..CX-7 | **STILL FIXED** | Targeted coverage, reviewed-level and exposure-writer controls pass. |
| FA-01, FA-02, FA-04, FA-05 | **STILL FIXED** | Level, omission, guess and hold controls pass. |
| FA-03 | **REOPENED** | Revealed same-item answer earns unsupported mastery, CYC14-02. |
| CDX0-01..08 | **STILL FIXED** | Original eligibility, omission, PBQ, acronym, guess, version and retirement mechanisms pass targeted controls. |
| CDX1-01..09 | **STILL FIXED** | Original eligibility, retention, showing-time and exact-copy mechanisms pass targeted controls. |
| CDX2-01..03 | **STILL FIXED** | Retention-window, v2 correction and planner exposure controls pass. |
| CDX3-01..02 | **STILL FIXED** | Required context wiring retained; new defects are within shared validation/ownership. |
| CDX4-01..02 | **STILL FIXED** | Unknown-item and original malformed-file fail-closed controls pass. |
| CDX5-01 | **STILL FIXED** | Shown fingerprint survives mock submission. |

B-27/B-28 remain expected failures under `EXEMPTION_RULE="status_valid"`. C2, C9, Option B and MODES8-01 remain documented owner-pending items; none is re-reported as a new finding. The C9 boundary probe still gives:

```text
seven_days_plus_seconds 0 ['revealed_repeat', 'revealed_repeat'] none
seven_days_plus_seconds 2 [None, None] demonstrated
```

| Finding | Severity | Reachability | Status |
|---|---|---|---|
| CYC14-01 — Honest unanswered MCQ rejects mock | medium | production | OPEN |
| CYC14-02 — Failed ownership still excludes exposure | medium | hand-edited/imported | OPEN |
| CYC14-03 — Malformed mock ID crashes consumers | medium | hand-edited/imported | OPEN |
| CYC14-04 — Early filtering defeats identity closure | medium | hand-edited/imported | OPEN |
| CYC14-05 — Zero-score PBQ bypasses native requirement | medium | hand-edited/imported | OPEN |
| CYC14-06 — Published rejection totals disagree with replay | low | policy | OPEN |

**Overall verdict: FAIL**