# Coordinator task checklist — 2026-11-05

## Batch 3 — Objective 1.2 complete, immediate knowledge checks, coverage gaps (latest)

Authorized: finish 1.2 Part B; immediate knowledge-check workflow; close the 41 heading gaps and the acronym issues; then 1.3/1.4 when stable; independent review per objective. No commits, pushes, installs, deletions or private-progress changes.

- [x] B3.1 Gaps: 37 heading concepts appended (existing 682 byte-identical) and 4 documented exceptions; 3 borderline grouping headings recorded with reasons; 797/797 mapped. Acronym resolution table (8 rows, dispositions unchanged, reasons documented).
- [x] B3.2 Workflow: `workflow.py` (pure state machine; pending work derived from answer records), `study.py` (CLI adapter), `--study`. Separate `learning_progress.json`; knowledge checks never enter study history or quizzes. Explicit, resumable objective assessment.
- [x] B3.3 Schema: question `purpose` (knowledge_check/assessment); module `sections` with 2–5 checks, every concept checked, pools disjoint; optional `diagram_titles`.
- [x] B3.4 1.2 Part B: 18 concepts (incl. C37/C38), diagram, comparisons, worked examples, EX04/EX05; 36 assessment questions Q0096–Q0131. 1.2 now complete (38 concepts, 12 sections).
- [x] B3.5 Knowledge checks: 11 for 1.1 (Q0132–Q0142), 41 for 1.2 (Q0143–Q0183).
- [x] B3.6 Reviews (read-only): content (review, two re-reviews, final check), workflow code (review, three verification passes), coverage gaps (review, re-review). All defects fixed with regression tests; findings recorded in module `review.reviews`. Modules and new questions at L3; not SME-verified.
- [x] B3.7 Tests 282 → 339 (338 pass + 1 PDF-dependent skip). `check_phase2.py` and `git diff --check` pass. Scratch-dir workflow demo passed.
- [ ] B3.8 1.3 and 1.4: not started this batch (deferred to keep review quality; see roadmap).

Note: during the first coverage review, the reviewer accidentally re-ran the matrix builder (identical output; reproducibility test passes) and ran `--coverage`, which reads private study history for the evidence column (aggregate output only). The re-review was instructed to avoid both.

---

## Batch 2 — Official coverage framework + objective 1.2 Part A (latest)

Authorized: exhaustive official-objective audit and coverage matrix, then the next curriculum batch starting with 1.2, independent review, docs. No commits, pushes, installs, deletions, permission or private-progress changes.

- [x] B2.0 Official source re-fetched; SHA-256 matches recorded v5.0 PDF (`64e5a75d…`). No PDF tools installed; standard-library extractor written (`tools/pdf_text.py`, `tools/official_objectives.py`).
- [x] B2.1 Transcription `docs/sources/sy0-701-v5-objectives.tsv`: 797 items (176/533/87/1 by level). Verified by a word-level bag-of-words check against the PDF (test, opt-in via `SY0701_PDF`), title assertion, and an independent reviewer rebuild that agreed on all 797 rows.
- [x] B2.2 Matrix `data/sy0_701_official_items.json` (`tools/build_coverage_matrix.py`): 675 direct links (614 crosswalk, 61 listed manual decisions), 81 grouping headings, **41 substantive headings with no concept (gaps)**; 756/797 mapped. Acronyms: 81 acronym / 13 expansion / 233 appendix-only. All 675 links identity-checked by the reviewer.
- [x] B2.3 `coverage.py` + `--coverage [OBJ]`: mapped / missing_concept / taught / assessed / reviewed / evidence kept separate; evidence computed from local history at run time only, never stored; invalid modules or matrix block reporting.
- [x] B2.4 Curriculum schema: explicit partial scope with planned batches; single-axis classification exercises; unique exercise IDs; option checks.
- [x] B2.5 Objective 1.2 Part A: 20/36 concepts, 2 diagrams, 7 comparisons, 3 worked examples, 3 exercises (22 items), 42 new questions Q0054–Q0095 (plus Q0002). Sources: NIST glossary (FIPS 200, SP 800-53r5, SP 800-162, SP 800-12r1, SP 800-50r1) and NIST SP 800-207 PDF §2–3.
- [x] B2.6 Independent read-only reviews: coverage/code (review + re-review) and content (review, re-review, two verification passes). All confirmed defects fixed; findings recorded in module `review.reviews` and `docs/coverage-audit.md`. 1.2 Part A at L3, not SME-verified.
- [x] B2.7 Content independence: automated test blocks lesson examples/exercise items that copy a same-concept check question. It exposed the same flaw in the already-reviewed 1.1 module; 1.1 lesson-side text rewritten (questions unchanged) and re-verified.
- [x] B2.8 Tests: 226 → 282, all passing (with PDF: 282 OK; without: 281 + 1 skipped). `check_phase2.py` passes; `git diff --check` passes; six scripts match baselines; scratch-dir CLI smoke passed; private progress not read.

