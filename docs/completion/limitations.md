# Known limitations (as of 2026-11-11)

Written by Claude Code (AI agent) from the repository files cited on each line. Counts were re-derived from those files
on 2026-11-11, not copied from summaries. Nothing here has been reviewed by a human or a subject-matter expert (SME).
This document describes limits. It does not resolve open decisions and does not mark any defect as fixed.

## 1. Content: definition verification (CX-8)

Sources: `docs/completion/cx8/d1-verification.json` … `d5-verification.json` (first pass),
`unverified-pass2.json` / `.md` (second pass over the first-pass UNVERIFIED records), `status-updates.json`
(approved changes layered on top; the rule in that file is "effective status = to_status here, else the original
record"), `inventory.md`.

**Scope.** There are 718 lesson definitions. The blueprint lists 719 concepts; 4.1-C01, the reserved historical HTTPS
concept, has no lesson definition (`inventory.md`). Every check was an AI-agent source search with script-matched
quotes. It is not SME verification (every CX-8 file says so).

**Current effective status (re-derived 2026-11-11):**

| Layer | VERIFIED | PARTIALLY VERIFIED | CONTRADICTED | UNVERIFIED | Total |
|---|---|---|---|---|---|
| First pass (d1–d5) | 350 | 239 | 1 | 128 | 718 |
| + second pass (`unverified-pass2.json`: 7 VERIFIED, 26 PARTIAL, 95 still UNVERIFIED) | 357 | 265 | 1 | 95 | 718 |
| + approved status updates (`status-updates.json`, 7 changes) = **current** | **355** | **268** | **0** | **95** | 718 |

**Discrepancy with earlier summaries.** The earlier figures (357 VERIFIED, 265 PARTIAL, 95 UNVERIFIED, 65
CompTIA-only, in `resume-checkpoint.md`) are the state *after pass 2 and before the status updates*. The status
updates then changed these:

- 1.2-C37 and 2.4-C39: VERIFIED → PARTIALLY VERIFIED (independent re-check; `independent-recheck.md`);
- 2.5-C13: PARTIALLY VERIFIED. Pass 2 had recorded it as VERIFIED. `status-updates.json` records the change as
  "UNVERIFIED → PARTIALLY VERIFIED" against the first-pass record, so the two files disagree about this one concept.
  The layered rule gives PARTIALLY VERIFIED;
- 4.6-C25: PARTIALLY → VERIFIED, after its definition was edited;
- 4.1-C20 (CYOD): CONTRADICTED → PARTIALLY VERIFIED. The lesson was corrected to a neutral definition
  (`conflicts/cyod.md`);
- 5.5-C01 and 4.6-C14: holds with no net change.

Net effect: VERIFIED −2 (357 → 355), PARTIAL +3 (265 → 268), CONTRADICTED −1 (1 → 0). UNVERIFIED (95) and
CompTIA-only (65) are unchanged.

A second, smaller discrepancy: `unverified-pass2-progress.md` gives the 128 first-pass UNVERIFIED records by domain as
"D1 18, D2 30, D3 23, D4 41, D5 16". The records themselves (and pass 2's own `domain` fields) give D1 18, D2 24,
D3 17, D4 41, D5 28. The total of 128 is the same either way.

**The 95 UNVERIFIED definitions, by reason** (`unverified-pass2.json` `unverified_reason_category`; the count agrees
with the `comptia_specific_no_primary_definition` flag):

| Reason | Count | Meaning (from `unverified-pass2.md`) |
|---|---|---|
| CompTIA-only label (`comptia_label_no_primary_definition`) | **65** | A CompTIA SY0-701 heading or label term, such as 4.7-C14 "Employee retention" or 5.2-C21 "Expansionary". No public primary source defines it as a term. The fix is an explicit lesson note ("CompTIA SY0-701 exam term; no primary-source definition"), not a citation. A made-up citation is not acceptable |
| No primary source located | 18 | A general term for which pass 2 found no inspectable primary-source definition |
| Candidate source inaccessible | 8 | A likely official source refused automated fetch (DoD UFC 4-021-02, NSA Network Infrastructure Security Guide, Cisco IOS hardening guide, Wi-Fi Alliance WPA3 specification: 403, login or 503). Nothing is claimed from them |
| Context only, no definition | 4 | The inspected sources use the term but never define it |

- **Not yet applied.** On 2026-11-11 the curriculum files (`src/security_plus_engine/data/curriculum/objective_*.json`)
  contained neither the suggested limitation wording nor "no primary-source definition", so the 65 CompTIA-only
  lessons do not yet say this to the learner. `blocking-defects.md` B-12 lists "document 95 UNVERIFIED (65
  CompTIA-only) as limitations" as remaining work. This section is that documentation; the lesson wording is still
  outstanding.
- **Correction (2026-11-12, coordinator, code-verified).** The "not yet applied" point above checked only the JSON
  text. All 65 CompTIA-only concepts have `definition_basis: "official_term_only"` (as do 427 of the 718 lesson
  definitions), and the learner IS told: `curriculum.definition_note` returns OFFICIAL_TERM_NOTE ("this definition is
  written from common usage; the official objectives name the term but do not define it.",
  `curriculum.py:30-31`, `:43-51`), shown on the Study page under each such definition (`web_app.py:321-323`) and in
  the CLI lesson text (`curriculum.py`, "Note: ..."). What remains is wording only: the note does not say that no
  public primary source defines the term either. Treat it as satisfied in substance; a wording change is optional.
- **PARTIALLY VERIFIED (268).** Partial means the source supports only part of the lesson text. Evidence that comes
  only from vendor documentation (Microsoft Learn, AWS, systemd) is capped at PARTIAL (`unverified-pass2.md`).
- **Source caveats** (`unverified-pass2.md`):
  - NIST SP 800-30 (2002) is withdrawn, and its control taxonomy is historical.
  - NIST IR 8496 is an initial public draft.
  - The cited statutes are US-specific.
- **Flagged ambiguities** (`unverified-pass2.md`, `conflicts/batch2.md`):
  - 4.6-C14 rule-based access control: the sources use the term in two senses. A cue was added; the status is held at
    PARTIAL.
  - 4.3-C20 / 5.2-C16 exposure factor: a terminology disagreement with NISTIR 8286 remains.
  - 3.4-C15 parallel processing: two valid readings. The lesson is kept and a cue was added.

## 2. Open content gaps

Sources: `docs/completion/resume-checkpoint.md` (gap p2 r3 / p3 r2 entries and the 5.1-C20 fix entry),
`docs/completion/staged/gap-d235-p2-r3-review.md`, `gap-d235-p3-r2-review.md`, `gap-d235-p2-r1/r2-review.json`.

Each of these items was drafted to give a concept level a second independent item. Each failed its final AI review
round and was **not installed**. They are recorded as open content gaps rather than forced in.

| Item | Concept : level | Final verdict | Reason (abridged from the review) | Status |
|---|---|---|---|---|
| Q7003 | 3.4-C15 Parallel processing : foundational | revise, final round (p2 r3) | Rule B clause 3: the key is near-verbatim Q2477's key, so recalling Q2477 answers it | OPEN gap; not installed |
| Q7034 | 5.3-C10 MOU : foundational | revise, final round (p2 r3) | GROUPED: "cannot sign a legal contract" leaves the only non-binding option, the same discriminator as Q1666/Q1693 | OPEN gap; not installed |
| Q7036 | 5.3-C10 MOU : application | revise, final round (p2 r3) | The independence defect was fixed, but the decision depends only on data-minimisation reasoning, nothing MOU-specific, so it gives no 5.3-C10 evidence | OPEN gap; not installed |
| Q7152 | 5.1-C20 Local/regional : foundational | **reject** (p3 r2) | GROUPED: the same decisive clue and key as Q1487/Q1467/KC Q1522 ("state rule → local/regional") | OPEN gap; not installed |

- Q7013 (5.1-C20 understanding) was also left out. It was superseded by Q7190, which was independently approved and
  installed (`resume-checkpoint.md`).
- The checkpoint records that "none blocks reachability per FA02". That is a structural test result
  (`tests/test_final_audit_fixes.py`). It does not mean the gap is filled.

## 3. Verification level

- **All review is AI-agent review.** Every reviewer was an independent AI agent; "no human/SME has reviewed anything"
  (`docs/completion/final-report.md`). L3 means independent AI-agent review, not SME verification (`CLAUDE.md`).
- **The C3 human gate is PENDING.** The expert-review package exists ("package ready; human gate PENDING", no qualified
  human reviewer available). Nothing is marked `human_verified` (`docs/phase3/final-report.md`).
- **Synthetic learners are not real learners.** The mastery-validity simulations are "scripted behaviour, NOT real
  learners". The adaptive runs cover 6 of 28 objectives, and PBQ evidence is not simulated
  (`docs/completion/mastery-validity/report.md`; also `docs/learner-simulations.md` and
  `mastery-repair/round11-b27-measurements.md`).
- **Mock exam and readiness are EXPERIMENTAL.**
  - Readiness is "EXPERIMENTAL engine heuristics, not validated against real exam outcomes"
    (`src/security_plus_engine/readiness.py`; Readiness and Readiness Tracker pages in `web_app.py`).
  - The mock gives a raw percentage, "not a CompTIA scaled score or a pass prediction". CompTIA's scoring and PBQ
    distribution are not reproduced (`web_app.py` `MOCK_MODE_NOTE`, `mock_exam.py` `scoring_note`).
  - The Study Planner shows the readiness verdict as "(experimental)".
- **Personal exam readiness: NOT VERIFIED** (`docs/completion/final-report.md`, verdicts). The final report is dated
  2026-11-08. The later blocking-defect register (§7) lists open defects that postdate its other verdicts.
- **UAT:** the B-18 automated checks (`docs/completion/uat/automated-uat.md`) are automated, not human acceptance. The
  manual checklist has not been performed.

## 4. Coverage

Sources: `docs/completion/coverage/reconciliation-report.md`, `independent-verification.md`.

- The engine's official-item inventory (797 items, 327 acronym rows) was built from **CompTIA SY0-701 Exam Objectives
  Version 5.0** (sha256 `64e5a75d…690eba`, fetched from CompTIA's asset URL). It matches v5.0 exactly (0
  discrepancies).
- The only objectives PDF in the repository, `docs/references/sy0-701-official-exam-objectives-v2.pdf`, is the earlier
  **Version 2.0** (created 2023-03-20). Against v2.0 there are 13 discrepancy rows (D-01…D-13), all CompTIA edits
  between editions:
  - v2.0 has an extra "Target of evaluation (TOE)" item and acronym;
  - Policy Engine and Policy Administrator sit under a different parent;
  - "Secured zones" became "Implicit trust zones" (the origin of the C15 correction);
  - "Temporal accounts" became "Ephemeral credentials".
- v5.0 itself is not stored in the repo, and no CompTIA changelog was inspected. Which edition CompTIA treats as in
  force for current delivery was not confirmed beyond "v5.0 is what the official URL serves today".
- Coverage checks are about term presence and mapping only, not definition accuracy (`independent-verification.md`).
- Both checks are AI-agent work. Page rendering was not possible, so layout was judged from text coordinates.
- Exam timing context (`CLAUDE.md`): Security+ V8 expected about 2026-11-17; SY0-701 English retires 2027-06-11.

## 5. Question independence (Rule B)

Source: `docs/completion/independence/standard.md`, plus `mastery-repair/evidence-spec.md` §15.

- **AI judges.** Pair verdicts (same evidence family or independent) come from AI judges and AI screeners.
  - Qualification results are provisional, and one judge was blocked (J2: 1 false-independent).
  - Technical blinding of the answer key was not verified. The rule is "never claim technical blinding without
    verification".
  - Second-pass judges for chunks 2–8 were screeners, not qualified adjudicators (Option C).
  - The follow-up spot-check is "NOT technically blinded".
- **Conservative grouping.**
  - Ambiguous and Pattern-P pairs stay FLAGGED and GROUPED (one family, no extra credit) until resolved.
  - Families are connected components over binding edges, so an indirect chain keeps items together even when a direct
    pair was judged independent.
  - This errs toward *less* credit (over-grouping), not false mastery. It does not prove semantic equivalence.
  - Independence means eligibility only, never mastery ("Independence ≠ mastery").
- **Pending Option B extension.**
  - The bounded tie-break (Option B) was authorised for the 67 disputed D1/D4 links only: 53 removed, 14 retained.
  - In D2/3/5 every GROUPED or ambiguous link stays binding. 207 D2/3/5 concept levels are below 2 units: 132 caused
    only by AMBIGUOUS links, 43 only by the 105 low-confidence or unadjudicated links, and 75 even with SAME edges alone.
  - Extending Option B is an **owner decision**, not taken (evidence-spec §15). The default, A, writes gap items instead.

## 6. Owner-pending mastery-policy questions (not resolved here)

Source: `docs/completion/mastery-repair/evidence-spec.md` §12–§15, `round11-b27-measurements.md`. They are described
neutrally. The current authorised behaviour stays in place until the owner rules.

- **B-27 / MODES10-01 (§12): which unit-mate answers may use the family own-answer exemption?**
  - *Current behaviour (rule A):* a sure, status-valid, re-derived-correct mate answer exempts its own showings, even
    when it is itself a revealed repeat.
  - *Options:* A keep; B strict (the mate answer must itself be evidence); C key-honest; D accept as a documented
    limitation; E no exemption (in the measurements).
  - *Measurements* (48 synthetic page-written runs, 11,996 honest sure-correct answers): versus A, B blocks 354 honest
    answers, C 96 and E 528. Memoriser in-gap acceptances fall from 14–28 under A to 0–3 under B, C or E.
  - The owner's condition for C as the interim rule (0 honest answers blocked) was not met, so rule A stays installed.
- **B-28 / U1 (blocking-defects.md):** same-item key laundering (guess A → sure A as a revealed repeat → never-shown
  sibling C accepted). This is timeline T2 in the same tables. Rule A accepts it; B, C and E block it. It is open and
  tied to the B-27 decision.
- **C9 (§13): do keys remembered ≥ 7 days count as delayed retrieval?**
  - *Current behaviour:* yes. A same-item sure-correct re-answer ≥ 7 days after the previous non-own exposure counts
    as fresh spaced evidence.
  - *Trade-off:* the engine cannot tell long-term key memory from retrieval.
  - *Options:* A keep; B remove same-item delayed marks for spacing; C require a different unit for the second mark;
    D a longer threshold (a new threshold, which needs approval).
  - The spec defers the decision until CYC11-01 is fixed and the adaptive memoriser is re-measured.
- **C2 (§14): no accuracy-ratio rule.**
  - *Current behaviour:* "demonstrated" means two spaced, independent, confident successes. Misses before them are
    cleared; later misses block. A mixed learner can therefore be promoted (the scripted 50 %-sure learner reached
    593 demonstrated pairs).
  - *Options:* A keep; B add a ratio (a new threshold); C show a consistency indicator without gating.
- **Option B extension to D2/3/5 (§15):** see §5 above.

## 7. Known open blocking defects

The definitive list is `docs/completion/blocking-defects.md`. It is not restated here, and nothing in this document
changes its status. As recorded there on 2026-11-11:

- Only B-10 is marked CLOSED. Every other row is open, paused, a not-yet-accepted requirement (B-14–B-19, including
  this B-18 UAT preparation), or marked "FIXED … awaiting independent verification".
- The rows for B-01–B-03 and B-05 still read "awaiting independent verification". For B-06–B-08 the register's
  history notes say "verified fixed by Claude M7 re-review" (2026-11-10), but the rows themselves were not updated.
- B-29 (Codex cycle 12 FAIL) and B-30 are PAUSED pending root-cause investigation #2 and the owner's B-27 decision.
  B-27 and B-28 are open (§6).

The evidence core (`src/security_plus_engine/`) is under separate investigation and repair. Until the register shows
the blockers closed by independent verification, mastery, readiness and evidence counts should be read as provisional.
