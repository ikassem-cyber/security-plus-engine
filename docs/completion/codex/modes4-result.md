The original MODES3-01..03 reproductions are **VERIFIED-FIXED**. The class-wide repair is incomplete: this audit found **two medium defects**.

I read `CLAUDE.md`, the spec, implementation notes, prior audits, evidence-policy background and relevant code/tests. No files were modified, `data/user/` was not accessed, and no git write commands were run.

All probes used synthetic histories and:

```bash
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-modes4-nonexistent python3 -
```

**Original-reproduction verification**

I first executed the original Python blocks from `modes3-result.md`, with their original storage harness. Exact output:

```text
MODES3-01
before: {'answered': 2, 'correct': 1, 'planned': 2, 'accuracy': 50.0}
after: {'answered': 2, 'correct': 1, 'planned': 2, 'accuracy': 50.0}
removed review: {'kind': 'mcq', 'id': 'Q0054', 'objective_id': '1.2', 'concept_id': '1.2-C01', 'answered': True, 'chosen': 4, 'confidence': 'sure', 'correct': False, 'withheld': 'removed', 'note': 'This item is no longer in the question bank, so its content is withheld. Your saved result stands as recorded.'}
weak concepts: 1
history rows: 2
MODES3-02
saved verdict: False
full review withholds revised key: True
missed review renders current key: False
missed review labels revision: True
MODES3-03
SessionError: /tmp/spe-modes4-nonexistent/test_sessions.json is malformed (pending_exposures[0] is missing kind); it was left untouched. Move it aside to start again.
```

MODES3-03’s original malformed row omits `kind` and `context` as well as corrupting `sitting`; rejection occurs at the first missing field.

I then reran the MODES1/MODES2 reproductions, connecting exposure reads and writes to the same in-memory ledger. Exact substantive output:

```text
01 unanswered key revealed: True True
01 revealed item selected as unseen: False
01 repeat evidence blocker: revealed_repeat
SessionError: Q0001 was revised after it was shown, so this answer was not graded or recorded; the item is skipped.
03 saved item is now held: True
03 sequential resume kind: dropped
03 saved item is now eligible: False
03 sequential resume kind after retirement: dropped
SessionError: Saved Sequential Learning progress for '1.1' is malformed (invalid row.answered); the file /tmp/spe-modes4-nonexistent/sequential_progress.json was left untouched.
finish error: synthetic ledger failure
persisted status: completed
retry ledger rows: 1
review reveals key: True
next session unseen: False
positive evidence blocker: revealed_repeat
stored answer correct: True
overall accuracy: 100.0
review answer correct: True
KeyError: 'correct_answer'
corrupt kind: SessionError: The saved Custom Quiz session cannot be resumed (item 1 has unknown field 'concept_id'). The file /tmp/spe-modes4-nonexistent/test_sessions.json was left untouched; discard it to start again.
history rows: 0
```

The MODES2-02 `KeyError` is the original probe requesting the correctly withheld revised key.

**Shared reproduction prelude**

The new reproductions below reuse the original in-memory storage harness. This extension runs the **real JSON parser and document validator on every simulated read**, validates writes, and never writes files:

```python
import ast, json, re
from pathlib import Path
from types import SimpleNamespace

source = Path("docs/completion/codex/modes1-result.md").read_text()
exec(re.findall(r"```python\n(.*?)```", source, re.S)[0])

base_memory = memory
real_read, real_text = ts._read_doc, Path.read_text

def memory(s):
    docs, rows = base_memory(s)

    def read(path, key):
        raw = json.dumps(docs.get(key, {"schema": 1, key: {}}))
        with patch.object(
            Path, "read_text",
            lambda p, *a, **kw:
                raw if p == Path(path) else real_text(p, *a, **kw),
        ):
            return real_read(path, key)

    def write(path, doc):
        key = "sessions" if "sessions" in doc else "objectives"
        problem = ts._doc_problem(doc, key)
        if problem:
            raise ts.SessionError(problem)
        docs[key] = deepcopy(doc)

    s.enter_context(patch.object(ts, "_read_doc", side_effect=read))
    s.enter_context(patch.object(ts, "_write_doc", side_effect=write))
    return docs, rows
```

**MODES4-01 — medium — OPEN: The strict schema still accepts records that crash after recording or during review**

Two concrete holes remain in the claimed class-wide schema:

- `CURRENT.concept_id` is optional, although Sequential answer processing requires it after appending history.
- `RESP_PBQ.result` is checked only as a dictionary; its required nested structure is unchecked.

Evidence: [test_sessions.py:440](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:440), [test_sessions.py:453](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:453), the attempt append at [test_sessions.py:1324](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1324), subsequent required lookup at [test_sessions.py:1335](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1335), and PBQ rendering at [web_app.py:727](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:727).

