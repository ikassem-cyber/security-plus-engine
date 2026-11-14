MODES2-01..03 are **VERIFIED-FIXED for their original reproductions**. The MODES1-01..04 spot-checks also pass. This audit found **two medium defects and one low defect**.

I read `CLAUDE.md`, the mode spec and implementation notes, prior findings, and the evidence-policy background. No files were modified, `data/user/` was not read, and no git write commands were run.

All Python probes used:

```bash
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-modes3-nonexistent python3 -
```

### Prior-finding verification

I first reran the Python reproductions in `modes2-result.md`, using the original in-memory helper. Exact output:

```text
MODES2-01
finish error: synthetic ledger failure
persisted status: completed
retry ledger rows: 1
review reveals key: True
next session unseen: False
positive evidence blocker: revealed_repeat
MODES2-02
stored answer correct: True
overall accuracy: 100.0
review answer correct: True
KeyError: 'correct_answer'
MODES2-03
corrupt kind: SessionError: The saved Custom Quiz session cannot be resumed (item 1: not an item). The file /tmp/spe-modes3-nonexistent/test_sessions.json was left untouched; discard it to start again.
history rows: 0
```

The MODES2-02 `KeyError` comes from the original reproduction requesting the deliberately withheld revised key. The saved verdict now agrees with the aggregate score.

For MODES1, I connected exposure reads and writes to the same in-memory ledger, as in the previous audit. Exact spot-check output:

```text
MODES1-01
01 unanswered key revealed: True True
01 revealed item selected as unseen: False
01 repeat evidence blocker: revealed_repeat
MODES1-02
SessionError: Q0001 was revised after it was shown, so this answer was not graded or recorded; the item is skipped.
history rows: 0
MODES1-03
03 saved item is now held: True
03 sequential resume kind: dropped
03 saved item is now eligible: False
03 sequential resume kind after retirement: dropped
MODES1-04
SessionError: Saved Sequential Learning progress for '1.1' is malformed (invalid answered); the file /tmp/spe-modes3-nonexistent/sequential_progress.json was left untouched.
history rows: 0
```

| Finding | Status |
|---|---|
| MODES2-01 | VERIFIED-FIXED — failed exposure writes recover |
| MODES2-02 | VERIFIED-FIXED — original fixed-form review reproduction |
| MODES2-03 | VERIFIED-FIXED — original malformed item-type reproduction |
| MODES1-01..04 | VERIFIED-FIXED — original spot-check scenarios |

### New findings

The first reproduction below reuses only the prior audit’s storage harness. Selection, answer recording and scoring remain real:

```python
import re
from pathlib import Path

source = Path("docs/completion/codex/modes1-result.md").read_text()
exec(re.findall(r"```python\n(.*?)```", source, re.S)[0])
```

**MODES3-01 — medium — OPEN: Removing a bank item silently changes saved session scores and weaknesses**

`score_session` skips saved response accounting when its question is absent from the current bank. A recorded wrong answer becomes “unanswered,” disappears from weaknesses, and no longer contributes to aggregate or breakdown accuracy.

Evidence: [test_sessions.py:848](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:848) returns early for missing questions, before saved responses are counted at [test_sessions.py:862](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:862).

Reproduction, after the shared prelude:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    qs = [
        next(q for q in engine.QUESTIONS
             if ts.eligible_mcq(q) and q.objective_id == oid)
        for oid in ["1.1", "1.2"]
    ]
    s.enter_context(patch.object(engine, "QUESTIONS", qs))
    state = ts.start_session(ts.build_session("all", 2, seed=1))

    for i, it in enumerate(state["items"]):
        q = ws.questions_by_id()[it["id"]]
        state, _, _ = ts.answer_mcq(
            state, i,
            q.correct_answer if i else q.correct_answer % 4 + 1,
            "sure",
        )

    print("before:", ts.score_session(state)["overall"])
    engine.QUESTIONS = [
        ws.questions_by_id()[state["items"][1]["id"]]
    ]
    r = ts.score_session(state)
    print("after:", r["overall"])
    print("removed review:", r["review"][0])
    print("weak concepts:", len(r["weak_concepts"]))
    print("history rows:", len(rows))
