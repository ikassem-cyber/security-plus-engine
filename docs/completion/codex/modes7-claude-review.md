# Seven-mode audit, cycle M7: independent Claude review (NOT a Codex audit)

- **Reviewer:** an independent, adversarial, read-only Claude review. It covers the scope of Codex cycle M7, which the
  provider refused. **This is not a Codex audit.** The reviewer did not implement or repair any of this code.
- **Snapshot id:** `snap-m7-c8-20261109-1805`
- **Manifest sha256** (computed by this reviewer): `9a166cc708ba01cec7f541e083cc2e752b0eed4c7482d6ede4af0154cf461019`
  for `docs/completion/codex/snap-m7-c8-20261109-1805.MANIFEST.sha256`.
  - The copy next to the snapshot (`scratchpad/snapshots/`) and the copy in the repo are byte-identical.
  - `sha256sum -c` over the snapshot passes all 1334 entries. The only files outside the manifest are `__pycache__/*.pyc`.
  - Note: `prompt-modes7.md` and the manifest are **not** inside the snapshot, although the prompt says they are present
    there. The scope was therefore read from the repo copy `docs/completion/codex/prompt-modes7.md`
    (sha256 `0aa01a2f…079e76d`, mtime 18:05, the same as the snapshot).
- **Scope:** `prompt-modes7.md`, followed in full. Planner is out of scope. `data/user` was not read.
- **Method:**
  - Every probe ran from a temp cwd, with `PYTHONPATH=<snapshot>/src`, `PYTHONDONTWRITEBYTECODE=1` and a fresh
    `SPE_DATA_DIR=$(mktemp -d …/scratchpad/spe-m7-XXXX)`.
  - Probes used real files in that temp dir: the real parser, real writers and real ledger.
  - Pages were driven through the real `web_app` functions. The harness put a recording fake `streamlit` module in
    `sys.modules` and executed `web_app.py` without its trailing `run()`.
  - Harness and probe scripts: `scratchpad/m7review/*.py` (shared `harness.py`; `run.sh` makes a fresh data dir per run).
  - No snapshot file was modified.

## 1. MODES6-01..06, re-verified with this reviewer's own reproduction code

| Finding | This reviewer's exact output (abridged to the decisive lines) | Verdict |
|---|---|---|
| MODES6-01 Adaptive shown version / revalidation | see below | **VERIFIED-FIXED** for version/verdict/retired. The draft part changes form; see MODES7-05 |
| MODES6-02 open quiz showings in shared exposure | `shared exposure_map has item: True` / `adaptive_session.start picks it: False` / `page-level adaptive problem: open_elsewhere` / `mock (page ledger) labels unseen: False` / `other-mode answer blocker: revealed_repeat`; owner's own first answer: `blocker: None` | **VERIFIED-FIXED** for fixed-form/Sequential showings. Adaptive's own showings are still absent; see MODES7-03 |
| MODES6-03 mock PBQ solutions | Codex scenario (submitted unanswered): `gate review MCQ/PBQ rows: 87 3 \| PBQ rows with result: 0`. Answered PBQ: the review row carries `result`, but the page **crashes** (`KeyError 'score'`) | **STILL OPEN**; see MODES7-01 |
| MODES6-04 verdict-only service / unfinished review / scanner | `score_session review row has key / explanations: False False`; `session_review refused: This session's answers are revealed only when it is finished.`; `ledger rows: 0`; question_feedback without a shown fp is refused; Codex's 4 scanner examples are now reported | **VERIFIED-FIXED** for the reported instances. New blind spots: see MODES7-04 |
| MODES6-05 malformed mock recovery | 11 corruptions (responses=1, form.items=1, items=[1], form=1, root=list, …): every one `HistoryError (handled)` with original bytes preserved (moved aside). 15 more through the real `page_mock`: none crashed, original preserved | **VERIFIED-FIXED** |
| MODES6-06 truthful boundary | `SessionError: answer_mcq refused … (RuntimeError: feedback failure); nothing was written. \| wrote = False` / `history rows: 0 \| saved responses: 0 \| ledger rows: 0`. A ledger failure after commit gives `Your answer was saved, but its feedback is withheld … \| wrote = True`. A session-write failure after the history write gives `… some changes had already been saved … \| wrote = True` | **VERIFIED-FIXED** |

