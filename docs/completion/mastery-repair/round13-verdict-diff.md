# Repair round 13: old-vs-new diff (2026-11-11)

Implementer: Claude Code (AI agent; not SME or human verification; nothing here is independently verified). "Old" = a
copy of `src/` taken before any round-13 edit (the round-12a tree); "new" = the round-13 tree (owner decisions of
2026-11-11; `EXEMPTION_RULE` still `"status_valid"`). Tools: `tools/round11_verdict_diff.py` (row verdicts) and
`tools/round12a_consumer_diff.py` (consumer outputs). Synthetic data and test fixtures only; data/user was never read.

## 1. 48 page-written histories (the round-12a validity run's kept histories)

| Compared | Result |
|---|---|
| row verdicts (`evidence`, `first_attempt`; MCQ and PBQ) | `26887 rows compared, 0 differ` |
| mastery (every concept, every field) | 0 changes |
| readiness (the whole `readiness.readiness` result) | 0 changes |
| tracker evidence accounting | 48 dirs: new keys `evidence_kinds` / `evidence_kind_text` (C9 labels); 42 dirs: the `excluded_text` wording of `revealed_repeat` / `inconsistent_record` (labels) |
| learning_state support | 5 figures in 4 forgetter runs: 1.1-C05, 2.1-C01, 3.3-C12 (also count 1 -> 2), 4.2-C08 `learning` -> `supported` |

Reasons:
- The 5 support figures are owner Q3 (CYC12-05): an accepted delayed answer now supplies its own time; it used to inherit
  the item's earlier support time when it came before the review due date, so the forgetter's support aged out of the
  30-day window. No other learner changed.
- The tracker changes are C9 labels (no outcome).
- **C9: zero mastery changes** (and zero verdict changes) on all 48 runs.
- Nothing else changed: page-written histories contain no non-conforming record, no contradictory identity or link,
  no late re-display, and no mock (q1 of investigation #2 found the same).

## 2. Every existing test fixture

Every evidence context the 103 core test modules build was rebuilt by the OLD evidence module from the same arguments
(`round11_verdict_diff.py suite`); every study / PBQ row was judged by both. **100,187 row verdicts compared; 1,409
differ in 27 tests; 0 errors.** Every difference has a registered reason:

| Where | Rows | Old -> new (evidence / first_attempt) | Reason |
|---|---|---|---|
| test_round13_properties (P1 1,162, P1 duplicate identity 16, P2 26, P3 13, P6 10 mutants) | 1,227 | `None`/`prior_exposure` or `revealed_repeat` -> `malformed_field` / `inconsistent_record` | the round's own IMPORTED mutations, now rejected (Q1, Q5, K2) |
| test_round13_properties P1s (schema-row deletion) | 24 | `unverified_version` / `concept_mismatch` / `inconsistent_record` -> `None` | the sensitivity check deletes one schema row at a time (intended: P1 then fails, as it must) |
| test_round13_properties P5 (late re-displays) | 22 | `None` -> `revealed_repeat` / `prior_exposure` (11); `None`/`None` -> `None`/`prior_exposure` (10); `None`/`prior_exposure` -> `revealed_repeat` (1) | owner Q4: a re-rendered or results-page reveal after the sitting is no longer exempt (a miss or unsure answer gets only the first-attempt block) |
| test_round13 (its IMPORTED rows, the reopened results page, links, identity) | 71 | various -> `inconsistent_record` / `malformed_field` / `revealed_repeat` | Q5, the stored-wrong-answer rule, CYC12-02/03/04, Q4, Q6 |
| test_round11_workflows FamilyChainRuleOptionsTests | 17 | `None` -> `revealed_repeat` / `prior_exposure` (16), `None`/`None` -> `None`/`prior_exposure` (1) | hook artefact, not a change: the test sets `EXEMPTION_RULE` to B/C/E in the NEW module only |
| test_round11_workflows Cyc1102 forged owner (IMPORTED) | 4 | `inconsistent_record` -> `revealed_repeat` / `prior_exposure` | evidence-spec 7.2 (round 13): a contradictory LINK is void (the row is unowned), the named answer is not invalidated; the sibling stays blocked |
| test_round11_workflows S5 superseded miss (IMPORTED) | 4 | `superseded_version` -> `inconsistent_record` | K2 derived-field row: the imported "miss" keeps the page row's `mastery_evidence.sure_correct: true` |
| test_round11_workflows S8 | 1 | PBQ `None` -> `superseded_version` | the round-11 S8 hook artefact (the test patches the NEW module's revisions) |
| test_retired_and_review_queue FV-02 non-scalar rows | 20 | `None` / `prior_exposure` -> `malformed_field` | Q1: list / dict-valued fields are malformed (rejected), no longer read as "missing" |
| test_final_learner_scenarios malformed / corrupted rows | 8 | `None` / `inconsistent_record` / `concept_mismatch` -> `malformed_field` / `inconsistent_record` | Q1 / Q5 (stringly typed `correct`, list confidence; the reason is now the first failing schema row) |
| test_progress, test_web_service fixtures without `answer` | 6 | `None` -> `inconsistent_record` | Q5: an outcome without the stored answer is rejected (fixtures updated to carry the answer; every persisted writer always stored it) |
| test_modes_repair5 exhaustive invalid shapes | 4 | `inconsistent_record` -> `None` | evidence-spec 7.2: a mutated session showing that names another item's attempt voids only that link (round 11/12a invalidated the named answer) |
| test_round12a string-answer miss (IMPORTED) | 1 | `None`/`prior_exposure` -> `inconsistent_record` | Q5 / CYC12-04 (the q5 crash row is now rejected before mastery) |

No unexplained change. Changes not visible as verdicts (schedule and support, owner Q2/Q3) are listed with the tests
they changed in engine-notes section 25 ("Existing tests changed").

## 3. Legacy-shaped histories (owner Q6)

See `round13-compatibility.md`: the same 48 histories with every round-11 provenance field stripped give exactly the
same differences as section 1 (0 verdict changes; the 5 Q3 support figures; labels).
