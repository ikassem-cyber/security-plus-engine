# Seven-mode audit, cycle M7 (round-11 re-review): independent Claude review (owner-approved substitute for Codex)

- **Reviewer:** an independent, adversarial, read-only Claude reviewer. It has never implemented, repaired or previously
  reviewed this code. The owner approved this review as an equivalent to Codex for gate M7 only. **It is not a Codex
  audit.** It is AI-agent review, not SME or human verification.
- **Snapshot:** `snap-c12-20261111` (`scratchpad/snapshots/snap-c12-20261111`).
- **Manifest:** `scratchpad/snapshots/snap-c12-20261111.MANIFEST.sha256`, sha256
  `e357145b907ad2e0729cb2fa3641f858bd251341d5491c751715dc1dc6995613`, 1595 entries.
  - `sha256sum -c` from inside the snapshot: all 1595 lines report `: OK`; no other line.
- **Method:**
  - No git, installs or network. No `data/user` directory was read. No snapshot or repository file was modified.
  - Every probe ran through `scratchpad/m11review/run.sh`, with a fresh `mktemp -d` cwd, a fresh `SPE_DATA_DIR`
    under `scratchpad/m11review/tmp/`, `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<snapshot>/src`.
    - Exceptions: the two-phase probes `p10` and `p11` reuse one synthetic data dir of their own across phases.
    - The analysis probes `p12b` and `p15` read a learner run's own synthetic data dir (`p15` reads a copy of it).
  - Old-tree comparisons ran the same scripts with `PYTHONPATH=snap-c11-20261110/src`, the round-10 snapshot reviewed
    in modes10, via `tmp/run_snap-c11-20261110.sh`.
  - The probes use the real writers:
    - `ws.record_attempt`, `ws.record_adaptive_showing`, `ws.record_pbq_attempt`, `ws.save_mock_progress`;
    - `benchmark_log.append_benchmark`, the CLI `main.run_quiz`;
    - the real ledger (`evidence.record_exposures`), the real reveal gate and the real parsers (`collect_exposures`,
      `build_context`).
  - Pages were driven through the real `web_app` page functions:
    - `page_adaptive`, `page_test_mode` (Objective Test, Domain Test, Mixed Practice, Custom Quiz), `page_sequential`,
      `page_pbq`, `page_mock`, `page_tracker`, `page_planner`, `page_readiness` and others;
    - the harness is this reviewer's own, `h.py`: a recording fake `streamlit` (forms, radios, buttons, widget state
      kept across reruns, `st.rerun`/`st.stop` raised as exceptions);
    - `web_app.py` was compiled without its trailing `run()`;
    - a controllable clock replaces `datetime.datetime` and `date` before any engine import (base time 2026-11-20
      09:00 UTC; +5 ms per call).
  - Targeted timelines point the page's current Adaptive step (or one planned session item) at a chosen family
    member before display (`common.ad_force`).
    - The page's own checks still run on that item (eligibility, version, spacing hold).
    - The page's own code does every write.
  - The learner runs (`p12`) do not force anything: the page selects every item.
  - Scripts: `h.py`, `common.py`, `p00`–`p18*.py`, `run.sh`, `fullsuite.sh`. No earlier reviewer's script and not
    the repo's `round11_harness` was reused.
- Families used: FAM-D14-0012 (concept 1.2-C15: A=Q0082, B=Q4017, C=Q4018) and FAM-D14-0013 (Q0084, Q0085). Units come
  from `evidence.unit_map` on the installed bank (`p00`).

## 1. Previous findings, re-checked with this reviewer's own code

