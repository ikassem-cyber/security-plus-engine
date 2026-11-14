# Phase 3 final report — remediation, content quality and verification

Date 2026-11-08. Evidence log: `docs/phase3/checklist.md`. Audit being remediated: `docs/audit-phase2/gate5-findings.md`.
All reviews are by independent **AI** agents; agreement between agents is not proof of correctness. **No content is
human- or SME-verified.** Nothing was committed or pushed.

## 1. Batch completion matrix

| Batch | Status | Independent review |
|---|---|---|
| Safety gate | done | baseline hashes, identity guard (`tests/test_question_identity.py`), probes preserved |
| B1 Learner-data integrity | done | reviewed → findings fixed → verified (300 CLI corrupt cases 0 tracebacks; 468 web cases 0 exceptions; 255-record multi-process stress: 0 lost, 0 duplicated) |
| B2 Adaptive intelligence | done | reviewed → findings fixed → verified |
| B3 Readiness validity | done | reviewed → fixed → re-reviewed → fixed (final verification: see §3) |
| B4 PBQ integrity | done | reviewed → fixed → re-reviewed → fixed (final verification: see §3) |
| B5 Reliability and UX | done | reviewed → fixed (final verification: see §3) |
| B6 Reporting and coverage accuracy | done | reviewed → fixed (final verification: see §3) |
| C1 Curriculum and factual verification | partial (bounded) | 40-definition stratified primary-source check by an AI research agent |
| C2 Assessment improvement | partial (bounded) | 8 item revisions reviewed and applied; KC previews recorded open |
| C3 Expert-review preparation | package ready; **human gate PENDING** | no qualified human reviewer available |

## 2. Defect → fix → regression evidence (Phase 2 High/Medium)

| Audit ID | Defect | Fix | Regression test |
|---|---|---|---|
| H1 | CLI quiz/--review overwrote concurrent attempts | `history.append_record` (shared lock, re-read, idempotent `attempt_id`) for every CLI/web writer | `test_b1_integrity` (4-process concurrency, CLI-vs-web interleave) |
| H2 | Review starvation (`due[0]` bank order) | `learning.due_review_queue` most-overdue first + same-sitting block | `test_b2_adaptive.ReviewSelectionTests` |
| H3 | Recall items labelled scenario inflated coverage | `assessment_demand` measured demand drives coverage, backlog, readiness application gate, acronym "applied" | `test_assessment_demand`, `test_coverage_matrix.test_levels`, `test_b3_readiness` |
| H4 | Knowledge checks preview assessments | 35 paraphrase pairs recorded **OPEN** (`docs/phase3/c2/kc-preview-pairs.json`); auto-fix rejected as unsafe | — (open) |
| M1/M2 | Readiness inflation (mock days, guessed first attempts, repeats, short mocks) | sure-correct first attempts, fresh-item retention, first-attempt calibration, full-length validated mocks on distinct days, mock exposure, PBQ validation, `independent_concepts`, EXPERIMENTAL | `test_b3_readiness` (control reaches top verdict; adversarial variants do not) |
| M3 | move_on on first hard success | `prior_levels` | `test_b2_adaptive.AdvancementTests` |
| M4 | PBQ order cues | seeded per-attempt uniform shuffles | `test_b4_pbq_integrity.OrderCueTests` |
| M5 | Over-generous rule grading | critical flows + `critical_pairs` probing; disclosed rule | `test_b4_pbq_integrity.RuleGradingTests` |
| M6 | Stale mock-submit flag | flag always consumed | `test_web_phase1` |
| M7/M8/M9 | CLI PBQ loss, untyped entries, tracebacks | validate before work; strict loader; `main()` wrapper | `test_b1_integrity` |
| M10 | Mock result lost on refresh | past results listed from history | `test_web_phase1` |
| M11 | Alphabetical all-objective order | domain deficit × (1 + miss rate), breadth-first unseen, hand-off | `test_b2_adaptive.DistributionTests`, `BreadthAndTeachingTests` |
| M12 | Q1734 context; absurd distractors | C2-R1 revisions (8 items, IDs/keys unchanged) | `test_question_identity`, `test_objective_modules` |

Low findings fixed are itemised in the checklist (timestamps incl. `Z`, OSError handling, digit keys, future starts,
CLI mock resume, adaptive-session args, LaTeX `$`, multi-tab warning, generation fallback, explanation timings).

## 3. Final automated and independent review results
- Core: `Ran 718 tests … OK (skipped=28)` (skips are Streamlit cases outside `.venv-web`); web: `Ran 25 tests … OK`.
  All runs from a temporary working directory.
- Final independent verification (read-only AI): every fix in §2 verified. PBQ-0001 checked exhaustively (all 512
  single extra allow rules before and after the reference: 0 under- or over-penalised). C1 corrections/upgrades and
  C2-R1 application match their records; identity baseline intact; C3 package blank and PENDING. It found a
  classifier regression ("Which approach BEST fits?" rated understanding), CALC false positives, dropped C1 quotes
  in module sources, an unguarded upgrade list, a validator gap (`any`→`any` pairs) and doc inaccuracies — all fixed
  afterwards (tests added), not re-reviewed. Classifier agreement with a blind AI rating: 75% exact, 98% within one
  level (measured just before the final fix).