MODES6-01 drive of the real `page_adaptive` (`r01.py`). Exact output:

```text
1 initial display: Q0014 shown_fp set: True
2 revised-key submit: history rows: 0 | last error: []
3 unchanged submit: rows 1 saved correct: False fp==shown: True
4 cached render after revision: ['Feedback withheld: Q0014 was revised after it was answered (or the version shown is unknown); its feedback is withheld (your saved result stands).', 'Your saved result: **[Wrong]** (as recorded).']
5 retired item displayed: False | warning: ['Q0014 is no longer an eligible reviewed item (retired, unreviewed or removed), so it is not shown; the next item is chosen instead.']
6 adaptive_session.start with only a draft -> question: Q-AUDIT-DRAFT
6b page start with draft-only bank -> state: Q-AUDIT-DRAFT
   draft displayed: False | warning: ['Q-AUDIT-DRAFT is no longer an eligible reviewed item (retired, unreviewed or removed), so it is not shown; the next item is chosen instead.']
```

Line 2 explained: after the key was changed, the page withheld the item before display. Nothing was graded or
saved.

### Spot-checks of MODES1–5 (`spot.py`). Exact output:

```text
MODES1-01 unanswered item revealed in review has key: True | ledgered: True
MODES1-01/4-02 later answer blocker: revealed_repeat
MODES1-02: Q5031 was revised after it was shown, so this answer was not graded or recorded;
MODES3-01 accuracy before/after removal: 50.0 50.0
MODES5-02 first answer (end mode) feedback: None
MODES5-02 re-answer: Feedback for this session comes at the end.
MODES5-03: /tmp/…/test_sessions.json is malformed … | file untouched: True
```

More spot-checks:
- MODES5-01: a cached re-render goes through the gate on every render. Adaptive is shown above. For fixed-form, the
  gate is called from `_session_in_progress` (`web_app.py:1378`).
- MODES3-02: a revised mock PBQ/MCQ is withheld in review (`gate review of that PBQ: ['revised']`).

All retain their repairs.

### Attempts to defeat the structural claims

**Reveal gate.** It is not defeated on any current page route. Defeated as a structural guarantee: see MODES7-04.
- The gate's public pure builders (`content_row`, `prepare_question`, `review_entry`, `review_rows`, `prepare_pbq`)
  return keys and record nothing.
- The scanner accepts any `gate.*(…)` call as gated, and misses 9 further forms.

**Persisted sessions.** Not defeated. Method (`r15.py`):
- 15 targeted corruptions of `test_sessions.json` / `sequential_progress.json`. Examples: `shown` keys `'99'`, `'-1'`,
  `'01'`, `' 2'`, `'2.0'`, a full-width digit and an Arabic digit; naive or garbage times; duplicated item and attempt
  ids.
- Each was run through 7 consumers: exposure_map, evidence_context, open_showings, next_item, build in another mode,
  mock ledger rows and Sequential next.

Result: every case was either `refused` (handled SessionError/HistoryError) or `ok`. There were 0 crashes and
`files_changed=False` in every case.

Two accepted values carry no demonstrated harm:
- a future `shown` time;
- a Sequential current item missing `shown_at`. That item is then left out of `open_showing_exposures` (legacy shape).

## 2. Findings

**MODES7-01 — high — OPEN: Mock result page crashes whenever an answered PBQ is reviewed; PBQ solutions are still never shown (MODES6-03 not fixed)**

