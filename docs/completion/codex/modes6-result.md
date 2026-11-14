The original **MODES5-01..03 scenarios are VERIFIED-FIXED**. The broader structural claims are **STILL OPEN**. I found three medium and three low findings.

I read `CLAUDE.md`, the specification, repair notes, prior audit results, and evidence-policy background. No files were modified, `data/user/` was not accessed, and no git write commands were run. All persistence probes used synthetic in-memory storage.

I first reran the original MODES5 code. Exact output:

```text
MODES5-01 original
NameError: name 'revealed' is not defined
MODES5-02 original
status: in_progress feedback: end
ledger before reanswer: 0
SessionError: Feedback for this session comes at the end.
MODES5-03 original
SessionError: /tmp/spe-modes6-nonexistent/test_sessions.json is malformed (custom_quiz: invalid response 1.max); it was left untouched. Move it aside to start again.
MODES5-01 adapted dependencies/reference
cached feedback rendered: 1
ledger ages days: [8, 0]
immediate repeat blocker: revealed_repeat
```

For MODES5-01, the original AST extraction lacked the page’s new `revealed` dependency. Supplying that dependency and replacing the cached payload with its new index reference verified the repair.

MODES1–4 spot-checks retained their original repairs:

| Scenario | Observed output |
|---|---|
| Unanswered final review | `revealed item selected as unseen: False`; `repeat evidence blocker: revealed_repeat` |
| Revised fixed-form submission | `SessionError: Q0001 was revised after it was shown, so this answer was not graded or recorded; the item is skipped.` |
| Held/retired Sequential resume | `dropped` in both cases |
| Failed terminal exposure write | `retry ledger rows: 1`; `positive evidence blocker: revealed_repeat` |
| Removed question | Saved accuracy remained `50.0`; `weak concepts: 1` |
| Missing Sequential concept | `SessionError: ... (1.1.current is missing concept_id) ...` |
| Malformed PBQ tasks | `SessionError: ... (custom_quiz: invalid response 1.result) ...` |
| Deferred review eight days later | `answered item ledgered at finish: True`; `immediate repeat blocker: revealed_repeat` |

The following reproductions share this prelude. It loads the previous audit’s in-memory harness, which runs the real JSON parser and document validator while intercepting writes:

```bash
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 \
SPE_DATA_DIR=/tmp/spe-modes6-nonexistent python3 -
```

```python
import ast, json, re
from pathlib import Path
from types import SimpleNamespace

source = Path("docs/completion/codex/modes5-result.md").read_text()
exec(re.findall(
    r"^```python\n(.*?)^```$", source, re.M | re.S
)[0])

from security_plus_engine import (
    adaptive_session, mock_exam, reveal_gate as gate,
)
```

**MODES6-01 — medium — OPEN: Adaptive Session loses the shown content version and does not revalidate cached questions**

Adaptive Session saves an item ID without its shown fingerprint. On submission, it reloads the current bank object and records that object’s fingerprint. A changed key can therefore turn an answer that was wrong on the displayed version into accepted correct evidence.

Its cached-feedback reference also omits the fingerprint and saved verdict. Later rendering can contradict the recorded result. A cached question that becomes retired is still displayed.

Evidence: [web_app.py:544](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:544), [web_app.py:568](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:568), [web_app.py:572](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:572), and [web_app.py:581](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:581). The gate checks versions only when the optional fingerprint is supplied: [reveal_gate.py:34](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/reveal_gate.py:34).

This drives the actual page function, replacing only Streamlit and persistence:

```python
node = next(
    n for n in ast.parse(
        Path("src/security_plus_engine/web_app.py").read_text()
    ).body
    if isinstance(n, ast.FunctionDef) and n.name == "page_adaptive"
)

class Rerun(Exception):
    pass

with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
    chosen = q.correct_answer % len(q.options) + 1
    state = {
        "step": {
            "kind": "question", "question_id": q.question_id,
            "explanation": "synthetic chosen step",
            "source": {"source": "bank", "provisional": False},
        },
        "result": None, "attempt_id": "adaptive-a",
        "session_id": "adaptive-s", "objective": q.objective_id,
        "answered": 0, "next": None,
    }
    rendered, displayed = [], []
    say = lambda *a, **k: None
    st = SimpleNamespace(
        session_state={"adaptive": state},
        header=say, caption=say, markdown=say, info=say,
        warning=say, success=say,
        button=lambda *a, **k: False,
        rerun=lambda: (_ for _ in ()).throw(Rerun()),
    )
    ns = {
        "st": st, "ws": ws, "gate": gate,
        "_now": lambda: datetime.now(timezone.utc),
        "load_history": ws.read_history,
        "load_pbq_history": ws.read_pbq_history,
        "load_exposure_map": ws.exposure_map,
        "question_header": lambda q: displayed.append(q),
        "answer_form": lambda *a: None,
        "revealed": lambda fn, *a, **kw: fn(*a, **kw),
        "show_feedback": lambda fb: rendered.append(fb),
        "show_hold_note": say,
    }
    exec(compile(ast.Module(body=[node], type_ignores=[]),
                 "web_app.py", "exec"), ns)

    ns["page_adaptive"]()
    print("initial display:", displayed[-1].question_id)

    revised = replace(q, correct_answer=chosen)
    with patch.object(engine, "QUESTIONS", [revised]):
        ns["answer_form"] = lambda *a: (chosen, "sure")
        try:
            ns["page_adaptive"]()
        except Rerun:
            pass
        row = rows[-1]
        print("answer wrong on displayed version:",
              chosen != q.correct_answer)
        print("saved correct / shown fingerprint / current fingerprint:",
              row["correct"],
              row["content_fingerprint"] == evidence.content_fingerprint(q),
              row["content_fingerprint"]
              == evidence.content_fingerprint(revised))
        ctx = evidence.build_context(
            [revised], [row], now=datetime.now(timezone.utc),
            revisions={q.question_id: [{
                "revised_at": datetime.now(timezone.utc)
                              - timedelta(seconds=1),
                "invalidates_prior_evidence": True,
                "invalidated_fingerprints": [
                    evidence.content_fingerprint(q)
                ],
            }]},
        )
        print("evidence blocker:", ctx.verdict(row).blocker)

    with patch.object(engine, "QUESTIONS", [q]):
        ns["page_adaptive"]()
        print("saved verdict / cached-page verdict:",
              row["correct"], rendered[-1]["correct"])

    state["result"] = None
    ns["answer_form"] = lambda *a: None
    with patch.object(engine, "QUESTIONS", [replace(q, retired=True)]):
        ns["page_adaptive"]()
        print("retired item displayed:", displayed[-1].retired)
```

Exact output:

```text
initial display: Q0001
answer wrong on displayed version: True
saved correct / shown fingerprint / current fingerprint: True False True
evidence blocker: None
saved verdict / cached-page verdict: True False
retired item displayed: True
```

The existing default also allows an unreviewed fallback, contrary to this audit’s explicit never-served requirement. Its evidence is correctly marked provisional.

Evidence: [sourcing.py:141](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/sourcing.py:141).

```python
with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS
             if ts.eligible_mcq(q) and q.difficulty == "medium")
    bad = replace(
        q, question_id="Q-AUDIT-DRAFT",
        content_review={"status": "agent_draft"},
    )
    step = adaptive_session.start(
        [bad], [], [], datetime.now(timezone.utc),
        bad.objective_id, exposures={},
    )
    print("draft selected:", step.question_id)
    print("provisional:", step.source["provisional"])
```

```text
draft selected: Q-AUDIT-DRAFT
provisional: True
```

Expected: retain the shown fingerprint and saved verdict; revalidate eligibility and holds before redisplay and submission; refuse changed versions before recording. Under the requested eligibility rule, exhaustion should not serve drafts.