Reproduction A, after the shared prelude:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    ts.sequential_mark_lesson("1.1")
    served = ts.sequential_serve("1.1", ts.sequential_next("1.1"))

    del docs["objectives"]["objectives"]["1.1"]["current"]["concept_id"]
    print("document accepted:",
          ts.load_sequential()["objectives"]["1.1"]["current"]["question_id"])

    q = ws.questions_by_id()[served["question_id"]]
    try:
        ts.sequential_answer(
            "1.1", served["attempt_id"], q.correct_answer, "sure"
        )
    except Exception as e:
        print(type(e).__name__ + ":", e)

    print("history rows after error:", len(rows))
    print("saved current still present:",
          bool(docs["objectives"]["objectives"]["1.1"]["current"]))
```

Exact output:

```text
document accepted: Q0035
KeyError: 'concept_id'
history rows after error: 1
saved current still present: True
```

The attempt is appended, but Sequential progress is not committed. The UI catches `SessionError` and `HistoryError`, so this `KeyError` escapes its recovery handling.

Reproduction B exercises the actual PBQ result renderer:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    state = ts.start_session(ts.build_session(
        "all", 1, include_pbqs=True, pbq_count=1, seed=1
    ))

    from security_plus_engine import pbq
    grade = pbq.grade(ts.load_pbqs()[state["items"][0]["id"]], {})
    grade["tasks"] = []  # corrupt a required nested object

    state["responses"]["0"] = {
        "confidence": "sure",
        "score": grade["score"], "max": grade["max"],
        "fraction": grade["fraction"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "result": grade,
    }
    docs["sessions"]["sessions"][state["mode"]] = deepcopy(state)

    saved = ts.load_session(state["mode"])
    print("malformed PBQ tasks accepted:",
          saved["responses"]["0"]["result"]["tasks"])
    review = ts.score_session(saved)["review"][0]

    node = next(
        n for n in ast.parse(
            Path("src/security_plus_engine/web_app.py").read_text()
        ).body
        if isinstance(n, ast.FunctionDef) and n.name == "show_pbq_result"
    )
    ns = {"st": SimpleNamespace(
        subheader=lambda *a: None, caption=lambda *a: None
    )}
    exec(compile(ast.Module(body=[node], type_ignores=[]),
                 "web_app.py", "exec"), ns)
    try:
        ns["show_pbq_result"](review["result"])
    except Exception as e:
        print(type(e).__name__ + ":", e)
```

Exact output:

```text
malformed PBQ tasks accepted: []
AttributeError: 'list' object has no attribute 'items'
```

Expected: reject both malformed documents with `SessionError` before recording attempts or building results, preserving saved data. Required renderer fields need validation beyond the outer dictionary type.

**MODES4-02 — medium — OPEN: Delayed end-of-session review permits immediate revealed-repeat evidence**

Answered items are excluded from terminal exposure rows because their attempts already record exposure. That assumption fails when feedback is deferred: an answer submitted eight days earlier can have its key revealed today without recording today’s exposure. An immediate sure-correct repeat then passes the existing evidence verdict.

This is reachable through a partially answered, resumable quiz; it does not require an invalid session state.

Evidence: [test_sessions.py:643](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:643) explicitly excludes answered items at lines 653–654. End-feedback sessions persist answers without revealing feedback, and finishing displays their reviews: [web_app.py:1349](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1349), [web_app.py:1400](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1400). This violates the seven-day revealed-repeat rule documented in `engine-notes.md` §12.

Reproduction, after the shared prelude:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    ledger = []
    s.enter_context(patch.object(
        ws, "read_exposure_ledger",
        side_effect=lambda *a, **k: deepcopy(ledger),
    ))
    s.enter_context(patch.object(
        evidence, "record_exposures",
        side_effect=lambda new, *a, **k:
            ledger.extend(deepcopy(new)) or len(new),
    ))

    qs = [
        next(q for q in engine.QUESTIONS
             if ts.eligible_mcq(q) and q.objective_id == oid)
        for oid in ["1.1", "1.2"]
    ]
    s.enter_context(patch.object(engine, "QUESTIONS", qs))
    old = datetime.now(timezone.utc) - timedelta(days=8)

    class Past(datetime):
        @classmethod
        def now(cls, tz=None):
            return old

    real_record = ws.record_attempt

    def record(*a, **kw):
        return real_record(*a, **kw, timestamp=old.isoformat())

    with patch.object(ts, "datetime", Past), \
         patch.object(ws, "record_attempt", side_effect=record):
        state = ts.start_session(ts.build_session(
            "all", 2, feedback="end", seed=1
        ))
        state = ts.mark_shown(state, 0)
        q = ws.questions_by_id()[state["items"][0]["id"]]
        state, _, _ = ts.answer_mcq(
            state, 0, q.correct_answer % 4 + 1, "sure"
        )

    print("before finish:", state["status"],
          len(state["responses"]), "of", len(state["items"]))
    print("answer age days:",
          (datetime.now(timezone.utc)
           - datetime.fromisoformat(rows[0]["timestamp"])).days)

    state = ts.finish_session(state["mode"], state["session_id"])
    print("key revealed now:",
          ts.score_session(state)["review"][0]["correct_answer"]
          == q.correct_answer)
    print("answered item ledgered at finish:",
          any(r["item_id"] == q.question_id for r in ledger))

    engine.QUESTIONS = [q]
    again = ts.start_session(ts.build_session("all", 1, seed=2))
    ts.answer_mcq(again, 0, q.correct_answer, "sure")
    print("immediate repeat blocker:",
          ws.evidence_context(rows).verdict(rows[-1]).blocker)
