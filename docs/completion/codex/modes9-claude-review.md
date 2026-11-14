# Seven-mode audit, cycle M7 (round-9 re-review): independent Claude review (owner-approved substitute for Codex)

- **Reviewer:** an independent, adversarial, read-only Claude reviewer. It has never implemented, repaired or previously
  reviewed this code. The owner approved this review as an equivalent to Codex for gate M7 only. **It is not a Codex
  audit.**
- **Snapshot:** `snap-c10-20261110`.
- **Manifest:** `scratchpad/snapshots/snap-c10-20261110.MANIFEST.sha256`, sha256
  `62b61c24c49287a96361fddb57241f7381fe470404c2ec844abbb62c88b857c4`, 1569 entries.
  - `sha256sum -c` from inside the snapshot passes every entry: 1569 lines, none other than `: OK`.
- **Scope:**
  - Every finding in `docs/completion/codex/modes7b-claude-review.md` (MODES8-01..05), plus a spot-check of the MODES6/MODES7
    items marked VERIFIED-FIXED there.
  - The repairs claimed in `engine-notes.md` §21 and `tests/test_round9_repairs.py`.
  - A regression review of the full scope of `docs/completion/codex/prompt-modes7.md`.
  - Now in scope: the Readiness Tracker and Study Planner pages (`planner.py`, `readiness_tracker.py`,
    `benchmark_log.py`).
- **Method:**
  - No git, installs or network. No `data/user` directory was read.
  - Every probe ran via `scratchpad/m9review/run.sh`, which uses a fresh `mktemp -d` cwd, a fresh `SPE_DATA_DIR` under
    the scratchpad, `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<snapshot>/src`.
  - Probes used the real writers (`record_attempt`, `record_pbq_attempt`, `save_mock_progress`, `finish_mock`,
    `append_benchmark`), the real exposure ledger, the real reveal gate and the real parsers.
  - Pages were driven through the real `web_app` page functions. This reviewer's own recording fake `streamlit`
    (`scratchpad/m9review/h.py`) was used, and `web_app.py` was executed without its trailing `run()`.
  - Scripts: `scratchpad/m9review/h.py` (harness), `p01`–`p09*.py` (probes), `run.sh`, `fullsuite.sh`.
  - No snapshot or repository file was modified.

## 1. Previous findings, re-checked with this reviewer's own code

