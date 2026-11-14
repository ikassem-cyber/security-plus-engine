# Supervised learner pilot protocol (7–14 days) — prepared, NOT started

Prepared 2026-11-08. **The pilot has not been run and no learner outcomes exist.** It starts only after you approve
it. Mastery v2 stays off for the whole pilot.

## Day 0 — disposable smoke test (about 30 minutes, no real data)
1. Open an Ubuntu (WSL2) terminal: `cd ~/projects/security-plus-engine`.
2. Start the app on throwaway data: `SPE_DATA_DIR="$(mktemp -d)" tools/run_web.sh`, then open
   http://localhost:8501 in Edge or Chrome on Windows.
3. Visit all 11 pages (sidebar). Then answer 10 Adaptive Session questions, mixing sure, unsure and guess.
4. Complete one PBQ, including one deliberately invalid rule line; it should be rejected and not saved.
5. Start a short mock exam, answer a few items, stop the server (Ctrl+C), restart it with the **same** `SPE_DATA_DIR`
   and check that the mock resumes and progress is still there.
6. Record in `docs/pilot/pilot-log.md`: anything that looks wrong, slow, unreadable or confusing (this is also the
   first **real browser check** — the automated runs could not render the app).
7. **Go/no-go:** continue only if no answer key was wrong, nothing crashed, and restart restored progress.

## Day 1 — baseline (real data, after you approve)
- Back up first: `cp -a data/user data/user.backup-$(date +%F)` (the folder is gitignored).
- Start normally: `tools/run_web.sh`.
- Take one **full mock exam** under timed conditions, without notes. Record the overall and per-domain score; this is the
  baseline. The Readiness page is EXPERIMENTAL and uncalibrated — note what it says, but do not act on it.

## Days 2–13 — daily routine (45–90 minutes)
1. **Today** page → do every due **Spaced Review** item first.
2. **Adaptive Session**: 25–40 questions. Pick the confidence level honestly *before* revealing the answer: sure,
   unsure, or guess. Read the explanation for every wrong option, not only for your answer.
3. **One PBQ** per day, rotating competencies (firewall rules, logs, IR, IAM, cloud, crypto, risk, recovery).
4. Study a weak objective in **Study** (lessons + knowledge checks; these never count as scored evidence).
5. Log in `docs/pilot/pilot-log.md`: time spent, items answered, and every suspected wrong key, ambiguous question,
   bad distractor or confusing explanation (question ID + why).

## Retention checks
- Day 7 and day 14: a **second and third mock exam** (fresh forms; the engine prefers unseen items).
- Compare each concept marked "demonstrated" before day 7 with your later answers on *different* questions about the
  same concept. That is the main pilot measure: **do mastery predictions match later performance?** Record it in
  the log: concept, predicted level, later outcome.

## Pause or correction conditions (stop and report)
- Any confirmed wrong answer key or two defensible answers → stop using that item; record it in
  `docs/completion/defect-register.md`.
- A crash, lost answer, or progress not restored after restart.
- The same question repeating in one session outside spaced review.
- Mastery "demonstrated" on concepts you then miss on new items more than ~40% of the time (calibration failure).
- Anything that writes outside `data/user/` or exposes the app beyond localhost.

## After the pilot
Summarise the log and the defect reports; the coordinator fixes confirmed defects through the reviewed pipeline. Only
then evaluate exam readiness (`exam-readiness-protocol.md`).