```

Exact output:

```text
before: {'answered': 2, 'correct': 1, 'planned': 2, 'accuracy': 50.0}
after: {'answered': 1, 'correct': 1, 'planned': 2, 'accuracy': 100.0}
removed review: {'kind': 'mcq', 'id': 'Q0054', 'answered': False, 'note': 'no longer in the bank'}
weak concepts: 0
history rows: 2
```

Expected: preserve saved answer counts, correctness, confidence and weakness accounting independently of current-bank availability. Withhold unavailable question content with an explanation. This concerns historical practice results; it does not establish inflated mastery evidence.

**MODES3-02 — medium — OPEN: Mock’s “Review missed items” bypasses revision-aware review**

The repaired full-review helper withholds revised content, but the mock page’s separate “Review missed items” section still displays the current bank’s answer and explanation without a revision warning.

Evidence: [web_app.py:792](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:792) renders current-bank content directly; only afterward does [web_app.py:797](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:797) invoke the repaired helper.

This reproduction executes the actual `page_mock` function extracted from its AST. Streamlit rendering is replaced by an in-memory recorder; no browser or persistence is involved.

```python
import ast
from pathlib import Path
from types import SimpleNamespace
from contextlib import nullcontext
from dataclasses import replace
from unittest.mock import patch
from security_plus_engine import (
    test_sessions as ts, web_service as ws,
    evidence, main as engine,
)

q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
revised = replace(q, correct_answer=q.correct_answer % 4 + 1)
row = {
    "kind": "mcq", "id": q.question_id,
    "answered": True, "correct": False,
    "chosen": revised.correct_answer, "confidence": "sure",
    "content_fingerprint": evidence.content_fingerprint(q),
}
result = {
    k: {} for k in
    ["overall", "mcq", "pbq", "unseen", "repeated", "by_domain"]
}
result.update(
    overall={"percent": 0}, minutes_used=1,
    duration_minutes=90, scoring_note="synthetic", items=[row],
)
texts = []
st = SimpleNamespace(
    session_state={"mock_result": result},
    header=lambda *a: None, caption=lambda *a: None,
    subheader=lambda *a: None, table=lambda *a: None,
    expander=lambda *a, **k: nullcontext(),
    markdown=lambda t: texts.append(t),
    button=lambda *a, **k: False,
)
node = next(
    n for n in ast.parse(
        Path("src/security_plus_engine/web_app.py").read_text()
    ).body
    if isinstance(n, ast.FunctionDef) and n.name == "page_mock"
)
ns = dict(
    st=st, ts=ts, ws=ws, MOCK_MODE_NOTE="",
    percent_cell=str, score_cell=str,
    score_row=lambda *a: {}, show_review_row=lambda *a: None,
)
exec(compile(ast.Module(body=[node], type_ignores=[]),
             "src/security_plus_engine/web_app.py", "exec"), ns)

with patch.object(engine, "QUESTIONS", [revised]):
    ns["page_mock"]()
    print("saved verdict:", row["correct"])
    print("full review withholds revised key:",
          "correct_answer" not in ts.mock_review(result)["review"][0])
    print("missed review renders current key:", any(
        f"answer {revised.correct_answer}: "
        f"{revised.options[revised.correct_answer - 1]}" in t
        for t in texts))
    print("missed review labels revision:",
          any("revised" in t.lower() for t in texts))
```

Exact output:

```text
saved verdict: False
full review withholds revised key: True
missed review renders current key: True
missed review labels revision: False
```

Expected: every mock-review section should apply the same version check. Revised content must not appear as the answer explanation for the historical item. This is a display-integrity defect; no new evidence credit was demonstrated.

**MODES3-03 — low — OPEN: Malformed pending-exposure sitting passes validation and crashes scoring**

The new pending-row validator checks several fields but does not validate `sitting`. A JSON list passes document validation, then causes unhashable dictionary membership in `pending_items`.

Evidence: [test_sessions.py:373](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:373) omits this field’s validation; [test_sessions.py:145](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:145) uses it as a dictionary key.

This probe uses the real document parser, substituting synthetic file text:

```python
import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from security_plus_engine import test_sessions as ts

