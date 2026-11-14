# Seven-mode audit, cycle M7 (round-10 re-review): independent Claude review (owner-approved substitute for Codex)

- **Reviewer:** an independent, adversarial, read-only Claude reviewer. It has never implemented, repaired or previously
  reviewed this code. The owner approved this review as an equivalent to Codex for gate M7 only. **It is not a Codex
  audit.**
- **Snapshot:** `snap-c11-20261110` (`scratchpad/snapshots/snap-c11-20261110`).
- **Manifest:** `scratchpad/snapshots/snap-c11-20261110.MANIFEST.sha256`, sha256
  `d7025ef1630bff6e085cff3c225d7790fa701eefef4bb75e30641b520a63c1d5`, 1577 entries.
  - `sha256sum -c` from inside the snapshot: every one of the 1577 lines reports `: OK` (no other line).
- **Method:**
  - No git, installs or network. No `data/user` directory was read. No snapshot or repository file was modified.
  - Every probe ran through `scratchpad/m10review/run.sh`: a fresh `mktemp -d` cwd and a fresh `SPE_DATA_DIR` under
    the scratchpad, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=<snapshot>/src`.
  - Analyses of finished simulations (`p08`, `p09`, `p11`, `p14`, `p16`) read only the reviewer's own synthetic data
    dirs under `scratchpad/m10review/tmp/`.
  - The probes use the real writers (`ws.record_attempt`, `ws.record_adaptive_showing`, `ws.record_pbq_attempt`,
    `ws.save_mock_progress`, `benchmark_log.append_benchmark`), the real exposure ledger, the real reveal gate
    (`reveal_gate.question_feedback`, `session_review`) and the real parsers.
  - Pages were driven through the real `web_app` page functions. The harness is this reviewer's own
    (`scratchpad/m10review/h.py`): a recording fake `streamlit` (forms, radios, buttons, `st.rerun`/`st.stop` as
    exceptions, session state kept across reruns), and `web_app.py` executed without its trailing `run()`.
  - Time is advanced by a controllable clock: `datetime.datetime` is replaced, before any engine import, by a
    subclass whose `now()` adds an offset. Every engine module takes `datetime` from the module, so every writer and
    page sees the same simulated time.
  - Scripts: `h.py` (harness), `common.py`, `p00`–`p16*.py`, `run.sh`, `fullsuite.sh`. None of the previous reviews'
    scripts was reused.

## 1. Previous findings, re-checked with this reviewer's own code

| Finding | Decisive exact output (own probe) | Verdict |
|---|---|---|
| MODES9-01 high: 12 h TTL voids answered Adaptive showings | `p01_ttl.py`, the real Adaptive page, answered correctly with "sure": `answered: Q0833 correct True conf sure shown_at None` / `ledger rows for item: [('adaptive_open', 'ca8a…'), ('reveal_adaptive_session', None)]` / `+13h: context verdict None \| now=None-exposure verdict None \| expired_open ['Q0833'] \| seen True` / `+3d: context verdict None \| now=None-exposure verdict None` / `+8d: context verdict None \| now=None-exposure verdict None`. Mastery `application: emerging` and readiness `unseen {'correct': 1, 'total': 1, …}` are identical at now, +11h, +13h, +3d and +8d. Orphan control (`p01b_orphan.py`, refresh without End session): `+1h: seen for selection False` / `+13h: seen for selection True \| expired_open ['Q2061']` / `another attempt answering the orphaned item 13 h later, verdict: revealed_repeat` / `closing rows after a new start: ['adaptive_open', 'adaptive_unanswered']` | **VERIFIED-FIXED** |
| MODES9-02 low: a reveal row defeats the own-answer exemption | `p02_family.py` (page-shaped writes: open row, `record_attempt`, gate reveal; family FAM-D235-0004, A=Q0009, B=Q0023): `a_sure_correct: B verdict: None` / `a_sure_correct_rerender: B verdict: None` / `a_sure_wrong: revealed_repeat` / `a_guess_correct: revealed_repeat` / `a_unsure_correct: revealed_repeat` / `a_correct_then_mock_review: revealed_repeat`. Real Custom Quiz page: a planned but never-shown member A is revealed in the session review 20 days after A's valid answer, then B is answered 1 h later (`p03_late_reveal.py`): `A ledger rows: ['adaptive_open', 'reveal_adaptive_session', 'custom_quiz_review', 'reveal_custom_quiz_review']` / `[review] B … verdict: revealed_repeat`; control without the review: `None`. The end-of-session `custom_quiz_review` row is a non-reveal event, so a late review reveal is not exempt | **VERIFIED-FIXED** (but see MODES10-01: the exemption accepts an answer that is itself a revealed repeat) |
| MODES9-03 low: benchmark log accepts 750/900 | `p04_benchmark.py`: `parse_score('750/900') -> refused: … looks like a scaled score (out of 900) …`; `'100/900'`, `'899/900'` and `'201/250'` are refused the same way; `'150/200' -> accepted (75.0, …)`, `'68/90' -> accepted (75.6, …)`; `domains ['2=600/900'] -> refused`. Real tracker form: `page submit '750/900': done \| errors ["Not recorded: Score '750/900' looks like a scaled score …"]`; `stored: [('VendorX', 75.6, {'correct': 68, 'total': 90})]` | **VERIFIED-FIXED** at the writer. Load-time residual: MODES10-03 |
| MODES9-04 low: scanner misses forms | `p05_scanner.py`, the snapshot's real `tests.test_reveal_gate.scan`, own rewrites of the 7 reported forms: O5 `["5 computes the key field name 'correct_answer'"]`, N1/N2/N3/N4 `['5 renders a whole raw bank/PBQ record via st.markdown']`, N7 `['page:5 references ws.feedback …']`, N8 `['7 renders producer output c via st.markdown', …]`; live `web_app.py: []` | The 7 reported forms are **VERIFIED-FIXED**. Other ordinary forms are still missed: MODES10-02 (low) |
| MODES8-01 leftover: a legacy whole-record fingerprint is voided by a review upgrade | `p06_pbq_fp.py` (real writer; context via `evidence.build_context` with an in-memory PBQ variant): `plain PBQ-0002 fp=legacy_whole: unchanged=None \| review_upgrade=unverified_version \| title_edit=unverified_version`; current fingerprint `review_upgrade=None`. Wider since round 10 (CYC10-06, documented in §22): for the 6 rule-table PBQs, records with the round-9 content form or the legacy form fail even when the PBQ is unchanged: `rule_table PBQ-0001 fp=round9_content: unchanged=unverified_version …` / `fp=legacy_whole: unchanged=unverified_version …` | **STILL OPEN** as a documented, fail-closed residual (low; no false credit). Not counted as a new finding |
| Round-10 page defect: Adaptive `after_answer` now takes `attempt_id` | `web_app.py:610-614` passes `attempt_id=state["attempt_id"]`. Real-page honest run, objective 2.1, 14 days × 15 answers (`p14_hold.py`): `unseen items served: 109 \| served < 12 h after an accepted sure-correct on the same concept/level: [] 0` | **VERIFIED-FIXED** |

## 2. Findings

**MODES10-01 — medium — OPEN: The family exemption accepts a sibling answer that the engine itself rejects as a revealed repeat, so chained memorised answers keep a family's key in view without ever blocking. On the real Adaptive page a memoriser gets credit within the 7-day gap and a demonstrated dimension it reaches only that way**

Evidence:
- `_valid_confident_answers` decides which mate answers are "valid" with `attempt_verdict(..., use="status")`
  (`src/security_plus_engine/evidence.py:588`). A "sure" answer that is correct but is itself a `revealed_repeat`
  (memorised less than 7 days after a family reveal) is therefore "valid".
- `_covered` (`evidence.py:594-610`) then exempts that answer's own showing and the gate reveal row that follows it.
- `_unit_mate_revealed` (`evidence.py:613-640`) skips every covered showing.
- The result: a family's key can be shown again and again, each time after an in-gap memorised answer, and no
  showing ever counts. Only the first guess or miss blocks, and it ages out after 7 days.
- The same-item rule has no such exemption. For an item, the latest showing counts (`previous_exposure`,
  `evidence.py:334`). The unit rule is therefore weaker than the same-item rule. The code comment calls it "the same
  rule per independence UNIT" (`evidence.py:545`).
- The use `"first_attempt"` (readiness, the tracker's benchmark inputs, mock freshness) uses the same
  `_unit_mate_revealed` (`evidence.py:529-533`), so it inherits the gap.
- No test covers a mate answer that is a revealed repeat:
  - `tests/test_round10_repairs.py:162-190` changes provisional, version, concept and shown time only;
  - `test_round9_repairs` builds honest histories only.

Minimal reproduction (`p10_chain.py`, page-shaped writes: `record_adaptive_showing` → `record_attempt` →
`reveal_gate.question_feedback`). Family FAM-D235-0004 (concept 2.1-C06): A=Q0009, B=Q0023, C=Q0031.
- `unit`: day 0, A is guessed wrong (the key is revealed). Day 6, B is answered "sure" and correct (memorised).
  Day 7.5, C (never shown) is answered "sure" and correct.
- `same` (control): the same timeline on one item, A, A, A.
- `fresh` (control): day 0 A is guessed; day 7.5 C, with no in-gap repeat.

Exact output:

```text
day 6   B sure-correct verdict: revealed_repeat | status-valid: True
[unit] day 7.5 Q0031 sure-correct verdict: None
[unit] mastery 2.1-C06: {'foundational': 'none', 'understanding': 'emerging', 'application': 'none', 'advanced': 'none'}
[unit] Q0031 first_attempt verdict: None
[unit] readiness mcq unseen: {'correct': 1, 'total': 2, 'accuracy': 50.0} | unseen_sure: {'correct': 1, 'total': 2, 'accuracy': 50.0}
day 6   A sure-correct verdict: revealed_repeat
[same] day 7.5 Q0009 sure-correct verdict: revealed_repeat
[same] Q0009 first_attempt verdict: prior_exposure
[fresh] day 7.5 Q0031 sure-correct verdict: None
```

B's key was revealed 1.5 days before C was answered. The engine itself rejects B's answer as a revealed repeat, yet C
is accepted as evidence and as an unseen first attempt. The same timeline on one item is blocked.

Real page flow (`p07_learners.py memorizer 2.1 14 15`). The real Adaptive Session page was used: Start, the answer
form, the gate reveal, Continue, 14 simulated days of 15 answers each. The memoriser knows nothing. It answers "sure"
and correct only an item whose family (the item or a sibling) the page has revealed to it; otherwise it gives a wrong
option with "guess". Exact output:

```text
[memorizer 2.1 14d x 15] answers 210 | …
  verdicts: {('negative', None): 88, ('positive', 'revealed_repeat'): 67, ('positive', None): 55}
  memorizer positives accepted as evidence (qid, days since unit reveal): [… ('Q0009', 1.01), ('Q4118', 0.0),
    ('Q1048', 1.01), ('Q0026', 1.01), ('Q0015', 3.03), … ('Q0005', 6.07), ('Q0006', 5.05), ('Q0029', 3.02),
    ('Q1063', 0.01), ('Q0017', 0.0), …]
  demonstrated concept-dimensions: 7