**MODES6-02 — medium — OPEN: Open quiz showings are absent from shared Adaptive and mock exposure accounting**

`mark_shown` records exposure only inside the session document. `open_showings` incorporates it into fixed-form and Sequential selection, but the shared exposure map and mock assembly do not read it.

Consequently, an unanswered question currently displayed in Objective Test can be selected by Adaptive Session and labelled unseen by Mock Exam. A subsequent positive answer receives no prior-exposure blocker.

Evidence: [test_sessions.py:848](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:848), [test_sessions.py:862](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:862), and [web_service.py:347](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:347).

```python
with ExitStack() as s:
    docs, rows = memory(s)
    q = next(q for q in engine.QUESTIONS
             if ts.eligible_mcq(q) and q.difficulty == "medium")
    with patch.object(engine, "QUESTIONS", [q]):
        state = ts.start_session(ts.build_session(
            "all", 1, seed=1, mode="objective_test"
        ))
        state = ts.mark_shown(state, 0)
        print("open quiz has shown item:",
              q.question_id in ts.open_showings())
        print("shared exposure map has item:",
              q.question_id in ws.exposure_map())

        step = adaptive_session.start(
            [q], [], [], datetime.now(timezone.utc),
            q.objective_id, exposures=ws.exposure_map(),
        )
        print("adaptive selects same item:",
              step.question_id == q.question_id)

        form = mock_exam.assemble_form(
            [q], [], [], [], mock_exam.load_profile(), seed=1,
            total_items=1, pbq_count=0,
            exposure_ledger=ws.read_exposure_ledger(),
        )
        print("mock labels shown item unseen:",
              form["items"][0]["unseen"])

        record, _ = ws.record_attempt(
            q, q.correct_answer, "sure", "other-mode"
        )
        print("other-mode evidence blocker:",
              ws.evidence_context(rows).verdict(record).blocker)
```

Exact output:

```text
open quiz has shown item: True
shared exposure map has item: False
adaptive selects same item: True
mock labels shown item unseen: True
other-mode evidence blocker: None
```

Expected: pending showings must participate in shared cross-mode exposure accounting, with an owning-attempt/sitting distinction so the learner’s own first answer remains eligible. This reproduces an exposure-accounting gap; it does not claim that displaying an unanswered prompt reveals its key.

**MODES6-03 — medium — OPEN: Mock answer review omits every PBQ solution**

The mock cache strips PBQ grades. The gate rebuilds review rows only for MCQs, so the post-submission page provides no PBQ task explanations, solutions, or debrief.

Evidence: [test_sessions.py:1593](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1593), [test_sessions.py:1617](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1617), [web_app.py:815](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:815), and [web_app.py:910](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:910).

```python
with ExitStack() as s:
    docs, rows = memory(s)
    profile = mock_exam.load_profile()
    form = mock_exam.assemble_form(
        engine.QUESTIONS, list(ts.load_pbqs().values()),
        [], [], profile, seed=42,
    )
    sitting = mock_exam.MockExamSession(
        form, datetime.now(timezone.utc)
    )
    sitting.submit(datetime.now(timezone.utc))
    result = mock_exam.score_session(
        sitting, ws.questions_by_id(), ts.load_pbqs(), profile
    )
    compact = ts.mock_display_record(result)
    review = gate.mock_review(compact)

    print("scored MCQs/PBQs:",
          sum(r["kind"] == "mcq" for r in result["items"]),
          sum(r["kind"] == "pbq" for r in result["items"]))
    print("raw PBQ solutions:",
          sum("result" in r for r in result["items"]))
    print("cached PBQ solutions:",
          sum("result" in r for r in compact["items"]))
    print("gate review MCQs/PBQs:",
          sum(r["kind"] == "mcq" for r in review["review"]),
          sum(r["kind"] == "pbq" for r in review["review"]))
```

Exact output:

```text
scored MCQs/PBQs: 87 3
raw PBQ solutions: 3
cached PBQ solutions: 0
gate review MCQs/PBQs: 87 0
```

