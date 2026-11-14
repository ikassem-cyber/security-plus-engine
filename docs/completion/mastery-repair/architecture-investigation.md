# Mastery-evidence subsystem: architecture investigation (2026-11-10)

Author: an independent Claude architect (AI agent; not SME or human verification). This is a read-only investigation. No source, test
or data file was changed. `data/user/` was not read. All probes ran from a fresh `mktemp -d` cwd with a fresh `SPE_DATA_DIR`,
`PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`. Probe scripts are in the session scratchpad (`scratchpad/arch/probes/`). They are
not committed. Each run ended with `[cwd files: 0 data files: 0]`.

Companion document: `evidence-spec.md`, the intended-behaviour specification. It has the owner-decision sections.

Every root-cause claim below is labelled **CONFIRMED** (probe output or file:line evidence) or **HYPOTHESIS** (with what would
confirm or refute it). Line numbers refer to the working tree on 2026-11-10 (snapshot snap-c11 plus later uncommitted edits, if any).

## 1. Scope and method

**Read.**
- Code:
  - `evidence.py` (all of it) and `mastery.py` (all of it).
  - From `readiness.py`: `validated_attempts`, `mcq_evidence`, `pbq_evidence`, `mock_evidence`, `acronym_evidence` and `readiness`.
  - From `web_service.py`: the writers and context builders.
  - `reveal_gate.py`.
  - From `test_sessions.py`: the ledger rows, reveals and open showings.
  - `adaptive_session.py`: selection, `after_answer` and `after_pbq`.
  - `learning.learning_state`.
  - The consumer call sites in `planner.py`, `readiness_tracker.py`, `progress.py` and `coverage.py`.
  - `web_app.page_adaptive` and the reveal call sites.
  - `pbq.create_pbq_attempt`.
  - `history.create_attempt_record`.
  - The CLI writer in `main.py`.
- Simulation tool: `tools/mastery_validity_sim.py` (page_rows, adaptive_run, behaviour).
- Policy and decisions:
  - `data/mastery_policy_v1.json` (v7);
  - `data/scenario_families.json` (561 families, 1,421 members);
  - `docs/adaptive-policy.md`;
  - `docs/completion/independence/standard.md`.
- History, audits and register:
  - engine-notes §9–§22 and the codex ledger;
  - Codex cycle 9–11 results;
  - Claude MODES7, 7b (MODES8), 9 and 10 reviews;
  - `blocking-defects.md`;
  - the round 9/10 tests.

**Probes** (outputs quoted where used):

| Probe | What it does |
|---|---|
| p1_units | unit maps over the different question lists that consumers pass |
| p2_chains | six page-shaped timelines on family FAM-D235-0004 (Q0009/Q0023/Q0031, concept 2.1-C06) under three exemption rules |
| p3_sim_measure | those rules on the validity tool's own Adaptive runs. Objective 2.1, honest transfer learner: 203 accepted under current; key-honest blocks 0, strict blocks 53. The memoriser and familiar learners: 0 accepted under every rule (evidence-spec §12) |
| p4_open | re-check of CYC11-01, CYC11-05 and CYC11-06 on the current tree |
| p5_monotone | 300 random page-shaped family histories evaluated at four values of `now` |

## 2. Data-flow map

```
WRITERS (persisted)                                   READERS
---------------------------------------------------   ------------------------------------------------------------
study_history.json   web_service.record_attempt   ─┐   evidence.collect_exposures ──> Exposures (dict + .tagged
  (attempt_id, answer, correct, confidence,         │     + .tainted + .answers + .reveals + .expired_open)
   timestamp=write time, content_fingerprint=bank   │        │
   at write time; NO shown_at, NO session for most) │        ├─ evidence.build_context ─> EvidenceContext.verdict
  main.py:315 CLI quiz (no reveal row)              │        │      └─ attempt_verdict(use=status|evidence|first_attempt)
pbq_history.json     web_service.record_pbq_attempt │        │           ├─ _status_blocker / derived_correctness /
  (derived scores + item_results; NO responses)     │        │           │  pbq_score_problem / _concept_blocker
mock_exam_history    web_service.finish_mock        ├──>     │           ├─ same-item revealed repeat (tag-aware)
  (items, chosen, points, shown fp, pbq_inputs)     │        │           └─ _unit_mate_revealed ─ _valid_confident_answers
exposure_ledger.json evidence.record_exposures      │        │                                  └ _covered (timestamps)
  adaptive_open (owner_attempt_id)  ws:379          │        ├─ mastery.concept_mastery (verdict per row, THEN its own
  adaptive_unanswered (sitting)     ws:414, :391    │        │     untagged unit_seen for delayed spacing: mastery.py:739)
  reveal_<where> (sitting; attempt ref only inside  │        ├─ readiness.mcq_evidence / pbq_evidence / mock_evidence
     exposure_id)                   ts:163-196      │        │     (verdict + its own others()/previous_exposure code)
  mock_exam / archived rows (sitting) ev:1195       │        ├─ learning.learning_state (verdict only for strong rows)
sessions / sequential docs  test_sessions           │        ├─ planner, readiness_tracker, progress, coverage
  (open showings with owner_attempt_id) ts:1659   ──┘        └─ selection: spacing_holds, seen_ids, _rescue_guard
```

