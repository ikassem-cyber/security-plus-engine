# Continuous development to completion — final handoff report (2026-11-08)

All reviews were done by independent **AI agents**: read-only, and separate from the drafters and the implementer. AI agreement is not proof of
correctness. **No qualified human/SME has reviewed anything.** All counts are measured (`tools/completion_metrics.py`
→ `docs/completion/metrics.json`); the batch-by-batch evidence is in `docs/overnight/progress-log.md` (Completion C0–C8).

## 1. Functionality (what now exists)
- **Content pipeline (new):**
  - Gates: `tools/new_items.py` for MCQs and `tools/new_pbqs.py` for PBQs.
  - Draft → automated gate → independent review → install into a new file, with the review recorded → reports regenerated → full suites.
  - Supporting tools: `tools/replace_pbq.py` (reviewed replacement of one live PBQ), `tools/application_gap.py` (per-concept briefing), `tools/completion_metrics.py`, `tools/regenerate_reports.sh`.
- **What the MCQ gate checks:**
  - Schema, four explanations, and a selection explanation for BEST/MOST stems.
  - Measured demand (reviewer override recorded).
  - Near-duplicate and reverse-copy checks against the whole bank, knowledge checks included.
  - Answer position and length cues, and a bank-wide qualifier-word cue check.
  - Explanations that name the wrong option position.
  - Advisory warnings for same-concept keys and similar items.
- **What the PBQ gate checks:**
  - The validator; the reference answer must score full marks.
  - Empty, select-all and reversed submissions must score 0.
  - No leaks in the public view; subskills; competency; acronyms; scenario similarity.
  - Extra-allow probe for rule tables (`pbq.undetected_extra_allows`).
  - Graded cross-task leak check.
- **Engine changes:**
  - Adaptive sessions: an "advance" that has no harder item hands over to domain balancing. Strong-learner breadth went from 24 to 30 concepts per 80 steps.
  - `pbq._number` accepts ISO dates for YYYYMMDD fields.
  - The web UI renders `text` exhibits.
  - PBQ-0001's rule table is extended so that no extra allow rule earns credit.
- **Unchanged:**
  - Mastery v1 semantics.
  - Mastery v2 stays `preview_inactive`.
  - Readiness stays EXPERIMENTAL.
  - Learner-data handling: locked, idempotent appends, with `SPE_DATA_DIR` opt-in.

## 2. MCQ / PBQ totals by status
| | Drafted (this run) | Implemented (in bank) | Independently AI-reviewed | Human/SME-verified |
|---|---|---|---|---|
| Assessment MCQs | 718 staged drafts, incl. reworks | 2,560 (1,901 + 659) | 2,527 (33 legacy items unrecorded) | 0 |
| Knowledge checks | 0 | 722 | reviewed in Phase 3 | 0 |
| PBQs | 60 staged drafts, incl. reworks and the PBQ-0016 replacement | 59 (9 + 50) | 59 | 0 |
- **MCQ review outcomes:**
  - 59 verdicts left items out (56 distinct items); all but 3 (Q3224, Q3243, Q3284) were reworked and re-reviewed.
  - 24 reviewer difficulty relabels via the installer plus 21 logged post-install relabels; 35 logged distractor rewordings (`post-install-edits.json`).
- **Advanced items:**
  - 65 drafted for D3/D4; 56 installed, of which 46 were judged genuinely advanced (10 relabelled medium).
  - Advanced batches for D1, D2 and D5 were not done.

## 3. Coverage
- **Objectives:** all 28 have assessment items.
- **Concepts:** every taught concept (718 of 718) now has at least 2 application or advanced assessment items. At the start, 606 items were needed to reach that.
- **Measured demand:** recall 369, understanding 538, application 1,304, advanced 349.
- **Assessments by domain:** D1 345, D2 509, D3 479, D4 667, D5 560 (total 2,560).
- **PBQs:**
  - All 14 competencies are covered.
  - 24 objectives have at least one PBQ. 1.1, 2.1 and 5.4 gained their first PBQs in this run.
  - 2.1, 5.3 and 5.6 have only one each.

## 4. Content gaps
- **PBQs:** 59 against the 75–100 target.
  - Three attack-analysis topics were dropped after model safeguards stopped drafting twice: WAF tuning, compromised-Linux triage and insider investigation.
  - Not retried, per your instruction.
- **Advanced items:** none for D1, D2 or D5; no dedicated scenario-diversity batch.
- **Definitions:** 427 still not primary-sourced (`official_term_only`); 34 acronyms are ambiguous.
- **Known PBQ debts** (`pbq-known-gaps.md`):
  - PBQ-0042 has a partial cross-task hint (1.57/5).
  - Rule-table partial credit dilutes as deny flows are added; an engine-level decision is open.
- **Items still missing:** Q3224 (4.1-C27), Q3243 (reject) and Q3284 (3.4-C23). Their concepts are already above the threshold.
- **Curriculum note:** the 2.1-C16 "Ethical" definition is narrower than the no-programme good-faith case that Q3182 assesses.

