# Independent review: AC-01..AC-05 fixes and web UI batch (2026-11-08)

Reviewer: an independent AI agent working read-only. It did not write these changes. This is not SME verification.

Method:
- Every Python run used a fresh `mktemp -d` cwd, a fresh `SPE_DATA_DIR` and `PYTHONPATH=<repo>/src`.
- Probes and mutation copies were kept in the session scratchpad, outside the repository. `data/user/` was not read
  and was excluded from the copy.
- The browser suite was not re-run. Browser evidence was judged from `docs/completion/browser/logs` and the test code.
- Only this file was edited.

**Result: 0 critical, 0 high, 1 medium defect (FR-01), 0 low defects, 5 concerns.**

Tests run against the live repo with `.venv-web/bin/python`:
- Suites: `test_acceptance_review_fixes`, `test_mastery`, `test_retired_and_review_queue`, `test_web_br_fixes`,
  `test_web_phase1`, `test_web_final_fixes`.
- Result: `Ran 90 tests in 118.106s` / `OK`.

## A. Mastery policy v4 and AC-02..AC-05

### AC-01: VERIFIED (original repro), but see FR-01
- The original repro now stays `at_risk`, with stage `None`. Repro on the real bank (1.1-C02):
  1. Q0036 sure-correct at -60 h.
  2. Q3163 sure-correct at -47 h.
  3. Q0036 missed at -24 h.
  4. Q0036 sure-correct 11 min later.
- v3 cleared it. `policy_v3` still reproduces the old result.
- `_miss_clearing` is correct for its stated rule. The top-2 latest-per-question shortcut gives the latest
  non-X answer exactly.
- The same item clears only once 7 days or more have passed since the miss. Guesses, unsure answers, another
  dimension and unreviewed items never clear it.
- v4 can clear only a subset of what v3 cleared, so "only more conservative" is true.

### DEFECT FR-01 (medium): two missed items clear each other's at_risk minutes later
The "different question" rule accepts a sure-correct answer on another item even when that item was itself just
missed and revealed. When both items of a dimension are missed, spaced review serves both again after about 10
minutes. Re-answering them clears both misses, which is exactly what AC-01 was meant to stop.

This is the normal case for the 300 concepts that have exactly 2 reviewed application items.

Repro on the real bank (1.1-C02):
1. Q0036 sure-correct at -60 h, Q3163 sure-correct at -47 h.
2. Q0036 missed at -24 h, Q3163 missed at -23.95 h.
3. Both answered sure-correct 11 min after their misses.

Result: application `demonstrated`, foundational `demonstrated` (implied), stage `application`.

The test suite encodes this loophole. In `tests/test_acceptance_review_fixes.py::test_each_miss_needs_its_own_new_evidence`,
the second assertion (M1 and M2 both missed, both re-answered 1-3 h later) expects `demonstrated`.

Fix:
- An answer on question Y counts as new evidence for clearing only if Y has no miss in the
  `at_risk_clear_same_question_after_days` window before that answer. Put differently, re-answering a recently
  missed item never clears anything.
- Change that assertion to expect `at_risk`.
- Add a real-bank regression for the mutual case.

### Reachability: VERIFIED (counts), CONCERN (design)
Recomputed independently: 718 concepts, 41 with no reachable dimension.

| Dimension | Unreachable concepts |
|---|---|
| Foundational | 41 |
| Understanding | 668 |
| Application | 72 |
| Advanced | 678 |

Reviewed items per concept, by dimension:

| Dimension | Reviewed items per concept (number of concepts) |
|---|---|
| Understanding | 0 (356), 1 (312), 2 (49), 3 (1) |
| Application | 1 (72), at least 2 (646) |

Concepts that reach a dimension on their own items: application 646, understanding 50, advanced 40.

**Judgement: the reporting is honest, not a defect, but "understanding" is mostly a phantom dimension.**
- The numbers are true and appear in all of these places:
  - `concept_mastery` output
  - `content-backlog`
  - `acceptance-coverage`
  - `defect-register` G-1
  - the UI
- No gate depends on understanding:
  - The stage is the highest demonstrated dimension.
  - `START_TIER` treats none, foundational and understanding alike.
  - Foundational is implied by application.

So mastery measurement is not wrong. Its presentation is still misleading in one way: for about 93% of concepts,
medium-MCQ and easy-scenario answers feed a dimension that can never be demonstrated. The per-concept table then
shows "Cannot be demonstrated yet" in the understanding column almost everywhere, and a learner may read that as
"this skill is not measured" rather than "the bank is thin".

Recommendation (owner decision, tied to D-1): pick one of these.
- Fold understanding into application for the stage and reporting.
- Show the column as "not separately measured", with a single footnote.
- Fund content (about 2 reviewed easy-scenario or medium-MCQ items per concept).

### AC-03: VERIFIED
- `acronym_coverage` skips retired items. Q2285 and Q2341 are absent from every evidence list.
- The status is still 327/327 meets.
- Unreviewed items are not filtered, but the only unreviewed item (Q0002) is evidence for no acronym. No impact.