Evidence:
- `reveal_gate.review_rows` builds a mock PBQ row as `dict(ref)` plus `result` (`reveal_gate.py:86-99`).
- `ts.mock_review` refs carry `points`/`max`, not `score` (`test_sessions.py:1588-1592`).
- `show_review_row` reads `row['score']` for every answered PBQ (`web_app.py:1231-1233`).
- `page_mock` renders the full review inside an expander. Expander bodies always execute, so the crash happens before
  the "Close result" button (`web_app.py:883-889`).
- The mock tests stub `show_review_row` (`tests/test_modes_repair3.py:118`, `tests/test_modes_repair4.py:176`), so no
  test renders a mock PBQ row.
- For an unanswered mock PBQ, `regrade` returns None (`reveal_gate.py:192-193`). The row then carries neither a
  solution nor a withheld note. This is Codex's original scenario.

Reproduction (`r03b.py`):
1. Assemble a real 10-item form with 1 PBQ and answer the PBQ.
2. Submit and score with `mock_exam.score_session`.
3. Put `ts.mock_display_record_with_inputs(...)` in session state.
4. Call the real `web_app.page_mock()`.

Exact output:

```text
answered PBQ review row keys: ['answered', 'chosen', 'concept_id', 'confidence', 'correct', 'id', 'index', 'kind', 'max', 'objective_id', 'points', 'result', 'saved_fingerprint']
page_mock raised: KeyError 'score'
  File ".../web_app.py", line 1233, in show_review_row
ledger rows after crashed render (reveals recorded): 10
render 0 crash again: KeyError 'score' | result still kept: True
render 1 crash again: KeyError 'score' | result still kept: True
```

