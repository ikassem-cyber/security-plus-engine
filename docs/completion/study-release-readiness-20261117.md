# Study Release readiness report: what you can safely study with now

**Date:** 17 November 2026. **Your exam:** CompTIA Security+ SY0-701, 11 January 2027 (55 days away).
**Written by:** Claude Code (an AI agent), from repository evidence only, as a read-only assessment (owner decision
"FL-13 Study Release Readiness Report"). No code, content, tests or learner data were changed, and `data/user/` was
not read. **This report has not been independently reviewed.** Every content statement below concerns content
that was **AI-reviewed, not human-verified**.

---

## The short answers

| Your question | Answer |
|---|---|
| Can I begin studying with the engine today? | **Yes.** Use it for lessons and graded practice, today. |
| Which pages, modes and materials can I trust? | **7 web pages** (Study, Sequential Learning, Objective Test, Domain Test, Mixed Practice, Custom Quiz, PBQ Practice) and **6 command-line modes**. They grade correctly, explain every option and save your answers safely. Their content meets your P-14 standard: AI-reviewed, not human-verified, with no open correctness finding against it. |
| Which features might mislead me? | Every **mastery, readiness, planner, adaptive-selection and review-schedule** figure. Those are on the pages marked "(experimental)". Also the **Mock Exam percentage**: it is scored correctly, but it is **not** a readiness measurement. |
| What must I verify independently? | Your **exam readiness**: use timed, previously unseen third-party practice exams. Also: unclear lesson statements against the official objectives or a second source; the few bank items flagged in §4E; and that your booking is for **SY0-701**. |
| How should I study until 11 January? | Follow the eight-week plan in §5. Learn with the 7 safe pages, keep your own error log and flashcards, and decide whether to keep the date with external exams by **4 January** (§6). |

**Four separate conclusions. Do not mix them up.**

| Question | Conclusion |
|---|---|
| **Personal study-release suitability (P-14)** | **SUITABLE, for the 7 SAFE web pages and 6 SAFE CLI modes listed in §2.** The other 20 pages and modes are not suitable as decision tools. |
| **Verified content accuracy** | **NOT VERIFIED by a human.** All content is independently AI-reviewed. Many definitions are only partly source-checked (§4A), and a few bank items carry simplified claims that were never re-checked (§4E). This meets P-14 for personal study; it is not verified accuracy. |
| **Verified mastery / readiness measurement** | **NOT VERIFIED.** Full adaptive mastery is NO-GO (`release-assessment.md` §6). Readiness is labelled EXPERIMENTAL — UNVERIFIED. The evidence-refactor stage S4 is SHADOW — NOT ACCEPTED, FROZEN. |
| **Final exam readiness** | **UNKNOWN.** Nothing in this repository can establish it. Only your own results on independent, previously unseen practice exams can (§6). |

---

## 0. How this report was made

- **Rating standard: owner decision P-14** (`FINISH-LINE-TRACKER.md` §B). For this personal study release,
  AI-reviewed content that has documented independent AI review and source checks counts as SAFE content when it
  meets two conditions: it is labelled "AI-reviewed, not human-verified", and it has no unresolved correctness
  finding.
  - Lack of human or SME review alone was **not** used to downgrade anything.
  - Unresolved findings, missing review evidence and unreliable scoring **were** used to downgrade.
  - P-14 does not waive the functional, scoring, data-integrity or readiness-measurement requirements.
- **Ratings.**
  - **SAFE TO USE:** the evidence supports the intended learner-facing use.
  - **USE WITH CAUTION:** the feature is usable, but important limitations remain, or its figures can mislead.
  - **DO NOT RELY ON:** its central outputs are unverified or have known reliability problems.
- **"Passes its tests" is not "teaches correctly".** Automated tests prove that a page works: it opens, grades by the
  answer key, saves once and survives a refresh. They do not prove that its content is right. Content correctness here
  rests on the independent AI reviews.