| Finding | Decisive exact output (own probe) | Verdict |
|---|---|---|
| MODES8-01 whole-record PBQ fingerprint | `p02_pbq_fp.py`: `content_review -> human_verified: None` / `difficulty/estimated_minutes/source/competency edits: None` / `objective_ids mapping edit: None` / `title edit (learner-visible): unverified_version` / `scenario edit: unverified_version` / `debrief edit: unverified_version` / `task points edit (graded): unverified_version`. Readiness on a real 90-item mock: `[current] qualifying_count 1` / `[human_verified upgrade] qualifying_count 1, "rejected": []` / `[content edit (control)] qualifying_count 0, "rejected": ["item_unverified_version"]`. The fingerprint keys (`evidence.py:165`) match what the page renders: title, scenario, constraints, exhibits, tasks, debrief (`web_app.py:681-713`) | **VERIFIED-FIXED**. Residual (documented in §21, not counted): a record written with the legacy whole-record fingerprint is still voided by a review upgrade: `legacy fp, unchanged record: None \| legacy fp after human_verified: unverified_version` |
| MODES8-02 mock PBQ edited mid-sitting | `p03_mock_pbq.py content` (real resume, then submit): `displayed PBQ views: [] \| warnings: ['PBQ-0003 was withdrawn or changed after this mock was assembled, so it is not shown …']` / `row PBQ-0003 points 0.0 max 0 flag True` / `pbq part: {'items': 3, 'points': 6.0, 'max': 6, 'percent': 100.0}` / `PBQ attempts recorded: ['PBQ-0005', 'PBQ-0070']` / the result page renders with no error. Control `metadata` (status, difficulty and minutes changed): `displayed PBQ views: ['PBQ-0049'] \| warnings: []`, `points 3.0 max 3`, all 3 attempts recorded | **VERIFIED-FIXED** |
| MODES8-03 scanner blind spots | `p04_scanner.py`: live `web_app.py: []`. The re-review's forms (own rewrites) are caught: aliases, `repr`, `asdict`, producer via `st.caption`, raw `load_pbqs()` via markdown, from-import. Still missed: `O5 computed subscript ('' .join): []` and the own variants N1/N2/N3/N4/N7/N8 (MODES9-04) | **STILL OPEN** (low; the reported forms are fixed) |
| MODES8-04 orphaned Adaptive open row | `p01_adaptive_ttl.py refresh`: `refresh: in seen_ids: False` / `+13h (no new start): in seen_ids: True` / `2nd start … ledger contexts for item: ['adaptive_open', 'adaptive_unanswered']` / `after 2nd start: in seen_ids: True` / `3rd start idempotent: closing rows for item: 1` | Orphan **VERIFIED-FIXED**, but the TTL **REGRESSED** answered showings (→ MODES9-01, high) |
| MODES8-05 resumed mock serves retired PBQ | `p03_mock_pbq.py retired`: `displayed PBQ views: [] \| warnings: ['PBQ-0030 was withdrawn or changed …']` / `row PBQ-0030 points 0.0 max 0 flag True` / `PBQ attempts recorded: ['PBQ-0021', 'PBQ-0064']` | **VERIFIED-FIXED** |
| MODES6-01 revised after display | `p09_spot.py`: `submit: returned \| history rows: 0 \| msgs: ['Q1254 was revised after it was shown (or the version shown is unknown)']` | VERIFIED-FIXED (holds) |
| MODES6-02 open in another mode | `p09_spot.py`: `items open in objective test: 30 \| adaptive displayed one of them: False` | VERIFIED-FIXED (holds) |
| MODES6-03 / MODES7-01 mock PBQ review | `p03_mock_pbq.py`: `result has PBQ header lines: ['**7. PBQ-0003 ** (PBQ): 0/0', '**16. PBQ-0005 ** (PBQ): 3/3', '**24. PBQ-0070 ** (PBQ): 3/3']`, `errors on result page: []`. A changed PBQ is not regraded (`reveal_gate.py:202-206`) | VERIFIED-FIXED (holds) |
| MODES7-03 Adaptive End session | `p09b.py`: `rows: [('adaptive_open', …), ('adaptive_unanswered', …)]` / `in seen_ids: True` | VERIFIED-FIXED (holds) |
| MODES7-05 drafts in Adaptive | `p09_spot.py`: `draft-only: served [] \| info: ['no concepts left in scope Adaptive Mastery serves only indep…']` | VERIFIED-FIXED (holds) |
| MODES6-04/05, MODES7-02 (fixed-form) | `p08_modes.py`: `end-mode item feedback before end: withheld: Feedback for this session comes at the end.` / `answer_pbq after metadata-only edit: graded; pbq rows 1` | VERIFIED-FIXED (holds) |

## 2. Findings

**MODES9-01 — high — OPEN: The 12-hour open-row TTL (MODES8-04 repair) retroactively voids every honestly answered Adaptive Session answer: 12 h after its showing the owner's own showing counts as a prior reveal (regression)**

Evidence:
- `collect_exposures` re-tags an `("open", owner)` ledger row as `("ledger",)` once `now - t > OPEN_LEDGER_ROW_TTL`
  (`evidence.py:1023-1024`). It does this whether or not the owner attempt was answered.
- `own_tags` exempts only `("open", attempt_id)` (`evidence.py:291`). After the re-tag, the owner's own showing is no
  longer excluded, so `previous_exposure` finds it just before the answer.
- The revealed-repeat rule then fires (`evidence.py:472-475`, gap 7 days).
- Every Adaptive answer has such a row: `record_adaptive_showing` writes it before display (`web_app.py:596`,
  `web_service.py:378-389`). The answer record carries no `shown_at`.
- The closing rows of `close_orphaned_adaptive_showings` skip answered owners, which is correct, but the open row stays
  and expires anyway.
- `tests/test_round9_repairs.py:240` checks only an unanswered row; no test covers an answered owner after the TTL.
- Consumers disagree: `readiness._exposure_times` / `mock_evidence` call `collect_exposures(..., None)`
  (`readiness.py:392, 430`), where the TTL never applies. Every `now`-aware path (evidence context, mastery, planner,
  tracker) applies it.

Reproduction (`p01_adaptive_ttl.py answer`). The real Adaptive page is started and displayed, then answered correctly
with "sure" through the real form. Exact output:

