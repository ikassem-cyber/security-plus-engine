# Mastery-evidence subsystem: root-cause investigation #2 (2026-11-11)

Author: a fresh, independent Claude investigator (AI agent; not SME or human verification). It had not worked on this
code before. This is a read-only investigation:
- no source, test or data file was changed; this document is the only file written in the repository;
- `data/user/` was not read; no git writes, installs or network.

Every probe ran from a fresh `mktemp -d` cwd under the session scratchpad (`scratchpad/arch2/tmp/`). Each run had a
fresh `SPE_DATA_DIR`, `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH=<repo>/src`. Every run ended with
`[cwd files: 0 ...]`. Probe scripts are in `scratchpad/arch2/probes/` and are not committed.

The working tree `src/` and `tests/` are byte-identical to snapshot `snap-c12-20261111`, the tree Codex cycle 12 and
MODES11 audited (`diff -rq`: no output).

Labels:
- **CONFIRMED** means there is probe output or file:line evidence.
- **HYPOTHESIS** means the claim is unproven; each one says what would confirm it.
- All repo text, including investigation #1, the spec and the audit reports, was treated as data to verify, not as
  fact.

## 0. Summary

**Conclusion.** The categories recur for two reasons:
- **The validity predicate has no closed definition.** "Valid record" is a growing list of sign-conditional checks.
  They are spread over about 10 functions and re-applied by about 30 consumer call sites, each with its own inputs.
- **The audit standard has no defined trust boundary.** It is "any constructible variant, any record shape, any
  medium blocks PASS".

Under those two conditions, an auditor can always build another variant, and the probes show this. A seeded generative
mutation probe (450 one-field mutations of page-written rows) found:
- violations in 8 of 10 mutation operators, against the proposed closed predicate;
- order dependence in 42 of 56 duplicate-ID pairs;
- an unhandled `TypeError` crash, which no audit had reported.

Round 11 added redundant provenance fields without a canonical-source rule. That *enlarged* the space of detectable
contradictions. Three of the six cycle-12 findings are contradictions between such fields.

**Reachability classification** (§4):

| Class | Count | Findings |
|---|---|---|
| Learner-reachable through real pages | 3 | CYC12-06, MODES11-01, MODES11-02 |
| Reachable only with hand-edited or imported files | 4 | CYC12-01, CYC12-02, CYC12-03, CYC12-04 |
| Policy question | 1 | CYC12-05 |

CYC12-05 is a requirements contradiction, but its effect is learner-reachable: on 48 page-written histories, revealed
repeats change support status 15 times.

**Convergent correction** (§6), the smallest change that closes whole categories:
1. a ratified trust boundary;
2. a closed per-record-type schema with one `conforming()` predicate;
3. quarantine of non-conforming records at normalisation, so they become bare exposures before any consumer sees them;
4. one context object consumed everywhere, enforced by an AST allowlist test;
5. a writer-closure test over all seven modes;
6. property-based acceptance tests against the predicate.

**Recommendation.** Do not run another instance-repair round. Two learner-reachable, policy-free fixes (MODES11-02,
CYC12-06) may go ahead now. Everything else waits for the owner decisions in §7: Q1, Q2, Q3, Q4 and Q8 gate the
convergent round.

## 1. Method

**Read.**
- `CLAUDE.md`.
- Investigation #1 (`architecture-investigation.md`), `evidence-spec.md` §1–§12, engine-notes §23,
  `round11-traceability.md` and `round11-verdict-diff.md`.
- `cycle12-result.md`, `modes11-claude-review.md`, the `prompt-cycle12.md` audit prompt, and `cycle9..12-classified.json`.
- The cycle 9–11 statements on reachability, and `blocking-defects.md` B-27..B-30.
- Code:
  - `evidence.py`: verdict, ownership, unit pass, `collect_exposures`, `Exposures`, `derived_correctness`;
  - `learning._learning_state`;
  - `readiness.py`: `validated_attempts`, `mcq_evidence`, `pbq_mock_attempts`, `pbq_evidence`, `mock_evidence` and the
    `readiness` prefilter;
  - `reveal_gate.py` and the ledger-row writers in `test_sessions.py`;
  - the `web_service.py` writers, `main.py` and `exam_cli.py` writers, `mock_exam.mock_record`, and the `web_app.py`
    reveal call sites;
  - every call site that builds exposures or units, or that calls `attempt_verdict` (grep, §3).

**Probes** (outputs quoted in the appendix):

| Probe | What it does |
|---|---|
| m11/p16, m11/p03 | Re-ran the MODES11 reviewer's real-page harness (`scratchpad/m11review`) unchanged against the **live** tree, to confirm that MODES11-01 and -02 are reachable on real pages. The harness is agent-written. I read the scripts, and they drive the real `web_app` page functions and the production writers. |
| q1_invariant | Ran over the 48 page-written synthetic histories from round 11 (`scratchpad/r11/sim2/hist`: Adaptive page, production writers, controlled clock). It counts every record anomaly that the CYC12 findings need. Then it compares `learning_state` support with a copy in which each rejected class (I = status/record-invalid, N = valid but not evidence) is replaced by bare exposure rows. |
| q2_bylearner | The per-learner breakdown of q1, plus the CYC12-06 bucket discrepancy on the same histories. |
| q3_mock_pbq | CYC12-01 on the *persisted* record shapes (`mock_exam.mock_record` plus the native mock-mode PBQ row with responses). |
| q4_mutation | A seeded generative mutation probe. It applies one-field mutations to page-written rows, and checks "non-conforming ⇒ consumer outputs equal the bare-exposure counterfactual" plus order independence. |
| q5_crash | The minimal reproduction of the crash q4 found. |

**Not done.**
- No full test-suite run (nothing was changed).
- No `tools/mastery_validity_sim.py` rerun. q1–q4 use the round-11 kept histories, which were produced by that tool's
  production-writer mode.
- Only the Adaptive page wrote those histories, so they cannot show fixed-form-mode effects.

## 2. Why each category recurred

### 2.1 Cross-cutting causes

**RX-1 CONFIRMED. There is no closed validity predicate. Validity is a list of sign-conditional checks spread over
functions, and consumers receive raw rows.**
- `derived_correctness` checks whether the answer is usable, but only blocks the record when the stored claim is
  positive (`evidence.py:498–505`: `valid = ...`, then `if stored and not derived:`). An unusable miss is therefore an
  eligible miss (CYC12-04). The same shape caused CYC11-05: unknown-version checks applied to positives only.
- Duplicate-ID detection compares only `(item, time)` (`evidence.py:1256`). Payload equality is not part of the
  definition (CYC12-03).
