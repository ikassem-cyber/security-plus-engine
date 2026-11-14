# Issue #2 — Student Readiness Tracker: implemented vs missing (acceptance step 1)

Worker W-SRT0, 2026-11-09. Read-only inspection of the working tree on branch `wip/phase2-recovery-2026-11-05`
(uncommitted state; HEAD e2a0ca0). No code, tests or learner data were read from `data/user/` or changed. Machine-readable
copy: `docs/completion/srt/inventory.json`.

Status words: **EXISTS** (the engine computes it and a learner can see it), **PARTIAL** (computed but not shown, shown
only in part, or mislabelled), **MISSING**. "Pipeline" says whether the value is judged by the shared validated rule
(`evidence.attempt_verdict`, through an `evidence.EvidenceContext` or the same exposure sources).

## How the existing pieces consume evidence

| Entry point | Validated pipeline? |
|---|---|
| `readiness.readiness()` (readiness.py:651) | YES. Builds ONE `evidence.build_context` (study, PBQ, mock, ledger, open session showings; CYC8-01) and judges every gate with `attempt_verdict`. It builds its own context; it does not take one as an argument. |
| `progress.build_report(..., context=)` (progress.py:60) | MIXED. `supported` and `due` use `learning_state(context=)`. `attempts`, `correct`, `accuracy`, `weak_concepts` and the calibration counts come from RAW `canonical_attempts`: provisional, unreviewed, revealed-repeat and superseded answers are included. That is acceptable as "practice", but not as evidence. |
| `mastery.concept_mastery()` (mastery.py:702) via `web_service.concept_mastery` (web_service.py:382) | YES, by the shared verdict. It takes `exposures=` (`web_service.exposure_map`: mocks + ledger + open showings) and adds study/PBQ history itself. It takes no `EvidenceContext` object. Families/units come from `evidence.load_families()`. |
| `learning.learning_state(context=)` (learning.py:84) | YES, for `supported`/`distinct_sure_correct`. The review schedule (`due`) deliberately uses every attempt. |
| `coverage.item_status(..., context=)` (coverage.py:168) | YES (`evidence_supported` via `learning_state`). |
| `planner._learner_state` (planner.py:167) | YES. It already combines progress, mastery, readiness and the due queue with no rule of its own. This is the closest existing "consolidator". |
| `mastery_v2.concept_states` | PREVIEW (decision D-1, not active). The tracker must not use it. |

## Requirement-by-requirement

