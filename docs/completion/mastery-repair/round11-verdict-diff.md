# Repair round 11: old-vs-new verdict diff (2026-11-10)

Implementer: Claude Code (AI agent; not SME or human verification; not independently verified). "Old" = the
pre-round-11 tree (a copy of `src/` taken before any round-11 edit, kept in the session scratchpad); "new" = the
round-11 tree with the installed exemption rule A (`evidence.EXEMPTION_RULE = "status_valid"`, B-27 pending). Tool:
`tools/round11_verdict_diff.py`. Synthetic data and test fixtures only; data/user was never read.

## 1. Every existing test fixture history

Method (`round11_verdict_diff.py suite`): each of the 100 core test modules was run in-process with
`evidence.build_context` hooked. Every evidence context a test builds was rebuilt by the OLD evidence module from the same
arguments, and every study / PBQ row of that history was judged by both (MCQ: `use="evidence"` and `"first_attempt"`;
PBQ: `"evidence"` and `"status"`). Fresh temp cwd per module, 6 in parallel.

Result: **19,972 row verdicts compared** (each row once per context it appears in); **18 differ, in 7 tests**. Every
difference belongs to a registered finding or is a measurement artefact:

| Test | Rows | Old -> new (evidence / first_attempt) | Reason |
|---|---|---|---|
| test_round11_workflows Cyc1102 forged owner (IMPORTED rows) | 4 | None/None -> inconsistent_record/inconsistent_record | CYC11-02: an owner id linked from another item is contradictory: the id's links are void and its record is exposure only |
| test_round11_workflows Cyc1102 reused attempt id (IMPORTED) | 1 | None/None -> inconsistent_record | CYC11-02: one attempt_id on two answers |
| test_round11_workflows Cyc1103 unrelated reveal (IMPORTED) | 4 | None/None -> revealed_repeat/prior_exposure | CYC11-03: a reveal row that names another ref is not the old answer's own reveal |
| test_round11_workflows Cyc1105 unknown-version miss (IMPORTED) | 4 | None/prior_exposure -> unverified_version | CYC11-05: an unidentified version is exposure only whatever the outcome claimed |
| test_round11_workflows S5 contradictory records (IMPORTED) | 4 | None/prior_exposure -> unverified_version | CYC11-05 (same rule, page-written base history) |
| test_round11_workflows S8 grading-rule revision | 1 | PBQ None/None -> superseded_version | hook artefact, not a change: the test patches the NEW module's `load_content_revisions`; the old module loaded in the hook still read the bundled ledger. Both trees give superseded_version when given the revision |
| test_modes_repair5 exhaustive invalid-shape property test | 4 | None/None -> inconsistent_record | CYC11-02 class: the property test mutates saved open-session documents into every invalid shape; mutations that make an open showing's owner_attempt_id name an answer on another item now void that id (fail closed). The test asserts refusals and byte-identical files, and passes |

No other verdict changed: no honest fixture history lost an accepted answer, and no test changed behaviour apart from
the rows above. (CYC11-01, -04 and -06 change mastery spacing marks, PBQ record validation and learning_state, not
`build_context` verdicts; their effect on fixtures is covered by the full suite passing, section 3.)

## 2. Page-written synthetic histories

Method: the 48 adaptive runs of `tools/mastery_validity_sim.py --keep-histories` (8 learners x objectives 1.1, 2.1,
3.3, 4.2, 4.9, 5.5; every answer written by the production writers under a controlled clock, round 11 C5) were judged
by the old and the new tree (`round11_verdict_diff.py dump` under each `PYTHONPATH`, then `compare`), and the
consumers were compared on the same files (mastery level of every concept and dimension, learning_state support,
readiness sure first attempts and supported concepts).

Result (run `sim1`; repeated on the final run, see section 4): **26,887 rows compared, 0 verdicts differ**;
**0 mastery levels, 0 support statuses and 0 readiness figures differ**. On page-written histories the round-11
ownership model (validated owner links, reveal rows named by their attempt) reproduces the old timestamp-adjacency
exemption exactly for every honest and dishonest learner, and none of the defect patterns (forged / reused ids,
unrelated reveals, unknown-version records, close pairs repaired by a delayed Adaptive re-answer) is produced by the
pages themselves. That is consistent with Codex cycle 11 calling CYC11-02/-03/-04 imported-record mutations, and with
CYC11-01 needing two first answers < 12 h apart, which the Adaptive page's spacing hold prevents.

## 3. Intended changes that do not show up as build_context verdicts

- CYC11-01: mastery's delayed-retrieval mark now excludes the answer's own showings (`evidence.unit_previous_exposure`).
  Visible only on histories with a too-close pair repaired >= 7 d later on the Adaptive page
  (`Cyc1101...` test: `emerging` -> `demonstrated`). 0 changes on the 48 page-written runs.
- CYC11-04: PBQ records are regraded when they store responses; legacy records get the item_results-determined task
  score checks. No fixture or page-written PBQ record changed verdict (every grader output passes; the suite's PBQ
  integrity tests pass).
- CYC11-06 / C4: `learning_state` ignores status-blocked rows for evidence. 0 support changes on page-written runs.
- `readiness.validated_attempts` no longer accepts "future" rows (they were already dropped by learning_state's own
  time filter); `repeated_after_gap` excludes the own showing (report bucket only).

## 4. Final run

Repeated on the final validity run's 48 page-written histories (`sim2`, the run behind the committed
`docs/completion/mastery-validity/report.md`): `26887 rows compared, 0 differ`; mastery levels, support statuses and
readiness figures: 0 differences. The full core suite on the final tree: `Ran 1459 tests` / `OK (skipped=70, expected
failures=2)` (engine-notes section 23).
