# Defect register — LATEST: acceptance & pilot-preparation phase (2026-11-08)

Earlier sections below remain the record for the previous runs (also archived in `history/`). All reviewers are
independent AI agents; nothing is human/SME-verified.

## Summary (this phase)
| Source | Crit | High | Med | Low | Info | Status |
|---|---:|---:|---:|---:|---:|---|
| Coverage re-measure (coordinator) | 0 | 0 | 2 | 0 | 0 | fixed (report said 6 easy gaps — actually 15; 7 medium gaps unreported) |
| Acronym semantic review (`final-run/review-acronym-semantics.*`) | 0 | 1* | 2 | 3 | 0 | fixed (*ACR-239 SAN falsely "meets": Subject-Alternative-Name evidence credited to Storage Area Network) |
| High-risk MCQ audit, 100 items (`final-run/review-highrisk-mcq.*`) | 0 | 0 | 2 | 11 | 0 | mediums fixed (Q3283, Q1320); lows open |
| PBQ scoring audit, all 77 (`final-run/review-pbq-scoring.*`) | 0 | 2 | 7 | 10 | 0 | high + medium fixed |
| Acceptance-change review (`final-run/review-acceptance-changes.md`) | 0 | 0 | 2 | 3 | 0 | fixed (AC-01..05) |
| Browser E2E (`browser-test-report.md`) | 0 | 0 | 0 | 2 | 3 | fixed (BR-01..05) |
| Fix-batch review (`final-run/review-ac-ui-fixes.md`) | see file | | | | | see §Final review |

## Fixed this phase
| ID | Sev | Defect | Fix | Evidence |
|---|---|---|---|---|
| CR-1 | med | 15 concepts lacked a reviewed easy item, 7 a reviewed medium item; previous report said "6" | 32 legacy items reviewed (closes 10), 14 gap-fill items (Q3830–Q3843); easy 717/718, medium 718/718 | `acceptance-coverage.json` |
| O-1 | med | One sure-correct item could mark a level "demonstrated" | Mastery policy v2→v4: ≥ 2 distinct reviewed questions per dimension; foundational implied by higher demonstrated dimensions (v3); at_risk cleared only by a different item or after 7 days (v4); derived on read, no migration | `docs/adaptive-policy.md`, `tests/test_mastery.py`, `test_acceptance_review_fixes.py` |
| PS-04/05/06/08/10/18 | high/med | A broad over-permissive rule (`allow user_lan db_server any`) kept 88–95% on rule tables | `RULE_TABLE_OVERPERMISSIVE_CAP = 0.5`; critical pairs still 0; stored scores not regraded (7.61→4.0 of 8) | `tests/test_pbq_scoring_hardening.py`, `docs/pbq-framework.md` |
| PS-01..03 | med | Grader raised on malformed responses in 91 tasks | Malformed input scores 0 | same |
| ACR-239 | high* | Storage Area Network credited with Subject-Alternative-Name evidence | Sense-aware aliases + evidence exclusions; reviewed SAN lesson patch (3.4-C10/C21) + Q3890/Q3891 | `tests/test_acronym_*.py`, `final-run/review-curriculum-patch-san.json` |
| ACR-141/189/142/188/162 | med/low | MAC/PAM mis-mapped; evidence noise; MTTR note | Remapped / excluded / note corrected | acronym inventory data |
| O-3 | low | Q2285, Q2341 mis-mapped | Retired via reviewed revision; reviewed replacements Q3834 (2.4-C24), Q3838 (4.2-C06); history keeps original mapping | `final-run/revisions-acceptance.json` + review; `tests/test_retired_and_review_queue.py` |
| Legacy | med | 33 unreviewed legacy items | 32 reviewed + revised; Q0002 stays unreviewed (excluded from evidence and mocks) | `final-run/revisions-legacy.json` + review |
| HR-01/02, Q3860 | med/low | RPO arithmetic in explanation; implausible distractors; second "Correct…" rationale | Reviewed revision batch acceptance-r1 | same |
| FV-01, FV-02 | low | Unreviewed items due forever; list-valued confidence crash | Never due; `history.clean_attempt` | `tests/test_retired_and_review_queue.py` |
| AC-01 | med | at_risk cleared by re-answering the just-missed item | Policy v4 rule above | regression tests fail on old code |
| AC-02 | med | 41 concepts can never show mastery, unreported | `mastery.reachability()`; shown in Objective Mastery/Readiness, backlog, acceptance matrix | `test_web_br_fixes.py` |
| AC-03..05 | low | Retired items as acronym evidence; PBQ remediation history; doc wording | fixed | tests |
| BR-01..05 | low/info | Raw floats; multiselect click (harness artefact); focus ring; glyph tofu; refresh ends session (answers kept) | fixed / documented | `browser-test-report.md` |

