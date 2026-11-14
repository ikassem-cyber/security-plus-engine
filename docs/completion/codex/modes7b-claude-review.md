# Seven-mode audit, cycle M7 (re-run): independent Claude M7 review (owner-approved substitute for Codex)

- **Reviewer:** an independent, adversarial, read-only Claude reviewer. It has never implemented, repaired or previously
  reviewed this code. The owner approved this review as an equivalent to Codex for M7 only. **It is not a Codex audit.**
- **Snapshot:** `snap-c9-m7b-20261110`.
- **Manifest:** `scratchpad/snapshots/snap-c9-m7b-20261110.MANIFEST.sha256`, sha256
  `2087ee5ef05a88cc9b37e4af4476e2d574e31480f5df14f05c401b396611f52c`, 1542 entries.
  - `sha256sum -c` passes every entry. The snapshot holds exactly 1542 files outside `__pycache__`.
  - Every file this review relies on is `OK`: `reveal_gate.py`, `web_app.py`, `web_service.py`, `mock_exam.py`,
    `evidence.py`, `test_sessions.py`, `tests/test_modes7_repairs.py`, `tests/test_reveal_gate.py` and
    `prompt-modes7.md`.
  - Note: the manifest sits **next to** the snapshot, not inside it at `docs/completion/codex/` as the brief says.
    Inside the snapshot that folder holds only the older `snap-m7-c8-20261109-1805` manifest.
- **Scope:**
  - `docs/completion/codex/prompt-modes7.md` in the snapshot, in full. Planner is out of scope.
  - Plus a re-check of every finding in `modes7-claude-review.md`, and a regression check of the repairs (engine-notes
    §20, `tests/test_modes7_repairs.py`, `tests/test_reveal_gate.py`).
- **Method:**
  - No git, installs or network. `data/user` was not read.
  - Every probe ran from a fresh `mktemp -d` cwd, with a fresh `SPE_DATA_DIR` under the scratchpad,
    `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<snapshot>/src`.
  - Probes used the real writers, the real ledger and the real parser.
  - Pages were driven through the real `web_app` page functions. The reviewer's own recording fake `streamlit` was
    used, and `web_app.py` was executed without its trailing `run()`.
  - Scripts: `scratchpad/m8review/{harness,common,r01..r09}.py` and `run.sh`.
  - No snapshot file was modified.

## 1. Previous findings, re-checked with this reviewer's own code

| Finding | Decisive exact output (own probe) | Verdict |
|---|---|---|
| MODES6-03 / MODES7-01 mock PBQ review | `r01.py` (real Start → submit → result → Close, 90-item form). **all:** `form items: 90 \| PBQs: 3 \| minutes: 90` / `submit: rerun; mock history: 1 \| PBQ attempts: 3` / `result page rendered OK` / `PBQ header lines: ['**22. PBQ-0072 ** (PBQ): 0.4/3', …]` / `debriefs shown: 3` / `closed: True`. **one:** `debriefs shown: 1 \| PBQ notes: ['Not answered, so there is no graded result to review. …', ×2]`. **none:** `debriefs shown: 0`, 3 notes, `closed: True` | **VERIFIED-FIXED** |
| MODES7-02 PBQ version shown | `r02.py`: `(a) mock edited PBQ: attempts recorded: 0 \| row flags: True points 0.0` / `(b) verdict, unchanged PBQ: None \| content-edited PBQ: unverified_version`; PBQ Practice refusal is covered by the passing `test_pbq_practice_refuses…` | **VERIFIED-FIXED**. It introduces the regression MODES8-01 and the score side effect MODES8-02 |
| MODES7-03 Adaptive unanswered showings | `r03.py end`: `displayed: ['Q1254']` / `ended: True` / `ledger rows for item: 2 \| tags: [('open', …), ('sitting', …)]` / `in exposure_map: True \| in seen_ids (spent for selection): True` / `mock labels it unseen: False` / `later first answer (other attempt) blocker: revealed_repeat` | **VERIFIED-FIXED**. Refresh residual: MODES8-04 |
| MODES7-04 public builders / scanner | `r04.py`: `pure builders public: []`; the 10 reported forms are caught (passing `test_reveal_gate`) | **VERIFIED-FIXED** for the reported forms. New blind spots: MODES8-03 |
| MODES7-05 drafts in Adaptive | `r05.py`: `draft only \| served over 3 starts: [] \| info: ['no concepts left in scope Adaptive Mastery serves only independently reviewed, non-retired…']`; draft + Q0002 + 1 eligible: `served … ['Q0054']` (never the draft) | **VERIFIED-FIXED** |
| MODES7-06 mock PBQ eligibility | `r05.py`: `no eligible PBQ: PBQs served: [] \| items: 90` | **VERIFIED-FIXED** for assembly. Resume residual: MODES8-05 |
| MODES6-01/02 | `r08.py`: `MODES6-01 revised after display, submit -> history rows: 0 \| warning: ['Q1254 was revised after it was shown …']` / `MODES6-02 item open in Objective Test -> adaptive displays it: False \| warning: ['Q5242 is open in another learning mode …']` | VERIFIED-FIXED (holds) |
| MODES6-04/05/06, MODES5-02, MODES1-01 | `r07.py`: `end-mode first answer feedback: None` / `before end: Feedback for this session comes at the end.` / `unfinished review: This session's answers are revealed only when it is finished.` / `score_session rows carry keys: False` / `unanswered shown item in ledger: True` / `later answer blocker: revealed_repeat` / `MODES6-06: answer_mcq refused … (RuntimeError: boom); nothing was written. \| history rows added: 0` / three malformed mock files `-> HistoryError; original bytes kept aside: True` | VERIFIED-FIXED (holds) |

