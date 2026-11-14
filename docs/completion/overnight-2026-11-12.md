# Overnight development report: 2026-11-11 20:49 ET to 2026-11-12

This report was written by the coordinator, working directly, under the owner's overnight directive. No other agents
were spawned.

- No Codex cycle or formal mastery audit was used: 14 of 18 cycles are used, unchanged.
- Nothing was committed or pushed, and no worktree was touched besides this one.
- `data/user` was never read or modified. It was checked with `sha256sum` only.
- The evidence-subsystem refactor is still unapproved, so it was not started. Only small fixes for demonstrated bugs
  were made, each with a test written to fail first.

## 1. Starting state (verified 20:49 ET)

| Item | Value |
|---|---|
| Branch / HEAD | `automation/github-agent-setup` / `e2a0ca0`. The branch name changed on the owner's side; HEAD is the same commit as before. |
| Uncommitted paths | 469 (`git status --porcelain`); 0 stashes |
| Worktrees | this one, plus `~/projects/security-plus-actions` (466575d; not touched) |
| `data/user` sha256 | progress.json `5bc5c31d…57ec`, study_history.json `aa06d385…750a` |
| Question bank (loaded) | 5,224 items: 4,502 assessment and 722 knowledge checks; 2 retired; 5,223 reviewed by an independent AI agent; 1 (Q0002) has no review record and is served only as provisional practice |
| PBQs | 77 (207 tasks: 111 match, 63 multi-select, 17 order, 10 numeric, 6 rule-table) |
| Objective coverage (`--coverage`, temp data dir) | 797/797 official items mapped, 797/797 taught, 797/797 assessed, 796/797 reviewed L3+. The one gap is objective 1.2, because of Q0002. |
| Explanations | All 5,224 items have an overall explanation and one non-empty reason per option. Every PBQ task item, choice and numeric field has an explanation, and every PBQ has a debrief. |

## 2. Work done (increment 1: bounded fixes; each test was written to fail first)

| Item | Reachability | Change | Test, and its result on the old tree |
|---|---|---|---|
| **CYC14-01**: an honest mock with an unanswered MCQ was rejected for readiness. Auto-submit when the timer ends makes this common. | production | `readiness.py` `mock_evidence.item_blockers`: an item the writer records as unanswered (answered False, chosen None, correct False/None, 0 points) is judged for status only. Any other shape keeps the answer checks, and an "unanswered" item that claims points, a choice or correctness is still rejected (`contradictory_answered`). | `tests/test_overnight_fixes.py` `UnansweredMcqMockTests`. Old tree: `'item_inconsistent_record' unexpectedly found ... {'inconsistent_record': 1}` (skip=1) and `{'inconsistent_record': 3}` (skip=3); monotonicity `{0: True, 1: False} != {0: True, 1: True}`. |
| **CYC14-05**: an answered mock PBQ that scored 0 bypassed the requirement for its native PBQ response record | imported | `evidence.py` `mock_pbq_problems`: an item marked answered needs its native row whatever it scored | `AnsweredZeroScorePbqTests`. Old tree: `'item_pbq_unverifiable' not found in []`. Honest zero-score and blank-PBQ mocks still qualify (guard tests). |
| **CYC14-03**: a non-string mock item id crashed readiness and the tracker (`TypeError: unhashable type: 'list'`) | imported, crash | `readiness.py`: the mock is rejected with the new reason `malformed_item_id`, and its unjudgeable items are filtered before any membership test. The reason is registered in `MOCK_REJECTION_REASONS` and the tracker's `REASON_TEXT`. | `NonStringMockItemIdTests` covers list, dict, int and None ids, plus the tracker. Old tree: `TypeError("unhashable type: 'list'")`, and the tracker crashed. |
| Registry | - | `tests/test_round14.py` `REJECTION_RULES`: rule-specific pairs (one test showing the rule rejects, one showing an honest record passes) for `mock.item_inconsistent_record`, `mock.item_pbq_unverifiable` and `mock.malformed_item_id`. These replace the generic pair, which missed honest shapes. | The existing registry guards caught the new reason until it was registered |
| **MODES13-02** (owner OQ-2): Progress Analytics and the Dashboard did not show the rejected-record count | display | `web_app.py` `rejected_note()`: one caption on both pages, shown only when records were rejected | `tests/test_web_overnight.py`. Old tree: 2 failures (`'Rejected records' not found`). A clean history shows no caption. |
| **CYC14-06**: the round-14 report's prose rejection totals disagreed with its JSON | doc | `round14-verdict-diff.md` corrected from the JSON (new tree: 2,038 `inconsistent_record`, 379 `malformed_field`) | recount script output in the checkpoint |
| Explanation completeness (owner priority 2) | content guard | New bank-wide test that every MCQ has an overall explanation, one non-empty reason per option, and labels that never contradict the key, and that every PBQ task item, choice, numeric field and debrief is explained. The loader requires option reasons only when they are present (`question_bank.py:200`). | `tests/test_explanation_completeness.py` passes on the current bank, as it should, because nothing is missing. A mutation check (blanking one option reason) makes it fail. |
| CX-8: the 65 CompTIA-only lessons | doc correction | `limitations.md` said these lessons tell the learner nothing. In fact all 65 (and all 427 `official_term_only` definitions) show OFFICIAL_TERM_NOTE on the Study page (`web_app.py:321-323`) and in the CLI. Only the wording "no primary source" is missing. | code trace |
| Flaky web test | test precision | `test_web_modes` `test_repair3_...item_is_removed` matched a 40-character explanation prefix. That gave a false failure when Q0042's option reason began with the same sentence as the removed Q5005's explanation (the engine had correctly withheld Q5005). It now checks the removed item's full explanation and its prompt, which is stricter. | 3 of 3 passes after the change |

