Found four medium defects. No files were modified, `data/user/` was not read, and no git write commands were run.

The reproductions below use real selection, scoring, validation and attempt-writing logic, with persistence replaced by in-memory storage. Run each reproduction in a fresh interpreter with this shared prelude:

```bash
PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-modes1-nonexistent python3 -
```

```python
from contextlib import ExitStack, nullcontext
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from security_plus_engine import (
    test_sessions as ts, web_service as ws, history,
    evidence, main as engine,
)

def memory(stack):
    docs, rows = {}, []

    def read(path, key):
        return deepcopy(docs.get(key, {"schema": 1, key: {}}))

    def write(path, doc):
        key = "sessions" if "sessions" in doc else "objectives"
        docs[key] = deepcopy(doc)

    def save(new, path):
        rows[:] = deepcopy(new)

    replacements = [
        (ts, "_read_doc", read),
        (ts, "_write_doc", write),
        (history, "locked", lambda *a, **k: nullcontext()),
        (ws, "_locked", lambda *a, **k: nullcontext()),
        (ws, "read_history", lambda *a, **k: deepcopy(rows)),
        (history, "save_history", save),
        (ws, "read_pbq_history", lambda *a, **k: []),
        (ws, "read_mock_history", lambda *a, **k: []),
        (ws, "read_exposure_ledger", lambda *a, **k: []),
    ]
    for obj, name, replacement in replacements:
        stack.enter_context(
            patch.object(obj, name, side_effect=replacement)
        )
    return docs, rows
```

**MODES1-01 — medium — OPEN: Final review reveals unanswered items without recording exposure**

“Finish now and see results” reveals the correct answers and explanations for unanswered MCQs. Those revelations never enter the shared exposure context. A subsequent session marks these items unseen, and a sure-correct answer can count as evidence immediately after the key was revealed.

This affects Objective Test, Domain Test, Mixed Practice and Custom Quiz. Merely showing an unanswered question also leaves no exposure trail, affecting “prefer unseen.” The final-review case additionally defeats the revealed-repeat rule.

Evidence:

- [test_sessions.py:579](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:579): builds answer review even without a response.
- [web_app.py:1336](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1336): early finish.
- [web_app.py:1380](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1380): renders every review row.
- [test_sessions.py:482](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:482): exposure is recorded through answered attempts only.
- This contradicts the conservative exposure rule documented in `engine-notes.md` §12 and the CX-7 precedent.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
    s.enter_context(patch.object(engine, "QUESTIONS", [q]))

    state = ts.start_session(ts.build_session(
        {"objectives": [q.objective_id]}, 1, seed=1))
    state = ts.finish_session(state["mode"], state["session_id"])
    review = ts.score_session(state)["review"][0]
    print("01 unanswered key revealed:",
          not review["answered"],
          review["correct_answer"] == q.correct_answer)

    state = ts.start_session(ts.build_session(
        {"objectives": [q.objective_id]}, 1, seed=1))
    print("01 revealed item selected as unseen:",
          state["items"][0]["unseen"])
    ts.answer_mcq(state, 0, q.correct_answer, "sure")
    print("01 repeat evidence blocker:",
          ws.evidence_context(rows).verdict(rows[0]).blocker)