Notes:
- Ownership is never written as a relation. It is inferred at read time from optional row fields:
  - `evidence._row_tag` (evidence.py:1065–1076) turns `owner_attempt_id` into ("open", id), `attempt_id` into ("attempt", id) and
    `sitting` into ("sitting", s);
  - `own_tags` (evidence.py:348–363) derives the attempt's own tags from its `attempt_id`, `sitting`, `mode` and `shown_at`;
  - "reveal" is a `context` prefix test (`startswith("reveal_") and "mock" not in context`, evidence.py:1142).
- `now` enters every reader. It drops future rows, sets `invalid_shown_time` and `future`, sets `expired_open` (selection only) and
  drives mastery ageing (`at_risk_after_days`).

## 3. Path inventory

Legend: **shared** = goes through `attempt_verdict` / `EvidenceContext.verdict` for the rule; **re-impl** = codes the rule
(or a variant) itself.

### 3.1 Writers (create or modify evidence or exposure)

| Path | file:line | Writes | Provenance recorded | Shared? |
|---|---|---|---|---|
| Study answer (web) | web_service.py:68–93 | study row | attempt_id, interface, extras (session_id only when the caller passes it), content_fingerprint from the bank at WRITE time; no shown_at | n/a (writer) |
| Study answer (CLI quiz) | main.py:315–327 | study row | attempt_id, interface=cli; the key is printed (main.py:333–335) with NO reveal row | n/a |
| CLI adaptive | exam_cli.py:441 | via ws.record_attempt | as web | n/a |
| Adaptive showing | web_service.py:379–388 | ledger `adaptive_open` | owner_attempt_id, session in exposure_id string only; no fingerprint | n/a |
| Adaptive unanswered / orphan close | web_service.py:414–421, 391–411 | ledger `adaptive_unanswered` | sitting=session; owner only inside exposure_id | n/a |
| Reveal gate (all MCQ/PBQ feedback) | reveal_gate.py:120–211 → test_sessions.py:163–196 | ledger `reveal_<where>` | sitting; the attempt reference (`ref`) ONLY inside exposure_id; no attempt_id field, no fingerprint | n/a |
| Session answers | test_sessions.py:985–1100 → ws.record_attempt / record_pbq_attempt | study / PBQ row | item attempt_id from the session plan | n/a |
| Session open / end / reveal rows | test_sessions.py:819–905, 180–184, 1659 | ledger, pending_exposures | owner_attempt_id, sitting | n/a |
| Sequential | test_sessions.py:1445–1560 | study row, drop rows | attempt_id | n/a |
| PBQ practice | web_service.py:320–344, pbq.py:744–760 | PBQ row | attempt_id, content_fingerprint (shown), shown_at for mocks; derived scores and item_results, NO learner responses | n/a |
| Mock progress | web_service.py:355–376, evidence.py:1195–1217 | ledger `mock_exam` rows | sitting; exposure_id | n/a |
| Mock submit | web_app.py:996–1000, mock_exam.py:247 | mock record; PBQ rows | shown fingerprints per item; pbq_inputs (responses) | n/a |
| Adaptive judged record (not persisted) | adaptive_session.py:353–360 | in-memory record stamped with the page's `_now()` | attempt_id since round 10 | n/a |

### 3.2 Consumers

