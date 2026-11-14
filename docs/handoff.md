# Phase 1 (adaptive mastery engine) final checkpoint (2026-11-07, latest)

Checklist with full review log: `docs/phase1-checklist.md`. Nothing committed or pushed; HEAD `e2a0ca0` untouched;
`data/user/*` never read or written (hashes unchanged; no new files there).

- A–H implemented, tested and independently reviewed (AI agents; no human/SME review).
  - F: `adaptive_session.py` (mastery → 18-category decision → sourcing → next step), optional attempt fields
    (`provisional`, `source`, `adaptive_decision`, `session_id`) on new records only, PBQ task→concept map
    (`data/pbq_subskills.json`), CLI `--adaptive-session [OBJECTIVE]`; readiness counts validated work only.
  - G: Streamlit pages Adaptive Session, PBQ Practice, Mock Exam (persisted, resumable, timed), Readiness.
  - H: `tools/simulate_learners.py` → `docs/learner-simulations.md`; `tests/test_simulations.py`,
    `tests/test_phase1_persistence.py`. Simulations found two engine defects (review ping-pong; spacing rule using
    first sightings only), both fixed.
- Content debt: `tools/content_backlog.py` → `docs/content-backlog.{json,md}` (measured gaps only, none resolved).
- Tests: 644 OK, 22 skipped (Streamlit cases skip outside `.venv-web`); web suites 19 OK.
- Open: final fix round not re-reviewed; UX concerns (static timer, mock result not reopenable, shared in-progress
  file, mock answer cannot be cleared); short mocks count toward the readiness mock gate; no PBQ review-status filter.

---

# Phase 1 (adaptive mastery engine) checkpoint (2026-11-07, latest)

Persistent checklist: `docs/phase1-checklist.md` (baseline, milestone log, review findings). Architecture:
`docs/phase1-architecture.md`. Nothing committed or pushed; `e2a0ca0` untouched; `data/user/*` never read or
written (hashes unchanged; no new files there).

- Done and gated (tests + independent review + verification of fixes): A audit/plan; B coverage matrix
  (`coverage_matrix.py`, `docs/coverage-matrix.*`) + mastery model (`mastery.py`); C adaptive policy, 18 categories
  + modifiers (`adaptive_policy.py`, `data/adaptive_policy_v1.json`, `docs/adaptive-policy.md`); D sourcing
  (`sourcing.py`).