```

Exact output:

```text
01 unanswered key revealed: True True
01 revealed item selected as unseen: True
01 repeat evidence blocker: None
```

Expected: shown items should participate in exposure accounting; revealed unanswered items must block immediate positive repeat evidence. Recording show-time exposure must also distinguish the learner’s own first answer from a later repeat, as the mock path already does.

**MODES1-02 — medium — OPEN: Session answers are graded and fingerprinted against the submission-time bank**

Fixed-form plans and Sequential Learning’s saved current item store IDs without the shown content fingerprint. On submission, the code reloads the current question and passes it to the existing writer.

Consequently, a bank revision between display and submission can turn an answer that was wrong on the displayed version into accepted correct evidence stamped with the new fingerprint. This recreates the substance of CDX5-01 in the new modes.

Evidence:

- [test_sessions.py:238](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:238): planned MCQ metadata lacks a fingerprint.
- [test_sessions.py:477](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:477): reloads current question before recording.
- [test_sessions.py:822](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:822): Sequential Learning likewise persists no shown fingerprint.
- [test_sessions.py:842](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:842): Sequential Learning reloads current content.
- [history.py:172](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/history.py:172): fingerprints the supplied question.
- [evidence.py:109](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:109): matching current fingerprint bypasses timestamp-based supersession.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
    s.enter_context(patch.object(engine, "QUESTIONS", [q]))
    state = ts.start_session(ts.build_session(
        {"objectives": [q.objective_id]}, 1, seed=1))
    shown = evidence.content_fingerprint(q)

    revised = replace(
        q, correct_answer=q.correct_answer % len(q.options) + 1)
    engine.QUESTIONS = [revised]
    ts.answer_mcq(state, 0, revised.correct_answer, "sure")

    revisions = {q.question_id: [{
        "revised_at": datetime.now(timezone.utc) - timedelta(seconds=1),
        "invalidates_prior_evidence": True,
        "invalidated_fingerprints": [shown],
    }]}
    ctx = evidence.build_context(
        [revised], rows, now=datetime.now(timezone.utc),
        revisions=revisions)

    print("02 plan stores shown fingerprint:",
          "content_fingerprint" in state["items"][0])
    print("02 attempt matches shown/current:",
          rows[0]["content_fingerprint"] == shown,
          rows[0]["content_fingerprint"]
          == evidence.content_fingerprint(revised))
    print("02 answer wrong on shown key:",
          rows[0]["answer"] != q.correct_answer)
    print("02 recorded correct:", rows[0]["correct"])
    print("02 evidence blocker:", ctx.verdict(rows[0]).blocker)
```

Exact output:

```text
02 plan stores shown fingerprint: False
02 attempt matches shown/current: False True
02 answer wrong on shown key: True
02 recorded correct: True
02 evidence blocker: None
```

Expected: retain the displayed version across submission/resume, and invalidate or safely restart a question whose version changes. Never attribute the current fingerprint to an answer entered against older displayed content.

**MODES1-03 — medium — OPEN: Sequential resume bypasses serving eligibility and spacing checks**

`sequential_next` immediately returns a saved current item before loading evidence or checking holds and current eligibility. The web page then renders that question directly.

A question saved before a sibling answer in another mode remains servable during the resulting hold. A question subsequently retired also remains displayed. Submission rejects retired content, but the serving prohibition has already been breached.

Evidence:

- [test_sessions.py:765](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:765): unconditional current-item return.
- [test_sessions.py:769](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:769): evidence and spacing checks occur afterward.
- [web_app.py:1433](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1433): resumes and renders the saved item directly.
- [test_sessions.py:843](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:843): eligibility is checked only when answering.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    groups = {}
    for q in engine.QUESTIONS:
        if ts.eligible_mcq(q):
            key = (q.concept_id, evidence.cognitive_level(q))
            groups.setdefault(key, []).append(q)
    a, b = next(
        v[:2] for v in groups.values()
        if len(v) > 1 and v[0].objective_id == v[1].objective_id)

    oid = b.objective_id
    ts.sequential_mark_lesson(oid)
    ts.sequential_serve(oid, {
        "kind": "question", "question_id": b.question_id,
        "role": "progression",
        "level": evidence.cognitive_level(b)[0],
        "concept_id": b.concept_id,
    })
    rows.append(history.create_attempt_record(
        a, a.correct_answer, True, "sure",
        timestamp=(datetime.now(timezone.utc)
                   - timedelta(hours=1)).isoformat()))

    print("03 saved item is now held:", bool(ts.holds_for(rows)(b)))
    print("03 sequential resume kind:", ts.sequential_next(oid)["kind"])

    retired = replace(b, retired=True)
    s.enter_context(patch.object(engine, "QUESTIONS", [retired]))
    print("03 saved item is now eligible:", ts.eligible_mcq(retired))
    print("03 sequential resume kind after retirement:",
          ts.sequential_next(oid)["kind"])