Expected: after submission, the gate should reconstruct version-correct PBQ feedback from saved references and provide its task explanations and debrief.

**MODES6-04 — low — OPEN: Public review entrypoints bypass reveal policy, and the AST scan does not enforce exclusivity**

`score_session` remains a public feedback producer that returns keys without recording exposure. The gate’s whole-session review also permits an unfinished end-feedback session, although its item-feedback entrypoint correctly refuses it.

Evidence: [test_sessions.py:1078](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1078), [test_sessions.py:1143](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1143), and [reveal_gate.py:77](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/reveal_gate.py:77).

```python
with ExitStack() as s:
    docs, rows = memory(s)
    state = ts.start_session(ts.build_session(
        "all", 1, seed=1, feedback="end"
    ))
    print("status / policy:",
          state["status"], state["settings"]["feedback"])
    print("score_session returns key:",
          "correct_answer" in ts.score_session(state)["review"][0])
    print("ledger before gate:", len(ws.read_exposure_ledger()))
    print("session_review gate returns key:",
          "correct_answer" in gate.session_review(state)["review"][0])
    print("ledger after gate:", len(ws.read_exposure_ledger()))
```

Exact output:

```text
status / policy: in_progress end
score_session returns key: True
ledger before gate: 0
session_review gate returns key: True
ledger after gate: 1
```

The scanner additionally misses direct state updates, aliased producers, dynamic field reads, and overwritten “gated” variables.

Evidence: [test_reveal_gate.py:54](/home/kassemi/projects/security-plus-engine/tests/test_reveal_gate.py:54), particularly the permanent variable-name tracking and exclusion of `session_state.update` at line 101.

```python
from tests.test_reveal_gate import scan

examples = {
    "dynamic field read":
        "def p(q):\n"
        "    st.markdown(getattr(q, 'correct_answer'))\n",
    "alias feedback producer":
        "def p(q):\n"
        "    f = ws.feedback\n"
        "    st.write(f(q, 1))\n",
    "gate value overwritten":
        "def p(s):\n"
        "    r = gate.session_review(s)\n"
        "    r = s['result']\n"
        "    show_review_row(r, 1)\n",
    "dict update cache":
        "def p(q):\n"
        "    fb = gate.question_feedback(q, 1)\n"
        "    st.session_state.update(result=fb)\n",
}
print("current page scan:", scan(
    Path("src/security_plus_engine/web_app.py").read_text()
))
for name, source in examples.items():
    print(name + ":", scan(source))
```

Exact output:

```text
current page scan: []
dynamic field read: []
alias feedback producer: []
gate value overwritten: []
dict update cache: []
```

Expected: all public displayable-review entrypoints should enforce reveal policy and accounting. The scan should reject these demonstrated bypass forms.

I did not establish a normal current-page route to premature fixed-form feedback; this finding concerns service entrypoints and the claimed structural enforcement.

**MODES6-05 — low — OPEN: Malformed mock recovery raises uncaught TypeError**

The mock validator detects malformed state, then passes that same malformed object into exposure recovery without sufficient shape checks. Corrupt `responses` or `form.items` therefore crashes recovery before the domain error reaches the page.

Evidence: [web_service.py:509](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_service.py:509), [evidence.py:411](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:411), and [evidence.py:413](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/evidence.py:413). The page catches `HistoryError`: [web_app.py:833](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/web_app.py:833).

This supplies synthetic file contents and prohibits archive writes:

