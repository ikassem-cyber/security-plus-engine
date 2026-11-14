The original MODES4 reproductions are **VERIFIED-FIXED**, but the class-wide repair is **STILL OPEN**. I found one medium and two low defects.

I read `CLAUDE.md`, the mode spec, repair notes, prior audit results, evidence-policy background, and relevant code/tests. No files were modified, `data/user/` was not read, and no git write commands were run. All persistence probes used synthetic in-memory storage.

Original reproduction results:

```text
MODES4 block 1
SessionError: /tmp/spe-modes5-nonexistent/sequential_progress.json is malformed (1.1.current is missing concept_id); it was left untouched. Move it aside to start again.
MODES4 block 2
SessionError: /tmp/spe-modes5-nonexistent/test_sessions.json is malformed (custom_quiz: invalid response 1.result); it was left untouched. Move it aside to start again.
MODES4 block 3
before finish: in_progress 1 of 2
answer age days: 8
key revealed now: True
answered item ledgered at finish: True
immediate repeat blocker: revealed_repeat
```

MODES1–3 spot-checks also retained the repairs: unanswered revelations blocked repeats; revised submissions were refused; held/retired Sequential items returned `dropped`; malformed counters and item kinds were rejected; failed terminal exposure writes recovered; and removed items preserved the saved 50% result and weakness. The original malformed-pending-row probe now raises `SessionError`.

The reproductions below share this prelude. It reuses the original audit’s storage harness, adds real JSON parsing and validation, and connects exposure reads and writes to one synthetic ledger:

```bash
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-modes5-nonexistent python3 -
```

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
    ledger = []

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
    s.enter_context(patch.object(
        ws, "read_exposure_ledger",
        side_effect=lambda *a, **k: deepcopy(ledger),
    ))
    s.enter_context(patch.object(
        evidence, "record_exposures",
        side_effect=lambda new, *a, **k:
            ledger.extend(deepcopy(new)) or len(new),
    ))
    return docs, rows
```

**MODES5-01 — medium — OPEN: Cached feedback can be revealed later without restarting the revealed-repeat interval**

The repair records exposure when an answer is submitted. The web page subsequently renders cached feedback without recording another reveal. A session left on its feedback screen can therefore redisplay the key eight days later, after which an immediate sure-correct repeat passes the evidence verdict.

The executed reproduction drives the actual `_session_in_progress` function, extracted by AST. It does not require malformed state.

Evidence: cached MCQ and PBQ rendering at [web_app.py:1292](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1292). Sequential has the same omission at [web_app.py:1442](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:1442). Adaptive Session also redisplays cached feedback at [web_app.py:564](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:564). The repair notes’ assumption that these reveals happen only seconds after answering does not hold across later page reruns.

```python
with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
    s.enter_context(patch.object(engine, "QUESTIONS", [q]))
    old = datetime.now(timezone.utc) - timedelta(days=8)

    class Past(datetime):
        @classmethod
        def now(cls, tz=None):
            return old

    real_record = ws.record_attempt
    with patch.object(ts, "datetime", Past), patch.object(
        ws, "record_attempt",
        side_effect=lambda *a, **k:
            real_record(*a, **k, timestamp=old.isoformat()),
    ):
        state = ts.start_session(ts.build_session("all", 1, seed=1))
        state, fb, _ = ts.answer_mcq(
            state, 0, q.correct_answer % 4 + 1, "sure"
        )

    rendered = []
    st = SimpleNamespace(
        session_state={
            f"{state['mode']}-shown-{state['session_id']}":
                {"index": 0, "result": fb}
        },
        progress=lambda *a, **k: None,
        caption=lambda *a: None,
        markdown=lambda *a: None,
        button=lambda *a, **k: False,
    )
    node = next(
        n for n in ast.parse(
            Path("src/security_plus_engine/web_app.py").read_text()
        ).body
        if isinstance(n, ast.FunctionDef)
        and n.name == "_session_in_progress"
    )
    ns = {
        "st": st, "ts": ts,
        "show_feedback": lambda fb: rendered.append(fb),
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]),
                 "web_app.py", "exec"), ns)
    ns["_session_in_progress"](state)

    print("cached feedback rendered:", len(rendered))
    print("ledger ages days:", [
        (datetime.now(timezone.utc)
         - datetime.fromisoformat(r["timestamp"])).days
        for r in ws.read_exposure_ledger()
    ])

    again = ts.start_session(ts.build_session(
        "all", 1, seed=2, mode="objective_test"
    ))
    ts.answer_mcq(again, 0, q.correct_answer, "sure")
    print("immediate repeat blocker:",
          ws.evidence_context(rows).verdict(rows[-1]).blocker)