Other checks:
- No live bypass of the gate was found. `public_view` exposes no key field: `public_view key fields across 77 PBQs: []`.
- `web_app.py` contains no `repr`, `asdict`, `!r` or module-alias use.

## 2. Findings

**MODES8-01 — medium — OPEN: The whole-record PBQ fingerprint now used by the evidence verdict voids valid PBQ evidence, and rejects every mock containing the PBQ, after a metadata-only edit (regression from the MODES7-02 repair)**

Evidence:
- `evidence.pbq_fingerprint` hashes the **entire** PBQ record, including `content_review` and `difficulty`
  (`evidence.py:169`).
- `_status_blocker` returns `unverified_version` whenever a recorded fingerprint differs and the PBQ has no
  revision-ledger row (`evidence.py:195`).
- Every PBQ writer now records that fingerprint: practice, mock and fixed-form sessions (`web_service.py:341`,
  `test_sessions.py` answer_pbq).
- Readiness rejects a mock containing such a PBQ (`item_unverified_version`).
- The pending C3 human gate (CLAUDE.md) will change `content_review.status`. `tools/replace_pbq.py:59` rewrites
  `content_review`.

Reproduction (`r02.py`): a correctly answered PBQ-0002 attempt, plus a no-answer 90-item mock. Then **only**
`content_review.status` is changed to `human_verified`. Exact output:

```text
(c) evidence.pbq_reviewed(human_verified): True
(c) verdict after metadata-only review upgrade: unverified_version
(c) control: same attempt without a fingerprint: None
(d) current catalog … "qualifying_count": 1 … "rejected": [], "ineligible_items": {}
(d) after human_verified upgrade of its PBQs … "qualifying_count": 0 … "rejected": ["item_unverified_version"], "ineligible_items": {"unverified_version": 3}
```

Expected:
- The shown-version identity covers the content the learner saw and was graded on: scenario, exhibits, tasks,
  solutions and debrief. It does not cover review metadata.
- Upgrading a PBQ to `human_verified` must never void the evidence or mocks recorded on it.

The direction is fail-closed (no false credit). It is still medium: an expected workflow silently destroys valid
mastery evidence and every qualifying readiness mock, under a misleading blocker.

**MODES8-02 — low — OPEN: A mock PBQ edited during the sitting scores 0 against the learner, although the page displays (and the learner answers) the current version**

Evidence:
- The page renders `public_view(pbqs[item["id"]])`, the **current** PBQ, with no shown-version check or warning
  (`web_app.py:1019`).
- `score_session` compares against the assembly-time fingerprint and sets `points 0.0` (`mock_exam.py:200-205`).
- An MCQ changed the same way is still scored on its current key.

Reproduction (`r02.py` (a)): exact output: `(a) mock edited PBQ: attempts recorded: 0 | row flags: True points 0.0`.

Expected: either refuse the item at display time, or leave a version-changed PBQ out of the score's maximum. A
content change outside the learner's control should not count as 3 lost points.

**MODES8-03 — low — OPEN: The reveal-gate AST scan is still defeated by ordinary forms (the structural claim "a new path that bypasses the gate fails here" is overstated)**

Evidence: `tests/test_reveal_gate.py`:
- It recognises the gate only by the name `gate` (`_is_gate_call`, `_structural`).
- Forbidden calls are recognised only by the alias pairs `ws.`/`ts.`.
- Dumps are recognised only via `st.write/json/dataframe(Name)`.