The unanswered case (`r03.py`, Codex's MODES6-03 scenario), exact output:

```text
MODES6-03 gate review MCQ/PBQ rows: 87 3 | PBQ rows with result: 0
```

Control: a Custom Quiz with an answered PBQ renders correctly (`r16.py`:
`custom quiz results with answered PBQ: rendered OK; PBQ solution shown: True`). The crash is specific to the mock.

Expected:
- After submission, the default 90-item mock (3 PBQs) shows the full review, including each PBQ's solutions and
  debrief, and stays closable.
- An unanswered PBQ is explained like an unanswered MCQ, or carries an explicit note.

Why high: the crash hits the normal path of mode 6 (any answered PBQ). It removes the required post-submission
explanations, and the result cannot be closed in that session. No learner data is lost: mock history and PBQ attempts
were already saved.

**MODES7-02 — medium — OPEN: Mock (and PBQ Practice) grade and record a PBQ version other than the one shown**

Evidence:
- `assemble_form` now stores each PBQ's shown `content_fingerprint` (`mock_exam.py:103-105`). However,
  `mock_exam.score_session` grades the current PBQ and never compares fingerprints (`mock_exam.py:192-201`).
- `page_mock` records that grade as PBQ evidence with `ws.record_pbq_attempt` (`web_app.py:896-903`). The record holds
  no fingerprint (`pbq.py:752-760`).
- PBQ evidence is invalidated only by the content-revision ledger (`evidence.py:181-183`).
- PBQs are re-read from disk on every render (`pbq.load_pbqs`, `pbq.py:51-63`), so an edit during a sitting takes
  effect without a restart.
- The fixed-form `answer_pbq` refuses exactly this case (`test_sessions.py:1076-1078`, MODES1-02).
- `page_pbq` keeps `shown_fp` but records `pbq_engine.grade(item, …)` without comparing it (`web_app.py:775-778`).

Reproduction (`r08.py`):
1. Build a real form with 1 PBQ and answer task 0.
2. Edit the PBQ during the sitting: retitle it, then re-key task 0 to the learner's input.
3. Score and record as the page does.
4. Judge the record with the shared evidence rule.

Exact output:

```text
form shown fp == current fp before edit: True
score_session PBQ row flags version change: False | has content_fingerprint: False
PBQ attempt recorded: True | record has fingerprint: False
gate review of that PBQ: ['revised']
task kind: multi_select | solution type: list
task-0 score on version SHOWN: 0.8 / 4 | on edited version (recorded): 4 / 4
evidence verdict of recorded mock PBQ attempt: eligible = True blocker = None
```

Expected (the CDX5-01 / MODES1-02 rule applied to mock and PBQ Practice PBQs):
- Grade only the version shown.
- When the shown fingerprint differs, record nothing as evidence (exposure only) and mark the row. The review layer
  already classifies the row as `revised`, which contradicts the eligible evidence recorded for it.

**MODES7-03 — medium — OPEN: Adaptive Session showings left unanswered leave no exposure (the MODES6-02 / CX-7 class, mode 5)**

Evidence:
- `page_adaptive` displays the prompt and options (`web_app.py:597-598`). The only record of the showing is
  `st.session_state["adaptive"]`, which is not persisted.
- "End session" / "Choose another question" discard it (`web_app.py:575-583`, `626-628`). Nothing reaches the ledger,
  `open_showing_exposures` or `ws.exposure_map`.
- Fixed-form (`mark_shown`), Sequential (`current.shown_at`/drop) and the mock (`save_mock_progress`, CX-7) all record
  such showings.
- The round-6 note claims MODES6-02 was "applied uniformly; modes 5 and 6 included". The mock reads the same ledger and
  open showings (`web_app.py:920`).

Reproduction (`r09.py`): the real page displays Q0014, then the learner presses "End session" without answering.
Exact output:

```text
Adaptive Session displayed: ['Q0014']
session ended without answering: True
ledger rows for item: 0 | in exposure_map: False
mock labels it unseen: True
later first answer blocker: None
```

Expected: an Adaptive Session item that was displayed but not answered becomes a showing in the shared exposure
source, either while it is open (with an owner attempt) or when the session ends. The mock's "unseen", "prefer unseen"
in the other modes, and the first-attempt evidence rule then treat it the same way as the other modes. This is an
exposure-accounting gap. It does not claim that the key was revealed.

**MODES7-04 — low — OPEN: The gate exposes public, non-recording feedback builders, and the AST scan treats any `gate.*` call as gated (plus other blind spots)**

Evidence:
- `reveal_gate.prepare_question`, `prepare_pbq`, `content_row`, `review_entry` and `review_rows` are public. They
  return full keys and explanations, record no reveal, and are not boundary-wrapped (`reveal_gate.py:37-105`).
- `_is_gate_call` accepts `gate.<anything>(…)` (`tests/test_reveal_gate.py:42-51`).
- The scan iterates only the top-level `FunctionDef`s and exempts any function whose name matches a renderer
  (`tests/test_reveal_gate.py:63-65`).
- No current page uses these routes. `web_app.py` calls only `question_feedback`, `pbq_feedback`,
  `session_item_feedback`, `session_review` and `mock_review`.

Reproduction (`r04.py`, the real `scan` from the snapshot's test module, plus the runtime check from `r05.py`).
Exact output:

```text
content_gate pure builder: key returned: True | ledger rows: 0
M7a gate PURE builder rendered (no reveal recorded): []
M7b gate.prepare_question rendered: []
M7c renderer alias + raw dataclass: []
M7d whole object dumped: []
M7e computed field name: []
M7f module-level page code: []
M7g method in a class: []
M7h async page: []
M7i code inside a function named like a renderer: []
```

Each line is a bypass form reported as `[]` (not caught).

Expected:
- Only the recording entry points are public; the builders are private, or the scanner allowlists only the recording
  entry points.
- The scan also covers module-level code, class and async functions, renderer aliases, whole-object dumps and
  name-shadowed renderers.

This finding concerns the claimed structural enforcement. No live bypass exists.

**MODES7-05 — low — OPEN: Adaptive Mastery still selects drafts; the page refuses them with a misleading message and "Choose another question" reselects the same draft forever**

Evidence:
- `sourcing.select_source` falls back to an unreviewed item (`sourcing.py:139-146`, `177-179`).
- The page now refuses it before display, with the text "no longer an eligible reviewed item" (`web_app.py:568-583`).
  Reselection calls the same `adaptive_session.start`, which returns the same draft.

Reproduction (`r14.py`; bank = 1 synthetic `agent_draft` item; real page and buttons). Exact output:

```text
round 0 served: Q-AUDIT-DRAFT | warning: None
round 1 served: Q-AUDIT-DRAFT | warning: Q-AUDIT-DRAFT is no longer an eligible reviewed item (retired, unrevie
round 2 served: Q-AUDIT-DRAFT | warning: Q-AUDIT-DRAFT is no longer an eligible reviewed item (retired, unrevie
```

Expected: selection for Adaptive Mastery excludes drafts, and exhaustion is reported honestly ("no reviewed item
left"). Evidence integrity is unaffected, because the draft is never displayed or recorded. The live bank has 1
unreviewed assessment item (`Q0002`, 1.2); it was not reachable through the page in this reviewer's probe.

**MODES7-06 — low — OPEN: Mock assembly does not filter PBQs by eligibility (latent: a retired or unreviewed PBQ would be served)**

Evidence:
- `page_mock` passes `list(pbqs.values())`, all PBQs (`web_app.py:923`).
- `assemble_form` filters MCQs by review status and retirement, but never PBQs (`mock_exam.py:74`, `83-85`).
- `load_mock_progress(pbq_ids=set(pbqs))` also accepts every PBQ.
- All 77 current PBQs are reviewed and none is retired (`pbqs 77 eligible 77 retired 0`), so the defect is latent.

Reproduction (`r17.py`; every PBQ made retired or `agent_draft`; real "Start mock exam" button). Exact output:

```text
PBQs served by Start mock exam: ['PBQ-0025', 'PBQ-0015', 'PBQ-0071']
eligible_pbq of each served: [False, False, False] | retired: [True, True, False]
```

Expected: the mock serves only `ts.eligible_pbq` PBQs, the same rule fixed-form sessions use.

## 3. Seven-mode re-audit (bounded by the probes and tests run)

| Mode | Assessment |
|---|---|
| Sequential Learning | Order 1.1→5.6 (28 objectives) is correct. On 2.4, two correct answers per level gave foundational→understanding→application→advanced→complete. After a wrong answer, every option is explained, and remediation is a same-concept item (or an honest "no easier item" note). Shown-version, hold and withdrawal checks hold. No new defect found. |
| Objective Test | Scope filter, no duplicates and the honest shortfall (`requested 200, available 2 … never used to fill the gap`) all pass. Shown items are ledgered. Answered and revised items are handled. Shares MODES7-03 (Adaptive showings are not seen as exposure). |
| Domain Test | Spread across 4.1–4.9 is 5/5/5/5/4/4/4/4/4. Breakdowns are saved-only (MODES3-01 holds). |
| Mixed Practice | Exam-weighted 12/22/18/28/20 matches the profile weights; balanced is 20×5. Retired Q2285/Q2341 were never served in 5×200-item plans. |
| Adaptive Mastery | MODES6-01 fixed. Open MODES7-03 (unanswered showings not exposure) and MODES7-05 (draft loop). |
| Full Mock Exam | 90 items / 90 minutes / 3 PBQs; the disclaimer is present (`MOCK_MODE_NOTE`); no key is shown during the sitting; malformed-progress recovery is fixed. Open MODES7-01 (result page crash; PBQ solutions never shown), MODES7-02 (PBQ version not enforced) and MODES7-06 (PBQ eligibility). |
| Custom Quiz | Difficulty and scope, PBQs, and end-of-session feedback (deferral and re-answer refusal) pass. The results page renders answered PBQ solutions. |

Evidence-integrity summary:
- The new modes write only through `ws.record_attempt` / `record_pbq_attempt`.
- The owner-attempt exemption works (`owner's own first answer blocker: None`).
- An other-mode answer after an open showing is blocked (`revealed_repeat`).
- The exceptions are MODES7-02 (eligible PBQ evidence from an unshown version) and MODES7-03.

## 4. Tests run (snapshot, temp cwd, fresh SPE_DATA_DIR, `PYTHONDONTWRITEBYTECODE=1`)

| Run | Exact result |
|---|---|
| `tests.test_test_sessions tests.test_reveal_gate tests.test_modes_repair6 tests.test_web_modes tests.test_mock_and_readiness` | `Ran 100 tests in 80.590s` / `OK (skipped=15)`. The 15 skips are web-mode AppTest cases (no Streamlit in the system interpreter). 0 files were written in the cwd. |
| `tests.test_modes_repair1` | `Ran 16 tests in 24.702s` / `OK` |
| `tests.test_modes_repair2` | `Ran 10 tests in 12.257s` / `OK` |
| `tests.test_modes_repair3` | `Ran 10 tests in 42.305s` / `OK` |
| `tests.test_modes_repair4.Reveal02Tests tests.test_modes_repair4.Schema01Tests` | `Ran 11 tests in 13.861s` / `OK` (0 files in cwd) |
| `tests.test_modes_repair5.Numbers03Tests` / `.Boundary02Tests` | `Ran 4 tests in 2.576s` / `OK`; `Ran 2 tests in 0.360s` / `OK` |
| `tests.test_modes_repair4.ConsumerPropertyTests` and `tests.test_modes_repair5.ExhaustivePropertyTests` (long mutation properties) | **Not completed.** The repair4 property ran for more than 14 CPU-minutes without finishing; a 240 s per-module run ended with `exit=124` (timeout) in that test. The combined repair1–5 run was terminated externally (exit 144) after 36 passing dots. No failures were observed before termination. This review's own 15-case cross-consumer corruption probe (section 1) stands in for them. |

The following were not run:
- Playwright e2e (`tools/run_e2e.sh`);
- Streamlit AppTest;
- the full core suite and the attainability simulation;
- real permission-mode and concurrency tests.

Test genuineness:
- The core tests are behavioural.
- The mock-page tests replace `show_review_row` with a no-op (`test_modes_repair3.py:118`, `test_modes_repair4.py:176`).
  The `test_modes_repair6` PBQ test asserts the gate output only, never the render. This is why MODES7-01 passes every
  test.

## 5. Summary

| ID | Severity | Status | Title |
|---|---|---|---|
| MODES6-01 | medium | VERIFIED-FIXED (draft aspect → MODES7-05) | Adaptive shown version / revalidation |
| MODES6-02 | medium | VERIFIED-FIXED (Adaptive's own showings → MODES7-03) | Open quiz showings in shared exposure |
| MODES6-03 | medium | **STILL OPEN** (→ MODES7-01) | Mock PBQ solutions |
| MODES6-04 | low | VERIFIED-FIXED (new blind spots → MODES7-04) | Verdict-only service, unfinished review, scanner |
| MODES6-05 | low | VERIFIED-FIXED | Malformed mock recovery |
| MODES6-06 | low | VERIFIED-FIXED | Truthful boundary |
| MODES1–5 spot-checks | — | VERIFIED-FIXED | — |
| MODES7-01 | high | OPEN | Mock result page crashes on answered PBQ; PBQ solutions never shown |
| MODES7-02 | medium | OPEN | Mock / PBQ Practice grade and record an unshown PBQ version |
| MODES7-03 | medium | OPEN | Adaptive Session unanswered showings leave no exposure |
| MODES7-04 | low | OPEN | Public non-recording gate builders; scanner blind spots |
| MODES7-05 | low | OPEN | Adaptive selects drafts; refusal loop with misleading text |
| MODES7-06 | low | OPEN | Mock PBQs not filtered by eligibility (latent) |

**Overall verdict: FAIL**