## Open after this phase
| ID | Sev | Item | Why open |
|---|---|---|---|
| G-1 | med (design/content) | Mastery dimension reachability with the live reviewed bank: foundational unreachable for 41 concepts, **understanding for 668**, application for 72, advanced for 678 | Policy is conservative and honest about it (shown to the learner as a bank gap), but "understanding" evidence needs ≥ 2 reviewed easy-scenario/medium-MCQ items per concept, which the bank lacks. Content work or an owner policy decision |
| G-2 | low | 2.1-C07 has no reviewed easy item (legacy review relabelled its easy item) | One-item gap |
| O-4 | low | Q0002 still unreviewed (retirement rolled back: lesson 1.2 uses it as a check) | Owner decision |
| HR lows, PS lows | low | 11 MCQ + 10 PBQ low findings (joke distractors, labels) | Listed in the review files |
| BR-02 | low | Confirm PBQ multiselect opens with one mouse click in a real Windows browser | Manual check |
| CS-10..13, WA-07..12 | low | Carried over (see below) | — |
| Source | — | Official SY0-701 PDF not in the repository (only an agent transcription); 427 definitions and 34 acronym senses are AI-judged, not primary-source verified | Needs the PDF / SME |

---

# Previous: final completion and verification run (2026-11-08)

All findings are from **independent AI-agent reviews** (read-only, separate from implementers) or from tests written
in this run. **No human/SME has reviewed anything.** Severity: critical (data loss/exposure, wrong key) · high
(security, wrong grading, ambiguous key) · medium · low · info. "Verified" = an independent verifier re-ran the
original reproduction against the fixed code (`docs/completion/final-run/review-fix-verification.md`): 20 of 21
items VERIFIED, CS-03 PARTIAL (then completed as FV-03), no regressions; new tests fail when their fix is reverted.

Earlier runs' registers remain authoritative for their own findings: `docs/completion/final-audit.json` (completion
run, PBQ-0042 medium), `docs/phase3/final-report.md`, `docs/qa-audit-2026-11-07.md`.

## Summary
| Source | Critical | High | Medium | Low | Info |
|---|---:|---:|---:|---:|---:|
| Code/security review (`final-run/review-code-security.md`) | 0 | 0 | 3 | 11 | 2 |
| Web-app audit (`final-run/review-web-app.md`) | 0 | 0 | 3 | 8 | 1 |
| Content sample audit, 127 items (`final-run/review-content-sample.md`) | 0 | 0 | 4 | 13 | 0 |
| Learner-scenario tests (`tests/test_final_learner_scenarios.py`) | 0 | 0 | 2 | 0 | 0 |
| Implementer findings this run (F-D01..F-D07) | 0 | 0 | 3 | 4 | 0 |
| Carried over: PBQ-0042 cross-task hint (completion run) | 0 | 0 | 1 | 0 | 0 |

**Open critical/high: none.** Open medium: none (see O-items for decisions and accepted limitations).