Reproduction (`r04.py`, the snapshot's real `scan`). Exact output (`[]` = not caught):

```text
N1 gate module under another alias: ['page:4 renders a payload that did not come from the gate']
N2 forbidden service via module alias: []
N3 repr of a question (all fields): []
N4 dataclasses.asdict dump: []
N5 computed subscript key: []
N6 producer output rendered via markdown: []
N7 raw PBQ record via markdown: []
N8 ws.feedback via from-import: []
```

Expected: either an import-resolving scan (module aliases, from-imports, producers rendered through any `st.*` call,
`repr`/`asdict`, computed subscripts), or the docstring claim narrowed to the forms actually enforced. No current page
uses any of these forms.

**MODES8-04 — low — OPEN: An Adaptive showing orphaned by a refresh stays "open" forever: never spent for selection, yet any later answer is a revealed repeat**

Evidence:
- The open row's owner attempt id lives only in `st.session_state` (`web_service.py:379`).
- `seen_ids` excludes every `("open", owner)` tag permanently (`evidence.py:904-912`).
- The round notes call this a documented residual.

Reproduction (`r03.py refresh`). Exact output:

```text
ledger rows for item: 1 | tags: [('open', 'a0a4a662375f47b4887a014557f7ded6')]
in exposure_map: True | in seen_ids (spent for selection): False
Objective Test plan: 4 items | contains it: False | its unseen flag: [] | held: 3
later first answer (other attempt) blocker: revealed_repeat
```

The control after "End session" gives `held: 2`. The item is reserved by spacing holds as if its first answer would
still be fresh evidence, yet that answer can never count.

Expected: an open adaptive row expires (for example, after the session idles or at the next Adaptive start) and is
then treated as spent.

**MODES8-05 — low — OPEN: A resumed mock still serves a PBQ that was retired or unreviewed after assembly (latent)**

Evidence: `load_mock_progress(…, pbq_ids=set(pbqs))` accepts every PBQ (`web_app.py:922`).

Reproduction (`r05.py`). Exact output:
`resumed mock after PBQ-0005 was retired mid-sitting: displayed: ['PBQ-0005'] | warnings: []`

Its evidence is still blocked (`retired`). This is a serving-rule gap only, and MCQs behave the same.

## 3. Seven-mode re-audit (bounded)

Exact output from `r09.py`:
- `sequential order: 1.1 -> 5.6 28`
- `retired eligible: [False, False]`
- exam-weighted `{'1.0': 12, '2.0': 22, '3.0': 18, '4.0': 28, '5.0': 20} dups: 0 retired: set()`
- balanced `20×5 dups: 0`
- the honest shortfall `Not enough eligible questions: 200 requested, 30 available; 22 more held for spacing …`
- `custom hard: Counter({'hard': 27}) pbqs: 3`

Mock results:
- 90 items, 90 minutes and the disclaimer are present.
- No key is shown during the sitting.
- The result page renders and closes.

Evidence writers are unchanged: `record_attempt`/`record_pbq_attempt`. Apart from MODES8-01..05, no new defect was
found in Sequential, Objective, Domain, Mixed, Adaptive, Mock or Custom.

Test genuineness: `test_modes7_repairs` renders the real `show_review_row` and page functions. However, no test covers
a metadata-only PBQ change (MODES8-01).

## 4. Tests run (snapshot, fresh temp cwd, fresh SPE_DATA_DIR, system python3, no Streamlit)

| Run | Exact result |
|---|---|
| `tests.test_modes7_repairs tests.test_reveal_gate tests.test_test_sessions tests.test_modes_repair6 tests.test_web_modes tests.test_mock_and_readiness` | `Ran 113 tests in 48.764s` / `OK (skipped=15)` (Streamlit AppTest skips); cwd and data dir empty afterwards |
| `tests.test_cyc8_evidence tests.test_modes_repair1 tests.test_modes_repair2 tests.test_modes_repair3 tests.test_modes_repair5.Numbers03Tests tests.test_modes_repair5.Boundary02Tests tests.test_modes_repair4.Reveal02Tests tests.test_modes_repair4.Schema01Tests` | `Ran 74 tests in 37.784s` / `OK`; cwd and data dir empty afterwards |

The following were not run: Playwright e2e, the Streamlit AppTest/web venv, the full core suite, the long mutation
properties (repair4 ConsumerProperty, repair5 ExhaustiveProperty) and attainability.

## 5. Summary

| ID | Severity | Status | Title |
|---|---|---|---|
| MODES6-03 / MODES7-01 | high | VERIFIED-FIXED | Mock PBQ review crash / solutions |
| MODES7-02 | medium | VERIFIED-FIXED (→ MODES8-01, MODES8-02) | PBQ version shown |
| MODES7-03 | medium | VERIFIED-FIXED (→ MODES8-04) | Adaptive unanswered showings |
| MODES7-04 | low | VERIFIED-FIXED for reported forms (→ MODES8-03) | Public builders / scanner |
| MODES7-05 | low | VERIFIED-FIXED | Drafts in Adaptive |
| MODES7-06 | low | VERIFIED-FIXED (→ MODES8-05) | Mock PBQ eligibility |
| MODES1–6 spot-checks | — | VERIFIED-FIXED (hold) | — |
| MODES8-01 | medium | OPEN | Whole-record PBQ fingerprint voids evidence and mocks on a metadata-only edit (regression) |
| MODES8-02 | low | OPEN | Mock PBQ edited mid-sitting scores 0 though the current version was shown |
| MODES8-03 | low | OPEN | Scanner still defeated by ordinary forms |
| MODES8-04 | low | OPEN | Orphaned adaptive open rows never expire |
| MODES8-05 | low | OPEN | Resumed mock serves a PBQ retired after assembly |

**Overall verdict: FAIL**
