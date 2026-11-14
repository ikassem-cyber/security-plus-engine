# Gate 5 — Consolidated findings and correction plan

Sources:
- Gate reports: `gate1-implementation.md`, `gate2-adaptive.md`, `gate3-content.md`, `gate4-application.md`.
- Baseline: `00-baseline.md`.
- Method: four independent read-only AI reviewers. The audit lead re-ran the key probes for every High and most Medium findings.
- **All content judgements are AI judgements; no human or SME verification exists in the repository.**

## 1. Requirement matrix

| Requirement | Status | Basis |
|---|---|---|
| A Audit and architecture plan | PASS | G1 |
| B Coverage matrix + 7-dimension derived mastery | PARTIAL | Code PASS (G1); matrix inputs label-inflated: ~600 short "scenario/medium" items are mostly recall (G3) |
| C 18 categories, modifiers, explanations, configurable policy | PARTIAL | All 18 PASS in isolation (144 runs, G2). In sessions `hard-correct-sure`/confirm_transfer is unreachable (move_on on first hard success), and explanations promise review timings the scheduler does not use (G2 D4, D6) |
| D Adaptive sourcing | PASS | G1, G2; generation fallback is latent-broken (G2 D5) |
| E Optional generation, disabled by default, provisional | PASS | G1, G2 (fake provider; no paid calls) |
| F Outcomes into mastery, review and readiness; backward compatibility | PARTIAL | Provisional exclusion PASS. Review scheduling starves (G2 D1, High). Readiness can reach its top verdict without confident first-attempt knowledge, and the mock-day rule can be bypassed (G2 D2, D3). Readiness PBQ evidence is unvalidated (G1 D9) |
| G Streamlit experience, persistence, recovery, no premature disclosure | PARTIAL | Journeys work and no MCQ leakage. PBQ ordering leak (G4 L1); stale submit flag (G4 D2); mock result lost on refresh; crashes on non-object history entries |
| H Simulations, interrupted sessions, no inflation | PARTIAL | Tests exist and pass; several simulation assertions are near-structural, and the simulations did not catch review starvation or the all-objectives ordering |
| Preserve question IDs, answer keys, learner data | PASS | 0 IDs removed, 0 keys changed (G1); learner hashes unchanged throughout |
| CLI history robustness | FAIL | Lost update in quiz/`--review` (High); `--pbq` loses attempts; raw tracebacks |
| Content: 28 objectives covered structurally | PASS (structural) | 797/797 official items mapped; 718 concepts all have knowledge checks and assessments |
| Content: assessment validity | PARTIAL | No wrong key in 106 sampled items. Recall items labelled scenario; knowledge checks preview 91 assessments by option set (233 share answer text); Q1734 context-dependent |
| Content: primary-source / human verification | FAIL (by design so far) | 138/718 definitions primary-source (AI-checked); 0 human-verified |

## 2–3. Reproducible defects by severity

No critical defect was found: no wrong answer key on a sampled validated item, no MCQ answer leakage, and no learner
data loss in the web-only workflow.

### High

| ID | Defect | Location | Evidence |
|---|---|---|---|
| H1 | CLI quiz, `--study` assessments and `--review` rewrite the whole history file from memory after each answer (unlocked). Answers saved meanwhile by the web or the CLI adaptive session are silently erased. | `main.py:211-293` | `scratchpad/audit/g1/quiz_overwrite.py` → `concurrent attempt present: False` (reproduced); `g4/repro_cli_web_lost_update.py` |
| H2 | Review selection starves. `start()` serves `due[0]` in bank order, not most-overdue first. One missed item is reviewed repeatedly while other due items never are. | `adaptive_session.py:103`; `learning.py:97-101` | `g2/t3a3_review_starve.py`: 42/42 reviews = Q0034; 23/24 missed items never reviewed; 80 due at the end (reproduced) |
| H3 | Assessment-evidence validity: ~600 items labelled scenario/medium are short recall items, so "applied" coverage is overstated (656 → ~362 concepts with a ≥20-word proxy). The same labels drive mastery dimensions. | question data; `coverage_matrix.concept_level` | Count of 600 reproduced; ~20/22 sampled were recall |
| H4 | Knowledge checks preview assessments: 91 assessments use exactly a knowledge check's option set, and 233 share the correct-answer text. This inflates assessment evidence after a lesson. | question data | 91 reproduced |

### Medium

