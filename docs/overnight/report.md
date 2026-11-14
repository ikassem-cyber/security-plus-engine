# Overnight autonomous run — final report

Period: 2026-11-08 (UTC), including one terminal interruption and resume. Append-only log with every batch:
`docs/overnight/progress-log.md`. All reviews are by independent **AI** agents (read-only, separate from the
implementer); AI agreement is not proof of correctness. **No qualified human/SME review has taken place.**

## Git state
| | Start | End |
|---|---|---|
| HEAD | `e2a0ca0` | `e2a0ca0` (unchanged) |
| Working-tree entries | 182 (`docs/overnight/git-status-start.txt`) | 227 (95 modified, 132 untracked) |
| Commits / pushes | none | none |

## Learner data (protected)
`data/user/progress.json` `5bc5c31d…57ec` and `data/user/study_history.json` `aa06d385…750a`: identical at start, at
every checkpoint and at the end; no files added there. Every test and probe ran from a temporary working directory;
the suite run from an empty temp cwd creates no files, and an exact-path spy test proves the PBQ CLI reads only the
paths it is given.

## Completed batches (details and evidence per batch in the progress log)
| Batch | Work | Independent review |
|---|---|---|
| O1 | Baseline reconciled; M5 mastery v2 PREVIEW (`mastery_v2.py`, inactive, D-1 proposal); M6 today's plan (`study_plan.py`); web pages **Today** and **Objective Mastery** | R1, R2 |
| O2 | 35 knowledge-check preview rewrites staged (C2-R2/R3); `tools/apply_revisions.py`; `tools/backup_progress.py` (copy-only, git-ignored `data/backups/`); PBQ-0008 (4.6 IAM) drafted | R2/R2b/R3 reviews |
| O3 | R1 fixes (test hygiene, KC exclusion from readiness, PBQ validator, classifier); KC rewrites applied; PBQ-0008 live; C1 batch 2 | R2 |
| O4 | `SPE_DATA_DIR` opt-in data directory; synthetic pilot (`tools/pilot_demo.py`, `docs/pilot/README.md`); PBQ-0009 (5.6 awareness) drafted | R3 |
| O5–O7 | R2/R3 fixes (v2 accuracy gates, apply-tool safety, validator never raises, planner eligibility, backup lock, workflow lock); KC batches R3b/R4 applied; PBQ-0009 live | R3, R4 |
| O6, O8 | M9 tools: `tools/item_statistics.py`, `tools/source_staleness.py` + `data/superseded_sources.json`; C1 batches 3–4; `tools/apply_c1_batch.py`; 12 new 2.4 scenarios staged (C2-N1) | R4 |
| O9–O10 | R4/R5 fixes (v2 Wilson + overall-accuracy gates, atomic C1 tool, backup races, test import paths); C1 batch 5; N1 installed (Q2612–Q2623) | R5 |
| Resume | C1 batch 6 (last 170 definitions); 3 RFC-cache-affected upgrades withheld; full verification | R6 (see addendum) |

Key changed/added files: `src/security_plus_engine/{mastery_v2,study_plan}.py` (new), `assessment_demand.py`,
`readiness.py`, `pbq.py`, `exam_cli.py`, `history.py` (`data_dir`), `web_app.py`, `web_service.py`, `workflow.py`,
`mock_exam.py`; data: `questions/domain_2_scenario_o1.json` (new), 35 knowledge checks rewritten, PBQs 7 → 9 (`pbqs/*.json`,
`pbq_subskills.json`), curriculum modules (definition corrections and sources), `superseded_sources.json`; tools:
`apply_revisions.py`, `apply_c1_batch.py`, `backup_progress.py`, `pilot_demo.py`, `item_statistics.py`,
`source_staleness.py`, `d1_comparison.py`; tests: 17 new test modules (b-series, overnight, v2, plan, pilot, tools).

## Tests
- Core (from a temp cwd, with and without PYTHONPATH): `Ran 760 tests … OK (skipped=30)` — skips are Streamlit
  tests outside `.venv-web`.
- Web (`.venv-web`): `Ran 27 tests … OK`.
- Known flaky margin: `test_mastery.test_large_history_is_fast` failed once at 5.06 s (limit 5 s) while a research
  agent loaded the machine; passes alone in 3.5 s. Threshold not changed.