| Finding | Decisive exact output (own probe) | Verdict |
|---|---|---|
| MODES10-02 low: scanner misses forms | `p05_scanner.py`, the snapshot's real `tests.test_reveal_gate.scan`, own rewrites: `X1 dict.get() of the bank: ['7 renders a whole raw bank/PBQ record via st.markdown']`. X2, X3, X4, X6 and X7 give the same message (line 6). `X5 json.dumps of a raw PBQ: ['6 renders a whole raw bank/PBQ record via st.code']`. `X10 raw record in session_state then rendered: ['5 stores a whole raw bank/PBQ record in st.session_state']`. New variants are caught too: `N1 tuple unpacking`, `N2 list(...)[0]`, `N3 next(iter(...))`, `N4 f-string !r`, `N5 vars()`. `X8 helper parameter: []` is documented as not followed. `live web_app.py: []` | **VERIFIED-FIXED** for the 8 reported forms. Residual (observation, not counted): `N6 str join over list: []` (`' '.join(map(str, [raw]))`). The docstring calls the scan a guard, not a proof, and no live page has such a render |
| MODES10-03 low: stored 750/900 benchmark shown as 83.3 % | `p06_benchmark.py`: `validate legacy 750/900: ['score_raw looks like a scaled score']`, `validate legacy 180/250: [...same]`, `validate 150/200: []`. Two old-writer rows plus one row written by the real tracker form: `load_benchmarks: [('bm-a1b4c', 75.6, {'correct': 68, 'total': 90})] invalid: 2`. Real tracker page: `tracker shows 83.3: False \| shows 72.0: False \| shows 75.6: True` | **VERIFIED-FIXED**. Observation: the invalid count is computed (`readiness_tracker.py:693`, `invalid_rows`), but no page shows it, so the learner is not told that a row was dropped (display only) |
| MODES8-01 leftover: legacy PBQ fingerprints | `p13_pbq_fp.py` (real writer, older fingerprint forms): `PBQ-0002 rule_table=False fp=legacy_whole: unchanged=None \| review_upgrade=unverified_version \| title_edit=unverified_version`; `fp=current: … review_upgrade=None`. `PBQ-0001 rule_table=True fp=round9_content: unchanged=unverified_version …`; `fp=legacy_whole: unchanged=unverified_version …` | **STILL OPEN**, as documented (fail closed, low; no false credit). The traceability status "OPEN (documented, fail-closed)" is accurate |
| MODES9-01 high: 12 h TTL voids answered Adaptive showings | `p01_adaptive_prov.py`, the real Adaptive page, Q0082 answered sure-correct: `+0h verdict evidence=None first_attempt=None expired_open=[]`, `+13h … evidence=None first_attempt=None expired_open=[('Q0082', '657b…')]`, the same at `+72h` and `+192h` | **VERIFIED-FIXED** |
| MODES9-02 low: honest sibling credit (a reveal row defeated the own-answer exemption) | Adaptive page (`p01`, `p02 honest`): `B (sibling, 2 min after A's valid answer+reveal) verdict: None`. A never-answered member revealed by a session review still blocks (`p17`): `A ledger rows: [('custom_quiz_review', False), ('reveal_custom_quiz_review', False)]` / `B 1 h after … : revealed_repeat`. Fixed-form sessions with immediate feedback (`p03`, real `page_test_mode`): round 10 `sibling B … evidence=None`; round 11 `sibling B … evidence=revealed_repeat` (Objective Test, Custom Quiz, Domain Test) | Adaptive, Sequential, CLI: **VERIFIED-FIXED**. Objective Test / Domain Test / Mixed Practice / Custom Quiz with immediate feedback: **REGRESSED** (MODES11-02). The late-reveal side moved the other way: it now gives false credit (MODES11-01) |
| MODES10-01 (T1) and U1/B-28 (T2), owner-pending, interim rule A | `p02_family.py`, real Adaptive page: `[T1] d6 B … evidence=revealed_repeat` / `[T1] d7.5 C Q4018 sure/True: evidence=None`; `[T2] d6 A … revealed_repeat` / `[T2] d7.5 C … evidence=None`. Honest protections: `[T3] d3 B … None`, `[T5] d8 B … None` / `d9 C … None`, `[honest] d0.01 B … None`. Installed: `evidence.EXEMPTION_RULE = "status_valid"` (`evidence.py:689`) | The documented status (OPEN under rule A, pending B-27) is **accurate**, and the qualifying predicate matches §12 ("status-valid, sure and re-derived correct; may itself be a revealed repeat"). Not re-reported. **The implementation differs from the documented rule in WHICH showings are exempt:** spec §5.4 allows "its showing, the answer, the reveal directly following it", but every reveal row naming the answer is exempt, at any later time. See MODES11-01, which also persists under rules B and C |

## 2. Findings

**MODES11-01 — medium — OPEN: An owned reveal is exempt however late it is: re-opening a finished session's results (shown automatically on every visit to the mode page) displays a family's key, and a sibling answered minutes later is accepted as evidence and as an unseen first attempt, and promotes the retention dimension (round-10 behaviour was blocked; the hole persists under rules B and C)**