| Consumer | file:line | Rule source | Notes |
|---|---|---|---|
| Mastery MCQ rows | mastery.py:744–756 | shared (`use=evidence`, units) | |
| Mastery delayed-retrieval spacing | mastery.py:324–343, 739–742, 831 | **re-impl** (untagged `unit_seen`, own `_previous_exposure`) | CYC11-01 |
| Mastery `revealed_repeat_rule` | mastery.py:299–321 | **re-impl, dead code** (no caller; grep over src/tools/tests) | |
| Mastery at_risk clearing (FR-01) | mastery.py:443–465 | mastery-only rule (same-question miss gap) | intended |
| Mastery PBQ dimension / subitem / core | mastery.py:786–817, 878–961 | shared (status + evidence with `positive=`) | `unknown="no_review_info"` at :795 but not at :892/:932 |
| Spacing holds | mastery.py:1030–1090 | shared verdict for eligibility; **re-impl** "seen" (seen_ids + raw history ids) | uses the stored `correct` as a pre-filter (:1058) |
| filter_spacing_holds | mastery.py:1093–1119 | as above | |
| Adaptive rescue guard | adaptive_session.py:114–165 | **re-impl** (untagged last-showing map) | selection only |
| Adaptive recent-performance context | adaptive_session.py:373–378 | shared `use=status`, but stored `correct` | selection only |
| after_pbq hold | adaptive_session.py:493 | shared hold but **no exposures passed** | ledger/mock showings missing |
| Readiness validated_attempts | readiness.py:113–128 | shared | accepts the blocker "future" (:128) |
| Readiness mcq_evidence | readiness.py:139–239 | shared (`first_attempt`, units); `repeated_after_gap` **re-impl** untagged (:189) | |
| Readiness pbq_evidence | readiness.py:306–356 | shared (`first_attempt`, `shown_at`) | |
| Readiness mock_evidence | readiness.py:395–600 | shared status per item; freshness **re-impl** (`others()` own-sitting tag, then `_unit_mate_revealed` private call) | |
| Readiness acronym_evidence | readiness.py:607–673 | shared (evidence, window) | |
| learning_state ("supported") | learning.py:84–177 | shared `context.ok`, but **only for strong rows** (:138–146); own spread rule (≥ 1 day, 30-day window, :160–176) | CYC11-06; a second "supported" definition |
| Progress report | progress.py:84 | via learning_state | |
| Coverage item_status | coverage.py:176–180 | via learning_state | |
| Tracker accounting | readiness_tracker.py:279–318, 536 | shared (evidence / status / first_attempt) | |
| Planner | planner.py:169–235, 611 | shared via progress, readiness and mastery; PBQ pick `use=status` (:231) | |
| study_plan | study_plan.py:45, 59 | shared status | |
| mastery_v2 (inactive preview) | mastery_v2.py:59–198 | shared | |
| Validity simulation | tools/mastery_validity_sim.py:152–175, 472–507 | **hand-built page rows** (not production writers) | see RC-7 |

**Summary.** Eligibility proper ("is this row evidence?") is shared almost everywhere. That repair (CDX0–CDX3) worked. The
recurring defects live in three places:
- the code that decides which earlier showings are excused (`own_tags`, `_covered`, `_valid_confident_answers`);
- consumers that re-ask "what was the previous exposure?" without that code (mastery spacing, readiness repeat bucket, mock
  freshness, selection);
- record validity that is enforced only on the positive branch.

## 4. Conflicting-rule findings

| # | Rule | Version A | Version B | Evidence |
|---|---|---|---|---|
| X1 | "previous exposure" for the 7-day gap | verdict: tag-aware, the own showing is excluded (evidence.py:541–544) | mastery delayed-retrieval marks: untagged unit map, the own showing counts (mastery.py:340, 739–742) | p4: `CYC11-01 reveal_only [None, None, None] advanced demonstrated` / `page_shaped [None, None, None] advanced emerging` |
| X2 | same | verdict | readiness `repeated_after_gap` (readiness.py:189, untagged `previous_exposure`) | code (report bucket only) |
| X3 | the family rule is "the same rule per unit" (evidence.py:545) | same-item: the LATEST showing counts, no exemption (evidence.py:541–544) | unit: showings belonging to a status-valid sure-correct mate answer are exempt, even when that answer is itself a revealed repeat (evidence.py:577–591) | p2 T1 and T2: `current (None, None)` (accepted) where the same-item analogue is blocked |
| X4 | record validity: unknown version | positive claim blocked (`unverified_version`) | negative claim accepted as evidence (evidence.py:403–404) | p4: `unknown_fp last verdict None ... mastery at_risk` |
| X5 | a blocked answer leaves earlier evidence untouched | mastery / readiness (blocked row skipped, mastery.py:753–755) | learning_state: a blocked MISS overwrites `strong_at` (learning.py:138–157) | p4: `superseded_fp ... mastery demonstrated \| learning_state learning 1` (clean: `supported 2`) |
| X6 | "concept supported / demonstrated" | mastery: 2 units, first sure-correct ≥ 12 h apart, at_risk after 45 d | learning_state: 2 units, ≥ 1 day spread, 30-day window (learning.py:160–176), used by the readiness gate `independent_concepts`, the tracker and the planner | code; documented separately as "policy v1 support"; the spec must name which display uses which |
| X7 | first PBQ attempt | readiness `use=first_attempt` (readiness.py:337) | planner `use=status` (planner.py:231); mastery takes the first status-valid attempt, then `use=evidence` (mastery.py:795–811) | code; the planner is advisory |
| X8 | which exposures a hold sees | adaptive start / after_answer pass the ledger + mocks | after_pbq passes none (adaptive_session.py:493) | code; selection only |
| X9 | PBQ version identity | content fingerprint with key order (evidence.py:169–182) | older order-blind forms accepted for 71 PBQs, refused for 6 rule-table PBQs (evidence.py:215–224) | code; Codex: `rule_legacy_accepted 0, nonrule_legacy_accepted 142` |

## 5. Root causes

### RC-1 CONFIRMED: the family own-answer exemption is an unspecified, implementer-invented special case. Seven findings sit in it.

- **The policy says the opposite.**
  - `docs/adaptive-policy.md:46` (FA-03): "Every exposure … is treated as revealing the key."
  - The independence standard's gate test 4 (standard.md, "Independence ≠ mastery"): "previously exposed answers are not fresh
    independent evidence".