```

Exact output:

```text
before finish: in_progress 1 of 2
answer age days: 8
key revealed now: True
answered item ledgered at finish: False
immediate repeat blocker: None
```

Expected: record the later answer revelation as exposure before displaying it. The immediate repeat should have blocker `revealed_repeat`. This must preserve eligibility of the original answer at its original timestamp.

**Seven-mode assessment**

| Mode | Assessment |
|---|---|
| Sequential Learning | Official order, reviewed F→U→A→Adv progression, remediation, guess handling, holds and resume passed functional checks. MODES4-01 affects malformed saved current items. |
| Objective Test | Scope, difficulty, uniqueness, shortfall, breakdowns and explanations passed selected checks. MODES4-02 affects deferred review. |
| Domain Test | Objective spreading and domain/objective accounting passed selected checks. Shares deferred-review defect. |
| Mixed Practice | Balanced and published exam-weighted MCQ quotas passed. Shares deferred-review defect. |
| Adaptive Mastery | Existing selection/feedback path and hold messaging inspected; no additional defect established. |
| Full Mock Exam | 90 questions/90 minutes, weighted unique assembly, navigation, timing, submission-only scoring and shown-version regressions passed selected tests. Disclaimer and deferred reveal inspected. |
| Custom Quiz | Scope union, difficulty, optional PBQs and selection checks passed. Both findings apply to its relevant paths. |

The inspected answer paths retain the existing attempt writers; no new mastery-evidence writer was found. Retired Q2285/Q2341, unreviewed/generated items, pre-revision evidence, immediate revealed repeats and premature mastery were covered by selected passing checks.

Shown unanswered fixed-form items participate in open-session selection and terminal exposure accounting. Original pending-write recovery remains fixed. MODES4-02 concerns the **later revelation of already-answered items**.

Locked atomic replacement and `preserve_mode=True` are present. Real filesystem mode preservation, concurrent writes, process-restart persistence and browser behavior were inspected but not independently executed under the no-file-modification constraint.

**Tests and test quality**

Executed results:

| Run | Exact result |
|---|---|
| 15 write-free `test_test_sessions.py` tests; temporary-directory setup replaced with nonexistent paths, assertions unchanged | `Ran 15 tests in 1.575s` — `OK` |
| 20 additional core tests with in-memory persistence and real schema checks; assertions unchanged | `Ran 20 tests in 15.134s` — `OK` |
| Mock/readiness tests, evidence-context scans, two shown-version regressions, two pure repair3 tests, and web-mode suite | `Ran 36 tests in 2.218s` — `OK (skipped=15)` |

All 15 web-mode tests skipped because Streamlit is unavailable in the system interpreter. Real-file repair suites and Playwright were not executed.

The tests meaningfully assert saved verdicts, breakdown stability, withheld revised content, exposure recovery, eligibility, progression and explanations. However:

- Repair3’s field fuzz replaces existing leaves with `[[]]`; it does not test deletion of required operational fields.
- Its walker explicitly skips `result`, `shortfall`, `sampling_deviation` and `scope` at [test_modes_repair3.py:170](/home/kassemi/projects/security-plus-engine/tests/test_modes_repair3.py:170). Thus it does not establish validation of every persisted field.
- Existing end-feedback tests do not span the seven-day retention interval between answering and revealing.

| Finding | Severity | Status |
|---|---|---|
| MODES1-01..04 | medium | VERIFIED-FIXED — original scenarios |
| MODES2-01..03 | medium/low | VERIFIED-FIXED — original scenarios |
| MODES3-01..03 | medium/low | VERIFIED-FIXED — original reproductions |
| MODES4-01 | medium | OPEN — schema permits crashes and partial answer processing |
| MODES4-02 | medium | OPEN — delayed revelation permits immediate repeat evidence |

**Overall verdict: FAIL**