| ID | Defect | Location | Evidence |
|---|---|---|---|
| M1 | Readiness "two mocks on different days" counts days across all mocks, not the last two | `readiness.py:343` | `g2/t4_readiness.py` B → top verdict (reproduced) |
| M2 | Top readiness verdict needs no confident first-attempt knowledge: all-guessed first attempts, same-item repeats meeting retention and calibration, guessed PBQs and two 10-item mocks are enough (0 concepts supported) | `readiness.py:257-266`, `:327-346` | `g2/t4_readiness.py` A (reproduced) |
| M3 | `move_on` fires on the first hard success; confirm_transfer never occurs in sessions; the explanation claims prior demonstration | `adaptive_session.py:150`; `mastery_policy_v1.json`; `adaptive_policy.py:136-139` | `g2/t5_moveon_review.py` (reproduced) |
| M4 | PBQ choice-order leak (match and multi-select keep authored order; order shuffle weak) | `pbq.py:250-280` | `g4/repro_pbq_order.py` (reproduced) |
| M5 | Rule-table partial credit too generous: an over-permissive rule set scores 61% while allowing a "must never" flow | `pbq._grade_rules` | reproduced 4.8571/8 |
| M6 | Stale web `mock-submit` flag can instantly submit the next mock, creating near-zero readiness evidence | `web_app.py:628` | `g4/web_mock.py`; line confirmed |
| M7 | CLI `--pbq` grades and shows feedback, then crashes before saving on unreadable history; evidence lost | `exam_cli.py:142-146` | `g4/repro_cli_pbq_corrupt_history.py` |
| M8 | Study-history entries not type-checked: `["x",1]` crashes all web pages and several CLI modes | `history.py:13-26`; `web_service.py:53-58` | `g4/repro_web_history_entries.py`, `g1/web_probe2.py` |
| M9 | CLI modes print raw tracebacks on corrupt or unreadable files (82/300 cases) | `main.py:494-514` | `g4/cli_corrupt.py` |
| M10 | Web mock result lost on refresh; past mocks not viewable | `web_app.py:590-604` | `g4/web_mock.py` |
| M11 | All-objective sessions start in alphabetical concept order: 98% Domain 1 over 3 simulated weeks; a Domain 3 weakness is never reached in 150 steps | `adaptive_session.start` priority | `g2/t3a_weak_monopoly.py`, `t3b_strong_weeks.py` (design defect) |
| M12 | Content: Q1734 depends on another item's context; absurd distractors in Q1291, Q1293, Q1540, Q2028, Q1658, Q0663, Q0685 and similar | question data | G3 (Q1734 reproduced) |

### Low
- **Robustness:**
  - Non-UTC `started_at` bypasses the overflow check and crashes the Mock page on every load (G1 D5, reproduced).
  - OSError and directory errors are not handled on web pages and in the CLI adaptive session (G1 D6/D7, G4 D8).
  - A mock record with non-list `items` crashes assembly (G1 D8).
  - Non-ASCII digit keys are accepted (G1 D13).
  - A future `started_at` is accepted (suspected).
- **Readiness:**
  - PBQ fraction is unvalidated (a fraction of 7 → 700%; G1 D9).
  - Readiness PBQ evidence ignores confidence (G2 DC5).
  - `None%` is displayed (G4 D10).
- **Adaptive:**
  - Explanation review timings are unused (G2 D6).
  - Enabling generation abandons concepts, and nothing consumes generation requests (G2 D5, latent).
  - `confident_errors` never clears.
  - A same-timestamp miss is not at_risk.
- **CLI:**
  - `--mock` cannot resume (G4 D7).
  - Ctrl-C traceback in the quiz (G4 D9).
  - The `--adaptive-session` objective is unvalidated and its limit fixed (G1 D10).
  - Misleading blank-entry message (G1 D11).
  - PBQ and mock records lack `interface`/`attempt_id`.
- **Multi-tab:** an answer is dropped when another tab moved the shared position (G4 D11).
- **Leakage:** PBQ-0001 public view carries `permitted_generalizations` (G4 L2, not displayed). `$…$` may render as LaTeX (about 10 items; needs a browser check).
- **Legacy data:** `Z` timestamps return None on Python 3.10 and those records are dropped (G1 D12, reproduced; the engine never writes `Z`).
- **Docs and reporting:**
  - `tools/content_audit.py:53` counts `not_recorded` as reviewed.
  - CLAUDE.md says 1,253 questions (actual 2,611).
  - `docs/phase1-checklist.md:45` has the wrong sourcing order.
  - Q1705 overlap, Q2285 mapping, short "hard" items, and circular BEST/MOST explanations (394/863).

## 4. Correction backlog (bounded implementation batches, in order)