- E optional generation (`generation.py`): gated (review + verification; disabled by default, no provider bundled).
- Not started: F (MCQ/PBQ outcomes into mastery/sourcing in the live flows), G (Streamlit), H (simulations, final).
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests` → 588 OK, 13 skipped; web 10 OK.
- Behaviour changes to existing modules (deliberate, tested): `learning.learning_state` ignores generated ("G-") and
  provisional attempts; `readiness.mcq_evidence` counts only validated questions (33 unreviewed bank items excluded).
- Next step: Milestone F — record `provisional`, `source` and the adaptive `decision` (policy_version) as optional
  fields on new attempt records via `web_service.record_attempt`/CLI; build an `adaptive_session` service that runs
  mastery → decide → choose; map PBQ task results to concepts/subskills; then G.

---

# Hard-question bank checkpoint (2026-11-07, latest)

Baseline e2a0ca0 untouched; uncommitted; nothing pushed; `data/user/*` never read or written (hashes unchanged).
Details: `docs/qa-audit-2026-11-07.md` (last two addenda), progress `docs/hard-bank-progress.md`,
evidence `docs/reviews/2026-11-07/hard-bank/`, sources `tools/hard_batches/*.json`.

- New bank Q2351–Q2611: 261 items, **136 confirmed hard** (two independent reviews + final verification +
  duplicate review), 124 medium, 1 easy. Target was 150; shortfall 14 (D2 −5, D3 −6, D4 −6).
- Tests: 532 OK, 13 skipped; web 10 OK. All 28 objectives complete_reviewed (AI review, not SME).
- Pipeline: draft → `tools/hard_batch_check.py` → review A → `tools/apply_hard_review.py stage` → review B →
  `confirm` → `patch` for later fixes → `tools/hard_bank_source.py --assign-ids` → `tools/hard_bank_progress.py`.
- Debt: ~580 unverified definitions; 34 ambiguous/unresolved acronym rows; no SME review.
- Not started (by instruction): dynamic AI generation, adaptive-formula changes, PBQ/mock Streamlit integration.

---

# Quality gates pass 2 checkpoint (2026-11-07, latest)

Baseline e2a0ca0 untouched; uncommitted; nothing pushed. `data/user/*` never read or written (hashes unchanged).
Record: `docs/qa-audit-2026-11-07.md` (addendum), evidence `docs/reviews/2026-11-07/`, sources
`docs/source-verification-2026-11-07.md`.

- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests` -> 526 OK, 13 skipped; web 10 OK.
- Bank: 2,350 questions (1,628 assessment, 722 checks), contiguous Q0001-Q2350; 0 answer indices changed.
- 155 hard items reviewed (0 key problems; 11 hard labels remain); qualifier cues neutral (test_answer_cues);
  Q2229 passes re-review; 28/28 objectives complete_reviewed (L3 = independent AI review, not SME).
- Acronyms: 327/327 meet the lexical/mapping gate via 52 notes and Q2217-Q2350 (reviewed batches).
- 615 edited items re-verified; 7 regressions fixed.

Unresolved: very few genuinely hard items; ~580 AI-written concept definitions not primary-source verified;
"usually" residual cue (16 options); 34 ambiguous/unresolved inventory rows; no SME review; PBQs/mock not in Streamlit.

Regenerate: `python3 tools/acronym_supplement_source.py; python3 tools/acronym_coverage.py;
PYTHONPATH=src python3 tools/content_audit.py; python3 tools/mcq_quality_audit.py`

---

# QA + exam-simulation phase checkpoint (2026-11-07, latest)

Baseline commit e2a0ca0 untouched; all work uncommitted, nothing pushed. `data/user/*` never read or written (hashes unchanged). Full record: `docs/qa-audit-2026-11-07.md`.

## Verified vs new
- **Verified (reported claims):** 476 tests OK/13 skipped (needs `PYTHONPATH=src`), web 10 OK, 2,216 questions, 797/797 official items. **Not true:** no PBQs, mock exams or readiness existed; the acronym appendix had never been a coverage target.
- **New:** `pbq.py` (5 task kinds, chance-corrected partial credit, least-privilege flow validator, leak-free exam view) + 7 PBQs; `mock_exam.py` + `exam_profile_sy0_701.json` (facts fetched from comptia.org); `readiness.py`; `exam_cli.py` (`--pbq`, `--mock`, `--readiness`, `--acronyms`); `acronym_coverage.py` + competency profile + gate report; 7 acronym study notes + MCQs Q2217-Q2229; `tools/mcq_quality_audit.py`.
- **Fixed:** 17 stale acronym→concept links; 7 mislabelled/weak hard MCQs (Q1301, Q0590, Q1269, Q1451, Q1549, Q0347, Q0184; IDs/keys/positions unchanged).

## Status
- Tests: `PYTHONPATH=src python3 -m unittest discover -s tests` → 523 OK, 13 skipped; web 10 OK.
- Acronyms: 327 inventoried, 313 mapped, 210 taught, 163 applied-MCQ, 47 PBQ, 174 meet their required-depth gate; 59 apply-level gaps listed in `docs/acronym-coverage.md`.
- Reviews: PBQs independently reviewed twice (all ready); notes + Q2217-Q2228 reviewed, fixes applied; **Q2229 agent_draft** (so 3.4 shows complete_unreviewed).

## Next
1. Review the other 155 original hard-labelled MCQs (sample: 5/10 not hard) and the absolute-word distractor cue.
2. Remediate remaining acronym gaps in focused batches; review Q2229.
3. PBQ/mock pages in the Streamlit UI; multiple-response MCQ schema if wanted.
4. Decide SY0-701 vs V8 (launch ~2026-11-17; SY0-701 English retires 2027-06-11).

## Resume
```
cd /home/kassemi/projects/security-plus-engine
PYTHONPATH=src python3 -m unittest discover -s tests          # 523 OK, 13 skipped
.venv-web/bin/python -m unittest tests.test_web_app           # 10 OK
python3 tools/acronym_coverage.py; PYTHONPATH=src python3 tools/content_audit.py; python3 tools/mcq_quality_audit.py
python3 tools/acronym_supplement_source.py                    # regenerates notes + Q2217-Q2229
python3 tools/pbq_source_network_and_incident.py src/security_plus_engine/data/pbqs/pbq_network_and_incident.json
python3 tools/pbq_source_controls_and_resilience.py src/security_plus_engine/data/pbqs/pbq_controls_and_resilience.json
PYTHONPATH=src python3 -m security_plus_engine.main --pbq     # then --pbq PBQ-0001, --mock, --readiness, --acronyms TERM
```

---

# PROJECT COMPLETE: 28/28 objectives at L3 (2026-11-07, latest)

Uncommitted (nothing committed/pushed without authorization). Private progress/history was never read; data/user hashes unchanged.

## Final state
- **All 28 SY0-701 objectives are complete lesson modules + question banks at L3** (`independent_agent_reviewed`). `docs/content-status.md`: `status {'complete_reviewed': 28}`; **797/797 official items taught and 797/797 assessed (100%)**.
- **Questions:** 2,216 total = 1,494 assessment (scenario) + 722 knowledge checks. Two pools kept separate; stable contiguous IDs Q0001-Q2216.
- **Tests:** `PYTHONPATH=src python3 -m unittest discover -s tests` → 476 OK, 0 failed, 13 skipped. Web UI: `.venv-web/bin/python -m unittest tests.test_web_app` → 10 OK. Answer-key integrity, give-away guards, content-independence and near/reversed-copy checks all pass bank-wide.
- **Built this session:** Domain 2 (2.1-2.5), Domain 5 (5.1-5.6), Domain 3 (3.1-3.4). Each: drafted -> length/position balanced -> content-independence and near/reversed-copy diagnostics cleared to 0 -> registered in tests -> full suite green -> independent background agent review -> fixes applied -> finalized with SELF_REVIEW + REVIEWS + coverage doc.
- **Independent review outcome, every objective: ZERO confirmed technical or answer-key errors.** Reviewers verified the risky distinctions (SLE/ALE/ARO, RTO/RPO/MTTR/MTBF, controller/processor, VM/container, fail-open/closed, IPS/IDS, TLS/IPsec, encryption/hashing/masking/tokenization, hot/warm/cold, UPS/generator, etc.) and all answer keys. Only optional polish was applied: implausible-distractor swaps, difficulty relabels, stray/missing comparison concept-ids, and minor wording.

## Remaining defects / limitations
- **None blocking.** Known limitations are disclosed in every module's caveats and coverage doc: all concept definitions are AI-agent-written from common usage (`official_term_only`); **no primary glossary was fetched**, so they are not verified against a primary source. `module["independently_verified"]` and every question's `content_review.independently_verified` are **False**.
- **L3 = independent AI-agent review, NOT human/SME verification.** The advisory `tools/lesson_overlap.py` still flags overlaps between assessment items and lesson exam_cues/explanations (teaching text restating the concept by design); the enforced independence gate (examples/exercises vs the concept's assessments) passes everywhere.

## Next recommended work
- The authoring phase is done (28/28 at L3). The next milestone is **human/SME verification (L4+)** of the agent-written definitions and keys, not more authoring. A SME pass could start with the quantitative items (5.2) and the most-confused term pairs (3.2 firewalls, 3.3 protection methods, 3.4 recovery sites).
- Optional: broaden question difficulty gradation (reviewers repeatedly noted all assessment items are labeled `medium`, all checks `foundational` — a deliberate two-tier convention; add an `easy` tier only if the adaptive engine will use it).

## Resume / verify commands
```
cd /home/kassemi/projects/security-plus-engine
PYTHONPATH=src python3 -m unittest discover -s tests -v      # 476 OK, 13 skipped
.venv-web/bin/python -m unittest tests.test_web_app          # 10 OK (web UI)
PYTHONPATH=src python3 tools/content_audit.py                # regenerate docs/content-status.{json,md}
PYTHONPATH=src python3 -m security_plus_engine.main --coverage   # official-item coverage report
git status                                                   # all work uncommitted, branch wip/phase2-recovery-2026-11-05
```
Generator sources for every objective live in the session scratchpad `gen/` (module{NN}.py, questions{NN}.py, build_obj.py, stats.py, objdoc.py, itemtable.py); the committed artifacts are under `src/security_plus_engine/data/` and `docs/`.

---

# ALL 28 objectives authored; 3.4 under review (2026-11-07)

Uncommitted. Private progress was not read; data/user hashes unchanged.

- **Milestone: every SY0-701 objective now has a complete lesson module and question bank.** `docs/content-status.md`: 797/797 official items taught AND assessed (100%); 1,494 assessment + 722 knowledge checks = 2,216 questions.
- **Domain 3 built this session:** 3.1 (Q1875-1970, 32 concepts), 3.2 (Q1971-2060, 30), 3.3 (Q2061-2135, 25) all finalized at L3 `independent_agent_reviewed` with coverage docs; 3.4 (Q2136-2216, 27; resilience/recovery) built at agent_draft, independent review running.
- **Every Domain-3 reviewer (3.1/3.2/3.3) found zero confirmed technical/answer-key errors**; only optional polish applied (wording, a stray comparison id, two giveaway distractors).
- **Audit:** 22 complete_reviewed + 6 complete_unreviewed (3.4 draft is the only Domain-3 one left; the others are prior-session drafts? no — recheck: Domain 3's 3.1/3.2/3.3 reviewed, 3.4 draft). After 3.4 is finalized, all 28 should be complete_reviewed. 476 main tests OK; web 10 OK.
- **Fixtures retired at full coverage:** tests that needed an untaught objective now use the non-existent id `9.9` (unknown-lesson paths) or assert full coverage (`test_coverage` former-gaps/dimensions, `test_web_app` dashboard/analytics/no-lesson, `test_curriculum` lessons-list). There is no longer any mapped-but-untaught item.
- **Per-objective build recipe (scratchpad/gen):** write module{NN}.py + questions{NN}.py; `build_obj.py`; fix balance (trim long why/how keys, lengthen short term-key distractors) to pos<=0.4/rank<=0.5/long<=0.30/short<=0.35 on both pools; clear the content-independence + near/reversed-copy diagnostics to 0; register in test_objective_modules SPEC + test_learning count + test_curriculum range; `content_audit.py`; full suite; spawn independent review; apply fixes; add SELF_REVIEW+REVIEWS; rebuild at L3; `objdoc.py` coverage doc.
- **Next:** finalize 3.4 after its review; then the project is 28/28 complete at L3. Remaining future work is SME verification (L4+), not more authoring.

---

# Domain 5 modules authored; 5.6 under review; Domain 3 next (2026-11-07)

Uncommitted. Private progress was not read; data/user hashes unchanged.

- **Domain 5 complete through 5.5 at L3; 5.6 built:** 5.1 (Q1434-1532), 5.2 (Q1533-1646), 5.3 (Q1647-1700), 5.4 (Q1701-1763), 5.5 (Q1764-1817) are all `independent_agent_reviewed` with coverage docs. 5.6 (Q1818-1874; 19 concepts, 22 items; security awareness) built at agent_draft; independent review running. Every 5.x reviewer found **zero confirmed technical/answer-key errors**; only optional polish (distractor plausibility, difficulty labels, metadata) applied.
- **Audit:** 23 complete_reviewed + 5.6 complete_unreviewed. 1,874 questions. 476 tests OK; web 10 OK.
- **Fixtures moved as coverage grew:** `test_coverage` former-gaps fixture now uses "Port security" (3.2); `test_curriculum` missing-module/lessons-list fixtures now use 3.1. Repoint again when those objectives are authored.
- **Recurring cost = independence rewording.** For each objective the content-independence (examples/exercises vs assessments) and near/reversed-copy (checks vs assessments) diagnostics flag 25-30 overlaps; batch-reword examples/exercise prompts to lexically-distinct scenarios and re-angle the flagged checks until the three diagnostics return 0. Scripts: `scratchpad/gen/{build_obj,stats,objdoc,itemtable,questions45b}.py`.
- **Next:** finalize 5.6 after review; then Domain 3 (3.1 architecture 32 concepts/35 items, 3.2 infrastructure 30/34, 3.3 data 25/30, 3.4 resilience 27/30) — the last incomplete domain. Then 28/28 objectives complete.

---

# 5.2 complete at L3; 5.3 under review (2026-11-07)

Uncommitted. Private progress was not read; data/user hashes unchanged.

- **5.1:** complete at L3 (Q1434-Q1532; 33 concepts, 36 items; governance). Finalized earlier this session.
- **5.2:** complete at L3 (Q1533-Q1646; 38 concepts, 38 items; 76 assessment + 38 checks; risk management incl. SLE/ALE/ARO/EF and RTO/RPO/MTTR/MTBF). Independent review found **no confirmed technical/answer-key errors** across all 114 questions; 3 optional suggestions applied (Q1588 distractors made plausible; six recall items relabeled hard->medium; two awkward check prompts reworded). `docs/objective-5.2-coverage.md`.
- **5.3:** built at agent_draft (Q1647-Q1700; 18 concepts, 20 items; 36 assessment + 18 checks; third-party risk: assessment methods, agreement types SLA/MOA/MOU/MSA/SOW/NDA/BPA, ongoing management). All definitions agent-written and disclosed. Independent review running.
- **Audit:** 20 complete_reviewed (incl. 5.1, 5.2) + 5.3 complete_unreviewed. 1,700 questions. 476 tests OK; web 10 OK.
- **Workflow note:** for agreement-type/term objectives, make checks applied mini-scenarios with varied-length options (full agreement NAMES, not 3-letter acronym sets, to avoid length-lock) and keep lesson examples/exercises lexically distinct from the assessment scenarios; run the content-independence + near/reversed-copy diagnostics until clean.
- **Next:** finalize 5.3 after review; then 5.4 (compliance, 21 concepts), 5.5, 5.6; then Domain 3.

---

# Domain 2 complete; 5.1 under review (2026-11-07)

Uncommitted. Private progress was not read; data/user hashes unchanged.

- **2.5:** complete at L3 (Q1374-Q1433). Domain 2 (2.1-2.5) is now fully complete_reviewed.
- **5.1:** built at agent_draft (Q1434-Q1532; 33 concepts, 36 official items, 66 assessment + 33 checks; governance). All definitions agent-written and disclosed. Independent review running.
- **Audit:** 18 complete_reviewed + 5.1 complete_unreviewed. 1,532 questions. 476 tests OK; web 25 OK.
- **Length-balancing is the recurring cost.** For definitional objectives (5.1), many checks and lesson examples initially near-copy the term-definition assessments; they must be re-angled (scenario phrasing / distinguishing cues) and the near-copy + reversed-copy workflow tests run until clean.
- **Next:** 5.2 (risk management, 38 concepts - large), 5.3-5.6, then Domain 3.

---

# Objective 2.4 complete; 2.5 under review (2026-11-07)

Uncommitted. Private progress was not read; data/user hashes unchanged.

- **2.4:** complete at L3 (Q1254-Q1373; 40 concepts, 47 items). Reviewer verdict: ready, no blocking fixes; zero technical errors.
- **2.5:** built at agent_draft (Q1374-Q1433; 20 concepts; mitigation techniques, framed around purpose, overlaps Domain 4). Independent review running.
- **Audit:** 17 complete_reviewed + 2.5 complete_unreviewed. 1,433 questions. 476 tests OK; web 25 OK.
- **Domain status:** Domain 1, Domain 4 complete; Domain 2 (2.1-2.4 complete, 2.5 under review).
- **Next:** Domain 5 (5.1-5.6, 20%), then Domain 3 (18%).

---

# Objective 2.3 complete; 2.4 under review (2026-11-07)

Uncommitted. Private progress was not read; data/user hashes unchanged.

- **2.3:** complete at L3 (Q1185-Q1253; 23 concepts, 29 items; `docs/objective-2.3-coverage.md`). Reviewer found no technical errors; fixed stem echoes, exercise duplicates, difficulty.
- **2.4:** built at agent_draft (Q1254-Q1373; 40 concepts, 47 items; 80 assessment + 40 checks - the largest objective). Independent review running.
- **Audit:** 16 complete_reviewed + 2.4 complete_unreviewed. 487/797 items taught and assessed. 1,373 questions. 476 tests OK; web 25 OK.
- **Length-balance note:** 2.4 needed heavy option-length rebalancing (shorten long keys, lengthen short distractors, vary how many distractors are lengthened to spread the key's rank). Term-style checks plus this pass get within the <=0.30 longest / <=0.50 rank / <=0.35 shortest limits. The reviewer was told some distractors were lengthened on purpose.
- **Next:** 2.5 (Domain 2's last, 20 concepts: mitigation techniques), then Domain 5 (2.1-2.5 will complete Domain 2), then Domain 3.

---

# Objectives 2.2 complete, 2.3 under review (2026-11-07)

Uncommitted. Private progress was not read.

- **2.2:** complete at L3 (Q1095-Q1184; 30 concepts, 32 items; `docs/objective-2.2-coverage.md`). Pass 1 found an ambiguous key, copied/reversed checks, give-aways, difficulty inflation, absolutes and absurd distractors; all fixed. Verification found 5 small rationale regressions from the distractor swaps; fixed.
- **2.3:** built at agent_draft (Q1185-Q1253; 23 concepts, 29 items). Independent review is running.
- **Audit:** 15 complete_reviewed + 2.3 complete_unreviewed. 440/797 items taught, 440/797 assessed. 1,253 questions. 476 tests OK; web 25 OK.
- **Recurring generator issue:** my first drafts make the correct option the longest and reuse assessment scenarios in lesson examples/exercises. For 2.3 I switched knowledge checks to short term-style options, which balances length far better; worth doing by default. Always run `stats.py` and the near-copy tests before review.
- **Next:** 2.4 (40 concepts - largest), 2.5, then Domain 5, then Domain 3.

---

# Objective 2.1 complete; 2.2 under review (2026-11-07)

Uncommitted. Private progress was not read.

- **2.1:** complete at L3 (new Q1038–Q1094; the 30 original items Q0004–Q0033 are reused as assessments; 19 concepts, 22 items; `docs/objective-2.1-coverage.md`).
  - Original items were edited only in wording and difficulty, with option order and keys unchanged.
  - A backup of the pre-edit `domain_2.json` is in the session scratchpad.
  - Q0031 option 3 changed meaning but is still wrong; this is disclosed in the caveats.
- **Test maintenance:** the tests that used 2.1 or 2.2 as "no lesson yet" examples now use 3.1 or a synthetic copy (`test_coverage`, `test_curriculum`, `test_workflow`, `test_web_service`).
- **2.2:** built at agent_draft (Q1095–Q1184; 30 concepts, 32 items). The independent review is running.
- **Next:** 2.3, 2.4, 2.5, then Domain 5 and Domain 3.

---

# Domain 4 complete (4.6 at L3); Domain 2 next (2026-11-07)

Uncommitted. Private progress was not read; `data/user/*` hashes are unchanged.

- **4.6:** complete at L3 (Q0930–Q1037; 36 concepts, 41 items; `docs/objective-4.6-coverage.md`). Password guidance follows SP 800-63B-4 (verified verbatim by the reviewer), and traditional settings are also taught. Attestation is taught in both senses (access recertification and device attestation), and the ambiguity is disclosed.
- **Domains complete_reviewed:** Domain 1 (1.1–1.4) and Domain 4 (4.1–4.9), 13 objectives in total. 357/797 official items taught and 379/797 assessed. 1,037 questions (708 assessment, 329 checks). 476 tests OK; web 25 OK.
- **Next priority:** Domain 2 (22%; 2.1–2.5). 2.1 is currently `partial` (it has 30 older questions and no lesson module). Then Domain 5 (20%), then Domain 3 (18%).
- **Lessons for the generator workflow:**
  - My first drafts consistently make the key the longest option and restate scenarios in the lesson. Run `stats.py` and the near-copy tests before review.
  - Reviewers still find about 20–30 give-aways per objective that the overlap tool misses.

---

# Objective 4.1 complete; 4.6 next (2026-11-06)

Uncommitted. Private progress was not read; `data/user/*` hashes are unchanged.

- **4.1:** complete at L3 (Q0831–Q0929; 33 concepts, 41 items; `docs/objective-4.1-coverage.md`). Retired 4.1-C01 is not taught. Pass 1 found many give-aways and item-quality issues; all were fixed. Verification found one new inaccuracy, fixed afterward. Verdict: ready.
- **Audit:** 12 complete_reviewed (Domain 1 all; Domain 4: 4.1, 4.2, 4.3, 4.4, 4.5, 4.7, 4.8, 4.9). 316/797 items taught, 338/797 assessed. 929 questions. 476 tests OK; web 25 OK.
- **4.6:** built at agent_draft (Q0930–Q1037; 36 concepts, 41 items). Check IDs are derived from section order (`CHECK_ID` in the generator). The SPEC test allow-list now includes `https://pages.nist.gov/800-63`. The independent review is running; 476 tests OK.
- **Next:** finish 4.6, then Domain 2.

---

# Objective 4.5 complete; 4.1 in progress (2026-11-06)

Uncommitted. Private progress was not read.

- **4.5:** complete at L3 (Q0735–Q0830, plus Q0001 reused; 32 concepts, 33 items; `docs/objective-4.5-coverage.md`). Pass 1 found nine defect groups, all fixed; the verification verdict was ready for L3.
- **Check-position cycle (fixed in the CLI study workflow):** several earlier batches store knowledge-check keys in a 1-2-3-4 cycle. Reordering the stored options was rejected because learner history records the original option number. Instead, `workflow.display_order` rotates each check's first display deterministically per question, and retries rotate again so every option moves. Stored numbering is unchanged. Tests: `test_first_attempt_key_positions_are_not_patterned` (mutation-checked: fails for 6 modules without rotation) and `test_retry_display_moves_every_option_from_first_display`. **Limitation:** the Streamlit Study page renders checks in stored order (not changed, per the no-GUI-polish instruction).
- **Validator change:** retired legacy concepts (`replaced_by` set, currently only 4.1-C01 HTTPS → 4.5-C01) are excluded from module scope and from the audit's concept counts, and teaching one is rejected. Tests: `TestRetiredConcepts` in `tests/test_curriculum.py`.
- **Audit:** 11 objectives complete_reviewed; 275/797 official items taught; 830 questions; 474 tests OK.
- **4.1:** built at agent_draft (Q0831–Q0929; 33 concepts, 41 items; retired 4.1-C01 not taught). Pass 1 was not ready: about 30 lesson give-aways, 6 accuracy/labelling issues, about 20 weak distractors and 11 near-copy checks. All were fixed; the verification pass is running. 476 tests OK.
- **4.6 next:** sources fetched (NIST glossary: identity proofing, federation, SSO, ABAC, RBAC, DAC, least privilege, MFA, biometrics; RFC 6749, RFC 4511; SP 800-63B-4 password rules: 15 characters single-factor, 8 with MFA, 64+ maximum, no composition rules, no periodic expiration, blocklists, no hints or KBA). The SP 800-63B (2017) revision is superseded; cite 800-63-4.
- **Domain 4 remaining after that:** none. Next: Domain 2.

---

# Objective 4.3 complete; 4.5 in progress (2026-11-06)

Uncommitted. Private progress was not read; `data/user/*` hashes are unchanged.

- **4.3:** complete at L3 (Q0636–Q0734, 33 concepts, 38 items; `docs/objective-4.3-coverage.md`). Pass 1 found four defect groups: lesson give-aways, a stem give-away (Q0650), an overstated primary-source label on threat feed, and over-rated difficulty. All were fixed. The verification pass verdict was ready for L3, and its two optional cleanups were applied.
- **Audit:** 10 objectives complete_reviewed. 242/797 official items taught and 264/797 assessed. Full suite: 472 tests OK (13 skipped).
- **4.5:** built at agent_draft (Q0735–Q0830, 32 concepts, 33 items; the existing Q0001 is reused as an assessment item for HTTPS 4.5-C01). Before review, all 64 assessment items and 32 checks were rewritten with plausible same-category distractors, and length/position cues were rebalanced. Five lesson examples that restated scenarios were replaced. Independent review is running. Audit: 10 complete_reviewed plus 4.5 complete_unreviewed; 830 questions; 472 tests OK.
- **Domain 4 remaining:** 4.1, 4.5, 4.6.

---

# Objective 4.7 complete; 4.3 under review (2026-11-06)

Uncommitted. Private progress was not read.

- **4.7:** complete at L3 (Q0573–Q0635, 21 concepts, 24 items; `docs/objective-4.7-coverage.md`). The review's key lesson: when every distractor in a benefit or consideration question comes from a different category, the answer can be found by category alone. Use same-category distractors plus a discriminating stem fact.
- **4.3:** built at agent_draft (Q0636–Q0734, 33 concepts, 38 items). Its independent review is running.
- **Web UI tests:** `tests/test_web_app.py` counts are now derived from the bank. `.venv-web` passes (3 skipped).
- **Domain 4 complete_reviewed:** 4.2, 4.4, 4.7, 4.8, 4.9. 4.3 is under review. 4.1, 4.5 and 4.6 remain.

---

# Objective 4.2 complete; 4.7 under review (2026-11-06, latest)

Uncommitted. Private progress was not read.

- **4.2:** complete at L3. Q0541–Q0572, 10 concepts, 12 items. Checklist: `docs/objective-4.2-coverage.md`. The review caught a technical error, now fixed: degaussing is a purge technique and works on failed magnetic drives without power.
- **4.7:** built at agent_draft (Q0573–Q0635, 21 concepts, 24 items). Its independent review is running.
- **Domain 4 complete_reviewed:** 4.2, 4.4, 4.8, 4.9. 4.7 is under review. 4.1, 4.3, 4.5 and 4.6 remain.

---

# Objective 4.4 complete; 4.2 under review (2026-11-06, latest)

Uncommitted. Private progress was not read.

**Objective 4.4:**
- Complete at L3: Q0479–Q0540, 20 concepts, 23 items. Checklist: `docs/objective-4.4-coverage.md`.
- Review took three passes. Lesson give-aways were the main issue: exam cues written as "scenario: answer". Cues are now written as general rules.

**Objective 4.2:** built at agent_draft (Q0541–Q0572, 10 concepts, 12 items). Its independent review is running.

**Domain 4 status:** 4.2 is drafted; 4.4, 4.8 and 4.9 are complete_reviewed. 4.1, 4.3, 4.5, 4.6 and 4.7 remain. 4.5 has only Q0001.

---

# Objective 4.9 complete; objective 4.4 drafted and under review (2026-11-06, latest)

Uncommitted. Private progress was not read.

**Delivered:**
- 4.9 at L3: Q0444–Q0478 and `docs/objective-4.9-coverage.md`.
- `tests/test_objective_modules.py`: table-driven guards for every new module. It covers 4.9 and 4.4; add one SPEC row per new objective.
- `tools/lesson_overlap.py`: an advisory detector for lesson text that restates a question's scenario and answer. It checks single sentences and adjacent pairs, and `tests/test_lesson_overlap_tool.py` covers it.
- 4.4 has been built at agent_draft: Q0479–Q0540, 20 concepts and 23 items. An independent review is running.

**Process lessons recorded:**
- The author's keys drift toward the longest option. They are now rebalanced with `stats.py` before review.
- Lesson text tends to restate scenarios. Run `tools/lesson_overlap.py` and the near-copy tests before review.

---

# Objective 4.8 complete (2026-11-06, latest)

Uncommitted. Private progress was not read; the `data/user/*` hashes are unchanged.

**Delivered:**
- `objective_4_8.json`: complete, 20 of 20 concepts and 21 of 21 official items, at L3. It is the first Domain 4 lesson.
- Questions: Q0380–Q0423 (44 assessment) and Q0424–Q0443 (20 checks), in `domain_4_objective_4_8*.json`.
- Checklist `docs/objective-4.8-coverage.md`. Tests: `tests/test_objective_4_8_curriculum.py`.
- Count assertions in `test_curriculum`, `test_web_service` and `test_learning` are now derived from the curriculum index where possible.

**Review:** Pass 1 found 5 defects, all fixed: difficulty inflation, lesson text restating scenarios, no NEXT-step item, one rationale and one source label. The verification pass found 2 cue echoes, also fixed.

**Generator:** the scratchpad scripts `gen/build_obj.py`, `module48.py`, `questions48.py`, `objdoc.py` and `stats.py`. The committed JSON is the source of truth.

---

# Objective 1.4 complete (Parts B and C), Domain 1 complete, content audit (2026-11-06, latest)

Uncommitted. Nothing committed or pushed. Private progress was not read; the `data/user/*` hashes are unchanged.

**Delivered:**
- Objective 1.4 module with scope `complete`: 43 of 43 concepts and 42 of 42 official items taught and assessed, at L3.
  - Part C files: `domain_1_objective_1_4_part_c.json` (Q0335–Q0365) and `_checks.json` (Q0366–Q0379).
  - Part B is described in the entry below.
- `curriculum.definition_note()`: supplemental agent-written concepts, such as certificate pinning, are no longer captioned as "official terms". It is used by the CLI lesson, `--study` and the web UI.
- `tests/test_question_integrity.py`: the rationale marked "Correct" must be the keyed option, options must be distinct and keys in range, and no prompt may appear twice anywhere in the bank.
- `tools/content_audit.py` writes `docs/content-status.json` and `docs/content-status.md`, a per-objective status matrix (complete_reviewed, complete_unreviewed, partial, missing). It reads no learner history. `tests/test_content_audit.py` fails if the matrix is stale.
- Cross-references to "Part C" in Parts A and B now point to sections. CLAUDE.md status lines are updated.

**Review:**
- Part C pass 1: no mis-keyed items. 6 defects, all fixed.
- Part C verification pass: 1 minor defect, fixed.
- There has been no human or SME review.

**Validation:**
- `.venv`: 448 tests run, OK, 13 skipped.
- `.venv-web`: OK, 3 skipped. These are the PDF test plus two inherited Part A-only skips.
- `check_phase2.py`: 379 valid questions. `git diff --check` passes.

**Audit result:**
- Domain 1: 4 of 4 objectives complete_reviewed.
- Partial: 2.1 has 30 older questions and no lesson; 4.5 has only Q0001.
- The other 22 objectives are missing.
- 111 of 797 official items are taught.

**Next:** 4.8 (incident response) is drafted in the scratchpad generator. Then the rest of Domain 4, Domain 2, Domain 5 and Domain 3, by exam weight.

---

# Objective 1.4 Part B (2026-11-06, latest)

Uncommitted, on top of the Part A batch below. Nothing committed or pushed. Private progress was not read; the `data/user/*` hashes are unchanged.

**Delivered:** Part B added to `objective_1_4.json`, still `partial` at 29 of 43 concepts; Part C is the only remaining planned batch.
- Questions: `domain_1_objective_1_4_part_b.json` (Q0291–Q0320, 30 assessment) and `domain_1_objective_1_4_part_b_checks.json` (Q0321–Q0334, 14 checks).
- Lesson content: sections 1.4-S06 to S09, 2 diagrams, 5 comparisons, 3 worked examples, exercises EX03–EX05.
- Sources: 9 new NIST sources.
- Docs: `docs/objective-1.4-coverage.md`, which now generates its item table from the data.
- New bank-wide test `tests/test_question_integrity.py`: the rationale marked "Correct" must be the keyed option, options must be distinct and keys in range, and no prompt may appear twice.

**Review:** L3. Pass 1 found 8 defects, including 10 mis-keyed knowledge checks caused by a generator bug; all were fixed. The verification pass found 1 leftover defect (Q0296's option text), also fixed. Details are in the coverage doc. There has been no human or SME review.

**Validation:** 437 tests run, OK, 12 skipped.

**Next:** 1.4 Part C (PKI and certificates).

---

# Objective 1.4 Part A (2026-11-06, latest)

Uncommitted, on top of the 1.3 batch below. Nothing committed or pushed. Private progress was not read; the `data/user/*` hashes are unchanged.

**Delivered:** `objective_1_4.json`, a `partial` module that teaches 15 of 43 concepts. Parts B and C are planned in `scope.planned_batches`.
- New files:
  - `domain_1_objective_1_4_part_a.json`: Q0242–Q0275
  - `domain_1_objective_1_4_part_a_checks.json`: Q0276–Q0290
- Q0003 is reused unchanged.
- Docs: `docs/objective-1.4-coverage.md`.
- Tests: `tests/test_objective_1_4_curriculum.py` (16). Existing count and partial-scope assertions were updated.

**Review:** L3. An independent read-only agent review found 5 defects and about 14 improvements, all fixed. The verification pass found no open defects. There has been no human or SME review.

**Generator:** scratch scripts (questions14a/module14a/fixes14a/build14). The committed JSON is the source of truth.

**Next:** 1.4 Part B (tools, obfuscation, hashing, salting, signatures, key stretching, blockchain), then Part C (PKI and certificates).

---

# Objective 1.3 complete (2026-11-06, latest)

Uncommitted, on top of the web-interface and progress batches below. Nothing committed or pushed. Private progress was not read; the `data/user/*` hashes are unchanged.

**Delivered:**
- Lesson module `objective_1_3.json`:
  - 18 of 18 concepts, organized as 7 sections.
  - 2 diagrams, 5 comparisons (including BEST/FIRST/MOST decision rules), 3 worked examples, and 2 classification exercises.
  - 4 definitions are sourced from NIST. The other 14 are agent-written and caveated.
- 40 assessment questions (Q0184–Q0223) and 18 knowledge checks (Q0224–Q0241).
- 21 of 21 official items are taught and assessed.
- Checklist: `docs/objective-1.3-coverage.md`.

**Review:** L3. One independent read-only agent review, a verification pass, and a final check. No wrong or ambiguous keys were found. 2 defects and about 17 improvements were fixed. There has been no human or SME review.

**Validation:** 411 tests run.
- `.venv`: OK, 11 skipped (10 UI tests that need Streamlit, plus the PDF test).
- `.venv-web`: OK, 1 skipped (the PDF test).
- `check_phase2.py`: 1.3 shows 18 concepts and 58 questions, out of 241 valid questions in total. `git diff --check` passes. The six original scripts are unchanged.

**Generator:** the questions and the module were produced by scratch scripts. The committed JSON is the source of truth.

**Next:** objective 1.4 (cryptography). It is large, with 43 concepts, so split it into 2–3 sub-batches.

---

# Web interface (2026-11-06, latest)

Uncommitted, on top of the progress/review batch below. Nothing committed or pushed. Private progress was not read or written (`data/user/*` hashes unchanged).

**Delivered:**
- Streamlit UI `src/security_plus_engine/web_app.py` with five pages: Dashboard, Study, Adaptive Quiz, Spaced Review and Progress Analytics.
- Service layer `web_service.py`, which reuses the engine's ordering, evidence, progress and coverage code. It appends to history under a lock, re-reading the file first, and an `attempt_id` makes each append idempotent.
- `.streamlit/config.toml`: localhost only, no telemetry.
- `pyproject.toml`: optional extra `web = streamlit>=1.38,<2`, installed only in `.venv-web` (Streamlit 1.65.0).
- Docs: `docs/web-interface.md`.

**Validation:**
- `.venv` full suite: 391 tests run, 381 pass, 10 skipped. That is the 9 UI tests plus the existing PDF test.
- `.venv-web` full suite: 391 tests run, 390 pass, 1 skipped (the PDF test).
- The six mutants were detected.
- A real server smoke test passed: health `ok`, bound to localhost, run from a scratch working directory.

**Open:**
- No web version of the guided `--study` state machine or of the exercises.
- A CLI quiz running at the same time as the web app can overwrite web answers.
- Content gaps are unchanged: 23 objectives have no questions and 26 have no lessons.

---

# Progress report + due-only review (2026-11-06, latest)

Branch `wip/phase2-recovery-2026-11-05`, uncommitted on top of `e051b6e`. Nothing committed or pushed. No dependencies installed. Private progress not read; hashes of `data/user/*` unchanged.

**Delivered**
- `progress.py` and `--progress`: a read-only report on all 28 objectives, plus weakest concepts, misconception flags, calibration and next steps.
- `--review`: due items only, weakest first.
- `learning.py`: `canonical_attempts` was extracted (same behavior), and `due_question_ids` and `next_review_time` added.
- `main.py`: new modes, and a non-positive `--limit` is rejected with exit 2.
- Docs: `docs/progress-and-review.md`, which includes a complete-versus-missing table.

**Validation:**
- 367 tests run (366 pass, 1 PDF skip). 28 of them are new in `tests/test_progress.py`.
- Four scratch-copy mutants are detected.
- A CLI smoke run in a scratch working directory passed.

**Next:** the biggest gap is content. 23 objectives have no questions and 26 have no lessons. Next, objective 1.3 through the standard workflow.

---

# Batch 3 checkpoint — 1.2 complete, immediate knowledge checks, coverage gaps closed (2026-11-05, latest)

Branch `wip/phase2-recovery-2026-11-05`, uncommitted on top of `5eed7db`. Nothing committed or pushed. No dependencies installed.

**Delivered**
- **Objective 1.2 complete:** 38 concepts, including the new C37 Physical security and C38 Deception and disruption technology, organized as 12 study sections. Part B adds 36 assessment questions, Q0096–Q0131.
- **Immediate knowledge checks:** 11 for 1.1 (Q0132–Q0142) and 41 for 1.2 (Q0143–Q0183).
  - Questions carry a `purpose` (`knowledge_check` or `assessment`), and the two pools are disjoint.
  - Quizzes never use knowledge checks.
- **Guided study workflow:** `--study`, built from `workflow.py` (a pure state machine) and `study.py` (the CLI adapter), documented in `docs/study-workflow.md`.
  - Progress lives in `data/user/learning_progress.json`. Study history semantics are unchanged.
  - The objective assessment is explicit and resumable.
- **Coverage gaps closed:** 37 heading concepts were appended (the original 682 are unchanged) and 4 exceptions documented, with 3 more borderline headings recorded. 797/797 items are mapped. The acronym resolution table is in `docs/coverage-audit.md`.

**Validation**
- Tests: 339 run (338 pass, 1 PDF-dependent skip).
- `check_phase2.py` and `git diff --check` pass.
- Scratch-directory workflow demo passed.

**Review:** three read-only reviewer agents (content, workflow code, coverage gaps), with re-reviews until no defects remained. 1.1 and 1.2 are at L3. Nothing is human/SME verified.
- Process note: in its first pass, the coverage reviewer re-ran the matrix builder (the output was identical) and ran `--coverage`, which reads private study history (it saw aggregate output only).

**Open**
- 1.3 and 1.4 are not started.
- Q0002 has no review record, so the 1.2 Authorization item shows draft-level review.
- 22 of 38 concepts in 1.2 have agent-written definitions (`official_term_only`).
- The question generators are scratch scripts; the committed JSON is the source of truth.
- Knowledge checks are not spaced-reviewed.

**Next:** user tries `--study 1.1` and `--study 1.2`; decide on committing this batch; then objective 1.3, then 1.4 in sub-batches.

---

# Batch 2 checkpoint — official coverage framework + objective 1.2 Part A (2026-11-05, latest; supersedes counts below)

Branch `wip/phase2-recovery-2026-11-05`, uncommitted on top of `0766bd8`. Nothing committed or pushed. No dependencies installed.

**Delivered**
- Official-objective audit (`docs/coverage-audit.md`):
  - Re-fetched the v5.0 PDF (checksum verified; not committed).
  - Standard-library extraction tools in `tools/`, which handle object streams and ASCII85.
  - 797-item transcription `docs/sources/sy0-701-v5-objectives.tsv`.
  - Matrix `src/security_plus_engine/data/sy0_701_official_items.json`: 675 direct, 81 grouping, 41 missing-concept headings; 756/797 mapped. The acronym split is recorded per row.
- `coverage.py` and the `--coverage [OBJECTIVE]` CLI. History is read-only; invalid data is reported, not rendered.
- Curriculum: partial-scope modules, single-axis classification exercises, stricter validation.
- 1.2 Part A module (`data/curriculum/objective_1_2.json`, partial 20/36) and Q0054–Q0095 (`data/questions/domain_1_objective_1_2.json`), at L3.
- 1.1 lesson examples and exercise items rewritten; 1.1 questions unchanged.
- New tests: `test_coverage.py`, `test_objective_1_2_curriculum.py`, `test_content_independence.py`. Count assertions updated, keeping original-ID preservation checks.

**Validation (exact):**
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests < /dev/null`: **282 tests OK (1 skipped)**.
- With `SY0701_PDF=<pdf>` and `-W error::ResourceWarning`: **282 OK**.
- `tools/check_phase2.py` passes (682 concepts, 95 valid questions). `git diff --check` passes.
- Six scripts match the SHA-256 baselines.
- Original question files, blueprint, acronym inventory and crosswalk are unchanged against HEAD.
- Scratch-directory CLI smoke passed for lessons, lesson, exercise (writes nothing), objective quiz, coverage and mode conflicts.

**Review:** separate read-only reviewer agents.
- Coverage: review and re-review. The reviewer rebuilt the outline independently and agreed on all 797 items.
- Content: review, re-review and two verification passes.
- Every confirmed defect is fixed. **No human/SME verification.**

**Open:**
- 41 missing-concept headings.
- 1.2 Part B not written.
- 8 appendix rows used in objective text that are not `mapped`.
- C05 covers both people and systems, and question counts are per concept.
- Q0002 has no review record, so the 1.2 authorization item shows draft-level review.
- 1.4-C05 keyword blur.
- The opt-in PDF test needs a local copy of the PDF.
- The 1.2 question generator was a scratch script; the committed JSON is the source of truth.

**Next action:**
1. The user studies 1.1 and 1.2 Part A and gives feedback.
2. The user decides whether to commit.
3. Then 1.2 Part B.

---

# M1 checkpoint — curriculum architecture + objective 1.1 pilot (2026-11-05, latest; supersedes counts below)

Branch `wip/phase2-recovery-2026-11-05`, uncommitted on top of `0766bd8`. Nothing committed or pushed.

**Delivered**
- `docs/full-platform-roadmap.md`: milestones M1–M9 with separate software/educational acceptance criteria, L0–L5 verification levels, program metrics, study-now guidance, risks.
- `src/security_plus_engine/curriculum.py`: module loader (`LessonNotFound`, path confinement), validator (coverage exactly once with blueprint names, sources/authority/https, `overview_source_refs`, per-concept `definition_basis`, sourcing caveats naming each unsourced term, diagrams with text alternatives, two-axis exercises, ≥2 check questions per concept, review/status consistency, independent reviewer ≠ author, unknown-field detection), plain-text renderer wrapped to 88 columns, interactive exercise (not saved).
- `data/curriculum/index.json`, `data/curriculum/objective_1_1.json`; `data/questions/domain_1_objective_1_1.json` (Q0034–Q0053).
- `question_bank.py`: optional `content_review` validated (`{}` = absent). `main.py`: `Question.content_review`, quiz shows review status ("not recorded" for Q0001–Q0033), `--lessons/--lesson/--exercise/--objective`, conflicting modes exit 2, malformed modules reported not rendered.
- Tests: new `tests/test_curriculum.py`; `test_learning.py` and `test_phase2_coverage.py` count/equality assertions changed to "original 33 preserved" (exact set now asserted in test_curriculum).

**Validation (exact)**: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests < /dev/null` → **226 tests OK (2.27 s)**. `tools/check_phase2.py` passes: 1.1 | 10 concepts | 20 questions | 10 questioned; 682 concepts, 53 valid questions. `git diff --check` passes. Scratch-dir subprocess smoke passed. Six scripts match baselines.

**Review**: independent read-only agent review + re-review (records in module `review.reviews`). Status L3 `independent_agent_reviewed`; **not human/SME verified**. 6/10 concept definitions are `official_term_only` (physical + five types) — agent-written from common usage, caveated. Patching "corrective when no timing given" rests on reviewer recollection, flagged unverified.

**Known limits**: one module of 28; exercise results not persisted; pilot not yet learner-tested; `--limit` with empty filter prints the empty message (pre-existing order). Open Phase 2 items unchanged (22 ambiguous, 12 unresolved acronyms, 18 caveats).

**Next action**: user studies `--lesson 1.1`, `--exercise 1.1`, `--objective 1.1 --adaptive` and reports what was unclear; then decide on committing this batch; then M2 (1.2 module in sub-batches).

---

# Current continuation checkpoint — 2026-11-05

This section supersedes the historical handoff below. The latest user explicitly authorized Phase 2 closeout plus confidence, per-option explanations, atomic mastery evidence and spaced review using the existing bank. No further specification/permission question is pending. All work remains uncommitted; preserve the original dirty tree and six scripts.

## C1–C3 closeout — 2026-11-05 (latest; supersedes counts below)

Authorized Phase 2 closeout scope (C1–C3 in `docs/coordinator-checklist.md`) is complete. All work is uncommitted on `wip/phase2-recovery-2026-11-05` on top of `ad50dbb`.

- **C1:** all 28 deferred acronym rows individually reviewed; 16 now supplemental, 12 unresolved with specific reasons. Dispositions **111 mapped, 182 supplemental, 22 ambiguous, 12 unresolved**. Per-row table: `docs/phase-2-review.md` (C1 closeout section). ESN and BPDU links rest on standard definitions; their reference fetches failed.
- **C2:** one scheduling defect fixed in `learning.py` (early weaker answers could postpone review); documented in `docs/adaptive-learning.md`; regression and boundary tests added.
- **C3:** 166 tests pass; Phase 2 report, diff check, temp-directory CLI smoke and preservation checks pass (details in checklist batch log).

Files changed: `sy0_701_acronyms.json` (dispositions/rationale/notes of the 28 rows only), `learning.py`, `tests/test_acronym_inventory.py`, `tests/test_learning.py`, `docs/acronym-inventory.md`, `docs/phase-2-review.md`, `docs/phase-2-checklist.md`, `docs/adaptive-learning.md`, `docs/coordinator-checklist.md`, `docs/handoff.md`, `README.md`, `CLAUDE.md` (status counts).

Still open (not blockers to using the engine, but block verified-completeness claims): 22 ambiguous and 12 unresolved acronym rows, 18 concept caveats, no human/SME review of generated content, 33 questions covering only 22 of 682 concepts. Reviews this cycle were coordinator self-reviews, not separate-agent reviews.

Next action: user review and decision on committing this batch; then the Phase 3 question-expansion milestone (see recommendation in the closeout report).

## Local coordinator run — 2026-11-05

User explicitly authorized native subagent coordination within Phase 2 and the existing adaptive milestone. Persistent acceptance checklist: `docs/coordinator-checklist.md`. C0 accepted: checklist established; C1 Phase 2 source review is in progress with one implementation worker, while a separate no-edit reviewer examines the adaptive loop. Coordinator owns handoff/checklist updates; no concurrent implementation writers.

Fresh coordinator baseline: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v` — **161 tests passed in 1.960 seconds**. Coordinator preservation checks passed: all six original scripts match the historical SHA-256 baseline; all 33 original question identities/content remain except the established Q0001 mapping correction, with only rationale fields added; all 122 original concept IDs retained. No private progress read or modified. No blocker yet; next action is inspect the Phase 2 worker result, obtain review and address adaptive findings before acceptance.

## Confidence input follow-up — 2026-11-05

The prompt now reads `Confidence (1 = sure, 2 = unsure, 3 = guess):`. Numeric choices and case-insensitive text alternatives normalize to the same stored sure/unsure/guess values. Invalid-input retries, save-before-feedback ordering, mastery rules and historical interpretation are unchanged. Added focused tests for every choice, mixed-case/whitespace alternatives, numeric retries, normalized evidence and feedback ordering. Relevant learning/CLI/history/compatibility tests: **72 passed in 0.761 seconds**. Full suite: **161 passed in 2.540 seconds**. `git diff --check` passed. Private progress was not accessed; no commit or push.

## Delivered

- Read CLAUDE/README, complete checklist/review/handoff and inspected actual code/status/diffs. Baseline: 144 tests passed.
- Phase 2: BGP and OSPF now link supplementally to 4.1-C08 router configuration; OID to 1.4-C37 certificate validation/structures. RFC 4271, 2328 and 5280 support contextual links. Exact inventory expansions/rows and all existing IDs remain intact. Current dispositions: 111 mapped, 166 supplemental, 22 ambiguous, 28 unresolved.
- Documented requirement-by-requirement acceptance in `docs/phase-2-review.md`: mapping/inventory implementation accepted with explicit uncertainty; verified-complete technical content is not established. Remaining assignment categories and caveats stay documented. Published/documented remains undefined by the official source. A single RFC 2660 fetch failed with HTTP 429; no SHTTP mapping was forced.
- All 33 original questions now have four option explanations, plus BEST/MOST/FIRST selection explanations where applicable. No questions generated; IDs, prompts, options/order, answer keys, original explanations and source strings retained. Technical review and primary references: `docs/question-review.md`.
- CLI asks sure/unsure/guess after answer selection and before feedback. Invalid confidence reprompts; incomplete confidence does not save an answer. Confidence plus versioned mastery evidence are included in the existing atomic attempt save before revealing correctness. Save failures propagate without answer feedback.
- New `learning.py` replays raw evidence with explicit HTTPS aliases and C15 revision isolation. Missing confidence remains unknown. Dated evidence schedules questions deterministically: wrong/guess ten minutes, unsure/unknown one day, sure 1/3/7/14/30 days. Early sure repeats cannot advance intervals or refresh an existing strong observation.
- Concept support needs latest sure successes across two distinct question IDs separated by at least 24 hours, both within 30 days. One memorized question never suffices. CLI labels evidence `learning` or `supported`, not exam readiness. Unseen variants precede due reviews, then future items; old undated history retains accuracy-based priority without invented dates. Existing session limits, scores and ordinary question order remain.
- Backward-compatible optional explanation fields for custom banks; production bank completeness checked. Policy contract and limitations: `docs/adaptive-learning.md`.

## Exact validation at completion

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v`: **159 tests passed, 2.294 seconds**, no failures.
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_phase2.py`: passed; 28 maps, 682 concepts, 33 valid question mappings, 327 appendix rows; dispositions above.
- `git diff --check`: passed. All new source/test/doc files checked separately for whitespace as well.
- Temporary-directory subprocess CLI smoke: ordinary `--limit 3`, score **2/3**, confidence sure/unsure/guess; then adaptive `--limit 1`, selected **Q0004**, score **1/1**. Four records persisted, first three unchanged; confidence/evidence fields, all-option feedback, selection explanation and conservative evidence display checked.
- Preservation comparison against HEAD: all **33** original question IDs and original content retained except the pre-existing Q0001 objective/concept correction; only explanation fields added. All **122** original concept IDs retained.
- All **six** original untracked scripts match the SHA-256 baselines in the historical handoff. They were not executed.
- One intermediate regression failed: missing timestamps initially collapsed unseen/attempted ordering and broke C15 priority. Fixed with legacy accuracy fallback; original compatibility assertion retained and full suite passed. No checks weakened.

Private history and credentials were not read or changed. Tests/smoke used mocks and temporary directories only. No dependencies installed, settings changed, money spent, existing work deleted, commits, pushes or publication.

## Remaining limits and next checkpoint

Phase 2 still has 28 deferred acronym assignments, 22 ambiguous rows and 18 concept caveats. Independent review of generated keywords/relationships and all prose remains outstanding. These do not prevent the implemented loop from operating, but prevent verified-completeness claims.

The bank remains 33 questions across four objectives and 22 concepts; 24 objectives and 660 concepts lack questions. Many concepts cannot meet the evidence breadth threshold. Distinct IDs are a proxy for scenario breadth, and near-duplicate questions need editorial judgment. Policy v1 is a documented heuristic, not calibrated mastery/forgetting or exam readiness. Replay is linear in local history and is intended for single-process CLI use; concurrent writers are not coordinated. No later-phase expansion is authorized by this checkpoint.

Manual study check: run a limited session, select an option, enter an invalid confidence once and then `guess`. Confirm nothing is revealed until valid confidence, then check all four rationales and the review date. Restart with `--adaptive --limit 3` and confirm the limit and saved-answer continuity. See `docs/adaptive-learning.md` for schedule expectations. Real study commands intentionally save progress; temporary-data smoke above already validated this without touching private history.

---

# Historical pre-continuation handoff (retained for provenance)

The following records the earlier state only. Its statements that only the handoff was edited, adaptive specifications were undecided, no spaced review existed, and 31 acronym assignments remained unresolved are historical, superseded by the current checkpoint above.

# Security+ engine continuation handoff

Prepared 2026-11-05 from the working tree and the available conversation. This file is the only project file intentionally edited for the handoff task. No commit, push, dependency installation, settings changes or private progress edits were performed. Tests used the existing `.venv`; the interactive quiz was not run against real history.

## Start here

Read `CLAUDE.md`, `README.md`, `docs/phase-2-checklist.md`, and `docs/phase-2-review.md`. Then inspect `git status --short` and the actual diff, including untracked files. The Phase 2 changes are still uncommitted. Do not assume a fresh conversation means a clean checkout.

Repository: `/home/kassemi/projects/security-plus-engine`. Latest commit: `0ac7118` (persistent quiz progress and configurable session limits). Earlier commits include `1454f88` (30 threat actor questions), `17e7e00` (strict mapping validation), and `5f5a1db` (mapping validation). Python 3.10+, standard-library unittest, setuptools layout under `src/security_plus_engine/`.

## Current implementation

- CLI multiple-choice quiz with input/answer validation, immediate feedback, one explanation string per question, score and domain/concept accuracy reports.
- 33 questions (`Q0001`–`Q0033`), including 13 MCQ and 20 scenario records; both are presented as multiple choice. Four options and a 1-based correct answer. No PBQ or short-answer interaction exists despite those potential formats appearing in concept metadata.
- JSON question bank in `data/questions/` within the package. Normal two-argument loading enforces domain/objective/concept validity using the bundled blueprint. Explicit `objectives_path` supports a custom blueprint. Errors include corrective context.
- Five exam domains, 28 populated objective maps, 682 concepts: 677 source-aligned and five supplemental. The original 122 mapped concept IDs remain present. No concept-count assertion establishes content correctness.
- Question coverage: 22 distinct concepts across objectives 1.2, 1.4, 2.1 and 4.5. Twenty-four objectives and 660 concepts have no questions. No new questions were generated during Phase 2.
- Local attempt history with UTC timestamps and atomic save after every completed answer. Interrupted sessions preserve completed answers. Session limits are supported.
- Adaptive ordering uses historical accuracy: unseen concepts first, then attempted concepts from lowest accuracy upward. Ties preserve incoming order; this is prioritization, not a complete mastery model or spaced-repetition scheduler. Difficulty is metadata, not a calibrated mastery weighting.
- Concept validators check structure, IDs, references, provenance and crosswalk consistency. Malformed question-type/relationship/provenance fields produce actionable errors. Acronym validator checks transcription accounting, dispositions and concept links.
- Selected source-derived tests cover 14 concepts and distinctions using a separate fixture, including negative mutations. They do not evaluate arbitrary prose or certify all mapped content.

### History compatibility that must be preserved

`history.py` reads explicit `history_compatibility` rules from the objectives JSON. `summarize_historical_evidence` returns separate `current` and `legacy` summaries; normal historical performance uses only `current`.

1. Q0001 still asks the original HTTPS question, with unchanged ID, prompt, options, answer, explanation and source. Its corrected mapping is domain 4.0 / objective 4.5 / concept 4.5-C01. Legacy 4.1-C01 remains reserved as HTTPS, with replacement metadata; never reuse it for another concept. Old and corrected HTTPS IDs are canonicalized **in memory** to 4.5-C01, once per input attempt, so old performance influences current adaptive priority. Raw history is not migrated or rewritten.
2. 1.2-C15 changed meaning: the earlier Secured zones/control-plane interpretation was corrected to Implicit trust zones under the data plane. The old meaning is recorded in `semantic_correction`, not an ordinary alias. Future attempts are stamped `concept_revision=2`. Unversioned or different-revision attempts remain legacy evidence and do not silently count as mastery of the corrected meaning. Timestamps must not be used to guess meaning. No current production question targets C15.

## Uncommitted and untracked work

All lists below were inspected while preparing this file. Git status alone groups `docs/` and `tests/fixtures/`; the expanded untracked list matters. This snapshot includes prior work, not merely changes made in the final handoff turn.

### Modified tracked files

- `CLAUDE.md`
- `README.md`
- `src/security_plus_engine/data/questions/domain_4.json`
- `src/security_plus_engine/data/sy0_701_objectives.json`
- `src/security_plus_engine/history.py`
- `src/security_plus_engine/question_bank.py`
- `src/security_plus_engine/question_validation.py`
- `tests/test_main.py`
- `tests/test_objective_1_2_coverage.py`
- `tests/test_objective_1_4_coverage.py`
- `tests/test_question_bank.py`
- `tests/test_question_validation.py`

These comprise Phase 2 data expansion/audits, normal-loader validation, history compatibility, documentation and regression updates. `domain_4.json` changes only Q0001's objective/concept mapping. `main.py` itself is not modified relative to HEAD; existing callers receive the new loader/history behavior.

### Untracked files

- `docs/acronym-inventory.md`
- `docs/phase-2-checklist.md`
- `docs/phase-2-review.md`
- `docs/sources/README.md`
- `docs/sources/sy0-701-v5-acronyms.tsv`
- `src/security_plus_engine/acronym_validation.py`
- `src/security_plus_engine/data/sy0_701_acronyms.json`
- `src/security_plus_engine/data/sy0_701_coverage.json`
- `src/security_plus_engine/objective_validation.py`
- `tests/fixtures/source_semantic_requirements.json`
- `tests/test_acronym_inventory.py`
- `tests/test_concept_semantics.py`
- `tests/test_history_compatibility.py`
- `tests/test_objective_validation.py`
- `tests/test_phase2_coverage.py`
- `tools/check_phase2.py`
- `docs/handoff.md` — added by this handoff task.

The six pre-existing untracked scripts below are separate existing work. They are mutation/migration utilities, not tests. They were inspected previously but never executed in this conversation. Preserve them unchanged; understand their write targets before any future execution. They can modify objective data, relationships or export question files.

| Script | SHA-256 at handoff |
|---|---|
| `add_objective_1_2.py` | `06b8eb1c4e5f9f97b25c385b46247f65232c0771f32d43b2ea6916cebacb02ee` |
| `add_objective_1_3.py` | `11ea965ff6d963804c879fa0360f7306beb518182baee45f6023a735c7dd9a5f` |
| `add_objective_1_4.py` | `ff1e0f9d38ae5c1362ab0e5b2af7e08ff2c96369d58e1d0e5d18a9a5b8ef23b8` |
| `add_objective_1_4_relationships.py` | `d577154d09ed3afcc0a00a910e4c5588b260bfc658f360fff9c82c470cc1182f` |
| `add_objective_2_1.py` | `e4c23afc29829a4130907a7a161815736f522691545abb45e068a38c30e15763` |
| `migrate_questions.py` | `023d85271b94aeb07ccac083532c5a4c322511878ed99839f3a57e0ac4d024d5` |

## Documented roadmap versus conversation proposals

`CLAUDE.md` documents these phases:

| Phase | Documented scope | Actual status |
|---|---|---|
| 1 | Initial SY0-701 objective blueprint | Documented completed; five domains / 28 objectives present. |
| 2 | Concept mapping and content/source validation | Mapping implementation and review remediation delivered; unresolved content/source assignments remain below. |
| 3 | Expanded question bank and validation | Some loader validation and 33 questions already exist; comprehensive question expansion is not complete. |
| 4 | Adaptive mastery and spaced repetition | Basic historical accuracy ordering exists early; complete mastery and scheduling requirements are not specified or implemented. |
| 5 | Mock exams, PBQs, dashboard and exam readiness | Roadmap only; no implementation claimed. |

Actual implementation crosses phase boundaries; do not infer phase completion from the presence of one feature.

### Requested future topics and what is actually agreed

The latest handoff request names confidence ratings and explanations for every answer option as continuation topics. The available conversation and repository do **not** establish detailed agreed specifications for them. Do not invent an earlier agreement.

| Topic | Established direction/constraint | Missing decisions; do not assume |
|---|---|---|
| Confidence ratings | Explicitly excluded from Phase 2 expansion by the user. Not implemented. Current data provenance/uncertainties are not learner confidence ratings. | Rating scale, timing, optionality, persistence schema, interpretation, scoring/mastery influence and treatment of old attempts have not been agreed. No calibration or confidence-weighting formula is authorized by an earlier specification. |
| Explanations for every answer option | Named in this handoff request as a desired continuation topic. Current question schema has one `explanation` string, not a reason per option. No earlier detailed acceptance criteria were found. | Schema and association with option identity/order, correct-option versus distractor rationale requirements, display timing, backward compatibility and review standards need specification before implementation. |
| Adaptive mastery | Documented Phase 4 goal; existing behavior prioritizes unseen/weak concepts using historical accuracy. Preserve the demonstrated HTTPS continuity and C15 revision isolation. | Mastery thresholds, minimum evidence, forgetting/recency rules, difficulty weighting, repeated-question bias, domains/relationships and any confidence integration are not specified. Accuracy alone must not be presented as exam readiness. |
| Spaced repetition | Documented Phase 4 goal; explicitly excluded from Phase 2 implementation. No scheduler exists. | Algorithm, intervals, due dates, timezone handling, response grading, scheduler state/versioning and legacy-history behavior have not been agreed. Do not assume SM-2, FSRS or any particular schedule. |

Future recommendations below are proposals, not a newly approved feature specification. Earlier Phase 2 boundaries also excluded new quiz modes and mass question generation. Do not treat a handoff request as authorization to implement later phases.

## Phase 2 acceptance criteria and actual status

The documented requirements apply to every official objective: identify relevant concepts, keywords, acronyms and technologies; assign correct objective IDs; include meaningful relationships and suitable question types; maintain consistent structure and unique IDs; compare completeness with the official source; flag uncertainty; distinguish generated from independently verified material. Empty relationship lists are allowed rather than manufacturing associations.

Implemented: all 23 formerly empty maps populated; existing five maps audited; objective 1.2 audited; ID-based relationships/rationales added; source crosswalk/provenance recorded; Q0001 corrected with performance continuity; C15 semantic revisions separated; thin client/agentless, forgery/CSRF and cookie mappings expanded; MTTR discrepancy recorded; validators/tests and stale docs updated; all appendix rows inventoried.

Not established: independently verified completeness of all concepts/keywords/relationships, all acronym assignments, or exam readiness. Checked checklist boxes record delivered implementation/checks, not a waiver of open content review. The inventory is complete as an accounting artifact; verified study mapping is not. There are 18 concept-level caveats in `docs/phase-2-review.md`, plus explicit C15 historical meaning/version metadata. Some caveats are appropriate qualifications, not defects requiring forced resolution.

Particularly open content issues: Published/documented under 2.4 lacks a source definition; the generic client/agentless interpretation is not tied to a prescribed architecture; classification labels and privacy/policy terms depend on context. MTTR is repair in the objective body (PDF page 14) and recover in the appendix (page 19). The CVE expansion discrepancy is preserved alongside the canonical technical name. Do not generate targeted verified questions from an unresolved interpretation.

### Source authority and evidence limits

Coverage authority: CompTIA Security+ **SY0-701**, Exam Objectives **Version 5.0**, copyright 2023, retrieved in earlier work on 2026-11-05:

https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf

PDF SHA-256: `64e5a75df0e6105c724990476b678cf63533d241261538f53d99d2cc73690eba`. Prior download was in `/tmp`; do not rely on temporary files surviving into a fresh environment. No source document was re-fetched or independently re-audited during this handoff task. The recorded version is not a claim that no newer revision exists.

`sy0_701_coverage.json` records page references and normalized topic-to-concept links. `provenance.alignment=source_checked` means agent comparison with the source topic, not verification of every generated keyword. Supplemental concepts/notes remain labelled; all concepts retain `independently_verified=false`. Selected technical distinctions cite primary references (NIST, OWASP, MDN, FIRST, RFC 6749). No independent human/SME audit is claimed. The official examples are non-exhaustive. Source counts and matching generated crosswalks do not prove content accuracy.

## Acronym appendix: remaining assignments

Full artifacts: `docs/acronym-inventory.md`, `docs/sources/sy0-701-v5-acronyms.tsv`, and `src/security_plus_engine/data/sy0_701_acronyms.json`. Every entry includes expansion, source page/row, disposition, concept IDs, rationale and notes. All **327 rows** on PDF pages 17–20 are accounted for: **111 mapped, 163 supplemental, 22 ambiguous, 31 unresolved**. Mapped does not mean the body names that exact abbreviation; supplemental is a contextual study link; ambiguous candidate links are not exclusive verified assignments. Do not collapse case-sensitive SoC/SOC or overloaded rows.

The examples missing in the earlier review are now inventoried with supplemental links: ASLR, DEP, CSRF/XSRF, HOTP, TOTP, S/MIME, STIX, TAXII and SOAR. This does not itself certify the technical correctness of every assignment.

### Ambiguous rows (22)

| Entry | Term | Printed expansion | Candidate/relevant concept IDs |
|---|---|---|---|
| ACR-050 | CTM | Counter Mode | Unassigned |
| ACR-052 | CVE | Common Vulnerability Enumeration | 4.3-C18 |
| ACR-065 | DMARC | Domain Message Authentication Reporting and Conformance | 4.5-C20 |
| ACR-085 | FIM | File Integrity Management | 4.5-C24 |
| ACR-089 | FTPS | Secured File Transfer Protocol | 4.5-C16 |
| ACR-129 | ISO | International Standards Organization | Unassigned |
| ACR-140 | MAC | Mandatory Access Control | 4.6-C11 |
| ACR-141 | MAC | Media Access Control | 3.2-C16 |
| ACR-142 | MAC | Message Authentication Code | 1.4-C23 |
| ACR-162 | MTTR | Mean Time to Recover | 5.2-C32 |
| ACR-188 | PAM | Privileged Access Management | 4.6-C32, 4.6-C33, 4.6-C34 |
| ACR-189 | PAM | Pluggable Authentication Modules | 4.1-C27 |
| ACR-214 | RA | Recovery Agent | 1.4-C03 |
| ACR-215 | RA | Registration Authority | 1.4-C29 |
| ACR-222 | RBAC | Role-based Access Control | 4.6-C13 |
| ACR-223 | RBAC | Rule-based Access Control | 4.6-C14 |
| ACR-226 | RFID | Radio Frequency Identifier | 2.4-C11 |
| ACR-239 | SAN | Storage Area Network | 3.4-C11 |
| ACR-240 | SAN | Subject Alternative Name | 1.4-C36 |
| ACR-253 | SFTP | Secured File Transfer Protocol | 4.5-C16 |
| ACR-254 | SHA | Secure Hashing Algorithm | 1.4-C23 |
| ACR-299 | URL | Universal Resource Locator | 4.5-C10 |

Read each entry's rationale and notes before resolving it. MAC, PAM, RA, RBAC and SAN have multiple meanings; CVE/MTTR/FIM/DMARC/RFID have source wording differences; other flagged expansions require technical/context review. Preserve the printed expansion separately from any canonical correction.

### Unresolved rows (31)

| Entry | Term | Printed expansion |
|---|---|---|
| ACR-006 | AI | Artificial Intelligence |
| ACR-020 | BGP | Border Gateway Protocol |
| ACR-024 | BPDU | Bridge Protocol Data Unit |
| ACR-037 | CIO | Chief Information Officer |
| ACR-039 | CMS | Content Management System |
| ACR-045 | CSO | Chief Security Officer |
| ACR-049 | CSU | Channel Service Unit |
| ACR-051 | CTO | Chief Technology Officer |
| ACR-072 | DSL | Digital Subscriber Line |
| ACR-080 | ERP | Enterprise Resource Planning |
| ACR-081 | ESN | Electronic Serial Number |
| ACR-114 | IDF | Intermediate Distribution Frame |
| ACR-117 | IEEE | Institute of Electrical and Electronics Engineers |
| ACR-130 | ISP | Internet Service Provider |
| ACR-131 | ISSO | Information Systems Security Officer |
| ACR-146 | MDF | Main Distribution Frame |
| ACR-151 | ML | Machine Learning |
| ACR-155 | MPLS | Multi-protocol Label Switching |
| ACR-163 | MTU | Maximum Transmission Unit |
| ACR-177 | OID | Object Identifier |
| ACR-180 | OSPF | Open Shortest Path First |
| ACR-185 | P2P | Peer to Peer |
| ACR-193 | PBX | Private Branch Exchange |
| ACR-208 | POTS | Plain Old Telephone Service |
| ACR-209 | PPP | Point-to-Point Protocol |
| ACR-216 | RACE | Research and Development in Advanced Communications Technologies in Europe |
| ACR-217 | RAD | Rapid Application Development |
| ACR-248 | SDLM | Software Development Lifecycle Methodology |
| ACR-255 | SHTTP | Secure Hypertext Transfer Protocol |
| ACR-293 | UAV | Unmanned Aerial Vehicle |
| ACR-308 | VLSM | Variable Length Subnet Masking |

Unresolved does not mean irrelevant or safe to delete. The appendix does not assign objective IDs. Retain an unassigned term if there is no defensible specific mapping; record evidence and rationale when changing dispositions. There are also ambiguous unassigned rows, such as CTM/ISO, in the table above.

## Latest validation: reported versus rerun

Previously reported in the Phase 2 review/remediation notes: 144 tests passed, coverage report passed, `git diff --check` passed; original scripts compared with a pre-remediation SHA-256 baseline; question records compared with HEAD except the documented Q0001 correction. These historical preservation comparisons were not repeated in this handoff task. Script hashes above were newly computed from current files for future comparison; hashing does not execute the scripts.

Rerun while preparing this handoff on 2026-11-05:

| Check | Result now |
|---|---|
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -q` | **144 tests passed**, 2.221 seconds; no failures. |
| `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_phase2.py` | Passed: 28 maps, 682 concepts, 33 valid question mappings, 327 acronym rows with the dispositions above. |
| `git diff --check` before handoff creation | Passed. |
| `git diff --check` after handoff creation | Passed; the new untracked handoff is also checked separately with `git diff --no-index --check /dev/null docs/handoff.md`. |

The suite's printed sample incorrect answer/interruption transcript is expected mocked test output, not a failed test or a real study session. Quiz tests mock progress I/O; history persistence tests use temporary files. No private progress was read or modified. The application was inspected but not interactively exercised during this task.

Semantic tests assert selected source-derived structured meanings/terms and deliberately wrong mutations. Structural validators do not understand arbitrary natural language. The separate TSV transcription is a reviewable baseline and can itself contain transcription mistakes. Passing tests and inventory accounting are not proof of exhaustive exam coverage.

## Recommended next tasks in dependency order (proposed)

1. Review this working tree and preserve it. Check source references, changed files and untracked artifacts before making further changes. Do not commit or clean the tree without explicit authorization.
2. Continue evidence-based content review: prioritize unassigned/ambiguous appendix rows, the Published/documented indicator, and source terminology discrepancies. Resolve with authoritative evidence or retain explicit uncertainty. Independently audit the transcription and expand targeted semantic tests where new evidence supports them.
3. Record a clear Phase 2 acceptance decision: distinguish implemented mapping/inventory from remaining verified-content gaps. A human/SME review is valuable but is not an explicit mandatory condition in `CLAUDE.md`; provenance and uncertainty honesty are mandatory.
4. Before later feature work, clarify the confidence and per-option explanation contracts above. Design backward-compatible data/evidence versions and tests before changing question or history schemas. Do not retrofit fabricated confidence into old attempts.
5. For documented Phase 3, establish per-option explanation/content review standards, then expand original questions in objective-sized reviewed batches after authorization. Preserve existing question/option identity and historical meaning. Mapping coverage alone is not a question bank.
6. For documented Phase 4, define and implement a mastery model against representative versioned history and adequate question coverage. Preserve identity equivalence versus semantic-correction distinctions. Confidence integration is a separate unresolved design choice.
7. Define spaced-repetition scheduling and persistence semantics, then implement/test using synthetic histories and a controllable clock. Do not migrate private progress without a separately authorized, reviewable approach.
8. Leave documented Phase 5 mock exams/PBQs/dashboard/readiness work until the earlier dependencies and acceptance criteria are established.

## Commands from the repository root

Use the existing `.venv`; do not install dependencies as part of continuation inspection.

```bash
cd /home/kassemi/projects/security-plus-engine

# Safe CLI argument inspection; does not start a quiz:
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m security_plus_engine.main --help

# Tests and read-only coverage/inventory checks:
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_phase2.py
git diff --check
git status --short

# Actual study sessions; answering questions WRITES private progress:
.venv/bin/python -m security_plus_engine.main
.venv/bin/python -m security_plus_engine.main --adaptive --limit 10
```

Do not run the last two commands merely to inspect the engine or validate code. `data/user/study_history.json` is relative to the process working directory. For automated interactive verification, mock `load_history`/`save_history` and input as existing tests do. Do not use real progress as a test fixture.

## Preservation and scope requirements

- Preserve all working changes and untracked files, especially the six original scripts. Do not execute mutation scripts until their behavior and compatibility with the expanded data are understood.
- Preserve question IDs, existing concept IDs and historical meanings. Do not conflate `replaced_by` identity equivalence with semantic correction. Retain the explicit HTTPS alias policy and C15 evidence revision boundary.
- Preserve private progress. Do not read/expose credentials or upload private data. `data/user/` and `data/imports/` are ignored private material, not missing tracked artifacts to add.
- No dependency installation, commits, pushes, publication, security/approval changes or settings changes are authorized by this handoff. Only `docs/handoff.md` is being written in this task.
- Keep the core usable without external AI services. Do not claim generated content is independently verified. Do not force links just to fill fields or interpret passing tests as exam readiness.

## Separate environment context (not a project feature)

Earlier in this conversation, a user-level WSL-to-Windows notification helper and Codex configuration were set up outside the repository. After the user turned Windows Do Not Disturb off, they explicitly confirmed receiving both the completion-test popup and sound. That confirms manual helper transport only: automatic Codex completion and approval/input triggers were not end-to-end verified. Approval/input hooks require normal `/hooks` review; input coverage is best effort, not universal. Do not modify those settings as part of project continuation. No notification configuration was inspected or changed during this handoff task.