## Engine and tool defects (fixed in this run)
| ID | Sev | Component | Defect / reproduction | Fix | Regression test | Status |
|---|---|---|---|---|---|---|
| PBQ-0042 | med | PBQ content | T2 named 7 rows, 5 = T1 answers; "select what T2 names" scored 1.57/5 | Reviewed replacement: T2 lists all 12 rows (`staged-pbq0042-fix.json`, `reviews/review-pbq0042-fix.json`) | `test_new_pbqs.test_every_existing_pbq_would_pass_the_gate` (now asserts no problems) | Fixed |
| F-D01 | low | `pbq.undetected_extra_allows` | Malformed/non-standard rule table returned `[]` ("clean") | `extra_allow_probe_status`; gate fails closed | `FinalRunDefectTests.test_rule_table_that_cannot_be_probed_fails_the_gate` | Fixed |
| F-D02 | low | `pbq._number` | Accepted impossible ISO dates (2027-02-30) | Calendar validation → invalid input | `test_impossible_iso_dates_are_invalid_input` | Fixed |
| F-D03 | low | `tools/replace_pbq.py` | Three non-atomic writes | Per-file temp + fsync + `os.replace`, all outputs prepared first | `AtomicReplaceTests` | Fixed (not transactional across files — see CS-10) |
| F-D04 | low | `tools/new_pbqs.py` leak check | Row IDs named in another task's *choice* labels were not checked | Choice labels included in graded leak check | `test_row_ids_named_in_another_tasks_choices_are_a_graded_leak` | Fixed |
| F-D05 | med | `adaptive_session` stalled-advance | Months-old sure-correct answer cut a returning learner's concept short | `STALLED_ADVANCE_WINDOW` = 30 days | `StalledAdvanceRecencyTests` | Fixed |
| F-D06 | med | `adaptive_session.start` | After a long absence, the most overdue review was not served first if the last attempt (months ago) was a review | Alternation only within `REVIEW_ALTERNATION_WINDOW` = 12 h (a 30-min first attempt broke documented 1-h alternation and was corrected) | `ReviewAlternationAfterAbsenceTests`; `LongAbsenceTests`; existing `ReviewAlternationTests` unchanged and passing | Fixed |
| F-D07 | med | `mock_exam.assemble_form` | Scored mock exams could include the 33 unreviewed legacy MCQs | Pool restricted to independently reviewed / human-verified items | `MockExamReviewedOnlyTests` | Fixed |
| CS-01 | med | PBQ gate | Malformed `permitted_extra_allows` (e.g. `[0]`) disabled the extra-allow gate (fail open) | Shape validation; gate fails closed on probe errors | `tests/test_final_defect_fixes.py` | Fixed |
| CS-02 | med | `learning.learning_state`, web/CLI attempts | Unreviewed MCQ answers counted as "supported" evidence | Excluded from supported/progress/coverage; new attempts on unreviewed items saved `provisional: true` | `test_final_defect_fixes.py` | Fixed |
| CS-03 / FV-03 | med | test suite | Tests wrote into a pre-set `SPE_DATA_DIR` (canary got 103 rows) — learner-data risk. Verifier: the first fix (`tests/__init__.py`) only ran with `-t <repo>`; the documented `discover -s tests` still wrote to the canary (FV-03) | `tests/__init__.py` guard + a per-module guard at the top of all 67 `tests/test_*.py` files; subprocess tests drop it | `test_final_defect_fixes.py`; full-suite canary run without `-t` (see `test-evidence.md`) | Fixed |
| CS-04 | low | CLI (`main`, `study`, `curriculum`) | "²" crashed the quiz (`int()` on Unicode digit) | ASCII-digit validation | `test_final_defect_fixes.py` | Fixed |
| CS-05 | low | `new_pbqs`/`new_items` install | Staged `target` could escape the data folder | Filename regex + resolved-parent check | `test_final_defect_fixes.py`; `test_new_items.py` fixture renamed to a valid target | Fixed |
| CS-06 | low | atomic writers | `mkstemp` set repository files to 0600 (34 files) | Writers preserve the existing mode; 34 files restored to 0644; learner files deliberately stay 0600 | `test_relabel_difficulty.py`, `AtomicReplaceTests` | Fixed |
| CS-07 | low | `save_mock_progress`, generation | Fixed temp name, followed symlinks, no fsync | Shared `history.atomic_write_text` | `test_final_defect_fixes.py` | Fixed |
| CS-08 | low | mastery / adaptive / readiness | Unhashable `question_id` row crashed pages | Non-string IDs skipped | `test_final_defect_fixes.py` | Fixed |
| CS-09 | low | numeric PBQ grading | NaN/inf accepted in answers, tolerances, learner input | Finite-only | `test_final_defect_fixes.py` | Fixed |
| LT-01 | med | `learning.canonical_attempts` | List-valued `concept_id` in history crashed `--adaptive-session` | Non-string concept IDs skipped | `test_final_learner_scenarios.py` (expectedFailure removed) | Fixed |
| LT-02 | med | `progress.build_report` | Knowledge-check attempts counted (one KC miss marked 1.1 weak) | Assessment attempts only, per `docs/progress-and-review.md` | `test_final_learner_scenarios.py` | Fixed |
| WA-01 | med | PBQ Practice page | Partly blank PBQs graded/saved silently | Explicit confirmation required | `tests/test_web_final_fixes.py` | Fixed |
| WA-02 | med | rule-table input | Typos/commas scored 0 and saved; extra words ignored | Strict line validation; errors shown; nothing saved | `test_web_final_fixes.py` | Fixed |
| WA-03 | med | Mock Exam page | Static timer; post-deadline answers silently dropped | Live countdown, 5-min warning, explicit "Time expired" | `test_web_final_fixes.py` | Fixed |
| WA-05 | low | `docs/web-interface.md` | Stale page list and known-gaps | Rewritten (11 pages, Windows/WSL2 launch) | — (doc) | Fixed |
| WA-06 / CS-14 | low | Streamlit launch | localhost bind and telemetry opt-out only applied from repo root | `tools/run_web.sh` passes `--server.address 127.0.0.1 --browser.gatherUsageStats false`; smoke test showed `127.0.0.1:8765` only, health ok | manual smoke test (recorded in `test-evidence.md`) | Fixed |