- **Where the exemption came from.** It was introduced in round 9 (engine-notes §21, MV-01) "to keep honest progression".
  No owner decision authorises it. Nothing defines what makes an exempt answer "valid".
- **Each round redefined it in terms of row shapes:**
  - round 9: the stored claim;
  - round 10: a status verdict plus the timestamp adjacency of reveal rows (`_covered`).
- **Findings caused by it:**
  - MODES9-02 / CYC10-03: reveal rows were not covered;
  - CYC10-05: the stored claim was trusted;
  - CYC10-01: wired to one verdict use only;
  - CYC11-03: reveal adjacency has no provenance;
  - MODES10-01: the exempt answer was itself a revealed repeat;
  - U1 below: a same-item memorised answer launders the key.
- **Evidence:** p2 T1 and T2 accepted (`(None, None)`) under the current rule; the code at evidence.py:577–640.

### RC-2 CONFIRMED: provenance is discarded at write time and re-inferred at read time.

- The writers know which attempt a showing or reveal belongs to:
  - web_app.py:460, :631, :825 and :1844 pass `ref=attempt_id`;
  - test_sessions.py:194–196 puts it only into the `exposure_id` string.
- The reader infers ownership instead:
  - from optional fields (`_row_tag`, `own_tags`);
  - from timestamps (`_covered`: "the most recent preceding non-reveal event").
- Nothing checks that an owner id belongs to the same item, session or a unique answer. `unique_attempts` de-duplicates by
  (item, timestamp) and ignores conflicting attempt ids (evidence.py:663–679).
- Findings: CYC11-02 (forged or reused ids), CYC11-03 (unrelated reveals inherit an exemption), MODES9-02 / CYC10-03.

### RC-3 CONFIRMED: one concept ("the latest earlier exposure that is not this attempt's own") is coded in at least six places with different exclusion semantics.

- The places: the verdict, mastery delayed spacing, readiness `repeated_after_gap`, mock `others()`, `seen_ids`, and the adaptive
  rescue guard. See X1, X2 and X8.
- A fix to one never reaches the others. When round 8 added owner-tagged showings (MODES7-03), only the verdict learned the new
  tag. Mastery's spacing code kept treating the own showing as prior (CYC11-01).
- Dead duplicate: `mastery.revealed_repeat_rule` (mastery.py:306).

### RC-4 CONFIRMED: record validity is enforced only where it blocks false CREDIT. The checks are spread over modules.

- `derived_correctness` blocks an unknown version only when `stored` is True (evidence.py:403–404).
- `learning_state` validates only strong rows (learning.py:138–146).
- `validated_attempts` accepts the blocker "future" (readiness.py:128).
- The audits measured false promotion. The policy note "misses always count" (FA-03) was read as "misses need no validation".
- Findings: CYC11-05, CYC11-06, and earlier CYC9-04. Probe p4 confirms both open ones.

### RC-5 CONFIRMED: PBQ records store derived outputs, not the learner's input.

- So integrity must be proven by enumerating invariants.
- `pbq.create_pbq_attempt` (pbq.py:752–760) stores score, max, fraction, task_scores and item_results, but no `responses`.
- Mock records do keep `pbq_inputs` (reveal_gate.py:196–207).
- The MCQ class was closed in round 7 by re-deriving correctness from the stored answer (CYC7-02). The PBQ class cannot be closed
  that way. Each round adds invariants:
  - CYC9-03: ranges and sums;
  - CYC10-04: full-score equivalences;
  - CYC11-04: the next gap, contradictory partial scores.

### RC-6 CONFIRMED: selection semantics and evidence semantics share one tag.

- An `("open", owner)` tag means both "not yet spent for selection" and "this attempt's own showing".
- The MODES8-04 repair (round 9) rewrote the tag after 12 h to mark it spent. That silently revoked the evidence exemption of
  every answered Adaptive item (MODES9-01 / CYC10-02, high).
- Round 10 split the two meanings (`expired_open`, evidence.py:1144–1145). That split works (p5 below).

### RC-7 CONFIRMED: simulation histories are hand-built approximations of page writes, and the metrics are too coarse to see accepted contaminated evidence.

- **What the hand-built rows do differently:**
  - `page_rows` and `adaptive_run` (mastery_validity_sim.py:152–175, 488–507) write the reveal at answer + 1 s;
  - one constant sitting "S" serves every session;
  - the adaptive answer is persisted with the timestamp `after_answer` judged. The real page re-stamps it in `record_attempt`
    (web_service.py:87 → history.py:165).
  - No `adaptive_unanswered` or orphan rows are written.
- **What the metrics miss:**
  - The "familiar" learner IS a family-transferring memoriser (`behaviour`, :436–460).
  - But the report counts demonstrated-dimension promotions, not accepted in-gap evidence rows.
  - So the 18 in-gap acceptances MODES10-01 found on 2.1 (one demonstrated pair) were invisible.