Not changed (left for the unapproved evidence refactor; Study Release pages are not affected): CYC14-02 (ownership in
same-item exposure), CYC14-04 (identity closure for a missing item id), MODES13-01 (content tools write no version
rows). Each needs the typed-event and version design in `docs/completion/evidence-refactor/design.md`.

## 3. Test results (coordinator, temp cwd, PYTHONPATH=src:repo)

| Suite | Result |
|---|---|
| Core (`python3 -m unittest discover -s tests -t .`) | `Ran 1593 tests in 4137.292s`, `FAILED (failures=1, skipped=90, expected failures=2)`. The one failure is `test_generation.test_timeout_errors_and_retries_never_raise`, a wall-clock check (2.19 s against a 1.8 s limit under full-suite load). It passes 3 of 3 runs in isolation and `generation.py` was not touched. Recorded as a load-sensitive flaky test; its limit was not relaxed. The 2 expected failures are the owner-pending B-27/B-28 timelines. |
| Web (`.venv-web`, `test_web*.py`) | first run `FAILED (failures=1)`: the prefix false positive above. After the precision fix: `Ran 107 tests in 288.030s`, `OK (skipped=1)` |
| Browser (`tools/run_e2e.sh`) | `Ran 34 tests in 234.781s`, `OK`, "data/user unchanged: 2 file(s), sha256 identical before and after" |
| Targeted (14 mock and readiness modules, before the registry fix) | `Ran 285 tests in 1048.535s`. The 2 failures were the registry guards, fixed, and then rerun OK |
| `data/user` sha256 | identical before and after every run |

## 4. Independent advisory review (Codex, NOT a formal audit cycle; budget still 14/18)

Snapshot `snap-adv-20261112` (1,665 manifest entries matched). Result: `docs/completion/codex/advisory-overnight-20261112-result.md`.
- **Source changes:** the reviewer found nothing wrong.
  - Unanswered MCQs get zero credit. Contradictory claims, forged summaries, provisional flags and invalid fingerprints
    are still rejected.
  - Full, partial, blank and zero-score PBQ sittings are accepted. Answered zero-score PBQs without their native
    response record are rejected. Changed PBQs are still rejected.
  - Non-string item ids are rejected, or raise the controlled MalformedExposure, which the Readiness page shows as an
    error.
  - The rejected-record caption appears exactly when there are rejected records, with the right count.
  - The documentation corrections were confirmed.
- **Findings, both low and both about the new tests (fixed):**
  - **ADV-01:** the no-crash tests accepted any exception other than three named ones. They now accept only
    `history.HistoryFormatError` and its subclasses. The reviewer's RuntimeError mutant is now detected.
  - **ADV-02:** the PBQ completeness test skipped the explanations on rule-table test flows (472 flows). It now
    checks them. The whitespace mutant now fails.
- Rerun: `tests.test_overnight_fixes` + `tests.test_explanation_completeness` OK.

## 5. Advisory content spot-check (Codex; AI review, NOT SME verification; not a formal cycle)

- **Sample.** 60 assessment items, seed 20261112, stratified by domain × difficulty. Exported to
  `docs/completion/codex/advisory-content-sample-20261112.json`, run on snapshot `snap-advc-20261112`. Result:
  `docs/completion/codex/advisory-content-20261112-result.md`.
