# Phase 1 architecture plan and dependency map

## Existing components (audited 2026-11-07)
| Module | Role | Phase 1 relationship |
|---|---|---|
| `question_bank.py` | loads/validates `data/questions/domain_*.json` (4 options, int key, purpose, review status) | read-only source for sourcing (D); schema unchanged |
| `history.py` | atomic JSON history; `create_attempt_record` (confidence, difficulty, concept, revision) | unchanged; new layers *derive* from it |
| `learning.py` | spaced-review policy v1 (per-question stages 1/3/7/14/30 d, sure+correct only) | kept as is for `--review` and the existing adaptive quiz; v2 decisions are a separate path |
| `web_service.py` | idempotent locked appends (`attempt_id`), adaptive/review queues | G adds an adaptive-session queue that calls C/D; existing pages unchanged |
| `readiness.py` | read-only evidence report (unseen/retained/calibration/PBQ/mock) | reused by G; mastery (B) is separate from readiness |
| `acronym_coverage.py`, `coverage.py` | item/acronym coverage | inputs to the coverage matrix (B) |
| `pbq.py`, `mock_exam.py`, `exam_cli.py` | interactive PBQs, mock exams (CLI) | F/G integrate; grading unchanged |
| `web_app.py` | Streamlit pages: Dashboard, Study, Adaptive Quiz, Spaced Review, Analytics | G adds pages |

## Design principles
1. **Derive, don't migrate.** Mastery, decisions and sourcing are pure functions of static content plus the
   append-only history files. No existing record is rewritten; new information (e.g. the adaptive decision
   taken, question source) is added as *optional* fields on new records only, versioned (`policy_version`).
2. **Separate measures.** Coverage (content), mastery (learner evidence per concept and dimension) and readiness
   (exam-level gates) are separate modules with separate reports.
3. **Configurable, explainable policy.** Thresholds and the 18-category table live in a versioned JSON policy
   file; every decision returns a human-readable explanation citing the evidence used.
4. **Validated content first; generation optional.** The engine runs fully offline. Generated questions are
   provisional, never count toward readiness, and require explicit opt-in configuration outside the repo.
5. **Exam-agnostic engines, exam-specific data.** New modules take the question bank/concepts as input.

## Planned modules
- B `coverage_matrix.py` + `tools/coverage_matrix.py` → `docs/coverage-matrix.{json,md}`: per official item and
  concept: lessons, assessments by tier (foundational / easy / medium / hard), knowledge checks, PBQs, acronyms,
  scenario diversity, gaps.
- B `mastery.py`: per concept → dimensions {foundational, understanding, application, advanced, pbq, retention,
  calibration}, each with level (none / emerging / demonstrated / at_risk) and the attempt evidence; failing a
  hard item lowers only the advanced dimension; correct-but-guessed never counts as demonstrated.
- C `adaptive_policy.py` + `data/adaptive_policy_v1.json`: `decide(attempt, question, mastery, context)` →
  action, target concept, target difficulty, review delay, explanation; covers 3 difficulties × 2 outcomes ×
  3 confidences with history modifiers (repeat errors, confident errors, exposure, prerequisites, retention).
- D `sourcing.py`: given a decision, choose among validated bank items (unseen first, least similar to recent
  scenarios, exposure-aware), cached generated items (provisional), or request generation; offline fallback.
- E `generation/` provider interface (no provider bundled; disabled by default).
- F/G/H as per the checklist.

## Dependency map
`question_bank` + curriculum + PBQ data → coverage_matrix (B) → reports
history + pbq_history → mastery (B) → adaptive_policy (C) → sourcing (D) → [generation (E)] → web/CLI (F, G)
readiness (existing) ← history + mastery (G uses both, kept separate)
