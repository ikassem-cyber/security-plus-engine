# Manual UAT checklist (B-18) — for the owner

Prepared 2026-11-11 by Claude Code (AI agent). **Nobody has filled this in yet.** It becomes acceptance evidence only
when you work through it yourself and mark each row. Automated pre-checks are in `automated-uat.md`; they do not
replace this list.

The checks come from the code and docs, not from assumptions: `src/security_plus_engine/web_app.py` (`PAGES`,
`LEARNING_MODES`), `docs/web-interface.md`, `docs/study-workflow.md`, `docs/planner.md`,
`docs/readiness-tracker.md`, `docs/completion/modes/spec.md`.

**Set-up.** Follow `launch-guide.md`. Back up first. Run the list once with a throwaway learner
(`export SPE_DATA_DIR="$(mktemp -d)"`, then `tools/run_web.sh`). Keep the same terminal for the restart checks.
Laptop checks use a normal browser window (about 1366×768). Mobile checks use the browser's device toolbar at
390 px width.

Mark each box `[x] Pass` or `[x] Fail`, and add a note for every failure (page, what you did, what you saw).

## A. Start-up and first run

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| A1 | Start `tools/run_web.sh` and open http://localhost:8501 | Dashboard opens. The sidebar shows "Security+ SY0-701", 18 pages and the history-file path inside your `SPE_DATA_DIR` | [ ] | [ ] | |
| A2 | Look at the Dashboard on an empty learner | "Answers saved" 0, "Reviews due now" 0, "No answers saved yet." | [ ] | [ ] | |
| A3 | Click through all 18 pages without answering anything | Every page loads with its heading. No red error box or traceback appears, and no file is created in the data dir | [ ] | [ ] | |

## B. The seven learning/testing modes (`LEARNING_MODES` in web_app.py)

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| B1 | **Sequential Learning**: open it; read the lesson; click "I have read the lesson: start the questions" | Objective 1.1 lesson, then questions starting at the foundational level | [ ] | [ ] | |
| B2 | Sequential Learning: answer one question **wrong** | Every option's explanation is shown, then an easier item on the same concept is served (or another item at the same level when nothing easier exists) | [ ] | [ ] | |
| B3 | Sequential Learning: open "Progress through all 28 objectives", choose another objective, click "Go to …" | You move to that objective (revisit or skip ahead works) | [ ] | [ ] | |
| B4 | **Objective Test**: choose an objective and a small count; "Build session"; answer every question | The results show accuracy, weak concepts and "Answer review (every option explained)" | [ ] | [ ] | |
| B5 | **Domain Test**: choose a domain; build and finish a short session | The results include objective-level and domain-level breakdowns | [ ] | [ ] | |
| B6 | **Mixed Practice**: build once with "Balanced across domains" and once with "Exam-weighted" | Both sessions build. Questions come from all five domains | [ ] | [ ] | |
| B7 | **Custom Quiz**: choose domains or objectives, a difficulty, tick "Include PBQs", choose "Review everything at the end" | No feedback until the end; then a full review. If too few items match, a shortfall message appears and you must click "Start the shorter session (N questions)" | [ ] | [ ] | |
| B8 | **Adaptive Mastery** (the Adaptive Session page): choose objective 1.1, "Start adaptive session", answer three questions | "Why this question:" is shown before each question; "Next step:" after each answer; "Continue" moves on | [ ] | [ ] | |
| B9 | **Full Mock Exam** (the Mock Exam page): read the page | It says 90 questions / 90 minutes, MCQs plus 3 PBQs, and that CompTIA scoring and PBQ distribution are not reproduced | [ ] | [ ] | |

## C. Confidence before reveal and explanations

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| C1 | Adaptive Session: choose an answer but **no confidence**, click "Submit answer" | "Choose an answer and a confidence rating first. Nothing has been revealed or saved." No explanation is shown | [ ] | [ ] | |
| C2 | Before submitting any question, scroll the whole page | No explanation, "Every option:" or "Next step:" text is visible yet | [ ] | [ ] | |
| C3 | Submit with a confidence rating | One line per option, each marked with the word **[Correct]** or **[Wrong]** (not only a colour or symbol) and its own explanation; your answer is marked "(your answer)" | [ ] | [ ] | |
| C4 | Answer a question wrong (any mode with immediate feedback) | The correct answer and explanations for **all** options are shown, including the one you picked | [ ] | [ ] | |
| C5 | **Study** page: open an objective section and answer a knowledge check | Immediate feedback with explanations. Knowledge checks are not scored and do not change the Dashboard answer count | [ ] | [ ] | |

