# Architectural and release assessment

Date: 2026-11-11. The coordinator wrote this at the owner's request after the MODES13 review. Every audit cycle and
implementation round is paused: Codex has used 14 of its 18 cycles, and the stop rules still apply.

This assessment changes no code, no learner data and no feature. It decides nothing on the owner's behalf. Release 1
below is a recommendation that needs the owner's approval.

## 0. Evidence base (reproducible)

| # | Evidence | Command / source | Result |
|---|---|---|---|
| E1 | Study-core test set: 19 modules covering answer keys, item validation, cue guard, identity, history and persistence, PBQ scoring and integrity, fixed-form sessions, web service and pages | `PYTHONPATH=<repo>/src:<repo> <repo>/.venv-web/bin/python -m unittest tests.test_question_integrity tests.test_question_bank tests.test_question_validation tests.test_question_identity tests.test_answer_cues tests.test_b1_integrity tests.test_hard_bank tests.test_history tests.test_history_compatibility tests.test_phase1_persistence tests.test_pbq tests.test_pbq_scoring_hardening tests.test_b4_pbq_integrity tests.test_new_pbqs tests.test_objective_validation tests.test_test_sessions tests.test_web_service tests.test_web_app tests.test_web_modes`, run from a temp cwd | `Ran 237 tests in 121.973s` `OK` (2026-11-11) |
| E2 | Real-browser end-to-end tests (Playwright + Chromium) | `bash tools/run_e2e.sh` | see §7 |
| E3 | Round-14 suites (implementer) | core / web / browser | core 1549 OK (73 skipped, 2 expected failures); browser 27 OK |
| E4 | Coordinator re-run of the web, round 9–14, modes7, reveal-gate and audit-loop modules | 18 modules, `.venv-web` | `Ran 265 tests in 619.242s` `OK (skipped=1, expected failures=2)` |
| E5 | Independent study-mode review MODES13: real Streamlit pages and CLI writers, snapshot snap-c14 | `docs/completion/codex/modes13-claude-review.md` | No page exception in any mode. No record a production writer created was rejected. Grading, mock scoring and the reveal fixes all verified. Verdict FAIL, from mastery evidence only (MODES13-01). |
| E6 | Independent Codex cycle 14, snapshot snap-c14 | `docs/completion/codex/cycle14-result.md` | FAIL: 5 medium findings and 1 low, all in mastery, readiness or evidence code (§4) |
| E7 | Code trace (coordinator) | file:line references below | §2 |

## 1. Which study modes and features are independently safe for real learning?

"Safe" here means two things. The feature's correctness does not depend on the mastery, readiness or evidence
calculations. And either independent tests or the independent reviewers exercised it without finding a defect.

| Feature / page | Depends on unverified mastery? | Status for real learning |
|---|---|---|
| **Study** (lesson modules + knowledge checks) | No; lesson content plus the knowledge-check key | **SAFE** (content caveats in §3) |
| **Objective Test, Domain Test, Mixed Practice, Custom Quiz** (fixed-form quizzes) | Grading, feedback and saving answers: no. Selection: yes, but only through the spacing hold (`test_sessions.py:350`), which may delay a sibling item and never changes a grade | **SAFE** |
| **Sequential Learning** | Level progress is a path position (`web_app.py:1822–1825`: "not mastery evidence") | **SAFE** (its progress is a path position, not mastery) |
| **PBQ Practice** | Grading is `pbq.grade` over the stored responses | **SAFE** |
| **Mock Exam**, raw score and review | Scoring (`mock_exam.score_session`) is independent of mastery | **SAFE** as a raw-percentage practice exam. Its readiness qualification is not safe (CYC14-01). |
| Confidence rating, answer reveal, explanations, per-option rationales, lesson remediation link | No (`web_service.feedback`, `web_service.py:96–110`) | **SAFE** |
| History persistence (MCQ, PBQ, mock, exposure ledger) | No. The writer validates the answer and confidence and stores raw facts (answer, outcome, confidence, time, content fingerprint) idempotently under a lock (`web_service.py:68–93`) | **SAFE**. Raw facts are kept, so a later mastery engine can recompute everything. |
| **Spaced Review** | Yes: the review schedule (`learning.py`) | **NOT VERIFIED**. Usable as a reminder list only. |
| **Adaptive Session, Adaptive Quiz** | Yes: mastery-driven selection | **NOT VERIFIED** (selection only; grading is still safe) |
| **Dashboard, Today, Objective Mastery, Readiness, Readiness Tracker, Study Planner**; the mastery and calibration parts of **Progress Analytics** | Yes | **NOT VERIFIED**. Their numbers must not guide study decisions. |