| # | Requirement (issue #2) | Status | Where | Gap / note |
|---|---|---|---|---|
| R1 | Coverage across all 28 objectives | EXISTS | `progress.build_report` → web Dashboard (web_app.py:234 "All 28 objectives"), Progress Analytics (:477, official-item coverage via `ws.coverage_summary`/`coverage.item_status`), CLI `--progress` (main.py:482), `--coverage` (main.py:452); `coverage_matrix.build` (content level) | Content coverage and learner evidence are on separate pages. |
| R1b | Concept-level drill-down | PARTIAL | Objective Mastery page (web_app.py:1174): selectbox → per-concept dimension levels plus bank reachability | There is no single view combining concept dimensions, due date, last evidence time, weak/misconception flags and missing evidence. |
| R2 | Studied vs demonstrated mastery | PARTIAL | Objective Mastery table: "practised" vs "demonstrated (v1)" per objective; Dashboard "Answers" vs "Supported" | "Studied" (lesson read / knowledge checks) is never shown. Dashboard's "Demonstrated evidence (your answers)" header sits over raw answer counts and accuracy (labelling risk). |
| R3 | Retained mastery per dimension (K/U/A/AA) | PARTIAL | `concept_mastery`: `foundational/understanding/application/advanced` levels, `intended_dimensions`, `advanced_applicable`, separate `retention` level; Objective Mastery detail table | Per-concept `retention` level is not displayed on any page. There are no per-objective/domain dimension roll-ups (only stage counts). Dimension names map to Knowledge = `foundational`. |
| R4 | Spaced-review status, due / overdue | PARTIAL | `learning.learning_state` (per-question `due`), `learning.due_review_queue` (most overdue first), `learning.next_review_time`; Dashboard "Reviews due now"; planner `days_overdue` (planner.py:407); Spaced Review page | Due count only. No overdue-by-days per concept on a student report, and no "next review at" date (`next_review_time` exists but no report shows it). |
| R5 | Stale / at-risk evidence | PARTIAL | mastery `at_risk` (miss not cleared, or latest sure-correct > `at_risk_after_days`=45); Readiness page "At risk (re-practise)" list; readiness `counts.stale_first_attempts`, mock `rejected: stale` | No reason per at-risk concept (miss vs age), and no date when a demonstrated dimension will become at-risk. |
| R6 | Weak concepts | EXISTS (PARTIAL pipeline) | `progress.build_report.weak_concepts` (Dashboard "Weak areas"); `readiness.weak_objectives`; `planner._learner_state.weak` (verdict-filtered + at-risk) | progress weakness uses raw attempts (an unreviewed/provisional miss marks weak). This is conservative but inconsistent with planner's verdict-filtered weakness. The tracker should use one definition (recommend planner's). |
| R7 | Eligible fresh timed mocks | PARTIAL | `readiness.mock_evidence` (readiness.py:395): per mock `qualifying`, `rejected` reasons, `fresh_items`, `recent_seen_share`, `fresh_percent`, `guess_share`, `guess_heavy`; Readiness page shows counts + gate text only | Per-mock rows are computed but NOT displayed. |
| R7b | Per-domain mock breakdown | PARTIAL | `mock_evidence.results[].by_domain`, `mock_domain_floor` detail in the gate text | No per-mock / per-domain table. |
| R7c | PBQ results | PARTIAL | `readiness.pbq_evidence`: `by_pbq` first-attempt %, `recent_ids`, `recent_competencies`, `not_first_attempts`, `first_seen_in_mock`; mastery `pbq` level | Only distinct count + mean shown; `by_pbq` and `not_first_attempts` are not displayed. |
| R7d | Qualification / exclusion reasons | PARTIAL | `mock_evidence.results[].rejected` (short, provenance, item_<blocker>, unscored_items, summary_mismatch, contradictory_answered, over_time_or_untimed, invalid_answer_time, not_fresh, stale, guess_majority); `ineligible_items` | Not shown to the learner. Plain-language text for each reason code is MISSING. |
| R7e | Evidence sufficiency | EXISTS | readiness verdict `insufficient_evidence` (unseen ≥150, ≥15/domain, ≥1 qualifying mock); gate details | — |
| R8 | Attempts/practice vs valid evidence separated | PARTIAL | readiness separates unseen/repeated/stale/`correct_but_not_sure`; mastery evidence lists; PBQ `attempts` vs `distinct_pbqs` | No side-by-side "N attempts recorded / M count as evidence / K excluded by reason" view. A per-blocker count of excluded attempts is MISSING. `ctx.verdict(a).blocker` provides it with no new rule. |
| R9 | Blockers | PARTIAL | readiness `gates[].met/detail`, `untested_objectives`, `weak_objectives`; `mastery.reachability_summary` (bank gaps, AC-02); Readiness page | Gates are given as engine text and are not grouped into learner blockers vs content gaps. |
| R9b | Next actions | EXISTS | `progress.next_steps`, `web_service.web_next_steps`, `planner.plan_for_web` blocks, `study_plan.build_plan` (Today) | Spread across Dashboard / Today / Study Planner. |
| R9c | Missing evidence | PARTIAL | gate detail strings ("need …"); reachability `needed` vs `reviewed_items` | No structured "what is missing" per gate/concept (e.g. "2 more qualifying mocks", "application dimension: 1 more distinct sure-correct item"). |
| R9d | Reassessment dates | MISSING | Ingredients exist: `learning.next_review_time`, policy `at_risk_after_days`, readiness THRESHOLDS `last_mock_within_days` (14), `mock_window_days` (30), `evidence_window_days` (60); planner `mock_dates` | Nothing computes "next review due", "mock evidence expires on", "newest mock must be repeated by", "first attempts leave the window on". These dates can be derived from existing parameters with no new thresholds. |
| R10 | Conservative overall status; never "exam ready"; never a scaled score; no guarantee | EXISTS | readiness `verdict` ∈ {insufficient_evidence, not_yet, `TOP_VERDICT`="bank_targets_met_external_criteria_not_verified"}, `SCOPE_NOTE`, `NOT_MEASURED`, `note`, `experimental: True`; Readiness page warnings; tests in test_readiness_rm / test_mock_and_readiness / test_exam_cli | The tracker must reuse `verdict` verbatim and must not compute its own percentage. The thresholds are the approved `readiness.THRESHOLDS` (exam-readiness-protocol.md); no new thresholds are needed. |
| R11 | No credit for guessed / revealed / repeated / provisional / unreviewed / retired / pre-revision / malformed / non-independent-family evidence | EXISTS | `evidence.attempt_verdict` + `STATUS_BLOCKERS` (evidence.py:135), revealed-repeat FA-03, `unit_map`/families CYC7-06, guess/unsure never strong (mastery, learning, readiness), `is_retired`, `superseded`; mock `item_<blocker>` | The scenario-family file is INTERIM (Rule A, under-merged for D2/3/5; resume-checkpoint). Non-independence protection is therefore only as good as `scenario_families.json`. The tracker inherits the current file. |
| R12 | Same validated pipeline, no parallel calculation | PARTIAL | readiness, mastery, learning_state, coverage, planner all use `attempt_verdict` | Three entry points rebuild exposure separately (readiness builds its context, `ws.concept_mastery` uses `exposure_map`, progress/coverage take a context). The tracker must not add a fourth rule. It should call these functions, not reimplement them, and assert agreement in tests. |
| R13 | Metric explanations | PARTIAL | `EVIDENCE_NOTE`, `SCOPE_NOTE`, gate detail, `mastery.explain()`, Objective Mastery captions, `UNREACHABLE_TEXT` | No glossary for each tracker metric. |
| R13b | Last-updated / evidence freshness | MISSING | progress returns `now` only; mastery evidence rows have times; mock `submitted_at` | No "report generated at", "latest valid evidence at", or age of evidence per objective/dimension. |
| R13c | Unavailable / insufficient-data states | PARTIAL | `insufficient_evidence` verdict, "n/a" in gates, `no_questions` objective status, `UNREACHABLE_TEXT`, mastery `none`, calibration `insufficient`; fail-closed `HistoryError` pages | There is no uniform state vocabulary across sections. |
| R14 | Privacy | EXISTS | local only; `history.data_dir()` / `SPE_DATA_DIR`; `tools/run_web.sh` binds 127.0.0.1; reports never write history; e2e hashes `data/user` before/after | The tracker must be read-only, with no export/upload and no writes. |