## D. PBQ practice

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| D1 | PBQ Practice: pick a PBQ, fill every part, choose a confidence, "Submit PBQ" | A graded result with partial credit per part; status words "[Correct]"/"[Wrong]"; the solution is shown | [ ] | [ ] | |
| D2 | Submit a PBQ with one part left blank | You must tick "I understand … is blank …" before it is graded | [ ] | [ ] | |
| D3 | A multi-select or ordering part | The list opens with one mouse click | [ ] | [ ] | |
| D4 | "Try again (new attempt)" | A fresh, empty attempt starts; the earlier attempt stays in history | [ ] | [ ] | |

## E. Mock exam

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| E1 | Length 10, "Start mock exam"; answer an item with a confidence and "Save answer"; use Previous / Next | A countdown is visible. No correct answer or explanation is revealed during the exam | [ ] | [ ] | |
| E2 | "Flag / unflag" an item, then open "Review and jump" and "Go to item" | The list shows answered / flagged / unanswered counts, and the jump works | [ ] | [ ] | |
| E3 | Stop the app (Ctrl+C) during the mock, restart it in the same terminal, open Mock Exam | The same mock resumes with your saved answers | [ ] | [ ] | |
| E4 | "Submit exam" with unanswered items | You must tick "I understand N items are unanswered" first. The result shows a raw percentage (not a scaled score), weak concepts and a full answer review | [ ] | [ ] | |
| E5 | Read the result and the page captions | Only full-length (90-item) mocks count toward the experimental readiness gate; shorter ones are practice | [ ] | [ ] | |

## F. Readiness, Readiness Tracker, benchmark log, Study Planner

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| F1 | **Readiness** page | Starts with an EXPERIMENTAL warning; read-only; never says "exam ready" or predicts a pass | [ ] | [ ] | |
| F2 | **Readiness Tracker**: read the overall status, then choose an objective and a concept in the drill-down | The verdict is shown word for word with gates met; the drill-down lists levels per dimension, due reviews and latest evidence. "What the metrics mean" explains the terms | [ ] | [ ] | |
| F3 | **Benchmark log** (form on the Readiness Tracker): enter a provider, today's date and score `70/90`, then "Record benchmark result" | "Benchmark result recorded."; the form clears; the result appears in the comparison, labelled uncalibrated | [ ] | [ ] | |
| F4 | Benchmark form: enter score `750` | Refused ("Not recorded: …"); a scaled score is not accepted | [ ] | [ ] | |
| F5 | **Study Planner**: change "Study time available per day" and "Exam date" | Today's blocks, warnings and calendar update. The page says it is advisory and writes nothing (the Dashboard answer count does not change) | [ ] | [ ] | |

## G. Persistence across restart

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| G1 | Note the Dashboard "Answers saved" number. Stop the app (Ctrl+C) and start it again in the **same** terminal | The number is unchanged; Progress Analytics shows the same answers | [ ] | [ ] | |
| G2 | Start an Objective Test, answer one question, restart the app, open Objective Test again | The in-progress session resumes where you left it | [ ] | [ ] | |
| G3 | Sequential Learning after a restart | It returns to the objective and level you reached | [ ] | [ ] | |
| G4 | Refresh the browser tab (F5) in the middle of an Adaptive Session | Submitted answers are kept; no answer is counted twice | [ ] | [ ] | |

## H. Layout: laptop and mobile width

| # | Check | Expected result | Pass | Fail | Note |
|---|---|---|---|---|---|
| H1 | Laptop window (about 1366×768): Dashboard, Adaptive Session (with feedback shown), Mock Exam, Readiness Tracker, Study Planner | Text is readable; no sideways scrolling of the whole page; buttons are reachable | [ ] | [ ] | |
| H2 | Mobile width (390 px): open the sidebar (the arrow at top-left), pick a page, close the sidebar | Navigation works; the page is readable without sideways page scrolling (wide tables may scroll inside their own box) | [ ] | [ ] | |
| H3 | Mobile width: answer one Adaptive Session question and one PBQ part | Radio buttons, select boxes and "Submit" buttons can be tapped; the feedback is readable | [ ] | [ ] | |
| H4 | Keyboard only (Tab / Shift+Tab / Enter / Space) on the Adaptive Session page | A visible focus ring; you can choose an answer, a confidence and submit without the mouse | [ ] | [ ] | |

## Sign-off

| Field | Value |
|---|---|
| Tester | |
| Date | |
| Data directory used (throwaway or `data/user/`) | |
| Checks passed / failed | / |
| Failures raised as defects (IDs) | |
| Overall decision (accept / accept with defects / reject) | |

Passing this checklist is a usability acceptance of the software. It is **not** SME verification of the content and
**not** evidence of exam readiness (`docs/completion/limitations.md`).
