# Mastery-evidence subsystem: root-cause investigation #3 (2026-11-11)

Author: a fresh, independent Claude investigator (AI agent; not SME or human verification). It had not worked on this
code or on investigations #1/#2 before. Read-only investigation:
- this file is the only repository file written; no source, test, tool or data file was changed;
- `data/user/` was not read; no credentials, git writes, installs, network or paid APIs;
- every probe ran from a fresh `mktemp -d` cwd under `scratchpad/inv3/tmp/` with its own `SPE_DATA_DIR`,
  `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<repo>/src` (`scratchpad/inv3/run.sh`). Probe scripts are in
  `scratchpad/inv3/probes/`, outputs in `scratchpad/inv3/out/` (not committed).

Tree identity (CONFIRMED): `diff -rq` of `src/`, `tests/`, `tools/` against `scratchpad/snapshots/snap-c13-20261111`
reports only `tests/test_audit_loop.py` and `tools/audit_loop.py`, as stated in the brief.

Labels: **CONFIRMED** = probe output or file:line evidence in this document; **HYPOTHESIS** = unproven, with how to
confirm it. All repository text (spec, engine notes, traceability, audit reports, investigations #1/#2) was treated as
claims to check.

---

## 1. Summary

**All eight findings reproduce on the current tree** (§2). None is a measurement artefact. One sub-claim is partly an
artefact: CYC13-01's list-valued PBQ `mode` crash occurs only when `readiness.pbq_evidence` is called directly; through
the public `readiness.readiness` entry point `clean_history` blanks the list first, and the crash disappears. The
`shown_at` crash and the MCQ `session_id` crash do reproduce through every public entry point, including
`web_service.dashboard` and `web_service.tracker_report`.

| Finding | Auditor severity | My verdict | Reachability |
|---|---|---|---|
| CYC13-01 rejected rows crash consumers | medium | **medium (agree)** | hand-edited/imported; crash → never dismissible (Q8) |
| CYC13-02 rejected rows still schedule reviews | medium | **medium (agree)** | hand-edited/imported; direct Q2 violation |
| CYC13-03 same item+time, different IDs, order-dependent support | medium | **medium (agree)** | hand-edited/imported; order dependence + support from a record the spec rejects |
| CYC13-04 conflicting reveal metadata, first row wins | medium | **medium (agree, with a nuance)** | hand-edited/imported; not rejected at all, order-dependent |
| CYC13-05 old revision row waives later unrecorded edits | medium | **medium (agree)** | production (content maintenance); affects all 30 items that have a revision row |
| MODES12-01 honest mocks with answered PBQs rejected | high | **high (agree)** | production (Mock Exam page and `--mock`), every honest mock that answers a PBQ |
| MODES12-02 Spaced Review feedback classified as a results page | low | **low (agree)** | production (Spaced Review page) |
| MODES12-03 pre-revision answers rejected as `inconsistent_record` | low | **low impact, but a production misjudgment (must be fixed; cannot be waived as "hand-edited")** | production (any history predating a key-changing revision) |

This investigation also found **three new variants of the same categories and a second crash field** (§3, §4). An
auditor would find them next:
- N1: the progress report and the tracker's practice statistics count rejected records, including a rejected row's
  stored `correct`, in attempts, accuracy, calibration and weak concepts;
- N2: a rejected answer row in a sitting ends another honest answer's own-reveal exemption, through
  `_sitting_answers`;
- N3: a rejected PBQ row at the same instant takes the PBQ's first-attempt slot from the honest native row. With some
  payloads the result depends on file order;
- a totality fuzz over every field of three record types (2,000 calls) found 13 unhandled `TypeError`s at exactly
  two sites: `evidence.py:1010` (`attempt_id` or `session_id` dict/list) and `readiness.py:343` (non-string `shown_at`).

**Why the categories recur (§3–§4).** Investigation #2's RX-1..RX-7 remain valid. Investigation #2's convergence plan
was then implemented *nominally*: the names K2, K3, K4, P1 and P4 exist, but the properties they named do not hold.
- **K3 was never built.** The exposure normaliser cannot quarantine anything, because it is bank-agnostic.
  `collect_exposures` takes no bank, revisions or compatibility rules, and `consumer_context` accepts `questions=()`
  and `now=None`. So "quarantine" was moved to verdict time (`EvidenceContext.rejected` is a lazily computed property),
  and consumers kept receiving raw dicts.
- **`conforming()` is one layer of a five-layer validity**, not a total predicate. The other four layers are:
  - time checks in `attempt_verdict`;
  - attempt-key identity in `Exposures.add_record`;
  - link checks in `owner_of`;
  - mock-level checks in `readiness`.

  Each consumer chooses which layers to apply.
- **The tests were derived from the implementation, not from the contract.** P1's mutation grammar is the schema table
  itself. P1 checks 3 consumers. P4 covers 2 writers. No rejection rule has an "honest production record is accepted"
  counterpart. The verdict-diff corpus contained no mock, no revision and no Spaced Review.

**A smaller design does not give certainty; nothing does under an open-ended auditor.** What a smaller design can do is
reduce the rubric-relevant attack surface to things that can be checked mechanically (§7):
- one eager ingest step that builds the bank-aware event log with all cross-record rules, group-wise and
  order-independent;
- consumers that can only read accepted events;
- a field-coverage test;
- a type-space fuzz over all consumers;
- mandatory honest-acceptance tests.

**Round-14 plan (§9).** Do Stage A first: four production fixes, which are policy-free and small. Then do Stage B:
eager quarantine plus a consumer migration, with mechanical guards. The owner questions are in §10; none touches
B-27/B-28, C2, C9 or Option B.

---

## 2. Reproduction table

All runs are on the current tree via `scratchpad/inv3/run.sh`. The exact outputs are in the appendix.

| ID | Probe | Decisive output (current tree) | Reproduced | Severity / reachability under Q1/Q8 |
|---|---|---|---|---|
| CYC13-01 | `c13_01.py` (Codex's block, plus a file round-trip through `history.load_history`), `c13_01b.py` (public entry points), `fuzz_total.py`, `crash_attempt_id.py` | `context TypeError unhashable type: 'list'`; `load_history accepted rows 3 session_id of bad row ['invalid']`; `web_service.dashboard TypeError unhashable type: 'list'`; `readiness pbq shown_at='bad' TypeError '<' not supported ...`; `readiness pbq mode=['x'] OK {}` | **Yes**, except the PBQ `mode` crash, which needs a direct `pbq_evidence` call | Medium. A hand-edited file passes `load_history` and then crashes the dashboard and tracker with an unhandled `TypeError`. `web_app.py:1954` catches only `HistoryFormatError`, so the page fails. Q8 forbids dismissing a crash. No credit and no corruption, so medium, not high. |
| CYC13-02 | `c13_02.py` | `duplicate blockers ['inconsistent_record', 'inconsistent_record'] ... scheduled True due ['Q6502']`; `invalid_shown ... scheduled True ... due_at_+2d ['Q6502']`; `learning_state(context) duplicate: {}` | **Yes**. The neutrality probe shows the effect also reaches tracker `due_now` / `reviews` and the study plan's review part | Medium. A direct Q2 violation; schedule change is listed in the rubric as not "safe" |
| CYC13-03 | `c13_03.py`, `neutrality.py` (`same_time_diff_ids`) | `good_bad ... support learning distinct 1`, `bad_good ... support supported distinct 2`; `concepts_supported 0` vs `1`; `same_time_diff_ids \| rejected: []`, with 9 consumers differing from the bare counterfactual | **Yes** | Medium. Not rejected, so it cannot be low. In one order a record the spec (§2.0) says must be rejected supplies support. |
| CYC13-04 | `c13_04.py` | `good_only ... demonstrated`, `good_first ... demonstrated`, `bad_first ... emerging`, `rejected 0`; `merge good<-bad meta fp kept: ['sha256:c8b8…']` vs `merge bad<-good ... ['sha256:bad']` | **Yes**, in both the normaliser (`evidence.py:1765`) and `merged` (`:1626`) | Medium. Nuance: in `good_first` the credit equals what the honest row alone earns, so it is "unsupported" only against the spec's fail-closed rule for detectable contradictions (§7.4), not credit created from nothing. But the contradiction is neither rejected nor recorded, and the outcome depends on file order (P2), so it cannot be rated low. |
| CYC13-05 | `c13_05.py` | `graded fp_changed True integrity_problems [] old_answer_blocker None advanced demonstrated`; `display ... integrity_problems []`; `key_change ... old_answer_blocker inconsistent_record`; control Q6502 detected; `items whose baseline graded fp is already named by a row (edit waiver open): 30` of 30 | **Yes** | Medium, production via content maintenance. The Q9 guard is blind for every item that already has a revision row (30/30), which are exactly the items most likely to be edited again. A graded edit carries old credit across; a key-changing edit misjudges old answers (the MODES12-03 mechanism). |
| MODES12-01 | `m12_01.py` (production writer functions: `assemble_form`, `MockExamSession`, `score_session`, `mock_record`, `web_service.record_pbq_attempt`) | `full ... native (PBQ-0009, 14, 14, 1.0) ... mock (PBQ-0009, 3.0, 3) ... qualifying False rejected ['item_inconsistent_record']`; `partial ... qualifying False`; `blank ... qualifying True` | **Yes**. MODES12's AppTest page reproduction was not rerun (a 90-item AppTest sitting); this probe uses the same writer functions the page calls (`web_app.py:993-1006`) | High. Production; every honest mock that answers any PBQ is rejected for the whole readiness mock gate; perverse incentive to leave PBQs blank. No false credit. |
| MODES12-02 | MODES12 `p04_spaced_review.py review 8` / `adaptive 8` rerun on the live tree (real Streamlit AppTest) | review: `sibling B ... {'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}`; control: `{'evidence': None, 'first_attempt': None}` | **Yes** | Low. Production; conservative (honest sibling credit delayed up to 7 days); no false credit |
| MODES12-03 | MODES12 `p05_superseded.py` rerun on the live tree | `Q3283 old-version answer=2 stored correct=True: status=inconsistent_record \| schedule entries=0`; every (answer, stored) pair on 4 revised items is either `superseded_version` or `inconsistent_record`, decided by whether the stored flag happens to match the CURRENT key | **Yes** | Low impact (no credit either way). But this is a production record judged wrongly: Q1's first clause, and Q2's schedule role is lost. It must be fixed and is not covered by the "hand-edited may be low" allowance. |

**Auditor misreadings.** None found on substance. Two scope notes:
- In CYC13-01, the PBQ `mode` crash is a direct-call artefact (see above). The `shown_at` crash is real through the
  public entry points.
- CYC13-04's "unsupported mastery" wording overstates the `good_first` case (see the table). The order dependence and
  the lost contradiction are real.

---

## 3. Root causes

### 3.1 Still valid from investigation #2

RX-1 (no closed validity predicate), RX-2 (shared functions, not shared normalised objects), RX-3 (redundant facts
without a canonical rule), RX-5 (writer and consumer migration not enumerated) and RX-6 (unbounded audit standard,
partly fixed by Q1/Q8) all still hold, with new evidence below. RX-4 (contradictory requirements) was largely resolved
by Q2/Q3/Q5. RX-7 (exemption policy) is unchanged and pending (B-27/B-28).

### 3.2 New or sharpened root causes

**R3-1 CONFIRMED. Validity is split across five layers; `conforming()` implements only the first, and each consumer
chooses which layers it applies.**

| Layer | Where | Applied by |
|---|---|---|
| L1 per-row schema | `evidence.conforming` (`evidence.py:551-563`; its docstring: "Time checks ... are in attempt_verdict") | every verdict; also `learning.conforming_rows` (`learning.py:73-89`) **alone** |
| L2 time checks (`no_timestamp`, `future`, `invalid_shown_time`) | `attempt_verdict` (`evidence.py:741-755`) | verdict callers only, not `conforming_rows` → CYC13-02 (`invalid_shown`) |
| L3 attempt identity | `Exposures.add_record` (`evidence.py:1586-1594`), keyed by `row_key` = attempt_id, **else** item+time (`:603-613`) | only callers that pass `exposures` (`evidence.py:769`); not `study_plan.py:45`, `:59`, `adaptive_session.py:376`, `readiness.py:481`, `:503`, `learning.conforming_rows` → CYC13-02 (`duplicate`) |
| L4 link/metadata | `owner_of` (`:854-874`) reading `Exposures.meta`, which keeps the first value (`:1765`, `:1626`) | exemption paths → CYC13-04 |
| L5 mock/native | `readiness._mock_pbq_problem` (`readiness.py:492-509`) | mock gate only → MODES12-01 |

The spec (§2.0) promises "ONE predicate" covering the cross-record rules too. The code has one function per layer.

**R3-2 CONFIRMED. The normaliser cannot quarantine, because exposure building is bank-agnostic. This is why K3 became
lazy.**
- `collect_exposures(study, pbq, mock, ledger, sessions, now)` (`evidence.py:1688`) takes no bank, revisions or
  compatibility rules. Judging conformance needs all three: the key for the outcome row, the revisions for the version
  row, the compatibility rules for the concept row.
- `consumer_context` (`:1437-1476`) is documented as accepting `questions=()` and `now=None`, so even the context
  constructor may have no bank.
- So every row, conforming or not, enters `Exposures.records` and `Exposures.answers` (`:1724-1728`). The context's
  `rejected` is a property recomputed on access (`:1401-1412`).
- Rejected rows therefore still feed:
  - `_sitting_answers` (`:1004-1018`): the crash in CYC13-01, and N2;
  - the PBQ first-attempt sort (`readiness.py:343-349`): the crash in CYC13-01, and N3;
  - schedule replay (`learning.py:91-102`): CYC13-02;
  - practice statistics (`progress.py:33-57`): N1.
- The implementer's own account (engine-notes §25, "K3 / Q2") redefines K3 as "`learning._learning_state` skips
  non-conforming rows; `learning.conforming_rows` filters the review schedule". That is a consumer-side filter in two
  places, not quarantine at normalisation.

**R3-3 CONFIRMED. Normalisation maps silently keep the first value. Each is an order-dependence generator.**
- `Exposures.meta.setdefault(...)` (`evidence.py:1765`), and again in `merged` (`:1626`): CYC13-04;
- `add_record` keeps the first record under a key (`:1594`);
- the PBQ first-attempt slot is taken by the first sorted row, with ties left in input order (`readiness.py:343-349`):
  N3;
- learning replay sorts ties by input index (`learning.py:136`): CYC13-03's support flip.

A contradiction is collapsed instead of being recorded as one.

**R3-4 CONFIRMED. Repairs are instance-shaped. The spec states the general rule; the code and tests implement the
auditor's instance.**
- Cycle 12's CYC12-03 reproduction used one attempt ID (`cycle12-result.md:251-266`).
- Round 13 wrote the general rule into the spec (§2.0: "any other row sharing the id, **or the same item and time**").
- It also declared a data structure for it: `self.instants` in `Exposures.__init__` (`evidence.py:1584`, comment
  "payloads per (kind, item, time, mode) for the order-independent identity rule"). `grep -rn instants src tests`
  finds no other use: it is never populated or read.
- The engine-notes paraphrase records the reinterpretation: "One identity per record (attempt id, **else** item +
  time)".
- The traceability row reproduces the auditor's instance and marks it FIXED-LOCALLY.

**R3-5 CONFIRMED. The acceptance tests were derived from the implementation, not from the contract.**
- **P1 mutation grammar.** `MUTATIONS` (`tests/test_round13_properties.py:96-110`) maps each operator to "the
  MCQ_SCHEMA row that must reject it". So the grammar is generated from the schema, and the sensitivity check P1s
  shows only that each schema row has its own operator. It can never detect a rule missing from the schema:
  - same-time IDs;
  - showing time;
  - non-scalar `session_id` or `attempt_id`;
  - metadata conflicts;
  - every PBQ row (Codex: removing `PBQ_SCHEMA` entirely still passes P1s).
- **P1 outputs.** `outputs()` (`:126-136`) checks mastery levels, `learning_state` support and `mcq_evidence`. It does
  not check:
  - `review_schedule` or the due queues;
  - progress;
  - the tracker;
  - the study plan;
  - `pbq_evidence` or `mock_evidence`.

  These are where CYC13-02 and N1–N3 live.
- **P4 writer closure.** `base_history` (`:80-93`) drives the quiz and Adaptive writers only, and asserts that the
  rows *conform*. It never asserts that a production artefact is *accepted downstream* (MODES12-01).
- **P5 oracle.** It uses the production `owner_of` and `own_answer_exempt` (Codex: `:276-280`).

**R3-6 CONFIRMED. One fact, two scales, and no shared derivation function.**
- Mock PBQ points are `round(weight * fraction, 4)` with `max = weight` (`mock_exam.py:194-210`; weight 3).
- The native row stores the raw `score` and `max` (`pbq.py:757`; bank maxima 7–15).
- `_mock_pbq_problem` compares points with the native `score` (`readiness.py:505-507`).

The writer's derivation and the validator's derivation were written separately. This is RX-3 again; the fix pattern is
one `derive(native) -> mock points` function used by both.

**R3-7 CONFIRMED. The revision model conflates three questions: "is this fingerprint named?", "is this transition
documented?" and "can this version be graded with the current key?"** See §6.

**R3-8 CONFIRMED. Semantics still dispatch on free-text context strings (RC-6 / MODES12-02).** See §7.

### 3.3 New variants found here (same categories)

| ID | Probe | Exact output | Category | Reachability / impact |
|---|---|---|---|---|
| N1 | `neutrality.py` | `stored_true_wrong_answer \| rejected: ['inconsistent_record']` then `progress.attempts 3 vs bare 2 \| calibration {... 'sure': [3, 3] ...} vs {... 'sure': [2, 2] ...}`. Every one of the 12 non-conforming variants changes `progress` (attempts, accuracy, calibration, `sure_wrong`, `weak_concepts`, objective status) and the tracker `practice_*` fields | RX-1 / R3-2. `progress._concept_stats` reads raw `correct` / `confidence` (`progress.py:33-57`) | Hand-edited. Display statistics, not mastery credit; but a rejected record's stored claim is silently trusted (Q1). Low–medium. |
| N2 | `sitting_neutral.py` | `control ... sibling B: None None`; `with_rejected_row_in_sitting rejected ['inconsistent_record'] \| sibling B: revealed_repeat prior_exposure`; `bare_exposure_instead ... None None` | R3-2. `_sitting_answers` counts rejected records as the sitting's "next answer" (`evidence.py:1004-1018`, `:997-999`) | Hand-edited. Conservative (lost honest credit), and a rejected row changes another record's verdict (P1). Low–medium. |
| N3 | `pbq_first_slot.py` | `bad_score honest_first by_pbq {'PBQ-0002': 100.0}`, `bad_score bad_first by_pbq {}`; `mode_list honest_first by_pbq {}` | R3-3. The PBQ first-attempt slot (`readiness.py:343-349`) | Hand-edited. Order-dependent (P2) and conservative. Medium under Q8: not safely rejected, because it is order-dependent. |
| Fuzz | `fuzz_total.py` (400 random single-field mutations × 5 entry points) | `calls 2000 unhandled 13`, all `TypeError`, at only two sites: `_sitting_answers` (`evidence.py:1010`, `attempt_id`/`session_id` dict or list; `crash_attempt_id.py`) and the PBQ sort (`readiness.py:343`, non-string `shown_at`) | CYC13-01 | Same two sites as CYC13-01. Fixing those two read sites, or quarantining before them, closes every crash the fuzz found. |

---

## 4. Why convergence failed

### 4.1 K1–K7 as planned vs as built

| K | Planned property (investigation #2 §6) | Built | Holds? | Evidence |
|---|---|---|---|---|
| K1 | Trust boundary ratified | Q1/Q8; spec §7.4 | Yes | resume-checkpoint "OWNER DECISIONS"; spec §7.4 |
| K2 | One closed predicate; the cross-record rules are rows of the table | Per-row table only; cross-record rules left in four other layers | **No** | R3-1. The spec's same-item/time rule is unimplemented (R3-4) |
| K3 | Quarantine at normalisation: "consumers never receive raw rows" | A lazy `rejected` property; two consumer-side filters in `learning.py` | **No** | R3-2; CYC13-01/02, N1–N3 |
| K4 | One context everywhere, AST-enforced | AST bans the builder calls only. 23 direct `attempt_verdict` calls remain outside `evidence.py` (`grep -n 'attempt_verdict(' *.py`), some without `exposures` or `now`; raw-field reads are not checked | Partly | `study_plan.py:45`, `:59`; `adaptive_session.py:376`; `readiness.py:481`, `:503`; `progress.py:39`; `mastery_v2.py:75`, `:121` |
| K5 | Writer closure across seven modes, every row conforming | P4 covers 2 writers; conformity only, not downstream acceptance | Partly | MODES12-01 (a writer artefact rejected downstream) |
| K6 | Exemption scope as one function | `own_answer_exempt` exists; its "immediate" classification is a string heuristic | Partly | MODES12-02 |
| K7 | Support from accepted evidence only | Done in `learning_state`; the schedule path (`review_schedule`) is a separate replay with weaker filtering | Yes (support) / No (schedule) | `test_round13.SupportFromAcceptedEvidenceTests`; CYC13-02 |

### 4.2 Why K3 was implemented lazily

CONFIRMED from code; the motive is a HYPOTHESIS.
- **Structural reason (CONFIRMED, R3-2).** Exposure collection, and the `Exposures` object every consumer receives,
  is built without the bank. Making the normaliser judge conformance would mean changing the signatures of
  `collect_exposures`, `consumer_context` and `Exposures.merged`, plus every caller passing a bank. The AST allowlist
  test (round 12a) had just frozen these call shapes.
- **Test reason (CONFIRMED, R3-5).** P1's oracle checks only consumers that go through the verdict. A lazy verdict-time
  filter therefore passes P1, so the cheaper implementation looked complete.
- **HYPOTHESIS: scope pressure.** The round also had to deliver Q3–Q9, C9 labels and three documents. To confirm: the
  implementer's engine-notes have no design note weighing eager against lazy quarantine (`grep -n -i quarantin
  engine-notes.md` finds only the §25 relabelling).

### 4.3 Rules that live outside `conforming()`

Each item below gives the rule, where it lives, and the finding it caused.
- Showing time and timestamp checks: `attempt_verdict` (`evidence.py:741-755`). Caused CYC13-02 `invalid_shown`.
- Attempt-ID identity: `Exposures.add_record` (`:1586-1594`), honoured only when `exposures` is passed (`:769`).
  Caused CYC13-02 `duplicate`.
- Same item and time with different IDs: specified (§2.0) but **unimplemented** (`instants` is dead). Caused CYC13-03.
- Link and ownership metadata conflicts: `owner_of` reading first-wins `meta` (`:866-874`, `:1765`, `:1626`). Caused
  CYC13-04.
- Own-answer exemption bounds:
  - the sitting, the TTL and "before next answer" (`own_answer_exempt`, `:967-1001`), which reads rejected rows
    (N2);
  - the context class (`_immediate_reveal`, `:961-964`), which caused MODES12-02.
- Mock and native PBQ agreement: `readiness._mock_pbq_problem` (`readiness.py:492-509`). Caused MODES12-01.
- PBQ duplicates at one instant: none; the first-attempt sort decides. Caused N3.
- Content version graph: `known_version`, `superseded` and `revision_integrity` (`evidence.py:83-117`, `164-180`,
  `639-647`). Caused CYC13-05 and MODES12-03.

### 4.4 Consumers that still read raw records (file:line)

| Consumer | Raw read | Effect |
|---|---|---|
| `evidence._sitting_answers` | `r.get("session_id")`, `r.get("attempt_id")` of every record, rejected included (`evidence.py:1009-1012`) | CYC13-01 crash; N2 |
| `readiness.pbq_evidence` | sort on raw `shown_at`, `mode` (`readiness.py:343`), before the verdict | CYC13-01 crash; N3 |
| `learning.conforming_rows` / `_learning_state` (schedule path) | L1 only; then raw `correct` / `confidence` drive stage and interval (`learning.py:73-89`, `141-158`) | CYC13-02 |
| `learning.due_question_ids`, `due_review_queue`, `next_review_time`, `order_for_review` | via `review_schedule` (`learning.py:225-280`) | CYC13-02 |
| `study_plan.build_plan` | raw `shown` to `due_review_queue` (`study_plan.py:48`); status verdict without exposures (`:45`, `:59`) | CYC13-02 (review part); no identity rule |
| `adaptive_session` | status verdict without exposures (`adaptive_session.py:376`); raw `correct` for selection (`:162`, `:233`, `:378`, `:416`); `review_schedule` (`:388`) | selection-only reads (spec §6) are allowed; the schedule read inherits CYC13-02 |
| `progress._concept_stats` | raw `correct`, `confidence` (`progress.py:39-40`) | N1 |
| `readiness_tracker` practice fields | via progress-style stats (`practice_attempts`, `practice_accuracy`, neutrality probe) | N1 |
| `main.py` CLI performance | raw `correct` (`main.py:106`, `:162`) | display (HYPOTHESIS: same as N1; not probed) |
| `mastery.spacing_holds` | raw `correct`/`confidence` pre-filter, then the verdict (`mastery.py:1061-1063`) | conservative; no defect found |
| `readiness.mock_evidence.item_blockers` | builds pseudo-records from raw mock items; status verdict without exposures (`readiness.py:458-487`) | by design; L5 is separate (MODES12-01) |
| `mastery_v2` (inactive) | its own first-exposure map; raw `correct` (`mastery_v2.py:103-125`) | inactive; out of scope until activated |

### 4.5 Why each audit finds new variants (beyond RX-1..RX-7)

1. **The contract is stated over all consumers, but checked over a hand-picked few** (R3-5). Each consumer outside
   P1's three is an unaudited surface: schedule, progress, tracker, plan and PBQ/mock evidence. Auditors probe them.
2. **First-wins maps turn every redundant fact into a latent order dependence** (R3-3). Round 11 added redundant
   provenance (RX-3). Every new field read from a keyed map creates a new P2 variant.
3. **Rejection rules are added without acceptance counterparts** (§5). Each new rejection rule can wrongly reject a
   production artefact that no test drives. MODES12-01 is the first HIGH this produced. MODES12-03 is the same shape.
4. **Generality lives in the spec, not in the code or tests** (R3-4). The spec text is ahead of the code. An auditor
   reads the spec and finds the gap.

---

## 5. Test-design gap

### 5.1 Why 1,506 green tests and "0 readiness changes" missed MODES12-01

Each reason below is CONFIRMED.
- The only round-13 mock test (`tests/test_round13.py:197-207`) asserts that a **forged** mock is rejected. Its honest
  sitting is used only for `pbq_evidence`, never for `mock_evidence`.
- Every test asserting that a mock *qualifies* uses MCQ-only fixture mocks without native PBQ rows:
  - `test_final_audit_fixes.py:226`, through `test_b3_readiness.control`;
  - `test_cyc8_evidence.py:217`, `:221`;
  - `test_cyc7_evidence.py:65`;
  - `test_round10_repairs.py:73`.

  `grep 'mock_evidence(.*pbq_history'` finds only the forged-mock test. All six modules pass on the current tree,
  while the honest case fails (`m12_01.py`).
- `round13-verdict-diff.md` §1 says the 48 histories contain "no mock". §2 compares *row verdicts* of study and PBQ
  rows. Mock qualification is not a row verdict, so the diff tool cannot see it. Codex also notes that the diff hooks
  `build_context` only (`tools/round11_verdict_diff.py:104-129`), and `mock_evidence` builds through
  `consumer_context`.

**The missing test class.** A test of the form "an honest production workflow is accepted end to end": every writer ×
every downstream gate, asserting acceptance (eligible, qualifying, scheduled, owned). Also a **monotonicity** test:
doing more honest work (answering a PBQ) never turns a gate from pass to fail.

### 5.2 Round-13 rejection and blocker rules: honest-acceptance inventory

"Honest-acceptance test" means a repository test that drives the production writer(s) able to produce the field the
rule inspects, and asserts that the rule does not fire and the downstream consumer accepts. The basis is grep plus
reading the round-13 tests; "none found" is CONFIRMED by grep for the named pattern only.

| # | Rule (location) | Rejection test | Honest-acceptance test | Gap → finding |
|---|---|---|---|---|
| 1 | `_row_cleaned` malformed_field (`evidence.py:534`) | `test_malformed_fields_are_rejected...`, P1 | P4: 2 writers (quiz, Adaptive) | other writers not in repo tests (MODES12 p08 covered them, out of repo) |
| 2 | `_row_confidence` | P1 | P4 (2 writers) | same |
| 3 | `_row_attempt_id` | P1 | P4 (2 writers) | same |
| 4 | `_row_fingerprint_type` | P1 | P4 (2 writers) | same |
| 5 | `_row_mcq_version` unverified_version | P1 | no test of production records on a revised item | MODES12-03 neighbourhood |
| 6 | `_row_mcq_concept` | P1 | compatibility-folding tests (pre-existing) | — |
| 7 | `_row_mcq_answer` | `test_unusable_answer_misses...` | P4 (2 writers) | — |
| 8 | `_row_mcq_outcome` (either direction) | `test_stored_incorrect...` | **none for records on superseded versions** | **MODES12-03** |
| 9 | `_row_mcq_derived` | P1 | P4 (2 writers) | same as #8 for superseded versions |
| 10 | `PBQ_SCHEMA` version/scores/regrade | P1s does not cover PBQ (Codex) | honest native row → `pbq_evidence` (`test_round13.py:197-203`) | no PBQ property test |
| 11 | `invalid_shown_time` made non-conforming (schedule removal) | `ImportedMalformedFileTests` | none found for session/mock rows with an honest `shown_at` reaching the schedule | — |
| 12 | identity (`add_record`) | `DuplicateIdentityOrderTests` | `test_exact_duplicates_still_collapse` | the same item+time rule is unimplemented (CYC13-03) |
| 13 | `owner_of` fingerprint/session link checks | `LinkContradictionTests` | `OwnAnswerExemptionScopeTests.test_own_showing_and_immediate_reveal...` | — |
| 14 | `_immediate_reveal` context class | `test_results_page_reopened_later...` | `where=` values exercised in tests: adaptive_quiz, adaptive_session, knowledge_check, pbq_practice, sequential, study, x; **never `spaced_review`** | **MODES12-02** |
| 15 | sitting "before next answer" bound | `ReopenedResultsPageWorkflowTests` | partly (P5) | N2 (rejected rows count as answers) |
| 16 | Q6 legacy exact reference | `test_legacy_reveal_is_owned_only...` | `round13-compatibility.md` measurement | — |
| 17 | `_mock_pbq_problem` points/max equality | `test_mock_points_never_outrank...` (forged) | **none** | **MODES12-01** |
| 18 | `_mock_pbq_problem` unverifiable | `test_a_mock_pbq_without...` | **none** (an honest answered PBQ with its native row) | MODES12-01 |
| 19 | `_mock_pbq_problem` `len(native) > 1` | none | none | untested both ways |
| 20 | `conforming_rows` schedule filter (Q2) | `StoredOutcomeRejectionTests` (`due`) | none for status-blocked production records (superseded) keeping their schedule | MODES12-03 (schedule lost) |
| 21 | `revision_integrity` (Q9) | `test_an_unrecorded_content_change...` (Q6502, empty revision ledger) | `test_the_committed_baseline_matches...` | the rejection side misses items with revision rows (CYC13-05) |

Every gap marked in bold is a reported finding. This supports reading the test design (rejection-only, plus a
mockless and revisionless diff corpus) as the cause, not chance.

---

## 6. Revision model

### 6.1 What the code currently does (CONFIRMED)

- **Content version:** `content_fingerprint` over prompt, options and key (`evidence.py:41-51`). The display
  fingerprint also covers the explanations (`:59-65`).
- **Revision row:** `{question_id, revised_at, invalidates_prior_evidence, previous_fingerprint, fingerprint_after,
  invalidated_fingerprints, reason, ...}`. All 30 rows carry the fingerprints, but `validate_content_revisions`
  (`:142-161`) does not require them. There is no `display_fingerprint_after`.
- **Baseline:** fingerprints at the last time `tools/content_baseline.py` was run. The tool overwrites the baseline
  without running the integrity check first, so regenerating it silently absorbs any unrecorded change. A HYPOTHESIS
  about workflow risk, confirmed by reading `tools/content_baseline.py:19-31`.
- **Three predicates use "is named anywhere in any row of the item":**
  - `revision_integrity.named` (`:90-98`);
  - `known_version` (`:639-647`);
  - the display branch, which is waived if the *graded* fingerprint is named (`:104-105`).
- **`superseded()` mixes two models:**
  - fingerprint membership in `invalidated_fingerprints`;
  - a time model: an answer dated before `revised_at` (`:164-180`).

  An unrecorded edit has no `revised_at`, so the time model can never notice it.
- **The schema runs the outcome rows (`_row_mcq_outcome`, `_row_mcq_derived`) against the current key** (`:488-507`)
  *before* the status check, even when the version answered is not the current one. So a record of a superseded
  version is rejected as contradictory whenever its stored outcome disagrees with today's key (MODES12-03).

### 6.2 Why it is incoherent (CONFIRMED)

1. **"Named" is not "documented transition".** A row with `fingerprint_after == B` documents the edit *into* B. It says
   nothing about an edit *out of* B. `revision_integrity` treats it as covering any later change (CYC13-05;
   `edit waiver open: 30` of 30).
2. **"Named" is not "gradable".** A non-current version can be graded with the current key only if the content key did
   not change between it and the current version. `known_version` returns True for any named fingerprint. So a graded
   edit after B keeps B's answers eligible against the new key (CYC13-05 `graded`), or rejects them when the key moved
   (CYC13-05 `key_change`, MODES12-03).
3. **A derivation is required where it is impossible.** The spec (§2.1) says "the answer vs the key **of the version
   answered**". The old key is not stored, so for a superseded version the derivation cannot be done. The schema
   performs it against the wrong key instead of skipping it.
4. **Display changes are second-class.** There is no "after" display fingerprint, and the display check is waived by
   any graded mention.

### 6.3 Proposed coherent model (engineering; no policy change)

- **Version graph per item.** Nodes are graded fingerprints. Each revision row is an edge `previous_fingerprint →
  fingerprint_after`, with `revised_at`, `invalidates_prior_evidence` and a derived `key_preserved`. `key_preserved`
  can be computed when the row is written: the tool sees both versions. HYPOTHESIS for old rows: their old content is
  not stored, so `key_preserved` is unknown for them, and unknown must mean "not preserved".
- **Integrity (Q9).**
  - `baseline.graded == current`, or there is a **path** of edges from `baseline.graded` to `current`.
  - The same for display, with a new `display_fingerprint_after` (or `previous_display_fingerprint` plus
    `display_fingerprint_after`) on display-only rows.
  - `tools/content_baseline.py` refuses to write while `--check` reports problems.
- **Grading a record with fingerprint f:**
  - f equals the current version: derive the outcome with the current key.
  - Else, if f lies on a path to the current version whose edges are all non-invalidating **and** key-preserving:
    derive with the current key (the spec §9.4 intent).
  - Else, if any edge on the path invalidates: `superseded_version`. This is a status. The outcome rows are skipped,
    because the key of f is unknown. The record is exposure only and keeps its schedule role (§2.0: status failures
    shape the schedule).
  - Else, if f is not in the graph: `unverified_version` (non-conforming).
- **Legacy records without a fingerprint** keep the time model: `superseded_version` if they are dated before an
  invalidating `revised_at`. That is the only place the time model remains.
- **The baseline's role** is reduced to "the version the last check saw". It is an anchor for the path check, never an
  evidence input.

This closes CYC13-05 (both edits are detected; graded evidence is voided until a row documents the transition) and
MODES12-03 (all eight `p05` combinations become `superseded_version` and stay scheduled). An open point for the owner
is in §10 (OQ-1: which stored outcome the schedule uses for a superseded record).

---

## 7. Tag semantics (RC-6, MODES12-02)

**Still producing defects: yes** (MODES12-02, CONFIRMED). Every place where a string prefix, suffix, substring or
naming convention carries semantics (CONFIRMED by `grep -n 'startswith(\|endswith(\|"mock" in\|split(":")'` and by
reading the code):

| # | Where | Convention | Semantics carried | Risk / finding |
|---|---|---|---|---|
| 1 | `evidence._immediate_reveal` (`evidence.py:961-964`) | `startswith("reveal_")`, `not endswith("_review")`, `"mock" not in` | immediate feedback vs results page vs mock review | **MODES12-02**: `reveal_spaced_review` is immediate feedback but ends in `_review` |
| 2 | `collect_exposures` (`:1752`, `:1771`) | `startswith("reveal_") and "mock" not in` | the row is a reveal that can name an owner; it joins `reveals` | any future context containing "mock", or not prefixed |
| 3 | `test_sessions.reveal_exposure` (`test_sessions.py:164-180`) | `f"reveal_{where}"`; callers pass `f"{mode}_immediate"` (`reveal_gate.py:168`), `f"{mode}_review"` (`test_sessions.py:189`), `"mock_review"` (`:212`) | writer-side encoding of the kind in the name | the kind is implicit; the 12 production `where` values are listed below |
| 4 | `_legacy_reveal_ref` (`evidence.py:1655-1669`) | `exposure_id` = `<context>:<sitting>:<ref>[:<YYYYMMDDTHHMM>]:<item>`, with a regex for the minute bucket | the legacy owner reference (Q6) | ambiguous when the sitting contains ":" (the mock sitting is `started_at:seed`); index refs never resolve (fail closed) |
| 5 | `_row_session` (`:1672-1685`) | `exposure_id.startswith("adaptive_shown:")`, `split(":")` into 4 parts | the session of an open row | legacy only |
| 6 | `_row_tag` (`:1641-1652`) | priority `owner_attempt_id` > `attempt_id` > `sitting` | the same `attempt_id` field means "my own showing" on non-reveal rows and "the answer I reveal" on reveal rows | overload; harmless today |
| 7 | `_row_tag` / `own_tags` sitting | `utc_time(sitting) or sitting` | a sitting string that parses as a time becomes a time tag (the mock convention) | a session id that happens to parse as a time changes kind (HYPOTHESIS; no production writer does this) |
| 8 | `own_tags` (`:629`) | `mode in {"mock", "mock_exam"}` → sitting = `shown_at` | a mock-served record's own sitting | — |
| 9 | `readiness._mock_pbq_problem` (`readiness.py:494-497`) | `attempt_id == f"mock-{started_at}-{pbq_id}"` or equal `shown_at` | native row ↔ mock link | string equality on `started_at` formatting (web state string vs CLI `record["started_at"]`) |
| 10 | `readiness.pbq_evidence` (`:343`, `:360`) | `mode` as sort key; `mode in {"mock","mock_exam"}` | tie order; the `first_seen_in_mock` count | N3 tie order |
| 11 | `learning._learning_state` (`learning.py:132`), `adaptive_session.py:352` | `question_id.startswith("G-")` | generated item: never schedules | — |
| 12 | `row_key` (`evidence.py:603-613`) | synthetic `row:{kind}:{item}:{time}` | legacy identity | a hand-written `attempt_id` with that shape aliases a legacy key (HYPOTHESIS) |
| 13 | tag tuples `("attempt"|"open"|"reveal"|"sitting"|"ledger"|"study"|"pbq"|"extra", ...)` | first element | the showing's ownership role | internal; typed, acceptable |
| 14 | `readiness_tracker._reason_text` (`readiness_tracker.py:608`) | `code.startswith("item_")` | display text | display only |

The production reveal contexts, from `where=` and `reveal_exposure(` call sites, and how `_immediate_reveal`
classifies each:
- `reveal_knowledge_check`: immediate;
- `reveal_spaced_review`: **results (wrong)**;
- `reveal_adaptive_quiz`: immediate;
- `reveal_adaptive_session`: immediate;
- `reveal_pbq_practice`: immediate;
- `reveal_sequential`: immediate;
- `reveal_{objective_test|domain_test|mixed_practice|custom_quiz}_immediate`: immediate;
- `reveal_{mode}_review`: results;
- `reveal_mock_review`: mock;
- `reveal_cli_quiz`: immediate (the CLI review path; the web review path is the misclassified one);
- `reveal_cli_pbq_practice`: immediate;
- `reveal_cli_adaptive_session`: immediate.

**Fix direction.** The writer declares the kind in a field, e.g. `reveal_kind: immediate | results | mock_review`.
Legacy rows are classified through a **closed table** of the known context strings, not by pattern. An AST test asserts
that every `where=` / `reveal_exposure(` literal in `src/` appears in the table.

---

## 8. Would a smaller design converge with certainty?

**No design converges "with certainty" against an open-ended auditor.** Policy disagreements (FA-03 vs the own-answer
exemption, B-27/B-28) and spec gaps will always remain findable. Under the owner's rubric, though, the hand-edited
class can be closed *by construction*, and the production class can be bounded by an enumerable test matrix. The design
that does this is smaller in concepts, though not in lines touched.

1. **One eager ingest step** (`evidence.ingest(bank, pbqs, revisions, compat, now, study, pbq, mock, ledger,
   sessions) -> Ledger`):
   - it runs every rule (L1–L5) once, **group-wise**:
     - group answer rows by attempt key **and** by (kind, item, instant);
     - group ledger rows by (item, instant, tag);
     - a group with more than one distinct payload is a contradiction: every member is rejected, or for links,
       unowned;
   - output events are frozen and typed: `Answer`, `Showing` (with `owner`, `kind`), `PbqAnswer`, `MockSitting`;
   - non-conforming answers become bare `Showing`s;
   - raw dicts go only to `ledger.rejected` (diagnostics).

   Order independence follows from grouping; no first-wins map remains (closes R3-3).
2. **Consumers accept only a `Ledger`.** This covers schedule, support, mastery, readiness (MCQ, PBQ, mock), tracker,
   progress, plan and the Adaptive recent context. The "status without exposures" call shape disappears, because
   status is a field of the `Answer` event. Closes R3-1 and R3-2.
3. **One canonical event per showing**, with merged metadata and a `conflict` flag. Closes CYC13-04.
4. **Totality by property:**
   - a type-space fuzz: for every field of every record type, values drawn from a fixed JSON value set, as in
     `fuzz_total.py`, not a grammar copied from the schema;
   - the neutrality oracle over **every** consumer registered in a `CONSUMERS` list;
   - a **field-coverage test**: the set of record fields any consumer reads (found by AST over consumer modules) must
     be a subset of the fields the schema types.
5. **Honest acceptance by registry** (§9.3).

The conservative middle option is Stage B in §9: eager quarantine inside `build_context`, plus consumers taking the
context, keeping dict rows but only accepted ones. It gets most of the benefit with fewer signature changes. If it is
taken, the field-coverage test and the full-consumer neutrality oracle are what make it safe.

---

## 9. Proposed round-14 plan (bounded)

### 9.1 Stage A: production-reachable fixes (policy-free, small, first)

| # | Change | Closes | Root cause |
|---|---|---|---|
| A1 | One function `mock_exam.pbq_points(weight, fraction)`, used by `score_session` and by `_mock_pbq_problem`. The check becomes `points == pbq_points(weight, native["fraction"])`, `max == weight`, plus `native["max"]` equal to the PBQ's maximum. Note: `grade()` returns a 4-dp fraction and `points` is `round(3*0.6667, 4) = 2.0001`, so the comparison must reuse the stored fraction, not recompute it. | MODES12-01 | R3-6 |
| A2 | Revision model per §6.3: `known_version` → path, invalidation and key-preserving semantics; skip the outcome rows when the answered version's key is unknown (superseded → status); `revision_integrity` path check plus a display "after"; `content_baseline.py` refuses to write while `--check` fails | CYC13-05, MODES12-03 | R3-7 |
| A3 | Writer-declared `reveal_kind` + a closed legacy context table + an AST completeness test; Spaced Review = immediate | MODES12-02 | R3-8 |

### 9.2 Stage B: structural closure of the hand-edited categories

| # | Change | Closes | Root cause |
|---|---|---|---|
| B1 | **Eager quarantine in `build_context`** (and in `consumer_context`, which must then require the bank). Compute the verdict status for every row once, including L2–L5 and the same item/time group rule. Expose `ctx.accepted_study`, `ctx.accepted_pbq` and the exposures built from accepted rows plus bare showings of rejected ones. `Exposures.records` and `answers` hold accepted rows only. | CYC13-01, -02, -03; N2, N3; fuzz crashes | R3-1, R3-2 |
| B2 | Replace the first-wins maps with group-and-decide: `meta` keeps all values, and conflicting values mean unowned; PBQ instants are grouped; ties never broken by input index (use a canonical payload key) | CYC13-04, N3, CYC13-03 order | R3-3 |
| B3 | Migrate the schedule (`review_schedule` and the due queues), `progress._concept_stats`, tracker practice stats, `study_plan`, `adaptive_session` (status) and `readiness.pbq_evidence` / `mock_evidence` to the context's accepted rows. Delete `learning.conforming_rows`. | CYC13-02, N1 | R3-2 |
| B4 | Mechanical guards: (a) AST: no `attempt_verdict(` outside `evidence.py` except an allowlist with reasons; (b) AST: in consumer modules, no `.get("<record field>")` / `["<record field>"]` on history rows unless the field is in the schema's typed field set (field-coverage); (c) the `CONSUMERS` registry is used by the neutrality and order tests | recurrence | R3-5 |

Size estimate (HYPOTHESIS, from the call-site counts in §4.4): about 25 call sites. Stage A touches 4 modules. B1/B2 are
mostly in `evidence.py`.

### 9.3 Mandatory tests

**Tests that must FAIL on the current tree.** Each is reproduced in this document.

| Test | Expected now (current tree) |
|---|---|
| T-M12-01 honest full and partial mock with answered PBQs (production writers, web + CLI) qualifies | `qualifying False rejected ['item_inconsistent_record']` |
| T-M12-01m monotonicity: answering PBQs never flips `qualifying` from True to False | blank True vs answered False |
| T-M12-02 Spaced Review answer, then an honest sibling 10 min later, is not `revealed_repeat` | `revealed_repeat` |
| T-M12-03 production records predating a key-changing revision → `superseded_version` for every (answer, stored) combination, and scheduled | `inconsistent_record` for half the combinations; `schedule entries=0` |
| T-C13-05 for **every** item with a revision row, a synthetic unrecorded graded edit and a display edit each produce an integrity problem; graded-edit evidence is voided | `integrity_problems []` on 30/30 |
| T-C13-01 type-space fuzz over MCQ/PBQ/ledger fields × {readiness, tracker, dashboard, learning_state, due queue}: no non-`HistoryFormatError` exception | 13 `TypeError`s in 2,000 calls |
| T-C13-02 for each non-conforming variant: schedule, due queues, tracker `due_now` and the plan's review part equal the bare counterfactual | differs for `duplicate`, `invalid_shown`, `shown_after_answer` |
| T-C13-03 same item+instant, different IDs, different payloads → both rejected; all consumers order-invariant | `rejected []`; support `learning`/`supported` by order |
| T-C13-04 conflicting reveal metadata → unowned in either order | `demonstrated` vs `emerging` by order |
| T-N1 progress / tracker practice statistics equal the bare counterfactual | attempts 3 vs 2 |
| T-N2 a rejected row in a sitting does not change another answer's verdict | sibling `revealed_repeat` |
| T-N3 the PBQ first attempt is order-invariant and never taken by a rejected row | `{}` vs `{'PBQ-0002': 100.0}` |

**Mandatory honest-acceptance tests.** One per rejection rule, enforced by a registry meta-test.
`REJECTION_RULES = {rule_id: {"rejects": test_id, "accepts": test_id, "writers": [...]}}` must cover:
- every `MCQ_SCHEMA` / `PBQ_SCHEMA` row;
- every `NONCONFORMING_BLOCKERS` member;
- every `mock_evidence` reason;
- the identity, link and exemption rules;
- `revision_integrity`.

The meta-test fails when a rule (enumerated from the code tables) has no `accepts` entry. Each `accepts` test drives
the real writers that can produce the inspected fields, through the AppTest page where the field is page-written, and
asserts downstream acceptance (eligible / qualifying / scheduled / owned). For §5.2, rows 5, 8, 9, 11, 14, 17, 18, 19
and 20 this is new.

**Diff corpus for the round-14 old-vs-new comparison.** It must include:
- the 48 Adaptive-page histories;
- page-written histories from every mode: the 4 fixed forms × immediate/end feedback, Sequential, PBQ Practice with
  "Try again", **Spaced Review**, Custom Quiz with PBQs;
- **web and CLI mocks with answered, partial and blank PBQs**;
- CLI quiz, Adaptive and PBQ;
- histories with records **predating each of the 30 revisions** (both stored outcomes), and one synthetic unrecorded
  edit;
- the same histories with provenance stripped (Q6);
- an imported-mutant corpus generated by the type-space fuzz.

The diff must compare **consumer outputs**, not only row verdicts:
- mastery;
- `learning_state`;
- the schedule and the due queue;
- `readiness` (including `mock_exams.results[*].qualifying`);
- the tracker;
- the study plan;
- progress.

It must also hook both `build_context` and `consumer_context`.

### 9.4 Acceptance for round 14

The round is accepted when:
- every T-test above fails before the change and passes after;
- the registry meta-test passes;
- the field-coverage and attempt-verdict AST guards pass;
- the type-space fuzz has 0 unhandled exceptions on the recorded seed and on a fresh seed;
- the full-consumer neutrality and order oracles pass on 1,000 cases;
- the diff corpus reports every change with a registered reason.

T1/T2 remain expected failures (B-27/B-28 pending).

---

## 10. Owner questions

None of these touches B-27/B-28, C2, C9 or Option B. Those stay pending.

| # | Question | Why it needs the owner | Recommendation | Blocks |
|---|---|---|---|---|
| OQ-1 | For a production record on a **superseded** version (its key unknown), which outcome shapes the review schedule? (a) the stored outcome, as written by the production writer against the then-current key; (b) "answered, outcome unknown", treated as a miss-length interval; (c) no schedule role | Q5 makes the stored *answer* authoritative, but the answer cannot be re-graded here. Using the stored flag trusts a redundant field. | (a): no contradiction is detectable, the record is production-written, and §2.0 says status failures shape the schedule | A2 schedule detail only |
| OQ-2 | Should practice statistics (progress report and tracker "practice accuracy / attempts / calibration") exclude rejected records (N1)? | It is display, not mastery credit; Q1 says "never silently trusted" | Exclude them, and show a separate "n rejected rows" line | B3 for `progress` / tracker |
| OQ-3 | Scope of round 14: Stage A only (then cycle 14), or Stage A + B together? | Process and cycle budget (13 of 18 used); B is larger | A + B together. A alone leaves CYC13-01..04 open, and the recurring-category stop rule would fire again. | scheduling |

---

## 11. What could not be checked

- The 48-run histories, the B-27 replay and the pre-round-13 source copy are not in the tree. The "26,887/0" and
  "100,187/1,409" figures were not reproduced (Codex reports the same).
- MODES12-01 was reproduced with the production writer functions the page calls, not by re-driving a 90-item AppTest
  sitting. MODES12's page reproduction on the identical snapshot stands.
- The owner's real history was not read, so the real-world incidence of MODES12-03 and CYC13-05 is unmeasured.
- The full core, web and browser suites were not run. Run here: `test_round13*` gave `Ran 29 tests ... OK`;
  `test_b3_readiness`, `test_readiness_rm`, `test_cyc8_evidence`, `test_cyc7_evidence`, `test_round10_repairs` and
  `test_final_audit_fixes` each gave `OK`.
- `mastery_v2` (inactive) and the CLI `main.py` performance display were not probed.
- Whether any of the 11 non-invalidating revisions changed the key order (it would affect §6.3's `key_preserved`) is a
  HYPOTHESIS. Old content is not stored. To confirm, inspect the `batch` documents named in each row.
- The motive behind the lazy K3 (§4.2) is a HYPOTHESIS.

---

## Appendix: probe outputs (exact)

All runs used `scratchpad/inv3/run.sh <probe>`. Each run's last line is `[cwd files: N] rc=0`. A non-zero N appears
only where a probe wrote into its own temporary `SPE_DATA_DIR`, which is inside the temp cwd.

### A1 `c13_01.py` (CYC13-01, Codex block plus a `load_history` round-trip)
```text
bad_verdict malformed_field raw ['invalid']
context TypeError unhashable type: 'list'
readiness TypeError unhashable type: 'list'
learning_state TypeError unhashable type: 'list'
control_without_bad None
load_history accepted rows 3 session_id of bad row ['invalid']
context_after_load_history TypeError unhashable type: 'list'
pbq shown_at TypeError '<' not supported between instances of 'NoneType' and 'datetime.datetime'
pbq mode TypeError '<' not supported between instances of 'list' and 'str'
[cwd files: 0] rc=0
```

### A2 `c13_01b.py` (CYC13-01 through public entry points)
```text
readiness pbq shown_at='bad' TypeError '<' not supported between instances of 'NoneType' and 'datetime.datetime'
tracker   pbq shown_at='bad' TypeError '<' not supported between instances of 'NoneType' and 'datetime.datetime'
mastery   pbq shown_at='bad' OK True
readiness pbq mode=['x'] OK {}
tracker   pbq mode=['x'] OK True
mastery   pbq mode=['x'] OK True
readiness pbq shown_at=5 TypeError '<' not supported between instances of 'NoneType' and 'datetime.datetime'
tracker   pbq shown_at=5 TypeError '<' not supported between instances of 'NoneType' and 'datetime.datetime'
mastery   pbq shown_at=5 OK True
readiness mcq list session_id TypeError unhashable type: 'list'
tracker   mcq list session_id TypeError unhashable type: 'list'
mastery   mcq list session_id TypeError unhashable type: 'list'
web_service.dashboard TypeError unhashable type: 'list'
web_service.tracker_report TypeError unhashable type: 'list'
[cwd files: 2] rc=0
```

### A3 `c13_02.py` (CYC13-02)
```text
empty blockers [] rejected [] scheduled False due [] due_at_+2d []
good_only blockers [None] rejected [] scheduled True due [] due_at_+2d ['Q6502']
duplicate blockers ['inconsistent_record', 'inconsistent_record'] rejected ['inconsistent_record', 'inconsistent_record'] scheduled True due ['Q6502'] due_at_+2d ['Q6502']
invalid_shown blockers ['invalid_shown_time'] rejected ['invalid_shown_time'] scheduled True due [] due_at_+2d ['Q6502']
shown_after_answer blockers ['invalid_shown_time'] rejected ['invalid_shown_time'] scheduled True due [] due_at_+2d ['Q6502']
learning_state(context) duplicate: {}
[cwd files: 0] rc=0
```

### A4 `c13_03.py` (CYC13-03)
```text
good_bad blockers [None, None, None] support learning distinct 1 mastery {'foundational': 'at_risk', 'understanding': 'none', 'application': 'none', 'advanced': 'at_risk', 'retention': 'none', 'pbq': 'none', 'calibration': 'calibrated'}
good_bad concepts_supported 0
bad_good blockers [None, None, None] support supported distinct 2 mastery {'foundational': 'at_risk', 'understanding': 'none', 'application': 'none', 'advanced': 'at_risk', 'retention': 'none', 'pbq': 'none', 'calibration': 'calibrated'}
bad_good concepts_supported 1
instants attribute used anywhere besides __init__: {}
[cwd files: 0] rc=0
```
`grep -rn instants src tests` → only `evidence.py:1584` (and an unrelated comment in `tests/test_sourcing.py:93`).

### A5 `c13_04.py` (CYC13-04)
```text
good_only targets [None, None] understanding demonstrated unseen_sure {'correct': 4, 'total': 4, 'accuracy': 100.0} rejected 0
bad_only targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} rejected 0
good_first targets [None, None] understanding demonstrated unseen_sure {'correct': 4, 'total': 4, 'accuracy': 100.0} rejected 0
bad_first targets ['revealed_repeat', 'revealed_repeat'] understanding emerging unseen_sure {'correct': 2, 'total': 2, 'accuracy': 100.0} rejected 0
merge good<-bad meta fp kept: ['sha256:c8b8594cb28a4605']
merge bad<-good meta fp kept: ['sha256:bad']
[cwd files: 0] rc=0
```

### A6 `c13_05.py` (CYC13-05)
```text
Q3283 revision rows: [('sha256:3652b580d9e9d03c', 'sha256:b470b5c2a29b981d', True, '2026-11-08', None)]
baseline Q3283: {'display': 'sha256:809fcfd84078bc51', 'graded': 'sha256:b470b5c2a29b981d'} current graded sha256:b470b5c2a29b981d
graded fp_changed True integrity_problems [] old_answer_blocker None advanced demonstrated
display fp_changed False integrity_problems [] old_answer_blocker None advanced demonstrated
key_change fp_changed True integrity_problems [] old_answer_blocker inconsistent_record advanced emerging
Q6502 rows: None
control graded ['Q6502: graded content changed without a revision row naming sha256:bc51ae91f6276c27']
control display ['Q6502: learner-visible content changed without a revision row naming sha256:2ced57937e3e2311']
revision rows 30 items with rows 30 items whose baseline graded fp is already named by a row (edit waiver open): 30
pbq items with waiver open: 0
[cwd files: 0] rc=0
```

### A7 `m12_01.py` (MODES12-01, production writer functions; args full / partial / blank)
```text
full native rows (id, score, max, fraction): [('PBQ-0009', 14, 14, 1.0), ('PBQ-0060', 12, 12, 1.0), ('PBQ-0022', 10, 10, 1.0)]
full mock pbq items (id, points, max): [('PBQ-0009', 3.0, 3), ('PBQ-0060', 3.0, 3), ('PBQ-0022', 3.0, 3)]
full qualifying False rejected ['item_inconsistent_record'] ineligible {'inconsistent_record': 3}
[cwd files: 2] rc=0
partial native rows (id, score, max, fraction): [('PBQ-0009', 10.0, 14, 0.7143), ('PBQ-0060', 8.0, 12, 0.6667), ('PBQ-0022', 6.0, 10, 0.6)]
partial mock pbq items (id, points, max): [('PBQ-0009', 2.1429, 3), ('PBQ-0060', 2.0001, 3), ('PBQ-0022', 1.8, 3)]
partial qualifying False rejected ['item_inconsistent_record'] ineligible {'inconsistent_record': 3}
[cwd files: 2] rc=0
blank native rows (id, score, max, fraction): []
blank mock pbq items (id, points, max): [('PBQ-0009', 0.0, 3), ('PBQ-0060', 0.0, 3), ('PBQ-0022', 0.0, 3)]
blank qualifying True rejected [] ineligible {}
[cwd files: 0] rc=0
```

### A8 MODES12 `p04_spaced_review.py` rerun on the live tree (AppTest; stderr warnings omitted)
```text
=== p04_spaced_review.py review 8
day0 A: {'status': None, 'evidence': None, 'first_attempt': None}
A next review: 2026-11-21 09:00:00.017000+00:00
review queue: ['Q0082']
feedback shown: True
A repeat ( review ): {'status': None, 'evidence': None, 'first_attempt': 'prior_exposure'}
A ledger: [('adaptive_open', '11-20T09:00'), ('reveal_adaptive_session', '11-20T09:00'), ('reveal_spaced_review', '11-29T09:01')]
problems: []
sibling B 10 min after A's review answer: {'status': None, 'evidence': 'revealed_repeat', 'first_attempt': 'prior_exposure'}
mastery 1.2-C15: {'foundational': 'emerging', 'understanding': 'none', 'application': 'none', 'advanced': 'none', 'retention': 'demonstrated', 'pbq': 'none', 'calibration': 'insufficient'}
rejected: []
=== p04_spaced_review.py adaptive 8
day0 A: {'status': None, 'evidence': None, 'first_attempt': None}
A next review: 2026-11-21 09:00:00.017000+00:00
A repeat ( adaptive ): {'status': None, 'evidence': None, 'first_attempt': 'prior_exposure'}
A ledger: [('adaptive_open', '11-20T09:00'), ('reveal_adaptive_session', '11-20T09:00'), ('adaptive_open', '11-29T09:01'), ('reveal_adaptive_session', '11-29T09:01')]
problems: []
sibling B 10 min after A's adaptive answer: {'status': None, 'evidence': None, 'first_attempt': None}
mastery 1.2-C15: {'foundational': 'emerging', 'understanding': 'emerging', 'application': 'none', 'advanced': 'none', 'retention': 'demonstrated', 'pbq': 'none', 'calibration': 'calibrated'}
rejected: []
```

### A9 MODES12 `p05_superseded.py` rerun on the live tree
```text
Q3283 current key 1 [(1, True, 'superseded_version'), (1, False, 'inconsistent_record'), (2, True, 'inconsistent_record'), (2, False, 'superseded_version'), (3, True, 'inconsistent_record'), (3, False, 'superseded_version'), (4, True, 'inconsistent_record'), (4, False, 'superseded_version')]
Q1728 current key 3 [(1, True, 'inconsistent_record'), (1, False, 'superseded_version'), (2, True, 'inconsistent_record'), (2, False, 'superseded_version'), (3, True, 'superseded_version'), (3, False, 'inconsistent_record'), (4, True, 'inconsistent_record'), (4, False, 'superseded_version')]
Q1303 current key 1 [(1, True, 'superseded_version'), (1, False, 'inconsistent_record'), (2, True, 'inconsistent_record'), (2, False, 'superseded_version'), (3, True, 'inconsistent_record'), (3, False, 'superseded_version'), (4, True, 'inconsistent_record'), (4, False, 'superseded_version')]
Q1726 current key 4 [(1, True, 'inconsistent_record'), (1, False, 'superseded_version'), (2, True, 'inconsistent_record'), (2, False, 'superseded_version'), (3, True, 'inconsistent_record'), (3, False, 'superseded_version'), (4, True, 'superseded_version'), (4, False, 'inconsistent_record')]
Q3283 old-version answer=2 stored correct=True: status=inconsistent_record | schedule entries=0 [] | due=[]
Q3283 old-version answer=2 stored correct=False: status=superseded_version | schedule entries=1 ['3.4-C27'] | due=['Q3283']
Q3283 old-version answer=1 stored correct=False: status=inconsistent_record | schedule entries=0 [] | due=[]
[cwd files: 0] rc=0
```

### A10 `neutrality.py` (all-consumer neutrality: H + N vs H + bare exposure of N)
```text
== stored_true_wrong_answer | rejected: ['inconsistent_record']
    tracker DIFFERS at 6 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/inconsistent_record', '/evidence_accounting/mcq/excluded_text/inconsistent_record', '/evidence_accounting/mcq/excluded_total', '/evidence_accounting/mcq/recorded_rows', '/objectives[12]/practice_attempts']
    progress DIFFERS at 7 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]', '/objectives[12]/attempts', '/objectives[12]/concepts_attempted', '/objectives[12]/concepts_unanswered', '/objectives[12]/correct']
      progress.attempts 3 vs bare 2 | calibration {'guess': [0, 0], 'sure': [3, 3], 'unsure': [0, 0]} vs {'guess': [0, 0], 'sure': [2, 2], 'unsure': [0, 0]}
== stored_false_key_answer | rejected: ['inconsistent_record']
    tracker DIFFERS at 8 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/inconsistent_record', '/evidence_accounting/mcq/excluded_text/inconsistent_record']
    progress DIFFERS at 10 paths: ['/attempts', '/calibration/sure[1]', '/objectives[12]/accuracy']
== dup_id_two_payloads | rejected: ['inconsistent_record', 'inconsistent_record']
    review_schedule DIFFERS at 1 paths: ['/3.4-C08']
    due_now DIFFERS at 1 paths: ['']
    due_+3d DIFFERS at 1 paths: ['']
    tracker DIFFERS at 14 paths: ['/concepts/3.4-C08/due_now', '/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/inconsistent_record', '/evidence_accounting/mcq/excluded_text/inconsistent_record', '/evidence_accounting/mcq/excluded_total', '/evidence_accounting/mcq/recorded_rows', '/next_actions[0]/action', '/objectives[12]/due_now', '/objectives[12]/practice_accuracy', '/objectives[12]/practice_attempts', '/objectives[12]/practice_status', '/reassessment/reviews_due_now', '/reviews/due', '/reviews/due_now']
    study_plan DIFFERS at 5 paths: ['/estimated_minutes', '/parts[0]/count', '/parts[0]/due_total']
    progress DIFFERS at 12 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]', '/objectives[12]/accuracy', '/objectives[12]/attempts', '/objectives[12]/concepts_attempted', '/objectives[12]/concepts_unanswered', '/objectives[12]/correct', '/objectives[12]/status', '/objectives[12]/sure_wrong', '/objectives[12]/weak_concepts', '/weak_concepts']
== invalid_shown_at | rejected: ['invalid_shown_time']
    review_schedule DIFFERS at 1 paths: ['/3.4-C08']
    due_now DIFFERS at 1 paths: ['']
    due_+3d DIFFERS at 1 paths: ['']
    tracker DIFFERS at 12 paths: ['/concepts/3.4-C08/due_now', '/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/invalid_shown_time']
    study_plan DIFFERS at 5 paths: ['/estimated_minutes', '/parts[0]/count', '/parts[0]/due_total']
    progress DIFFERS at 7 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== shown_after_answer | rejected: ['invalid_shown_time']
    review_schedule DIFFERS at 1 paths: ['/3.4-C08']
    due_now DIFFERS at 1 paths: ['']
    due_+3d DIFFERS at 1 paths: ['']
    tracker DIFFERS at 12 paths: ['/concepts/3.4-C08/due_now', '/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/invalid_shown_time']
    study_plan DIFFERS at 5 paths: ['/estimated_minutes', '/parts[0]/count', '/parts[0]/due_total']
    progress DIFFERS at 7 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== bad_confidence | rejected: ['malformed_field']
    tracker DIFFERS at 6 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/malformed_field', '/evidence_accounting/mcq/excluded_text/malformed_field']
    progress DIFFERS at 5 paths: ['/attempts', '/objectives[12]/attempts', '/objectives[12]/concepts_attempted']
== unknown_fingerprint | rejected: ['unverified_version']
    tracker DIFFERS at 6 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/unverified_version', '/evidence_accounting/mcq/excluded_text/unverified_version']
    progress DIFFERS at 7 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== concept_mismatch | rejected: ['concept_mismatch']
    tracker DIFFERS at 23 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/concept_mismatch', '/evidence_accounting/mcq/excluded_text/concept_mismatch']
    progress DIFFERS at 9 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== same_time_diff_ids | rejected: []
    learning_state DIFFERS at 1 paths: ['/3.4-C08']
    review_schedule DIFFERS at 1 paths: ['/3.4-C08']
    due_now DIFFERS at 1 paths: ['']
    due_+3d DIFFERS at 1 paths: ['']
    concept_mastery DIFFERS at 1 paths: ['/3.4-C08']
    readiness DIFFERS at 37 paths: ['/concepts_with_evidence', '/gates[2]/detail', '/gates[3]/detail']
    tracker DIFFERS at 72 paths: ['/benchmarks/internal/3.0/first_attempts', '/blockers/learner[2]/detail', '/blockers/learner[4]/detail']
    study_plan DIFFERS at 8 paths: ['/estimated_minutes', '/parts[0]/count', '/parts[0]/due_total']
    progress DIFFERS at 13 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== list_session_id | rejected: ['malformed_field']
    tracker DIFFERS at 6 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/malformed_field', '/evidence_accounting/mcq/excluded_text/malformed_field']
    progress DIFFERS at 7 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== dict_answer | rejected: ['malformed_field']
    tracker DIFFERS at 6 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/malformed_field', '/evidence_accounting/mcq/excluded_text/malformed_field']
    progress DIFFERS at 7 paths: ['/attempts', '/calibration/sure[0]', '/calibration/sure[1]']
== str_answer_miss | rejected: ['inconsistent_record']
    tracker DIFFERS at 8 paths: ['/evidence_accounting/mcq/attempts', '/evidence_accounting/mcq/excluded/inconsistent_record', '/evidence_accounting/mcq/excluded_text/inconsistent_record']
    progress DIFFERS at 10 paths: ['/attempts', '/calibration/sure[1]', '/objectives[12]/accuracy']
[cwd files: 0] rc=0
```
How to read it:
- The tracker's `evidence_accounting.excluded*` / `recorded_rows` differences are intended diagnostics, not defects.
- The defects are:
  - the `progress` fields and tracker `practice_*` (N1);
  - `review_schedule` / `due_*` / tracker `due_now` / `study_plan` (CYC13-02);
  - every consumer in `same_time_diff_ids` (CYC13-03).
- `list_session_id` does not crash here because the history has no reveal row, so `_sitting_answers` is never reached
  (compare A1/A2).

### A11 `sitting_neutral.py` (N2)
```text
control rejected [] | sibling B: None None
with_rejected_row_in_sitting rejected ['inconsistent_record'] | sibling B: revealed_repeat prior_exposure
bare_exposure_instead rejected [] | sibling B: None None
[cwd files: 0] rc=0
```

### A12 `pbq_first_slot.py` (N3)
```text
mode_list honest_first by_pbq {}
mode_list bad_first by_pbq {}
mode_list honest_only by_pbq {'PBQ-0002': 100.0}
bad_score honest_first by_pbq {'PBQ-0002': 100.0}
bad_score bad_first by_pbq {}
bad_score honest_only by_pbq {'PBQ-0002': 100.0}
[cwd files: 0] rc=0
```

### A13 `fuzz_total.py` (seed 20261111; 400 single-field mutations × 5 entry points) and `crash_attempt_id.py`
```text
calls 2000 unhandled 13
2 ('readiness', 'pbq', 'shown_at', 'TypeError') ('[1, 2]', "'<' not supported between instances of 'NoneType' and 'datetime.dateti")
2 ('tracker', 'pbq', 'shown_at', 'TypeError') ('[1, 2]', "'<' not supported between instances of 'NoneType' and 'datetime.dateti")
2 ('learning_state', 'pbq', 'attempt_id', 'TypeError') ('{}', "unhashable type: 'dict'")
2 ('readiness', 'pbq', 'attempt_id', 'TypeError') ('{}', "unhashable type: 'dict'")
2 ('tracker', 'pbq', 'attempt_id', 'TypeError') ('{}', "unhashable type: 'dict'")
1 ('learning_state', 'mcq', 'attempt_id', 'TypeError') ('{}', "unhashable type: 'dict'")
1 ('readiness', 'mcq', 'attempt_id', 'TypeError') ('{}', "unhashable type: 'dict'")
1 ('tracker', 'mcq', 'attempt_id', 'TypeError') ('{}', "unhashable type: 'dict'")
[cwd files: 0] rc=0
---
attempt_id {} verdict of bad row: malformed_field
  File ".../src/security_plus_engine/evidence.py", line 1010, in _sitting_answers | TypeError: unhashable type: 'dict'
attempt_id ['x'] verdict of bad row: malformed_field
  File ".../src/security_plus_engine/evidence.py", line 1010, in _sitting_answers | TypeError: unhashable type: 'list'
[cwd files: 0] rc=0
```

### A14 Test runs (temp cwd, `-t <repo>`)
```text
discover -p 'test_round13*.py': Ran 29 tests in 59.495s  OK
test_b3_readiness: OK
test_readiness_rm: OK
test_cyc8_evidence: OK
test_cyc7_evidence: OK
test_round10_repairs: OK
test_final_audit_fixes: OK
[cwd files: 0]
```
