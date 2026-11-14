# Study-mode audit MODES13 (round-14 re-review): independent Claude review

- **Reviewer:** a fresh, independent, adversarial, read-only Claude reviewer. It did not write this code. This is AI-agent
  review, not a Codex audit, and not SME or human verification.
- **Snapshot:** `snap-c14-20261111` (`scratchpad/snapshots/snap-c14-20261111`).
- **Manifest:** `docs/completion/codex/snap-c14-20261111.MANIFEST.sha256` inside the snapshot, 1,637 entries.
  - Check at start: `sha256sum -c --quiet` run from inside the snapshot printed nothing, exit status 0 (every entry OK).
    The file list equals the manifest list exactly, apart from the manifest file itself (no extra or missing files).
  - Check at end: `sha256sum -c --quiet` printed nothing, exit status 0. The file list again equals the manifest
    list plus the manifest itself (1,638 files).
    - Disclosure: one ad-hoc `python3 -c` import, run without `PYTHONDONTWRITEBYTECODE`, wrote
      `src/security_plus_engine/__pycache__/` (4 `.pyc` files, 17:10:50 local). It touched no manifest entry. This
      reviewer removed exactly those 4 files and the directory before the end check. No other snapshot or repository
      file was created or changed.
- **Method:**
  - All probes are under `scratchpad/m13review/` and run through `run.sh`. Each run gets:
    - a fresh `mktemp -d` cwd under `m13review/tmp/`, `SPE_DATA_DIR` inside it and `TMPDIR=m13review/tmp`;
    - `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<snapshot>/src`;
    - the interpreter `.venv-web/bin/python`.
  - Pages are driven with real Streamlit `AppTest` on the snapshot's `web_app.py`, including its dispatcher and sidebar.
    The harness (`h.py`, `clock.py`) was carried over from the MODES12 reviewer's scratch directory and re-read before
    use. `h2.py` (new) fills PBQ widgets with the PBQ's own solution, fully or partly. `clock.py` fixes the base time at
    2026-11-20 09:00 UTC, and each `now()` call adds 1 ms.
  - Forcing is limited to two mechanisms, as in MODES12:
    - the RNG seed of the page's own `build_session` call;
    - the Adaptive page's current, not-yet-displayed step.
    Everything else (writes, checks, reveals, results pages) is the pages' own code.
  - CLI writers were driven through `main.run_quiz`, `exam_cli.run_adaptive_session`, `run_pbq` and `run_mock`.
  - Old content versions came from two sources:
    - the frozen earlier snapshots;
    - the repository's last commit `e2a0ca0`, read with `git show` (read-only) into `m13review/gitold/`.
    Old-era records were written by the **m7-c8 snapshot's own writer code** (`p17a_write_old_pbq.py`, run with
    `PYTHONPATH=snap-m7-c8-20261109-1805/src`).
  - No git writes, network, installs or paid APIs were used. `data/user` was never read. No snapshot or repository file
    was modified.
- **Families used:** FAM-D14-0012, concept 1.2-C15: A=Q0082, B=Q4017. Sequential: A=Q0035 and its unit-mate B=Q3162,
  as served by the page.
- **Snapshot unit tests** (own run from a temp cwd, `discover -s <snap>/tests -t <snap> -p 'test_*round1[34]*.py'`,
  covering test_round13, test_round13_properties, test_round14 and test_web_round14): `Ran 71 tests in 415.228s` / `OK`.
  The full core, web and browser suites were not run.

## 1. Re-verification table

