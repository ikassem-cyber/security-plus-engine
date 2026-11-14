# Mastery-evidence specification: intended behaviour (authoritative draft, 2026-11-10; owner decisions encoded 2026-11-11)

Status: written by an independent Claude architect (AI agent) before any repair. It states the INTENDED behaviour that code, tests
and simulations must meet. It does not change policy. Where the owner has not ruled, the CURRENT authorised behaviour is stated and
the question is marked **PENDING OWNER DECISION** (§12–§15). Thresholds are unchanged (policy v7).

**2026-11-11:** the owner answered Q1–Q9 and the stored-wrong-answer question (docs/completion/resume-checkpoint.md "OWNER
DECISIONS — 2026-11-11"). They are encoded below and listed in the decision log (§16). Still PENDING: the broader B-27/B-28
exemption rule (A/B/C/E, §12), C2 (§14), C9 (§13; labels only, §13.1) and Option B (§15).

## Source keys

| Key | Source |
|---|---|
| [P] | `src/security_plus_engine/data/mastery_policy_v1.json` (policy_version 7) |
| [AP] | `docs/adaptive-policy.md` |
| [STD] | `docs/completion/independence/standard.md` (owner rulings 2026-11-09) |
| [RD] | `readiness.THRESHOLDS`, documented in `docs/completion/exam-readiness-protocol.md` and engine-notes §2 |
| [OD] | an owner decision recorded in `docs/completion/blocking-defects.md`, `resume-checkpoint.md` or the codex ledger |
| [ENG] | an engineering rule from the repair rounds (engine-notes §n). It is not a policy ruling; it is listed so it can be confirmed or changed |
| [NEW] | proposed here as a consequence of the rules above, for confirmation |

Terms:
- **Item:** an assessment MCQ or a PBQ. Knowledge checks are never evidence ([P] header; CYC7-03).
- **Unit:** an independence unit, `evidence.unit_map`: connected components over identical content plus scenario families ([STD]
  "Family construction rule").
- **Gap:** `retention_gap_days` = 7 d [P].
- **Spacing:** `demonstrated_min_spacing_hours` = 12 h [P].

## 1. Events and records

**1.1 The event kinds** that matter for evidence, each with an item, a time and (when known) an owning attempt:
- **shown:** the item was put on screen;
- **answered:** a learner response was recorded;
- **revealed:** the key, explanations or PBQ solutions were displayed;
- **closed:** shown, then left unanswered.

**1.2 Every answered or revealed event has a writer-recorded owner** (`attempt_id`, unique per response) and the version shown
(`content_fingerprint`) [NEW, write-time provenance; replaces read-time inference]. A shown event in an Adaptive or test session
also names its owner (`owner_attempt_id`) [ENG §20 MODES7-03].

**1.3 Legacy rows** (written before 1.2) are read as follows:
- an owner may be recovered from the row's `exposure_id`;
- an unrecoverable owner means the event is unowned: it counts as a showing for every attempt (fail closed) [NEW].

## 2. Valid vs invalid answer records

**2.0 Conforming records (owner Q1, Q2, Q5, the stored-wrong-answer rule; K2/K3).** Every record type has a CLOSED schema with
ONE predicate, `evidence.conforming(record, kind, item, ...)` (the table `evidence.MCQ_SCHEMA` / `PBQ_SCHEMA`; §2.1 below lists
its rows). A record conforms only if every present field has its type and range and every redundant field equals its
derivation from the canonical fields. The canonical MCQ fact is the stored ANSWER (Q5): the outcome is derived from it and
the version answered; a stored `correct` (or `mastery_evidence.sure_correct`) that disagrees with that derivation, in EITHER
direction, rejects the record. A stored "incorrect" whose answer is the key is rejected, not a miss (owner rule). A
non-conforming record is QUARANTINED at normalisation: it is at most a bare exposure of its item at its time; it is never
positive or negative evidence, never changes the review schedule (Q2) or support (Q3), never owns a showing and is never a
link target. The raw record is kept for diagnostics (`EvidenceContext.rejected`), with no credit and no penalty. Cross-record
rules (order independent): one attempt identity per record type (byte-identical duplicates collapse; any other row sharing the
id, or the same item and time, makes every such row non-conforming); links (§7.2); legacy rows (§7.3, Q6). Round 14 (B1): the
quarantine is EAGER and happens once, when the evidence context is built (`evidence.accept_rows`, §18.3); consumers read
only accepted records.

A record is VALID evidence material only if it conforms and ALL of the following hold. Any failure makes it **exposure only**:
it never counts as positive or negative evidence, never clears or causes `at_risk`, never changes displayed support, and is
still a showing [P content_revisions_note; ENG §13/§19; CX-4]. Status failures (unreviewed, provisional, retired,
superseded, not an assessment, unknown item) concern the ITEM or the policy, not the record: such production-written records
still shape the review schedule; non-conforming records (`NONCONFORMING_BLOCKERS`: `inconsistent_record`,
`unverified_version`, `concept_mismatch`, `invalid_shown_time`, `malformed_field`) do not (Q2).

| Check | Blocker | Source |
|---|---|---|
| aware timestamp, not after `now` | `no_timestamp` / `future` | [ENG §13] |
| item exists in the bank | `unknown_item` | CDX4-01 |
| assessment purpose (not a knowledge check) | `not_assessment` | CYC7-03 |
| item independently reviewed | `unreviewed` | [P] "unreviewed, provisional and generated items never count" |
| not provisional | `provisional` | [P] |
| item not retired | `retired` | [P] retired_items_exposure_only |
| answered version not superseded by an invalidating revision | `superseded_version` | [P] content_revisions_invalidate |
| answered version identified: current, or named by a revision row OF THIS ITEM | `unverified_version` | CYC9-04 |
| stored concept = the bank concept (after explicit compatibility folding) | `concept_mismatch` | CYC7-02 |
| `shown_at` parseable, ≤ answer, ≤ now | `invalid_shown_time` | CYC9-02 |
| the stored outcome agrees with the outcome RE-DERIVED from the recorded response (MCQ: the answer vs the key of the version answered; PBQ: §9) | `inconsistent_record` | CYC7-02, CYC9-03 |
| attempt_id unique; when present, its owner links are consistent (§7) | `inconsistent_record` | [NEW] (CYC11-02) |
| the recorded answer is an option number of the item (int, not bool, in range), whatever the stored outcome | `inconsistent_record` | owner Q5 (CYC12-04) |
| a stored `correct` is a bool and equals the outcome derived from the answer, in either direction | `inconsistent_record` | owner stored-wrong-answer rule |
| `confidence` absent or one of sure / unsure / guess; `content_fingerprint` absent or a string; `attempt_id` absent or a non-empty string; `mastery_evidence.sure_correct`, when present, equals its derivation | `malformed_field` / `inconsistent_record` | owner Q1/Q5 (K2) |

**2.1 The schema rows** are the rows of the table above from `unknown_version` down (one function each in
`evidence.MCQ_SCHEMA` / `PBQ_SCHEMA`); deleting any one must make property test P1 or P2 fail
(`tests/test_round13_properties.py`, sensitivity check).

**Symmetry rule** [NEW, from [P] "exposure only, never positive or negative evidence"]:
- The checks apply identically whatever the stored outcome.
- An unknown-version or superseded MISS is exposure only. This corrects CYC11-05 and CYC11-06.
- "Misses always count" ([AP] FA-03) refers to the revealed-repeat rule. It never means an invalid record counts.

Correctness used by every consumer is the re-derived value, never the stored `correct` flag (CYC7-02).

## 3. Confidence × correctness

| | correct | incorrect |
|---|---|---|
| sure | positive evidence, if eligible (§4–§6) | miss (negative evidence); counts toward confident_errors and calibration |
| unsure | correct-not-sure: never demonstrates, never clears at_risk; calibration "lucky" | miss |
| guess | as unsure; adaptive category `*-correct-guess` never advances [AP] | miss |
| unknown (legacy) | treated as unsure for adaptive selection [AP]; never demonstrates [P] | miss |

Sources:
- [P] "guesses/unsure/unknown confidence never count";
- [P] FR-01 at_risk clearing (`at_risk_clear_note`);
- [AP] categories.

Confidence must be given before the reveal; an answer recorded without confidence is refused by the writers (web_service.py:77–78).

## 4. Exposure vs revelation

**4.1 Exposure.** Every shown, answered or revealed event is an exposure of its item, whatever the record's validity
([P] CX-4; [AP] FA-03).

**4.2 Revelation.** Every exposure is treated as revealing the key [AP FA-03].
- The reveal-gate rows, mock reviews and session reviews are exposures at the moment of display.
- A re-render of feedback is a new exposure (MODES5-01).

**4.3 Revealed repeat (same item).** A POSITIVE result on an item is exposure only when another, non-own exposure of the same item
lies in [answer − gap, answer) or inside its own open window [shown, answer) [AP FA-03; ENG CYC8-02]. Misses always count (when
valid).

**4.4 Own exposure.** An attempt's own showing (owner = this attempt) is not a prior exposure, for EVERY rule that measures
previous exposure:
- eligibility;
- the delayed-retrieval mark (§8);
- mock freshness;
- report buckets.

This is [NEW] as a statement that all consumers use the same value (it corrects CYC11-01). It extends [ENG §20 MODES7-03].

**4.5 The boundary.** "Within the gap" means strictly less than 7 d since the latest non-own exposure (current code). The latest
exposure is usually the reveal, a few seconds after the answer. So a same-item re-answer exactly 7 d after the answer is still
inside the gap. This is intended, not an artefact. Simulations must schedule relative to the reveal.

## 5. Independent evidence and families

**5.1 Counting units.** Two items count as separate evidence only if they are in different units [STD].
- Units come from SAME_FAMILY and GROUPED/GROUPED_AMBIGUOUS edges (binding) plus identical content [STD; CYC8-04/05].
- Units are computed ONCE per bank (every consumer uses the same map) [NEW].

**5.2 Independence is eligibility, never achievement** [STD "Independence ≠ mastery"]:
- a reclassification creates no attempt, review event or retention;
- mastery and readiness rise only from attempts.

**5.3 Unit-level revealed repeat** [STD gate tests 3–4; ENG §21 MV-01]:
- a positive answer to a member is exposure only when ANOTHER member of its unit had a non-exempt exposure in
  (answer − gap, answer);
- the same applies to `first_attempt` (readiness, tracker, mock freshness) [ENG §22 CYC10-01].

**5.4 The own-answer exemption** [ENG §21/§22; scope: owner Q4 2026-11-11; which answers qualify: still §12]:
- the exposures that belong to a mate's own qualifying answer do not reveal the unit to its siblings. Owner Q4: they are ONLY
  (a) its own showing (owner link, before the answer), (b) its answer row, and (c) a reveal caused by THAT answer in the SAME
  SITTING: an immediate-feedback reveal (not a results / review page, never a mock review) naming the answer, written in the
  answer's sitting (the reveal's `sitting` is the answer's session or attempt id), after the answer, before any other event
  of the unit and before the sitting's next answer, and within `OPEN_LEDGER_ROW_TTL` (12 h, the existing "on screen" bound)
  of the answer. Reopening an old results page, a later session review or a re-display in another sitting never renews the
  exemption. Round 14 (A3, MODES12-02): "immediate-feedback reveal" is the row's KIND, declared by its writer
  (`reveal_kind`, §18.2), never read from the context name; the Spaced Review page's feedback is immediate feedback.
  One function: `evidence.own_answer_exempt` (tested on its own: `OwnAnswerExemptionScopeTests`). This
  reconciles §5.4 with §7.3 (RX-4): §7.3 decides OWNERSHIP; only the bounded subset above is EXEMPT;
- the CURRENT authorised rule for which mate answers qualify stays "status-valid, sure and re-derived correct" (rule A,
  `EXEMPTION_RULE = "status_valid"`); the broader A/B/C/E choice is PENDING OWNER DECISION (§12, B-27/B-28).

**5.5 The invariant.** For a one-member unit, the unit rule and the same-item rule MUST give identical verdicts. For any unit, the
unit rule must never accept an answer that the same-item rule would reject if all the unit's members were one item, with the
exception the owner authorises in §12 [NEW; this is the "same rule per unit" claim at evidence.py:545].

## 6. Adaptive serving vs credit eligibility

**6.1 Serving never creates credit.**
- Selection may serve unreviewed or provisional items only where the mode allows it (Adaptive serves eligible items only:
  MODES7-05).
- Served items are exposures.

**6.2 Spacing hold** [P demonstrated_spacing_distinct_questions_only; AP "Session spacing"; ENG FA-05]:
- a never-shown item is held while every other unit of its concept and dimension with eligible sure-correct evidence got it less
  than 12 h ago;
- every selection path uses the same hold with the same exposures. This includes PBQ remediation (it corrects X8 / after_pbq).

**6.3 Selection vs evidence semantics.** "Spent for selection" (an open showing past its 12 h TTL, closing rows) never alters
evidence verdicts [ENG §22 CYC10-02].

**6.4 Rescue guard and review queue.**
- These are scheduling heuristics: they decide only what is served.
- Due reviews always come.
- Learning-state review scheduling (policy v1 intervals) is separate from evidence (owner Q3): every CONFORMING answer shapes
  the schedule, including non-evidence ones (revealed repeats, unreviewed or retired items); a non-conforming record never
  does (owner Q2); support is computed from accepted evidence only (§10.5). This reconciles §2 with §6.4 (RX-4).

## 7. Attempt IDs and ownership

**7.1 IDs.**
- Each presented response has a fresh random `attempt_id` (web_service.py:64).
- Writers are idempotent on it (one row per attempt) [ENG].

**7.2 An ownership link (showing → attempt) is valid only when:**
- the attempt exists and CONFORMS (§2.0);
- it is on the same item;
- the session matches when both the row and the attempt record one (CYC12-02);
- the fingerprint matches when the row records one, for recorded and legacy rows alike (CYC12-02);
- the attempt_id is unique in the history [NEW].

A link that fails a check is void: the row is UNOWNED (a showing for every attempt); the attempt it named keeps its own
verdict (a bad foreign row never invalidates a conforming answer). A duplicated attempt_id (two different payloads, in any
order) makes every row with that id non-conforming (CYC11-02, CYC12-03).

**7.3 A reveal row is the own reveal of attempt X only when it names X** (recorded `attempt_id`, or, for a legacy row, the EXACT
answer reference inside its `exposure_id`; owner Q6: no sitting fallback) and its fingerprint, if recorded, matches X's version.
- A reveal naming another attempt is a foreign exposure. A context prefix or timestamp adjacency is never enough [NEW; CYC11-03].
- Re-renders of X's own feedback remain X's own reveals (ownership); whether a reveal is EXEMPT for X's siblings is §5.4.

**7.4 Trust boundary** [owner Q1 and Q8, 2026-11-11]:
- production-written records get full validation (§2);
- unsupported, malformed or imported records fail safely and deterministically: they never grant mastery credit, never crash a
  page (a handled `HistoryFormatError`, §11.4), never corrupt data, and are never silently trusted (non-conforming = §2.0);
- outputs never depend on file order (property P2);
- the engine does not claim protection against deliberate fabrication: a hand-written conforming row is indistinguishable from
  a real one;
- audit findings are classified by reachability x impact (Q8): a hand-edited-file issue may be low if it is safely rejected;
  crashes, data corruption or unsupported mastery credit are never dismissed.

## 8. Spacing, delayed retrieval and abandoned sessions

**8.1 Demonstrated (core dimension)** [P; AP]:
- ≥ 2 distinct units answered sure-correct (eligible);
- latest result per unit sure-correct;
- the first sure-correct answers of two different units ≥ 12 h apart;
- no uncleared miss;
- latest sure-correct ≤ 45 d ago (`at_risk_after_days`; older = at_risk).

**8.2 Delayed retrieval** [P demonstrated_spacing_allows_delayed_retrieval, CX-2]:
- a later sure-correct answer of an item ≥ 7 d after that item's previous NON-OWN exposure (§4.4) is a fresh spaced mark and can
  repair a pair whose first answers were < 12 h apart;
- whether this allowance should exist is C9 (§13).

**8.3 at_risk clearing (FR-01)** [P at_risk_clear_note]:
- a miss is cleared only by a later fresh sure-correct answer on a different item of the dimension;
- or on the same item ≥ 7 d after the miss.

**8.4 Retention dimension** [P]: sure-correct on the concept ≥ 7 d after the concept's first sure-correct answer.

**8.5 Abandoned or orphaned Adaptive showings** [ENG §21 MODES8-04, §22 CYC10-02]:
- the open row stays an exposure for every other attempt forever;
- for selection it is spent after 12 h, or at the next Adaptive start (closing row);
- the owner's own later answer (only possible in the same page state) keeps its exemption.

**8.6 Unfinished mocks and test sessions** [P CX-7; ENG MODES1/2]:
- shown items and answered items are exposures (ledger / pending_exposures);
- they are never credit.

**8.7 Session restart or resume** never duplicates rows and never changes the verdict of a recorded answer.

## 9. PBQ scoring, validation and grading-rule revisions

**9.1 Evidence comes only from the FIRST attempt on a reviewed PBQ** [P pbq_core_evidence_note, pbq_evidence_basis_note]:
- per concept and level, through mapped subitems only;
- every mapped subitem correct + sure = sure-correct;
- any mapped subitem wrong = a miss;
- omission-only and zero-score-task subitems are never positive [P FA-02].

**9.2 Version.**
- The record names the version shown (`content_fingerprint`, content keys plus input order) [ENG MODES8-01, CYC10-06].
- Review-metadata changes are not version changes.
- Older fingerprint forms identify the current version only for PBQs without order-sensitive input [ENG §22]. This is a documented,
  fail-closed residual (MODES8-01 leftover).

**9.3 Integrity.**
- [NEW] A new record stores the learner's `responses`. Its scores and `item_results` must equal `pbq.grade(version shown,
  responses)`; any difference is `inconsistent_record`.
- A legacy record without responses must pass the invariant validator (`pbq_score_problem`, ENG CYC9-03/CYC10-04), plus
  recomputation of every task score that `item_results` fully determine.
- Legacy records are reported as `legacy_derived`.
- [owner Q7] The PBQ's ORIGINAL RESPONSE RECORD (its native PBQ attempt row, mocks included: `mode` mock_exam, attempt id
  `mock-<started>-<pbq>`) is the single authoritative regrading source. A mock record's PBQ points are DERIVED from it: they
  must equal it, else the mock is rejected (`item_inconsistent_record`); a mock PBQ answered without a native row is
  unverifiable (`item_pbq_unverifiable`) and its points give no first attempt (the item stays an exposure). The
  first-attempt tie-break that preferred the reconstructed mock record is gone.

**9.4 Grading-rule or content revisions.**
- A revision row with `invalidates_prior_evidence: true` makes earlier versions exposure only [P].
- Round 14 (A2): a record on an older version is graded with the current key ONLY along a documented path of revision rows
  from that version to the current one whose every edge is non-invalidating AND key-preserving (§18.1); a record on a
  version whose key is unknown is `superseded_version` (a status), never `inconsistent_record`.
- A PBQ changed during a mock sitting is excluded from that mock's maximum and records nothing (ENG MODES8-02).

**9.5 The PBQ dimension** (`_pbq_level`) follows the same first-attempt and revealed-repeat rules [ENG CDX0-02].

## 10. Readiness and mocks

**10.1 Readiness** is EXPERIMENTAL and never claims exam readiness. The best verdict is `bank_targets_met_external_criteria_not_verified` [RD, RM-07].

**10.2 First attempts** for every readiness gate are `use=first_attempt` (§4–§5) within the 60-day window [RD RM-03]. The
tracker and planner show the same accounting [ENG CYC10-01].

**10.3 A mock qualifies only if:**
- ≥ 90 validated items, each item status-valid for the version shown at the sitting start [ENG CDX0-07, CDX5-01];
- no repeats;
- scores consistent;
- answer times inside the sitting;
- timed;
- ≤ 20 % of MCQs seen in the previous 14 days and ≥ 72 never-seen ("fresh") MCQs, where "seen" includes unit-mate reveals (§5.3)
  and any other-mode exposure during the sitting;
- not majority-guess;
- within 30 days [RD].

**10.4 Gate rules.** Mock and readiness gates use the same "previous non-own exposure" as mastery (§4.4) [NEW].

**10.5 "Supported concept"** (readiness gate `independent_concepts`, tracker, planner, progress) is the learning-state measure:
- ≥ 2 units sure-correct within 30 days, ≥ 1 day apart, eligible under the evidence verdict.
- [owner Q3] Each item's support state is its LATEST ACCEPTED evidence answer (verdict eligible): sure-correct gives its own
  time; an accepted miss clears it; every rejected or non-evidence answer (revealed repeat, invalid, status-blocked) is
  ignored. It never depends on the review schedule (no due-date inheritance; CYC12-05).
- It is NOT mastery "demonstrated". Displays must not present one as the other [NEW naming rule; current definitions:
  learning.py:160–176 and mastery.py:420–440].

## 11. Persistence and historical integrity

**11.1 Append-only.**
- History, PBQ history, mock history and the exposure ledger are append-only, written under the shared lock, idempotent per
  attempt_id / exposure_id [ENG].
- Nothing derived (levels, verdicts) is stored [AP "How existing histories are reinterpreted"].

**11.2 Recalculation.**
- Every read recomputes from the full history.
- Policy, revision or family changes reinterpret old rows without migration [AP; STD].
- A recalculation is never treated as new learning [STD].

**11.3 Time invariance** [NEW; property-tested]: the verdict of a recorded answer must not change as `now` advances. The only
exceptions are new revisions, family changes and mastery ageing (at_risk after 45 d).

**11.4 Malformed files** fail closed: the evidence context is not built and pages show the error [ENG CDX4-02, CYC7-04].
Malformed ROWS inside a well-formed file are quarantined (§2.0); no row shape may crash a consumer (a handled
`HistoryFormatError` at worst; property P1).

**11.5 Learner progress files** are never modified by evidence code. New provenance fields are additive; legacy rows remain
readable with the inference rules of §1.3.

---

## 12. PENDING OWNER DECISION — B-27 / MODES10-01: which mate answers may use the family own-answer exemption?

**Status 2026-11-11:** STILL PENDING (owner: "no permanent A/B/C/E"). The owner's Q4 decision bounds which SHOWINGS of a
qualifying answer are exempt (§5.4); rule A stays installed for which ANSWERS qualify. Re-measured under the corrected system:
`round13-b27-measurements.md`.

**Question.** A unit-mate's sure-correct answer exempts its own showings from revealing the unit to siblings (§5.4). Must that mate
answer itself be untainted by an earlier reveal?

**Current authorised behaviour** (until the owner rules):
- the mate answer must be status-valid, sure and re-derived correct (evidence.py:577–591, round 10);
- it may itself be a revealed repeat.

**Evidence.**

- **Reviewer (MODES10-01, real Adaptive page, objective 2.1, 14 d × 15 answers):**
  - a family-transferring memoriser got 18 in-gap acceptances in 210 answers;
  - one demonstrated pair (2.1-C09 application) exists only through them;
  - a stricter rule, "the mate answer must itself be evidence", blocks 19 of 121 accepted honest answers (memoriser 14 of 55).
- **This investigation (p2, page-shaped timelines, family FAM-D235-0004):**

  | Timeline | current | strict ("mate answer is evidence") | key-honest (below) |
  |---|---|---|---|
  | T1 guess A d0 → sure B d6 → sure C d7.5 (MODES10-01) | C accepted | C blocked | C blocked |
  | T2 guess A d0 → sure A d6 → sure C d7.5 (same-item laundering, new) | C accepted | C blocked | C blocked |
  | T3 honest: sure A d0 → sure A d2 (re-served) → sure B d3 | B accepted | **B blocked** | B accepted |
  | T4 honest: sure A d0 → sure B 2 min later | accepted | accepted | accepted |
  | T5 honest recovery: guess A d0 → sure B d8 → sure C d9 | accepted | accepted | accepted |
  | T6 control: sure A → unsure-correct B d1 → sure C d2 | blocked | blocked | blocked |

- **Measured on the validity tool's own Adaptive runs** (p3: the tool's learners and page rows, the three rules evaluated over the
  same history). Corrected probe, objective 2.1, 14 days:

  | Learner | Answers | Sure-correct | Accepted: current | strict | key-honest |
  |---|---|---|---|---|---|
  | transfer (honest) | 840 | 840 | 203 | 150 (53 blocked) | 203 (0 blocked) |
  | familiar | 455 | 363 | 0 | 0 | 0 |
  | memorizer | 484 | 363 | 0 | 0 | 0 |

  - Key-honest costs the honest learner nothing here. Strict blocks 26 % of its accepted answers. That is consistent with the
    reviewer's 19/121.
  - The tool's familiar and memoriser learners earn no credit under any rule. So this run cannot show the chain-closing benefit;
    that rests on T1/T2 and the reviewer's page run.
  - The two runs meant for 3.3 actually re-ran 2.1, because the probe wrapper did not forward the objective. Their output is
    identical, so the result is deterministic. Objective 3.3 is not measured.

  Earlier, superseded note:
  - A first run measured 2.1 transfer: 840 sure-correct answers, 203 accepted under current, 150 under strict, 165 under
    key-honest.
  - That run used a probe implementation whose memoisation was not well-founded: a partial list was cached while it was being
    re-entered. Its key-honest count is unreliable and is NOT cited as evidence.
  - The corrected probe (`scratchpad/arch/probes/rules.py`: one chronological pass per unit) reproduces T1–T6 above. Its
    simulation re-run had not finished when this document was written.
  - Treat the honest cost of C as UNMEASURED until the side-by-side run below is done.

**Alternatives.**

- **(A) Keep the current rule.**
  - It preserves all honest credit.
  - It leaves T1 and T2 open: non-conservative credit in the primary mode and in readiness first attempts.
- **(B) Strict:** the mate answer must itself be evidence (`use=evidence`).
  - It closes T1 and T2.
  - It blocks honest answers whenever an item was re-served within 7 days before a sibling (T3). This is the reviewer's 19/121.
- **(C) Key-honest (recommended interim).** A mate answer qualifies when it is status-valid, sure and re-derived correct AND every
  non-own exposure of its unit in the 7 days before it belongs to an EARLIER key-honest answer.
  - The definition is recursive over time, so it is well-founded.
  - Same-item re-answers of a key the learner established honestly still qualify (T3 accepted).
  - Any chain that starts from a guess, a miss, an unsure answer, a mock or ledger showing, or an unowned reveal does not (T1 and T2
    blocked).
  - It is the narrowest rule found that closes the demonstrated invalid chains without blocking the honest timelines.
- **(D) Accept the chain as a documented C9-type limitation.** The validity report must then say so. It must also be re-measured
  with a family-transferring memoriser and an in-gap-acceptance metric.

**Trade-offs.**
- C costs one per-unit chronological pass. That is the same pass the investigation's C3 introduces anyway.
- C treats a memoriser's correct guess-free re-answer after an honest first answer as honest. That cannot be told apart from
  retrieval; it is the C9 question.
- B is the most conservative option and the simplest to state.

**How to measure:**
- run old and new rules side by side on page-written histories (production writers, controlled clock) for every validity learner
  and the six adaptive objectives;
- report accepted sure-correct answers per learner, the honest answers blocked, and the memoriser in-gap acceptances;
- C passes if the honest learners lose 0 accepted answers (beyond orphan or unsure cases already blocked) and the memoriser in-gap
  acceptances = 0.

**Recommendation:** C as the interim rule. Keep A only until C is implemented and measured. Then the owner rules between B and C.

## 13. PENDING OWNER DECISION — C9: do keys remembered ≥ 7 days count as delayed retrieval?

**13.1 Labels (owner, 2026-11-11; no policy change).** The seven-day rule is unchanged. Reports distinguish (evidence.
`evidence_kind`): `new_independent_evidence` (an accepted answer to an item with no earlier non-own showing of that item),
`delayed_retrieval_of_known_item` (an accepted answer to a known item >= 7 d after its previous non-own showing: counted
under the seven-day rule, C9 PENDING), `spaced_review_practice` (a repeat of a known item inside the gap: never evidence;
`spaced_review_practice_miss` for a counted miss on one), and `not_evidence`. Labels never change a mastery outcome.

**Current authorised behaviour:**
- yes [P demonstrated_spacing_allows_delayed_retrieval, CX-2];
- a same-item sure-correct re-answer ≥ 7 d after that item's previous non-own exposure is fresh spaced evidence and is not a
  revealed repeat.

**Evidence.**
- Validity report C9 PARTIAL:
  - scripted memorizer_long: 2,344 pairs promoted;
  - adaptive memorizer 0, but CYC11-01 shows that 0 is a sampling artefact. The tool re-serves at answer + 7 d, 1 s inside reveal
    + 7 d: `gap_lt7d revealed_repeat 196` with page rows vs `gap_ge7d None 40` without.
- Cycle 11 boundary probe: memoriser promoted at reveal + 7 d + 2 s.
- Validity report: random 'sure' guesser 134 lucky pairs (L-2).

**Alternatives:**
- **(A) Keep it.** Honest learners whose first two answers were < 12 h apart can repair spacing. Memorisers of a key for ≥ 7 d are
  promoted.
- **(B) Remove same-item delayed marks for spacing.** Spacing must come from two different units. Retention still uses same-item
  re-answers. This is more conservative; the CX-2 exhaustion problem (rescue guard) returns for concepts with exactly 2 units.
- **(C) Require a different unit for the second mark, but allow same-item delayed answers to clear at_risk** (already FR-01).
- **(D) Lengthen the delayed threshold** (e.g. 14 d). This is a new threshold and needs owner approval.

**Trade-off:** the engine cannot tell long-term key memory from retrieval. Any same-item allowance credits both.

**Recommendation:** decide after CYC11-01 is fixed, because today's numbers understate both sides. Re-measure the adaptive
memoriser with production-writer histories and boundary-agnostic scheduling. If memoriser promotions are material, prefer B for
dimensions with ≥ 3 units and A only where the bank has exactly 2.

## 14. PENDING OWNER DECISION — C2: no accuracy-ratio rule

**Current authorised behaviour:**
- no ratio [P];
- misses BEFORE two spaced fresh successes are cleared (FR-01), so a mixed learner can be promoted;
- misses after the evidence, or a missed latest answer, block it.

**Evidence.** Validity report C2 PARTIAL:
- T2c demonstrated;
- the scripted 50 %-sure learner has 593 pairs demonstrated (intended 586/2314);
- T2a emerging, T2b at_risk, T2d emerging.

**Alternatives:**
- **(A) Keep it.** "Demonstrated" means two spaced independent confident successes, not consistency.
- **(B) Add a ratio** (e.g. ≥ 70 % of eligible confident answers in the dimension correct, over the last N). This is a new threshold.
- **(C) Report a consistency indicator next to the level without gating.**

**Trade-off:** a ratio penalises early learning and gives little extra signal when the bank has 2–3 units per dimension.

**Recommendation:** C. It is no threshold change, and it makes mixed evidence visible. The owner may still choose B.

## 15. PENDING OWNER DECISION — extending the Option B tie-break to Domains 2/3/5

**Current authorised behaviour** [OD resume-checkpoint 2026-11-09]:
- Option B (one fresh full-text tie-break; a link is removed only when two independent reviewers give substantive pair-specific
  reasons) is authorised for the 67 D1/D4 disputed links only. It removed 53 and retained 14;
- in D2/3/5 every GROUPED/GROUPED_AMBIGUOUS link stays binding, and families are not cut for size [STD].

**Evidence** (g-rb-235-final-assessment §6, v4 edges):
- 207 D2/3/5 concept levels are below 2 units:
  - 132 caused only by AMBIGUOUS links;
  - 43 only by the 105 low-confidence or unadjudicated links;
  - 75 even with SAME edges alone.
- Over-grouping errs toward no credit. It is not an integrity risk.

**Alternatives:**
- **(A) No extension.** Write gap items for the affected levels (the remedy already in progress).
- **(B) Extend Option B to the 105 low-confidence or unadjudicated links**, starting with the 43 levels that hang only on them.
- **(C) Extend Option B to all AMBIGUOUS bridges of the large or chained families.**

**Trade-off.**
- B and C restore eligibility, never mastery [STD "Independence ≠ mastery"].
- The risk is false-independent errors, which the D2/3/5 residual screen found at a non-zero rate (1 SAME in the 80-pair random
  stratum).

**Recommendation:** B, bounded exactly like D1/D4. It needs owner approval. A remains the default.


## 16. Decision log

| Date | Decision (verbatim source: docs/completion/resume-checkpoint.md "OWNER DECISIONS — 2026-11-11") | Encoded in |
|---|---|---|
| 2026-11-11 | Q1 full validation of production records; unsupported / malformed / imported records fail safely, deterministically, never grant unsupported credit, never silently trusted | §2.0, §7.4, §11.4 |
| 2026-11-11 | Q2 invalid records never change the review schedule | §2.0, §6.4 |
| 2026-11-11 | Q3 mastery-support evidence separate from review scheduling | §6.4, §10.5 |
| 2026-11-11 | Q4 own-answer reveal exemption: same sitting, the specific answer; reopening old results never renews it | §5.4 |
| 2026-11-11 | Q5 stored answer authoritative; contradictory outcome or provenance fields rejected | §2 |
| 2026-11-11 | Q6 legacy reveals own only with exact answer ownership; compatibility measured | §7.3, round13-compatibility.md |
| 2026-11-11 | Q7 the PBQ's original response record is the authoritative regrading source, mocks included | §9.3 |
| 2026-11-11 | Q8 findings classified by reachability x impact; crashes, corruption, unsupported credit never dismissed | §7.4 |
| 2026-11-11 | Q9 revision-integrity tests for content changes | §17 |
| 2026-11-11 | a stored "incorrect" whose answer is the key is REJECTED (no credit, no penalty; raw kept) | §2.0 |
| 2026-11-11 | B-27/B-28 not decided; C2, C9, Option B pending; C9 labels only | §12-§15, §13.1 |
| 2026-11-11 | Investigation #3 OQ-3 (coordinator): round 14 = Stage A + Stage B together | §18 |
| 2026-11-11 | OQ-2 (coordinator, consequence of Q1/Q2, reversible): progress / tracker practice figures exclude rejected records; the rejected count is reported apart | §18.3 |
| 2026-11-11 | **OQ-1 owner decision 2026-11-11**: a VALID answer on a superseded question version MAY influence the review schedule as historical practice evidence; it must NOT grant mastery credit for the current version; it is NEVER regraded against the current version's key; its version (fingerprint), answer and historical outcome are kept exactly as stored; a historical record that cannot be validated reliably (version unknown or outside the version graph; an outcome contradicting that version's own key where the key is recoverable; any other failed validity layer) is excluded from BOTH scheduling and mastery. Implemented directly (no switch) | §18.1 |

## 17. Revision integrity (owner Q9)

Round 14 (A2, CYC13-05) replaces "a row NAMING the old fingerprint" with "a documented TRANSITION" (§18.1): naming a version
waives nothing.

A committed baseline (`src/security_plus_engine/data/content_baseline.json`, generated by `tools/content_baseline.py`)
holds, per MCQ and PBQ, the graded fingerprint (`content_fingerprint` / `pbq_fingerprint`) and a display fingerprint (every
learner-visible field: for MCQs the explanations too). `evidence.revision_integrity(baseline, questions, pbqs, revisions)`
reports every item whose current fingerprints differ from the baseline without a revision row of THAT item naming the old
fingerprint (`previous_fingerprint` / `invalidated_fingerprints`, or `previous_display_fingerprint` for a display-only
change). The test `RevisionIntegrityTests` fails on any unrecorded change. A graded change always voids evidence on the old
version (`unverified_version` unless a revision row names it; `superseded_version` when the row invalidates it). A display-only
change does not alter how an answer was graded, so it must be recorded but does not void evidence. After recording a revision,
the baseline is regenerated.

## 18. Round 14: one ingest step, the version graph and writer-declared reveal kinds (investigation #3 §9)

**18.1 The revision model is a version graph (A2; R3-7, CYC13-05, MODES12-03).** Per item the nodes are graded fingerprints;
every revision row is an edge `previous_fingerprint -> fingerprint_after`. An edge is GRADABLE only when
`invalidates_prior_evidence` is false AND `key_preserved` is true (recorded on every row from the revision's own batch
before/after content by `tools/revision_key_preserved.py` / `tools/seed_content_revisions.py`; a row without it is "not
preserved"). Display-only rows are edges `previous_display_fingerprint -> display_fingerprint_after`.
`evidence.version_class(revisions, item, fp, current, time)` classifies the version a record answered:
- `current`: the current version; graded with the current key;
- `gradable`: a documented path of gradable edges leads to the current version; graded with the current key;
- `superseded`: an invalidating row lists fp, or every documented path crosses an invalidating or key-moving edge. The record
  is `superseded_version`, a STATUS (OQ-1 owner decision): historical practice that shapes the review schedule by its stored
  outcome, never mastery credit, never graded with the current key. Its outcome is checked against fp's OWN key when the
  ledger recovers it (`evidence.version_key`: `previous_key_index` / `key_index_after`, recorded on every row from the
  revision's batch content); a contradiction rejects it (`inconsistent_record`). When fp's key is not recoverable only the
  types are checked and the record is kept exactly as stored;
- `unknown`: no documented path and no invalidation, or a version outside the graph: `unverified_version` (rejected: neither
  schedule nor mastery). The round-13 time model for an unidentified fingerprint dated before an invalidating revision is
  gone (OQ-1: an unknown version is never assumed).
A legacy record WITHOUT a fingerprint is placed by time (`evidence.answered_fingerprint`): it answered the version current
at its time, the `previous_fingerprint` of the earliest revision after it (the current version when there is none), and is
then classified as above.
Integrity (owner Q9, §17): the baseline version must reach the current one by a chain of rows (graded, and for a display-only
change a display chain); a row merely naming the baseline waives nothing. `tools/content_baseline.py` refuses to write while its
check fails. Tests: `test_round14.SupersededVersionTests` (honest old-version answers scheduled with no current credit;
invalid ones excluded from both; key-preserving vs invalidating vs key-moving edges, chains, an unrecorded edit after an old
row) and `VersionGraphIntegrityTests` (display-only vs graded transitions, every revised item).

**18.2 Reveal kinds are declared by the writer (A3; R3-8, MODES12-02).** Every ledger reveal row carries `reveal_kind`:
`immediate` (an answer's own feedback: Adaptive Session, Adaptive Quiz, Spaced Review, PBQ Practice, Sequential, knowledge
check, a fixed form's immediate feedback, CLI quiz / PBQ / Adaptive), `results` (a results / review page) or `mock_review`. Legacy
rows (no field) are classified through the CLOSED table `evidence.LEDGER_CONTEXTS` of every context a production writer has
written; an unknown context, an unknown declared kind, or a declared kind that contradicts the table has NO kind (fail closed:
a plain unowned showing, never an exemption). `tests/test_round14.RevealKindTableTests` checks the table against every writer
and that every production reveal call declares its kind. No semantics hang on a context-name prefix or suffix.

**18.3 One ingest step (B1-B3; R3-1, R3-2, R3-3).** `evidence.accept_rows` runs every record-level layer once, inside
`build_context` / `consumer_context`:
- L1 the closed schema (`conforming`; a new row `field_types` types every field a writer writes; without an item only the
  item-free rows run);
- L2 time (`time_problem`: no aware timestamp, invalid `shown_at`);
- L3 identity: records of one type are GROUPED by attempt id OR (item, instant), transitively; a group with two payloads
  rejects every member, in any order; exact copies collapse;
- L4 links: the facts of one showing are grouped (`Exposures.add_meta`); two different fact sets leave it unowned in either
  order (also across merged maps);
- L5 mock checks: `evidence.mock_pbq_problems` over the ACCEPTED native PBQ rows, with the scorer's own derivation
  `mock_exam.pbq_points` (A1).
Consumers read `accepted_study` / `accepted_pbq` (de-duplicated, canonical time-then-payload order) and the exposures built from
them; a rejected record is a bare showing (tag `("rejected",)`: owns nothing, nobody's own showing) and stays in
`EvidenceContext.rejected` for diagnostics. A record no rule can read is `malformed_field`, never a crash. `learning.conforming_rows`
is gone: the review schedule, due queues, progress, tracker, study plan, Adaptive selection reads, PBQ and mock readiness and
the own-reveal sitting logic all read accepted records. Practice figures (progress, tracker) exclude rejected records and the
rejected count is reported apart (OQ-2). Neutrality: for any history H, every registered consumer gives the same output on H
as on accepted(H) plus bare showings of rejected(H), apart from the registered diagnostic paths
(`tests/round14_support.DIAGNOSTIC_PATHS`).

**18.4 Mechanical guards (B4).** No `attempt_verdict(` call outside `evidence.py` (consumers use `EvidenceContext.verdict` /
`judge`); consumers read only record fields the schema types (`evidence.RECORD_FIELDS`); every rejection / blocker rule has a
named rejection test and a named honest-acceptance test (`test_round14.RejectionRuleRegistryTests`).
