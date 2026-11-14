# Study-mode audit MODES12 (round-13 re-review): independent Claude review

- **Reviewer:** a fresh, independent, adversarial, read-only Claude reviewer. It did not write this code. This is AI-agent
  review, not a Codex audit, and not SME or human verification.
- **Snapshot:** `snap-c13-20261111` (`scratchpad/snapshots/snap-c13-20261111`).
- **Manifest:** `scratchpad/snapshots/snap-c13-20261111.MANIFEST.sha256`, sha256
  `182a6329034b88313a36f099d526ffaeffa5d217c3780b67242e83fd490e1884`, 1618 entries.
  - The manifest is a sibling file of the snapshot. The prompt's path, `docs/completion/codex/snap-c13-20261111.MANIFEST.sha256`
    inside the snapshot, does not exist.
  - `sha256sum -c` run from inside the snapshot: 1618 lines report `: OK` and no line reports anything else.
- **Method:**
  - All probes are under `scratchpad/m12review/`. They run through `run.sh`, which gives each run:
    - a fresh `mktemp -d` cwd and a fresh `SPE_DATA_DIR` under `m12review/tmp/`;
    - `TMPDIR` set there, `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<snapshot>/src`;
    - the interpreter `.venv-web/bin/python`.
  - Pages were driven with **real Streamlit `AppTest`** on the snapshot's `web_app.py`, which includes its `run()` dispatcher
    and sidebar navigation. The harness is this reviewer's own (`h.py`).
  - `clock.py` replaces `datetime.datetime` before any engine import. The base time is 2026-11-20 09:00 UTC, and each call
    adds 1 ms. numpy, pandas, pyarrow and streamlit are imported first with the real class.
  - Forcing is limited to two mechanisms:
    - the RNG seed the page's own `build_session` call draws (`h.force_seed`), so that a chosen item comes first in a
      Custom Quiz or Objective Test plan;
    - the Adaptive page's current, not-yet-displayed step, pointed at a chosen family member (`h.adaptive_force`).
  - Everything else is done by the pages' own code: every write, every eligibility, version and spacing check, every
    reveal and every results page. The multi-mode learner (`p08`) forces nothing.
  - CLI writers were driven through `main.run_quiz`, `exam_cli.run_adaptive_session`, `run_pbq` and `run_mock`, with
    scripted `input` / `ask`.
  - No git, network or install was used, and no paid API. `data/user` was never read. No snapshot or repository file was
    modified, and no `__pycache__` was written into the snapshot.
- **Families used:**
  - FAM-D14-0012, concept 1.2-C15: A=Q0082 (easy), B=Q4017 and C=Q4018 (medium).
  - Units come from `evidence.unit_map` (`p00_units.py`).
- **Trust boundary:** the owner's Q1/Q8 rubric was applied as given. Every finding below was reached through records that the
  production writers produced.

## 1. Re-verification of earlier findings

