# Gate 2 — Adaptive intelligence audit (read-only)

Reviewer: independent read-only AI agent. Synthetic in-memory histories only; generation was tested with an in-process
fake provider (no network, no paid calls). Scripts are in `scratchpad/audit/g2/`. The audit lead re-ran the starred
(★) probes and got the same output.

Bank facts: 1,889 assessments (1,856 reviewed, 33 without a review record). Tiers: 1,629 medium, 147 hard, 93 easy,
20 foundational (foundational maps to easy, so there are 3 tiers × 2 outcomes × 3 confidences = 18 categories).

## 18 categories: all PASS when called directly
`t1_categories.py`: each category ran for every tier and for both MCQ and scenario items (144 runs, 0 failures).
Action, target tier, teach flag, review minutes, rationale and misconception flag all matched across
`docs/adaptive-policy.md`, `data/adaptive_policy_v1.json` and `decide()`.

| Category | Action / tier / teach | Category | Action / tier / teach |
|---|---|---|---|
| easy-correct-guess | confirm / easy / no | medium-incorrect-guess | step_down / easy / yes |
| easy-correct-unsure | confirm / easy / no | medium-incorrect-unsure | teach / medium / yes |
| easy-correct-sure | advance / medium / no | medium-incorrect-sure | challenge_misconception / easy / yes |
| easy-incorrect-guess | teach / easy / yes | hard-correct-guess | confirm / hard / no |
| easy-incorrect-unsure | teach / easy / yes | hard-correct-unsure | confirm / hard / no |
| easy-incorrect-sure | challenge_misconception / easy / yes | hard-correct-sure | confirm_transfer / hard / no (**unreachable in sessions, D4**) |
| medium-correct-guess | confirm / medium / no | hard-incorrect-guess | step_down / medium / no |
| medium-correct-unsure | confirm / medium / no | hard-incorrect-unsure | step_down / medium / yes |
| medium-correct-sure | advance / hard / no | hard-incorrect-sure | challenge_misconception / hard / yes |

- **Unknown confidence:** `None`, `""`, `"maybe"` and `"SURE"` are all treated as unsure and noted. PASS.
- **Modifiers:** all six behave as documented (`t2_modifiers.py`). PASS.

## Mechanisms
- **Spacing and decay:** 11.9 h gives emerging; 12 h gives demonstrated. Day 45.4 is demonstrated; day 45.6 is at_risk. Only a new sure-correct answer clears at_risk. PASS.
- **Retention gap:** an answer at 6.99 d does not count; 7 d does. A guess gives only emerging. PASS.
- **Calibration:** 40% sure-wrong gives overconfident; 3/3 unsure-correct gives underconfident. 1 wrong in 3 still counts as calibrated, because the threshold is 0.34. PASS.
- **Misconception signals:** a repeated wrong option raises a signal and a later correct answer clears it. The `confident_errors` signal never clears (DC5).
- **Sourcing order:** PASS.
  - Unseen items come before cooled-down ones (24 h cooldown), then least-recently-seen, with a similarity filter and a relaxed fallback.
  - The cache serves `generated_reviewed` items only, then the nearest tier, then a related concept, then drafts last (provisional).
  - Doc mismatch: `docs/phase1-checklist.md:45` says drafts come before the cache.
- **Generation:** disabled by default, and the string "true" is rejected. Session limit and validation are enforced. Items are stored as `G-…` with status `generated_unreviewed`. Reviewed items are served as provisional and never count. PASS, but see D5.
- **Review alternation:** uses the latest timestamp and ignores future records. PASS.
- **Inventory exhaustion:** flagged, and the session moves on. PASS.

## Investigated topics

| Topic | Finding | Evidence |
|---|---|---|
| (a) Weak concepts monopolising all-objective sessions | **No monopoly by priority; the real problem is alphabetical ordering and a review loop.** Concepts without evidence are ordered by concept ID. A learner weak in Domain 3 saw 150/150 steps in Domain 1 and never reached Domain 3. A learner weak in 1.1 saw item Q0034 43 times (D1). | `t3a_weak_monopoly.py`, `t3a2_weak_first.py`, ★ `t3a3_review_starve.py` |
| (b) Strong concepts' spaced review | Reviews are 28% of steps (94 items, 71 concepts) for a strong learner over 21 days × 30 steps. Retention was demonstrated for 56/82 concepts; 7/69 demonstrated concepts were never reviewed; 14 items were overdue at the end, by up to 7 days. **98% of steps were in Domain 1** (12% exam weight). | `t3b_strong_weeks.py 21 30 all` |
| (c) Memorisation counted as mastery | **Yes for MCQ mastery.** Miss a hard item, re-answer it sure-correct 30 min later, and advanced is "demonstrated". Repeat it 8 days later and retention is "demonstrated". MCQ mastery gives no first-attempt discount (PBQ mastery does). This is documented ("repeats included"), but the learning effect is real. | `t3c_memorize.py` |
| (d) Guessing / provisional inflation | Mastery never credits guess or unsure answers. Provisional items, drafts and `G-` items are excluded from mastery and readiness (PASS). However, **readiness accuracy gates count guess-correct answers fully**, and readiness PBQ evidence ignores confidence. | `t4_readiness.py`, `t3f_conflict.py` |
| (e) Short mocks | Two 10-item mocks on two days fully satisfy the mock gate (known). New: the "two days" rule is bypassable (D2). | ★ `t4_readiness.py` B |
| (f) MCQ vs PBQ conflicts | Strong MCQs plus a 10% PBQ gives stage "application", PBQ "attempted", and no conflict flag; `start()` ignores PBQs (`after_pbq` does remediate). Failed MCQs plus a 100% PBQ gives stage None, PBQ demonstrated, and the explanation omits the misses. | `t3f_conflict.py` |