```

Exact output:

```text
cached feedback rendered: 1
ledger ages days: [8]
immediate repeat blocker: None
```

Expected: record a current reveal exposure before every cached feedback display, withholding feedback if recording fails. The immediate repeat should have blocker `revealed_repeat`, while the original answer retains its original eligibility.

**MODES5-02 — low — OPEN: PBQ re-answer bypasses deferred-feedback and reveal accounting**

The already-answered PBQ branch returns its saved solution immediately. Unlike the MCQ equivalent, it neither refuses end-feedback access nor records a reveal-time exposure.

This is a service-entrypoint defect. The normal quiz page advances past answered items, so I did not establish a normal UI route to premature PBQ feedback.

Evidence: the unconditional return at [test_sessions.py:1004](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1004), before revision and feedback-policy checks.

```python
from security_plus_engine import pbq
from tests.test_test_sessions import ScoringTests

with ExitStack() as s:
    docs, rows = memory(s)
    state = ts.start_session(ts.build_session(
        "all", 1, include_pbqs=True, pbq_count=1,
        feedback="end", seed=1,
    ))
    p = ts.load_pbqs()[state["items"][0]["id"]]
    task = pbq.public_view(p)["tasks"][0]
    response = {
        task["task_id"]: ScoringTests._some_answer(task)
    }

    state, result, _ = ts.answer_pbq(
        state, 0, response, "sure"
    )
    print("status:", state["status"],
          "feedback:", state["settings"]["feedback"])
    print("ledger before reanswer:",
          len(ws.read_exposure_ledger()))

    state, result, created = ts.answer_pbq(
        state, 0, response, "sure"
    )
    print("reanswer returned solution:",
          bool(result["tasks"]), "created:", created)
    print("ledger after reanswer:",
          len(ws.read_exposure_ledger()))
```

Exact output:

```text
status: in_progress feedback: end
ledger before reanswer: 0
reanswer returned solution: True created: False
ledger after reanswer: 0
```

Expected: match the MCQ re-answer contract—refuse deferred feedback before completion; for immediate feedback, record a current reveal before returning the solution. Apply the revision policy consistently.

**MODES5-03 — low — OPEN: Schema-valid PBQ numeric values can crash scoring**

PBQ numeric validation accepts arbitrary-size integers. A corrupt saved maximum of `10**400` passes the real parser and document validator, then raises `OverflowError` when scoring adds it to a floating-point accumulator.

This requires a malformed saved value; no learner-data loss or evidence inflation was demonstrated.

Evidence: numeric acceptance at [test_sessions.py:416](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:416), PBQ result validation at [test_sessions.py:496](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:496), and the failing accumulation at [test_sessions.py:1136](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1136).

```python
from security_plus_engine import pbq