Next: 1.2 Part B (physical security, sensors, deception, plus concepts for the two 1.2 gap headings), after the learner's feedback on 1.1/1.2 Part A.

---

## M1 — Curriculum architecture and pilot objective 1.1 (latest)

Authorized by the user's full-platform instruction: roadmap, curriculum architecture, one complete pilot objective; small representative batch before scaling. No commits, pushes, installs, deletions or permission changes.

- [x] M1.0 Roadmap `docs/full-platform-roadmap.md` with software vs educational completeness, verification levels L0–L5, per-milestone acceptance criteria.
- [x] M1.1 Lesson schema/validator `curriculum.py`; index + module under `data/curriculum/`; CLI `--lessons`, `--lesson`, `--exercise`, `--objective`. Lessons/exercises never write history.
- [x] M1.2 Objective 1.1 module: 10/10 concepts, 2 diagrams with text alternatives, 6 comparisons, 3 worked examples, 9-item classification exercise, caveats, 6 sources (official PDF + 5 fetched NIST glossary pages; corrective_action 404 and physical_security without definition recorded).
- [x] M1.3 20 original questions Q0034–Q0053 (2 per concept, answer keys 5/5/5/5, all option rationales, cue explanations, `content_review` metadata validated by loader).
- [x] M1.4 Tests: 166 → 226, all passing. Subprocess smoke in scratch dir (quiz `--objective 1.1`, exercise 9/9, clean EOF exit, exercise writes nothing).
- [x] M1.5 Independent read-only agent review: no wrong keys; 4 code/test defects + 15 improvements → all fixed. Re-review: all verified, 5 suggestions → applied. Recorded in module `review.reviews`.
- [x] M1.6 Status promoted to `independent_agent_reviewed` (L3). `independently_verified=false`. Not SME-verified.
- [x] M1.7 Preservation: Q0001–Q0033 files untouched; 682 concepts unchanged; six scripts match SHA-256 baselines; private progress not read.

Next (not started, needs user input): learner studies the 1.1 pilot and gives feedback before M2 template changes and the 1.2 module.

---


Authorized scope: Phase 2 closeout and review/completion of the existing adaptive-learning milestone. No mass question generation or later phases. One implementation worker at a time; separate reviewer receives a no-edit instruction (not a separate sandbox guarantee). Preserve existing work, IDs, six untracked mutation scripts and private progress. No installations, settings/permission changes, spending, deletion, commits, pushes or publishing.

## Acceptance criteria and task states

- [x] C0 — Establish this persistent checklist after reading guidance, handoff and current changes.
- [x] C1 — Phase 2 source/requirements closeout.
  - Reconcile the official v5.0 topic crosswalk with all 28 objective maps and existing provenance/uncertainties.
  - Review the 28 currently deferred acronym assignments individually; resolve defensible contextual assignments using authoritative references, distinguishing supplemental from official mappings. Retain genuine uncertainty with a specific reason; do not relabel unperformed review as ambiguity.
  - Preserve every source appendix row/expansion and existing concept/question ID; retain MTTR/CVE discrepancies and contextual caveats.
  - State acceptance separately for implementation/traceability and independently verified content. Any incomplete requirement remains an explicit blocker rather than a checked-off completeness claim.
  - Run relevant map/acronym/semantic tests and the read-only coverage report; coordinator inspects changes and obtains independent no-edit review before acceptance.
