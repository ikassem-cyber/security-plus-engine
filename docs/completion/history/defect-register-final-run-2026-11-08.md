# Defect register — final completion and verification run (2026-11-08)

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