- **Effects:**
  - The CYC11-01 artefact: a re-serve at exactly answer + 7 d is 1 s short of reveal + 7 d.
  - Round 10's "0 inappropriate for every learner" claim was measured by a tool changed in the same round (§22).

### RC-8 CONFIRMED: requirements leave the trust boundary of persisted files undefined, so the audit scope drifts.

- Cycle 11 states that CYC11-02, -03 and -04 are "malformed/imported-history probes" or "imported-record mutations", and that
  "ordinary UUID-producing writers were not demonstrated creating these collisions".
- A learner who can edit `study_history.json` can append a fabricated sure-correct row with a fresh id. No exposure rule can
  detect that.
- Defences against forged ownership therefore protect only against accidental corruption, merges or imports, not against an
  adversary.
- Without that boundary, each cycle can always construct a new hand-made counterexample.
- Repairs are accepted when "every probe … fails on the pre-round copy" (engine-notes §21, §22). So the tests pin probes, not
  invariants.

### RC-9 CONFIRMED (policy): one constant does two jobs at a strict boundary.

- `retention_gap_days` (7) is both the "revealed" window and the "delayed retrieval" threshold, compared with a strict `<`
  (evidence.py:543).
- A memoriser is accepted at reveal + 7 d + 2 s. Cycle 11 probe output: `seven_days_plus_seconds 0 ['revealed_repeat',
  'revealed_repeat'] none` / `2 [None, None] demonstrated`.
- This is the C9 policy question, not a code defect.

### H-1 HYPOTHESIS → REFUTED for the current tree: verdict time-dependence is still a source of defects.

- p5 compared 300 random page-shaped family histories (open rows, reveals, orphans, guesses and misses) at now = end, +13 h,
  +8 d and +60 d.
- Output: `verdicts compared 5880 changed with later now 0`.
- Remaining `now` dependence is intended:
  - future rows are ignored;
  - revisions and family reclassification apply retroactively (owner: recalculation is legitimate);
  - mastery ageing.
- Keep this as a property test (§8).

### H-2 HYPOTHESIS → REFUTED for the current data: consumers compute independence units over different question lists, so units diverge.

- mastery takes the caller's list; readiness excludes retired items; the Adaptive page passes the eligible pool.
- p1: `eligible items 4499 units(full bank) 3639 units(non-retired) 3639 units(eligible pool) 3639` / `groupings that differ: 0`.
- Latent only. A retired or unreviewed item could one day be the only bridge between two families. The correction computes
  units once per bank (§6).

### H-3 HYPOTHESIS: event ordering at equal timestamps or minute buckets causes misclassification.

- `_covered` relies on "most recent preceding non-reveal event". Rows at equal time sort by `str(tag)` (evidence.py:1035).
- Not reproduced here.
- Would confirm: a page-shaped history where the answer and its showing share a timestamp with a mate's reveal.
- The correction removes the timestamp inference entirely, so this does not need settling.

## 6. Recommended correction (smallest coherent change)

An architectural change IS warranted. Eligibility is already centralised. The defects come from:
- the excusal logic (RC-1, RC-2);
- duplicated previous-exposure computations (RC-3);
- one-sided validation (RC-4);
- PBQ records that cannot be re-derived (RC-5);
- simulations that do not use the production writers (RC-7).

These are five bounded changes, not a rewrite. No threshold changes.

### C1. Write-time provenance (additive fields; old rows stay readable)