```

Exact output:

```text
03 saved item is now held: True
03 sequential resume kind: question
03 saved item is now eligible: False
03 sequential resume kind after retirement: question
```

Expected: revalidate persisted current items before every display, including exposure-context integrity, retirement/review status and spacing holds. Return an explained hold or withdrawal instead of rendering the item.

**MODES1-04 — medium — OPEN: Nested session corruption passes validation and can crash after recording history**

Sequential validation checks the objective row and level but not counters, saved current-item structure or other nested fields. Fixed-form validation similarly omits response values and required scoring metadata.

A malformed Sequential counter passes loading, then causes an uncaught `TypeError` **after** an attempt has been written. The saved question remains pending. Fixed-form records missing required metadata pass loading and crash results rendering.

Evidence:

- [test_sessions.py:308](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:308): incomplete fixed-form validation.
- [test_sessions.py:629](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:629): incomplete Sequential validation.
- [test_sessions.py:845](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:845): history write precedes progression mutation.
- [test_sessions.py:855](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:855): unchecked counter addition.
- [web_app.py:1448](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1448): catches domain errors, not this `TypeError`.

Reproduction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    ts.sequential_mark_lesson("1.1")
    cur = ts.sequential_serve("1.1", ts.sequential_next("1.1"))
    docs["objectives"]["objectives"]["1.1"]["answered"] = "damaged"

    print("04 malformed sequential record accepted:",
          ts.load_sequential()["objectives"]["1.1"]["answered"])
    q = ws.questions_by_id()[cur["question_id"]]
    try:
        ts.sequential_answer(
            "1.1", cur["attempt_id"], q.correct_answer, "sure")
    except Exception as exc:
        print("04 answer error:", type(exc).__name__ + ":", str(exc))
    print("04 history rows written before error:", len(rows))
    print("04 saved question remains pending:",
          bool(docs["objectives"]["objectives"]["1.1"]["current"]))

    state = ts.start_session(ts.build_session("all", 1, seed=1))
    saved = docs["sessions"]["sessions"][state["mode"]]
    saved["responses"] = {"0": None}
    loaded = ts.load_session(state["mode"])
    print("04 malformed quiz response accepted:", loaded["responses"])
    saved["items"][0].pop("concept_id")
    try:
        ts.score_session(ts.load_session(state["mode"]))
    except Exception as exc:
        print("04 results error:", type(exc).__name__ + ":", str(exc))
```

Exact output:

```text
04 malformed sequential record accepted: damaged
04 answer error: TypeError: can only concatenate str (not "int") to str
04 history rows written before error: 1
04 saved question remains pending: True
04 malformed quiz response accepted: {'0': None}
04 results error: KeyError: 'concept_id'
```

Expected: validate nested persisted state before display or mutation; reject malformed records with `SessionError`, preserve the original file and avoid history writes from an unusable session.

The compatible tests support the basic selection implementation: scope and difficulty filtering, reviewed/non-retired eligibility, uniqueness, balanced/exam-weighted counts, objective spreading, PBQ inclusion, deterministic selection and official objective order passed. Source inspection also confirms the existing mock’s 90-item default, profile duration, navigation, flagging, deferred feedback and disclaimer. Adaptive Mastery retains the existing engine and adds hold messaging.

The new tests contain meaningful assertions, but miss the four scenarios above. In particular, the fingerprint test checks an unchanged bank; corruption tests cover invalid JSON or shallow invalid state; and exposure tests check answered items rather than unanswered revelations. Two in-memory mutation checks verified that tests fail when eligibility filtering is disabled or option explanations are removed:

```text
eligibility mutation: tests=1 failures=1 errors=0
explanation mutation: tests=1 failures=1 errors=0
```

Exact test results:

| Run | Result |
|---|---|
| 16 compatible `test_test_sessions.py` tests; only temporary-directory setup replaced with nonexistent paths, assertions unchanged | `Ran 16 tests in 1.413s` — `OK` |
| Three `EvidenceContextRequiredScanTests` plus `tests.test_web_modes` | `Ran 14 tests in 1.228s` — `OK (skipped=11)` |
| Two read-only CDX501 mock-version regressions | `Ran 2 tests in 0.052s` — `OK` |

The first subset attempt included `test_viewing_never_writes`, whose directory enumeration requires an existing temporary directory. That attempt produced `Ran 17 tests in 1.408s` / `FAILED (errors=1)`, with `FileNotFoundError: '/tmp/spe-modes1-nonexistent'`. This was a harness incompatibility; it was excluded from the successful rerun.

All 11 AppTests skipped because Streamlit is absent from the system interpreter. File-writing persistence/concurrency tests and Playwright tests were not run under the no-file-modification constraint. Atomic replacement, locking and `preserve_mode=True` were inspected, but filesystem behavior was not independently exercised.

| Finding | Severity | Status | Affected modes |
|---|---|---|---|
| MODES1-01 | medium | OPEN | Objective, Domain, Mixed, Custom |
| MODES1-02 | medium | OPEN | Sequential, Objective, Domain, Mixed, Custom |
| MODES1-03 | medium | OPEN | Sequential |
| MODES1-04 | medium | OPEN | Sequential and fixed-form session persistence |

**Overall verdict: FAIL**