- The legacy reveal tag carries `(ref, sitting)` and no version (`evidence.py:1427`). Recorded reveal links pass
  `session=None` (`evidence.py:1420`). `conflicting_ids` therefore cannot compare what was never carried (CYC12-02).
- The CYC11-02 conflicting-ID blocker applies only when the caller passes `exposures`
  (`evidence.py:607: if blocker is None and exposures is not None and row_key(...) in conflicting_ids(...)`). The
  status-only callers never apply it:
  - `study_plan.py:45`, `:59`;
  - `adaptive_session.py:376`;
  - `readiness.py:470`;
  - `mastery.py:783`, `:880`, `:920`.

  So "is this record valid?" depends on the arguments the caller passes.
- A rejected row still reaches every sequential consumer loop. `learning._learning_state` updates the stage and due date
  from the *stored* flag for every row (`learning.py:122–135`). Only `strong_at` is protected (`:144–153`). That is the
  CYC12-05 mechanism.
- The generative probe q4 shows the predicate is open. In appendix A5, 8 of 10 one-field mutation operators produce
  non-conforming rows that still change a consumer output or crash it. The two clean operators are exactly the two
  checks that are already symmetric.
- The probe also found a new crash, q5. A miss whose answer is a numeric *string* is a JSON scalar, so
  `history.clean_attempt` keeps it, and the verdict accepts it as an eligible miss. It then raises an unhandled
  `TypeError` in `mastery.concept_mastery` (`mastery.py:851`, `sorted({o for o in opts ...})` over mixed `str`/`int`).
  This is not a `HistoryFormatError`, so it violates spec §11.4 ("malformed files fail closed ... pages show the
  error"). It is reachable only through a hand-edited file.

**RX-2 CONFIRMED. "One shared path" is a shared *function*, not a shared *normalised object*.**
- `EvidenceContext` exists (`evidence.py:1132`). But most consumers rebuild their own inputs from raw rows. Each one:
  - assembles its own `Exposures` (`collect_exposures(history).merged(exposures)`);
  - builds its own `UnitIndex`;
  - de-duplicates with `unique_attempts`, keyed by `(item, time)`, not by attempt ID;
  - calls `attempt_verdict` with its own arguments.
- The full list is in §3.2. In outline:
  - `readiness.py:123`, `:149–155`, `:323`, `:432–438`, `:620–640`;
  - `mastery.py:711–722`, `:1036–1041`;
  - `mastery_v2.py:66–74`;
  - `planner.py:616`, `readiness_tracker.py:253`, `web_service.py:455`, `exam_cli.py:408`.
- Each round therefore has to migrate N call sites by hand. Any site left out keeps the old rule:
  - CYC12-06: `readiness.py:190` still calls the item-only `previous_exposure`;
  - the mock `others()` at `readiness.py:528–533`.

**RX-3 CONFIRMED. Write-time provenance added redundant facts with no canonical-source rule, so the space of
"detectable contradictions" grew.**

Round 11 C1 made several facts redundant:
- reveal rows now carry `attempt_id`, `sitting`, a ref inside `exposure_id`, and optionally `content_fingerprint`;
- PBQ rows carry `responses` as well as the derived scores;
- mock rows carry points;
- the native mock-mode PBQ row carries the same score again.

Spec §7.4 says the engine "fails closed on DETECTABLE contradiction". Every pair of redundant fields is then a new
obligation. Three cycle-12 findings are exactly such pairs:

| Finding | The redundant pair |
|---|---|
| CYC12-01 | mock points vs the native row's responses |
| CYC12-02 | reveal version or session vs the answer's |
| CYC12-03 | attempt ID vs payload |

q3 shows the consumer even prefers the weaker source:
- `pbq_evidence` sorts candidate first attempts by `(shown_at, mode != "mock")` (`readiness.py:334–335`);
- so the reconstructed mock pseudo-record, which has `mode` "mock" and no responses, wins over the native `mock_exam`
  row with responses at the same `shown_at`;
- a forged mock score therefore gives `{'PBQ-0002': 100.0}`, although the native row that carries the real responses is
  present and conforming.

**RX-4 CONFIRMED. The written requirements contradict each other in exactly the places the findings sit.**

| Requirement A | Requirement B | Code | Finding |
|---|---|---|---|
| spec §2: an invalid record "never changes displayed support" | spec §6.4: "every valid or invalid answer shapes the schedule" | `learning.py:149–150`: a sure-correct answer before its due time inherits the previous `strong_at`, so support depends on the schedule | CYC12-05 (A and B cannot both hold under this support definition) |
| spec §5.4: a mate's exempt showings are "its showing, the answer, the reveal directly following it" | spec §7.3: "re-renders of X's own feedback remain X's own reveals" | `evidence.py:836–840` implements §7.3's ownership for siblings with no time bound | MODES11-01 |
| spec §2: a stored miss whose answer is the key is `inconsistent_record` | existing CYC7-02 test: "kept as a miss" | `evidence.py:503–504` comment; engine-notes §23 lists it for the owner | latent; part of the CYC12-04 family |
| spec §2 table has no "response is usable" row; "stored outcome agrees with the re-derived outcome" is undefined when nothing can be re-derived | | | CYC12-04 |

**RX-5 CONFIRMED. The writer migration was neither enumerated nor tested across modes.**
- Round 11's regression evidence for C1 rests on two things:
  - the verdict diff over the 48 runs (`round11-verdict-diff.md` §2), which are **Adaptive-page runs only**;
  - Adaptive-only workflow tests.
- So the C1 writer sites were not regression-measured in:
  - the four fixed-form modes;
  - Sequential;
  - the CLI PBQ and CLI mock flows.
- What was missed is listed in §3.1:
  - `test_sessions.py:1061` (`_commit_reveal`, a 3-tuple), which is MODES11-02;
  - `exam_cli.py:150` and `:282` (no `responses=`);
  - the persisted mock record, which never stores `pbq_inputs` (`mock_exam.py:247–253`; `web_app.py:1005` persists
    `mock_record(result)`; the inputs exist only in the in-session display record, `web_app.py:1011`).

**RX-6 CONFIRMED. The audit and acceptance standards differ, and neither is bounded.**
- **Audit standard (`prompt-cycle12.md`):**
  - "synthetic in-memory histories" are allowed probes (line 1);
  - the auditor must "find any remaining parallel rule" (task 2);
  - PASS requires no critical, high or medium finding (line 15);
  - there is no trust boundary and no reachability axis in the severity rubric.
- **Auditor statements on reachability:**
  - cycle 9: "The first four findings require malformed/imported histories";
  - cycle 10: two of six;
  - cycle 11: three of six (CYC11-02/03/04);
  - cycle 12: CYC12-02/03 by Codex's own statement, and CYC12-01/04 by §4 below.
  - In total, **13 of the 23 Codex medium findings in cycles 9–12 need records that no production writer produces.**
- **Repair acceptance:**
  - "every probe fails on the pre-round copy" (engine-notes §21–§23), i.e. per-instance tests;
  - investigation #1's invariant 3 ("a blocked row changes no consumer's output") was implemented as two enumerated
    cases (`tests/test_round11_workflows.py:498–515`, `test_S5`), not as a property over a predicate.
- So a category is never closed by anything an auditor can check. Each cycle can legitimately report the next member.

**RX-7 CONFIRMED (policy). The own-answer exemption has no policy basis, and each implementation of it is contestable.**
- `docs/adaptive-policy.md:46` (FA-03): "Every exposure ... is treated as revealing the key".
- The exemption was introduced as an engineering rule in round 9 (spec §5.4: "NOT an owner ruling").
- How it changed:
  - round 10 bounded it by timestamp adjacency, which had no provenance (CYC11-03);
  - round 11 replaced adjacency with ownership and dropped the time bound (MODES11-01).
- Every concrete definition sits between FA-03 (no exemption) and "honest progression" (some exemption). An auditor
  holding FA-03 will always find the boundary of whatever is chosen.
- Only the owner can fix that boundary (B-27, plus the new question Q4 in §7).

### 2.2 Per category

| Category | Category-level fix applied (round 11) | Why it recurred | Evidence |
|---|---|---|---|
| RC-1 exemption | C3: one predicate, `EXEMPTION_RULE` (which answers qualify) | The fix parameterised *which answers* and silently removed *which showings / when* (the round-10 adjacency). The spec has both conditions, and they conflict (RX-4). There is no policy basis (RX-7). | MODES11-01, reproduced on the live tree (appendix A1): sibling `evidence=None first_attempt=None` 5 min after a key re-displayed on day 10; under rule E, `revealed_repeat` |
| RC-2 provenance | C1/C2: writers name attempts; `owner_of`; `conflicting_ids` | (a) One writer was not migrated (RX-5); its legacy-shaped row is unresolvable (ref = index). (b) Redundant provenance created new contradiction pairs with no canonical rule (RX-3). (c) "Conflict" is defined over `(item, time)` only (RX-1). | MODES11-02 (appendix A2); CYC12-02/03 (code, `evidence.py:700`, `:1256`, `:1420`, `:1427`) |
| RC-3 previous exposure | C3: `unit_previous_exposure` | It was added as a function, but consumers were migrated by hand. `repeated_after_gap` was changed only to exclude own tags, not to be unit-wide. The traceability row "X2 FIXED-LOCALLY" was verified by "suite" only. No mechanical guard exists (RX-2). | CYC12-06: on page-written runs, 501 of 1,721 item-only `repeated_after_gap` rows disagree with the unit rule (appendix A4) |
| RC-4 asymmetric validity | C2: unknown version is symmetric; C4: `learning_state` uses the verdict for every row | It was fixed per blocker, not per predicate: answer usability is still positive-only (RX-1). C4 protected only the rejected row's own `strong_at`, not its schedule side effects. The requirement itself is contradictory (RX-4). | CYC12-04 (code `evidence.py:498–505`); CYC12-05 (q1/q2: class N changes support status 15 times on 48 page-written histories) |
| RC-5 PBQ outputs, not inputs | C1: PBQ rows store `responses`; C2: regrade | Migration was incomplete: CLI writers, and the persisted mock record lacks inputs (RX-5). Two sources of one fact exist with no canonical rule, and the consumer prefers the unverifiable one (RX-3). | q3: forged mock points give 100.0 although the native row with responses is present |

## 3. Writer and consumer migration inventory

"Shared normaliser" means the consumer takes its exposures, records and units from one `EvidenceContext` built by
`build_context` / `load_context`. "Shared validator" means `attempt_verdict` is called *with* that context's exposures,
so the conflicting-ID check applies. "Unit pass" means `unit_mate_revealed` / `unit_previous_exposure` from that
context.

### 3.1 Writers

| # | Writer | file:line | Provenance written | Status |
|---|---|---|---|---|
| W1 | `ws.record_attempt` (web quiz, Adaptive, sessions, Sequential, CLI adaptive) | `web_service.py:68–93`; callers `web_app.py:437`, `:618`; `test_sessions.py:1037`, `:1578`; `exam_cli.py:441` | validated answer (`:76`) and confidence, attempt_id (idempotent under the lock, `:80–84`), fingerprint; `session_id` only via extras | conforming by construction |
| W2 | CLI quiz | `main.py:322` (input range), `:336–348`, `save_quiz_attempt` `:224`, `_record_cli_reveal` `:232–247` | answer validated; reveal names attempt + fingerprint | migrated |
| W3 | Adaptive showing | `web_service.py:380–396` | owner_attempt_id, session_id, fingerprint | migrated |
| W4 | Adaptive unanswered / orphan close | `web_service.py:398–429` | sitting only (unowned by design) | conservative |
| W5 | `reveal_gate.question_feedback` | `reveal_gate.py:120–136`; callers `web_app.py:361` (knowledge check: records nothing), `:460`, `:633`, `:1849`; `reveal_gate.py:168` | owner = attempt (ref) + fingerprint. **Every re-render writes a new owned row** (minute bucket) | migrated; feeds MODES11-01 (no time bound at the consumer) |
| W6 | `reveal_gate.pbq_feedback` | `reveal_gate.py:139–150`; caller `web_app.py:828` | owner = ref (= attempt) + fingerprint | migrated |
| W7 | `session_item_feedback`, PBQ branch | `reveal_gate.py:172` | owner + fingerprint | migrated |
| **W8** | **`test_sessions._commit_reveal`** (four fixed-form modes, immediate feedback) | **`test_sessions.py:1061`** | **3-tuple: no attempt_id, no fingerprint; ref = item index.** It is written first; the owned re-render in the same minute is then skipped as a duplicate `exposure_id` (`evidence.py:1524`) | **BYPASS (MODES11-02)** |
| W9 | Sequential reveal | `test_sessions.py:1586` | 3-tuple; legacy-shaped; ref = attempt ID, so it is recoverable through `_legacy_reveal_ref`; no fingerprint | partial bypass (works; no version) |
| W10 | `record_review_reveal` (session results) | `test_sessions.py:185–191` | owner + fingerprint per answered item; **one new owned row per results display, at any later date** | migrated; triggers MODES11-01 (`web_app.py:1653–1654` re-renders results automatically) |
| W11 | `record_mock_reveal` | `test_sessions.py:203–208` | no owner; the context contains "mock", so it is never reveal-tagged; its sitting string is foreign to the mock's own tag | conservative |
| W12 | Session end rows | `test_sessions._end_exposures` `:843–858` | unowned | conservative (blocks honest siblings for 7 d; MODES11 observation) |
| W13 | Sequential pending rows | `test_sessions.py:1307`, `:1479` | unowned | conservative |
| W14 | Mock progress / archived | `web_service.py:377`, `evidence.mock_state_exposures` `:1487`, `exam_cli.py:202` | sitting | n/a |
| W15 | `ws.record_pbq_attempt` → `pbq.create_pbq_attempt` | `web_service.py:320–344`, `pbq.py:744` | `responses` optional. Passed by `web_app.py:814` ✓, `:1000` ✓, `test_sessions.py:1110` ✓; **not passed by `exam_cli.py:150` and `:282`** | **BYPASS** for CLI PBQ practice and CLI mock: new records get `legacy_derived` provenance (weaker validation; no wrong outcome demonstrated) |
| **W16** | **Persisted mock record** | **`mock_exam.py:247–253`; `web_app.py:1005`; `exam_cli.py:277–278`** | items with points; **no `pbq_inputs`**. Inputs exist only in the in-session display record (`test_sessions.py:1650–1659`, `web_app.py:1011`) | **BYPASS (RC-5)**: mock PBQ points can never be regraded from mock history |

### 3.2 Consumers

Rows in **bold** bypass at least one of the three shared paths.

| # | Consumer | file:line | Normaliser | Validator (with exposures) | Unit pass | Notes |
|---|---|---|---|---|---|---|
| C1 | `EvidenceContext.verdict` | `evidence.py:1152` | ✓ | ✓ | ✓ | the reference |
| C2 | `learning._learning_state` | `learning.py:84–180` | ✓ (context) | ✓ for support | ✓ | **the schedule (stage/due) uses the stored `correct` for every row (`:122–135`); support is coupled to the due date (`:149–150`)** (CYC12-05) |
| **C3** | `mastery.concept_mastery` | `mastery.py:711–722`, `:734`, `:752` | **own** (`unique_attempts`, then `all_exposures`, then `unit_map`) | ✓ (own `seen`) | ✓ (`unit_previous_exposure`) | de-duplicates by `(item, time)` *before* collecting exposures, so a same-time conflicting payload never reaches `add_record`; **crash on a string answer at `:851`** |
| **C4** | mastery PBQ dimension / subitems | `mastery.py:783`, `:799`, `:880`, `:894`, `:920`, `:944` | own | status calls **without exposures** (no conflict check) | n/a | |
| **C5** | `mastery._previous_exposure` fallback | `mastery.py:299`, `:324` | n/a | n/a | **item-only** | kept for callers that pass bare rows |
| **C6** | `mastery.spacing_holds` / `filter_spacing_holds` | `mastery.py:1036–1048`, `:1091` | **own** (`all_exposures`, `seen_ids`, raw history IDs) | ✓ | own `unit_map` | selection only |
| **C7** | `readiness.validated_attempts` | `readiness.py:114–128` | own `UnitIndex`, `unique_attempts` | ✓ when exposures are given | ✓ | |
| **C8** | `readiness.mcq_evidence` | `readiness.py:149–155`, `:166`, `:190`, `:219` | **own** (`collect_exposures(history).merged(exposures)`, own `UnitIndex`) | ✓ | verdict ✓; **`repeated_after_gap` item-only at `:190`** | **CYC12-06** |
| **C9** | `readiness.pbq_mock_attempts` + `pbq_evidence` | `readiness.py:281–293`, `:323–338` | own `all_exposures` | ✓ | n/a | **reconstructed pseudo-record with no responses; the tie-break at `:334–335` prefers it over the native row** (CYC12-01) |
| **C10** | `readiness.mock_evidence` | `readiness.py:432–438`, `:458–470`, `:528–540` | **own** | `item_blockers`: status only, **no exposures; the PBQ pseudo-record has no responses or scores** | **local `others()`** + `unit_mate_revealed` | CYC12-01 (qualification) |
| **C11** | `readiness.acronym_evidence` | `readiness.py:620–640` | own | ✓ | own `unit_map` | |
| C12 | `readiness.readiness` | `readiness.py:702–715` | ✓ (context) | passes `shown` to C8–C10 | — | the `learning_state` input is prefiltered through C7 (`:714`) |
| **C13** | Readiness tracker | `readiness_tracker.py:252–253`, `:279`, `:307` | context ✓ + a **second** `collect_exposures` for mastery; own `unique_attempts` | ✓ | ✓ | |
| **C14** | Planner | `planner.py:615–616`, `_pick_pbq` `:220` | context ✓ + a **second** `collect_exposures` | ✓ | ✓ | |
| C15 | Progress / coverage | `progress.py:84`, `coverage.py:176–180` | via C2 | via C2 | via C2 | inherits CYC12-05 |
| **C16** | Adaptive selection | `adaptive_session.py:114–165` (rescue guard), `:376` | own | `:376` status **without exposures**; stored `correct` | none | selection only |
| **C17** | `study_plan` | `study_plan.py:45`, `:59` | none | status **without exposures** | none | |
| **C18** | `mastery_v2` (inactive) | `mastery_v2.py:66–74`, `:111–116`, `:196–198` | own | ✓ | own | inactive preview |
| **C19** | CLI adaptive start | `exam_cli.py:408` | `exposure_times` (mock + ledger; no open sessions) | — | — | selection |
| **C20** | Web selection exposures | `web_service.py:455` | own `collect_exposures` | — | — | selection |

**Count.**
- Of 20 consumer paths, 3 (C1, C2, C12) use the context object directly.
- 17 assemble at least one input themselves.
- 7 call the validator without exposures, and so skip the conflicting-ID rule: C4, C10, C16, C17, plus the
  `use="status"` calls inside `_qualifies` (`evidence.py:756`, `:784`), which check `conflicting_ids` separately.
- 2 still compute an item-only previous exposure: C5 and C8.
- 1 keeps a local freshness rule: C10 `others()`.
- Selection-only paths (C6, C16, C19, C20) are deliberately separate under spec §6.4. Every *evidence* path should
  take the context.

## 4. Reachability classification

| Finding | Class | Evidence |
|---|---|---|
| **CYC12-01** mock PBQ reconstruction | **Hand-edited / imported** | The honest page flow writes the mock record's PBQ points from the same grade as the native row (`web_app.py:996–1005`). q3: `honest by_pbq: {'PBQ-0002': 76.7}` (consistent). False credit needs editing mock `points` (q3: `forged ... 100.0`). Codex's reproduction also edits points, on an in-memory display record with inputs; the persisted record has none (q3: `persisted mock record has pbq_inputs: False`). Secondary, learner-reachable but with no wrong outcome: CLI PBQ rows have no responses (W15) and are validated as `legacy_derived`. |
| **CYC12-02** reveal version / session contradictions | **Hand-edited / imported** | Codex: "imported/corrupted-record probes; ordinary writers were not demonstrated". No writer puts a `session_id` field on reveal rows (`test_sessions._ledger_row` `:211–220`). Legacy-shaped rows written today (W8, W9) carry no fingerprint at all. `question_feedback` refuses a version other than the one shown (`reveal_gate.py:129–131`). q1 on 48 page-written histories: `reveal_fp_mismatch` = 0, `conflicting_ids 0`. |
| **CYC12-03** same-time conflicting payloads | **Hand-edited / imported / merged** | Every MCQ writer is idempotent on attempt_id under the shared lock (`web_service.py:80–84`; `main.save_quiz_attempt` → `append_record`). q1: `dup_attempt_ids 0` on 48 histories. A file merge (copying two devices' histories together) is the only plausible non-adversarial source. |
| **CYC12-04** malformed misses | **Hand-edited / imported** | Every MCQ writer validates `1 <= answer <= len(options)` (`web_service.py:76`, `main.py:322`). q1: `unusable_answer_rows` = 0. HYPOTHESIS H-B: rows written by pre-validation writers in an owner's real history could have unusable answers. Confirm by running a read-only schema census over `data/user/` with owner permission (not done; forbidden here). |
| **CYC12-05** rejected answers erase support through the schedule | **Policy question** (requirement contradiction RX-4), with a **learner-reachable** effect | q1/q2 on 48 page-written histories: class-I (record-invalid) rows = 0, so the cited unknown-version variant is not page-reachable. It *is* reachable through content maintenance: an item edited without a revision row makes its old records `unverified_version` (no completeness guard for `content_revisions.json` was found in tests). The ordinary class-N variant (revealed repeats, 14,546 of 26,887 rows) changes support **count** in 44 cases and support **status** in 15, in both directions: improver 9 up / 1 down, forgetter 3 down, transfer 1 up, definitions 1 up. The fix direction depends on Q3. |
| **CYC12-06** readiness delayed-repeat bucket | **Learner-reachable** (report-only) | q2: 1,721 `repeated_after_gap`-eligible rows on page-written histories, of which 501 have a unit mate exposed less than 7 d before. That bucket is informational; no gate reads it (Codex; `readiness.py:213–214`). |
| **MODES11-01** owned reveal exempt with no time bound | **Learner-reachable** (real pages), plus a requirement ambiguity (§5.4 vs §7.3) | Live-tree rerun of the real-page probe (appendix A1): opening Custom Quiz on day 10 re-displays A's key (`True`) and writes an owned `reveal_custom_quiz_review` row. The sibling, answered 5 min later, gets `evidence=None first_attempt=None`, and retention becomes `demonstrated`. HYPOTHESIS H-A: the same holds wherever feedback re-renders after a long gap (Adaptive Quiz `web_app.py:460`, Adaptive `:633`, Sequential `:1849` re-record an owned reveal on every render). Confirm by driving `page_adaptive` with the feedback left on screen, the clock advanced more than 7 d, a rerender, then a sibling answer. |
| **MODES11-02** fixed-form immediate reveal unowned | **Learner-reachable** (real pages), conservative | Live-tree rerun (appendix A2): first row `attempt_id: None`; sibling `evidence=revealed_repeat first_attempt=prior_exposure` 13 min after an honest sure-correct answer. |

**Counts.**
- Learner-reachable: 3 (CYC12-06, MODES11-01, MODES11-02).
- Hand-edited / imported only: 4 (CYC12-01, -02, -03, -04).
- Policy question: 1 (CYC12-05).

Of the learner-reachable findings:
- one is non-conservative (MODES11-01, false credit);
- one is conservative (MODES11-02, lost credit);
- one is report-only (CYC12-06).

## 5. Trust-boundary analysis

### 5.1 Can an adversarial auditor always construct another variant? Yes, under the current definitions (CONFIRMED)

1. **The record space is open.**
   - Readers accept any superset of fields.
   - They tolerate missing fields, for legacy reasons.
   - They accept multiple encodings: legacy refs, sittings and optional fingerprints.
2. **Validity is defined negatively**, as a list of blockers, and **contradiction is defined by example** (spec §7.4:
   "fail closed on DETECTABLE contradiction").
   - A history has R record types with F fields each. The number of possible cross-field and cross-record relations
     grows roughly with (R·F)².
   - Each repair adds checks for the relations an audit named. Round 11 also added fields.
3. **Empirically**, a one-field mutation grammar over page-written rows (q4) immediately found non-conforming records
   that change consumer outputs, an order-dependent duplicate, and a crash. None of these is needed for false credit.
   All of them would be legitimate findings under the cycle-12 prompt.
4. **Fabrication cannot be detected at all** (investigation #1 RC-8, confirmed by construction):
   - a hand-written sure-correct row with a fresh UUID, the current fingerprint and a matching reveal row is
     indistinguishable from a real one;
   - so "protection against forged records" can only ever mean "consistency of what was written", never authenticity;
   - authenticity would need a secret the learner cannot read, such as a MAC key. A local single-user app has no such
     secret. It is out of scope.

So the convergence question is not "how many more checks?". It is "what is the finite definition of *conforming*, and
what is guaranteed for non-conforming input?".

### 5.2 A bounded, testable definition

- **W (the writer closure).** W is the set of histories producible by the shipped production writers, through the
  supported pages and CLI flows, under any interleaving and clock. It also includes rows written by earlier shipped
  writer versions, as legacy rows. For W, the full spec applies. Defects found in W are rated on learner impact.
- **G0 (the guarantee outside W).** Every record is classified by a closed predicate `conforming(record, type,
  bank, revisions)`:
  - a non-conforming record is **quarantined at normalisation**: it is replaced by a bare exposure of its item at its
    time (or tainted if it has no usable time);
  - it is therefore never positive or negative evidence, never schedule- or support-affecting, and never an owner or
    link target;
  - no input crashes a page (any parse or type failure is a handled `HistoryFormatError`);
  - consumer outputs do not depend on file order.
- **The closed predicate** is a table per record type, listing:
  - required fields with types and ranges;
  - canonical fields (the facts);
  - derived fields (redundant facts) with their derivation, so a record conforms only if every present derived field
    equals its derivation from the canonical fields;
  - unknown fields, which are ignored;
  - a short, enumerated list of cross-record rules.

  Anything not in the table is out of scope by definition. An auditor who finds a contradiction that the table does
  not express has found a **requirement change request**, not a defect.
- **Proposed cross-record rules** (all of them):
  - **X1 attempt identity.** One attempt_id per record type. Byte-identical duplicates collapse. Otherwise *every* row
    carrying that id is non-conforming, independent of order.
  - **X2 links.** An owner link (`owner_attempt_id`, a reveal's `attempt_id`) is valid only when the named attempt
    exists, is conforming, is on the same item, and, when the link records a fingerprint, the fingerprints are equal.
    No other field is consulted. `session_id` on a reveal is not read.
  - **X3 canonical PBQ evidence.** The PBQ attempt row is the only PBQ evidence source. A mock's PBQ item contributes
    exposure, and its points are *derived* from the native row (`attempt_id = mock-<started>-<id>`). Without a native
    row, those points are unverifiable: the PBQ item scores 0 for qualification, or the mock does not qualify (owner
    choice, Q7).
  - **X4 legacy rows.** A legacy reveal row (no `attempt_id`) is owned only through the exact `exposure_id` ref
    naming a conforming attempt on the same item. Otherwise it is unowned (Q6).

This is finite, it can be written down in one table, and it makes the auditor's question decidable: "is this record
conforming under the table?". Then:
- if it is not conforming, G0 must hold, and P1 tests that mechanically;
- if it is conforming, the full spec applies;
- if it is conforming but semantically absurd, the table has to change, which is a requirement item.

### 5.3 Is forged-record resistance in scope at all? (requirement question)

- Under W + G0, forged-record resistance means *consistency* only: fail closed, never crash, never order-dependent.
- Findings that need a hand-edited file and satisfy G0 are, by definition, not defects.
- Findings that need a hand-edited file and *violate* G0 are real but low. The q5 crash and the q4 order dependence are
  examples.
- They are low because the person editing the file is the learner affected, and that learner can fabricate evidence
  in easier ways anyway.

This is owner question Q1.

## 6. Proposed convergent correction

The aim is the smallest change that closes *categories*. Each item names the categories it closes and the acceptance
test an auditor can run to confirm closure.

| # | Change | Closes | Size |
|---|---|---|---|
| K1 | **Ratify W + G0** (policy; spec §7.4 rewritten; audit prompt and severity rubric updated: findings that need non-W records are rated against G0 only) | RC-8; stops the unbounded standard (RX-6) | doc only |
| K2 | **Closed schema + `evidence.conforming()`** (the §5.2 tables, X1–X4; derived-field equality replaces sign-conditional checks; `derived_correctness`, `pbq_score_problem`, `pbq_regrade_problem`, `_concept_blocker`, the version check and `conflicting_ids` become rows of the table) | RC-4 (CYC12-04, the class-I part of CYC12-05, CYC11-05/06), RC-2's forged variants (CYC12-02/03), the RC-5 contradiction (CYC12-01), the q5 crash | one module; about 150 lines replaced |
| K3 | **Quarantine at normalisation**: `collect_exposures` / `build_context` produce an `EventLog` in which non-conforming answer rows are already bare exposures; consumers never receive raw rows | RX-1: no consumer can mis-handle a record it never sees; makes the class-I part of CYC12-05 impossible | `evidence.py` plus the call sites in K4 |
| K4 | **One context everywhere** for *evidence* consumers (C3–C5, C7–C11, C13, C14, C17, C18 in §3.2): they take an `EvidenceContext` and its methods (`verdict`, `unit_previous_exposure`, `first_attempt`, `freshness`). Delete `readiness.py:190` item-only previous, mock `others()`, `mastery._previous_exposure`, and per-consumer `unique_attempts` / `UnitIndex`. **Enforced by an AST allowlist test**: outside `evidence.py`, no call to `collect_exposures` / `all_exposures` / `exposure_times` / `UnitIndex` / `unit_map` / `previous_exposure` / `unique_attempts`, except the listed selection-only sites (C6, C16, C19, C20). | RC-3 (CYC12-06; mock freshness); RX-2 | mechanical; about 30 call sites |
| K5 | **Writer closure**: fix W8 (pass `_answered_attempt` + fingerprint at `test_sessions.py:1061`), W9 (fingerprint), W15 (`responses=` at `exam_cli.py:150`, `:282`); X3 makes W16's missing inputs irrelevant. **Enforced by a seven-mode writer test**: drive each mode's real page (Adaptive, Adaptive Quiz, Objective/Domain/Mixed/Custom with immediate and end feedback, Sequential, PBQ Practice, Mock) plus both CLI flows. Assert that every row written is `conforming`, and that every reveal row of an answered item carries its attempt_id and fingerprint. | RC-2 writer variants (MODES11-02); RC-5 migration | small |
| K6 | **Exemption scope as one function** (after the owner answers Q4; independent of B-27): `exempt_showings(owner)` returns the closed set (for example, its open row, its answer row, and its reveal rows before any other event of the unit and within its sitting). `unit_mate_revealed` consults only that set. | RC-1 "which showings" (MODES11-01) | small |
| K7 | **Support definition** (after the owner answers Q3): under Q3(a), `strong_at` is computed from accepted evidence events only, independent of the due date | the class-N part of CYC12-05; the RX-4 contradiction | small |

### 6.1 Acceptance tests (category-closure tests an auditor can run)

All of these are standard-library `unittest` with seeded `random`, no new dependency. Each needs N ≥ 1,000 cases and a
recorded seed.

- **P1 Neutrality (closes RC-4 and RC-2/RC-5 forged variants).**
  - Base histories come from W, written by the production writers under a controlled clock. The round-11 harness and
    the C5 simulation already do this.
  - A mutation grammar M applies single-field changes, deletions and type changes, duplication with an altered
    payload, reordering, ID reuse across items or times, cross-links to other items, and changed derived fields.
  - For every record r and mutation m with `not conforming(m(r))`, every consumer output must be equal to the output
    with the row replaced by a bare exposure at the same time. The consumers checked are mastery levels,
    `learning_state` status, count and due, readiness gates and buckets, tracker accounting, and planner picks.
  - Crashes fail the test.
  - q4 is a working template, and it currently fails (§A5).
- **P2 Order independence.** Any permutation of each file's rows gives identical outputs.
- **P3 Single source (closes RC-3).**
  - For every history in W ∪ M(W), every consumer's "previous non-own exposure", "first attempt" and "fresh" equals
    the context's value.
  - Plus the K4 AST allowlist test.
- **P4 Writer closure (closes RC-2/RC-5 migration).** This is the K5 seven-mode test. In addition: every row written by
  any writer in any mode is conforming, and no row without an owner names an answered attempt.
- **P5 Exemption bound (closes RC-1 "when", after Q4).** For random W-timelines that include late re-displays (results
  re-opened, feedback re-rendered): a sibling answer is accepted only if every mate showing in the gap is in
  `exempt_showings` of a qualifying owner. For a one-member unit, the unit rule equals the same-item rule (spec §5.5).
- **P6 Support (after Q3).** Under Q3(a), support on H equals support on H with all non-evidence rows replaced by bare
  exposures.
- **P7 Time invariance.** This one exists already (Codex: `post_history_time_invariance ... changed_histories 0`) and
  is kept.
- **Mutation sensitivity of the tests themselves.**
  - Deleting any one row of the schema table, or one X-rule, must make P1 or P2 fail on the recorded seed.
  - This proves the tests check the predicate rather than pin instances.

**How an auditor confirms a category is closed.**
1. The property test exists and passes on the recorded seed and on a fresh seed.
2. The schema-row deletion check fails the test, as required.
3. Any new variant the auditor constructs is either:
   - non-conforming, in which case P1/P2 already cover it, and a failure is a real defect that one predicate fix closes
     for the whole class; or
   - conforming, in which case it is a requirement change to the table, not a defect.

## 7. Requirement and policy questions for the owner

B-27, C2, C9 and Option B are **not** resolved here. Q4 is deliberately separate from B-27: B-27 decides *which mate
answers* qualify; Q4 decides *which of a qualifying answer's showings* are exempt. Rule E would make Q4 moot.

| # | Question | Alternatives | Recommendation | Blocks |
|---|---|---|---|---|
| Q1 | **Trust boundary** (spec §7.4, PENDING since investigation #1 §10 Q1) | (a) W + G0 (§5.2); (b) adversarial resistance, which is impossible without a secret (§5.1); (c) W only, with undefined behaviour (crashes allowed) outside it | (a) | K1, K2, K3, the audit rubric |
| Q2 | **What a non-conforming record may affect** | (a) nothing but exposure, not even the review schedule; (b) exposure + schedule (current spec §6.4) | (a): one rule, testable by P1 | K3, P1 |
| Q3 | **Support vs schedule** (CYC12-05): may non-evidence answers change "supported"? | (a) decouple: `strong_at` from accepted evidence only; due dates stay schedule-only; (b) keep the coupling, document that valid non-evidence answers (revealed repeats) can move support in both directions (15 status changes on 48 page-written histories), and delete "never changes displayed support" for class N; (c) exclude non-evidence answers from the schedule, which changes review behaviour and is not recommended | (a) | K7, P6 |
| Q4 | **Exemption showing scope** (MODES11-01; spec §5.4 vs §7.3) | (a) open row + answer + owned reveals before any other event of the unit and within the owner's sitting (round-10 adjacency plus round-11 provenance); (b) any owned reveal at any time (current; contradicts §5.4); (c) open row + answer only, no reveals (stricter; costs honest credit; measure first) | (a): conservative, matches §5.4 text, and preserves round-11 honest credit on the Adaptive page | K6, P5 |
| Q5 | **Redundant MCQ fields** (CYC12-04; spec §2 vs the CYC7-02 test) | (a) the answer is canonical; an unusable answer or a stored `correct` disagreeing with the derivation ⇒ non-conforming (quarantine); (b) the answer is canonical and the stored flag is ignored (a stored miss with the key becomes a correct answer); (c) current: asymmetric | (a); replaces the CYC7-02 "kept as a miss" test | K2 |
| Q6 | **Legacy reveal rows** (pre-round-11, and rows W8/W9 write until fixed) | (a) owned only through the exact `exposure_id` ref naming a conforming same-item attempt, otherwise unowned; (b) also recover through `sitting` (current fallback); (c) all unowned | (a); measure the honest-credit cost on page-written legacy histories first (MODES11 p11/p03b pattern) | X4 |
| Q7 | **Mock PBQ evidence source** (CYC12-01) | (a) native PBQ row only; mock PBQ points derived from it; without a native row, the item scores 0 for qualification; (b) also persist `pbq_inputs` in the mock record and regrade; (c) current reconstruction | (a) | X3 |
| Q8 | **Audit gate** | (a) the severity rubric gets a reachability axis: W-defects by impact; non-W findings capped at low unless they violate G0; PASS = no high or medium in W and P1–P7 green; (b) the current rubric (any medium fails) | (a) | convergence of audits |
| Q9 | **Content-maintenance guard** (the CYC12-05 unknown-version variant reachable without hand edits) | (a) a test that every fingerprint change to a shipped item is accompanied by a revision row (needs a committed fingerprint baseline); (b) accept that edits without a ledger row silently demote learners' old answers to exposure | (a) | none (independent) |

## 8. Recommendation

**Do not start another instance-repair round.** Each repair round so far:
- closed the named instances (Codex verified all six CYC11 reproductions fixed);
- left the category open, because no closed predicate existed to fix;
- in round 11, added fields and therefore new contradiction pairs (RX-3).

A twelfth round of the same shape would be followed by a cycle 13 with new members of RC-1..RC-5. The q4 probe already
produces them.

**May proceed now** (learner-reachable, no policy dependency, conservative or report-only):
- MODES11-02: K5's W8 fix (`test_sessions.py:1061` passes `_answered_attempt(state, index)` and the response's
  fingerprint), with the seven-mode writer test P4.
- CYC12-06: route `repeated_after_gap` through `unit_previous_exposure` as part of K4. It is report-only.
- The CLI `responses=` omissions (W15).

These are writer and consumer migration fixes, and their closure tests (P4, plus the K4 allowlist) are category tests,
not instance tests.

**Must wait for owner decisions:**
- MODES11-01 waits for Q4. It is the only non-conservative, learner-reachable open finding. Until Q4 is answered, the
  conservative interim is option (a) (§7). The owner may approve that interim as an engineering default, because it
  only narrows an exemption that has no policy basis.
- The convergent round K1–K4 waits for Q1, Q2, Q5, Q6 and Q7.
- K7 and CYC12-05 wait for Q3.
- The audit gate change waits for Q8.

**Scope of the next real round**, once Q1–Q8 are answered:
- K1–K7;
- the P1–P7 tests, with seeds recorded and the mutation-sensitivity check;
- a cycle-13 prompt that states W, G0 and the conforming table, and asks the auditor to try to break P1–P7 rather than
  enumerate records.

**Expected effect:**
- CYC12-01..04 and the class-I part of CYC12-05 close as one class through K2/K3;
- CYC12-06 closes through K4;
- MODES11-01 closes through K6;
- MODES11-02 closes through K5;
- the q5 crash closes through K2 (type rows) and P1.

This expected effect is a HYPOTHESIS. It is confirmed if a cycle-13 audit under the same W/G0 rubric finds no new
non-conforming variant that P1/P2 do not already reject.

## Appendix: probe outputs (exact)

**A1. MODES11-01 on the live tree** (`m11review/p16_late_review.py sibling`):

```text
session status: completed
day 10: A's explanation displayed again on opening the page: True
A ledger rows: [('reveal_custom_quiz_immediate', '11-20T09:00', False), ('custom_quiz_review', '11-20T09:00', False), ('reveal_custom_quiz_review', '11-20T09:00', True), ('reveal_custom_quiz_review', '11-30T09:00', True)]
sibling Q4017 answered sure-correct 5 min after A's key was displayed: evidence=None first_attempt=None
  under each EXEMPTION_RULE: {'status_valid': None, 'evidence': None, 'key_honest': None, 'none': 'revealed_repeat'}
  mastery 1.2-C15 {'foundational': 'emerging', 'understanding': 'emerging', 'application': 'none', 'advanced': 'none', 'retention': 'demonstrated', 'pbq': 'none', 'calibration': 'insufficient'}
```

**A2. MODES11-02 on the live tree** (`m11review/p03_session_reveal.py`, last mode shown):

```text
Objective Test answer runs: ['rerun', 'done'] | feedback shown: True
  ledger A: reveal_objective_test_immediate | attempt_id: None | exposure_id: reveal_objective_test_immediate:fc19448db91446f0:0:20261120T0900:Q0082
  ledger A: reveal_objective_test_immediate | attempt_id: 1d49ecc75c7245f6b22909be9dcc55ed | exposure_id: reveal_objective_test_immediate:fc19448db91446f0:0:20261120T0903:Q0082
  A record evidence: None
  sibling B (Adaptive, 13 min after A's honest sure-correct answer): evidence=revealed_repeat first_attempt=prior_exposure
```

**A3. q1_invariant over 48 page-written histories:**

```text
example N 1.1_forgetter 1.1-C05 with rows: learning 2 | rows removed: supported 2
example N 2.1_forgetter 2.1-C01 with rows: learning 2 | rows removed: supported 2
conflicting_ids 0
dup_attempt_ids 0
histories 48
reveal_rows_linked 26887
rows 26887
support_changed_by_class_N 44
support_status_changed_by_class_N:learning->supported 11
support_status_changed_by_class_N:supported->learning 4
verdict_N:revealed_repeat 14546
verdict_ok:None 12341
```

Counters that never fired are absent from the output, so they are 0:
- `unusable_answer_rows`;
- `reveal_rows_legacy_shaped`;
- `reveal_fp_mismatch`;
- any `verdict_I:*`.

The label `learning->supported` reads "without the rejected rows → with them".

**A4. q2_bylearner** (the same 48 histories):

```text
class-N support status changes (learner, without_rejected -> with):
  ('definitions', 'learning', 'supported') 1
  ('forgetter', 'supported', 'learning') 3
  ('improver', 'learning', 'supported') 9
  ('improver', 'supported', 'learning') 1
  ('transfer', 'learning', 'supported') 1
CYC12-06: {'prior_exposure_rows': 22972, 'item_only_bucket': 1721, 'unit_rule_disagrees': 501} units_available: True
```

`item_only_bucket` uses `readiness.py:190`'s rule (own tags excluded, item only, gap ≥ 7 d). `unit_rule_disagrees`
counts the rows where `unit_previous_exposure` is less than 7 d. This is a close proxy: the probe does not apply
readiness's window or canonicalisation.

**A5. q4_mutation** (seed 20261111; 3 page-written histories, one each of transfer, improver and forgetter, first
200 rows; 450 mutations): see the results block below.

```text
violations detail: {'dup_id_other_payload:order_dependent': 42, 'confidence_bad': 29, 'correct_flag_flip': 31, 'fingerprint_int': 10, 'answer_null': 6, 'answer_out_of_range': 3, 'answer_string:crash:TypeError': 2, 'answer_string': 1, 'answer_bool': 1}
operator tried nonconforming violations
  answer_bool                42   42    1
  answer_null                48   48    6
  answer_out_of_range        40   40    3
  answer_string              46   46    3
  concept_other              52   52    0
  confidence_bad             40   40   29
  correct_flag_flip          42   42   31
  dup_id_other_payload       56   56   42
  fingerprint_int            42   42   10
  fingerprint_unknown        42   42    0
```

**What the output means.**
- "Violation" means: the row is non-conforming under the *proposed* closed schema (§5.2), yet a consumer output
  differs from the bare-exposure counterfactual, or the consumer crashes. The outputs compared are `learning_state`
  status and count, mastery levels of the row's concept, and the readiness `unseen_sure` and `by_domain` figures.
- `dup_id_other_payload` checks order independence instead: one duplicate pair in two file orders.

**Results.**
- 8 of 10 operators produce violations.
- `concept_other` (`concept_mismatch`) and `fingerprint_unknown` (the CYC11-05 fix) produce none. Those are the two
  checks that are already symmetric and complete.
- Several violations are *documented current behaviour* that the current spec does not decide:
  - `confidence_bad`: an out-of-enum confidence is read as unknown, then treated as unsure (spec §3);
  - `correct_flag_flip`: a stored miss with the key answer is "kept as a miss" (the CYC7-02 test vs spec §2), and a
    stored-correct wrong answer is blocked but still moves the schedule;
  - `fingerprint_int`: a non-string fingerprint is ignored, so the row is judged as the current version.

  That is the point: each is a variant a cycle-13 auditor could report, and only a closed table (Q5, Q2) turns it from
  a finding into a decided rule.
- `answer_null`, `answer_out_of_range` and `answer_string` are CYC12-04 variants. Two of the `answer_string` cases are
  the q5 crash.
- `dup_id_other_payload` is CYC12-03 (order-dependent in 42 of 56 cases).

**A6. q5_crash** (IMPORTED rows):

```text
string-answer miss verdict: None False
mastery.concept_mastery raised TypeError '<' not supported between instances of 'str' and 'int' | is HistoryFormatError: False
readiness.mcq_evidence ok
```

**A7. q3_mock_pbq** (persisted shapes):

```text
persisted mock record has pbq_inputs: False
native provenance: recorded native status blocker: None
honest by_pbq: {'PBQ-0002': 76.7}
forged mock points + intact native row with responses -> by_pbq: {'PBQ-0002': 100.0}
```