### AC-05: VERIFIED
`change_note` and `docs/adaptive-policy.md` now say:
- v1 -> v2 and v3 -> v4 are only more conservative.
- v2 -> v3 relaxes foundational only.

## B. Web UI batch

- **AC-02 UI: VERIFIED.**
  - The Objective Mastery summary column counts the 41 concepts (the coverage set and the reachability set are
    the same 718 concepts).
  - Each per-concept cell reads "Cannot be demonstrated yet: not enough reviewed questions (n of m)". When the
    learner has a level, both the level and the bank reason are shown.
  - Wording: "a gap in the question bank, not a sign that you are weak" and "it describes the bank, not you".
    This is accurate and not shaming.
  - Readiness lists the same concepts.
  - The concern above about the understanding column applies here too.
- **AC-04: VERIFIED.**
  - `web_app.py:661` passes `list(ws.questions_by_id().values())`.
  - `sourcing.choose` filters retired items, so no retired item is served.
  - Mutation check: reverting to `ws.assessment_pool()` in a temp copy makes
    `test_pbq_remediation_receives_the_whole_bank_including_retired_items` fail ("retired-item history must reach
    PBQ remediation").
- **BR-01: VERIFIED.**
  - `mock_exam` percentages are on a 0-100 scale, so `percent_cell` gives text like "72.5%".
  - Points are rounded to at most 2 decimals with `:g`, which is fine for this range.
  - The subheader and the past-results table use the same helpers.
- **BR-02: CONCERN (conclusion plausible, root cause unproven).**
  - The behavioural evidence is adequate:
    - one click opens the list once the box is on screen (3/3);
    - the same happens headed;
    - an off-screen `st.selectbox` behaves the same way;
    - the widget code is unchanged from the original.
  - The cause "react-aria closes a just-opened popover on scroll" is asserted, not shown. In the Streamlit 1.65
    bundle the multiselect uses `useMenuTrigger` and `useFloatingOverlay` (`isNonModal`). The only scroll listener
    found is floating-ui repositioning; no close-on-scroll handler was located.
  - The e2e helper now always scrolls first, so it can no longer detect a real "click on a partly visible box does
    not open" regression.
  - Keep the manual Windows mouse check that is already listed. Optionally add one e2e case that clicks a box which
    is partly in the viewport without scrolling first.
- **Policy version text: VERIFIED.** The versions come from `mastery.load_policy()` and `learning.POLICY_VERSION`;
  the patch test with v77/v5 proves this.
  - CONCERN (low): the Objective Mastery caption still hard-codes "2 distinct spaced sure-correct reviewed
    questions per dimension". It also calls the model "v1" next to "mastery policy v4", which is confusing naming.
    CLI `progress.py` "policy v1 heuristic" is out of scope; it is its own heuristic.
- **BR-05: VERIFIED.**
  - Status markers are `[Correct]`, `[Wrong]` and `[Problem]`, plus "(your answer)" and "Saved: ...". Colour is
    only a second cue, and no glyphs remain in `web_app.py`.
- **BR-03: VERIFIED.**
  - `FOCUS_CSS` adds a 3 px `:focus-visible` outline and is injected with `st.html`.
  - `logs/a11y-focus.json` (15:33, after the fix) shows the SECTION was reached and `no_visible_ring` is empty.
  - `test_19` adds SECTION to the tags that need a ring.

## C. Test integrity

The changed files are untracked, so `git diff` is impossible. They were compared with pre-batch copies left in the
session scratchpad:
- `v2copy` (13:36, policy v3) for `test_mastery`
- `unretired` for `test_retired_and_review_queue`
- `nohold` (13:02) for the two web tests

Findings:
- **test_mastery: VERIFIED, not weakened.**
  - `regained` now re-answers M1 rather than M2. This is the intended v4 change, and a new `at_risk` assertion for
    the same item was added.
  - The version assertions moved 3 -> 4.
  - The v2/v3 comparison now uses an explicit `v3_policy()`, which is the same check.
- **test_retired_and_review_queue: VERIFIED (relaxed but compensated).**
  - The evidence-identity check strips only the reachability keys and the unreachable sentence from the
    explanation.
  - It adds an exact assertion that reachability ignores retired items.
- **test_web_phase1 and test_web_final_fixes: VERIFIED.** They are byte-identical to the pre-batch copy.
- **tests_e2e: NOT VERIFIABLE.** No pre-batch copy exists; the suite was created the same day.
  - `_multiselect` is stronger than "typed selection": it uses mouse clicks and asserts the list opened.
  - Its scroll-first design limits it (see BR-02).
- **The new tests fail on the old behaviour (mutation in a temp copy).**
  - Batch A: forcing v3 clearing in `_miss_clearing` gives 8 failures. These are 7 `AtRiskClearingTests`
    failures (including the Q0036 repro and the 400-history conservativeness check) plus `test_mastery` `regained`.
  - Batch B: the AC-04 revert fails as described above.