## Duplication risks to avoid
- `planner._learner_state` already combines weak / at-risk / due / stages / readiness. Reuse its logic, or the same underlying calls. Do not write a second weakness rule.
- Do not use `mastery_v2` (preview).
- Do not recompute mock or PBQ percentages. Read `mock_evidence` and `pbq_evidence` output through `readiness()["mock_exams"]` and `["pbq"]`.
- Do not create `docs/completion/study-readiness.md` (that is the developer-facing PRIORITY report; keep both, separately).

## Minimal build plan (when the queue permits; acceptance step 2)

### New module `src/security_plus_engine/readiness_tracker.py` (no Streamlit import, read-only)
`build_tracker(questions, study_history, pbq_history, mock_history, ledger, *, now, blueprint, weights, session_showings=None) -> dict`

It calls only existing functions:
1. `evidence.build_context(questions, study, pbq, mock, ledger, now=now, session_showings=...)`, built once. On `MalformedExposure` it fails closed.
2. `readiness.readiness(questions, study, pbq, mock, weights, now, exposure_ledger=ledger, session_showings=...)`. From it the tracker takes `verdict`, `gates`, `counts`, `scope`, `not_measured`, `note`, `mock_exams.results[]` (qualifying, rejected, by_domain, fresh_percent, guess_share), `pbq` (by_pbq, recent_*, not_first_attempts), `weak_objectives`, `untested_objectives`.
3. `progress.build_report(questions, study, blueprint, now=now, lesson_ids=..., context=ctx)`. Used for objective rows, `due`, `supported_concepts`, `has_lesson`, labelled **practice** (raw attempts).
4. `mastery.concept_mastery(questions, study, pbq, now, exposures=<same sources as web_service.exposure_map>)` (in the web: `ws.concept_mastery`). Used for per-concept CORE levels, `intended_dimensions`, `retention`, `pbq`, `calibration`, `stage`, `misconception_signals`, `explain()`.
5. `mastery.reachability(questions)` + `reachability_summary()`. Used to report content gaps, not learner weakness.
6. `learning.due_review_queue(schedulable, study, now)` and `learning.next_review_time(...)`. Used for due/overdue days and the next review date.
7. `coverage.item_status(matrix, questions, history=study, context=ctx)` + `coverage.summarize`. Used for official-item coverage.
8. Per-attempt accounting: `ctx.verdict(a, use="evidence")` over `evidence.unique_attempts(study)`, giving `{eligible, excluded_by_blocker}`. This uses the existing verdict; it is counting, not a new rule.
9. Reassessment dates are derived only from existing parameters: `next_review_time`; latest strong evidence + `policy["at_risk_after_days"]`; newest qualifying mock + `THRESHOLDS["last_mock_within_days"]`; oldest counted mock + `mock_window_days`; first attempts + `evidence_window_days`.
10. A static `REASON_TEXT` dict maps every existing `rejected` / blocker code to plain language. A static `METRIC_HELP` glossary. A uniform `state` per section ∈ {available, insufficient_data, no_content, withheld_error}. It also sets `generated_at=now` and `latest_valid_evidence_at`.