## Content defects
| ID | Sev | Item | Defect | Fix | Status |
|---|---|---|---|---|---|
| CA-01 | med | Q2011 | Two distractors were the same answer (layers 1–2) | Reviewed revision (`final-run/revisions-final.json`, `review-revisions-final.json`) | Fixed |
| CA-02 | med | Q1705 | "Sanction is non-monetary" over-precise vs curriculum | Reviewed revision (MOST precisely; explanation) | Fixed |
| CA-03 | med | Q1728 | Key over-generalised national vs local law | Option text revised; key index unchanged | Fixed |
| CA-04 | med | Q2285 | DLL hijacking mapped to 2.3-C01 memory injection | Explanation clarified; **mapping still wrong** → O-3 | Partly fixed |
| CA-05..07, CA-13, CA-15 | low | Q0172, Q1204, Q2551, Q2341, Q0040 | Explanation gaps, vague key, unqualified claim, concept mismatch, length cue | Reviewed revisions (Q2341 mapping → O-3) | Fixed / partly |
| Relabel-review notes | low | Q1192, Q1303, Q1112, Q1726, Q1495, Q1831 | Stem/key mismatch, vague wording, GDPR-only rule stated generally, debatable options | Reviewed revisions; Q1825 judged correct (no change) | Fixed |
| CA-10 | low (systemic) | 337 medium items measured as recall | Difficulty labels overstated demand | 307 reviewed relabels (298 medium→easy, 6 hard→medium + 9 legacy); 33 explicitly kept (`final-run/difficulty-relabels.json`) | Fixed |
| CA-08/09 | low | Q2188/Q2160 vs KCs Q2211/Q2203; Q0890/Q0931 vs Q0639/Q0573 | Near-duplicates of knowledge checks / other items | Not changed (separate pools; low impact) | Open (low) |
| CA-11, CA-14 | low | Q1732, Q1787, Q0018; legacy Q0006/7/18/21/26 | Weak distractors; templated selection explanations on unreviewed legacy items | Legacy items now excluded from mock exams (F-D07) and from evidence (CS-02) | Open (low) |
| CA-16, CA-17 | low | PBQ-0022, PBQ-0054 | VPN pool inside VPC CIDR (realism); DOC-08 relies on role reading | Not changed | Open (low) |

## Open items, accepted limitations and owner decisions
| ID | Sev | Item | Why open | Needs |
|---|---|---|---|---|
| O-1 | med (design) | Mastery policy v1 `demonstrated_min_distinct_questions` = 1 for foundational and advanced | Documented as weaker evidence because few such items existed; easy coverage is now 703/718 concepts, so one lucky sure-correct easy/hard item can mark a level demonstrated on day 1 (shown in `ImprovingLearnerTests`). Changing it changes mastery v1 semantics. | Owner decision (with D-1) — recommend 2 for foundational |
| O-2 | low | 6 concepts still without an easy item; 413 without a hard item | Third rework round not run (repeat-decision risk); hard items are not warranted for every concept | Optional future batches (`docs/completion/remaining-work.md`) |
| O-3 | low | Q2285 (→ 2.4-C24 or retire), Q2341 (→ 4.2-C06) concept remaps | `apply_revisions.py` forbids concept changes by design; remap moves historical evidence | Owner decision / a reviewed remap tool |
| FV-01 | low | Spaced Review | An old, unflagged answer on an unreviewed (legacy) item stays due in review forever (pre-CS-02 rows have no `provisional` flag) | Future: drop unreviewed items from the due queue or migrate rows | Open |
| FV-02 | low | history parsing | A hand-edited list-valued `confidence` still crashes most engine paths (pre-existing in HEAD) | Future: type-check `confidence` in `history._usable` | Open |
| CS-10 | low | Installs/replacements not transactional across three files | Per-file atomic only; a crash between files leaves a manifest out of step (detectable by tests) | Accepted |
| CS-11 | low | Leak check is lexical (row-ID regex) | Semantic leaks depend on review | Accepted; reviewers check |
| CS-12 | low | Generation storage ignores `SPE_DATA_DIR`; cache appends can race | Generation is disabled by default, no provider bundled | Fix before enabling generation |
| CS-13 | low | Two browser tabs on one mock exam can lose an answer | Single-user local app | Accepted (documented) |
| CS-15/16 | info | Small validation gaps; dependency pins | — | See review |
| WA-04, WA-07..WA-12 | low/info | Short mocks get 90 min; generic PBQ input labels (a11y); corrupt history hides a saved PBQ result; mock radio fixed at 4 options; mock review lists missed MCQs only; no caching (~2 s page); concept ID shown before answer | Not fixed this run | Optional UI polish |
| D-1 | decision | Mastery v2 activation | `mastery_v2.STATUS = "preview_inactive"`; untouched | Owner approval |
| Rule-table dilution | decision | Product-of-pass-rates partial credit dilutes as deny flows grow | Carried over (`pbq-known-gaps.md`) | Owner decision |
| Dropped PBQ topics | info | WAF tuning, compromised-Linux triage, insider investigation | Model safeguards stopped drafting twice (completion run); not retried | Owner decision |
