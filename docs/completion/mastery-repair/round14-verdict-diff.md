# Round 14 old-vs-new comparison of CONSUMER OUTPUTS (2026-11-11)

Measured by Claude Code (AI agent; not SME or human verification; FIXED-LOCALLY, pending independent verification).
Synthetic histories only; data/user was never read. Investigation #3 §9.3 asked that the diff compare consumer OUTPUTS (not
only row verdicts), hook BOTH context constructors and include mocks, Spaced Review, pre-revision records, stripped
provenance and imported mutants; round 13's diff had none of these.

## Reproduce

- Tool: `tools/round14_consumer_diff.py` (`corpus` / `dump` / `compare`); the corpus used here:
  `tools/round14_corpus.tar.gz` (175 data dirs); the full machine-readable result: `round14-verdict-diff.json`.
- Old tree = the pre-round-14 `src/` (copied before the first source change); new tree = the final round-14 tree.
  `PYTHONPATH=<old>/src:. python3 tools/round14_consumer_diff.py dump corpus/* --out old.json`, the same with `src`, then
  `compare old.json new.json`.
- Consumers compared per history: mastery levels (`concept_mastery`), `learning_state` (support, distinct units, due
  times), the review schedule, the due queue now and at +3 d, `readiness` (verdict, gates, first attempts, PBQ first attempts,
  `mock_exams.results[*].qualifying / rejected / ineligible_items`), the full tracker, the study plan and progress. Both
  `evidence.build_context` and `evidence.consumer_context` are wrapped: every context any consumer builds is recorded with its
  rejected reasons (`contexts` in the JSON).

## Corpus (175 histories)

| Group | Histories | Writers |
|---|---|---|
| web modes | Adaptive Session; Adaptive Quiz; Spaced Review then a sibling; PBQ Practice with "Try again"; Objective Test, Domain Test, Mixed Practice, Custom Quiz (with PBQs) x immediate / end-of-session feedback, results page reopened 9 days later; Sequential | production writers under the round-11 controlled clock (`tests/round11_harness.Workflow`, `test_sessions`, `reveal_gate`) |
| CLI modes | CLI quiz, CLI PBQ practice, CLI Adaptive | `web_service` writers with `interface="cli"`, `main._record_cli_reveal`, `test_sessions.reveal_exposure` (the CLI call sites) |
| mocks | web and CLI x full / partial / blank PBQs (6) | `mock_exam.assemble_form` / `MockExamSession` / `score_session` / `mock_record`, `web_service.record_pbq_attempt` / `finish_mock` / `append_mock_record` |
| revisions | one per revision row (30): four records on the row's previous version (answer = key / not key x stored correct / incorrect) plus a current answer; one synthetic UNRECORDED edit of Q3283 after its revision row | `history.create_attempt_record` |
| stripped provenance | every web / CLI history above with `reveal_kind`, `attempt_id`, `content_fingerprint`, `session_id` removed from ledger rows (legacy shape, owner Q6) | - |
| imported mutants | 100 single-field mutations (`tests/test_round14.fuzz_cases`, seed 14) | IMPORTED |

The 48 page-written Adaptive histories of the final validity run are compared separately below.

## Result

172 of 175 histories show SOME output difference; 95 of them only in the two new diagnostic fields (progress
`rejected_rows`, tracker `evidence_accounting.rejected`, owner OQ-2). The remaining 77 histories, every change explained:

| Change | Histories | Consumers | Why (finding / decision) |
|---|---|---|---|
| honest mocks with answered PBQs now QUALIFY (`qualifying` False -> True; `rejected ['item_inconsistent_record']` -> `[]`) | web/CLI full and partial, and their stripped copies (8) | readiness `mock_exams`, tracker mock sections, freshness, gates detail, blockers, reassessment dates | MODES12-01 (A1): the stored points equal `mock_exam.pbq_points(weight, native fraction)`; blank mocks were already qualifying (unchanged) |
| the sibling answered 10 min after a Spaced Review answer is evidence again (`mcq_unseen` +1, understanding / calibration levels) | Spaced Review then sibling, and its stripped copy (legacy rows through the closed table) (2) | readiness, mastery, tracker | MODES12-02 (A3): Spaced Review feedback is the answer's own immediate feedback |
| pre-revision records whose stored outcome contradicts their OWN version's key are no longer counted as practice | 28 revision histories (the two knowledge-check items Q2117, Q0916 have no quiz practice) | progress attempts / accuracy / calibration / sure_wrong, tracker practice fields | OQ-2 (practice figures exclude rejected rows) with OQ-1 (owner): the honest pre-revision records stay `superseded_version` and keep their schedule; the review schedule and mastery of these 30 histories are UNCHANGED (every recorded revision kept its key index, so the old tree's current-key check and the new own-key check agree on them) |
| the record on Q3283's previous version after an UNRECORDED edit is rejected (`unverified_version`): no schedule, no support, no practice, no first attempt | 1 (`revision_unrecorded_edit_Q3283`) | schedule, due +3 d, learning_state, mastery, readiness, progress, tracker | CYC13-05 (A2): no documented transition B -> C; the old tree graded it with the new key |
| imported mutants: rejected records no longer schedule, count as practice, take PBQ first-attempt slots or reach mastery | 38 fuzz histories | schedule / due (10-15), study plan (10), progress (15), mastery (19), readiness first attempts (4) and PBQ `not_first_attempts` (18) | CYC13-02, N1, N3, B1 (the type layer `field_types` and item-free rows also reject mutants the old schema let through, e.g. non-string `shown_at`, list `mode`) |
| no change | every other honest web / CLI history (adaptive, quiz, PBQ, the 8 fixed-form histories, Sequential, CLI) and its stripped copy | - | honest production records are accepted exactly as before |

Constructor hook: across the corpus the old tree's contexts reported 1,159 `inconsistent_record`, 51 `malformed_field` and 12
`invalid_shown_time` rejections (counted per context built); the new tree 2,038 `inconsistent_record`, 379 `malformed_field`,
21 `unverified_version` and 13 `no_timestamp` (corrected 2026-11-12 per CYC14-06: the earlier prose said 1,218 and 373,
which disagreed with `round14-verdict-diff.json`; the figures here are recounted from that JSON) (non-string `shown_at` is now caught by the type layer, so its reason reads
`malformed_field`). No honest web / CLI history has a rejected record in either tree.

## 48 page-written Adaptive runs (final validity run, `--keep-histories`)

48 histories (8 learners x objectives 1.1, 2.1, 3.3, 4.2, 4.9, 5.5), generated by the final round-14
`tools/mastery_validity_sim.py --keep-histories` run (production page writers under the controlled clock), dumped under the
old and the new tree (`round14-verdict-diff-48runs.json`):
- every consumer output is IDENTICAL apart from the two new diagnostic fields (progress `rejected_rows` = 0, tracker
  `evidence_accounting.rejected` = 0 rows);
- no context built by either constructor rejects a single record in any of the 48 histories, in either tree.

Neutrality and order oracles at scale (`tools/round14_oracles.py neutral`, seeds 101 and 102, 500 fuzz cases each, 486
buildable each x 15 consumers, outputs compared against accepted(H) + bare showings of rejected(H) and against every input
list reversed): `neutrality/order violations 0` on both seeds after the fix described in engine-notes §26 (the first run
found 16 + 8 violations, all from callers that pre-filtered rows before the ingest step). Type-space fuzz on a fresh seed:
`seed 777: calls 2100 unhandled 0`.