## Confirmed defects

| # | Sev | Defect | Location | Evidence |
|---|---|---|---|---|
| ★ D1 | **High** | Reviews starve behind one item. `start()` always serves `due[0]`, and `learning.due_question_ids` returns due items in bank order, not most-overdue first. A struggling learner gets the same missed item repeatedly while others are never reviewed. | `adaptive_session.py:103` (`review_step(due[0])`), `learning.py:97-101` | Reproduced: 42/42 reviews were Q0034; 23 of 24 missed items never reviewed; 80 items due at the end. An item 30 days overdue loses to one 1 hour overdue (`t9_alternation.py` case 6) |
| ★ D2 | Medium | The "two mocks on different days" rule counts distinct days across ALL mocks, not the last two. A failing mock on day 3 plus two passing mocks on day 11 passes the gate. | `readiness.py:343` | Reproduced: scenario B gives verdict `evidence_consistent_with_readiness`. Contradicts `docs/qa-audit-2026-11-07.md:118` |
| ★ D3 | Medium | The top readiness verdict needs no confident first-attempt knowledge. With all first attempts guessed (80% correct), 30 sure-correct repeats of the same items 8 days later (retention and calibration gates), 5 guessed PBQs at 72% and two all-guessed 10-item mocks, the verdict is `evidence_consistent_with_readiness`, while 0 concepts are "supported" and 164/167 have no mastery stage. | `readiness.py:257-266`, `:327-346` | Reproduced (scenario A). Adversarial confidence pattern; the short-mock part is known, but the readiness/mastery disagreement is new |
| ★ D4 | Medium | `move_on` fires on the first hard success, so `confirm_transfer` never happens in a session. Mastery includes the attempt just made, "advanced" needs only 1 hard question, and the move_on modifier then triggers. The explanation claims advanced was "already demonstrated". | `adaptive_session.py:150`, `mastery_policy_v1.json` (advanced N=1), `adaptive_policy.py:136-139` | Reproduced: Q0051, the first-ever attempt on 1.1-C09, triggers move_on. 0/150 strong-learner steps used confirm_transfer |
| D5 | Low (latent) | Enabling generation makes sessions worse and does nothing. `sourcing` returns `generate` before the fallbacks; `adaptive_session` turns that into "none" and changes concept; no code calls `GenerationService`. | `sourcing.py:157`, `adaptive_session.py:175-183` | `t8c.py`. Latent: nothing enables it today |
| ★ D6 | Low | Explanations promise review timings the scheduler does not use. `Decision.review_in_minutes` is never read; learning v1 is used instead. | `adaptive_policy.py:147-150`, `learning.py` | Reproduced: "review in 7 days" vs actual 1 day; guess-correct "1 day" vs actual 10 minutes |

## Design concerns (limitations, not defects)
- **DC1:** all-objective sessions start in alphabetical concept-ID order, with no domain weighting or interleaving. This is the main cause of topic (a) and of the 98% Domain 1 result.
- **DC2:** 38/718 concepts can never reach any demonstrated level from validated items, and 515 can reach only "application" (inventory). Once everything has been attempted, these concepts permanently rank first in `start()`.
- **DC3:** MCQ mastery and retention credit repeats of the same item, while PBQ mastery uses first attempts only. Together with 10-minute re-serving of missed items, a miss can become "advanced" within 30 minutes.
- **DC4:** the concept stage ignores PBQ results, conflicts are not flagged, and explanations omit misses.
- **DC5:** readiness PBQ evidence ignores confidence. `confident_errors` never clears. A same-timestamp miss is not at_risk.

## Readiness end to end
All three verdicts are reachable and every gate can be met; no state is unreachable. The inflation paths are D2, D3
and the known short-mock gap.