with ExitStack() as s:
    docs, rows = memory(s)
    state = ts.start_session(ts.build_session(
        "all", 1, include_pbqs=True, pbq_count=1, seed=1
    ))
    grade = pbq.grade(
        ts.load_pbqs()[state["items"][0]["id"]], {}
    )
    grade["max"] = 10**400
    state["responses"]["0"] = {
        "confidence": "sure",
        "score": grade["score"],
        "max": grade["max"],
        "fraction": grade["fraction"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "result": grade,
    }
    docs["sessions"]["sessions"][state["mode"]] = deepcopy(state)

    saved = ts.load_session(state["mode"])
    print("document accepted:", saved is not None)
    try:
        ts.score_session(saved)
    except Exception as e:
        print(type(e).__name__ + ":", e)
    print("history rows:", len(rows))
```

Exact output:

```text
document accepted: True
OverflowError: int too large to convert to float
history rows: 0
```

Expected: reject numbers unsafe for downstream arithmetic with `SessionError`, preserving the saved document. Numeric validation should also exclude non-finite values.

The seven-mode reassessment is bounded by the executed probes and tests:

| Mode | Assessment |
|---|---|
| Sequential Learning | Official order, reviewed F→U→A→Adv progression, remediation, guess handling, holds and saved-current resume passed selected tests. Cached feedback lacks a new reveal record. |
| Objective Test | Filtering, uniqueness, shortfall, accounting and every-option/BEST-MOST explanations passed selected tests. MODES5-01 applies. |
| Domain Test | Objective spreading and breakdowns passed selected tests. Shares MODES5-01. |
| Mixed Practice | Balanced and exam-weighted quotas passed selected tests. Shares MODES5-01. |
| Adaptive Mastery | Existing selection and hold behavior retained; cached result rendering has the same reveal omission. |
| Full Mock Exam | Assembly, 90-item/90-minute profile, navigation, timing, submission-only scoring and shown-version checks passed selected tests. Full and missed-item reviews now share the reveal guard; disclaimer inspected. |
| Custom Quiz | Scope union, difficulty, PBQ inclusion and feedback behavior passed selected tests, subject to all three findings. |

The new modes continue to use the existing attempt writers. Selected tests verified retired-item exclusion, pre-revision/provisional exposure-only treatment, repeat blocking and absence of premature mastery. Shown unanswered quiz items affect open-session selection and are ledgered on terminal transitions.

Locked atomic writes and `preserve_mode=True` are present in the source. Actual filesystem permissions, concurrent writes and process-restart persistence were not independently executed under the no-file-modification constraint.

Tests executed:

| Run | Exact result |
|---|---|
| Core mode tests; persistence and synthetic-history writes replaced by validated in-memory storage, assertions unchanged | `Ran 36 tests in 20.479s` — `OK` |
| Mock/readiness tests and three required-evidence-context scans | `Ran 17 tests in 1.888s` — `OK` |
| Seven repair4 reveal tests using in-memory storage, plus two read-only mock shown-version regressions | `Ran 9 tests in 6.051s` — `OK` |
| Web-mode suite | `Ran 15 tests in 0.000s` — `OK (skipped=15)` |

All web-mode tests skipped because Streamlit is unavailable in the system interpreter. File-writing repair/property tests, full persistence tests, Playwright and the attainability simulation were not executed.

The assertions are meaningfully behavioral: disabling eligibility filtering produced:

```text
eligibility mutation: tests=1 failures=1 errors=0
```

However, repair4 does not establish its universal claims. Its consumer runner omits cached feedback page paths and PBQ re-answering. Its field walker visits only the first three elements of each list at [test_modes_repair4.py:284](/home/kassemi/projects/security-plus-engine/tests/test_modes_repair4.py:284), and its numeric mutations omit overflow-sized and non-finite values.

| Finding | Severity | Status |
|---|---|---|
| MODES1–3 | — | Original spot-checks retain repairs |
| MODES4-01 | medium | **VERIFIED-FIXED** for both original reproductions; broader schema claim remains open |
| MODES4-02 | medium | **VERIFIED-FIXED** for the original reproduction; broader reveal claim remains open |
| MODES5-01 | medium | **OPEN** — cached feedback permits immediate repeat evidence |
| MODES5-02 | low | **OPEN** — PBQ re-answer bypasses feedback/reveal guards |
| MODES5-03 | low | **OPEN** — accepted PBQ numeric corruption crashes scoring |

**Overall verdict: FAIL**