| Finding | Probe (own) | Decisive exact output | Verdict |
|---|---|---|---|
| MODES12-01 high: honest mocks with answered PBQs rejected for readiness | `p13_mock.py 90 full\|partial\|plausible\|blank`, `p13_mock.py 10 full\|partial` (real Mock Exam page); CLI mock in `p08_workflow.py` | full: `mock PBQ items: [('PBQ-0080', 3.0, 3, True), ('PBQ-0073', 3.0, 3, True), ('PBQ-0016', 3.0, 3, True)]` / `mock result: percent 100.0 \| rejected [] \| ineligible {} \| qualifying True`. partial: `[('PBQ-0080', 1.0713, 3, True), ('PBQ-0073', 1.5, 3, True), ('PBQ-0016', 0.8181, 3, True)]` / `percent 94.2 \| rejected [] \| ineligible {} \| qualifying True`. plausible wrong picks: `percent 91.4 \| rejected [] \| ineligible {} \| qualifying True`. blank: `percent 90.6 \| rejected [] \| ineligible {} \| qualifying True`. 10-item full and partial: `rejected ['short'] \| ineligible {}` (only the length reason). CLI mock: `mocks: [(10, ['short'], {})]` (MODES12 gave `['short', 'item_inconsistent_record']`). Every run: `ctx.mock_problems: {} \| rejected: []` | **VERIFIED-FIXED** (web page, full, partial, plausible and blank; CLI). The monotonicity property holds on these runs: answering the PBQs never turns a qualifying mock into a rejected one |
| MODES12-02 low: Spaced Review feedback treated as a results page | `p04_spaced_review.py review 8` and its control `adaptive 8` | review: `A ledger: [('adaptive_open', '11-20T09:00'), ('reveal_adaptive_session', '11-20T09:00'), ('reveal_spaced_review', '11-29T09:01')]`, then `sibling B 10 min after A's review answer: {'status': None, 'evidence': None, 'first_attempt': None}`, and `mastery 1.2-C15: {... 'understanding': 'emerging', ... 'retention': 'demonstrated', ... 'calibration': 'calibrated'}`. This equals the Adaptive control | **VERIFIED-FIXED**. The ledger census (below) shows every `reveal_spaced_review` row carries `reveal_kind: immediate` |
| MODES12-03 low: pre-revision answers classed `inconsistent_record` | `p05_superseded.py` (production writer `history.create_attempt_record`, version = the row's `previous_fingerprint`); `p15_oq1.py` (real pre-revision content of Q2073 from commit e2a0ca0, written by `web_service.record_attempt`) | `Q3283 current key 1 [(1, True, 'superseded_version'), (1, False, 'inconsistent_record'), (2, True, 'inconsistent_record'), (2, False, 'superseded_version'), …]`. Every pair a writer can produce (stored outcome = answer == the OLD key, recovered as `previous_key_index`) is `superseded_version`. Only the contradictory pairs are rejected. `Q3283 old-version answer=2 stored correct=False: status=superseded_version \| schedule entries=1 ['3.4-C27'] \| due=['Q3283']`. Own check of the recovered keys against the old content in commit e2a0ca0: 11 of 11 verifiable rows agree (`Q2073 old key 3 previous_key_index 3 True`, …, `out/p20_keyidx.txt`) | **VERIFIED-FIXED** (OQ-1 semantics; see §3) |
| MODES11-01 medium: reopened results renew the exemption | `p02_late_review.py immediate Q4017`, `end Q4017` | `A ledger rows: [('reveal_custom_quiz_immediate', '11-20T09:00', …), ('reveal_custom_quiz_immediate', '11-20T09:01', …), ('custom_quiz_review', '11-20T09:01', None, …), ('reveal_custom_quiz_review', '11-20T09:01', …), ('reveal_custom_quiz_review', '11-30T09:01', …)]`, then `Q4017 answered sure-correct 5 min after A's key was redisplayed: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}`. With `end` feedback the verdict is the same. `rejected: []` | **STILL FIXED** |
| MODES11-02 low: fixed-form immediate reveal unowned | `p03_immediate_sibling.py` (Custom Quiz, Objective Test); `p03b_dt_mp.py domain_test`, `mixed_practice` (new: not driven separately in MODES12); `p16_sequential.py` (new) | Custom Quiz: `sibling B (Adaptive, 13 min after A, A's session still open): {'status': None, 'evidence': None, 'first_attempt': None}`. Objective Test: same. Domain Test: `ledger A: reveal_domain_test_immediate \| reveal_kind: immediate \| attempt_id: 552c20da… \| sitting: 02256e3d…` and `sibling B …: {'status': None, 'evidence': None, 'first_attempt': None}`. Mixed Practice: same. Sequential (A=Q0035, B=Q3162): `B on Adaptive: {'status': None, 'evidence': None, 'first_attempt': None}` | **STILL FIXED**. All five fixed-form and Sequential paths were checked |
| MODES9-01/-02 | `p11_modes9.py` | `+13h`, `+72h`, `+192h`: `A verdict: {'evidence': None, 'first_attempt': None}`. `B 2 min after A (same Adaptive session): {'status': None, 'evidence': None, 'first_attempt': None}` | Still fixed |
| Q4 bound: 12 h | `p09_bounds.py ttl:11`, `ttl:13`; `p16_sequential.py late` | 11 h re-render, then B: `{'status': None, 'evidence': None, 'first_attempt': None}`. 13 h: `{'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}`. Sequential re-rendered after 13 h: `B on Adaptive: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}` | As specified |
| Q4 bound: before the sitting's next answer | `p09_bounds.py nextanswer` | `A ledger: [('reveal_custom_quiz_immediate', '11-20T09:00'), ('reveal_custom_quiz_immediate', '11-20T09:04')]` / `B: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}` | As specified |
| Q4: reopening never renews | `p02` (above) | the reopened day-10 results reveal blocks B | As specified |
| PBQ Practice with Try again | `p10_pbq_practice.py` | attempt 1 `verdicts: {'status': None, 'evidence': None, 'first_attempt': None} \| regrade problem: None`; attempt 2 `first_attempt: 'prior_exposure'`; `readiness pbq_evidence: {'attempts': 2, 'distinct_pbqs': 1, 'by_pbq': {'PBQ-0002': 0.0}, …}` against a first-attempt fraction of 0.0; `rejected: []` | Correct |
| Owner-pending T1/T2 under rule A | `evidence.py:1191` `EXEMPTION_RULE = "status_valid"`; `p04_spaced_review.py review 0` | A re-answered on Spaced Review at day 1 (`A repeat ( review ): {'status': None, 'evidence': 'revealed_repeat', …}`) still exempts sibling B: `sibling B 10 min after A's review answer: {'status': None, 'evidence': None, 'first_attempt': None}`. The Adaptive control gives the same | Matches the documented interim rule A. Not re-reported. See the observation in §4 |
| MODES8-01 legacy PBQ fingerprints | — | not re-run as such | Not checked (owner-pending). See MODES13-01, which is a different cause |

## 2. Findings

**MODES13-01 — medium — OPEN: content changes installed without revision rows (all 8 live PBQ replacements, among them the B-13 batch `pbq-improve-r1`) leave honest old-version records judged as the CURRENT version. An old PBQ-0058 attempt (different scenario and solutions) earns current-version readiness and PBQ-mastery credit, and honest PBQ-0004/0005/0006/0008 attempts are rejected as "contradicts itself"**

Evidence:
- `evidence.py:171-193` (`record_version`): a legacy record without a fingerprint "answered the version current at its time".
  With no later revision row for the item, `if not later: return None, None` (`:185-186`), so the record is treated as the
  current version. OQ-1's guarantees therefore depend entirely on the revision ledger being complete.
- `data/content_revisions.json` has 30 rows and **0 PBQ rows** (`grep -c PBQ` → 0).
- `docs/completion/installed-pbqs.json` `replaced` lists 8 live replacements: PBQ-0016, 0042, 0004, 0005, 0006, 0008, 0045
  and 0058. `tools/replace_pbq.py:46-80` updates that manifest and the PBQ file but never writes a content revision row.
  `docs/completion/resume-checkpoint.md:982` records the B-13 batch: "0004/0005 gain config + certificate exhibits; 0006 →
  2.3; 0008 → 5.3; 0045 prompt fixed; 0058 date arithmetic removed".
- The m7-c8 PBQ Practice writer recorded no `content_fingerprint`. `web_service.record_pbq_attempt` in
  snap-m7-c8-20261109-1805 has no such parameter, so every such record is "legacy" and falls to the time model above.
- `revision_integrity` cannot see these edits: the committed baseline postdates them (round 13).
- MCQs, same root cause, not measured downstream:
  - 637 assessment-item versions in commit e2a0ca0 (2026-11-07) are outside the c14 version graph, with no rows (`out/p14b.txt`);
  - their key index never moved, but 87 have different key text (`out/p14c.txt`);
  - legacy MCQ records written on those versions before CX-3 (2026-11-08) are graded as the current version.

Reproduction:
- `p14_old_versions.py` is the census. It finds 6 PBQ versions from snap-m7-c8 that are unknown to the graph.
- `p17a_write_old_pbq.py` is the **m7-c8 snapshot's own** `pbq.grade` and `web_service.record_pbq_attempt` code, run on the
  old PBQ with its own correct responses.
- `p17b_judge.py` judges that record under c13 and c14. `p17c_diff.py` gives the content diff.
- `p17d_credit.py` measures the downstream effect under c14 (real Readiness page).
- Output: `out/p17.txt`, `out/p17d.txt`.

```text
m7-c8 writer: PBQ-0058 score 10 / 10 | fp recorded: None
c14 PBQ-0058 {'status': None, 'evidence': None, 'first_attempt': None} | rejected: []
c13 PBQ-0058 {'status': None, 'evidence': None, 'first_attempt': None} | rejected: []
c14 PBQ-0004 {'status': 'inconsistent_record', 'evidence': 'inconsistent_record', 'first_attempt': 'inconsistent_record'} | rejected: ['inconsistent_record']
c14 PBQ-0005 ... 'inconsistent_record' | c14 PBQ-0006 ... 'inconsistent_record' | c14 PBQ-0008 ... 'inconsistent_record'
PBQ-0058 tasks 2 -> 2 | max 10 -> 10 | solutions same: False | prompts same: False | scenario same: False
PBQ-0004 tasks 3 -> 3 | max 8 -> 11 | solutions same: False | ...
readiness pbq: {'attempts': 2, 'distinct_pbqs': 2, 'by_pbq': {'PBQ-0045': 100.0, 'PBQ-0058': 100.0}, 'first_attempt_mean': 100.0}
mastery PBQ-0058 5.4-C01 demonstrated ... (15 concepts of PBQ-0058: PBQ dimension 'demonstrated')
Readiness page PBQ line: ['**PBQs:** 2 distinct attempted; first-attempt mean 100%. ...']
```

The records are stamped 2026-11-09T17:00Z, while the m7-c8 content was live (snapshot 18:05).

Expected (OQ-1):
- An answer on a superseded version shapes the schedule only. It never grants current-version credit and is never regraded
  against the current definition.
- An honest old record is never shown as a contradiction.
- Concretely:
  - every live content change, including `tools/replace_pbq.py` replacements and pre-baseline MCQ edits, writes a revision
    row (`previous_fingerprint` and `revised_at`, invalidating when the solutions change);
  - or, failing that, a legacy record dated before an item's known replacement time is classed `superseded_version`.

Not a round-14 regression: c13 judges these records the same way. It is reported because round 14 claims OQ-1 end to end,
and this path violates it.

Reachability: production (records written by the engine's own PBQ Practice page, and for MCQs its pre-CX-3 writers, before
the content changes were installed). Impact:
- unsupported current-version credit (readiness PBQ first attempt plus PBQ-dimension mastery for 15 concepts from one
  attempt);
- four honest records mislabelled as self-contradictory and rejected (conservative).

Only records from before the replacements are affected. The owner's real history was not censused.

Root-cause category: R3-7 (the revision model; the version graph is only as good as the ledger, and one writer path that
changes content, `replace_pbq`, records no transition) / RX-5 (a writer not migrated).

**MODES13-02 — low — OPEN: OQ-2's "rejected count shown separately" is not on the Progress Analytics page or the Dashboard, and the Tracker page counts rejected rows in "answers recorded"**

Evidence:
- `progress.py:80`, `:146`: `build_report` excludes rejected rows and returns `rejected_rows`. Only the CLI text
  `render_report` (`progress.py:187-189`) prints it.
- `web_app.py:480-535` (`page_analytics`) and `page_dashboard` never read `rejected_rows`. The string "rejected" does not
  occur in `web_app.py`.
- `readiness_tracker.py:283-284`: `unique = ctx.unique(clean_history(study))` and `"attempts": len(unique)` are taken over
  ALL rows, so rejected rows are included. `web_app.py:1271` renders this as "answers recorded". Rejected rows then appear
  only inside "excluded (no evidence)" by their code. `evidence_accounting.rejected` (`readiness_tracker.py:340-343`) is
  never rendered.
- `tests/round14_support.py:181-190` lists these tracker paths as DIAGNOSTIC_PATHS, so the neutrality test cannot see it.

Reproduction: `p15_oq1.py unverifiable Q2073` and `p15_oq1.py contradict Q2073` (`out/p15_unverifiable.txt`,
`out/p15_contradict.txt`):

```text
progress: total attempts 0 | rejected_rows 1 | objective 3.3 answers 0 due []
progress CLI text rejected line: ['Rejected records (not counted: malformed, contradictory or unidentified): 1.']
Progress Analytics page: exception False | row None | any 'reject' text: False
Dashboard page: exception False | 'reject' in text: False
Tracker page: ... accounting: [{'measure': 'answers recorded', 'count': 1}, ..., {'measure': 'excluded (no evidence)', 'count': 1}, ...]
Tracker excluded table: [{'excluded because': 'answered on a version that cannot be matched to the current item', 'code': 'unverified_version', 'answers': 1}] | 'reject' in page text: False
```

Expected (owner OQ-2): the web Progress page and the Tracker page show the rejected count apart from the practice figures,
and "answers recorded" excludes rejected rows (or is relabelled "rows recorded, including rejected").

Reachability: hand-edited or imported records, plus the production records of MODES13-01 (PBQ rows on the Tracker).
Impact: transparency only. A learner's answer silently disappears from Progress Analytics with no explanation. There is no
credit, schedule or crash effect (safe failure).

Root-cause category: R3-5 (the acceptance test checks the model output, not the page that the owner decision is about).

## 3. Task results

### Task 2: realistic workflows across every mode

- **Multi-mode learner** (`p08_workflow.py`, unforced, days 0, 1 and 9; output `out/p08.txt`). The modes were:
  - Adaptive Session (14 answers) and Adaptive Quiz (3);
  - Objective Test (immediate), Domain Test (end) and Mixed Practice (immediate);
  - Custom Quiz with PBQs, once with immediate and once with end feedback (20 answers, 2 PBQs);
  - Sequential (3), Spaced Review (25);
  - CLI quiz (3), CLI Adaptive (3), CLI PBQ (1) and CLI mock (10).

  Exact output:
  `[day9] study rows 78 pbq rows 4 mocks 1 ledger 239 | rejected [] | evidence blockers {None: 67, 'revealed_repeat': 11}`.
  Every read page ran without exception: Dashboard, Today, Objective Mastery, Readiness, Readiness Tracker, Study Planner
  and Progress Analytics. The PBQ Practice step fails in the harness (`KeyError 'pbq-again'`, a harness issue that MODES12
  also had). PBQ Practice was exercised separately in `p10`.
- **Regression diff of consumer outputs** (own, `p18_diff.py` + `p18_cmp.py`). The same day-9 history was run under snap-c13
  and snap-c14, comparing readiness, tracker, dashboard and concept mastery. `differences: 7`, all intended:
  - `rejected` loses `item_inconsistent_record` for the CLI mock (MODES12-01);
  - the new zero-valued `dashboard/rejected_rows` and `tracker/evidence_accounting/rejected` keys appear.

  No mastery, schedule, support or readiness figure changed for this honest learner.
- **What each mode writes: ledger census** across all 42 run directories (`reveal_kind` as written):

  | Kind declared | Contexts |
  |---|---|
  | `immediate` | `reveal_adaptive_quiz`, `reveal_adaptive_session`, `reveal_spaced_review`, `reveal_sequential`, `reveal_pbq_practice`, `reveal_{custom_quiz,objective_test,domain_test,mixed_practice}_immediate`, `reveal_cli_quiz`, `reveal_cli_adaptive_session`, `reveal_cli_pbq_practice` |
  | `results` | `reveal_{custom_quiz,objective_test,domain_test,mixed_practice}_review` |
  | `mock_review` | `reveal_mock_review` |
  | (none: plain showings) | `adaptive_open`, `adaptive_unanswered`, `*_review` end rows, `mock_exam` |

  - Every context written is in `evidence.LEDGER_CONTEXTS` (`evidence.py:1311-1323`).
  - Every declared kind equals the table's kind.
  - No production writer emits an unknown context. A grep of the writer code of every frozen snapshot from m7-c8 to c13
    finds no context name outside the table.
  - Contexts written before 2026-11-09 18:05 could not be checked: no snapshot exists, and commit e2a0ca0 has no ledger
    writer.
- **accept_rows layers against honest records.** No production-written record was rejected in any run (`rejected: []` in
  `p02`-`p05`, `p08` at each day, `p09`-`p13`, `p15` honest variants and `p16`). This covers the schema/type,
  time, identity-group and link-meta layers.
  - Code review of the layers found nothing a current writer can trip:
    - attempt ids are uuid4 or stable per step, and appends are idempotent on attempt id (`web_service.py:79-81`, `:335-337`);
    - `shown_at` is always written at or before `timestamp`;
    - field types match `RECORD_FIELD_TYPES` (`evidence.py:849-860`);
    - one `reveal_exposure` call stamps one time for distinct items, so no two meta fact sets share
      (item, time, tag).
  - The one class of honest records the layers reject is old-version records whose content change has no revision row
    (MODES13-01).
- **Reveals and unearned credit (beyond T1/T2).** None found. Covered: late re-renders (13 h), re-renders after the
  sitting's next answer, reopened results pages, the end-feedback results page and mock reviews are all non-exempt.
  Immediate same-sitting feedback is exempt in Adaptive, Spaced Review, Sequential and all four fixed forms.
- **Hand-edited records** (`p19_handedit.py`: 14 mutants of a production row, every page rendered): the mutants were `answer` as a string, a naive timestamp, `SURE`, `correct` as a string, an int `concept_id`,
  `shown_at` after the answer, `shown_at` in the future, `mastery_evidence` as a list, an int fingerprint, a list
  `question_id`, answer 99, answer inf, and an attempt id or instant shared with a different payload.
  - Every page rendered: `page problems []` for all 14.
  - Every mutant was rejected with its reason.
  - No mutant gained credit: mastery and due are identical to the honest-only history for every standalone mutant.
  - Where they differ, it is by the documented fail-closed rules only:
    - a mutant that shares the honest row's attempt id or instant rejects both (`dup_id_diff`, `same_instant_new_id`);
    - a mutant naming the item without a valid time taints it (`naive_ts`, `qid_list`: honest base
      `exposure_unknown_time`).
  - These are hand-edited only, safe, and LOW by the rubric. They are not reported as findings (`out/p19.txt`; the
    first run with shared ids is `out/p19_shared_id.txt`).

### Task 3: OQ-1 end to end (`p15_oq1.py`, real pre-revision content of Q2073 from commit e2a0ca0, written 3 h before the revision by the production writer)

| Variant | Verdict (status / evidence / first_attempt) | Rejected | Schedule / due / Spaced Review | Mastery 3.3-C07 | Progress page (objective 3.3) | Tracker |
|---|---|---|---|---|---|---|
| honest, old key, sure | `superseded_version` ×3 | `[]` | `stage 1`, `due_review_queue has item: True`, `Spaced Review queue: ['Q2073']` | `None` (no credit) | `Answers 1, Correct 1, … Due 1` | `excluded … 'superseded_version', 'answers': 1`; `Due now: 1` |
| honest miss | `superseded_version` ×3 | `[]` | `stage 0`, due, queued | `None` | Answers 1, Due 1 | same |
| legacy, no fingerprint (placed by time) | `superseded_version` ×3 | `[]` | `stage 1`, queued | `None` | Answers 1 | same |
| unverifiable (fingerprint outside the graph) | `unverified_version` ×3 | `[('mcq', 'Q2073', 'unverified_version')]` | `review_schedule: {}`, not due, `Spaced Review queue: None` | `None` | row absent (0 answers); CLI `render_report`: `Rejected records (not counted: …): 1.` | `answers recorded 1`, `excluded … 'unverified_version'`; `Due now: 0` |
| contradicting its own key (hand-edited) | `inconsistent_record` ×3 | `[('mcq', 'Q2073', 'inconsistent_record')]` | none | `None` | absent | `excluded … 'inconsistent_record'` |
| gradable, Q0014 (key-preserving row) | `None` ×3 | `[]` | due | `understanding: 'emerging'` (credit, as specified) | Answers 1 | positive evidence 1 |

The current key index of every revised item equals its old key index, so "never regraded against the current key" could
not be distinguished from "regraded" by outcome on this bank. It was checked in the code instead: `_row_mcq_outcome` and
`_row_mcq_derived` (`evidence.py:778-807`) use `version_key` when the version is superseded. The OQ-1 behaviour is correct
for every record that carries a fingerprint, and for legacy records **when the revision ledger is complete**. It is wrong
where the ledger is incomplete (MODES13-01).

### Task 4: OQ-2 on the Progress and Tracker pages

- Progress (model): `progress.build_report` excludes rejected rows (`total attempts 0 | rejected_rows 1`) and reports them
  apart (`progress.py:80`, `:146`). The CLI text shows them (`progress.py:187-189`).
- The Progress Analytics **page**, and the Dashboard, never show the rejected count (MODES13-02).
- Tracker: concepts, practice, schedule, support and readiness exclude rejected rows. The "Attempts vs valid evidence"
  table counts the rejected row in "answers recorded" and lists it under "excluded (no evidence)" by its reason code. The
  separate `evidence_accounting.rejected` is not rendered (MODES13-02).

### Task 5: regressions

- No page exception in any run.
- The c13 → c14 consumer diff on the multi-mode history changes only the intended fields (above).
- Partial PBQ answers, now driven for the first time, qualify.
- The ledger and writer census found no unknown contexts.

## 4. Owner-pending items: implementation and documentation check

- **T1/T2 (B-27/B-28) under rule A:** `EXEMPTION_RULE = "status_valid"` (`evidence.py:1191`), as documented. T1/T2 are still
  expectedFailure (engine-notes §26).
  - Observation (not a finding): the MODES12-02 fix makes Spaced Review feedback an exemptable immediate reveal. A
    within-gap Spaced Review repeat therefore now exempts its siblings like an Adaptive repeat (`p04 review 0`).
  - The rule-A surface the owner is deciding on now includes the Spaced Review page. The B-27 figures in engine-notes §26
    ("UNCHANGED from round 13", 48 Adaptive-page runs) do not measure Spaced Review chains. This is worth stating to the
    owner with the B-27 decision.
- **C9:** labels only. `EVIDENCE_KIND_TEXT` and `evidence_kind` do not change any outcome (`evidence.py:1931-1958`). No
  change was seen.
- **C2, Option B, MODES8-01:** not re-examined beyond the observations above.

## 5. Not checked, or limits

- The full core, web and browser suites were not run. Only the 71 round-13/14 tests were run (OK).
- The owner's real history (`data/user`) was never read. Whether it contains the old-version records of MODES13-01 is
  unmeasured.
- Ledger context names written before 2026-11-09 18:05 are unknown (no snapshot), so legacy-table completeness is
  checked only from m7-c8 onwards.
- The MCQ part of MODES13-01 was not measured downstream: 637 MCQ versions in commit e2a0ca0 are not in the c14 version
  graph. Whether those edits are material is not judged. It was only measured that the key index never moved.
- The rule-A Spaced Review chains were not measured quantitatively.

**Overall verdict: FAIL**