| Finding | Probe (own) | Decisive exact output | Verdict |
|---|---|---|---|
| MODES11-01 medium: an owned reveal is exempt however late (reopened Custom Quiz results) | `p02_late_review.py immediate Q4017`; `p02_late_review.py end Q4017` | Immediate feedback: `A ledger rows: [('reveal_custom_quiz_immediate', '11-20T09:00', …), ('reveal_custom_quiz_immediate', '11-20T09:01', …), ('custom_quiz_review', '11-20T09:01', None, …), ('reveal_custom_quiz_review', '11-20T09:01', 'c129…', …), ('reveal_custom_quiz_review', '11-30T09:01', 'c129…', …)]`, then `Q4017 answered sure-correct 5 min after A's key was redisplayed: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}`, and mastery 1.2-C15 is `retention: 'none'`, `understanding: 'none'`. With `feedback=end` the result is the same: `{'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}`. `rejected: []` | **VERIFIED-FIXED** |
| MODES11-02 low: the fixed-form immediate reveal was unowned | `p03_immediate_sibling.py "Custom Quiz" custom_quiz` and `"Objective Test" objective_test` | `ledger A: reveal_custom_quiz_immediate \| attempt_id: f310abe9… \| sitting: b4184b82e2a944d2 \| fp: True` (both rows, the second from the re-render 3 min later). `sibling B (Adaptive, 13 min after A, A's session still open): {'status': None, 'evidence': None, 'first_attempt': None}`. Objective Test gives the same: `… {'status': None, 'evidence': None, 'first_attempt': None}` | **VERIFIED-FIXED** (Custom Quiz, Objective Test). Domain Test and Mixed Practice share `_commit_reveal` (`test_sessions.py:1059-1070`). They were driven only in `p08`, which checked rejections and not this timeline |
| MODES9-01 high: the 12 h TTL voided answered Adaptive showings | `p11_modes9.py` | `+13h A verdict: {'evidence': None, 'first_attempt': None} expired_open: [('Q0082', '5c24…')]`. The output is the same at +72h and +192h | **VERIFIED-FIXED** |
| MODES9-02 low: honest sibling credit on the Adaptive page | `p11_modes9.py` | `B 2 min after A (same Adaptive session): {'status': None, 'evidence': None, 'first_attempt': None}` | **VERIFIED-FIXED** |
| MODES10-02 low: the reveal scanner missed forms | `p12_modes10.py` (the snapshot's `tests.test_reveal_gate.scan` on own inputs) | `X1 dict.get of the bank -> ['4 renders a whole raw bank/PBQ record via st.markdown']`; `N6 join over list -> []` | Still fixed for the reported form. The N6 residual is unchanged and was an observation in modes11. Only partly re-checked |
| MODES10-03 low: a 750/900 benchmark was shown as a percentage | `p12b_bench.py` | `writer record problems: []`; `legacy 750/900: ['invalid score_percent', 'invalid score_raw', 'unexpected fields: score_max']` | Rejected (fail closed). Partial re-check: the legacy rows are this reviewer's approximation of the old field names, and the tracker page was not re-rendered with them |
| Q4 bound: 12 h | `p09_bounds.py ttl:11`, `ttl:13` | 11 h re-render, then B: `{'status': None, 'evidence': None, 'first_attempt': None}`. 13 h re-render, then B: `{'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}` | As specified (§5.4) |
| Q4 bound: before the sitting's next answer | `p09_bounds.py nextanswer` | Tab 2 answered the session's next item (Q0092), then tab 1 re-rendered A's feedback: `A ledger: [('reveal_custom_quiz_immediate', '11-20T09:00'), ('reveal_custom_quiz_immediate', '11-20T09:04')]`, and `B: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}` | As specified |
| Owner-pending T1/T2 under rule A | code: `evidence.py:850-851` `EXEMPTION_RULE = "status_valid"` | `p04_spaced_review.py adaptive`: A's own revealed repeat (a day-1 re-answer after its day-0 reveal, `evidence: 'revealed_repeat'`) still exempts sibling B (`B … {'evidence': None, 'first_attempt': None}`) | Documented status accurate (B-28/U1 under rule A). Not re-reported |
| MODES8-01 legacy PBQ fingerprints | — | not re-run | Not checked (owner-pending, no change claimed) |

Snapshot unit tests (own run, temp cwd, `discover -s <snap>/tests -t <snap> -p "test_round13*.py"`): `Ran 29 tests in 62.578s`
/ `OK`.

## 2. Findings

**MODES12-01 — high — OPEN: every honest mock with an answered PBQ (web page and CLI) is rejected for readiness as `item_inconsistent_record`, because the Q7 check compares the mock's weighted PBQ points (scale 3) with the native row's raw score (scale 7-15); a mock with its PBQs left blank qualifies instead**

Evidence:
- `readiness.py:492-509` (`_mock_pbq_problem`, new in round 13; absent from snap-c12) requires
  `abs(points - n.get("score", -1)) <= 1e-3 and abs(maximum - n.get("max", -1)) <= 1e-3`.
- A mock record's PBQ item is written by `mock_exam.py:194-210`:
  - `"points": round(weight * result["fraction"], 4)` and `"max": weight`;
  - `weight = policy["pbq_point_weight"]` = 3 (`data/exam_profile_sy0_701.json:29`).
- The native row is written by `pbq.create_pbq_attempt` (`pbq.py:757`): `"score": result["score"], "max": result["max"]`,
  the raw task points. Bank PBQ maxima are 7-15 (none is 3).
- The two values agree only when the PBQ score is 0 or the PBQ's raw maximum is 3. So every answered, non-zero mock PBQ fails
  the check. An unanswered PBQ (0 points, no native row) passes (`readiness.py:500-501`).
- The only test, `tests/test_round13.py:194-207`, asserts that the forged record is rejected. It never asserts that the
  honest record qualifies (RC-7, RX-6).
- `round13-verdict-diff.md` reports "0 readiness changes" over 48 page-written histories. None of those histories contains a
  mock.

Reproduction: `p07_mock.py 90` and `p07_mock.py 90 blank`. A full 90-item mock on the real Mock Exam page: every MCQ answered
correctly and sure, and the 3 PBQs answered (or left blank), then submitted. The output files are `out/p07_90.txt` and
`out/p07_90_blank.txt`.

```text
mock records: 1 | native PBQ rows: [('PBQ-0080', 'mock_exam', 'mock-2026-11-20T09:00:00.004000+00:00-PB', 2.4445, 14, 0.175, True), ('PBQ-0073', ..., 0.4167, 10, 0.042, True), ('PBQ-0016', ..., 0.5, 11, 0.045, True)]
mock PBQ items: [('PBQ-0080', 0.5238, 3, True), ('PBQ-0073', 0.1251, 3, True), ('PBQ-0016', 0.1365, 3, True)]
readiness.mock_evidence: ... "items": 90, "rejected": ["item_inconsistent_record"], "ineligible_items": {"inconsistent_record": 3}, ... "qualifying": false
native PBQ verdicts: [('PBQ-0080', None, None), ('PBQ-0073', None, None), ('PBQ-0016', None, None)]
rejected: []
--- same sitting, PBQs left blank:
mock PBQ items: [('PBQ-0080', 0.0, 3, False), ('PBQ-0073', 0.0, 3, False), ('PBQ-0016', 0.0, 3, False)]
readiness.mock_evidence: ... "items": 90, "rejected": [], "ineligible_items": {}, ... "qualifying": true
```

The CLI mock (`exam_cli.run_mock`, in `p08_workflow.py`, `out/p08.txt`) gives
`mocks: [(10, ['short', 'item_inconsistent_record'], {'inconsistent_record': 1})]`.

Expected:
- A mock PBQ's points are derived from the native row on the mock's own scale: `points == round(weight * native.fraction,
  4)` and `max == weight`. Equivalently, compare the fractions.
- An honest full mock with answered PBQs is not rejected.
- Leaving PBQs blank never makes a mock more likely to qualify.

Consequences:
- The readiness mock gate cannot be met by an honest learner who attempts the PBQs. That gate feeds the readiness tracker and
  the planner, which use the same `mock_evidence`.
- Skipping every PBQ is the only way to get a qualifying mock (perverse incentive).
- No false credit is given. The native PBQ rows themselves stay valid first attempts (`pbq_evidence` gives
  `first_seen_in_mock: 3`).

Reachability: production (ordinary use of the Mock Exam page and of `--mock`). Impact: systematic false rejection of honest
learners in a whole readiness gate (a round-13 regression), plus an incentive to leave PBQs blank. No false credit.

Root-cause category: RC-5 (two sources of one PBQ fact with no defined derivation between their scales) / RX-3.

**MODES12-02 — low — OPEN: the Spaced Review page's immediate feedback is classified as a "results / review page", so an accepted sure-correct review answer still reveals its family to every sibling for 7 days (the Adaptive Session, Adaptive Quiz and CLI review paths do not)**

Evidence:
- `web_app.py:461-463`: the Spaced Review page records its per-answer feedback with `where="spaced_review"`, giving the
  context `reveal_spaced_review` (`test_sessions.py:177`).
- `evidence.py:961-964` `_immediate_reveal` decides "immediate" from the context string: `startswith("reveal_") and not
  endswith("_review")`. So `reveal_spaced_review` is treated like a session results page, and `own_answer_exempt`
  (`evidence.py:988`) never exempts it.
- Spec §5.4 exempts "an immediate-feedback reveal (not a results / review page …) naming the answer, written in the answer's
  sitting". This reveal names the attempt, is written in its sitting (the attempt id) and is shown right after the answer.
- The CLI review path (`run_review` → `run_quiz`) writes `reveal_cli_quiz` (`main.py:241`), which is treated as immediate, so
  the same learning action is judged differently on the web and in the terminal.
- No test covers this context (`grep spaced_review tests/` finds only a page test and the C9 labels).

Reproduction: `p04_spaced_review.py review 8` against its control, `p04_spaced_review.py adaptive 8`.
- Day 0: A (Q0082) is answered sure-correct on the Adaptive page.
- Day 9 (A overdue): A is answered sure-correct on the real Spaced Review page, or in the control on the Adaptive page.
- 10 min later: sibling B (Q4017) is answered sure-correct on the Adaptive page.

Exact output (`out/p04_review8.txt`, `out/p04_adaptive8.txt`):

```text
review:   A repeat ( review ): {'status': None, 'evidence': None, 'first_attempt': 'prior_exposure'}
          A ledger: [('adaptive_open', '11-20T09:00'), ('reveal_adaptive_session', '11-20T09:00'), ('reveal_spaced_review', '11-29T09:01')]
          sibling B 10 min after A's review answer: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}
          mastery 1.2-C15: {'foundational': 'emerging', 'understanding': 'none', ... 'retention': 'demonstrated', ...}
control:  A repeat ( adaptive ): {'status': None, 'evidence': None, 'first_attempt': 'prior_exposure'}
          sibling B 10 min after A's adaptive answer: {'status': None, 'evidence': None, 'first_attempt': None}
          mastery 1.2-C15: {'foundational': 'emerging', 'understanding': 'emerging', ... 'calibration': 'calibrated'}
```

Here A's day-9 answer is itself accepted evidence (delayed retrieval). It therefore qualifies under every candidate rule
except E, so the outcome does not depend on the pending T1/T2 decision.

Expected:
- Classify reveals by an explicit writer-declared kind (immediate vs results/review), not by a suffix of the context name.
- Spaced Review feedback is the same-sitting immediate reveal of its answer (§5.4).

Reachability: production (the Spaced Review page). Impact: conservative. An honest sibling's credit and readiness first
attempt are delayed by up to 7 days. There is no false credit.

Root-cause category: RC-1 (the exemption scope is decided by a context-name heuristic) / RX-5 (writer contexts were not
enumerated).

**MODES12-03 — low — OPEN: an answer recorded by the production writer on a version later replaced by a key-changing (invalidating) revision is rejected as `inconsistent_record` instead of `superseded_version`, because the outcome is re-derived from the CURRENT key; such honest records lose their review-schedule role (Q2) and are listed as "rejected"**

Evidence:
- `evidence.py:488-498` (`_row_mcq_outcome`) and `:501-507` (`_row_mcq_derived`) compare the stored outcome with
  `_key_index(item)`, which is the bank's current key.
- Spec §2.0 / §2.1 (table row, `evidence-spec.md:79`) requires "the answer vs the key of the version answered". For a
  superseded version the old key is not stored anywhere, so the outcome cannot be re-derived. The record should stay a status
  failure (`superseded_version`). Spec §2 says status failures "still shape the review schedule".
- `_row_mcq_version` (`evidence.py:456-462`) deliberately lets superseded records through as a status. The next schema row
  then calls them contradictory.
- `content_revisions.json` has 19 invalidating revisions. Some of them change the key, for example Q3283: "backup schedule in
  the key changed".

Reproduction: `p05_superseded.py`. The records are built with `history.create_attempt_record`, the production writer, as it
wrote them before the revision (version = the revision's `previous_fingerprint`, dated 2 days before `revised_at`).

```text
Q3283 current key 1 [(1, True, 'superseded_version'), (1, False, 'inconsistent_record'), (2, True, 'inconsistent_record'), (2, False, 'superseded_version'), ...]
Q3283 old-version answer=2 stored correct=True: status=inconsistent_record | schedule entries=0 [] | due=[]
Q3283 old-version answer=2 stored correct=False: status=superseded_version | schedule entries=1 ['3.4-C27'] | due=['Q3283']
Q3283 old-version answer=1 stored correct=False: status=inconsistent_record | schedule entries=0 [] | due=[]
```

Whichever option was the old key, the learner's correct answer to the old version (stored `True`) is rejected. So is a miss
that happened to choose today's key.

Expected: when the answered version is not the current one and its key is unknown, skip the outcome-derivation rows. The
record is then a status failure (`superseded_version`): exposure only, still scheduled for review, and not "rejected".

Reachability: production-written records that predate a key-changing content revision (any existing learner history,
including the owner's, which was not censused). Q9 makes such revisions a routine process. Impact: conservative. There is no
credit either way. The revised item is not re-scheduled, and honest records are mislabelled as contradictory diagnostics.

Root-cause category: RX-1 / RC-4 (the validity predicate checks a derivation that is impossible for the version answered).

## 3. Task results

### Task 2: realistic workflows, all modes

- `p08_workflow.py` (output in `out/p08.txt`) simulates an unforced learner over days 0, 1 and 9 across these modes:
  - Adaptive Session (14 answers) and Adaptive Quiz (3);
  - Objective Test (immediate), Domain Test (end) and Mixed Practice (immediate);
  - Custom Quiz with PBQs, once with immediate and once with end feedback (20 answers, 2 PBQs);
  - Sequential (lesson and 3 answers);
  - Spaced Review (25 answers);
  - CLI quiz (3), CLI adaptive (3), CLI PBQ (1) and CLI mock (10).
- Every read page ran without exception: Dashboard, Today, Objective Mastery, Readiness, Readiness Tracker, Study Planner and
  Progress Analytics.
- Verdict counts at day 9: `study rows 78 pbq rows 4 mocks 1 ledger 239 | rejected [] | evidence blockers {None: 67,
  'revealed_repeat': 11}`.
- The PBQ Practice step of `p08` failed in this reviewer's harness (`KeyError 'pbq-again'`). It was then exercised separately
  in `p10_pbq_practice.py`.
- Reveal leaks beyond T1/T2: none found.
  - The reopened results path is closed (MODES11-01).
  - Late re-renders (13 h), re-renders after the sitting's next answer, session review pages and mock reviews are all
    non-exempt (`p02`, `p09`).
  - Observation (policy, not a finding): a re-render of the Adaptive feedback 11 h after the answer, after the learner left
    the tab open, is still exempt (`p09 ttl:11`). The spec's 12 h "on screen" bound allows this.
- Honest credit loss: MODES12-01 (mocks) and MODES12-02 (Spaced Review).
  - In-session siblings are credited after an immediate reveal (`p03`).
  - Same-session Adaptive siblings are credited (`p11`).
  - By design under Q4, a sibling answered within 7 days after any fixed-form session's results page is blocked: the results
    page reveals every key and is never exempt.

### Task 3: round-13 rejection rules against production records

- No production-written record was rejected in any run (`rejected: []` in `p02`, `p03`, `p04`, `p07`, `p08` at each day,
  `p09`, `p10`). This covers the stored-outcome contradiction, identity collisions and quarantine.
- Two false rejections do come from the round-13 checks:
  - the mock-level Q7 check (MODES12-01);
  - the outcome row on records of superseded versions (MODES12-03).

### Task 4: native PBQ row (Q7) end to end

- **PBQ Practice page** (`p10_pbq_practice.py`):
  - Both attempts store `responses` and the fingerprint, and both have `regrade problem: None`.
  - The second attempt (after Try again) is `first_attempt: 'prior_exposure'`.
  - The reveal rows name their attempt: `ledger: [('reveal_pbq_practice', '09:00', True), …]`.
  - Readiness uses the first attempt: `by_pbq: {'PBQ-0002': 10.0}` against the first attempt's fraction of 10.0.
- **Mock (web and CLI):**
  - The native rows are written with `mode "mock_exam"`, attempt id `mock-<started>-<pbq>`, `shown_at` and `responses`.
  - `pbq_evidence` takes the first attempts from them: `first_seen_in_mock: 3`, `by_pbq` from the native fractions.
  - The mock-level comparison is wrong (MODES12-01).
- **Session PBQ** (Custom Quiz with PBQs): `ts.answer_pbq` writes the native row with responses (`test_sessions.py:1118-1121`).
  `p08` shows PBQ-0011 and PBQ-0072 with `status None`.
- **Display regrade:** `reveal_gate.mock_review` (`reveal_gate.py:198-213`) regrades the review display from the mock
  record's `pbq_inputs`, not from the native row. This affects display only, the two have equal content in production, and
  it is not counted as a finding.

## 4. Not checked or limits

- Browser (Playwright) tests were not run. The full core and web suites were not run (only `test_round13*`: 29 OK).
- The owner's real history was never read, so the effect of MODES12-03 on it is unmeasured.
- Coverage gaps in the T1/T2 and Q4 checks:
  - T1/T2 were not re-measured.
  - The Domain Test and Mixed Practice MODES11-02 timeline was not driven separately.
  - The Sequential Q4 timeline was exercised only for rejections (the forced timeline needs Sequential item control, which
    was not done).
- MODES8-01 was not re-run. MODES10-02/03 were only partly re-checked (see table).
- Mastery v2 (inactive) was not reviewed.
- The CLI flows used scripted `input` / `ask`. PBQ answers were partial and plausible, not expert.

## 5. Scripts

All scripts are in `scratchpad/m12review/`:
- `clock.py`, `h.py` and `run.sh`;
- `p00_units.py`, `p01_seed.py`, `p02_late_review.py` and `p03_immediate_sibling.py`;
- `p04_spaced_review.py`, `p05_superseded.py`, `p07_mock.py` and `p08_workflow.py`;
- `p09_bounds.py`, `p10_pbq_practice.py`, `p11_modes9.py`, `p12_modes10.py` and `p12b_bench.py`.

Outputs are in `scratchpad/m12review/out/`.

**Overall verdict: FAIL**