Evidence:
- `web_app.py:1653-1654`: whenever a test-mode page (Objective Test, Domain Test, Mixed Practice, Custom Quiz) is
  opened and its saved session is `completed`, the page renders `_session_results`, without any click.
- `_session_results` calls `gate.session_review`. That writes the reveal rows through `ts.record_review_reveal`
  (`test_sessions.py:185-200`). Round 11 (C1): each row names the answered item's `attempt_id` (`_answered_attempt`).
- The page then shows the full answer review: key, explanation and every option's explanation, in an expander opened
  by default (`web_app.py:1811`, `expanded=True`).
- `evidence.collect_exposures` tags such a row `("reveal", attempt_id)`. `owner_of` (`evidence.py:692-705`) accepts
  the link: the answer exists, is on the same item, and has the same fingerprint.
- `unit_mate_revealed` (`evidence.py:813-845`, the check is at `:836-840`) then skips that showing for every sibling
  whenever the owner `_qualifies`. It does so with no time condition: the reveal may come 10 days after the answer.
- Round 10 excused only "the reveal that directly follows it" (`_covered`: the latest preceding non-reveal event had
  to be the valid answer). The session's end row `custom_quiz_review` (`test_sessions._end_exposures`) intervenes, so a
  later results view was not excused. Round 11 deleted that adjacency (C3) and replaced it with ownership alone.
- Spec §5.4 (`evidence-spec.md:128`) limits the exemption to "its showing, the answer, the reveal directly following
  it". Spec §5.5 (`:133`) requires that the unit rule never accept what the same-item rule rejects, except for §12's
  exception, which concerns WHICH answers qualify, not WHEN their showings occur. The same-item control below is
  rejected.
- No round-11 test covers a late owned reveal followed by a sibling answer. T1–T6 and the verdict diff use Adaptive
  histories only (RC-7).

Reproduction (`p16_late_review.py`, real `page_test_mode("Custom Quiz")` and the real Adaptive page):
- day 0: A (Q0082) is answered sure-correct in a Custom Quiz with immediate feedback; the session is finished and its
  results shown;
- day 10: the learner opens the Custom Quiz page;
- 5 min later: the sibling B (Q4017), or A itself (control), is answered sure-correct.

Exact output:

```text
=== snap-c11-20261110   (round 10)
day 10: A's explanation displayed again on opening the page: True
A ledger rows: [('reveal_custom_quiz_immediate', '11-20T09:00', False), ('custom_quiz_review', '11-20T09:00', False), ('reveal_custom_quiz_review', '11-20T09:00', False), ('reveal_custom_quiz_review', '11-30T09:00', False)]
sibling Q4017 answered sure-correct 5 min after A's key was displayed: evidence=revealed_repeat first_attempt=prior_exposure
  mastery 1.2-C15 {'foundational': 'emerging', 'understanding': 'none', 'application': 'none', 'advanced': 'none', 'retention': 'none', 'pbq': 'none', 'calibration': 'insufficient'}
same Q0082 answered sure-correct 5 min after A's key was displayed: evidence=revealed_repeat first_attempt=prior_exposure
=== snap-c12-20261111   (round 11)
day 10: A's explanation displayed again on opening the page: True
A ledger rows: [('reveal_custom_quiz_immediate', '11-20T09:00', False), ('custom_quiz_review', '11-20T09:00', False), ('reveal_custom_quiz_review', '11-20T09:00', True), ('reveal_custom_quiz_review', '11-30T09:00', True)]
sibling Q4017 answered sure-correct 5 min after A's key was displayed: evidence=None first_attempt=None
  under each EXEMPTION_RULE: {'status_valid': None, 'evidence': None, 'key_honest': None, 'none': 'revealed_repeat'}
  mastery 1.2-C15 {'foundational': 'emerging', 'understanding': 'emerging', 'application': 'none', 'advanced': 'none', 'retention': 'demonstrated', 'pbq': 'none', 'calibration': 'insufficient'}
same Q0082 answered sure-correct 5 min after A's key was displayed: evidence=revealed_repeat first_attempt=prior_exposure
```

The same output was produced with `feedback="end"`.

Consequences:
- An answer given 5 minutes after the family's full worked key was displayed:
  - counts as Adaptive Mastery evidence;
  - counts as a readiness unseen first attempt (and so for the tracker and mock freshness, which use the same
    `first_attempt` rule);
  - turns `retention` (and `understanding`) of concept 1.2-C15 from `none` to `demonstrated` (and `emerging`).