- **Main evidence used** (all in the repository):
  - `docs/completion/FINISH-LINE-TRACKER.md` (§A rows, §B decisions, §C entries #1–#40, §E FL-12 map);
  - `release-assessment.md` (feature-by-feature safety trace);
  - `study-release.md`;
  - `limitations.md`;
  - `gap-check-20261114.md`;
  - `docs/content-status.md`;
  - `exam-readiness-protocol.md`;
  - `pbq-known-gaps.md`;
  - `defect-register.md`;
  - `blocking-defects.md`;
  - the FL-14 review results `docs/completion/codex/advisory-fl14r6-20261116-result.md` and
    `removal-fl14-20261116-result.md`;
  - the S4 results `advisory-s4r4-20261117-result.md` and `s4-remediation-20261116.md`;
  - the test inventory of the last full gate run, `docs/completion/fast-suite/gate-inventory.json`: core 1,862,
    web 110 and browser 35 tests, all passing on 17 November 2026.
- **Read-only checks run for this report.** All were on repository content only.
  - The question bank was counted by domain, difficulty and type.
  - The bank was keyword-scanned for the themes of corrected lesson claims (§4E).
  - The acronym study notes' review and source fields were counted.

---

## 1. Inventory: every page and study mode

The web app has **18 pages** (`web_app.PAGES`). The Study Release setting is ON by default. It lists the 8 reliable
pages first and marks the other 10 "(experimental)", with an **EXPERIMENTAL — UNVERIFIED** banner on each.
- Two of the seven "learning modes" have different page names: **Adaptive Mastery** is the Adaptive Session page, and
  **Full Mock Exam** is the Mock Exam page.
- Setting `SPE_STUDY_RELEASE=0` shows the same pages without labels. **Keep it ON.**
- The command line (`python -m security_plus_engine.main …`) offers **15 further modes**.
- There is **no flashcard mode**. The closest feature is the command-line acronym look-up (§4D).

### 1.1 Summary of ratings

| # | Page or mode | Purpose | Rating |
|---|---|---|---|
| W1 | Study | read a lesson; try its knowledge checks | **SAFE TO USE** |
| W2 | Sequential Learning | lesson → questions → re-teaching after wrong answers, objective by objective | **SAFE TO USE** |
| W3 | Objective Test | graded questions on one objective | **SAFE TO USE** |
| W4 | Domain Test | graded questions on one domain | **SAFE TO USE** |
| W5 | Mixed Practice | graded questions across all domains (balanced or exam-weighted) | **SAFE TO USE** |
| W6 | Custom Quiz | graded questions on any objective / domain / difficulty mix | **SAFE TO USE** |
| W7 | PBQ Practice | interactive performance-based questions, graded with partial credit | **SAFE TO USE** (ignore its "Next step" suggestion) |
| W8 | Mock Exam (Full Mock Exam) | timed full-length practice exam, raw score, answer review | **USE WITH CAUTION** |
| W9 | Adaptive Session (Adaptive Mastery) | engine chooses questions from your mastery | **USE WITH CAUTION** |
| W10 | Adaptive Quiz | adaptive question selection | **USE WITH CAUTION** |
| W11 | Spaced Review | items the review schedule says are due | **USE WITH CAUTION** |
| W12 | Progress Analytics | answer counts, scores, mastery and calibration charts | **USE WITH CAUTION** |
| W13 | Dashboard | mastery overview | **DO NOT RELY ON** |
| W14 | Today | daily plan from readiness and mastery | **DO NOT RELY ON** |
| W15 | Objective Mastery | mastery level per objective / concept | **DO NOT RELY ON** |
| W16 | Readiness | exam-readiness verdict | **DO NOT RELY ON** |
| W17 | Readiness Tracker | readiness evidence and external benchmark log | **DO NOT RELY ON** |
| W18 | Study Planner | study schedule from readiness | **DO NOT RELY ON** |
| C1 | `--lesson OBJ` / `--lessons` | lesson text in the terminal | **SAFE TO USE** |
| C2 | `--exercise OBJ` | lesson exercises **with answers and feedback** | **SAFE TO USE** |
| C3 | `--study OBJ` | guided lesson with immediate knowledge checks | **SAFE TO USE** |
| C4 | default quiz (`--objective`, `--limit`) | graded question quiz | **SAFE TO USE** |
| C5 | `--pbq` | PBQ practice in the terminal | **SAFE TO USE** |
| C6 | `--coverage` | which objectives and items the content covers | **SAFE TO USE** (content map, not your progress) |
| C7 | `--mock` | mock exam in the terminal | **USE WITH CAUTION** |
| C8 | `--review` | due-only review from the review schedule | **USE WITH CAUTION** |
| C9 | `--adaptive` | adaptive quiz | **USE WITH CAUTION** |
| C10 | `--adaptive-session` | adaptive mastery session | **USE WITH CAUTION** |
| C11 | `--progress` | progress report (counts plus mastery) | **USE WITH CAUTION** |
| C12 | `--acronyms [TERM]` | official acronym, its coverage and AI study note | **USE WITH CAUTION** |
| C13 | `--readiness` | readiness report | **DO NOT RELY ON** |
| C14 | `--plan` (`--exam-date`, `--minutes`) | study plan | **DO NOT RELY ON** |
| C15 | `--tracker`, `--benchmark-add` | readiness tracker and benchmark log | **DO NOT RELY ON** |

**Totals: 33 pages and modes.** SAFE TO USE **13** (7 web + 6 CLI). USE WITH CAUTION **11** (5 web + 6 CLI). DO
NOT RELY ON **9** (6 web + 3 CLI).

---

## 2. Page-by-page assessment (web)

Some evidence is common to many pages and is not repeated:
- **Grading** is `engine.check_answer` against the item's key. It does not use the unverified mastery code
  (`release-assessment.md` §2, code trace).
- **Feedback** (`web_service.feedback`) shows the key, the explanation, all four option rationales and a lesson link.
  It reads nothing from your history.
- **Confidence** must be chosen before the answer is revealed.
- **Answers are saved** exactly once, under a lock, as raw facts (`test_web_service.PersistenceTests`: parallel
  writers lose nothing, the same attempt is never recorded twice, an unreadable history is never overwritten).
  A damaged history file stops the page with a message instead of writing (`test_corrupt_history_is_reported_and_left_untouched`;
  browser `test_seeded_and_edge.MalformedAndEdgeInputs.test_18a_malformed_history_every_page`).
- **Every browser run** checks that your real `data/user` files are byte-identical before and after.
- **Browser coverage:** all browser tests run in desktop Chromium only. No other browser and no screen reader has been
  tested (`gap-check-20261114.md` §2).

### W1. Study — **SAFE TO USE**
1. **Name:** Study.
2. **Purpose:** read the lesson for an objective (overview, diagrams, one section per concept, comparisons, worked
   examples, summary) and try its knowledge checks.
3. **Rating:** SAFE TO USE.
4. **Functional reliability:** good. Browser tests: `test_study_release.test_02_study_lesson_and_knowledge_check`,
   `test_02b_study_lesson_exercises`. Web tests: `test_objective_1_3_lesson_and_checks_render`,
   `test_study_exercises_are_prompt_only`, `test_study_note_points_to_reliable_pages`, `test_web_study_release`.
5. **Content accuracy and verification:** AI-reviewed, not human-verified. All 28 lessons were independently
   AI-reviewed.
   - **Domains 3 and 5 (10 lessons):** rewritten in FL-14, then accepted by the independent review
     `advisory-fl14r6-20261116`. It swept 6,014 learner-facing strings and source-checked against NIST, PCI,
     GDPR, AICPA and CompTIA documents. All 26 earlier findings stay resolved, and no content finding is open.
   - **Definitions:** source-checked only in part (§4A).
6. **Mastery measurement:** none shown. Knowledge-check answers on this page are **never saved**.
7. **Learner data:** reading and knowledge checks write nothing.
8. **Evidence:**
   - tracker §C #16–#34;
   - `docs/completion/fl14/corrections-r3.md`…`r6.md`;
   - `advisory-fl14r6-20261116-result.md` (per-objective verdicts: all ACCEPT);
   - `content-status.md`;
   - `limitations.md` §1;
   - `tests/test_fl14_lessons.py` (`DepthTests`, `HonestyTests`).
9. **Limitations:**
   - **Exercises without feedback.** Lesson exercises show prompts only on the web (FL-14-F1, deferred); use
     `--exercise` for their answers.
   - **Outdated labels.** Domain 3 and 5 lessons still say "agent_draft" and "NOT yet independently reviewed" in their
     caveat. That text is out of date: they were independently reviewed and accepted on 16 November. It is
     conservative, not misleading about accuracy.
   - **Ambiguities.** Some ambiguous terms are disclosed in the lessons: rule-based access control (4.6-C14), exposure
     factor (4.3-C20 / 5.2-C16) and parallel processing (3.4-C15).
   - **Remediation link.** The lesson link in answer feedback is text, not a clickable link (L-4).
10. **Use it for:** your primary learning source, alongside the official SY0-701 objectives (v5.0).
    - Read every lesson.
    - Check any statement that seems surprising against a second source.
    - **Do not use** its knowledge-check results as a record of progress; they are not saved.

### W2. Sequential Learning — **SAFE TO USE**
1. **Name:** Sequential Learning.
2. **Purpose:** go objective by objective, reading the lesson, then answering questions; wrong answers bring
   re-teaching questions.
3. **Rating:** SAFE TO USE.
4. **Functional reliability:** good. Browser test: `test_modes.test_05_sequential_lesson_wrong_answer_and_refresh`.
   Web tests: `test_web_modes` and `test_web_study_release.test_other_fixed_form_pages_build_unlabelled`.
5. **Content:** the lessons (W1) and the question bank (§4B), AI-reviewed, not human-verified.
6. **Measurement:** its "level/progress" is **your position on the path, not mastery evidence**. The page says so
   (`web_app.py`, "path, not mastery evidence").
7. **Learner data:** answers saved once, under a lock; resumes after a refresh (browser test 05).
8. **Evidence:** `release-assessment.md` §1 (SAFE); `study-release.md` §1; the tests above.
9. **Limitations:**
   - Path position is not proof of learning.
   - The selection's spacing hold can delay an unseen sibling question by up to 12 hours. It never changes a grade
     (`study-release.md` §2).
10. **Use it for:** first-pass study of each objective. **Do not read** its progress figure as mastery.

### W3–W6. Objective Test, Domain Test, Mixed Practice, Custom Quiz — **SAFE TO USE** (each)
1. **Names:** Objective Test (one objective); Domain Test (one domain); Mixed Practice (all domains, balanced or
   exam-weighted); Custom Quiz (any scope and difficulty).
2. **Purpose:** graded question practice. You choose immediate feedback, or review everything at the end.
3. **Rating:** SAFE TO USE.
4. **Functional reliability:** good.
   - **Browser tests:**
     - `test_modes.test_01_every_mode_page_opens`;
     - `test_02_objective_test_feedback_results_and_refresh_resume`;
     - `test_03_shortfall_must_be_accepted_then_abandon`;
     - `test_04_end_of_session_review`;
     - `test_study_release.test_03_custom_quiz_to_result`.
   - **Web tests** (`test_web_modes.ModePageTests`):
     - `test_objective_test_immediate_feedback_saves_once_and_resumes`;
     - `test_domain_test_breakdowns`;
     - `test_mixed_practice_exam_weighted`;
     - `test_custom_quiz_empty_scope_and_shortfall`;
     - `test_end_of_session_feedback_hides_answers_until_the_end`.
   - **`test_04` was intermittent.** It failed once on 16 November: its own click on the second answer was lost.
     After an approved test-only wait it passed 3/3 runs and the full gates (`docs/completion/s4r3/`).
5. **Content accuracy and verification:** every one of the 5,224 bank records carries an independent AI review
   record (§4B), and a 260-item sample found 0 wrong keys. AI-reviewed, not human-verified. No open correctness
   finding; the FL-11 items in §4E were never re-checked.
6. **Measurement:** the session score and per-objective breakdown describe **that session only**.
   - They are reliable as "how I did on these questions".
   - They are **not** readiness evidence: questions you have seen before, or studied in the same style, inflate them.
7. **Learner data:** confidence is required before the reveal, and every answer is saved once
   (`test_web_app.test_quiz_requires_confidence_before_reveal_and_saves_once`). An unfinished session resumes after a
   refresh.
8. **Evidence:** `release-assessment.md` §1 and §2; tracker §E (FL-12 "Functional practice", "Reliable answer
   feedback", "Confidence ratings": DONE); the tests above.
9. **Limitations:**
   - The selection's spacing hold may delay some unseen questions (never a grade).
   - Repeats inflate scores.
   - The "weak concepts" list is per session, not across sessions (FL-12 "Weakness identification: GAP").
10. **Use them for:** daily graded practice and weekly checks. **Do not treat** a high score as proof that you are
    ready for the exam.

### W7. PBQ Practice — **SAFE TO USE** (ignore its "Next step" suggestion)
1. **Name:** PBQ Practice.
2. **Purpose:** 77 interactive performance-based questions: ordering, matching, rule tables, classification, and so
   on. Graded with partial credit and per-item feedback.
3. **Rating:** SAFE TO USE for practice and feedback.
4. **Functional reliability:** good.
   - Browser tests: `test_journey.test_11_pbq_complete_full_credit`, `test_12_pbq_blank_invalid_and_partial`,
     `test_study_release.test_04_pbq_graded_with_next_step_label`.
   - Web tests: `test_every_pbq_renders_without_error_or_leaks`, `test_invalid_rule_lines_block_grading_and_saving`.
   - Engine tests: `test_pbq`, `test_pbq_scoring_hardening`, `test_pbq_prerequisites`, `test_new_pbqs` (every live PBQ
     passes the PBQ gate).
5. **Content:** independent AI (Codex) review of **all 77**.
   - That review found 42 issues, including order tasks that gave credit for breaking a mandatory step.
   - All 42 were fixed and re-reviewed until round 4 PASS (tracker §C #4–#13, `advisory-pbqfix4-20261113`).
   - Two low realism notes remain: PBQ-0022 and PBQ-0054 (`defect-register.md` CA-16/17).
   - AI-reviewed, not human-verified.
6. **Measurement:** the per-attempt score is computed by `pbq.grade`. The grading rules:
   - breaking a declared prerequisite order zeroes that task;
   - a critical failure zeroes the task;
   - an over-permissive firewall rule caps the task at 50 %;
   - other errors keep partial credit (`pbq-known-gaps.md`).

   The "**Next step**" suggestion after grading comes from adaptive selection. It is labelled EXPERIMENTAL; ignore it.
7. **Learner data:** attempts saved once. Revising a PBQ turns earlier attempts on it into history only; they get no
   current credit (owner decision OQ-1).
8. **Evidence:** the tests above; `pbq-known-gaps.md`; tracker §A FL-11a (DONE-LOCAL).
9. **Limitations:**
   - CompTIA's real PBQs are simulations with a different interface. These are realistic tasks, not copies of the exam
     format.
   - A repeated PBQ can be answered from memory.
   - A Windows-browser multi-select click check is still manual (BR-02, low).
10. **Use it for:** practising applied tasks, especially Domains 3 and 4. Count only your **first** attempt at each PBQ.

### W8. Mock Exam (Full Mock Exam) — **USE WITH CAUTION**
1. **Name:** Mock Exam.
2. **Purpose:** a timed practice exam: 90 questions in 90 minutes, including 3 PBQs. Domain quotas follow the
   published weights. It shows a raw score and a full answer review.
3. **Rating:** USE WITH CAUTION.
4. **Functional reliability:** good.
   - Browser tests: `test_mock_exam.test_13a_start_countdown_refresh_restart`, `test_13b_expiry_message`,
     `test_study_release.test_05_short_mock_raw_result`.
   - Web tests: `test_mock_exam_persists_resumes_after_refresh_and_submits_once`,
     `test_mock_result_has_full_answer_review`, `test_mock_shows_time_left_and_warns_near_the_deadline`.
5. **Content:** the same AI-reviewed bank and PBQs.
6. **Measurement:**
   - The raw percentage is computed correctly and independently of mastery (`release-assessment.md` §1).
   - It is **not** a CompTIA scaled score (100–900; pass 750). Nor is it a pass prediction: CompTIA does not
     publish how raw answers convert. The page says this.
   - The questions come from the bank you practise with, so familiarity inflates the score.
   - The start screen's "readiness qualification" is EXPERIMENTAL — UNVERIFIED.
7. **Learner data:** the sitting is saved, resumes after a refresh and submits once.
8. **Evidence:** the tests above; `exam_profile_sy0_701.json` (practice assumptions: 3 PBQs, weight 3; "raw
   percentage only"); `limitations.md` §3.
9. **Limitations:**
   - The score misleads if it is read as readiness.
   - The 3-PBQ format is an engine assumption, not CompTIA's.
10. **Use it for:** stamina and pacing practice, and reviewing mistakes, if you want an extra timed sitting. **Do not
    use** its percentage to decide whether you are ready. Use the third-party exams in §6.

### W9. Adaptive Session (Adaptive Mastery) — **USE WITH CAUTION**
1. **Name:** Adaptive Session.
2. **Purpose:** the engine picks questions and difficulty from your mastery.
3. **Rating:** USE WITH CAUTION.
4. **Functional reliability:** works. Browser tests: `test_journey.test_03_adaptive_start_and_confidence_gate`,
   `test_08`/`09`/`10` (difficulty changes). Web test: `test_adaptive_session_requires_confidence_saves_once_and_explains`.
5. **Content:** the same AI-reviewed bank.
6. **Measurement: not verified.**
   - Selection depends on mastery. "Full adaptive mastery" is NO-GO (`release-assessment.md` §6).
   - The evidence-refactor stage that would make mastery trustworthy is unfinished: S4 SHADOW — NOT ACCEPTED,
     FROZEN; S5 not started.
   - Owner policies P-4 to P-7 are pending.
7. **Learner data:** answers saved safely (grading unaffected).
8. **Evidence:** `study-release.md` §1 banner; `release-assessment.md` §4; tracker §A FL-06/FL-07.
9. **Limitations:** the questions are graded correctly, but which question comes next, and any "mastered" claim, may
   be wrong.
10. **Use it for:** optional extra practice. **Do not let it decide** what you study or when you stop.

### W10. Adaptive Quiz — **USE WITH CAUTION**
Same assessment as W9: adaptive selection, unverified. The "Concept evidence … next review …" caption after each answer
is labelled EXPERIMENTAL — UNVERIFIED (`test_web_study_release.test_concept_evidence_caption_after_an_adaptive_quiz_answer_is_labelled`).
- **Grading, explanations and saving:** reliable.
- **Use it for:** optional extra practice only.

### W11. Spaced Review — **USE WITH CAUTION**
1. **Name:** Spaced Review.
2. **Purpose:** serves items the review schedule says are due.
3. **Rating:** USE WITH CAUTION.
4. **Functional reliability:** works. Browser test: `test_seeded_and_edge.SpacedReviewSeeded.test_15_due_item_is_served`.
5. **Content:** the same AI-reviewed bank.
6. **Measurement:**
   - The schedule (`learning.py`) has been reworked repeatedly and has **not passed a clean independent audit**
     (`release-assessment.md` §4).
   - One known low issue: an old answer on an unreviewed legacy item can stay due forever (FV-01).
7. **Learner data:** safe.
8. **Evidence:** `release-assessment.md` §1 ("usable as a reminder list only"); tracker §E ("Spaced repetition:
   EXPERIMENTAL").
9. **Limitations:** it may show items too early, too late or forever. It is not a validated spaced-repetition system.
10. **Use it for:** an optional reminder list. Do your **real** spaced repetition with your own flashcards and error
    log (§5).

### W12. Progress Analytics — **USE WITH CAUTION**
1. **Name:** Progress Analytics.
2. **Purpose:** answer counts, scores, untested areas, mastery and confidence-calibration views.
3. **Rating:** USE WITH CAUTION.
4. **Functional reliability:** works. Web tests: `test_analytics_lists_untested_areas_and_coverage`,
   `test_progress_analytics_shows_rejected_count`.
5. **Content:** not applicable.
6. **Measurement:**
   - Saved-answer counts and raw scores are reliable.
   - The **mastery and calibration parts are experimental** (tracker §E "Accurate progress tracking: PARTIAL").
7. **Learner data:** read-only page.
8. **Evidence:** `release-assessment.md` §1; tracker §E.
9. **Limitations:** mixes reliable counts with unverified mastery numbers on one page.
10. **Use it for:** "how many questions have I answered, and which objectives have I not touched?" **Not for:** "am I
    good at this objective?"

### W13–W18. Dashboard, Today, Objective Mastery, Readiness, Readiness Tracker, Study Planner — **DO NOT RELY ON** (each)

| Page | Purpose | Why DO NOT RELY ON |
|---|---|---|
| **Dashboard** | mastery overview | Built on mastery and evidence figures that are not verified. Full adaptive mastery is NO-GO; owner policies P-4…P-7 are open. |
| **Today** | what to study today | Derived from readiness and mastery (`release-assessment.md` §4). |
| **Objective Mastery** | mastery level per objective / concept | The mastery engine is under an unfinished refactor (S4 frozen, S5 not started) and has a long FAIL history (Codex cycles 8–14, `blocking-defects.md` B-01…B-36). |
| **Readiness** | exam-readiness verdict | "EXPERIMENTAL engine heuristics, not validated against real exam outcomes" (`limitations.md` §3). Mock qualification fixes (CYC14-01/03/05) are only FIXED-LOCALLY, not re-verified. |
| **Readiness Tracker** | readiness evidence, external benchmark log | Its verdict is experimental. The benchmark form records once and correctly (`test_web_tracker.test_benchmark_form_records_once_and_shows_the_comparison`), but keep your own external-score log (§6). |
| **Study Planner** | schedule from readiness | Derived from the unverified readiness verdict. |

- **Shared facts for all six:**
  - each page works and is bannered (`test_study_release.test_06_every_experimental_page_bannered`,
    `test_web_study_release.test_every_experimental_page_has_the_banner_and_no_reliable_page_does`);
  - each is read-only (`test_every_page_renders_on_synthetic_pilot_data_without_writing`).
- **The problem is their numbers.** Opening the pages is harmless, but they can tell you that you have mastered
  something, or are ready, when that has not been measured validly.
- **Use them for:** nothing that affects your decisions. If you look at them, treat every figure as unverified.

---

## 3. Command-line modes (brief)

| Mode | Rating | Evidence and notes |
|---|---|---|
| C1 `--lesson` / `--lessons` | SAFE TO USE | Same lesson content as Study, rendered as text (`curriculum.py`; `test_curriculum`). |
| C2 `--exercise OBJ` | SAFE TO USE | **The only place that shows lesson-exercise answers and feedback.** The independent review found all 186 Domain 3/5 exercise items have defensible keys (`advisory-fl14r6`). Domain 1/2/4 exercises were reviewed with their modules. CLI behaviour unchanged by FL-14. |
| C3 `--study OBJ` | SAFE TO USE | Guided lesson plus immediate knowledge checks (`workflow.py`; `tests/test_workflow.py`; `docs/study-workflow.md`). |
| C4 default quiz (`--objective`, `--limit`) | SAFE TO USE | Same grading engine and writer as the web quizzes. The independent MODES13 review exercised the CLI writers (`release-assessment.md` E5). |
| C5 `--pbq` | SAFE TO USE | Same `pbq.grade` (`tests/test_exam_cli.py`). |
| C6 `--coverage` | SAFE TO USE | Structural map of what the content covers (797/797 official items, v5.0). It says nothing about your progress. |
| C7 `--mock` | USE WITH CAUTION | As W8. |
| C8 `--review` | USE WITH CAUTION | As W11 (review schedule). |
| C9 `--adaptive`, C10 `--adaptive-session` | USE WITH CAUTION | As W9/W10; the CLI prints the EXPERIMENTAL banner. |
| C11 `--progress` | USE WITH CAUTION | As W12. |
| C12 `--acronyms [TERM]` | USE WITH CAUTION | §4D: the official expansions are reliable; the study notes' sources are mostly unfetched agent knowledge. |
| C13 `--readiness`, C14 `--plan`, C15 `--tracker` / `--benchmark-add` | DO NOT RELY ON | As W16/W18/W17. |

---

## 4. Learning content

### 4A. All 28 lessons

| Measure | Status (evidence) |
|---|---|
| Present and loadable | **28 of 28.** Every module loads and passes `curriculum.validate_module` (`test_fl14_lessons.AuthoringToolRemovedTests.test_learner_facing_modules_load_without_it`, `test_objective_modules`). |
| Official coverage | **797 of 797** official SY0-701 v5.0 items taught and assessed; 719 concepts, each with a lesson section, ≥ 1 knowledge check and ≥ 2 assessment questions (`content-status.md`). Coverage was checked against v5.0; the only objectives PDF in the repository is the older v2.0, which has 13 edition differences (`limitations.md` §4). |
| AI review | **All 28 independently AI-reviewed.** Domains 1, 2 and 4 (18 lessons) are at L3 (`independent_agent_reviewed`). Domains 3 and 5 (10 lessons) were rewritten in FL-14 and **accepted** by the independent review `advisory-fl14r6-20261116` (every objective ACCEPT; all 26 earlier findings still resolved). Their status label still reads `agent_draft`, because the authoring tool was removed before the label could be updated (tracker §C #34). |
| Human verification | **None.** No lesson is human- or SME-verified; the human review gate (C3) is pending. Under P-14 this alone is not a downgrade. |
| Definition source checks | Two AI passes, each incomplete. CX-8 (718 definitions): **355 verified, 268 partially verified, 0 contradicted, 95 unverified** (65 of them CompTIA-only terms, flagged on the page with an "official term" note) (`limitations.md` §1). The Phase 3 C1 pass (580 of 719 concepts): 171 verified / 267 partial / 142 unverifiable; 139 concepts were never checked in that pass (`gap-check-20261114.md` §1.1). Partial or unverified status is a verification gap, not a known error. |
| Known factual corrections | Domains 3/5: four successive independent review rounds left 22 → 17 → 7 → 4 findings open (many carried forward from round to round); by the r6 review every content finding was resolved (FL-14 r3–r6). That includes 6 recorded definition changes: 3.1-C01 cloud; 5.3-C09 MOA; 3.2-C09/C10 IDS/IPS; 3.3-C01 regulated data; 3.3-C22 tokenization. Earlier: 4.1-C20 CYOD corrected; 1.2 Zero Trust "implicit trust zones" correction (C15). |
| Remaining accuracy concerns | No open correctness finding. Disclosed ambiguities: 4.6-C14, 4.3-C20/5.2-C16, 3.4-C15. Source caveats: NIST SP 800-30 (2002) is withdrawn; NIST IR 8496 is a draft; the cited statutes are US-specific. |
| Learning depth | Every lesson meets the depth floor: median ≥ 40 words per concept, at most 20 % of concepts under 40 words. Domains 3/5 have no explanation under 60 words and ≥ 3 worked examples and ≥ 3 exercises each (`test_fl14_lessons.DepthTests`). The thin-lesson gap L-1 from 14 November is closed. |
| Knowledge checks and exercises | 722 knowledge checks, each AI-reviewed like the bank. Exercises: all 186 Domain 3/5 items independently checked in r6; Domain 1/2/4 exercises reviewed with their modules. On the web, exercises show prompts only (FL-14-F1). |
| Use as a primary source (P-14) | **Yes, all 28**, as AI-reviewed material. Keep the official v5.0 objectives open as a checklist. Use a second source (a study guide or video course, §5) where a lesson marks a definition as an "official term" without a primary-source definition, or where something surprises you. |

### 4B. MCQ question bank

| Measure | Status |
|---|---|
| Count | **4,500 active assessment questions** plus **722 knowledge checks** (separate pool); 2 retired items (Q2285, Q2341) are never served. All 5,224 records carry an `independent_agent_reviewed` record. |
| Coverage | All 5 domains and all 28 objectives; 797/797 official items assessed. Assessment questions by domain: D1 611 (13.6 %), D2 881 (19.6 %), D3 797 (17.7 %), D4 1,265 (28.1 %), D5 946 (21.0 %). The exam weights are 12/22/18/28/20 %, so the bank is close to them. |
| Answer keys | Structurally checked bank-wide (`tests/test_question_integrity.py`). AI-reviewed. A 260-item sample found **0 wrong keys** (tracker §A FL-11). Not human-verified. |
| Explanations and distractors | Every item has an explanation and four option rationales (browser `test_journey.test_04_submit_correct_shows_all_explanations`). A qualifier-cue guard stops "the longest or most qualified answer" giveaways (`tests/test_answer_cues.py`). Weak distractors remain on a few legacy items (CA-11/CA-14, low), which are excluded from mocks. |
| Difficulty and application level | easy 904, medium 3,024, hard 552, foundational 20; 3,309 scenario questions and 1,191 direct questions. 136 "hard" items were confirmed by two independent AI reviews. Every taught concept has ≥ 2 application/advanced items (completion run). |
| Duplicates and near-duplicates | Similar items are grouped into conservative "independence families" (over-grouping, so less mastery credit, never more). Known near-duplicate pairs (CA-08/09: Q2188/Q2160 vs knowledge checks Q2211/Q2203; Q0890/Q0931 vs Q0639/Q0573) are low and unchanged. Expect familiar-looking questions as you practise. |
| Unresolved factual or conceptual findings | No open wrong-key finding. FL-11's continued content checks are **TODO**, and the items in §4E were flagged but never re-checked. Four drafted items failed review and were not installed (Q7003, Q7034, Q7036, Q7152); this affects only how much evidence those concepts have, not anything you see. |
| Can MCQ scores be trusted as readiness evidence? | **No.** They are reliable as "I answered these correctly". They are not a readiness measure: the items are AI-written in one house style, you will meet many repeatedly, and nothing has calibrated them against real exam results. Use third-party exams (§6). |

### 4C. All 77 PBQs

| Measure | Status |
|---|---|
| Count and coverage | **77 PBQs**, touching every one of the 28 objectives. One PBQ can cover several objectives. Per objective: from 1 (1.1, 2.1) to 14 (4.5); Domains 3 and 4 have the most (`gap-check-20261114.md` §1.3). |
| Scoring verification | `pbq.grade` is engine-tested. The PBQ gate passes for every live PBQ. All 77 were independently AI-reviewed and 42 findings fixed (FL-11a, round 4 PASS). |
| Partial credit | Yes, per item. A reversed prerequisite pair, or a critical failure, zeroes its task. An over-permissive firewall rule caps its task at 50 %. Blank or invalid input is reported, not silently scored (`test_web_final_fixes.RuleLineParsingTests`, `IncompleteTaskTests`). |
| Scenario realism | Reviewed as defensible. Two low realism notes remain (PBQ-0022 VPN pool inside the VPC range; PBQ-0054 role reading). The interface is not CompTIA's simulation environment. |
| Known limitations | Memorisable on repeat. Earlier attempts on revised PBQs carry no current credit. The "Next step" suggestion is experimental. |
| Reliable evidence of exam readiness? | **No.** A first attempt is good practice evidence, but CompTIA's PBQ count, format and weighting are not published. Practise with third-party PBQs too (§6). |

### 4D. Flashcards and acronyms

- **There is no flashcard feature** in the web app or the CLI. Make your own (§5).
- **Acronyms.** The 327 official acronym rows are transcribed from the CompTIA SY0-701 v5.0 appendix.
  - **326 of 327** meet the engine's coverage gate. It is a text-matching check: the term is taught in a lesson and,
    where required, used in an applied question. WEP is the exception: it is assessed only by recall
    (`docs/acronym-coverage.md`).
  - 34 rows still need technical or mapping verification (ambiguous or unresolved mapping).
- **Acronym study notes** (52, shown by `--acronyms TERM`) are agent-written. All are AI-reviewed, but **150 of their
  175 source citations are marked `agent_knowledge`**: the cited document was not fetched and checked. That is a weak
  source check under P-14, hence USE WITH CAUTION.
- **What they support:** the expansions support **memorisation**. The lessons and applied questions support
  **understanding**. Recognising an acronym is not the same as being able to use the concept.
- **As mastery evidence:** none. The engine's per-acronym "mastery" comes from the unverified readiness code.

### 4E. FL-11 follow-ups: bank items that share a corrected lesson claim

**Key point:** correcting a lesson did **not** correct the bank. Graded items change only through the revision
process, and no FL-11 check has been run since. No item below was independently re-checked after the lesson
correction.

**Items named by the repository** (`docs/completion/fl14/corrections-r3.md`, "Answer keys"; tracker §C #22): **9
items**, listed by the implementer and "proposed for FL-11 review". Their keys were judged "defensible".

| Item | Objective | Corrected lesson claim | Checked since? | Still needed | Risk to your studying |
|---|---|---|---|---|---|
| Q0909 (knowledge check), Q1895, Q2725 | 4.1 / 3.1 | ADVFL14-03, R-02. An RTOS gives **predictable, deterministic scheduling**; meeting a deadline also depends on the application, workload and hardware. "Guarantees" overstates it. | No | Re-check the wording in the option rationales | **Low.** "RTOS = deterministic timing" is the standard exam idea; just know that it is not an absolute guarantee. |
| Q0745, Q1988, Q2913, Q3878, Q5828, Q6314 | 4.5 / 3.2 / 4.9 | ADVFL14-05, R-03, S-01, T-01. A **passive or tap-fed sensor cannot drop packets itself**, but some can trigger session resets or ask a firewall to block. "Cannot block anything" overstates it. | No | Re-check the rationales | **Low.** "IDS detects, IPS (inline) blocks" is the exam-standard distinction. Q6120 and Q6121 already teach the nuance. |

**Further candidates found by this report's read-only scan.** The scan quoted the matching sentence of each hit. These
were not checked, and some are simply correct.
- **RTOS "guarantee" wording:** Q1949 (knowledge check), Q2724, Q4255.
- **Unqualified "IDS / passive sensor does not block":** Q0046, Q1405, Q1995, Q1996, Q2040, Q2914, Q3537, Q4721, Q6112,
  Q6526. Q2040 says "cannot drop the packets", which matches the corrected nuance.
- **Same risk level:** low, for the same reasons as above.

**Corrected lesson themes whose bank items were never cross-checked.** For these, the repository identifies **no**
bank items. The evidence that is missing is a bank scan after each correction round (r4–r6).
- cloud is not only "rented" (3.1-C01);
- air gaps include wireless (3.1-C18);
- IPsec tunnel mode encrypts only with ESP encryption (3.2-C26);
- tokenization can be reversible or irreversible (3.3-C22);
- regulated data includes binding industry rules such as PCI DSS (3.3-C01);
- data sovereignty is more than storage location (3.3-C16/17);
- zero RPO and synchronous replication (5.2-C31);
- an MOA's enforceability depends on its terms (5.3-C09);
- the right to erasure is qualified (5.4-C19);
- SOC 2 Type 1 vs Type 2 (5.5-C01);
- "examination" vs audit (5.5-C06);
- offsite vs offline/immutable backups (3.4-C16).

The keyword scan found 3 to 51 items per theme. They are mostly ordinary uses of the term, and nothing establishes an
error. **Precaution:** if a bank explanation states one of these topics more absolutely than the lesson does, trust the
lesson's qualified version and the official objectives.

---

## 5. Eight-week study plan (17 November 2026 – 11 January 2027)

**Rules this plan follows.**
- Inside the engine it uses **only SAFE TO USE features**: Study, Sequential Learning, Objective Test, Domain Test,
  Mixed Practice, Custom Quiz, PBQ Practice, and optionally `--exercise` and `--study`.
- Where the engine has no SAFE feature, external methods fill the gap:
  - **spaced repetition:** your own flashcards;
  - **cross-session weak-area tracking:** your own error log;
  - **timed exam simulation and readiness:** third-party practice exams.
- Plan for about **2 hours on weekdays and 3–4 hours on one weekend day**. Each week has a **buffer day** (Sunday) for
  catch-up and the weekly check. Expect less time around 24–26 and 31 December.

**Exam weights** (CompTIA): D1 General Security Concepts 12 %; D2 Threats, Vulnerabilities and Mitigations 22 %;
D3 Security Architecture 18 %; **D4 Security Operations 28 %**; D5 Security Program Management and Oversight 20 %.
D4 gets two weeks.

### Your daily routine (use every study day)

1. **Learn (45–60 min) — Study page.** Read today's objective with the official v5.0 objectives PDF open beside it.
   - Tick off each official bullet as you meet it.
   - Write a 5-line summary in your own words.
   - Look up anything marked "official term" (no primary-source definition) in your second source.
2. **Practise (30–40 min) — Sequential Learning** for today's objective, **or Objective Test** with 20–30 questions
   and immediate feedback. Pick your confidence honestly: "Sure", "Unsure" or "Guess".
3. **Review every miss *and* every lucky guess (15–20 min).** A lucky guess is a correct answer you marked "Unsure"
   or "Guess".
   - Read all four option rationales.
   - Write one line per miss in your **error log**: the date, item ID, objective, why you were wrong, and the rule you
     learned. Keep it in a notebook or spreadsheet.
4. **Retain (10–15 min) — your own flashcards.** Use Anki or paper cards. Make cards from your error log, from the
   comparison tables in the lessons (IDS vs IPS, MOU vs MOA, RTO vs RPO…) and from the acronyms you keep missing.
   Review the cards that are due.
5. **Two or three times a week (20–30 min) — PBQ Practice** on the week's objectives. Record your **first-attempt**
   score in your log.

### Weekly check (every Sunday, about 60–90 min; all SAFE features)
- **Domain Test** on the week's domain(s): 40–60 questions, "Review everything at the end", no notes.
- **Mixed Practice**, exam-weighted, 30 questions: a cumulative check of everything you have covered so far.
- Re-read your error log for the week, and turn the repeat mistakes into flashcards.
- **Criteria for moving forward:** every objective of the week read; the Domain Test **≥ 75–80 %** with no objective
  far behind; first PBQ attempts **≥ 70 %**; and you can explain the week's key comparisons aloud. If not, spend the
  buffer day on the weakest objective (Objective Test plus re-reading the lesson) before moving on.
- These are **learning checks, not readiness evidence**. The questions come from the bank you are learning with.

### Week by week

| Week | Dates | Main objective | Objectives | In the engine (order) | External |
|---|---|---|---|---|---|
| 1 | 17–23 Nov | Foundations | **1.1–1.4**, start **2.1** | Study → Sequential Learning per objective → Objective Test; PBQ Practice (1.x PBQs) | Start a video course (D1) and a study guide; set up flashcards and the error log. **Optional baseline:** a short third-party diagnostic (30–50 questions), not for scoring readiness. |
| 2 | 24–30 Nov | Threats and mitigations | **2.1–2.5** | Study → Sequential Learning → Objective Test; PBQ Practice (2.4 has 10 PBQs); Sunday: Domain Test D1 + D2, Mixed Practice | Video and book D2; flashcards for attack types and indicators |
| 3 | 1–7 Dec | Security architecture | **3.1–3.4** | Study (the rewritten D3 lessons) → `--exercise 3.x` for exercise feedback → Objective Test; PBQ Practice (D3 has 29 PBQ-objective links); Sunday: Domain Test D3 | Second source for cloud, IaC, network appliances, data protection and resilience |
| 4 | 8–14 Dec | Security operations I | **4.1–4.5** | Study → Sequential Learning → Objective Test; PBQ Practice (4.5 has 14 PBQs: firewall rules, secure protocols) | Practise reading firewall rules and logs from your second source |
| 5 | 15–21 Dec | Security operations II, then governance | **4.6–4.9**, **5.1** | Study → Objective Test; PBQ Practice (4.8 incident response, 4.9 data sources); Sunday: Domain Test D4 (60 questions) | Incident-response process and forensics in your second source |
| 6 | 22–28 Dec | Governance, risk and compliance | **5.2–5.6** | Study (rewritten D5 lessons) → `--exercise 5.x` → Objective Test; Sunday: Domain Test D5 | **Third-party full-length timed exam #1 (27 or 28 Dec)** under the conditions in §6. Analyse it the next day. |
| 7 | 29 Dec–4 Jan | Close the gaps | weakest 3–5 objectives from the error log and exam #1 | Custom Quiz on the weak objectives (medium + hard) → re-read those lessons → PBQ Practice on weak PBQ skills; Mixed Practice exam-weighted every second day | **Exam #2 (about 31 Dec)** and **exam #3 (about 3 Jan)**, from a second provider. **Decision checkpoint: 4 January** (§6). |
| 8 | 5–10 Jan | Consolidate and rest | all; the weakest areas | Short Custom Quizzes on weak areas; re-read your summaries; light PBQ practice; no new topics after 8 Jan | **Exam #4 (about 6 Jan)** on a fresh, never-seen form. 9 Jan: light review only. 10 Jan: rest, logistics (ID, route or online-proctoring check), early night. |
| Exam | **11 Jan** | — | — | Nothing new that morning | Read each question twice; flag and return; PBQs: skip and come back if one stalls you |

**What this plan does not use, and why.**
- **Experimental pages:** their figures are unverified (§2).
- **The engine's Mock Exam:** it is rated USE WITH CAUTION, so it is not part of the plan. If you want an extra timed
  sitting, you may use it for pacing only and **ignore its percentage**.

---

## 6. Independent exam-readiness verification

**Official facts vs unofficial thresholds.**
- **Official (CompTIA):** up to 90 questions, 90 minutes, multiple choice plus performance-based questions; pass mark
  **750 on a 100–900 scale** (`exam_profile_sy0_701.json`, retrieved from comptia.org on 2026-11-07).
- **What CompTIA does not publish:** how raw answers convert to the scaled score, how PBQs are weighted, or how many
  PBQs there are. **There is no official percentage that equals a pass.**
- **The percentages below are this report's advisory, unofficial thresholds** for third-party practice exams. **No
  third-party score guarantees a pass.** The engine's own mastery or readiness figures are **not** proof of readiness.

**How to test yourself.**
1. **Use at least two different reputable providers**, all previously unseen. Possible sources include CompTIA's own
   CertMaster Practice, the practice exams that accompany widely used SY0-701 video courses and study guides, and
   Sybex-style practice-test books. Check that each is written for **SY0-701**.
   - **Never use "brain dumps"** (leaked real questions). They break the CompTIA candidate agreement and teach
     memorisation.
   - Do not import outside questions into this engine.
2. **Simulate the exam.** Full length, 90 minutes, one sitting, no notes, no pausing, no looking things up, phone away,
   same time of day as your exam, and PBQs included where the provider offers them.
3. **Score only your first attempt.** A retaken exam measures memory, not readiness.
4. **Analyse each exam the next day.**
   - Calculate your score **per domain**.
   - List every miss **and every lucky guess**. During the exam, mark each answer as sure / unsure / guess.
   - For each, write why the right answer is right **and why each distractor is wrong**.
   - Feed the weak objectives into week 7 and 8 practice (Custom Quiz plus lessons).
5. **Compare across providers.** Look at trends and consistency, not one number.

**Advisory thresholds** (unofficial; first attempts on unseen, timed, full-length exams):

| Signal | What it suggests |
|---|---|
| **Keep 11 January:** ≥ 3 exams from ≥ 2 providers, the **two most recent ≥ 85 %**, every domain ≥ 75 % on each, PBQ-style tasks ≥ 75 %, and few lucky guesses (under about 10 % of your correct answers) | Strong, consistent readiness evidence |
| **Borderline:** scores 75–84 %, **or** one domain 65–74 %, **or** a spread of more than 10 points between providers | Focus week 8 on the weak domain. Take one more fresh exam before 8 January; keep the date only if it reaches the "keep" row. |
| **Seriously consider rescheduling:** the two most recent exams **< 75 %**, **or** any domain < 65 % on two exams, **or** PBQ-style tasks consistently < 60 %, **or** scores falling | Not yet ready. Two to four more weeks of targeted study, then re-test. SY0-701 English remains available until **11 June 2027**. |

**Accounting for difficulty.**
- Providers differ, and some are deliberately harder than the real exam. Read the provider's own guidance on what
  score it considers passing.
- Compare each result with that provider's guidance, and track the trend **within the same provider**.
- Do not average away a weak domain.
- If you are consistently 5–10 points above a harder provider's stated pass mark, and at or above 85 % on a typical
  one, that is better evidence than any single score.

**When to decide.**
- **Preliminary check: 28 December**, after exam #1.
- **Final keep-or-reschedule decision: 4 January 2027**, after exam #3.
- Before then, **check your booking's rescheduling deadline and any fee** in your Pearson VUE / CompTIA confirmation;
  they are not in this repository.
- **Confirm today** that your appointment is for **SY0-701**. CompTIA said Security+ V8 would appear around 17 November
  2026, but SY0-701 stays available until its retirement.

**Inside the engine, as a supplement only.**
- Keep a written record of your third-party scores yourself.
- The repository's design-only protocol (`exam-readiness-protocol.md`) proposes similar targets. They are internal,
  not CompTIA criteria, and have never been validated.

---

## 7. Open findings and accepted limitations

Categories: **P** production defect or gap · **S** shadow-only (code no learner page uses) · **T** test
infrastructure · **C** content-accuracy risk · **M** readiness/mastery-measurement limitation · **O** accepted
operational limitation.

| ID | Cat. | Sev. | Status | What it is | Affects my studying | Consequence for you | Precaution | Blocks SAFE? |
|---|---|---|---|---|---|---|---|---|
| Mastery/evidence engine (Codex cycles 8–14, B-01…B-36; owner policies P-4, P-5, P-6, P-7) | M/P | various (medium–high history) | Full adaptive mastery **NO-GO**; refactor S2–S3 shadow done, S4 frozen, S5 not started | Mastery levels, adaptive selection and holds are not verified | **INDIRECTLY** | Experimental pages can over- or under-state your mastery | Ignore every mastery figure | Yes, for W9–W18; no, for the SAFE pages |
| Readiness and mock qualification (CYC14-01/03/05 FIXED-LOCALLY, not formally re-verified) | M | medium | experimental | Readiness verdicts and which mocks "count" | **YES** if you use them | False sense of readiness, or false alarm | Use §6 instead | Yes, for W16–W18 and the mock qualification line |
| Review schedule (`learning.py`; FV-01 low) | M | low (FV-01) | experimental; no clean audit | Due items may be mistimed; one legacy item can stay due forever | **INDIRECTLY** | Poor spacing if relied on | Own flashcards | Yes, for W11 / C8 |
| FL-12 "Weakness identification" | P | — | **GAP** | No reliable cross-session weak-area view | **YES** | You must track weak areas yourself | Error log | No (SAFE pages give per-session breakdowns) |
| FL-12 "Accurate progress tracking" | M | — | PARTIAL | Counts reliable; analytics experimental | **INDIRECTLY** | Mixed reliable and unreliable figures on one page | Use counts only | Yes, for W12 (caution) |
| FL-13 final acceptance gates + student-readiness report | P | — | this report covers the readiness part; final acceptance audit not done | Overall product not accepted | **NO** directly | — | — | No |
| FL-14-F1 web exercise feedback | P | — | deferred (design proposal required) | Web shows exercise prompts only | **YES** (minor) | No answers on the web | Use `--exercise` | No |
| Domain 3/5 lesson labels (`agent_draft`, caveat "NOT yet independently reviewed") | C | — | outdated since the 16 Nov acceptance; tool removed, so not updated | Conservative label inaccuracy | **NO** (accuracy unaffected) | You may under-trust those lessons | Know they were independently accepted | No |
| FL-11 follow-ups (§4E): 9 named items + scan candidates | C | not assigned | **unchecked** (FL-11 TODO) | Bank wording simpler or more absolute than the corrected lessons | **YES** (low) | You might learn an overstated rule | Prefer the lesson's qualified wording | No (keys defensible; no open finding) |
| Definitions only partly source-checked (95 unverified, 268 partial in CX-8; 139 never checked in C1) | C | — | disclosed | Verification gap, not a known error | **INDIRECTLY** | An unseen error is possible | Second source for key terms | No under P-14 |
| CA-08/09 near-duplicates; CA-11/14 weak legacy distractors; CA-16/17 PBQ realism | C | low | open | Minor item quality | **INDIRECTLY** | Some familiar or easy items | Don't over-weight repeats | No |
| Not-installed gap items Q7003, Q7034, Q7036, Q7152 | C/M | — | open | Some concepts have fewer independent items | **NO** for practice | Affects mastery evidence only | — | No |
| P-11 Q5124/Q5233 objective remap | C/M | — | owner-pending | Objective attribution of two items | **NO** | — | — | No |
| Acronym notes: 150 of 175 citations `agent_knowledge` | C | — | disclosed | Weak source checks | **YES** if you use `--acronyms` | A note could be imprecise | Check against your study guide | Yes, for C12 (caution) |
| Objectives edition: coverage built from v5.0; the repository PDF is v2.0 (13 differences) | C | — | documented | Edition differences (e.g. "implicit trust zones") | **INDIRECTLY** | Confusion if you read the v2.0 PDF | Study from v5.0 | No |
| BR-02 PBQ multi-select single click (Windows browser) | P | low | manual check pending | Browser quirk on your machine | **INDIRECTLY** | A second click may be needed | Check that your selection registered before grading | No |
| FV-02 hand-edited `confidence` crash | P | low | open | Only if a history file is edited by hand | **NO** (if you don't edit files) | — | Never hand-edit `data/user` | No |
| Desktop Chromium only tested | P/T | — | gap | Other browsers untested | **INDIRECTLY** | Rendering quirks possible | Use Chrome or Edge on desktop | No |
| First launch on your real data never run by an agent (by rule); your history is 10 pre-fingerprint MCQ rows; 3 of those items changed since | P/M | — | owner's own launch | Old answers on changed items count as history only | **NO** for SAFE pages | Experimental pages may ignore them | — | No |
| ADVS4T-01 | S/T | medium | **unresolved**; S4 frozen | Two overlapping gate runs can certify an inventory one run never checked | **NO** | None for learning (development gates only) | Operating rule: never run two full gate runs concurrently (mitigates, does not close) | No |
| ADVS4T-02 | S/T | low | **unresolved** | Skipped sub-tests with text labels mis-recorded by the gate runner | **NO** | — | — | No |
| ADVS4R-01 | O | (medium) | **accepted limitation** | The frozen gate copy is not a write barrier; deliberate edit-and-restore during a run is undetected | **NO** | — | Single trusted operator | No |
| ADVS4S-01 | O | (medium) | **accepted limitation** (accurately scoped) | Deliberate replacement of results files during a run is undetected; accidental reuse is prevented | **NO** | — | Single trusted operator | No |
| ADVS4S-02 | O | (medium) | **accepted limitation** for deliberate edits; the reviewer judged its scope **not accurate as documented** because of ADVS4T-01 | A mid-run inventory edit is undetected | **NO** | — | No concurrent gate runs | No |
| EQX-01 (ADVS4R-03) | S | — | registered equivalence exception | Shadow Rule C is stricter than production Rule C (production unchanged; P-4 pending) | **NO** | — | — | No |
| ADVFL14U-01, U-02, C-01, C-02 | S | medium / medium / high / low | open against the **removed** authoring tool | Authoring-tool defects; the tool is removed and cannot run | **NO** | — | Re-enabling needs restore + fixes + review + owner approval | No |
| Intermittent browser test `test_04_end_of_session_review` | T | — | fixed with a test-only wait (3/3, gates passed) | Test timing, not app behaviour | **NO** | — | — | No |

---

## 8. What I Should Do Starting Today

1. **Should I start using the engine today?** **Yes**, for learning and graded practice, with the 7 SAFE web pages.
   Start with objective 1.1 today.
2. **Which features first?**
   - **Study:** read 1.1 with the official v5.0 objectives open.
   - **Sequential Learning** or **Objective Test** for 1.1: answer honestly and choose your confidence each time.
   - Read **all four explanations** after every miss and every lucky guess.
   - Later this week: **PBQ Practice**, with the first attempt counted. On Sunday: **Domain Test** for Domain 1.
3. **What to avoid or treat cautiously.**
   - **Do not rely on:** Dashboard, Today, Objective Mastery, Readiness, Readiness Tracker, Study Planner, and the CLI
     `--readiness`, `--plan` and `--tracker`.
   - **Use with caution:** Mock Exam (its % is not readiness), Adaptive Session, Adaptive Quiz, Spaced Review, Progress
     Analytics (counts only), `--review`, `--acronyms`.
   - Ignore PBQ Practice's "Next step" suggestion.
4. **External resources alongside the engine:**
   - the official **CompTIA SY0-701 v5.0 objectives** PDF;
   - **one video course** and **one study guide book** written for SY0-701, as your second source;
   - **your own flashcards** (Anki or paper) and **error log**;
   - **at least two independent practice-exam providers**, for four or more unseen, timed, full-length exams in weeks
     6–8.
5. **The three most important obstacles to relying on the engine:**
   1. **It cannot measure your readiness or mastery reliably.** Every such figure is unverified, so readiness must come
      from independent practice exams.
   2. **Its content is AI-reviewed only.** Definitions are partly source-checked, and some bank items carry simplified
      claims that were never re-checked (FL-11). Use a second source.
   3. **It has no trustworthy spaced repetition or cross-session weak-area tracking**, and repeated bank questions
      inflate scores. Keep your own flashcards and error log, and judge yourself by first attempts on unseen
      questions.
6. **What evidence would upgrade this assessment:**
   - an independently accepted **S5**, so mastery, review schedule and readiness run on the verified evidence model,
     with the owner's P-4 to P-7 decisions and a clean independent audit;
   - the **FL-11 checks** on the §4E items and a bank scan for every corrected lesson theme;
   - **human or SME sampling** of lessons and items (beyond P-14);
   - the **Domain 3/5 lesson labels** updated to match their independent acceptance;
   - **web exercise feedback** (FL-14-F1);
   - **testing in more than one browser**;
   - for exam readiness, **your own repeated results on independent exams**. Nothing in the engine can substitute for
     that.

**Overall conclusion.** The engine is **suitable for personal study under P-14**: lessons, graded practice and PBQs on
the 7 SAFE web pages (and 6 SAFE CLI modes), labelled AI-reviewed, not human-verified.
- **Content accuracy is not human-verified.**
- **Mastery and readiness measurement is not verified**, and S4 is **SHADOW — NOT ACCEPTED, FROZEN**.
- **Your exam readiness is unknown** until independent practice exams show it.
- Study with the engine, and judge readiness outside it.
