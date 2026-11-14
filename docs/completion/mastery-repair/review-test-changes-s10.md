# Review: test-assertion changes in engine-notes §10

Reviewer: independent AI agent, read-only (not human/SME). Date 2026-11-08.

## How I checked this, and a limit
`tests/test_final_learner_scenarios.py` is **untracked** (`git status`: `??`). That means no git diff exists for it, so
I could not see the earlier assertions from git. I judged the current code (lines 101-131 and 220-251) against the
"before" wording recorded in engine-notes §10. I also re-ran the scenarios in a temp cwd with my own script, to see
what the assertions actually guard.

## 1. ImprovingLearner: demonstrated -> established (demonstrated + at_risk); staged counts at_risk
**Verdict: legitimate consequence of an intended policy change, with one residual coverage gap (no hidden defect found).**

- `mastery.py` (lines 21, 377-387) gives `at_risk` only after the demonstrated threshold was met. So
  "established = demonstrated + at_risk" means exactly "the threshold was reached at some point". The rise check still
  means something. Under FR-01/v4, a learner who misses a question then becomes at_risk, and the old count dropped
  because of that. The new count does not, which is the intended behaviour.
- Reproduced per-day levels: demonstrated `[0,0,2,4,0,0]` and at_risk `[0,0,2,1,5,5]`. On day 4, misses on 4.5-C01
  (Q0770, Q0001, Q4539) and 4.5-C16 (Q0772) set all five established dimensions to at_risk. The at_risk-explained check
  (every at_risk level has a recorded miss) still holds and is unchanged.
- **Residual gap:** the run now ends with **0 demonstrated** for a learner at about 85-90% accuracy, and no test
  asserts anything about this. The only remaining demonstrated assertion is `sum(second half) > sum(first half)`,
  which passes narrowly (4 > 2). Cause: in the final sitting (day 5) the engine served due reviews and new concepts
  (C02, C05, C11, C12, C13) and never returned to the at_risk concepts C01/C16. Fresh items existed for them
  (for example Q2265 and Q4555 on C16, with no miss in the window). I found nothing in the documented policy that
  requires re-serving at_risk concepts within one day, so I do not class this as a defect. But the test can no longer
  catch a regression in which established levels never return to demonstrated.
  Recommendation: add a longer-run or targeted assertion, for example "an at_risk dimension with an unseen or fresh
  item is re-served within N sittings and can return to demonstrated". Alternatively, record this as an open policy
  question (D-1 style) on prioritising at_risk recovery.
- The `staged` change follows the same reasoning (an at_risk level drops the stage) and is acceptable on the same terms.

## 2. Underconfident: guess_streak
**Verdict: legitimate; it does not hide a defect. Net coverage is roughly equal, not stricter as claimed.**

- The per-concept loop ("every 3-guess run teaches") is **vacuous on the current seed**. My re-run found 0 runs of 3
  guesses on one concept in the 30-step trace. So the seeded part currently asserts nothing.
- The real guard is the new deterministic always-guess run (6 steps, 4.5). I reproduced it: the first two steps have no
  `guess_streak`, and steps 3-5 have `guess_streak` (with `teach` set by `adaptive_policy.py` lines 131-135; the action
  stays `confirm`, which matches docs/adaptive-policy.md "teach first"). If guess_streak broke, this run would fail,
  so the rule is still tested. It is also no longer luck-dependent, which is better than "appears in this seeded trace".
- Minor suggestion: assert the position as well (absent on steps 1-2, present from step 3), so that a threshold
  off-by-one would be caught. Today `assertIn(..., guesser.modifiers())` passes whatever the threshold is, as long as
  the modifier fires at least once in 6 steps.

## Summary
Neither change hides an engine defect I could reproduce. Both follow from policy v6 on the reviewed levels plus FR-01.
Follow-ups (not blockers):
- (a) Add a check that at_risk dimensions recover. The improving learner currently ends with zero demonstrated, and no
  test guards that.
- (b) Pin the guess_streak threshold position in the direct run.