- The same timeline on one item is rejected.
- This is not MODES10-01/U1: A's answer is an honest first answer, not a revealed repeat. Neither rule B nor rule C,
  the owner's B-27 candidates, closes it. Only rule E does.
- The trigger is ordinary navigation: opening a test-mode page re-displays the last completed session's review. The
  only conditions are a sure-correct mate answer, a results view ≥ 7 days after the session (inside 7 days the
  session's unowned end row still blocks), and a sibling answered within 7 days of that view.

Expected:
- A mate's owned showing is excused only if it is the showing, the answer, or the reveal at answer time and its
  immediate re-renders (spec §5.4).
- A later display of the key, such as a results page re-opened days later, is a foreign exposure for every OTHER item
  of the unit. It remains the owner's own exposure for the owner's own answer (spec §7.3).
- A time bound (for example "no non-reveal event of the unit in between", as round 10 had, or "within the owner's
  sitting") restores §5.5.

Severity: medium. The error is in the non-conservative direction: false credit in the primary evidence mode and in
readiness first attempts. It was introduced in round 11 and contradicts the documented rule (§5.4/§5.5).

Root-cause category: RC-1

**MODES11-02 — low — OPEN: The immediate-feedback reveal of the four fixed-form modes is still written without its attempt, so an honest sure-correct answer's family siblings are blocked for 7 days (Objective Test, Domain Test, Mixed Practice, Custom Quiz); histories written by round 10 lose this credit when re-read**

Evidence:
- `test_sessions.py:1061` (`_commit_reveal`, called by `answer_mcq`/`answer_pbq` right after the answer is saved):
  ```python
  reveal_gate.record_reveal(f"{state['mode']}_immediate", state["session_id"], [(index, it["id"], it["kind"])])
  ```
  This is a 3-tuple: no `attempt_id` and no `content_fingerprint`. Every other C1 call site passes the 4/5-tuple.
- On the following page render, `gate.session_item_feedback` writes the same reveal with `attempt_id`. Its
  `exposure_id` is `reveal_<mode>_immediate:<session>:<index>:<minute>:<item>`, identical within the same minute.
  `evidence.record_exposures` (`evidence.py:1524`) skips it as already stored.
- The surviving row is resolved by `_legacy_reveal_ref` (`evidence.py:1318-1332`): its ref is the item INDEX ("0"),
  and its sitting is the session id. Neither is an answer key, so `owner_of` returns None and the reveal is unowned.
  `unit_mate_revealed` then counts it against every sibling for 7 days.
- Round 10 excused it by adjacency. The engine notes (§23 C1: "Reveal rows name the attempt they reveal") and the
  verdict diff ("no honest fixture history lost an accepted answer"; page-written runs are Adaptive only) do not
  mention this path.
- Sequential uses the same 3-tuple (`test_sessions.py:1586`). It is harmless there because its ref IS the attempt id:
  `p04` shows the sibling credited.

Reproduction (`p03_session_reveal.py`, real `page_test_mode`, immediate feedback):
- A (Q0082) is answered sure-correct and its feedback shown, then re-rendered 3 minutes later;
- the sibling B (Q4017) is answered sure-correct on the real Adaptive page 13 minutes after A;
- `p03b_judge.py` re-reads the round-10-written files with the round-11 code.

Exact output:

```text
=== snap-c11-20261110
Objective Test … sibling B (Adaptive, 13 min after A's honest sure-correct answer): evidence=None first_attempt=None
Custom Quiz    … sibling B … evidence=None first_attempt=None
Domain Test    … sibling B … evidence=None first_attempt=None
=== snap-c12-20261111
Objective Test answer runs: ['rerun', 'done'] | feedback shown: True
  ledger A: reveal_objective_test_immediate | attempt_id: None | exposure_id: reveal_objective_test_immediate:55098662c4d94f52:0:20261120T0900:Q0082
  ledger A: reveal_objective_test_immediate | attempt_id: a1252cdd16d147a0a191c438efc31ce5 | exposure_id: reveal_objective_test_immediate:55098662c4d94f52:0:20261120T0903:Q0082
  A record evidence: None
  sibling B (Adaptive, 13 min after A's honest sure-correct answer): evidence=revealed_repeat first_attempt=prior_exposure
Custom Quiz … sibling B … evidence=revealed_repeat first_attempt=prior_exposure
Domain Test … sibling B … evidence=revealed_repeat first_attempt=prior_exposure
== round-10-written history judged by the round-11 tree
   Q0082 objective_test sure True -> evidence None | first_attempt None
   Q4017 bank sure True -> evidence revealed_repeat | first_attempt prior_exposure
```

Expected:
- `_commit_reveal` passes the item's attempt id and the version answered, as `session_item_feedback` already does.
- Legacy test-session rows (index refs) could be resolved through the session document's
  `items[index].attempt_id`.
- An honest answer's own reveal then excuses its siblings, as on the Adaptive page (spec §5.4, the MODES9-02 fix).

Severity: low. The direction is conservative: no false credit. Honest siblings are delayed by up to 7 days in four
modes, and stored round-10 histories lose credit they had. This has the same effect class and rating as MODES9-02.

Root-cause category: RC-2

## 3. Regression review of the M7 scope

Seven modes (`p14_modes.py`, real `ts.build_session` and the real pages; exact output):
- Objective Test: `items 12 dups 0 retired set() ineligible [] domains {'3.0': 12}`.
- Domain Test: `items 25 dups 0 … domains {'5.0': 25}`.
- Mixed Practice, balanced: `items 50 … domains {'2.0': 10, '4.0': 10, '1.0': 10, '3.0': 10, '5.0': 10}`.
- Mixed Practice, exam-weighted: `items 100 … domains {'5.0': 20, '2.0': 22, '4.0': 28, '3.0': 18, '1.0': 12}`.
- Custom Quiz: `items 20 … domains {'4.0': 18} diffs {'hard': 18} pbqs ['PBQ-0001', 'PBQ-0007']`.
- Honest shortfall: `items 30 … shortfall True | msg: Not enough eligible questions: 200 requested, 30 available; 22
  more held for spacing …`. The plan is not padded.
- Mock (real page): `mock: items 90 | PBQs 3 | minutes 90 | dups 0`. While 12 items were browsed and answered:
  `explanation/option-explanation strings displayed …: 0 | disclaimer: True`.
- Sequential Learning (real page, `p04`): lesson, served item, answer, re-render. The reveal row is linked to its
  attempt through the legacy ref; a family mate answered 12 min later is credited (`evidence=None`).
- Adaptive Mastery: §1 above and the learner runs below.

Reveal gate and confidence before reveal (`p14`):
- `Adaptive submit without confidence: ['Choose an answer and a confidence rating first. Nothing has been revea'] |
  history rows 0 | reveal rows 0 | key text shown: False`.
- `Session submit without confidence: [...same...] | history rows 0 | key shown: False`.
- `answer_mcq(confidence=None): refused SessionError | history rows 0`.

Grading only the version shown:
- PBQ Practice, revised between display and submit (`p08`): `['PBQ-0002 was revised after it was shown, so this
  answer was not graded or saved. …'] | records: 0`.
- Custom Quiz MCQ revised after it was shown (`p08`): the page withdraws it (`Skipped (no longer an eligible reviewed
  item): Q1121`); `study rows: 0`.
- Mock PBQ revised during the sitting (`p18`): `PBQ attempts recorded: 0`; stored item
  `{'id': 'PBQ-0080', 'max': 0, 'version_changed_since_shown': True}`; review `This PBQ's solutions are withheld …`.

Round-11 provenance per mode:
- **Adaptive** (`p01`):
  - the open row carries `owner_attempt_id`, `session_id` = the record's `session_id`, and the fingerprint shown;
  - the reveal row `reveal_adaptive_session` carries the same `attempt_id` and fingerprint;
  - `record fp == bank fp: True`.
- **Session immediate feedback**: the first row has no attempt (MODES11-02); later re-renders do.
- **Session review**: rows name answered attempts; an unanswered item stays unowned (`p17`).
- **Sequential**: legacy ref only (works).
- **CLI quiz** (`p09`, real `main.run_quiz`):
  - `CLI ledger rows: [('reveal_cli_quiz', True, True)]` (attempt and fingerprint linked);
  - same item on the web 2 h later: `revealed_repeat`;
  - sibling after a CLI sure-correct answer: `None`; after a CLI guess: `revealed_repeat`.

PBQ responses (`p07`, real pages):
- **PBQ Practice**: all 77 PBQs, a random and a perfect answer each:
  - `records : 154`, `responses_match : 154`, `status_blockers : {}`, `regrade_problems : []`;
  - `perfect_full : 77`;
  - `pbq reveal rows naming their attempt: 154 of 154`.
  - Tampering is caught: `tamper_caught : 147`. The 7 "misses" are random answers whose score is 0, so emptying their
    responses regrades to the same 0 and is consistent.
- **Session PBQ** (Custom Quiz): `{'responses_stored': True, 'responses_match': True, 'fp_is_shown': True,
  'shown_at': True}`; status/regrade/tamper: `(None, None, 'inconsistent_record', 'inconsistent_record')`.
- **Mock PBQ**: `{'responses_stored': True, 'responses_match': True, 'fp': True, 'shown_at': True, 'fraction': 1.0}`;
  the same tamper result; first attempt `None`.

Restart and reload (`p10`, two processes, one data dir). The history is page-written and mixed: Adaptive answers, an
orphaned showing, and an in-progress Custom Quiz with one item on screen.
- `fresh process, same T: identical: True`;
- `after resume + Adaptive start, same T: identical: True`;
- `at T+~1.5h vs T, changed verdicts: {}`.

Pre-round-11 histories (`p11`). The round-10 tree's own pages and writers wrote the history:
- `old reveal rows with attempt_id: 0 | old adaptive_open with session_id: 0 | old PBQ rows with responses: 0`.
- Judged by the round-11 tree: `12 of 12 verdicts identical`; PBQ provenance `['legacy_derived', 'legacy_derived']`.
  All 13 pages render `done` with no error.
- 22 malformed variants of those rows:
  - attempt ids as int, list or empty; exposure ids missing, int or odd; sittings with colons; contexts as int;
  - naive or garbage times; owner and session ids of the wrong type; PBQ responses as list, string, unknown task or
    wrong types; item_results as a string.
  - Every one is judged without a crash (`page crashes: none`). Bad times give `exposure_unknown_time`; bad PBQ
    responses give `inconsistent_record`.
- Exception: legacy test-session immediate reveals lose honest sibling credit (MODES11-02, `p03b`).

Real Adaptive page, page-selected items (`p12`, 10 days × 12 answers, objectives 1.2 and 2.1):
- **Honest learner:**
  - 1.2: `verdicts {('positive', None): 73, ('positive', 'revealed_repeat'): 47}`, blocked by cause `{'same item
    re-served within 7 d': 44, 'family-mate showing only': 3}`, `demonstrated concept-dimensions: 20`;
  - 2.1: `68 / 52`, `{'same item …': 50, 'family-mate showing only': 2}`, demonstrated `48`;
  - every family-mate block comes from a sibling the harness left on screen unanswered at a day's end (an `open` row
    with no owner and its `adaptive_unanswered` row; `p12b` diagnosis). That is conservative and correct.
- **Seen-answer learners** (the first response to a unit is a guess, a miss or unsure-correct; after a reveal, a
  memorised sure key):
  - guess 1.2: `{('negative', None): 86, ('positive', 'revealed_repeat'): 34}`, accepted `{}`;
  - guess 2.1: `69 / 51`, accepted `{}`;
  - miss 1.2: `87 / 33`, accepted `{}`;
  - miss 2.1: `69 / 51`, accepted `{}`;
  - unsure 1.2: `87 / 33`, accepted `{}`;
  - unsure 2.1: `85 / 34`, with one acceptance classed `accepted in gap: every in-gap showing owned by a sure-correct
    mate answer (rule A, documented)`, a T1 chain;
  - every seen-answer learner: `demonstrated concept-dimensions: 0`;
  - the class "unowned or owned by a guess/miss/unsure (DEFECT)" never occurs.
- Forced page timelines (`p02`), all `revealed_repeat` / `prior_exposure` within 7 days:
  - guess → sibling d1;
  - miss → sibling d2;
  - unsure-correct → sibling d3;
  - correct guess → sibling d6.9;
  - guess → same item d1.

Readiness Tracker, Study Planner, Readiness, Objective Mastery:
- **Page probe** (`p14`):
  - `Readiness Tracker: done | explanation strings shown: 0 | claim phrases: [] | EXPERIMENTAL: True`;
  - `Study Planner: done | … 0 | []` (shows "Advisory only …" and "readiness verdict (experimental)");
  - `Readiness: done | … 0 | [] | EXPERIMENTAL: True`;
  - `data files unchanged by the three pages: True`.
- **Same evidence context** (`p15`, a copy of the honest 2.1 run):
  - `context accounting: {'positive': 68, 'excluded:revealed_repeat': 52}`;
  - `tracker accounting: {'positive_evidence': 68, 'negative_evidence': 0, 'correct_not_sure': 0, 'excluded':
    {'revealed_repeat': 52}}`;
  - `verdicts: tracker insufficient_evidence | planner insufficient_evidence`;
  - `data files unchanged by four pages + reports: True`.
- **Benchmark log** (`p06`):
  - `after 40 concurrent appends: rows 43 errors [] mode 0o600`;
  - `append twice: True False`;
  - `leftover temp files: []`;
  - `malformed: HistoryFormatError | bytes unchanged: True`;
  - `bad scores all refused` (`inf nan 101 -1 8/7 7/0 100/900 201/250`).

Other observation (not counted, pre-existing in round 10, conservative): a finished session's end row
(`<mode>_review`, `test_sessions._end_exposures`) carries no attempt id. It is unowned and blocks the siblings of
every answered item for 7 days after the session ends (`p03 … finish`: `revealed_repeat` on both trees).

## 4. Tests run (snapshot, fresh temp cwd, fresh SPE_DATA_DIR, system python3, no Streamlit)

| Run | Exact result |
|---|---|
| `tests.test_round11_workflows tests.test_round10_repairs tests.test_round9_repairs tests.test_reveal_gate tests.test_modes7_repairs tests.test_test_sessions tests.test_benchmark_log tests.test_readiness_tracker tests.test_planner tests.test_web_modes` (`PYTHONPATH=<snap>/src:<snap>`) | `Ran 215 tests in 160.466s` / `OK (skipped=17, expected failures=2)`; exit 0; `cwd files: 0 data files: 0` afterwards |
| `python3 -m unittest discover -s <snapshot>/tests -t <snapshot>` (full core suite) | `Ran 1459 tests in 3729.586s` / `OK (skipped=70, expected failures=2)`; exit 0; `cwd files: 0 data files: 0` afterwards. The 2 expected failures are T1/T2 (B-27). The suite passes but has no test for MODES11-01 or MODES11-02 |

Not run:
- Playwright e2e (`tests_e2e`);
- the `.venv-web` Streamlit AppTest modules (they skip under system python3);
- `tools/mastery_validity_sim.py`, `tools/attainability_sim.py` and `tools/round11_b27_measure.py`.

## 5. Summary

| ID | Severity | Status | Title |
|---|---|---|---|
| MODES10-02 | low | VERIFIED-FIXED (8 forms); X8 documented; N6 residual noted | Scanner forms |
| MODES10-03 | low | VERIFIED-FIXED | Stored 750/900 benchmark rows |
| MODES8-01 leftover | low | STILL OPEN (documented, fail closed) | Legacy / round-9 PBQ fingerprints |
| MODES9-01 | high | VERIFIED-FIXED | 12 h TTL voided answered Adaptive showings |
| MODES9-02 | low | VERIFIED-FIXED on Adaptive / Sequential / CLI; REGRESSED in the fixed-form modes (MODES11-02) | Honest sibling credit |
| MODES10-01, U1/B-28 | (owner-pending) | OPEN under rule A, documented status accurate | Not re-reported |
| MODES11-01 | medium | OPEN | Owned reveals are exempt at any later time: a re-opened results page leaks a family key with sibling credit |
| MODES11-02 | low | OPEN | Session immediate-feedback reveal written without its attempt: honest siblings blocked |

The round-11 writer changes work as intended in Adaptive, Sequential, PBQ Practice, session PBQs, the mock and the
CLI:
- PBQ responses are stored and regraded on the version shown;
- restart and reload give the same verdicts;
- old histories load and fail closed without crashing;
- honest Adaptive learners get credit;
- guess, miss and unsure learners are blocked on the item and its siblings within 7 days.

Two defects remain, both from the new ownership model:
- MODES11-01 (medium): ownership has no time bound, so a results page re-opened days later gives false credit to a
  sibling (it was blocked in round 10);
- MODES11-02 (low): one writer still discards the attempt id, so honest credit is lost in four modes.

One medium finding is open beyond the owner-pending items, so the gate cannot pass.

**Overall verdict: FAIL**