```python
for field in ("responses", "form.items"):
    with ExitStack() as s:
        docs, rows = memory(s)
        q = next(q for q in engine.QUESTIONS if ts.eligible_mcq(q))
        state = {
            "form": {
                "exam_code": "SY0-701", "seed": 1,
                "duration_minutes": 90,
                "items": [{
                    "id": q.question_id, "kind": "mcq", "unseen": True
                }],
            },
            "started_at": datetime.now(timezone.utc).isoformat(),
            "responses": {}, "confidence": {},
            "flagged": [], "position": 0,
        }
        if field == "responses":
            state["responses"] = 1
        else:
            state["form"]["items"] = 1

        path = Path(
            "/tmp/spe-modes6-nonexistent/mock_exam_in_progress.json"
        )
        raw = json.dumps(state)
        s.enter_context(patch.object(
            Path, "exists", lambda p: p == path
        ))
        s.enter_context(patch.object(
            Path, "read_text",
            lambda p, *a, **kw:
                raw if p == path else real_text(p, *a, **kw),
        ))
        s.enter_context(patch.object(
            ws.os, "link", side_effect=AssertionError("write attempted")
        ))
        s.enter_context(patch.object(
            Path, "unlink",
            side_effect=AssertionError("write attempted"),
        ))

        print("mock corruption:", field)
        try:
            ws.load_mock_progress(
                path, question_ids={q.question_id}, pbq_ids=set()
            )
        except Exception as e:
            print(type(e).__name__ + ":", e)
        print("storage unchanged:", path.read_text() == raw)
```

Exact output:

```text
mock corruption: responses
TypeError: 'int' object is not iterable
storage unchanged: True
mock corruption: form.items
TypeError: object of type 'int' has no len()
storage unchanged: True
```

Expected: preserve the malformed document and return a handled `HistoryError` or `SessionError`. No learner-data loss was demonstrated.

**MODES6-06 — low — OPEN: The boundary reports “nothing was written” after committing the answer and reveal**

Feedback construction occurs after the attempt and session writes. Inside `question_feedback`, it also occurs after the reveal write. An unexpected feedback-computation exception therefore becomes a `SessionError` claiming zero writes when all three records have already been committed.

Evidence: [test_sessions.py:993](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:993), [test_sessions.py:1005](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1005), [reveal_gate.py:40](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/reveal_gate.py:40), and [test_sessions.py:1640](/home/kassemi/projects/security-plus-engine/src/security_plus_engine/test_sessions.py:1640).

This is explicit fault injection into feedback construction:

```python
with ExitStack() as s:
    docs, rows = memory(s)
    state = ts.start_session(ts.build_session("all", 1, seed=1))
    q = ws.questions_by_id()[state["items"][0]["id"]]

    with patch.object(
        ws, "feedback", side_effect=RuntimeError("feedback failure")
    ):
        try:
            ts.answer_mcq(state, 0, q.correct_answer, "sure")
        except Exception as e:
            print(type(e).__name__ + ":", e)

    print("history rows:", len(rows))
    print("saved responses:",
          len(ts.load_session(state["mode"])["responses"]))
    print("ledger rows:", len(ws.read_exposure_ledger()))
```

Exact output:

```text
SessionError: question_feedback refused unusable saved data or input (RuntimeError: feedback failure); nothing was written.
history rows: 1
saved responses: 1
ledger rows: 1
```

Expected: perform fallible feedback computation before commit, or distinguish post-commit display failure and truthfully report that the answer was saved. This probe demonstrates the false zero-write guarantee; it does not demonstrate evidence inflation or lost learner data.

The seven-mode reassessment is bounded by the executed tests and probes:

| Mode | Assessment |
|---|---|
| Sequential Learning | Selected order, reviewed F→U→A→Adv progression, remediation, guess handling, resume, holds and revision checks passed. |
| Objective Test | Filtering, uniqueness, shortfall, scoring and explanations passed; open-showing accounting has MODES6-02. |
| Domain Test | Objective spreading and breakdowns passed; shares MODES6-02. |
| Mixed Practice | Balanced/exam-weighted selection and breakdowns passed; shares MODES6-02. |
| Adaptive Session | MODES6-01 and MODES6-02 remain open. |
| Mock Exam | Default 90 items/90 minutes, weighted assembly, navigation and submission-only scoring passed selected tests. Normal-page reveal policy and disclaimer inspected. MODES6-02/03/05 remain open. |
| Custom Quiz | Scope union, difficulty, PBQs, shortfall and item-level deferred feedback passed; shared service findings apply. |

