# Final release audit — mastery repair (2026-11-08)

Auditor: a fresh, independent, read-only Claude Code agent that built none of this. This is AI-agent verification,
not SME or human verification. This file is the only file it edited. `tools/run_e2e.sh` wrote its own artifacts
under `docs/completion/browser/`, as it always does.

Every Python run used a fresh `mktemp -d` cwd, a fresh `SPE_DATA_DIR` and
`PYTHONPATH=/home/kassemi/projects/security-plus-engine/src`. `data/user/` was only hashed with sha256sum.
Nothing was committed or installed. The auditor wrote its own scripts in the session scratchpad
(`reach.py`, `prov.py`, `cx.py`, `cx1b.py`, `fa02.py`, `reveal.py`, `ready.py`, `ready2.py`, `kc.py`). It did not
reuse the repository's tests.

## Verdict by area

| # | Area | Verdict |
|---|---|---|
| 1 | Engine reachability / attainability / `_rescue_guard` | **FAIL (minor)**. 718/718 concepts are complete, and the attainability re-run matches the report exactly. But **4 installed items are on the label fallback** (FA-01). |
| 2 | Codex CX-1..CX-7 | CX-2, CX-3, CX-4, CX-6 and CX-7 PASS. **CX-1 is only partly fixed** (FA-02). CX-5 PASS apart from FA-01. |
| 3 | Readiness inflation | **PASS**. It never says exam-ready. It has one low-severity weakness (FA-04). |
| 4 | Content provenance | **FAIL (minor)**. All 1,231 mastery-repair items have an approving review. 4 have no installed evidence level (FA-01). The 20-item sample was correct. |
| 5 | Test integrity | **PASS**. All three suites are green. One residual coverage gap is noted. |
| 6 | Learner data / git | **PASS** |

**Release blockers:** "Every concept progresses with legitimate, distinct, reviewed evidence" is **not met as
stated**. Two things break it:
- FA-02: a PBQ subtask scored 0 can still give sure-correct concept evidence.
- FA-03: an item answered seconds after its own key was revealed counts as one of the two distinct items.

## 1. Reachability and attainability
- I ran `mastery.reachability(main.QUESTIONS)` with `intended_summary`.
  - Result: 718 concepts, 718 complete, 0 incomplete. advanced_applicable is true for 160, false for 558, and
    unreviewed for 0.
  - Every intended dimension is reachable: foundational 718/718, understanding 718/718, application 718/718 and
    advanced 160/160.
  - **`fallback_items` = 4 (application), not 0.** See FA-01. All four concepts stay complete without these items.
  - Thresholds are unchanged: 2 distinct items for every dimension, 12 h spacing and a 7 d retention gap.
  - 1,589 intended dimensions rest on exactly 2 items. I checked the same concept and dimension for near-duplicate
    items (Jaccard >= 0.6). Only one pair qualified: Q1733/Q1734, 5.4-C16 foundational, 0.62. That dimension has 3
    items, so the pair is never the only support.
  - I also compared knowledge checks with assessments of the same concept. The highest Jaccard was 0.58, and no copied
    keys were found.
- **Attainability re-run.** Command:
  `tools/attainability_sim.py --objectives 2.4,3.2,1.2,5.1 --jobs 8 --out <scratch>`.
  2.4 has the most advanced-applicable concepts (26).
  - Strong learner: 2.4 146/146 by day 11, 3.2 110/110 by day 10, 1.2 117/117 by day 9, 5.1 99/99 by day 9.
  - Improving learner: 2.4 by day 23, 3.2 by day 13, 1.2 by day 15, 5.1 by day 25.
  - Total 944/944, 0 no-item steps. Every row matches `attainability.md`.