```

Diagnosis of the first case (`p08_diag.py` on that data dir):

```text
ACCEPTED Q0009 sure-correct at 11-19 17:05
   mate Q0031 shown 11-18 16:48 [adaptive_open] tag open -> mate answer True/sure, its own evidence verdict revealed_repeat, status-valid True
   mate Q0031 shown 11-18 16:49 [study answer] tag attempt -> … revealed_repeat, status-valid True
   mate Q0031 shown 11-18 16:49 [reveal_adaptive_session] tag sitting
accepted positives with a family-mate showing inside the gap: 18
```

Counterfactual (`p09_attrib.py`, in memory: those 18 answers set to "unsure"):

```text
demonstrated ONLY because of them: [('2.1-C09', 'application')]
```

The other 8 demonstrated pairs of this memoriser come from re-answers 7 or more days after the reveal. That is the
documented L-1 allowance, and this finding does not count them.

Consequence for the committed validity claims (`docs/completion/mastery-validity/report.md`):
- `:188` says "memorizer | scripted 0; adaptive 0"; `:210` (C9) says "adaptive memorizer 0 pairs".
- These hold only for the tool's memoriser, which re-answers only the same item it saw revealed. A memoriser that
  carries a revealed family key to its siblings, the threat MV-01 is meant to stop, is promoted on the real page:
  - in-gap credit 18 times in 210 answers;
  - one demonstrated pair it reaches only through such credit.
- The same report's L-1 paragraph (`:217`) says "The REAL session produces this within 14 days … the adaptive
  memorizer is promoted". That contradicts its own adaptive table (memorizer rows all 0).

Expected:
- A mate's answer exempts its showings only when the answer was not itself a revealed repeat (or prior exposure)
  inside the gap. Then the unit rule is at least as strict as the same-item rule.
- Alternatively, the owner accepts this chain explicitly as a C9 limitation. The validity report must then state it
  and re-measure with a family-transferring memoriser on page-shaped histories.
- The trade-off is measurable: on this reviewer's honest real-page run, a stricter exemption ("the mate answer must
  itself be evidence") would block 19 of 121 accepted honest answers (`p16_cost.py`; memoriser 14 of 55). So the
  choice is a policy decision.

Severity: medium. The error is in the non-conservative direction: false credit in the primary evidence mode
(Adaptive Mastery), and also in readiness first attempts. It contradicts the documented "same rule per unit" and the
"0 inappropriate" claims. It needs a memorising learner, a family and repeated in-gap answers, all of which the real
page produces unprompted: 122 of the memoriser's 210 served items were in a family already revealed to it.

**MODES10-02 — low — OPEN: The reveal-gate scanner still misses ordinary leak forms, including the `dict.get()` lookup the live Adaptive page itself uses**

Evidence:
- `tests/test_reveal_gate.py:227-256`: a name becomes "raw" only through a call to a `RAW_SOURCES` function or a
  re-assignment whose root is a raw name. `root()` stops at a `Call`, so `by_id.get(x)` is not followed. Loop
  variables, walrus targets and function parameters are never assigned through `ast.Assign`.
- `_rendered_wholes` (`:294-303`) looks inside only bare `str/format/repr` names and f-strings. It does not look
  inside `'%s' % q`, `'{}'.format(q)`, `json.dumps(p)` or `q.__str__()`.
- Assigning a record to `st.session_state[...]` and then rendering it is not followed.
- The live page uses exactly the `.get` form: `question = by_id.get(step["question_id"])` (`web_app.py:560`).

Reproduction (`p05_scanner.py`, the real `scan`; `[]` = not caught). Exact output:

```text
X1 dict.get() of the bank: []
X2 for-loop over the bank: []
X3 percent-format: []
X4 str.format method: []
X5 json.dumps of a raw PBQ: []
X6 __str__ call: []
X7 walrus: []
X8 helper parameter: []
X10 raw record in session_state then rendered: []
live web_app.py: []
```

`str(Question)` / f-string of a Question contains `correct_answer=` and `option_explanations=` (dataclass repr). A raw
PBQ record holds its task solutions.

The live `web_app.py` scans clean, and a grep finds none of these renders on a page, so there is no live bypass.

Expected: cover at least X1–X5 (as ordinary as the forms already enforced), or narrow the module docstring
(`:7-9`, "producer output or raw records handed to st.*") to the forms the scan actually follows.

**MODES10-03 — low — OPEN: A 750/900 benchmark record already in the file is still loaded and shown as 83.3 % correct; the MODES9-03 rule is applied only when writing**

Evidence:
- `parse_score` now refuses x/900 and totals above 200 (`src/security_plus_engine/benchmark_log.py:83-88`).
- `validate_record` (`:166-201`, `score_raw` check at `:187-190`) is the check `load_benchmarks` (`:218-227`) applies to stored rows, and it accepts
  any `score_raw` with `0 <= correct <= total`.
- The previous snapshot's writer stored exactly such rows (MODES9-03: `stored benchmarks: [('VendorX', 83.3,
  {'correct': 750, 'total': 900})]`).

Reproduction (`p04_benchmark.py`). A row shaped like the old writer's output is appended to a synthetic
`external_benchmarks.json`, then the real Readiness Tracker page is rendered:

```text
validate_record(stored 750/900 record): []
load_benchmarks after a legacy 750/900 row: [('bm-9e46de9f0', 75.6), ('bm-legacy-75', 83.3)]
tracker shows 83.3 for the legacy row: True
```

Expected: `validate_record` applies the same scaled-score rule, so such a row is counted as invalid
(`load_benchmarks()["invalid"]`) and not shown as percent-correct. Alternatively, the tracker flags it. The direction
is display only (benchmarks never feed mastery or readiness), so it is low.

## 3. Regression review of the M7 scope

Seven modes (`p12_modes.py`, real `ts.build_session` and real pages; exact output):
- Bank shape: `eligible MCQ option counts: {4: 4499}`. The mock radio assumes 4 options (`web_app.py:1017`), and
  this holds for every eligible item.
- Objective Test: `items 12 dups 0 retired set() ineligible [] domains {'3.0': 12}`.
- Domain Test: `items 25 dups 0 … domains {'5.0': 25}`.
- Mixed Practice, balanced: `items 50 … domains {'2.0': 10, '4.0': 10, '3.0': 10, '1.0': 10, '5.0': 10}`.
- Mixed Practice, exam-weighted: `items 100 … domains {'5.0': 20, '1.0': 12, '2.0': 22, '3.0': 18, '4.0': 28}`.
- Custom Quiz: `items 20 … diffs {'hard': 18} pbqs ['PBQ-0013', 'PBQ-0001']`.
- Honest shortfall: `items 30 … shortfall True | msg: Not enough eligible questions: 200 requested, 30 available; 22
  more held for spacing …`. The plan is never padded.
- Mock (real page, 90 items, 15 items browsed and answered):
  - `mock: items 90 | PBQs 3 | minutes 90 | dups 0`;
  - `explanation/option-explanation strings displayed during 15 items: 0`;
  - `mock disclaimer: True`.
- Adaptive Mastery: §1 and the real-page runs below.
- Sequential Learning: not re-driven in this round. Its reveal path is `gate.question_feedback` (`web_app.py:1844`),
  covered by the scanner and the gate tests (passed, §4).

Reveal gate and confidence before reveal:
- Adaptive page without a confidence: `['Choose an answer and a confidence rating first. Nothing has been revea…'] |
  history rows 0 | reveal rows 0 | key text shown: False`.
- `answer_mcq confidence=None: refused SessionError | history rows 0`.

Grading only the version shown (`p15_revised.py`, the real Adaptive page; the bank item is revised in memory):
- Prompt revised between display and submit: `['Q1096 was revised after it was shown (or the version shown is unknown),
  so it is not grade…'] | history rows 0`.
- Revised after the answer: `['Feedback withheld: Q1096 was revised after it was answered …'] | revised explanation
  shown: False | saved result line: ['Your saved result: **[Correct]** (as recorded).']`.
- An explanation-only edit is not a version change: `evidence.content_fingerprint` hashes the stem, the options and
  the key (`evidence.py:41-51`). This is by design, not a defect.

Real page flow: answer → reveal row → next item → family sibling (`p07_learners.py`):
- **Honest learner** (always the key, "sure"), objective 2.1, 14 days × 15 answers:
  - `verdicts: {('positive', 'revealed_repeat'): 89, ('positive', None): 121}`;
  - `demonstrated concept-dimensions: 49` (foundational 19, understanding 15, application 15).
  - `p11_honest_diag.py`: `revealed_repeat: same item re-served within 7 d: 86`, `family-mate only: 3`.
  - The 3 come from a sibling the harness left on screen unanswered at the end of a day (`adaptive_open` then
    `adaptive_unanswered`). Blocking them is conservative and correct.
  - So an honest learner gets credit on the real page. Its siblings answered after its own valid answer and reveal
    count (`Q4118` 2 min after `Q0009`, verdict `None`).
- **Seen-answer learner** (guess, miss, unsure): `p02` shows the item's siblings blocked (`revealed_repeat`).
  - Memoriser on objective 1.1, 10 days × 15: `verdicts: {('negative', None): 47, ('positive', 'revealed_repeat'): 103}`
    / `memorizer positives accepted as evidence …: []` / `demonstrated concept-dimensions: 0`.
  - On objective 2.1 over 14 days, the chain in MODES10-01 lets 18 in-gap answers through.
- **Validity report claim** ("0 inappropriate promotions for every simulated learner, including the adaptive
  memorizer"):
  - It reproduces for the tool's same-item memoriser model (my 1.1 run: 0).
  - It does **not** hold for a family-transferring memoriser on the real page (MODES10-01).

Readiness Tracker, Study Planner and Readiness pages (`p13_tracker.py`, real pages on a copy of the honest
simulation's data):
- **No answer reveal, no readiness claim:**
  - `Readiness Tracker: done | … key/explanation strings: 0 | claim phrases: [] | EXPERIMENTAL warning: True`;
  - `Study Planner: done | … key/explanation strings: 0 | claim phrases: [] | EXPERIMENTAL warning: True`;
  - `Readiness: done | … key/explanation strings: 0 | claim phrases: []`.
- **Read-only:** `data files unchanged by the three pages: True`.
- **Same evidence context:**
  - `context accounting: {'positive': 121, 'excluded': 89}` equals the tracker's
    `"positive_evidence": 121, … "excluded": {"revealed_repeat": 89}`;
  - `verdicts: readiness insufficient_evidence | tracker insufficient_evidence | planner insufficient_evidence`;
  - mastery `49` demonstrated dimensions; tracker `any_dimension_demonstrated: 19` concepts.
- **Benchmark log** (`p04_benchmark.py`):
  - `after 40 concurrent appends: records 42 errors []`;
  - `append twice: True False` (idempotent);
  - `file mode: 0o600`;
  - `malformed: raised HistoryFormatError | bytes unchanged: True`;
  - no temp files left (only the shared `.study_history.lock`);
  - `inf`/`nan`/`101`/`-1`/`8/7`/`7/0` are refused.
  - Exception: MODES10-03.

## 4. Tests run (snapshot, fresh temp cwd, fresh SPE_DATA_DIR, system python3, no Streamlit)

| Run | Exact result |
|---|---|
| `tests.test_round10_repairs tests.test_round9_repairs tests.test_reveal_gate tests.test_modes7_repairs tests.test_test_sessions` (`PYTHONPATH=<snap>/src:<snap>`) | `Ran 103 tests in 48.770s` / `OK`; `cwd: 0 data: 0` (both empty afterwards) |
| `tests.test_benchmark_log tests.test_planner tests.test_readiness_tracker tests.test_web_tracker tests.test_web_modes tests.test_mastery_validity tests.test_modes_repair6` | `Ran 121 tests in 129.922s` / `OK (skipped=23)` (Streamlit AppTest skips); `cwd: 0 data: 0` |
| `python3 -m unittest discover -s <snapshot>/tests -t <snapshot>` (full core suite) | `Ran 1428 tests in 3738.673s` / `OK (skipped=70)`; exit 0; the temp cwd and data dir were empty afterwards. The suite passes but has no test for MODES10-01..03 |

Not run:
- Playwright e2e (`tests_e2e`);
- the `.venv-web` Streamlit AppTest modules (skipped under system python3);
- `tools/mastery_validity_sim.py` and `tools/attainability_sim.py` (the report claim was checked against the real
  page instead).
- Sequential Learning was not re-driven page by page in this round.

## 5. Summary

| ID | Severity | Status | Title |
|---|---|---|---|
| MODES9-01 | high | VERIFIED-FIXED | 12 h TTL voided answered Adaptive showings |
| MODES9-02 | low | VERIFIED-FIXED | Reveal row defeated the own-answer exemption |
| MODES9-03 | low | VERIFIED-FIXED (writer); load-time residual → MODES10-03 | Benchmark log accepted 750/900 |
| MODES9-04 | low | Reported 7 forms VERIFIED-FIXED; other forms → MODES10-02 | Scanner missed forms |
| MODES8-01 leftover | low | STILL OPEN (documented, fail-closed; wider for 6 rule-table PBQs since CYC10-06) | Legacy / round-9 PBQ fingerprints voided |
| Round-10 after_answer attempt_id | — | VERIFIED-FIXED | Own showing counted as prior reveal in the spacing hold |
| MODES10-01 | medium | OPEN | The family exemption accepts a sibling answer that is itself a revealed repeat: memorised chains earn in-gap credit on the real Adaptive page |
| MODES10-02 | low | OPEN | Scanner misses `.get()`, loops, `%`/`.format`, `json.dumps`, `__str__`, walrus, parameters, session_state |
| MODES10-03 | low | OPEN | Stored 750/900 benchmark rows still load and display as percent-correct |

One medium finding (MODES10-01) is open, so the gate cannot pass.

**Overall verdict: FAIL**
