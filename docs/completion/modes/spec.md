# Seven learning/testing modes — implementation spec (queued workflow #1, 2026-11-09)

Reuse, do not rebuild. Existing: Study page + lessons (`page_study`), Adaptive Session (`page_adaptive`, adaptive_session),
Adaptive Quiz / Spaced Review (`page_session`), Mock Exam (`page_mock`, mock_exam), PBQ Practice, mastery v7, readiness,
exposure ledger, content versioning, evidence levels. All new modes record attempts through the existing
`web_service.record_attempt` / `record_pbq_attempt` paths so mastery, exposure and content-version accounting stay
identical (no new evidence path; no evidence from repeats/provisional/retired/pre-revision items; v7 rules unchanged).

## Shared test service (new module `test_sessions.py`, no Streamlit import)
`build_session(scope, count, difficulty=None, include_pbqs=False, sampling="balanced"|"exam_weighted", feedback="immediate"|"end",
seed=None, history, now)` → session state (ordered item IDs, settings, created_at), persisted to the data dir with locked atomic
writes (resume after restart; one in-progress session per mode). Scope: {"objectives": [...]} | {"domains": [...]} | "all".
- Eligible pool = reviewed, non-retired assessment items (and PBQs if included) in scope, matching difficulty if set.
- Prefer items the learner has not seen (exposure map incl. provisional/mock/ledger); fall back to least-recently-seen;
  never duplicate an item within a session.
- `sampling="exam_weighted"` uses data/exam_profile_sy0_701.json domain weights; "balanced" spreads evenly across the
  domains/objectives in scope. Insufficient eligible items → return the honest shortfall (requested vs available) and let the
  user accept a shorter session; never pad with repeats or unreviewed items silently.
- `score_session` → overall, per-domain, per-objective, per-concept accuracy; weak concepts; full answer review with the
  correct answer and an explanation for EVERY option (existing option_explanations), BEST/MOST selection explanation.

## Modes (web pages; add to PAGES; keep existing pages working)
1. **Sequential Learning** — objectives in official order 1.1 → 5.6; per objective: lesson (existing) → questions progressing
   foundational → understanding → application → advanced using reviewed evidence levels; after a wrong answer show the
   explanation of the key and every distractor and serve an easier remediation item (lower evidence level, same concept)
   before advancing again; mastery/spacing safeguards unchanged (held items respected; explain holds); user can revisit a
   previous objective or skip ahead; progress (current objective/level) persisted.
2. **Objective Test** — choose any of 28 objectives; count; results: accuracy, concept weaknesses, answer review.
3. **Domain Test** — choose a domain; randomised across its objectives; objective- and domain-level breakdowns.
4. **Mixed Practice** — all five domains; configurable count; balanced or exam-weighted sampling.
5. **Adaptive Mastery** — the existing Adaptive Session, renamed/linked; no behaviour change except honest hold messages.
6. **Full Mock Exam** — existing Mock Exam: confirm defaults 90 questions / 90 minutes, MCQ + supported PBQs, approximate
   domain weights, navigation, flagging, review, submit, no answer reveal during the exam, explanations/scores/weaknesses
   after submission, resume, abandoned/invalid attempts never inflate readiness; state on the page that CompTIA scoring and
   PBQ distribution are not reproduced.
7. **Custom Quiz** — choose one or more domains and/or objectives, count, difficulty, optional PBQs, immediate-feedback or
   end-of-session review; honest shortfall handling.

## Tests required per mode
Selection/filtering; scoring and explanations (every option); persistence across restart; mastery & exposure accounting
(attempts recorded once, exposure marked, no evidence from repeats/provisional/retired/pre-revision, no premature mastery);
edge cases (insufficient items, empty scope, all held, invalid input); web behaviour via AppTest AND real-browser Playwright
tests in tests_e2e/ (tools/run_e2e.sh). Full core + web + browser suites and the 28-objective attainability simulation must
pass. Never weaken thresholds or tests to pass.