- **Keys.** 59 CORRECT, 1 DEBATABLE (Q3780), 0 WRONG.
- **Findings.**
  - 1 high: Q6822, a factually overstated explanation about tokenization.
  - 2 medium: Q1388, a distractor reason; Q3780, an ambiguous distractor.
  - 2 low: Q5124 and Q5233 arguably fit objective 4.8 better.
  - No give-away cues were found.
- **Corrections.** They are STAGED but NOT applied (`docs/completion/content-fixes/`). Applying them needs
  revision-ledger rows, and no tool writes those yet (MODES13-01). Writing them by hand was judged unsafe without owner
  approval.

**Second pass (100 hard items).** 99 CORRECT, 1 DEBATABLE (Q3352), 0 WRONG. Findings: Q2425 high (an absolute claim
about segmentation), Q3110 medium (a port-636 distractor reason ignores StartTLS) and Q3352 medium (the key relies on an
unstated policy exception). They are listed in `docs/completion/content-fixes/README.md` and not applied.

Across both passes, 160 items: 0 wrong keys, 2 overstated explanations, 3 wording issues, 2 objective-fit notes.

## 6. Files changed overnight

- **Source (src/security_plus_engine/):**
  - `readiness.py`: CYC14-01 unanswered branch; CYC14-03 `malformed_item_id`; reason registered.
  - `evidence.py`: CYC14-05.
  - `readiness_tracker.py`: REASON_TEXT entry.
  - `web_app.py`: `rejected_note`, used on Progress Analytics and the Dashboard.
- **Tests:**
  - new: `tests/test_overnight_fixes.py`, `tests/test_web_overnight.py`, `tests/test_explanation_completeness.py`;
  - edited: `tests/test_round14.py` (REJECTION_RULES rule-specific entries, added), `tests/test_web_modes.py` (one
    assertion made exact and stricter).
- **Docs:**
  - new: `docs/completion/overnight-2026-11-12.md`, `docs/completion/content-fixes/{README.md, staged-2026-11-12.json}`;
  - edited: `docs/completion/limitations.md` (CX-8 correction), `docs/completion/mastery-repair/round14-verdict-diff.md`
    (CYC14-06), `docs/completion/release-assessment.md` §8, `docs/completion/blocking-defects.md` (B-35 status row),
    `docs/completion/resume-checkpoint.md`.
- **Codex:** prompts `prompt-advisory-overnight-20261112.md`, `prompt-advisory-content-20261112.md` and
  `prompt-advisory-content-hard-20261112.md`, the two sample JSONs,
  and the result, log and classified files for all three advisory runs. Snapshot manifests are `snap-adv-*`, `snap-advc-*` and
  `snap-advh-*`.
- **Regenerated by the browser run:** screenshots under `docs/completion/browser/`.

## 7. Ending state

- Branch `automation/github-agent-setup`, HEAD `e2a0ca0`.
- Nothing committed or pushed, no stash, no reset.
- `data/user` sha256 is unchanged.
- The `security-plus-actions` worktree was not touched.
- No background processes are left running.

## 8. Remaining defects and gaps

- **Mastery, evidence (refactor scope; needs owner approval of the design and policies):**
  - CYC14-02, CYC14-04, MODES13-01;
  - owner-pending B-27/B-28, C2, C9 and Option B.

  Full adaptive mastery stays **NO-GO**.
- **Content:**
  - the staged Q6822, Q1388 and Q3780 fixes;
  - the remapping question for Q5124 and Q5233;
  - Q0002, unreviewed and provisional, which keeps objective 1.2 at 35/36 L3;
  - 95 UNVERIFIED and 268 PARTIAL lesson definitions (CX-8);
  - 4 uninstalled gap items;
  - all review is AI-only (the C3 human gate is pending).
- **Tests:** `test_generation` wall-clock assertion is sensitive to load (a candidate for a deterministic clock; its
  limit was not relaxed).
- **Study Release:**
  - Dashboard, labelled experimental, is still the landing page (owner decision);
  - the CLI is not labelled (an existing isolation test limits the setting to the web layer).
- **Owner actions still needed:**
  - the first launch on real data (release-assessment §3, step 1);
  - the manual UAT checklist;
  - decisions on the refactor design and policy brief;
  - approval of the staged content fixes.

## 9. Recommended next milestone

1. **Owner:** open the Study Release on your real data, then approve or amend the evidence-refactor design and the
   policy recommendations.
2. **Content-maintenance tool (refactor stage):** every content tool writes its revision row. This unblocks the
   staged content fixes safely and closes MODES13-01.
3. **A larger advisory content-accuracy pass:** for example, every hard item plus a 10% stratified sample. Then human
   or SME review of anything flagged.