## 5. Tests
Core: **786 run, OK (32 skipped**: 29 Streamlit-only, 3 need the official PDF). Web (`.venv-web`): **29 OK**. Both
were run from empty temporary working directories; no files created. One load-dependent timing failure appeared during the run
(`test_large_history_is_fast`, 5.09 s vs 5 s, synthetic bank) and passed alone; threshold unchanged. Tests changed
this run: count snapshots now = baseline + manifest-installed items (`installed_count`); adaptive distribution check
uses a 4-seed mean (stricter mean, per-seed cap 12); helpers handle multi-accept match items; new gate/tool tests.

## 6. Reviewer findings (highlights; every review file in `docs/completion/reviews/`)
- **Recurring causes of revise verdicts:**
  - The same decision as an existing item in a new setting, including items in other objectives.
  - "Pick-the-label" recall dressed as a scenario.
  - Stem-to-key echoes.
  - Obviously bad distractors.
  - Two defensible answers.
  - Inflated hard labels.
  - Cross-task PBQ leaks.
  - Over-precise legal claims.
- **Technical errors caught and fixed (examples):**
  - Container vs host-kernel privilege escalation.
  - PHP execution vs the filesystem execute bit.
  - Linux capabilities are not user rights.
  - GCM nonce reuse requires re-encrypting all records.
  - A DNS TTL that contradicted the outage window.
  - Physically unrealistic fibre latency.
  - A fake Edge user-agent string.
  - Lockout-count and beacon arithmetic.
- **Final independent audit** (`docs/completion/final-audit.json`):
  - No critical or high findings.
  - All 659 MCQs and 49 of 50 PBQs rebuild exactly from staged copy + review edits + logged edits; PBQ-0016 matches its reviewed replacement.
  - Sampled defect rate about 2%, minor only.
  - One medium finding, PBQ-0042, now documented. The doc contradictions it found are corrected.

## 7. Defects and limits
- Duplicate detection is lexical (Jaccard). It catches about half of the semantic near-copies; the rest depend on review.
- Demand is a heuristic. Drafters padded stems twice; the brief now forbids this and reviewers check for it.
- Low-severity code notes from the audit:
  - The leak check covers only item lists → multi-select.
  - `undetected_extra_allows` returns "clean" on malformed or non-standard tables.
  - `_number` accepts impossible ISO dates (all date fields have zero tolerance, so nothing is mis-credited).
  - `replace_pbq` writes three files without atomicity.
  - The stalled-advance rule counts sure-correct answers of any age.
- Readiness is uncalibrated. Mastery v2 is unvalidated against real learners. Single-learner statistics are insufficient.

## 8. Learner-data integrity
- `data/user/progress.json` (`5bc5c31d…57ec`) and `data/user/study_history.json` (`aa06d385…750a`) were identical at every checkpoint and at the end.
- No new tool references `data/user`.
- Tests and probes ran only from temporary directories.

## 9. Git status
HEAD `e2a0ca0` (unchanged). 265+ working-tree entries, all uncommitted; nothing committed or pushed. New content files:
`src/security_plus_engine/data/questions/domain_*_scenario_*app1.json`, `*_advanced_c1.json`, `*_rev*.json`;
`data/pbqs/pbq_completion_*.json`; docs under `docs/completion/`.

## 10. Browser launch (local only)
```bash
cd ~/projects/security-plus-engine
.venv-web/bin/streamlit run src/security_plus_engine/web_app.py      # http://localhost:8501
# synthetic learner instead of your real data:
SPE_DATA_DIR=$(mktemp -d) .venv-web/bin/streamlit run src/security_plus_engine/web_app.py
```
All 11 pages are covered by AppTest tests with synthetic data, and every PBQ renders. No real-browser or visual check has been done.
Nothing is deployed publicly.

## 11. Human/SME needs
- Review `docs/phase3/c3/review-package.csv`. This now needs regenerating to include the completion items.
- Prioritise the legal and regulatory items (5.1, 5.4) and the advanced items.
- Review the PBQ scoring design, the rule-table partial credit and the PBQ-0042 decision.
- Review the 427 non-primary definitions.

## 12. Approvals needed
1. **D-1:** mastery v2 activation (still `preview_inactive`).
2. **Pilot:** a real-user browser pilot (synthetic only so far).
3. **Commit/push** of this work.
4. **Release:** human/SME review before any release.
5. **Engine decision:** rule-table partial-credit scoring.
6. **PBQ-0042:** fix it or accept it.
7. **Dropped topics:** whether to pursue the 3 attack-analysis PBQ topics another way.

## 13. Release-readiness recommendation
**Not ready for general release.** It is suitable as an AI-reviewed candidate for your commit decision and for personal
study with that caveat. Release requires human/SME review (§11) and your approvals (§12).

| Label | Status |
|---|---|
| DATA SAFETY | PASS (hashes unchanged; temp-cwd only) |
| CORE TESTS | PASS (786 run, 32 skipped) |
| WEB TESTS | PASS (29) |
| CONTENT VERIFICATION | PARTIAL (291 primary-source definitions; 427 not) |
| INDEPENDENT AI REVIEW | DONE for all completion items (+ final audit) |
| HUMAN/SME REVIEW | PENDING (0 human-verified) |
| BROWSER PILOT | NOT STARTED (synthetic only; approval needed) |
| GENERAL RELEASE | NOT READY |