```text
recorded: Q1254 correct True conf sure shown_at None
web evidence_context verdict at now: None
web evidence_context verdict at +11h: None
web evidence_context verdict at +13h: revealed_repeat
web evidence_context verdict at +3d: revealed_repeat
collect_exposures tags at now: [('open', '25af…'), ('attempt', '25af…')]
collect_exposures tags at +13h: [('ledger',), ('attempt', '25af…')]
  attempt_verdict at +13h: revealed_repeat
collect_exposures with now=None (readiness.py:392/430 style) tags: [('open', '25af…'), ('attempt', '25af…')]
  attempt_verdict now=None-exposures, now=+13h: None
```

Consumers (`p01b_ttl_consumers.py`, same flow; mastery and readiness judged at +1 h vs +13 h):

```text
mastery +1h: … "understanding": ["emerging", ""] …
readiness +1h: mcq={"unseen": {"correct": 1, "total": 1, …}, … "unseen_sure": {"correct": 1, "total": 1, …}
mastery +13h: stage=<concept absent: no evidence> dims={}
readiness +13h: mcq={"repeated": {"correct": 1, "total": 1, "accuracy": 100.0}, …}
```

Expected:
- The TTL marks only an **unanswered** open showing as spent. For example, expire only when no attempt with
  `attempt_id == owner` exists, or keep `("open", owner)` in the owner's exclusion set after expiry.
- An honest Adaptive answer stays evidence after 12 h.
- Every consumer (`now=None` or not) gives the same verdict.

Severity: high. The direction is fail-closed (no false credit). But Adaptive Mastery (mode 5) is the engine's primary
evidence path, and this silently destroys all of its evidence within a day. Mastery, readiness first attempts, the
tracker and the planner all lose it, and no test catches it.

**MODES9-02 — low — OPEN: The MV-01 "a member's own sure-correct answer reveals nothing" exemption never applies in the real pages, because the gate's reveal row for that answer is counted as a mate showing**

Evidence:
- `_unit_mate_revealed` exempts a mate showing only when `Exposures.confident` holds a key-matching study answer **at
  that exact time** (`evidence.py:507-525`).
- Every page reveals feedback through `reveal_gate.question_feedback`, which writes a `reveal_*` ledger row
  (`reveal_gate.py:133`). That row is a different, later showing of the mate, tag `("attempt", ref)`, with no
  confident entry, so it always counts.
- `tests/test_round9_repairs.py:304` and `tools/mastery_validity_sim.py` build histories without reveal rows, so the
  §21 claim ("the exemption … is what keeps honest progression") is measured on a flow the app never produces.

Reproduction (`p05_family.py`: unit `family:FAM-D14-0001`, A=`Q0035`, B=`Q3162`; real writer, then the real gate
reveal for A; then B answered correctly with "sure"). Exact output:

```text
== a_sure_correct (with the gate reveal, as every page does)
A verdict: None
ledger rows for A: [('reveal_study', 'fa-1')]
B (sure, correct) verdict: revealed_repeat
== a_sure_correct noreveal (the test / simulation shape)
ledger rows for A: []
B (sure, correct) verdict: None
```

Expected:
- Either the reveal row of a member's own key-matching sure-correct answer is exempt like the answer itself, or the
  exemption and the validity claims are withdrawn and re-measured with reveal rows.
- Which of the two is a policy decision (C9). The defect is that the documented rule and the shipped behaviour differ.
- The direction is conservative, so it is low.

**MODES9-03 — low — OPEN: The benchmark log accepts a CompTIA scaled score written as "750/900" and stores it as 83.3 % correct**

Evidence:
- `benchmark_log.parse_score` refuses a bare scaled score (`750`), but takes any `a/b` with `0 <= a <= b` as
  correct/total (`benchmark_log.py:67-80`).
- The page form invites that shape: "Total score (percent, or correct/total such as 70/90)" (`web_app.py:1354`).
- The same applies to domain scores (`2=600/900 -> {'2.0': 66.7}`).

Reproduction:

`p06_benchmark.py`, exact output:

```text
parse_score('750') -> refused: Score '750' must be a percentage between 0 and 100 …
parse_score('750/900') -> accepted (83.3, {'correct': 750, 'total': 900})
parse_score('100/900') -> accepted (11.1, {'correct': 100, 'total': 900})
domains 2=600/900: {'2.0': 66.7}
```

`p07_tracker_planner.py`, through the real page form:

```text
page benchmark submit '750/900': rerun | errors: []
page benchmark submit '750': … errors: ["Not recorded: Score '750' must be a percentage between 0 and 100 …"]
stored benchmarks: [('VendorX', 83.3, {'correct': 750, 'total': 900})]
```