Output sections: `overall` (readiness verdict verbatim + scope/not_measured), `objectives[28]` (coverage + practice + evidence + drill-down concepts), `dimensions`, `reviews`, `at_risk`, `weak`, `mocks`, `pbqs`, `evidence_accounting`, `blockers` (learner vs content gap), `next_actions` (from `progress.next_steps` / planner), `missing_evidence`, `reassessment`, `freshness`, `help`.
Optional CLI `--tracker` is additive (main.py modes list and argparse).

### One page `"Readiness Tracker"` in web_app.py
`page_tracker()` wraps `readiness_tracker.build_tracker` through a thin `web_service.tracker(hist, now)` that reuses `read_pbq_history`, `read_mock_history`, `read_exposure_ledger`, `_open_showings` and `concept_mastery`. Insert it in `PAGES` **before "Study Planner"** (tests/test_planner.py:439 requires "Study Planner" to stay last). Errors use `guarded()` / `HistoryError` (fail closed).

### Tests needed
- **Unit** `tests/test_readiness_tracker.py`:
  - Verdict equals `readiness()["verdict"]`, and the tracker never emits "exam ready", "ready" or a 100–900/scaled figure (string scan of the output and the page text).
  - Supported/demonstrated counts equal `progress`/`concept_mastery` outputs (no parallel calculation).
  - Each excluded class gives zero credit and the right blocker count: guess, unsure, revealed repeat, provisional, unreviewed, retired, superseded, malformed, same-family pair.
  - Mock rejected codes all have `REASON_TEXT`.
  - Reassessment dates come only from existing parameters.
  - Insufficient-data states on empty history.
  - Malformed ledger or session document fails closed.
  - Read-only (history file hashes unchanged).
  - Accounting identity: `eligible + sum(excluded) == unique attempts`.
- **Integration**: temp `SPE_DATA_DIR` with synthetic study/PBQ/mock/ledger files (as tests_e2e/support.py does); CLI `--tracker` output agrees with `--readiness`/`--progress`.
- **Learner simulation**: extend `tools/simulate_learners.py` / `tests/test_simulations.py` profiles (beginner, strong, overconfident, guesser, forgetting, revealed-repeat, mock-heavy). Expected results: the tracker status never exceeds the readiness verdict; the guesser and revealed-repeat profiles get no credit; the forgetting profile shows at-risk with a date.
- **AppTest** (`.venv-web`, `tests/test_web_app.py` style): page renders with empty, partial and full synthetic data; shows the EXPERIMENTAL/scope text; malformed files give st.error; PAGES order is kept.
- **Playwright** `tests_e2e/test_tracker.py` via `bash tools/run_e2e.sh -p 'test_tracker*'`: navigate, drill down into a concept, mock exclusion reasons visible, no "exam ready" text, keyboard focus, data/user hash unchanged.
- **Independent audit** (acceptance step 3): an independent reviewer recomputes the displayed numbers from the synthetic fixtures and checks every claim string.