The new fixed-form and Sequential answer paths continue to use the existing attempt writers. Selected tests retained retired-item exclusion, provisional/pre-revision exposure-only treatment, repeat blocking and conservative mastery. The Adaptive shown-version counterexample remains an evidence-integrity exception.

The completed mutation run used the repair fixture’s **every dictionary field and every list index**, all 18 mutation shapes, real parsing, real consumers and intercepted in-memory writes. Only unchanged reference data was cached. Exact output:

```text
sessions paths: 249 mutations: 4482
progress: 4482 accepted: 801 rejected: 3681 operations: 7984 failures: 0
objectives paths: 27 mutations: 486
progress: 4968 accepted: 850 rejected: 4118 operations: 8125 failures: 7
final: 4968 850 4118 8125 failures: 7
```

The seven zero-write counterexamples were intentional Sequential withdrawals for unknown IDs or changed/unknown fingerprints. They cleared the current item and recorded exposure before raising `SessionError`; no attempt was recorded. They are not evidence of learner-data loss, but they disprove an unconditional “every refusal writes nothing” claim.

The repository property test now walks every list index, but its coverage remains narrower than “every persisted field/every entrypoint”:

- Its fixtures omit mock progress.
- Its consumer runner answers only MCQs: [test_modes_repair5.py:226](/home/kassemi/projects/security-plus-engine/tests/test_modes_repair5.py:226).
- Its file snapshots omit PBQ history: [test_modes_repair5.py:190](/home/kassemi/projects/security-plus-engine/tests/test_modes_repair5.py:190).
- Cached Adaptive references are tested for later exposure, without testing preservation of the shown content version.

Tests executed:

| Run | Exact result |
|---|---|
| Core modes, real parsing/writers with virtual file I/O; assertions unchanged | `Ran 42 tests in 17.825s` — `OK` |
| Reveal-gate, selected repair3/4, repair5 numeric/boundary tests | `Ran 29 tests in 14.438s` — `OK` |
| Repair1/2 with virtual file I/O | `Ran 26 tests in 9.687s` — `OK` |
| Mock/readiness, evidence-context scans and web-mode suite | `Ran 32 tests in 1.579s` — `OK (skipped=15)` |
| Read-only CDX501 shown-version regressions | `Ran 2 tests in 0.055s` — `OK` |

The 15 web-mode tests skipped because Streamlit is unavailable in the system interpreter. Actual filesystem permission preservation, concurrent writes, full process-restart persistence, Playwright and the attainability simulation were not executed. Locking, atomic replacement and `preserve_mode=True` in the session writer were inspected.

The core assertions are meaningfully behavioral. Disabling eligibility filtering or explanations produced:

```text
eligibility mutation: tests=1 failures=1 errors=0
explanation mutation: tests=1 failures=1 errors=0
```

| Finding/claim | Severity | Verdict |
|---|---|---|
| MODES5-01..03 original scenarios | — | **VERIFIED-FIXED** |
| MODES1–4 original spot-checks | — | **VERIFIED-FIXED** |
| Reveal gate is exclusive and structurally enforced | — | **STILL OPEN** |
| Every persisted field/refusal is safely bounded with zero writes | — | **STILL OPEN** |
| MODES6-01 — Adaptive shown-version and eligibility gaps | medium | **OPEN** |
| MODES6-02 — Open showings missing from shared exposure | medium | **OPEN** |
| MODES6-03 — Mock PBQ review omitted | medium | **OPEN** |
| MODES6-04 — Review entrypoint and scanner bypasses | low | **OPEN** |
| MODES6-05 — Malformed mock recovery crashes | low | **OPEN** |
| MODES6-06 — False zero-write boundary guarantee | low | **OPEN** |

**Overall verdict: FAIL**