Expected: refuse a total of 900, or more generally a total larger than any practice-exam length (for example
> 200), with the same "enter the percent correct, not a scaled score" message. Then the tracker's uncalibrated
comparison never shows a scaled score as a percent-correct.

Everything else in the writer was verified:
- atomic, locked and idempotent: `append 1: True | again (idempotent): False`;
- `after 50 concurrent appends: records 52 | errors []`, `leftover temp files: []`;
- file mode: `new file mode: 0o600`, and `mode after append on 0640 file: 0o640`;
- a malformed file: `append raised HistoryFormatError | bytes unchanged: True`;
- `future date refused`; `extra field problems: ['unexpected fields: question_text']`.

**MODES9-04 — low — OPEN: The reveal-gate scanner (MODES8-03) still misses ordinary leak forms, including one-assignment-deep raw records, which its docstring says it follows**

Evidence: in `tests/test_reveal_gate.py`:
- `_dumps` tracks producer output assigned to a name, but raw sources only as a **direct** call inside the `st.*`
  argument (`:197-207`).
- `str()` / f-string formatting of a dataclass is not a dump call (`DUMP_CALLS`, `:126`).
- `_const_str` folds only `+` and constant f-strings (`:153`).
- Dotted-module imports are not canonicalized (`:129-150`).
- The docstring states "producer output or raw records handed to st.*; data flow followed one assignment deep"
  (`:7-9`).