## Updated statistics
- Questions 2,623 (assessments 1,901, knowledge checks 722); PBQs 9; concepts 718 across 28 objectives.
- Review status: 2,589 independent_agent_reviewed, 33 not recorded (Q0001–Q0033, excluded from evidence), 1 draft (Q2616).
- Measured assessment demand: recall 369, understanding 538, application 835, advanced 159.
- Coverage (structural, demand-based): concepts basic 427 / applied 249 / deep 42; official items basic 500 / applied 256 / deep 41.
- Content status: 23 objectives complete_reviewed (AI), 5 complete_unreviewed (legacy unrecorded items; 2.4 draft).
- Backlog: scenario diversity 427, foundational 169, advanced-demand candidates 570, PBQ gaps 75, unverified definitions 430, ambiguous acronyms 34.
- Readiness: unchanged logic since Phase 3 B3 hardening; EXPERIMENTAL; no real outcome data.

## Factual verification (C1)
All 580 definitions that were `official_term_only` at the start of Phase 3 were source-checked once (6 batches,
AI research agents, fetched public primary sources only): 171 verified, 267 partially verified, 142 unverifiable
(mostly CompTIA headings without a primary definition), **0 contradicted**; 14 wording corrections applied.
150 upgraded to `primary_source` with every quote stored; 21 "verified" items withheld (claims beyond quotes,
vendor-only support, or the RFC cache bug). Definitions now: 288 primary_source, 430 official_term_only.

## Assessment quality (C2)
- 35/35 knowledge-check previews of assessments rewritten through 6 reviewed batches (each compared with all
  same-concept assessments; bank guard tests for near/reverse copies and cue rates pass). Residual concept-level
  overlaps noted by reviewers (e.g. Q1866 vs Q1836).
- 12 new 2.4 application scenarios (Q2612–Q2623); 11 reviewed; Q2616 draft. Q2619 shares evidence style with Q2403.
- PBQ-0008 (4.6) and PBQ-0009 (5.6) added: every roadmap "Given a scenario" objective now has a PBQ.

## Human review
**PENDING.** `docs/phase3/c3/review-package.csv` (regenerated) awaits a qualified reviewer. Nothing is `human_verified`.

## Blocked decisions (need your approval)
- **D-1** mastery v2 activation (`tools/d1_comparison.py` → `docs/overnight/d1-comparison.md`: v2 credits genuine
  learners and gives no credit to overconfident/guessing/never-sure learners; it would change which concepts count
  as mastered for past attempts). Proposal implemented and tested; NOT active.
- **B-2** real-user browser pilot (prepared with synthetic data only).
- Commit/push of this work.

## Remaining gaps
430 definitions not primary-sourced (142 have no primary definition at all); 267 partially verified; 34 ambiguous
acronyms; 427 concepts below applied coverage; v2 is unvalidated against real learners; readiness uncalibrated;
single-learner item statistics are insufficient; no human/SME review.

## Resume safely
```bash
cd ~/projects/security-plus-engine
sha256sum data/user/*                     # compare with the hashes above
T=$(mktemp -d); cd $T && PYTHONPATH=~/projects/security-plus-engine/src:~/projects/security-plus-engine \
  python3 -m unittest discover -s ~/projects/security-plus-engine/tests -t ~/projects/security-plus-engine < /dev/null
cd $T && ~/projects/security-plus-engine/.venv-web/bin/python -m unittest tests.test_web_app tests.test_web_phase1
```
Next: process R6 (addendum), review Q2616, re-check the RFC-cache quotes, decide D-1 and the pilot, human review.

## Addendum — R6 processed
Two medium defects fixed (v2 gate test isolation; 5.2 likelihood fields). RFC re-check confirmed all RFC quotes in
the raw text; the 3 withheld definitions were upgraded with added quotes (`applied-b7.json`). Q2616 reviewed and
approved with edits. Mock abandon path now locked; item_statistics rejects missing paths. Now: 2,623 questions,
2,590 reviewed + 33 legacy unrecorded, 0 drafts; definitions 291 primary_source / 427 official_term_only.
Core 761 OK (30 skipped), web 27 OK, learner hashes unchanged. Details: progress log "Batch R6 processing".
