All four original MODES1 reproductions are **VERIFIED-FIXED**. This audit found two new medium defects and one low defect.

No files were modified, `data/user/` was not read, and no git write commands were run.

The probes used:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-modes2-nonexistent python3 -
```

### Original reproduction results

I reran the Python reproductions from `docs/completion/codex/modes1-result.md`. The only necessary harness extension was connecting the new exposure writer and reader to the same in-memory ledger. The original harness otherwise attempts a prohibited filesystem write.

| Finding | Status | Observed repair |
|---|---|---|
| MODES1-01 | VERIFIED-FIXED | Unanswered review exposure blocks the next positive repeat |
| MODES1-02 | VERIFIED-FIXED | Revised content rejected before recording |
| MODES1-03 | VERIFIED-FIXED | Saved held and retired items return `dropped` |
| MODES1-04 | VERIFIED-FIXED | Original corrupt counter, response and metadata rejected before recording |

Exact output, including the additional quiz-corruption checks that the original sequential exception now prevents reaching:

```text
REPRO 1
01 unanswered key revealed: True True
01 revealed item selected as unseen: False
01 repeat evidence blocker: revealed_repeat
history rows: 1
REPRO 2
SessionError: Q0001 was revised after it was shown, so this answer was not graded or recorded; the item is skipped.
history rows: 0
REPRO 3
03 saved item is now held: True
03 sequential resume kind: dropped
03 saved item is now eligible: False
03 sequential resume kind after retirement: dropped
history rows: 1
REPRO 4
SessionError: Saved Sequential Learning progress for '1.1' is malformed (invalid answered); the file /tmp/spe-modes2-nonexistent/sequential_progress.json was left untouched.
history rows: 0
04 quiz response: SessionError: The saved Custom Quiz session cannot be resumed (response 1: not a response). The file /tmp/spe-modes2-nonexistent/test_sessions.json was left untouched; discard it to start again.
04 quiz metadata: SessionError: The saved Custom Quiz session cannot be resumed (item 1: missing objective_id/concept_id). The file /tmp/spe-modes2-nonexistent/test_sessions.json was left untouched; discard it to start again.
04 additional history rows: 0
```

### New findings

The following reproductions reuse the original audit’s `memory` helper, preserving real selection, scoring and attempt-writing logic. This shared prelude loads that helper without creating files:

```python
import re
from pathlib import Path

source = Path(
    "docs/completion/codex/modes1-result.md"
).read_text()
exec(re.findall(r"```python\n(.*?)```", source, re.S)[0])
```

**MODES2-01 — medium — OPEN: Failed exposure writes permanently lose the completed session’s exposure trail**

Finishing commits `status="completed"` before writing exposure rows. If the ledger write fails, retrying finish skips exposure generation because the session is already completed. Reopening the page also displays completed results directly.

After the ledger becomes writable again, unanswered revealed items can therefore be selected as unseen and supply immediate positive evidence.

Evidence:

- [test_sessions.py:504](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:504): terminal status is persisted before `_exposure_rows`.
- [test_sessions.py:508](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:508): retries skip exposure generation.
- [web_app.py:1238](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1238): completed sessions go directly to results.
- [web_app.py:1379](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1379): results render answer review.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    ledger = []
    s.enter_context(patch.object(
        ws, "read_exposure_ledger",
        side_effect=lambda *a, **k: deepcopy(ledger)))

    def save(new, *a, **k):
        ledger.extend(deepcopy(new))
        return len(new)

    writer = s.enter_context(patch.object(
        evidence, "record_exposures",
        side_effect=ws.HistoryError("synthetic ledger failure")))

    q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
    s.enter_context(patch.object(engine, "QUESTIONS", [q]))
    state = ts.start_session(ts.build_session(
        {"objectives": [q.objective_id]}, 1, seed=1))

    try:
        ts.finish_session(state["mode"], state["session_id"])
    except ws.HistoryError as e:
        print("finish error:", e)

    print("persisted status:",
          ts.load_session(state["mode"])["status"])

    writer.side_effect = save
    state = ts.finish_session(state["mode"], state["session_id"])
    print("retry ledger rows:", len(ledger))
    print("review reveals key:",
          ts.score_session(state)["review"][0]["correct_answer"]
          == q.correct_answer)

    again = ts.start_session(ts.build_session(
        {"objectives": [q.objective_id]}, 1, seed=1))
    print("next session unseen:", again["items"][0]["unseen"])
    ts.answer_mcq(again, 0, q.correct_answer, "sure")
    print("positive evidence blocker:",
          ws.evidence_context(rows).verdict(rows[0]).blocker)
```

Exact output:

```text
finish error: synthetic ledger failure
persisted status: completed
retry ledger rows: 0
review reveals key: True
next session unseen: True
positive evidence blocker: None
```

Expected: retain recoverable pending exposures and retry them idempotently before displaying review or treating the terminal transition as complete. Apply the same recovery principle to abandon, replacement and Sequential drop/restart, which also separate state mutation from ledger writing.

**MODES2-02 — medium — OPEN: Answer review silently regrades saved answers against revised content**

Submission now correctly rejects changed content. However, results reconstruct the prompt, options, key and correctness from the current bank while aggregate accuracy uses the saved response’s correctness.

An answer recorded correctly can consequently appear wrong in the review while the result still reports 100%. Completed sessions remain affected whenever their content changes.