## 2. Can quizzes, grading, explanations, confidence and persistence run without the unverified mastery code?

**Yes, CONFIRMED by code trace and tests.**
- **Grading.** `engine.check_answer` compares the chosen option with the item's key. Answer keys are checked
  bank-wide by `tests/test_question_integrity.py` (part of E1).
- **Feedback.** `web_service.feedback` returns the key, the explanation, four option rationales and a lesson link. It
  reads nothing from history.
- **Confidence.** It is required before the reveal (`web_service.py:77–78`) and stored raw.
- **Persistence.** `web_service.record_attempt` writes exactly once per attempt id under the shared lock. It records
  facts, not judgements: the only derived field, `correct`, is the key comparison. All mastery verdicts are computed
  later, by readers. Future changes to the mastery engine therefore never require rewriting history.

**One coupling remains.** The quiz pages do call the evidence context: for the spacing hold, the open-showing ledger,
and fingerprint checks.
- If the history files are malformed, those calls fail closed. The page shows an error and refuses to start a session
  (`web_app.py:146–160`, `:203`); it does not crash and does not write.
- On page-written histories no record has ever been rejected (E5; round-14 corpus).
- This repository has never run the engine on the owner's real `data/user` files, because those files are never read.
  The first launch on that data (§3, step 1) is therefore the remaining check.

## 3. The smallest safe Release 1

**Release 1 = "Study Release": existing pages only, no code change required.**
- The coverage is unchanged:
  - all 28 objectives;
  - 797/797 official items taught and assessed;
  - 4,502 assessment questions;
  - 722 knowledge checks;
  - 77 PBQs (`docs/content-status.md`).
- The fixed-form quizzes and Custom Quiz can reach every objective, domain and difficulty, so nothing is sacrificed.

Use: Study, Sequential Learning, Objective Test, Domain Test, Mixed Practice, Custom Quiz, PBQ Practice and Mock
Exam (treat the raw % as practice only). Use the per-answer feedback and explanations throughout.

Ignore for now: every mastery, readiness and planner figure, and the Adaptive and Spaced Review selections.

**Launch steps (owner):**
1. Start the app as the launch guide describes (`bash tools/run_web.sh`, bound to 127.0.0.1; see
   `docs/completion/uat/launch-guide.md`). Open Study and one Custom Quiz on your real data.
   - If a page shows a history-format error, stop and report it.
   - This is the only check that touches your real files, and only the app itself touches them.
2. Optional: the 39-item manual checklist (`docs/completion/uat/manual-checklist.md`). It is still required before
   the full product can be accepted, but not for studying.

**Optional Release 1 hardening (NOT done; needs owner approval):** a single, reversible "study release" setting. It
would:
- label or hide the unverified pages behind an "Experimental" section;
- remove the spacing hold from fixed-form selection.

It deletes nothing, and estimated at about one small change plus tests.

**Content accuracy, stated plainly (the same in any release):**
- All review is independent AI-agent review, not SME review. The C3 human gate is pending.
- Lesson definitions: 355 VERIFIED, 268 PARTIALLY VERIFIED, 0 CONTRADICTED, 95 UNVERIFIED (65 of them CompTIA-only
  terms) (`docs/completion/limitations.md` §1).
- Four drafted items failed review and were not installed (§2 there).
- Practical rule: when a lesson is marked partial or unverified, check it against the official objectives or another
  source.

## 4. Components that must stay disabled or isolated until re-verified

- **Mastery levels and dimensions** (`mastery.py` policy v7, `evidence.py` verdicts). Open findings:
  - CYC14-02 (unsupported mastery from a failed-ownership reveal);
  - MODES13-01 (old PBQ attempts earn current credit when a content change has no revision row; honest old attempts
    are rejected);
  - owner-pending B-27/B-28, C2 and C9.

  Mastery v2 is already inactive.
- **Readiness and mock qualification** (`readiness.py`, `readiness_tracker.py`): CYC14-01 (an honest mock with one
  unanswered MCQ is rejected, and auto-submit makes this common), plus CYC14-03 and CYC14-05. It is already labelled
  EXPERIMENTAL.
- **Review schedule** (`learning.py`, Spaced Review page): repeatedly reworked (Q2, OQ-1). Its current behaviour has
  no open finding, but it has not passed a clean audit.