- `test_sessions._ledger_row` / `reveal_exposure`: add `attempt_id` (= `ref` when it is an attempt id; for session reviews the
  session item's planned `attempt_id`) and `content_fingerprint` (the version revealed).
- `reveal_gate.question_feedback` / `pbq_feedback` / `session_*`: pass them.
- `web_service.record_adaptive_showing`: add `session_id` and `content_fingerprint`.
- `web_service.record_attempt`: add `shown_at` (from the open row) and `session_id`. Persist the SAME timestamp that
  `after_answer` judged: pass `timestamp=record["timestamp"]`.
- `web_service.record_pbq_attempt` / `pbq.create_pbq_attempt`: add `responses` (the learner input, already in hand at
  web_app.py:812).
- The CLI quiz (main.py:315) writes a reveal row when it prints the key.

### C2. One normaliser and one record validator

New `evidence.normalize(study, pbq, mock, ledger, session_showings) -> EventLog`. It replaces the tagging part of
`collect_exposures`. It keeps the `Exposures` interface for selection callers.

- **Events:** shown, answered, revealed, closed. Each has an item, a time, an `owner` (attempt id or None) and a `provenance` of
  `recorded` or `legacy_inferred`.
- **Owner links are accepted only when:**
  - the owner attempt exists in the history;
  - it is on the same item;
  - the session matches when both rows record one;
  - its attempt id is unique.
- **Duplicate or conflicting attempt ids:** every link to that id is void and the item is tainted (fails closed; CYC11-02).
- **Legacy reveal rows:** the owner is recovered by parsing `exposure_id` with `rsplit(":", 3)` → (context:sitting, ref, bucket,
  item). A ref that matches a history attempt_id on the same item gives `legacy_inferred`. Any other ref is unowned, so it counts
  as a showing (fails closed).
- **`evidence.validate_record(item, record)`** merges `invalid_shown_time`, `derived_correctness`, `_concept_blocker`,
  `pbq_score_problem` and the version check. It returns one reason, and that reason applies to positive AND negative claims (fixes
  CYC11-05). For PBQ records with `responses`, the validator regrades (`pbq.grade` at the recorded version) and compares. Legacy
  PBQ records without responses keep today's invariant validator plus a recomputation of the task scores that `item_results`
  determine (match and multi-select). They are labelled `legacy_derived`.

### C3. One unit-exposure pass replaces three functions

- `evidence.unit_history(event_log, units)` walks each unit's events in time order once. For every answer it computes:
  - `prev_foreign`: the latest showing in the unit that is not the answer's own and not owned by an earlier key-honest answer;
  - `key_honest`: status-valid, sure, re-derived correct, and no unexcused unit showing in (t − gap, t).
- `attempt_verdict(use=evidence | first_attempt)` reads `prev_foreign` and `key_honest` from that pass.
- Delete `_valid_confident_answers`, `_covered` and `_unit_mate_revealed`.
- Delete `mastery._previous_exposure` and `mastery.revealed_repeat_rule`.
- `mastery._spaced_evidence_marks` and `readiness.mcq_evidence` `repeated_after_gap` read `prev_foreign` (fixes CYC11-01 and X2).
- `readiness.mock_evidence` freshness calls the same pass instead of `others()` plus the private `_unit_mate_revealed`.
- The key-honest definition is the interim rule proposed in evidence-spec §12 (pending the owner's decision). The pass is written
  so that the owner's choice is one predicate.
- `units` is built once per bank, in `build_context`, and shared by every consumer (H-2).

### C4. Symmetric consumers

- `learning.learning_state`: call `context.verdict` for every row. A status-blocked row (`provisional`, `unreviewed`, `retired`,
  `superseded_version`, `unverified_version`, `inconsistent_record`, `concept_mismatch`, …) still shapes the review schedule but
  never changes `strong_at` or `strong_ok` (fixes CYC11-06).
- `readiness.validated_attempts`: drop the "future" acceptance.
- `adaptive_session.after_pbq`: pass exposures to the hold.

### C5. Simulations and real-workflow tests drive the production writers

- `tools/mastery_validity_sim.py`: replace `page_rows` and the hand-made rows in `adaptive_run` with calls to
  `web_service.record_adaptive_showing`, `record_attempt` and `reveal_gate.question_feedback` in a temp `SPE_DATA_DIR`, under a
  controlled clock (patch `datetime` in the writers' modules, as the MODES10 reviewer's harness did).
- Report accepted in-gap evidence rows per learner, not only promotions.

### Migration and compatibility

- Nothing is rewritten on disk. Every file stays append-only and readable.
- Old rows get `provenance: legacy_inferred` in memory:
  - Adaptive `adaptive_open` rows already carry `owner_attempt_id`;
  - reveal-row owners are recovered from `exposure_id`;
  - rows whose owner cannot be recovered count as foreign showings.
- **Expected effect on existing histories (HYPOTHESIS until measured on page-written data):**
  - adaptive, quiz, sequential and PBQ-practice reveals are recoverable (ref = attempt_id);
  - session review and immediate reveals used `ref=index`, so they are recoverable only while the session document still holds the
    planned attempt ids.
- **Measure before switching:** run old and new verdicts side by side over the shipped synthetic histories and the validity runs.
  Report every changed verdict by blocker. An honest page-written history must lose no accepted answer, apart from the
  intended-change cases listed in evidence-spec §12.
- Legacy PBQ records without `responses` keep their evidence under the legacy validator and are labelled.
- Mastery is recomputed on read, so no level is migrated.

### Risks

- The legacy-ownership parse could exempt more than today (a ref that names an unrelated attempt) or less (session reveals).
  Mitigation: the side-by-side diff; ambiguous cases fail closed.
- A regression in the unit pass hits every consumer at once. That is also the point. Mitigation: the §8 property tests run
  against the old implementation first, as an oracle on page-shaped histories.
- `responses` in PBQ records grows the file. It is the learner's own input, so it does not change privacy: the same data already
  sits in mock records.
- Performance: one pass per unit is linear in events. Today's `_valid_confident_answers` re-runs a verdict per mate per showing.
- Owner decisions (spec §12–§15) change the predicate, not the structure.

## 7. Classification of findings (Codex cycles 9–11; Claude MODES8–MODES10; listed open items)

Classes:
- (a) previously missed;
- (b) repair-induced (round and change named);
- (c) duplicate;
- (d) unresolved policy decision;
- (e) documentation or measurement.

| ID | Class | Basis |
|---|---|---|
| CYC9-01 | a | taint (round 7) never propagated to readiness's pre-filtered inputs; root RC-4 |
| CYC9-02 | a | `shown_at` accepted unvalidated since CDX1-08 (round 2) |
| CYC9-03 | a | PBQ integrity; RC-5 |
| CYC9-04 | b | round 7 CYC7-02 `derived_correctness`: "any revision row of the item" exempted unknown fingerprints |
| CYC9-05 | a | content gap revealed by the family install (not an engine defect) |
| CYC10-01 | b | round 9 MV-01 wired the unit rule into `use=evidence` only; RC-3 |
| CYC10-02 | c | = MODES9-01 |
| CYC10-03 | c | = MODES9-02 |
| CYC10-04 | a | reopens CYC9-03; incomplete invariant list; RC-5 |
| CYC10-05 | b | round 9 MV-01 exemption trusted the stored claim; RC-1 |
| CYC10-06 | b | round 8 MODES7-02 fingerprint (sorted keys), kept by round 9 MODES8-01 |
| CYC11-01 | b | round 8 MODES7-03 owner-tagged showings (and round 7 open-session showings) not taught to mastery's delayed spacing; RC-3 |
| CYC11-02 | b | round 7 CYC7-01 string-match ownership (`own_tags`); RC-2 / RC-8 |
| CYC11-03 | b | round 10 CYC10-03 `_covered` timestamp adjacency; RC-1 / RC-2 |
| CYC11-04 | a | RC-5 (third pass on the same class) |
| CYC11-05 | a | asymmetric validation since round 7; RC-4 |
| CYC11-06 | a | `learning_state` since CDX3 (round 4); RC-4 |
| MODES8-01 | b | round 8 MODES7-02 whole-record PBQ fingerprint |
| MODES8-02 | b | round 8 MODES7-02 mock scoring side effect |
| MODES8-03 | e | reveal-gate scanner coverage (a test guard) |
| MODES8-04 | b | round 8 MODES7-03 design residual (orphaned open rows) |
| MODES8-05 | a | resume path never re-checked eligibility |
| MODES9-01 | b | round 9 MODES8-04 TTL rewrote owner tags; RC-6 (high) |
| MODES9-02 | b | round 9 MV-01 exemption ignored reveal rows; the simulation had none (RC-7) |
| MODES9-03 | a | benchmark writer |
| MODES9-04 | c | same class as MODES8-03 (e) |
| MODES10-01 | b + d | round 10 CYC10-05 chose `use=status` for mate answers (RC-1); how strict to be is owner decision B-27 |
| MODES10-02 | c | same class as MODES8-03 / 9-04 (e) |
| MODES10-03 | a | round 10 MODES9-03 fixed the writer only |
| MODES8-01 legacy-fingerprint leftover | b → e | round 9 MODES8-01 plus round 10 CYC10-06 (6 rule-table PBQs); fails closed; needs only documentation, or a dated legacy rule |
| Simulation timing artefact (feedback at answer + 1 s) | e | RC-7; real pages also reveal seconds after the answer, so the gap is correctly measured from the reveal |
| Missing family-chain memoriser model | e | the simulation has `familiar`, but it measures promotions, not accepted in-gap evidence (RC-7) |

**Counts (primary class):**
- a = 11;
- b = 14 (round 7: 2, round 8: 6, round 9: 4, round 10: 2);
- c = 4;
- d = 0 primary, 1 secondary (MODES10-01);
- e = 3;
- total 32.

**Open items now:**
- CYC11-01..06: all reproduce on the current tree for 01, 05 and 06 (p4); 02, 03 and 04 by code reading;
- MODES10-01..03;
- the MODES8-01 leftover.

## 8. Test strategy (real-workflow regression tests)

**Harness.**
- A controlled clock: replace `datetime.datetime` in `web_service`, `test_sessions`, `reveal_gate`, `history` and `adaptive_session`
  before import.
- A temp `SPE_DATA_DIR`.
- Pages driven through the real writers (`ws.record_adaptive_showing` → `adaptive_session.after_answer` → `ws.record_attempt` →
  `gate.question_feedback`). For page-level tests, the existing recording-Streamlit harness pattern.
- Histories are never written by hand, except in tests whose purpose is a malformed or imported record. Those are labelled as such.

**Invariants (property tests over random page-shaped histories):**
1. Time monotonicity: the verdicts of past answers are identical at any later `now` (p5 is the template).
2. The same-item rule implies the unit rule: for a one-member unit, the two verdicts are identical.
3. A blocked row never changes any consumer's output compared with deleting the row (mastery, readiness, learning_state, tracker,
   planner). Exposure-only rows may change selection.
4. A family reclassification without new activity changes no attempt count and creates no evidence row (standard.md gate tests).
5. Every consumer's "previous foreign exposure" equals the unit pass's value.
6. Old/new oracle: on honest page-written histories, the new pass accepts every answer the old one accepted, except the listed
   intended changes.

**Scenarios** (each a named test, with the expected verdicts from evidence-spec):

| # | Scenario | Expected |
|---|---|---|
| S1 | answer, then view the explanation (and re-render it 1 min and 1 h later) | the answer is evidence; re-renders restart the item's gap |
| S2 | return after 12 h / 7 d / 30 d to the same item | blocked < 7 d after the latest reveal; delayed retrieval ≥ 7 d (C9 PENDING); at_risk ageing at 45 d |
| S3 | sure-correct A, then sibling B 2 min later; and after A is re-served within 7 d | B accepted (current); B accepted under the key-honest rule; blocked under the strict rule |
| S4 | guess or miss on A, then near-duplicate B < 7 d; then C ≥ 7 d after A but < 7 d after B | B blocked; C blocked under the key-honest rule (T1); same via A re-answered (T2) |
| S5 | invalid or contradictory records: unknown fingerprint (correct and incorrect), superseded miss, duplicate attempt_id on another item, forged owner, reveal naming another attempt, PBQ partial scores ≠ regrade | exposure only, with no effect on any consumer (invariant 3) |
| S6 | Adaptive: open → answer → reveal → continue; refresh mid-item; End session | own showing exempt forever; orphan spent for selection after the TTL; another attempt sees it |
| S7 | Mock: assemble, answer, practise elsewhere mid-sitting, resume, submit, review | mid-sitting reveal → item not fresh; review rows are reveals |
| S8 | PBQ practice + mock PBQ + grading-rule revision | regrade matches; a revision with `invalidates_prior_evidence` → superseded, exposure only |
| S9 | Readiness Tracker / planner / progress on the same history | identical accounting to the context (tracker = verdict counts) |
| S10 | session restart and resume of persisted progress (sessions, sequential, mock) | no duplicate rows; pending exposures flushed; verdicts unchanged |
| S11 | the delayed-retrieval boundary: re-answer at reveal + 7 d − 1 s / + 7 d / + 7 d + 1 s | documents the strict `<` |

## 9. Unexpected findings

- **U1 CONFIRMED (new, not in MODES10-01): a same-item memorised answer launders a family key.**
  - Timeline: guess-wrong on A at d0, sure-correct A at d6 (itself `revealed_repeat`), never-shown sibling C at d7.5.
  - p2 T2: `current last answer evidence/first_attempt: (None, None)`. C counts as evidence AND as an unseen first attempt.
  - MODES10-01's "same" control checked A only.
  - Same root cause as RC-1. Closed by both candidate stricter rules.
- **U2 CONFIRMED:** the exemption has no policy source (RC-1).
- **U3 CONFIRMED:** PBQ practice records lack responses while mock records keep them (RC-5).
- **U4 CONFIRMED:** reveal provenance exists inside `exposure_id` strings but is never parsed (RC-2). This makes migration feasible.
- **U5 CONFIRMED:** the record `after_answer` judges is not the record persisted. The timestamps differ (web_app.py:610 vs
  web_service.py:87). The simulation persists the judged one.
- **U6 CONFIRMED:** `mastery.revealed_repeat_rule` is dead code duplicating the verdict.
- **U7 CONFIRMED:** two "supported/demonstrated" definitions feed different pages (X6).
- **U8 CONFIRMED:** the after_pbq hold sees no ledger or mock exposures (X8).
- **U9 REFUTED:** unit-map divergence (H-2) does not occur on the installed bank.
- **U10 CONFIRMED:** nothing defines who is trusted to write the files (RC-8). This changes the severity of CYC11-02 and -03:
  - they are consistency defects, relevant to imports, merges and corruption;
  - they are not security defects;
  - a hand-edited file can always fabricate evidence.

**Blocker the reviewers missed.**
- U1 is a medium, non-conservative defect of the same type as MODES10-01. It follows from the primary Adaptive flow:
  - spaced review re-serves a missed item within 7 days;
  - a sibling is served later.
- Any fix for B-27 that only checks mate answers for "revealed by another member" leaves it open. Only the key-honest or strict
  rules close it.
- No other new high item was found.

## 10. Open questions

1. Trust boundary (RC-8): should hand-edited or imported histories be protected against at all, beyond failing closed on
   detectable contradiction? Recommended answer: no adversarial model; fail closed on contradiction only.
2. B-27 / MODES10-01: which exemption predicate? Evidence-spec §12 (PENDING OWNER DECISION).
3. C9: does a ≥ 7-day same-item re-answer count as delayed retrieval? Evidence-spec §13 (PENDING).
4. C2: no accuracy-ratio rule. Evidence-spec §14 (PENDING).
5. Option B tie-break for D2/3/5. Evidence-spec §15 (PENDING).
6. Legacy PBQ records without responses: keep them as `legacy_derived` evidence (recommended) or demote them to exposure only?
7. Session-review reveal rows with `ref=index` whose session document is gone: count them as foreign showings (recommended, fails
   closed)? The side-by-side diff will show the cost.
8. Should the 7-day comparison stay strict `<` (current) or become `<=`? This is cosmetic for learners and matters only for
   simulations scheduled exactly at the boundary.