Evidence:

- [test_sessions.py:762](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:762): obtains the current question.
- [test_sessions.py:771](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:771): builds review using the current question/key.
- [test_sessions.py:778](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:778): aggregate score uses saved correctness.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
    s.enter_context(patch.object(engine, "QUESTIONS", [q]))

    state = ts.start_session(ts.build_session(
        {"objectives": [q.objective_id]}, 1, seed=1))
    state, _, _ = ts.answer_mcq(
        state, 0, q.correct_answer, "sure")

    revised = replace(
        q, correct_answer=q.correct_answer % len(q.options) + 1)
    engine.QUESTIONS = [revised]
    result = ts.score_session(state)

    print("stored answer correct:",
          state["responses"]["0"]["correct"])
    print("overall accuracy:", result["overall"]["accuracy"])
    print("review answer correct:", result["review"][0]["correct"])
    print("review uses revised key:",
          result["review"][0]["correct_answer"]
          == revised.correct_answer)
```

Exact output:

```text
stored answer correct: True
overall accuracy: 100.0
review answer correct: False
review uses revised key: True
```

Expected: review the version actually answered, or explicitly identify a version mismatch and withhold historical regrading. The displayed verdict and aggregate score must agree about which content version they describe.

This finding concerns result integrity; the reproduction does not establish new mastery credit.

**MODES2-03 — low — OPEN: Malformed item types crash validation instead of producing a safe session error**

The repaired validator performs set membership before checking that `kind` is a string. A valid JSON value such as `"kind": []` causes `TypeError`, escaping the UI’s `SessionError` handling.

History remains untouched in this reproduction, so this is a recoverability defect rather than demonstrated data loss.

Evidence:

- [test_sessions.py:357](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:357): unguarded set membership.
- [test_sessions.py:394](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:394): the status check has the same issue.
- [test_sessions.py:376](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:376): malformed confidence can similarly reach dictionary membership.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    state = ts.start_session(ts.build_session("all", 1, seed=1))
    docs["sessions"]["sessions"][state["mode"]]["items"][0]["kind"] = []

    try:
        ts.load_session(state["mode"])
    except Exception as e:
        print("corrupt kind:", type(e).__name__ + ":", e)
    print("history rows:", len(rows))
```

Exact output:

```text
corrupt kind: TypeError: unhashable type: 'list'
history rows: 0
```

Expected: reject arbitrary malformed JSON field types with `SessionError`, leave saved data unchanged, and display the recovery message.

### Seven-mode assessment

| Mode | Assessment |
|---|---|
| Sequential Learning | Reviewed-level selection, official order, remediation and resume checks inspected. Original held/retired resume reproductions pass. Exposure-write recovery remains vulnerable. |
| Objective Test | Scope/filtering and selection tests pass. Affected by the new findings above. |
| Domain Test | Objective spreading test passes; domain/objective breakdown implementation inspected. Shares fixed-form defects. |
| Mixed Practice | Balanced and published exam-weighted quota tests pass. Shares fixed-form defects. |
| Adaptive Mastery | Existing engine retained; explicit spacing-hold explanation inspected. No additional defect established. |
| Full Mock Exam | 90-item default, profile duration, navigation, flags, deferred reveal and scoring disclaimer inspected. Two shown-version regressions pass. Browser behavior was not independently executed. |
| Custom Quiz | Scope union, PBQ inclusion, difficulty filtering, uniqueness and seeded selection tests pass. Shares fixed-form defects. |

The inspected paths continue to use the existing attempt writers. No new direct mastery-evidence writer was found. Eligibility filters exclude retired/unreviewed content; the original revealed-repeat and revision reproductions now behave conservatively. Atomic replacement, locking and `preserve_mode=True` are present, but filesystem permission and concurrency behavior could not be independently exercised without writes.

### Tests and test quality

The tests contain meaningful assertions for selection, quotas, explanations, progression, persistence and the four original repairs. The repair suite explicitly checks exposure blockers, revision rejection and unchanged corrupt files. However, it omits ledger-write failure recovery, revisions between answering and review, and unhashable JSON field values.

Exact executed results:

| Run | Result |
|---|---|
| 13 compatible `test_test_sessions.py` tests; temporary-directory setup replaced with nonexistent paths, assertions unchanged | `Ran 13 tests in 1.332s` — `OK` |
| Three evidence-context scan tests, two mock shown-version regressions, and `test_web_modes` | `Ran 18 tests in 1.482s` — `OK (skipped=13)` |

The initial 16-test subset produced:

```text
Ran 16 tests in 1.548s

FAILED (errors=3)
```

Those three cases require session or history writes and were excluded from the successful rerun. These were sandbox incompatibilities, not established product failures.

All 13 web tests skipped because Streamlit is absent from the system interpreter. The real-file repair suite, persistence/concurrency tests and Playwright tests were inspected but not executed under the no-file-modification constraint.

| Finding | Severity | Status |
|---|---|---|
| MODES1-01..04 | medium | VERIFIED-FIXED for the original reproductions |
| MODES2-01 | medium | OPEN — exposure writes cannot recover after terminal-state commit |
| MODES2-02 | medium | OPEN — revised-bank review contradicts saved scoring |
| MODES2-03 | low | OPEN — malformed types escape validation |

**Overall verdict: FAIL**