| Batch | Scope | Items | Acceptance |
|---|---|---|---|
| B1 Learner-data integrity | Locked re-read-and-append for every CLI save; load and validate history before work starts; type-check entries; clean error messages for every CLI mode | H1, M7, M8, M9, G1 D7, G4 D9 | Concurrent CLI+web test preserves both records; every mode × corrupt-file matrix gives a message, not a traceback |
| B2 Core adaptive loop | Most-overdue-first review with rotation; move_on only on prior hard evidence (exclude the current attempt, or advanced N=2); domain-weighted, interleaved start order; review-timing text taken from the scheduler | H2, M3, M11, G2 D6 | Simulation: no item more than 3× in 10 reviews; confirm_transfer reachable; all domains visited in a 60-step all-objective session in proportion to weight ±10 pp |
| B3 Readiness validity | Last two mocks on distinct days; minimum mock length for the gate (e.g. full form); first-attempt sure-correct requirement, or exclude same-item repeats from retention and calibration gates; validate PBQ records and use confidence; stale submit flag; hide `None%` | M1, M2, M6, G1 D9, G4 D10 | Gate 2 scenarios A and B give `insufficient_evidence`; regression tests |
| B4 Assessment integrity | Seeded per-attempt shuffle of match and multi-select choices and a stronger order shuffle; drop `permitted_generalizations` from the public view; weight "must never" flows in rule tables; escape `$` | M4, M5, G4 L2, LaTeX | Order-leak probe finds no monotone pattern across 1,000 seeds; over-permissive rule set scores below 25% |
| B5 Web/CLI robustness (low) | Timezone-safe overflow check; OSError handling; mock record validation; digit-key strictness; future `started_at`; CLI mock resume; persist the mock result and list past mocks | G1 D5/D6/D8/D13/D14, G4 D7/D11, M10 | Corrupt-file matrices all clean |
| B6 Reporting accuracy | `content_audit` treats `not_recorded` as unreviewed; add review records for Q0001–Q0033 (or keep them excluded and say so); update CLAUDE.md counts; fix the checklist sourcing order; `Z` parsing | G3, G1 D12 | Reports regenerate; tests updated |
| C1 Content: evidence validity | Re-label difficulty and `question_type` on ~600 recall items, or add a scenario-richness rule; separate the 91/233 knowledge-check overlaps; fix Q1734 and the absurd distractors | H3, H4, M12 | Coverage matrix regenerated; applied count reflects the realism rule |
| C2 Content: depth | ~145 warranted hard items (not 576); 8–10 composite PBQs; primary-source definitions for D3/D5 | G3 roadmap | Per-objective targets in `gate3-content.md` |
| C3 Human/SME review | Stratified sample review by a qualified person, recorded with name, date and scope | all content | First genuine `human_verified` records |

Implementing any batch requires your explicit authorization. Each batch should get its own tests and an independent review.

## 5. Content-quality roadmap
See `gate3-content.md` → "Content-quality roadmap". Order: cross-cutting evidence validity (C1) first, then D4 (4.6, 4.5, 4.1, 4.3), D2 (2.4, 2.2, 2.5), D5 (5.2, 5.1, 5.6), D3 (3.1, 3.3, 3.4, 3.2) and D1 (1.2, 1.4, 1.1).

## 6. Test-coverage limitations and unknowns
- AI-only review. About 1,780 assessment items were not read individually; "no wrong key found" applies to a 106-item sample plus automated consistency checks. Wrong keys may exist.
- No real browser rendering: LaTeX, layout and the live timer are unverified.
- No truly concurrent web processes; no load or performance testing beyond the mastery prefix check (0.3 s at 2,000 rows on one concept).
- Simulations are scripted learners; they test policy behaviour, not learning outcomes. Readiness thresholds are not validated against real exam outcomes.
- Generation was tested only with a fake provider.
- 2026-dated sources cited in `docs/source-verification-2026-11-07.md` were not confirmable by the reviewer.
- Security+ V8 is expected about 2026-11-17 and SY0-701 English retires 2027-06-11; content may need re-alignment.

## 7. Pilot decision

**Not ready for a learner pilot today. Ready for a limited pilot after batches B1–B3, with conditions.**

Strengths:
- answer keys sampled correct;
- no MCQ leakage;
- reference PBQ solutions sound;
- learner data intact;
- provisional and generated content cannot inflate mastery.

Blockers:
- H1 can silently erase learner answers whenever the CLI quiz and another interface are used together.
- H2 breaks the spaced-review loop for exactly the learners who need it.
- M1/M2 make the readiness verdict misleading.

Pilot conditions after B1–B3:
- a small group;
- web interface only;
- readiness labelled experimental;
- learners told the content is AI-reviewed, not SME-verified;
- PBQ results treated as practice until B4.