- Final runs after those fixes: core `Ran 718 tests … OK (skipped=28)`; web `Ran 25 tests … OK`.

## 4. Official objective and assessment coverage (structural; not learner mastery; not verification)
- 28 objectives, 797 official items transcribed 1:1 from the v5.0 document (hash verified); 712 items map to
  concepts directly, 85 grouping headings via their children; 718 taught concepts.
- 2,611 questions: 1,889 assessments, 722 knowledge checks; 7 PBQs.
- Measured demand of assessments: recall 369, understanding 477, application 885, advanced 158 (heuristic; 75%
  exact agreement with a blind AI rating; advanced is under-detected); 330 items labelled scenario are measured recall.
- Concept levels (demand-based): basic 403, applied 269, deep 46 (label-based reports previously claimed 656 applied).
- Content status: 24 objectives complete_reviewed (AI), 4 complete_unreviewed (Q0001–Q0033 have no review record).

## 5. Remaining content-verification and human-review gaps
- Definitions: 562 of 718 still `official_term_only` (AI-written, unverified). C1 checked 40 (18 verified and
  upgraded, 17 partial — 7 corrected, 10 unsourced details — 5 unverifiable); extrapolation suggests most are
  defensible but imprecision of the "observe only / actively blocks" kind is likely elsewhere.
- Acronyms: 34 ambiguous/unresolved rows; CTM (official expansion "Counter Mode"; standard abbreviation CTR, NIST uses
  CTM for something else) and ISO ("International Standards Organization" vs International Organization for
  Standardization) recommended for 1.4-C14 and 5.1-C32 — not remapped (uncertain; for human review).
- Assessments: 35 knowledge-check previews open; 9 application-demand assessments are top priority.
- Depth: backlog (measured demand) — scenario diversity 403 concepts, foundational 176, advanced-demand candidates
  571 (Phase 2 estimate ~145 warranted), PBQ 93.
- **Human/SME review: none.** Package `docs/phase3/c3/review-package.{md,csv}` (146 items: 60 representative, 23
  difficult keys incl. 8 revised, 22 technical claims, 7 PBQs, 34 acronyms) awaits a qualified reviewer.

## 6. Learner-data integrity
- `data/user/progress.json` 5bc5c31d…57ec and `study_history.json` aa06d385…750a unchanged from the Phase 2
  baseline to the end of Phase 3; no files added there. All tests and probes ran from temp working directories.
- Historical question IDs, answer keys, concepts and purposes unchanged (`tests/test_question_identity.py`).

## 7. Git status
- HEAD `e2a0ca0` (unchanged); 182 working-tree entries (Phase 1–3 work and audit evidence), all uncommitted, nothing pushed.

## 8. Release-candidate readiness assessment
**Ready for a limited learner pilot (web interface), not a release candidate for general use.**
- Met: learner-data integrity; adaptive loop (reviews, advancement, breadth, domain balance); readiness inflation
  paths closed in adversarial tests; PBQ cue/leak/critical-failure fixes; robust error handling.
- Conditions: readiness remains EXPERIMENTAL (unvalidated against real outcomes); content is AI-reviewed only;
  learners should be told so.
- Not met for a release candidate: human/SME review (C3 pending); 562 unverified definitions; open decision D-1
  (mastery dimensions still map by labels); knowledge-check previews; under-detection of advanced demand.

Residual (documented, not fixed): a hand-edited mock record's claimed percent is trusted over its item rows; a mock
with a naive `submitted_at` gives no exposure; readiness first attempts are ordered by (editable) timestamps; mastery
dimensions remain label-based (D-1); weak-domain sessions are review-heavy; `start()` can take ~5 s when every item
is inside its 24 h cooldown; generation requests have no consumer.

## 9. Phase 4 independent validation — exact instructions
1. Baseline: `sha256sum data/user/*`; `git status --short | wc -l`; run suites from a temp cwd:
   `T=$(mktemp -d); cd $T && PYTHONPATH=<repo>/src:<repo> python3 -m unittest discover -s <repo>/tests -t <repo> < /dev/null`
   and `<repo>/.venv-web/bin/python -m unittest tests.test_web_app tests.test_web_phase1`.
2. Re-run the preserved audit probes (`docs/audit-phase2/probes/`, read each first; temp cwd only) and the Phase 3
   probes; confirm each Phase 2 High/Medium is fixed (§2) and look for regressions.
3. Decide D-1 (re-type recall items so mastery dimensions follow demand, or keep labels).
4. Obtain a qualified human reviewer for `docs/phase3/c3/review-package.csv`; record name, qualification, date and
   verdicts; only then mark reviewed items `human_verified` (bank loader enforces `independently_verified`).
5. Pilot with a small group (web only), collect anonymised outcomes with consent, and only then calibrate readiness.
6. Content: rewrite the 35 KC previews (start with the 9 application-demand pairs), verify more definitions by risk
   stratum, add warranted hard items and composite PBQs per `docs/content-backlog.md`.