- **Adaptive selection** (`adaptive_session.py`): depends on mastery.
- **Study Planner and Today:** derived from readiness and mastery.
- **Mastery-validity simulations:** C2, C8 and C9 are PARTIAL, and synthetic learners are not real learners.

## 5. Patches or a centralised evidence subsystem?

**CONFIRMED: the recurrence is structural. More isolated patches are unlikely to converge.**

| Cycle | Medium+ findings | Recurring categories |
|---|---|---|
| 12 | 6 | RC-2/4/8 → triggered investigation #2 |
| 13 | 5 (+ MODES12 high) | RX-1/2/3 → investigation #3 |
| 14 | 5 (+ MODES13 medium) | RX-1, R3-1/2/4/6/7 → stop rule triggered a third time |

Each round fixed every reproduced instance; the independent auditors re-verified all of them. Each round then exposed
the same kind of gap at a boundary the central object did not yet own:
- mock item → answer conversion (CYC14-01, 03, 05);
- the same-item exposure path outside `owner_of` (CYC14-02);
- the identity group fed after an early rejection (CYC14-04);
- the content-maintenance tools that never write revision rows (MODES13-01). This is a writer that was never closed.

Round 14 moved toward centralisation (one `accept_rows` per context). The pattern shows the job is unfinished. The
remaining consumers and producers still exchange raw dicts and re-derive facts.

**Recommendation (for a later release; needs owner approval):** an evidence-subsystem refactor, not round 15 patches.
1. **One parse step.** Raw rows become typed, immutable events (Answer, Showing/Reveal, PBQResponse, MockSitting with
   typed items, ContentVersion). Rejected rows are kept separately with a reason. Consumers receive only typed events,
   so no consumer can read a raw dict. This is enforceable by type and by the existing AST scan.
2. **Content versioning as a writer.** Every content tool (`replace_pbq.py`, batch installers, relabel tools) must
   write a version row, enforced by a test that fails when any content changes without one. Fingerprint-less legacy
   records get one documented, measured compatibility rule.
3. **Contract-first tests.** Write them from the spec before code: an honest-acceptance test for every rejection
   rule, property tests (neutrality, order independence, totality, mock monotonicity) over the typed events, and the
   production-writer corpus.
4. **Policy first.** The owner decides B-27/B-28, C2, C9 and Option B before the refactor, so it is built once.
5. **Re-verification on a frozen snapshot**, with the 4 remaining Codex cycles (15–18) plus a fresh study-mode
   review.

## 6. Verdicts

| Scope | Verdict | Basis |
|---|---|---|
| **Study readiness: Release 1 pages (§3) for personal study** | **GO (conditional)** | E1 237 OK; E2 browser (§7); E5 independent real-page review with no page exception and no honest record rejected; §2 trace shows grading, feedback and persistence are independent of mastery. Conditions: (a) step-1 smoke launch on the owner's real data shows no history error; (b) content is AI-reviewed, not SME-verified (§3); (c) ignore every mastery, readiness and planner figure. |
| **Full adaptive mastery (mastery, readiness, adaptive selection, scheduling, planner)** | **NO-GO** | Open: B-33 (CYC14-01..05), B-34 (MODES13-01/02), B-27/B-28, C2, C9, Option B. The stop rule triggered three times. No real-learner validation. Manual UAT not done. |
| Overall product READY | **NOT READY** | Unchanged; the conditions in the checkpoint still apply. |

## 7. Browser end-to-end result

`Ran 27 tests in 201.553s` — `OK`; "data/user unchanged: 2 file(s), sha256 identical before and after" (coordinator run, 2026-11-11, TMPDIR in scratchpad). Note: the run regenerates screenshots under `docs/completion/browser/`.

## 8. Update, 2026-11-12 (overnight)

CYC14-01, CYC14-03, CYC14-05, MODES13-02 and CYC14-06 are now FIXED-LOCALLY, each with a test that failed first (see
`docs/completion/overnight-2026-11-12.md`). An advisory Codex review found no defect in those source changes. It is
not a formal audit cycle, so it does not count as independent acceptance.

CYC14-02, CYC14-04 and MODES13-01 remain open for the evidence refactor. Every verdict above is unchanged: study pages
GO (conditional), full adaptive mastery NO-GO, product NOT READY. Mock readiness qualification stays EXPERIMENTAL until
it is formally re-verified.