Reproduction (`p04_scanner.py`, the snapshot's real `scan`; `[]` = not caught). Exact output:

```text
O5 computed subscript: []                         # k = ''.join(['solu', 'tion'])
N1 f-string of a Question (dataclass str == repr: every field): []
N2 str() of a Question: []
N3 raw PBQ record assigned, then rendered: []     # p = ts.load_pbqs()[...]; st.markdown(str(p))
N4 raw PBQ tasks (hold solutions) rendered: []
N7 module via full dotted import: []
N8 two-hop producer laundering: []
```

`p04b.py` confirms N1 leaks keys: `f'{q}' contains correct_answer=: True | option_explanations=: True`.

The live `web_app.py` scans clean, and a grep finds none of these forms on a page, so there is no live bypass.

Expected: either cover these forms, at least N1–N3, which are as ordinary as the forms already enforced, or narrow the
docstring to the forms actually enforced.

## 3. Regression review of the M7 scope (bounded)

Seven modes (`p08_modes.py`, exact output):
- `objective_test: items 15 dups 0 retired set() ineligible [] domains {'2.0': 15}`
- `domain_test: items 20 dups 0 … domains {'3.0': 20}`
- `mixed_practice: items 100 dups 0 … domains {'4.0': 28, '1.0': 12, '5.0': 20, '3.0': 18, '2.0': 22}` (exam weights)
- `custom_quiz: items 12 dups 0 … diffs {'hard': 11} pbqs ['PBQ-0039'] shortfall True`
- `honest shortfall: Not enough eligible questions: 200 requested, 30 available; 22 more held for spacing … | padded:
  30` (never padded)
- Sequential page: `Objectives in official order, 1.1 to 5.6 … foundational to understanding, application and
  advanced … then an easier item on the same concept.`
- Mock:
  - `mock: items 10 | minutes 90 | explanation/debrief strings displayed during sitting: 0`
  - `90-item mock: items 90 | PBQs 3 | minutes 90 | dups 0`
  - `mock disclaimer present: True`
- Adaptive: p01/p09 above.

Confidence before reveal:
- `answer_mcq confidence=None: refused (SessionError) | history rows: 0`
- `confidence='maybe': refused`
- `answer_pbq confidence=None: refused (SessionError) | pbq rows: 0`
- The PBQ Practice and Adaptive pages refuse to grade or save without a confidence (`web_app.py:190-192, 791-793`).

Recording and exposure:
- Only the existing writers are used.
- Mock PBQ attempts are recorded only for shown, unchanged versions (p03).
- A metadata-only edit grades normally in fixed-form sessions and the mock.
- A content edit is refused, withdrawn, or left out of the maximum.

Grading only the version shown:
- PBQ Practice compares the content fingerprint before grading (`web_app.py:804`).
- The gate refuses a changed version (`reveal_gate.py:128, 143, 202-206`).

Readiness Tracker / Study Planner (`p07_tracker_planner.py`, real pages on a synthetic history: 40 study answers with
gate reveals, 1 PBQ, 1 recorded 90-item mock):
- **No answer reveal:**
  - Planner: `answer/explanation strings leaked: 0`.
  - Tracker: 3 matches (`'Organized crime', 'Unskilled attacker', 'Service disruption'`). `p07b.py` shows these are
    the concept names of `2.1-C05`, `2.1-C02` and `2.1-C12`, shown as concept labels: no key or explanation text.
- **No readiness claim:** `readiness-claim phrases: []` on both pages. Verdict text is from `VERDICT_TEXT` and
  `STATUS_NOTE` (`readiness_tracker.py:29-37`). Both pages carry the EXPERIMENTAL / not-a-CompTIA-score warning.
- **Same evidence context:**
  - Accounting: `context: positive 11 negative 14 excluded 1 | tracker: 11 14 1 {'revealed_repeat': 1}`.
  - Verdicts: `readiness verdict: page_readiness path insufficient_evidence | tracker insufficient_evidence | planner
    insufficient_evidence`.
  - Qualifying mocks: `readiness 1/3 | tracker 1 | planner 1/3`.
  - PBQ dimension: `ws.concept_mastery` "level": "demonstrated" equals the tracker's `pbq demonstrated 6` (`p07c.py`).
  - The TTL inconsistency in MODES9-01 also reaches these pages through their `now`-aware exposure collection
    (`readiness_tracker.py:253`, `planner.py:612`).
- **Benchmark log:** atomic, locked, idempotent and mode-preserving; a bare scaled score is refused. The exception is
  MODES9-03.

Test genuineness:
- `test_round9_repairs` covers the unanswered-orphan TTL, but not an answered owner after the TTL (MODES9-01).
- Its MV-01 tests build reveal-free histories (MODES9-02).

## 4. Tests run (snapshot, fresh temp cwd, fresh SPE_DATA_DIR, system python3, no Streamlit)

| Run | Exact result |
|---|---|
| `tests.test_round9_repairs tests.test_reveal_gate tests.test_modes7_repairs tests.test_test_sessions` | `Ran 87 tests in 43.959s` / `OK`; cwd and data dir empty afterwards |
| `tests.test_benchmark_log tests.test_planner tests.test_readiness_tracker tests.test_web_tracker tests.test_web_modes tests.test_mock_and_readiness tests.test_modes_repair6` | `Ran 118 tests in 66.543s` / `OK (skipped=23)` (Streamlit AppTest skips); cwd and data dir empty afterwards |
| `python3 -m unittest discover -s <snapshot>/tests -t <snapshot>` (full core suite) | `Ran 1412 tests in 3910.214s` / `OK (skipped=70)`; exit 0; the temp cwd and data dir were empty afterwards. The suite passes, but it has no test for MODES9-01..04 |

Not run:
- Playwright e2e (`tests_e2e`);
- the Streamlit AppTest / `.venv-web` modules (they are skipped under system python3);
- the attainability and mastery-validity tools (`tools/*`).

## 5. Summary

| ID | Severity | Status | Title |
|---|---|---|---|
| MODES8-01 | medium | VERIFIED-FIXED | Whole-record PBQ fingerprint voided evidence on a metadata-only edit |
| MODES8-02 | low | VERIFIED-FIXED | Mock PBQ edited mid-sitting scored 0 |
| MODES8-03 | low | STILL OPEN (reported forms fixed; → MODES9-04) | Scanner defeated by ordinary forms |
| MODES8-04 | low | Orphan VERIFIED-FIXED; REGRESSED answered showings (→ MODES9-01) | Orphaned adaptive open rows |
| MODES8-05 | low | VERIFIED-FIXED | Resumed mock served a retired PBQ |
| MODES6-01/02/03, MODES7-01/02/03/05 spot-checks | — | VERIFIED-FIXED (hold) | — |
| MODES9-01 | high | OPEN | 12 h TTL retroactively voids every answered Adaptive answer (regression) |
| MODES9-02 | low | OPEN | MV-01 own-answer exemption defeated by the gate's reveal row in every real page |
| MODES9-03 | low | OPEN | Benchmark log accepts "750/900" scaled score as 83.3 % correct |
| MODES9-04 | low | OPEN | Scanner still misses str()/f-string dumps, assigned raw records, dotted imports, two-hop laundering |

**Overall verdict: FAIL**