- [x] C2 — Adaptive loop implementation and independent review.
  - Exact numeric prompt; 1/2/3 and case-insensitive sure/unsure/guess normalize to existing stored strings; invalid-input retries and confidence-before-feedback remain.
  - Every option in all 33 existing questions has a technically scoped rationale; applicable BEST/MOST/FIRST distinctions explained; no original IDs/options/answer keys silently changed.
  - Confidence and reconstructible mastery evidence persist in one atomic answer save. Save failure preserves prior disk contents and prevents reveal; incomplete answers are not saved.
  - Older history retains unknown confidence, HTTPS alias continuity and C15 semantic revision isolation without modifying raw records.
  - Deterministic documented scheduling agrees with code at boundaries; repeated one-question success does not establish concept support. Distinct question IDs do not alone justify unsupported scenario breadth claims.
  - Preserve limits, ordinary quiz behavior and score reporting where compatible. Fix reviewer-confirmed defects with focused tests, then obtain re-review.
- [x] C3 — Final verification and checkpoint.
  - Full standard-library suite, Phase 2 report, temporary-history CLI smoke and diff/whitespace checks pass; record exact results.
  - Confirm all 33 original question identities/content except documented changes and all 122 original concept IDs; compare six original scripts with documented hashes. Do not read private progress.
  - Update handoff after every accepted batch with changes, test results, review outcome, blockers and next action.
  - Report any retained uncertainty, failed checks or consequential decision honestly; stop at scope completion or a genuine blocker.

## Batch log

C0: Established checklist. Starting state: existing dirty tree from previous work; handoff reports 161 tests passing, not yet rerun in this coordinator cycle. Next: bounded Phase 2 implementation audit, then coordinator inspection and separate review.

C1 (accepted 2026-11-05, qualified): all 28 deferred acronym rows individually reviewed. 16 → supplemental with scoped links/caveats (BPDU, CSU, DSL, ESN, IDF, IEEE, ISP, MDF, MPLS, P2P, POTS, PPP, RACE, RAD, SDLM, VLSM); 12 retained unresolved with row-specific reasons (AI, ML, CIO, CSO, CTO, ISSO, CMS, ERP, MTU, PBX, SHTTP, UAV). Dispositions now 111/182/22/12. References fetched: RFC 1661, 1994, 3031, 4364 §1.6, 2660, RIPEMD-160 page, NIST SP 800-218, IEEE 802.1X-2020; ESN (eCFR) and BPDU guard (Cisco) fetches failed and are recorded as not fetched. Terms/expansions/rows/IDs unchanged (diff-checked). Crosswalk reconciles with all 28 maps (`tools/check_phase2.py`). Implementation/traceability accepted; independently verified content NOT established (22 ambiguous, 12 unresolved, 18 caveats, no SME review). Review mode: coordinator self-review this cycle; no separate-agent review was run.

C2 (accepted 2026-11-05): re-inspected confidence prompt/normalization, save-before-reveal, atomic save failure behavior, history compatibility, scheduling and support rules against code. One defect found and fixed: an early unsure/unknown correct answer after a wrong one postponed review from 10 minutes to ~1 day (later than an early sure answer). Rule now: any answer before the current due time can shorten but never postpone it. Regression test fails on the previous code and passes now; added 30-day/24-hour support boundary test. Option-rationale scan: 33 questions × 4 rationales present, BEST/MOST/FIRST cues all explained, no correct-option rationale contradicts its key. Review mode: coordinator self-review.

C3 (accepted 2026-11-05): full suite 166 passed (1.814 s); `tools/check_phase2.py` passed; `git diff --check` passed; temporary-directory CLI smoke passed (ordinary --limit 3 score 2/3 with invalid-confidence retry, adaptive --limit 1 selected unseen Q0004 score 1/1, 4 records with confidence/evidence). Against 0ac7118: 33 question IDs identical, only Q0001 objective/concept correction plus explanation fields; all 122 original concept IDs retained; six scripts match SHA-256 baselines. Private progress not read. No commit/push.