- **`_rescue_guard` (code read).** It applies only in `start()`'s second pass, so due reviews and `after_answer`
  remediation are untouched.
  - Side effect: when sourcing returns a guarded item, the whole concept is skipped for that pass (`tiers=[tier]`),
    even if other seen items in the concept are not guarded.
  - So an objective-scoped session can return `Step("none")`. The report records 4 such steps in 1.1 and 3 in 4.2 out
    of about 940.
  - The CLI (`exam_cli.py:412`) and web (`web_app.py:475`) handle that step without error. The message ("no suitable
    question for any concept in scope") does not say the reason is spacing. This is a low-severity UX issue, not
    starvation of the whole engine.

## 2. Codex findings (my own scenarios, real installed data)
- **CX-1, partial.** The task-score path is gone, and only mapped subitems give credit. But a new hole exists, FA-02:
  - Scenario: PBQ-0007, task T2 (correct answer: rescan + retest). The learner selects only the wrong choice
    "ticket", leaves T1 blank and marks the attempt "sure".
  - T2 scores 0.0 ("incorrect"), but `item_results` T2 marks `cvss: True` and `waf: True`.
  - As a result, 4.3-C17 gets a **sure-correct application item**.
  - Add one MCQ (Q of 4.3-C17, sure-correct 3 days earlier) and 4.3-C17 application becomes **demonstrated**. The MCQ
    alone gives emerging.
- **CX-2, PASS.** Pair Q2593/Q3140 (5.3-C01 application), answered 40 minutes apart:
  - The pair alone, a 6 h repeat, a 5 d repeat, and a repeat 5 d after a mock showing all give emerging.
  - B answered sure-correct 10 d later gives demonstrated.
  - An unsure answer, or a provisional showing on day 6, gives emerging.
  - Hold: after X is answered, its siblings are held. `start()` served Q1647, which is not held. The holds lift after
    12 h 05 min.
  - Every web display caller now passes exposures (`web_app.py:928,954,977` go through `ws.concept_mastery` /
    `exposure_map`).
- **CX-3, PASS.** The ledger has 29 rows, 18 of them invalidating. The verifier's judgements are applied:
  - Q2073, Q2081, Q1324 and Q1726 invalidate. Q1831, Q2551 and Q4853 do not.
  - Every `fingerprint_after` equals the live fingerprint. No current version is invalidated.
  - Q2073: a legacy pre-revision attempt and an attempt carrying the old fingerprint both get `superseded_version`.
    The current version gets None. The legacy attempt gives no mastery evidence.
  - Retired Q2285 and Q2341 get `retired`, and readiness counts 0 unseen from them.
- **CX-4, PASS.** A provisional attempt followed by a validated attempt gives readiness unseen 0, repeated 1.
  `assemble_form` puts exposed items last in its freshness order and flags them `unseen` false (code read).
- **CX-6, PASS.** `dimension_for`, `readiness._level` and `coverage_matrix.item_level` give 0 disagreements. The level
  basis is 4,226 `evidence_level` and 4 `label_fallback` (FA-01).
- **CX-7, PASS.** I saved progress through `web_service.save_mock_progress` at positions 0, 4 and 7, with one answer,
  and saved twice.
  - The ledger holds exactly 3 rows, with no credit fields.
  - A later form avoids those items.
  - A later study attempt counts as unseen 0, repeated 1.
  - The CLI keep-aside path writes the ledger too (`exam_cli.py:202`).

## 3. Readiness inflation (`ready.py`, `ready2.py`; real bank, PBQs and mock assembly/scoring)
The verdicts observed were only `insufficient_evidence`, `not_yet` and `bank_targets_met_external_criteria_not_verified`.
- That last verdict appeared only for a perfect, fresh, 3-mock learner, and for a mock record whose summary was forged
  to equal its real items.
- No UI string says exam-ready (grep of `src/`).

| Attack | Verdict |
|---|---|
| 20 items memorised (3,000 repeats) | insufficient_evidence |
| retired/unreviewed items + 2,500 provisional attempts | insufficient_evidence (unseen 0) |
| same mock form 3x | not_yet (1 qualifying) |
| mocks reusing abandoned-mock items (ledger) | not_yet (2 qualifying) |
| stale (100+ days) | insufficient_evidence |
| easy-only | not_yet (difficulty_mix) |
| one strong domain | insufficient_evidence |
| study all "guess" | not_yet |
| failed mocks with forged 100% summaries | insufficient_evidence (0 qualifying) |
| one mock duplicated 3x, or 3 mocks on one day | not_yet |
| mocks all "guess" / all "unsure" | not_yet (only the PBQ gate failed; **all 3 mocks still qualified**, FA-04) |

## 4. Content provenance
- `prov.py` checked all 60 `domain_*_mastery_*.json` files (1,231 items) against `installed-batches.json` and the
  review files.
  - Every item has verdict approve or approve_with_minor_edits and status `independent_agent_reviewed`.
  - 1,227 items have a live level equal to the reviewer's `evidence_level`.
  - **Q6700, Q6701, Q6710 and Q6712** (batches mr-acr3 and mr-acr4, the DoS/ECDSA/OVAL/TOU fixes) are in
    `evidence_levels.staged.json` but **not** in `data/evidence_levels.json`. That file is 4,226 items vs 4,230 staged,
    with 0 level differences.
- Bank-wide: every reviewed, non-retired assessment item except these 4 has a level, and no level belongs to an
  ineligible item.
- Q0002 is still unreviewed. It is known (O-4) and is excluded from evidence.
- **Sample of 20 new items (seed 20261108):** Q5537, Q4550, Q5424, Q5428, Q6335, Q4802, Q5038, Q4750, Q4455, Q4117,
  Q4454, Q5221, Q5001, Q6240, Q4414, Q5927, Q4623, Q5122, Q4258, Q6300. All 20 keys are correct and unambiguous, and
  I found no technical errors.

## 5. Tests
- Core: `python3 -m unittest discover -s <repo>/tests -t <repo>` gave **`Ran 1025 tests in 838.704s` / `OK (skipped=46)`**.
- Web: `.venv-web/bin/python -m unittest discover -s <repo>/tests -t <repo> -p 'test_web*.py'` gave
  **`Ran 61 tests in 107.915s` / `OK (skipped=1)`**.
- Browser: `bash tools/run_e2e.sh` gave **`Ran 19 tests in 131.118s` / `OK`** and
  "data/user unchanged: 2 file(s), sha256 identical before and after".
- No test caught FA-01. For example, no test asserts `fallback_items == 0` on the installed bank.
- I skimmed the §9/§10 assertion changes: `test_acceptance_review_fixes` AtRisk real-bank, the ImprovingLearner and
  Underconfident changes, and `review-test-changes-s10.md`.
  - The changes re-point fixtures by reviewed level and keep v3/v5 controls. I found no hidden weakening.
  - The residual gap from review-s10 still stands: no test asserts that at_risk dimensions recover.
  - Many test files are untracked, so no git diff of the earlier assertions exists.

## 6. Learner data and git
- `data/user/progress.json` 5bc5c31d… and `study_history.json` aa06d385… are unchanged, both before and after.
- HEAD is e2a0ca0, with no new commit.

## New defects
| ID | Sev | Defect | Repro |
|---|---|---|---|
| FA-01 | medium | 4 installed, reviewed items (Q6700, Q6701, Q6710, Q6712) have no entry in `data/evidence_levels.json`. The reviewer levels are only in the staged file. They count via the label fallback, which breaks the "0 fallback items" and "every reviewed item levelled" claims. The acronym fixes they were meant for may still read as gaps, because the fallback is capped by the heuristic. | `intended_summary(reachability(QUESTIONS))["fallback_items"] == 4`; diff the staged and live files |
| FA-02 | high | Multi-select subitem crediting rewards omission. A distractor choice the learner did not select counts as a correct subitem, even when the task scores 0, was under-selected, or other tasks were left blank. Only an empty or over-selected answer voids it. 224 mapped distractor subitems across 163 concepts are exposed. A 0-score PBQ plus one MCQ can make a dimension "demonstrated". This is aggregate-like credit that is not legitimate evidence. | PBQ-0007 `{"T2": ["ticket"]}` "sure", then 4.3-C17 application sure-correct (`fa02.py`) |
| FA-03 | medium | An item's FIRST sure-correct answer counts as one of the 2 distinct items even when it came minutes after that same item's key was revealed: by the learner's own miss and feedback, by a provisional reveal, or by a mock showing. One fresh sibling 13 h later then gives "demonstrated", so the demonstration rests on one genuinely unseen item. Readiness correctly calls such an answer a repeat; mastery does not. The attainability result partly depends on this path (A's 10-minute review answer). | 5.3-C01: Q2593 wrong, then Q2593 sure-correct 1 minute later, then Q3140 sure-correct 13 h later gives demonstrated (`reveal.py`) |
| FA-04 | low | Mocks answered entirely "guess" or "unsure" still qualify for the mock gate. RM-09 only flags them. | `ready.py` case J and `ready2.py` case M |
| FA-05 | low | When `_rescue_guard` skips a concept, its other unguarded seen items are skipped as well. The resulting "none" step does not say that spacing is the cause. | code read, `adaptive_session.py:256-267` |

The ledger also still shows CX-2, CX-3 and CX-6 as "IN PROGRESS". I verified the code fixes, but the ledger was not
updated.

## Not verifiable here
- Semantic accuracy against the official SY0-701 objectives PDF (absent from the repository; CX-8).
- Any human or SME judgement: every review, level and advanced_applicable flag is an AI-agent judgement.
- Real learner outcomes: the simulations measure engine behaviour only, and I did not read `data/user/`.
- Item originality bank-wide (CX-9).