row = {
    "record_type": "exposure", "exposure_id": "x",
    "item_id": "Q0001",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "sitting": [],
}
raw = json.dumps({
    "schema": 1, "sessions": {}, "pending_exposures": [row],
})
with patch.object(Path, "read_text", return_value=raw):
    print("document accepted:",
          ts._read_doc(ts.sessions_path(), "sessions")
          ["pending_exposures"] == [row])
    try:
        ts.score_session({"session_id": "synthetic"})
    except Exception as e:
        print(type(e).__name__ + ":", e)
```

Exact output:

```text
document accepted: True
TypeError: unhashable type: 'list'
```

Expected: reject malformed pending-row fields with `SessionError` before processing or flushing them, preserving the saved file. The reproduction establishes a recoverability defect, not learner-data loss.

### Seven-mode assessment

| Mode | Assessment |
|---|---|
| Sequential Learning | Official order, reviewed-level progression, remediation, persisted current items and held/retired resume checks inspected. Original repair probes pass. |
| Objective Test | Scope, difficulty, uniqueness and explanations checked. Missing-bank scoring defect applies. |
| Domain Test | Objective-spreading test passes; breakdown accounting inspected. Missing-bank scoring defect applies. |
| Mixed Practice | Balanced and exam-weighted quota tests pass. Missing-bank scoring defect applies. |
| Adaptive Mastery | Existing adaptive path and hold messaging inspected; no additional defect established. |
| Full Mock Exam | 90-item default, 90-minute profile, navigation, flags, deferred reveal, resume and disclaimer inspected. Separate missed-item review remains revision-unsafe. |
| Custom Quiz | Scope union, optional reviewed PBQs, difficulty and feedback paths inspected. Missing-bank scoring defect applies. |

The new modes use the existing attempt writers. I found no new direct mastery-evidence path. Eligibility excludes retired, unreviewed and generated-status items; the retired-item and uniqueness tests pass. Original revision and revealed-repeat reproductions remain conservative.

Shown unanswered quiz items affect open-session selection and are ledgered on terminal transitions; finish also ledgers unanswered MCQs whose keys will be revealed. Pending exposure recovery now works in the original reproduction. This accounting must preserve the learner’s own first-answer eligibility.

Locked atomic replacement and `preserve_mode=True` are present. Actual filesystem permission preservation, concurrent writes and restart persistence were inspected but not independently executed under the no-file-modification constraint.

### Tests and test quality

I ran 14 compatible tests from `test_test_sessions.py`, replacing only temporary-directory setup with a nonexistent path. Assertions were unchanged. Coverage included eligibility, retired items, difficulty, duplicates, unseen preference, both sampling methods, objective spreading, scope/PBQs, reproducibility, invalid input, explanations and official order.

Exact result:

```text
Ran 14 tests in 2.020s

OK
```

I also ran the three evidence-context scan tests, two mock shown-version regressions, and `test_web_modes`:

```text
Ran 19 tests in 2.123s

OK (skipped=14)
```

All 14 web tests skipped because Streamlit is unavailable in the system interpreter. Real-file repair suites and Playwright were inspected, not executed.

`test_modes_repair2.py` contains meaningful assertions for pending-row recovery, withheld reviews, saved verdicts and malformed types. Its coverage misses removed-bank scoring, the mock page’s separate missed-item renderer, and malformed `pending_exposures.sitting`. The helper-level mock revision test passes while the page-level defect remains.

| Finding | Severity | Status |
|---|---|---|
| MODES1-01..04 | medium | VERIFIED-FIXED — original spot-checks |
| MODES2-01..03 | medium/low | VERIFIED-FIXED — original reproductions |
| MODES3-01 | medium | OPEN — removed questions alter saved results |
| MODES3-02 | medium | OPEN — mock missed-item review bypasses revision guard |
| MODES3-03 | low | OPEN — malformed pending sitting crashes scoring |

**Overall verdict: FAIL**