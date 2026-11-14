# Resume checkpoint — final completion/verification run (2026-11-08) — STATUS: COMPLETE, awaiting owner

A new session should NOT restart this run. Read `final-report.md` (single source of truth), then act only on the
owner's approvals or on `remaining-work.md`.

## End state (measured at the end of the run)
- HEAD `e2a0ca0` (unchanged), 313 `git status` entries, nothing committed or pushed.
- Learner files unchanged: `progress.json` `5bc5c31d…57ec`, `study_history.json` `aa06d385…750a` (gitignored).
- Bank: 2,968 assessment MCQs (2,935 independently AI-reviewed, 33 legacy unrecorded), 722 knowledge checks,
  77 PBQs. Easy/medium/hard concept coverage 703/711/305 of 718. Acronyms 327/327 meet the gate.
- Tests: core 857 OK (35 skipped), web 50 OK, canary run clean (`test-evidence.md`).
- Mastery v2 `preview_inactive`. No open critical/high/medium defects (`defect-register.md`).

## Milestones (all done)
- [x] F0 baseline · [x] F1 PBQ-0042 · [x] F2 F-D01..05 · [x] F3 PBQ batches f1–f3 (+ reworks) · [x] F4 advanced
  D1/D2/D5 · [x] F5 learner scenario tests · [x] F6 independent reviews (content, code/security, web)
  · [x] F7 fixes (CS-01..09, LT-01/02, WA-01..03/05/06, F-D06/07, FV-03, CA content revisions) + independent fix
  verification · [x] F8 deliverables.
- [x] A1 acceptance matrix (`tools/acceptance_matrix.py` → `acceptance-coverage.{md,json}`) · [x] A2 difficulty
  (307 reviewed relabels + 345 easy items) · [x] A3 bidirectional/edge learner tests · [x] A4 generation safeguards
  verified/documented (+ F-D07) · [x] A5 consolidated report.

## Pipeline for any future content (unchanged)
Brief `final-run/drafter-brief.md` → staged file → `tools/new_items.py check` / `tools/new_pbqs.py check` →
independent read-only review → `install` → `tools/regenerate_reports.sh` + `tools/acceptance_matrix.py` → full suites
from a temp cwd with `-t <repo>`. Live-item edits: `tools/apply_revisions.py`; difficulty: `tools/relabel_difficulty.py`.

## Do not
Commit/push without approval; touch `data/user/`; activate mastery v2; re-run `tools/pbq_source_*.py`;
reuse PBQ-0052/0053/0056; reuse question IDs left out this run (Q3325, Q3335, Q3348, Q3403, Q3421, Q3460, Q3484,
Q3501, Q3783 and the unused tails of each range) without checking the manifests.

---
# Acceptance & pilot-preparation run (started 2026-11-08 12:24 EST) — COMPLETE (awaiting owner approvals; see final-report.md)
Baseline re-measured: HEAD e2a0ca0, 313 status entries, learner hashes unchanged (5bc5c31d…, aa06d385…).
Corrected: 15 concepts lack a reviewed easy item (previous report said 6 — it counted unreviewed items; 10 of the 15
have only unreviewed legacy easy items), 7 lack a reviewed medium item (4.6-C34, 4.7-C18, 4.8-C08, 5.2-C10/12/13/17).
Work split (one writer per file set; reviewers read-only):
- [x] W-A engine: policy v2 (≥2 distinct reviewed items), retired-item support, FV-01, FV-02, scenarios incl. subprocess restart
- [x] W-F: PBQ grader robustness (PS-01..03), RULE_TABLE_OVERPERMISSIVE_CAP 0.5 (PS-04..18), policy v3 (foundational implied), hold-trap test
- [x] W-B 14 gap items installed (Q3830–Q3843); W-B2 18 advanced D4 installed (Q3860–Q3878 minus Q3863)
- [x] W-C 32 legacy items reviewed + revised (Q0002 not; retirement rolled back — revisions-rollback.json)
- [x] Revisions acceptance-r1: Q3860 wording, Q3283, Q1320; Q2285/Q2341 retired (replacements Q3834/Q3838)
- [x] Acronyms: SAN sense split (ACR-239 false "meets" found), MAC/PAM remaps; SAN lesson patch (3.4-C10/C21) + Q3890/Q3891
- [x] Audits: high-risk MCQ (0 crit/high, 2 med fixed), PBQ scoring (2 high + 7 med fixed), acronym semantics
- [x] Playwright 1.64.1 + Chromium 156 installed (user-authorised); libs nss3/nspr4/asound2 extracted without root to ~/.cache/spe-browser-libs
- [x] Browser E2E suite (tests_e2e/, tools/run_e2e.sh, browser-test-report.md): 19/19 OK on the final state (coordinator rerun 20:32–20:34 UTC)
- [x] Independent review of acceptance changes → AC-01..05 fixed (policy v4, reachability) → web UI batch BR-01..05
- [x] Final suites on final state: core 943 OK (44 skips), web 61 OK, browser 19 OK; learner hashes identical
- [x] Independent review of AC + UI fix batches → FR-01 fixed (fresh-evidence rule); final suites core 943 / web 61 / browser 19 OK; reports written
- [ ] pilot protocol, exam-readiness protocol, gates A–P, final docs

---
# Mastery-repair phase (release blocker, started 2026-11-08 ~16:30 EST) — IN PROGRESS. PILOT NOT TO START.
Design: `docs/completion/mastery-repair/design.md`. Root causes measured: level mapping from difficulty×type labels
(understanding 50/718), 41 thin concepts.
- [x] Evidence levels: 10 chunks classified; blind IRR on 390 items (76% exact, 99.7% within one, kappa 0.67);
      c03 redone (lower of two ratings used for all c03); lower-of-two for sampled disagreements →
      STAGED `mastery-repair/evidence_levels.staged.json` (install into src data after W-I finishes)
- [x] advanced_applicable: two blind reviews (82%, kappa 0.56) + adjudication of 127 → 160/718 concepts
- [x] Gap before content: 1,227 items (understanding 590, application 447, advanced 190) — `gap-before-content.json`
- [x] Understanding batches u01–u10 installed: 548 items (reviewer evidence levels via tools/mr_install.py → evidence_levels.staged.json; coordinator edits logged in mastery-repair/coordinator-edits.json)
- [ ] Round 2 (plan-round2.json): application a01–a08 (Q5000–Q5799, 447), advanced h01–h04 (Q6000–Q6399, 190), understanding rework r01 (Q5900+, 42) — drafting; review with mastery-repair/reviewer-brief.md; install with tools/mr_install.py
- [ ] Install evidence_levels.staged.json into src/security_plus_engine/data/evidence_levels.json once W-I lands policy v5
- [ ] Q1194 contradicts Q4156 (u02 reviewer) — reviewed rewording needed
- [ ] Readiness fixes RM-01..12 queued to W-I
- [ ] W-I engine policy v5 (evidence levels, PBQ evidence, intended levels) — `mastery-repair/engine-notes.md`
- [ ] Readiness audit `mastery-repair/review-readiness.md` → fixes
- [ ] Gap analysis per concept × intended level → content batches → review → install
- [ ] Independent final audit; core/web/browser suites; final report
- [x] Round 2 installed (a01–a08, h01–h04, r01); W-I policy v5 + RM-01..12 landed (engine-notes.md, test_readiness_rm.py)
- [x] Gap after round 2: 604/718 complete; remaining app 46, adv 89, und 1 → round 3 (plan-round3.json: a09, h05, h06, r02) drafting
- [x] CRITICAL content defect found and fixed: Q1194 key taught re-checking fixes TOCTOU (reviewed revision mastery-repair/revisions-q1194.json)
- [ ] Bank-wide contradiction audit per domain → mastery-repair/contradictions-d1..d5.json (running) → fix findings via reviewed revisions
- [ ] After round 3: install evidence_levels.staged.json → src/security_plus_engine/data/evidence_levels.json; regenerate; fix count-dependent tests
- [x] Contradiction audits complete (d1, d2, d3, d5, d4a/b/c-full): 0 further wrong keys; 1 high (Q5212), 7 medium, ~23 low
- [ ] revisions-contradictions.json drafting (resumed after usage-limit stop) → review → apply
- [ ] Round 3 drafters a09/r02, h05, h06 resumed after usage-limit stop
- [ ] CODEX AUDIT (user-provided, release blockers): ledger `mastery-repair/codex-ledger.md`; W-J engine worker on CX-1,2,3,4,6,7;
      PBQ subitem mapping drafters → `mastery-repair/pbq-subitems-1..3.json` (brief `pbq-subitem-brief.md`) → review → install into pbq_subskills.json
- [x] revisions-contradictions (32) applied; consistency batch 2 (6 items + 16 lesson edits; scheme: private=personal data) applied
- [x] Round 3 installed: a09/r02 (43), h06 (40), h05 (33; Q6432 options reordered for key-position cue — coordinator-edits.json). Gap after round 3: 700/718 complete
- [x] PBQ subitem mappings reviewed → `mastery-repair/pbq-subitems.reviewed.json` (77 PBQs, 1,862 subitems, 5 corrections) — install after W-J defines loader
- [ ] Round 4 (plan-round4.json, 18 concepts, 40 candidates, IDs Q6600+) drafting → reviewer keeps best `count` per concept
- [ ] W-J (Codex CX-1/2/3/4/6/7) running
- [ ] Open lows: 3.3 diagram text/alt still "personal/internal"; 3.3-C07 examples[2]
- [x] Round 4 installed (21). STATIC COVERAGE COMPLETE: 718/718 concepts have >= 2 reviewed items for every intended level
      (understanding, application for all; advanced for the 160 advanced_applicable). Bank 4,229 assessments; 4,226 with reviewer evidence levels.
- [ ] Waiting on W-J (Codex CX-1/2/3/4/6/7); then install evidence_levels + PBQ subitems, engine-computed reachability (no fallback), independent review, full suites, final report
- [x] W-J Codex fixes (policy v6, pbq_subitems, content_revisions, exposure ledger, shared level accessor); installed data/evidence_levels.json + data/pbq_subitems.json; engine reachability 718/718, 0 fallback
- [x] Independent verification review-codex-fixes.md: CX-1/3/4/6/7 verified, CX-2 partial → fixed by W-K (web exposure); content_revisions overrides (7) applied; ledger updated
- [x] W-K: 14 failures triaged (fixtures by reviewed level; no engine defects); acronym gate on reviewed levels → DoS, ECDSA installed; TOU/OVAL redraft (acr4) running
- [x] Q2040 + 3.3-C11 lesson example fixed (reviewed)
- [ ] W-L attainability simulation (all 28 objectives, real engine) → mastery-repair/attainability.md; reviewer noted improving learner ended with 0 demonstrated
- [ ] Then: final independent audit, full core/web/browser, final evidence report (codex-ledger + 718 before/after)
- [x] TOU/OVAL installed → acronyms 327/327 meet on reviewed levels
- [x] W-L attainability: real-engine simulation, all 28 objectives, 2 learner types → 4,628/4,628 intended dimensions reached (after _rescue_guard fix of a structural trap; no threshold relaxed). Core 1025 OK, web 61 OK, browser 19 OK
- [ ] Final independent release audit (mastery-repair/final-audit.md) running → then coordinator full-suite run + final evidence report

---
# QUEUED (user, 2026-11-09): seven learning/testing modes + real Codex CLI audit loop — start ONLY after FA-02..FA-05 are integrated and suites pass
Phase 1 finish FA repairs + full attainability sim · Phase 2 implement/expose 7 modes in web UI (1 sequential objective learning 1.1→5.6 with
F→U→A→Adv progression + remediation; 2 per-objective tests; 3 per-domain tests; 4 mixed practice balanced/exam-weighted; 5 adaptive mastery;
6 full mock 90 q / 90 min with PBQs, flag/review, no answer reveal, resumable, no readiness inflation; 7 custom quiz) reusing existing code ·
Phase 3 tests per mode incl. real-browser · Phase 4 invoke installed Codex CLI read-only (record actual invocation; if unavailable, document
blocker — a Claude subagent is NOT a substitute) · Phase 5 up to 5 Codex review→repair cycles · Phase 6 durable final report with verdict
READY / CONDITIONALLY READY / NOT READY. No destructive git, no learner-data changes, no paid APIs, no features beyond the 7 modes.

# QUEUED #2 (user, 2026-11-09): post-release follow-up — start ONLY after QUEUED #1 (seven modes + Codex loop) finishes with release-blocking defects resolved
Strict order, each with its own gate: (2) personalized daily study planner (exam-domain weights, objective progress, weak concepts, overdue
reviews, available study time, exam date 2027-01-11; reuse adaptive engine) · (3) selective PBQ interactivity audit/improvements of the 77 PBQs
(only where educationally necessary; preserve scoring integrity; don't expand bank) · external benchmarking log (user records Dion/CertMaster/
Sybex etc. scores; domain comparison vs internal estimates; no copied questions; no readiness claims before results) · (4) real Codex CLI audit,
≤ 3 cycles for this phase · (5) UAT prep: automated laptop/mobile browser + persistence + navigation + mock tests, short manual acceptance
checklist, launch docs; never claim human acceptance · (6) final evidence-backed handoff. Stop on blockers; don't delay the user's ability to
study; no deployment, purchases, destructive git; minimal, practical scope.
- [x] W-M FA-02..05 (policy v7) → Codex CLI cycle 0 (real) FAIL: CDX0-02/05/06/07/08 → W-N centralising evidence eligibility (running). Seven-mode work NOT started (Phase 1 gate). Spec ready: docs/completion/modes/spec.md
- [x] W-N rounds 1–6 + actual Codex CLI cycles 1–6: cycle 6 (2026-11-09 04:53) PASS — CDX5-01 verified fixed, no new findings; W-N final suites core 1082 OK (46 skip), web 61 OK (1 skip), browser 19 OK, attainability 2314/2314 strong, 2304/2314 improving; data/user unchanged. CX-8/CX-9 remain OPEN limitations (not code). **QUEUED #1 Phase 1 gate CLEARED.**
- [ ] QUEUED #1 Phase 2–3: W-O implementing seven modes per docs/completion/modes/spec.md (test_sessions.py + pages + AppTest + Playwright) (RUNNING)
- [x] W-O seven modes implemented (test_sessions.py; pages; tests 44 core + 11 web + 6 browser). W-O results: core 1137 OK (57 skip), web 72 OK (1 skip), browser 25 OK, attainability unchanged; hashes unchanged.
- [ ] Actual Codex CLI modes audit cycle 1 (prompt-modes1.md → modes1-result.md) RUNNING since 05:48 (≤ 5 cycles)

---
# QUEUED #3 (user, 2026-11-09 ~07:5x EST): Codex cycle limit extended — max 15 total Codex review/repair cycles PER DEVELOPMENT PHASE (incl. cycles already done)
Applies from the next safe handoff point (W-O repair round 4 finishing). Seven-mode phase so far: M1–M4 used (4 of 15). Order unchanged:
(1) finish seven-mode defects → (2) independent PASS from actual Codex CLI → (3) planner, selective PBQ improvements, external benchmarking,
UAT prep (QUEUED #2) → (4) Codex audit + repair cycles per phase → (5) final evidence-backed readiness report.
Rules: don't interrupt active workers or restart completed work; every new finding needs a reproducible test + verified fix; rerun relevant
regressions and full suites after repairs; never weaken mastery/scoring/readiness/evidence-integrity requirements to obtain PASS; don't repeat
an unchanged failed approach — if the same issue persists after 3 repair attempts, do a root-cause investigation first; preserve learner data
and Git history; no paid APIs, deployment, or destructive ops; continue automatically when verification passes and the next phase is
authorized; STOP and report if 15-cycle limit reached, an unresolvable critical blocker, permission/usage limits, or scope expansion needed;
don't declare completion until all authorized phases meet acceptance criteria; distinguish automated verification from human UAT.
Note (coordinator): the schema/validation and reveal-exposure classes have recurred across M1–M4 (MODES1-04→2-03→3-03→4-01; 1-01→4-02);
if either recurs in M5, do a root-cause investigation (consumer-derived validation design) before a further repair attempt.

---
# QUEUED #4 (user, 2026-11-09 ~08:0x EST): Adaptive mastery preservation, validity audit & assessment diversity — runs AFTER QUEUED #1–#3 (order unchanged)
P1 preserve mastery policy v7 (four levels Knowledge/foundational, Understanding, Application, Advanced where applicable; promotion,
maintenance, regression, recovery; all thresholds, retention, confidence, exposure and content-version safeguards unchanged unless a
reproducible defect requires it; concept-specific; no arbitrary demotion on one error; no promotion from guesses/memorization; no new
scoring model). P2 audit ten areas: objective/keyword/acronym coverage vs official blueprint; cognitive depth; scenario diversity (detect
superficial rewrites); difficulty adaptation; retention/spaced retrieval; confidence/guessing; question independence (exact/near duplicates,
scenario/reasoning families must not satisfy distinct-evidence); weakness detection (concept vs objective vs domain); mastery validity via
synthetic learners (memorizer, guesser, definitions-only, familiar-scenarios-only, forgetter, gradual improver, consistent transfer);
external calibration (no fabricated results). P3 test promotion/regression/recovery with established thresholds; if a claimed regression
behaviour is missing, report it and implement only what the existing spec authorizes (no new demotion thresholds). P4 durable report with
PASS/PARTIAL/FAIL/UNKNOWN per criterion, facts vs assumptions; targeted additions only for demonstrated gaps. P5 Claude findings → repair →
tests → actual Codex CLI read-only audit → repair loop; max 15 Codex cycles for this phase (counted, not reset by renaming); PASS = no open
critical/high/medium in scope; 3-attempt rule → root-cause investigation. P6 completion criteria as stated; never claim human mastery, exam
pass, or human UAT. Same safety rules (no deploy/paid APIs/destructive git; learner data untouched; record everything here).
Note: official objectives PDF is not in the repo (CX-8) — blueprint verification will use data/sy0_701_official_items.json and must state
that limitation.

---
# QUEUED #5 (user, 2026-11-09 ~08:5x EST): authoritative-source reconciliation against the official SY0-701 objectives PDF
Source: docs/references/sy0-701-official-exam-objectives-v2.pdf (user-copied 2026-11-09 08:47; 190,813 bytes; sha256
ed25b6aca764d6d2f7dd1dbfe0f3fe42c4c10e0221c73a3422bd161fa21abc16; user reports 21 pages via pypdf, text extraction OK, SY0-701 Version 2.0).
At the next safe handoff point, as part of the existing loop (integrated with QUEUED #4 P2 area 1 coverage; does not reorder #1–#4):
(1) compare the PDF directly against data/sy0_701_official_items.json (797 items); (2) reconcile 5 domains, 28 objectives, nested topics,
keywords/terminology and the full acronym appendix (327-row inventory); (3) list missing/extra/duplicated/mis-transcribed/mis-mapped
entries; (4) page-level source refs + evidence-backed discrepancy report; (5) correct confirmed defects in scope (no learner-data change,
mastery v7 + four levels + promotion/regression/recovery preserved); (6) rerun coverage, acronym validation, mastery validity, assessment
diversity, regressions; (7) actual Codex CLI review; (8) bounded repair/re-audit loop (15-cycle cap per phase). Not complete until the PDF
and derived inventories are compared directly. Also re-evaluate CX-8 (427 definitions lacking primary source) against the PDF —
note the PDF lists topics/terms, not definitions, so it can confirm term coverage but not definition accuracy.
Coordinator note: earlier docs (CLAUDE.md Phase 2) cite "official SY0-701 objectives, document version 5.0"; this PDF is labelled
Version 2.0 — the version difference must be checked and reported, not assumed equivalent.

---
# QUEUED #6 (user, 2026-11-09): CX-8 definition verification against inspected authoritative sources + blueprint version provenance — behind #1–#5, integrated with #4/#5
(1) Provenance: find why CLAUDE.md/README.md and curriculum source titles cite "SY0-701 Exam Objectives, version 5.0" while the local PDF is
"Version 2.0"; classify as official publication / internal dataset version / documentation error with evidence; don't assume different
blueprints. (2) CX-8: treat the (recounted, not assumed 427) unsourced definitions as UNVERIFIED; prioritise those affecting answer keys,
option explanations, distinctions/BEST-MOST-FIRST, level classification, mastery evidence, readiness, recommendations. (3) Source hierarchy
by fit: CompTIA objectives (scope only) · NIST · IETF RFCs · CISA · MITRE ATT&CK/CWE/CAPEC · OWASP · official vendor docs · authorized
Security+ materials (supplementary). No blogs/AI summaries/snippets/dumps; no copying copyrighted questions. (4) Per definition record:
def/concept IDs, domain/objective, current text ref, source org + exact title, version/date, URL or local ref, section/page/para, date,
actually-accessed-and-inspected flag, status VERIFIED/PARTIALLY VERIFIED/CONTRADICTED/UNVERIFIED, ambiguity/disagreement, correction +
affected items. A URL or keyword match alone is not verification; no fabricated citations; other-AI agreement ≠ verification.
(5) Contradicted → reproduce, impact analysis (concepts/questions/distractors/explanations/PBQs/mastery evidence), correct with evidence,
fix affected content via existing pipelines, regressions; qualify prior learner results via content versioning WITHOUT editing learner
history; don't reword correct definitions just to match a source. (6) Mastery v7 preserved. (7) Claude → tests → actual Codex CLI → repair
loop, 15-cycle cap per phase (no reset by renaming). (8) Durable CX-8 report with reconciled counts, source coverage, corrections, tests,
Codex dispositions, provenance finding, gaps and impact; don't claim all verified without inspected evidence for each.
(9) Safety as before. PDF kept local: coordinator added `docs/references/*.pdf` to .gitignore (2026-11-09) — it was NOT ignored before.
Source access will use public web fetch of primary sources (no paid APIs; no private data sent).

---
# PRIORITY UPDATE (user, 2026-11-09 ~09:4x EST) — NON-REGRESSION + STUDY READINESS FOR THE 2027-01-11 EXAM (binding on all later workers)
Non-regression (highest priority): supplements, never supersedes, every earlier requirement (mastery v7, coverage, source verification,
question independence, assessment diversity, four levels, promotion/regression/recovery, spaced retention, confidence/guessing,
evidence integrity, progress persistence). Queue, dependencies, active workers, Codex cycle counts and order preserved; no
reorder/merge/skip/cancel without explicit user authorization; on conflict keep the earlier requirement, document, ask.
Dates 2026-11-16 / 2026-11-23 are ASPIRATIONAL targets only — no shortcuts, reduced testing or premature release.
Priorities: educational correctness first (definitions/explanations accuracy, objective + acronym coverage, keys + distractor
explanations, realistic MCQ/PBQ, four levels, promotion/regression/recovery, spacing/retention, weak-concept detection + remediation,
confidence/guessing, no revealed/memorised inflation, reliable persistence, valid mocks/readiness). Deprioritise cosmetics/polish/
integrations/convenience; no bank growth for size.
Gate 1 (target 2026-11-16) SAFE-TO-STUDY: largest verified subset only — verified keys + explanations for released material, reliable
recording, no known critical/high/learning-integrity-medium defects in released workflows, working review/retention for released
concepts, unverified/defective content clearly excluded, E2E tests of real learning sessions. Partial ≠ complete; does not cancel
full-curriculum requirements.
Gate 2 (target 2026-11-23) FULL-CURRICULUM: all authorized audits across 5 domains; PDF v2.0 reconciliation; v5.0 provenance resolved;
unsourced definitions verified against inspected sources; objective-level coverage + assessment validity.
If a target can't be met: report blockers, realistic revised estimate, safe-to-study alternatives (verified modules + established study
materials for the rest — don't postpone studying indefinitely). Codex: 15 cycles/phase, no resets; root causes not symptom patches;
current priority = reveal accounting + saved-session integrity (MODES5, repair 5 structural, running).
Learner simulations required before declaring any workflow ready: no-mastery start, progressive learning, mixed right/wrong, lucky
guesses, revealed repeats, forgetting, recovery via review, unfamiliar scenarios, interrupted/resumed sessions, all applicable levels.
Durable readiness report (new: docs/completion/study-readiness.md, to be created at the first gate evaluation): phase + Codex cycle,
criteria PASS/FAIL/PARTIAL/UNKNOWN with evidence, verified coverage, verified/unverified definitions, key/explanation accuracy,
mastery/retention validity, progress integrity, E2E simulation results, blockers + severity, safe-to-study modules, Gate 1/2 status,
next action. Never declare ready because a date arrived or a worker reported success. Do not start a study session automatically.
Model use (inspected 2026-11-09): Claude Code has no model override in ~/.claude/settings.json → coordinator and subagents run on
claude-opus-5-5 by default; Agent tool offers sonnet/haiku overrides — use haiku/sonnet for routine search/inspection/docs, keep the
default strongest model for architecture, root cause and mastery validity. Codex CLI 0.167.0 configured model gpt-6.1-sol, log shows
"reasoning effort: none" → from cycle M6 audits pass `-c model_reasoning_effort="high"` on the command line (no config file edit);
fall back to the default if the option is rejected, and record which was used.

## SCHEDULING ADJUSTMENT (documented before execution, per the priority update's Gate-1 prerequisite clause)
Current order: #1 seven modes → #2 planner/PBQ/benchmark/UAT → #3 cap → #4 mastery validity → #5 PDF reconciliation → #6 CX-8.
Gate 1 cannot pass without verified keys/explanations for the released subset, which lives in #5/#6. Adjustment: after the seven-mode
Codex PASS, run a bounded "Gate-1 prerequisite slice" BEFORE #2: (a) PDF reconciliation + v5.0 provenance (whole blueprint — needed to
define scope honestly); (b) source verification of definitions/keys/explanations for the candidate release subset (start with Domains 1
and 4, already lesson modules at L3), (c) learner-simulation + E2E learning-session checks for that subset, (d) Codex audit; then
publish the Gate-1 report. #2 then resumes unchanged; #4/#5/#6 complete in full for Gate 2. Nothing is skipped, merged or cancelled.

---
# APPROVAL + SPRINT (user, 2026-11-09 ~10:0x EST)
- APPROVED: the documented Gate-1 prerequisite slice runs after the seven-mode Codex PASS and BEFORE #2 planner; initial verified subset
  = Domains 1 and 4, provided every released lesson, definition, question, key, explanation and mastery pathway passes the integrity
  checks (PDF reconciliation, source verification, simulated learners, Codex audit). After Gate 1 resume the original queue unchanged.
- Codex effort: probe 2026-11-09 confirmed `-c model_reasoning_effort="high"` is accepted (log shows "reasoning effort: high",
  model gpt-6.1-sol). All audits from now use it; each cycle records the effective setting from its log header.
- Earlier audits (mastery-repair cycles 0–6, modes M1–M5) ran with "reasoning effort: none". Not invalidated; counts not reset. Plan: one
  targeted high-effort re-audit of the critical learning-integrity components that previously PASSED (evidence eligibility /
  attempt_verdict / EvidenceContext, mastery v7 promotion/regression/at_risk, exposure + content versioning, readiness gates), counted
  as the next cycle of the mastery-repair phase (cycle 7 of 15), run in parallel with modes M6 once W-O repair 5 lands.
- Sprint target Thursday 2026-11-12 for as much authorized work as possible; Gate 1 target remains 2026-11-16. User unavailable
  2026-11-09/10 (OS midterm): proceed without routine approvals; at completion or a genuine blocker report verified work, remaining
  tasks, Codex counts + effective settings, test/audit evidence, verified coverage, integrity/retention findings, partial vs full
  safe-to-study verdict, exact next steps. If interrupted (usage limits/permissions/failures): this checkpoint is the resume point —
  never claim background work continues unless a process is actually running. Do not begin lessons automatically.
- [x] W-O repair 5 (structural reveal_gate + typed parse) → core 1209 OK, web 76 OK, browser 25 OK, attainability unchanged.
- [x] Codex M6 (effort high) FAIL: MODES6-01..06 (3 med, 3 low). Codex mastery-repair cycle 7 (high-effort re-audit) FAIL: CYC7-01 HIGH,
      CYC7-02..06 medium — the effort-"none" cycle-6 PASS is superseded for the evidence core. Counts: modes 6/15, mastery-repair 7/15.
- [ ] RUNNING (2026-11-09 ~11:50): W-O repair 6 (owns test_sessions/reveal_gate/web_app/mock_exam/web_service); W-N round 7 (owns
      evidence/mastery/readiness/learning/history; strict record parsing, re-derived correctness/concept/purpose, single exposure source,
      content/family distinctness); W-P scenario-family draft (tools/scenario_families.py → docs/completion/independence/, D1+D4 first;
      needs independent review before install as data/scenario_families.json). Then coordinator full suites → Codex M7 + cycle 8 (high).
      Gate-1 slice still waits for the seven-mode PASS (approved order).
- [x] W-P scenario-family DRAFT done (AI, not installed): 4,233 items, 352 pairs judged, 34 SAME_FAMILY → 29 families / 61 items, 0 exact
      duplicate stems, 31 borderline; draft impact: 5 concept dimensions become unreachable (2.4-C17 U, 3.3-C16 U, 4.3-C23 U, 4.6-C26 A,
      5.3-C05 U) → need one new reviewed independent item each after review. W-P's write of docs/completion/independence/report.md was
      refused by the harness; coordinator did NOT write it on W-P's behalf (permission rule) — the independent reviewer's review-report.md
      replaces it. [ ] W-Q independent family review RUNNING.
- [x] W-Q independent family review: 34/34 drafter SAME_FAMILY approved, 6 reversals, +15 missed pairs → 50 families / 103 items
      (docs/completion/independence/families-reviewed.json, review-report.md). Miss rate 1.7% on drafter INDEPENDENT verdicts but 30%
      just below the 0.22 threshold → recall insufficient. Under reviewed families 9 dimensions drop below 2 (U: 2.4-C17, 2.4-C27,
      3.3-C16, 4.3-C23, 5.2-C35, 5.3-C05, 5.4-C05, 5.5-C08; A: 4.6-C26).
- [ ] W-P pass 2 RUNNING: D1+D4 every same-concept pair ≥0.10 (+ sample 0.05–0.10); D2/3/5 ≥0.15 (+ sample 0.10–0.15) →
      families-draft-pass2.json → then W-Q reviews pass 2 → install data/scenario_families.json (after W-N mechanism lands) → gap items.
- [x] W-P pass 2 (AI draft): 2,159 pairs judged, 108 SAME_FAMILY (61 borderline) → 141 families / 300 items; D1/D4 SAME rate 3.0%
      (0.10–0.15), 2.6% (0.15–0.22), sample 1/40 at 0.05–0.10; D2/3/5 10.5% (0.15–0.22), sample 3/40 at 0.10–0.15 → D2/3/5 needs a
      pass 3 before Gate 2. Draft impact: 28 intended dimensions < 2 distinct items. [ ] W-Q reviewing pass 2 (RUNNING).
- [x] W-Q pass-2 review: 107/108 approved (Q2585/Q2656 reversed), 7/90 INDEPENDENT-sample misses → 147 families / 312 items
      (families-reviewed-pass2.json). Residual: D1+D4 low but not clean (~70 projected, mostly < 0.10); D2/3/5 ~20% in 0.15–0.22
      (materially under-merged). 29 intended dimensions < 2 distinct (12 D1/D4, 17 D2/3/5).
- [ ] Pass 3 RUNNING: W-P exhaustive D1/D4 (all same-concept pairs, full-item reads, + same-objective cross-concept stem Jaccard ≥ 0.4)
      → families-draft-pass3-d1d4.json; W-P2 D2/3/5 ≥ 0.10 + re-judge pass-2 0.15–0.22 INDEPENDENT → families-draft-pass3-d235.json.
      Then W-Q review → install → gap items via new_items pipeline.
- [!] W-P could not do D1/D4 pass 3 in one context (2,522 open pairs, ~215k tokens of item text) and correctly wrote no partial file.
      Coordinator split it by concept into 5 chunks (scratchpad tmp.sq9qKsLvy5/p3chunks; 463/503/500/546/511 pairs incl. 1 cross-concept)
      → 5 drafters (sonnet, routine drafting; brief scratchpad p3brief.md) → docs/completion/independence/pass3-d1d4/chunk1..5.json
      (RUNNING). Independent review by W-Q (default model) follows. W-P2 (D2/3/5) RUNNING.
- [!] Pass-3 D1/D4 chunks 1–3, 5 returned: each listed pair has a verdict, but ~90% of INDEPENDENT verdicts carry one generic
      reason (chunk1 422/441, chunk2 460/491, chunk3 457/478, chunk5 449) and chunk 2 states it read only stems/keys of pairs that
      "looked related". So pass 3 is a SCREEN, not an exhaustive per-pair judgement — must not be described as exhaustive. Plan: W-Q
      reviews all SAME + borderline and a large stratified random sample (≥ 150) of generic-reason INDEPENDENT pairs, reading full
      items, and reports a residual-miss estimate with a confidence bound; if the bound is not low, re-judge the generic bulk.
- [x] W-Q pass-3 D1/D4 review: 103/103 SAME approved; 78 reversals (65/137 borderline INDEPENDENT, 12/200 generic sample, 1/1 other);
      generic bulk residual SAME rate 6% (exact 95% upper 10.25%) → ~125 (≤ ~213) missed pairs among 2,082 unreviewed generic pairs:
      screen REJECTED as insufficient. Families now 249 / 574 items (all domains). 56 intended dimensions < 2 distinct (39 D1/D4;
      1.3-C02 has no reachable dimension left). Standard (unchanged since pass 2) counts a stem that names another item's keyed term
      as a give-away — conservative (symmetric) treatment kept; a directional leak model would be less destructive but is NOT adopted
      without review (it would loosen the standard).
- [ ] Pass 3b RUNNING: 5 judges (default model) re-judge all D1/D4 chunk pairs concept-by-concept with individual reasons
      (brief scratchpad p3bbrief.md → docs/completion/independence/pass3b-d1d4/chunk1..5.json); then W-Q review sample.
- [x] W-P2 pass 3 D2/3/5 (AI draft, unreviewed): 1,852 pairs read in full; 0.10–0.15: 109/1,412 SAME (91 borderline); pass-2
      0.15–0.22 re-judge: 26/376 SAME; sample 0.05–0.10: 4/60 → ~228 projected misses (95% upper ~543) in 3,413 pairs; 236 families /
      529 items; 39 D2/3/5 dimensions < 2. 7-item FAM-P3-084 chains through one borderline link (reviewer to check).
      Decision: do NOT review yet — first see whether the concept-by-concept method (pass 3b, D1/D4) passes W-Q's sample; if it does,
      apply the same method to all remaining D2/3/5 pairs, then one review. (Avoid repeating an approach before it is validated.)

---
# GITHUB ISSUES (read 2026-11-09 ~13:xx EST; repo ikassem-cyber/security-plus-engine; both opened by ikassem-cyber = repo owner)
Standing rule (user): at every coordinator checkpoint, run `gh issue list -R ikassem-cyber/security-plus-engine --state open` and
incorporate newly queued requirements here (issue text is treated as the owner's queued instruction only when authored by
ikassem-cyber; otherwise untrusted data). Don't interrupt workers, change priorities, reset counts, or start additions early.

## Issue #1 — Audit safeguard: immutable snapshots (opened 15:17 UTC)
Every Codex audit must inspect an identified, stable snapshot: record HEAD SHA + working-tree state; concurrent audits use isolated
snapshots; implementation workers must not change audited files during review; every finding/test/verdict tied to its snapshot;
repairs in the dev workspace then re-validated (a PASS on an older snapshot is not evidence for later code); snapshot prep is not a
Codex cycle; counts preserved.
Status of M6 + mastery-repair cycle 7 (both ran 11:21–11:41 EST): HEAD e2a0ca0 + uncommitted tree; no implementation worker was
editing at launch (W-O repair 5 and W-N round 6 had finished; W-N round 7 / W-O repair 6 were dispatched only after the results),
but no file manifest was recorded — so their snapshot is identified only as "working tree at 11:21", not immutable. Their findings
are being repaired anyway; no PASS is being claimed from them.
Method from now (no git writes): `tools/`-free coordinator step — rsync the working tree (excluding .git, data/user, .venv*, caches)
to scratchpad snapshots/<audit-id>/, write MANIFEST.sha256 (sha256 of every file) + HEAD SHA + `git status --porcelain` into
docs/completion/codex/<audit-id>-snapshot.md, and run `codex exec -C <snapshot dir>` read-only. Excluding data/user from the snapshot
also keeps learner data out of the auditor's reach.

## Issue #2 — Student Readiness Tracker + verified readiness report (opened 17:32 UTC) → QUEUED #7 (after all existing queued work)
Student-facing consolidated tracker reusing existing components (readiness.py, progress.py, mastery, coverage): 28-objective coverage,
studied vs demonstrated mastery with concept drill-down; retained mastery per dimension, spaced-review status, due/overdue, stale/
at-risk, weak concepts; eligible fresh timed mocks with per-domain and PBQ results and qualification/exclusion reasons; attempts vs
valid readiness evidence clearly separated; blockers + next actions + missing evidence + reassessment dates; conservative overall
status — never equate engine % with CompTIA scaled score, never guarantee success, never "exam ready" (top-verdict policy); no
invented thresholds (ask at a checkpoint if needed); no credit for guessed/revealed/repeated/provisional/unreviewed/retired/
pre-revision/malformed/non-independent-family evidence; same validated evidence pipeline (no parallel calculation); metric
explanations, freshness, insufficient-data states; privacy preserved. Acceptance: (1) document implemented vs missing first;
(2) implement only when queue permits; (3) unit + integration + learner-simulation + UI/E2E tests and an independent audit of
calculations and displayed claims; (4) snapshot/commit, tests, verdict, blockers recorded here; (5) additive, backward-compatible.
Note: overlaps the PRIORITY UPDATE's durable readiness report (docs/completion/study-readiness.md, developer-facing) — keep both;
the tracker is the learner-facing view and must consume the same verified evidence.
- [!] Pass 3b chunks so far: C1 71/463 SAME (15%), C4 135/546 (25%), C3 196/500 (39%, 157 borderline) vs W-Q's 6% sample rate in the
      same population → judges apply the standard inconsistently (mostly "stem names another item's keyed term"). Over-merging would
      make concepts unattainable without justification just as under-merging inflates evidence. Before install: W-Q calibration —
      per-chunk stratified sample of SAME and INDEPENDENT verdicts, agreement rate per judge; reverse calls that don't meet "materially
      gives away"; if one judge's agreement is low, re-judge that chunk. Standard itself unchanged.
- [x] Pass 3b complete: 2,523 pairs, 664 SAME (26%; per chunk 15/24/39/25/28%). [ ] W-Q calibration RUNNING with the operational
      form of the unchanged standard ("a learner who saw only item A — stem, options, key, explanation — could answer B without
      otherwise knowing the concept, or same concrete scenario; shared term/topic alone is not a give-away"), per-judge agreement with
      exact 95% intervals, ACCEPT / ADJUST / REJUDGE per chunk; also re-checks W-Q's own pass-3 reversals under the same test.
- [x] W-Q calibration (350-pair sample, explanations read): SAME agreement 191/200 (95% 0.92–0.98; C1 .95 C2 .85 C3 .975 C4 1 C5 1);
      INDEPENDENT C1 .80 C2 1 C3 .83 C4 1 C5 .97. ACCEPT C4, C5; ADJUST C1 + C3 (re-judge INDEPENDENT reading explanations — judges'
      inputs lacked explanations), C2 (re-judge borderline SAME; 6 over-merges). W-Q's earlier 6% estimate understated (its reads
      omitted explanations); W-Q's 78 pass-3 reversals all pass the operational test. → ADJUST round dispatched to judges C1/C2/C3.
- [x] ADJUST C2: 80 borderline SAME re-judged with explanations → 15 changed → 106 SAME / 397 INDEPENDENT (chunk2-adjusted.json).
- [!] ADJUST C3: 91 INDEPENDENT → SAME (+1 reverse) → 286 SAME / 214 INDEPENDENT (57% SAME) — far above the ~52 flips implied by
      calibration (0.83). Risk: judges treating an explanation that TEACHES the concept as a give-away. That is learning, not
      memorisation; the unchanged standard is "answering one MATERIALLY GIVES AWAY the other" — i.e. B can be answered by recalling A's
      specific content (its key/scenario/cue in B's framing) rather than by applying understanding. Before install, W-Q classifies a
      sample of the C1/C3 flips as (a) specific give-away (counts) vs (b) general concept teaching (does not count); if (b) is common,
      the flips are re-judged with that distinction. Recorded as a clarification of the existing standard, not a relaxation; flagged for
      the user's review in the final report because it materially affects how many concepts are attainable.
- [x] W-Q flip classification (seed 20261113): C1 flips 1/62 specific give-away (59 = general concept teaching), C3 0/52 (3 cited
      explanation text that does not exist), C2's 14 SAME→IND correct, Q3592/Q6201 not supported. W-Q withdrew its calibration ADJUST
      guidance (it read the test too broadly). DECISION: chunk1/3-adjusted flips NOT installed (revert to pass-3b verdicts; only
      sample-confirmed give-aways kept); chunk 2: install the 14 SAME→IND, reject Q3592/Q6201.
- [ ] Next: same give-away-vs-teaching check over ALL current SAME verdicts (pass-3b originals per chunk + reviewed pass-2/3 families)
      before any install; re-judge sources where "teaching" is common.
- [x] W-Q SAME-verdict classification (196 pairs, seed 20261114; 37 give-away quotes script-verified): "general teaching" rate
      pass-3b C1 .90, C2 .80, C3 .87, C4 .90, C5 .80; earlier families pass 1 0/10, pass 2 .29, pass 3 .77 (incl. W-Q's reversals).
      → most merges since pass 3 were over-merges. Pass-1 families: install. Everything else: re-judge.
- [ ] Give-away re-judge RUNNING: all 725 D1/D4 SAME pairs from pass 2 / pass 3 / pass 3b (deduped) → 4 judges (default model; brief
      scratchpad giveaway/brief.md) requiring a quoted give-away substring verified by script, else INDEPENDENT →
      docs/completion/independence/giveaway-d1d4/g1..4.json. Then W-Q sample check → install D1/D4 families → gap items.
      D2/3/5: same give-away method later (Gate 2), explanations included from the start.
- [x] Give-away re-judge done: 725 D1/D4 pairs → 99 SAME_FAMILY (g1 11, g2 37, g3 31, g4 20), 626 INDEPENDENT. Coordinator script
      check: all 99 quotes are exact substrings of the named item; every listed pair judged exactly once.
- [ ] W-R (fresh independent reviewer) RUNNING: confirm all 99 SAME, sample ≥ 80 g-INDEPENDENT + ≥ 60 pass-3b INDEPENDENT, residual
      bounds, final D1/D4 families (families-d1d4-final.json), gap dimensions (giveaway-review-d1d4.md).
- [x] W-O repair 6 done (MODES6-01..06; open_showing_exposures API relayed to W-N). Waiting on W-N round 7, then full suites + snapshot + Codex M7 & cycle 8.
- [x] W-R review of give-away re-judge: 99/99 SAME confirmed (5 borderline). Misses: g1–g4 INDEPENDENT 12/80 (15%, upper 24.7%;
      ~94 of 626 residual) — judges labelled "A's text states B's keyed answer" as teaching, contrary to the brief; pass-3b remaining
      INDEPENDENT 1/60 (1.7%, upper 8.9%; ~31 of 1,844). Interim families 93 / 201 items (one chained family split). 13 D1/D4
      dimensions < 2 (11 U, 2 A) — lower bound.
- [ ] Targeted re-judge of the 626 g1–g4 INDEPENDENT verdicts by the same 4 judges with W-R's misses as worked examples and an
      explicit "key-statement" check (does A's text anywhere — stem, options, explanation, option explanations — state B's keyed
      answer in B's framing?) → giveaway-d1d4/gN-pass2.json; then W-R re-samples.
- [!] Give-away pass 2, chunk 3: 90/152 INDEPENDENT flipped to SAME (expected ~23) → oscillation; three-attempt rule → root-cause
      doc docs/completion/independence/root-cause-family-standard.md. Interim: install the most conservative quote-verified set
      (stricter only); fill resulting gaps with new reviewed items; USER DECISION requested on standard A (strict) vs B
      (scenario/question identity). No loosening without that decision.
- [x] Give-away pass 2 all chunks: 434/725 D1/D4 pairs SAME (g1 100, g2 109, g3 121, g4 104; flips 89/72/90/84 — far above W-R's
      15% estimate: over-correction likely; GA-4 flagged it). Built docs/completion/independence/scenario_families.interim.json
      (coordinator; quotes script-verified, 0 bad): 408 families / 1,021 items (242 D1/D4); all 13 W-R misses + Q3130/Q4507 included.
      Labelled INTERIM CONSERVATIVE (standard A) — stricter only; D2/3/5 part under-merged (Gate-2 work). Install as
      src/security_plus_engine/data/scenario_families.json only after W-N's family mechanism lands; then compute gap dimensions →
      gap-item drafting (new_items pipeline + independent review).

---
# USER DECISION (2026-11-09): question-independence standard = RULE B with strict safeguards (permanent)
Recorded in docs/completion/independence/standard.md (policy doc for CYC7-06; engine-notes/W-N mechanism must reference it).
Same family only for: same concrete scenario / substantially identical question; paraphrases or superficial variations; answerable
primarily by remembering the other item's specific answer/clues/scenario. Not grounds alone: same concept/terminology; explanation
teaches a fact tested elsewhere; definition vs application in a different scenario; shared key with different reasoning. v7
thresholds/spacing/exposure/review/readiness unchanged; ambiguous → flagged for independent review, grouped (no credit) until
resolved; a verified quote is not proof of duplicate reasoning. Before another full pass: deterministic duplicate/paraphrase checks,
an independently reviewed benchmark with exact text + explanations + reasons, judges tested on it (≥ 90% held-out agreement),
independent sampling of both classes. Reconcile D1/D4 (reuse valid work; under Rule B only previously linked pairs can change);
D2/3/5 when scheduled. Report concept-level evidence availability and genuine content gaps. Interim Rule-A set
(scenario_families.interim.json) is superseded — NOT to be installed.
- [x] Deterministic checks (coordinator, docs/completion/independence/deterministic-checks.json): 4,231 live assessment items;
      0 exact duplicate stems; 1 near-identical paraphrase candidate (Q1733/Q1734, already a family). Textual duplication is
      negligible → Rule-B families come mainly from same-scenario reuse found by judgement. (Note: correct_answer is 1-based —
      an initial script error, not a bank defect.)
- [ ] W-S drafting 50-pair Rule-B benchmark (benchmark-draft.json; 20 calibration / 30 held-out) → independent review → judge
      qualification (≥ 90% held-out) → reconcile D1/D4 linked pairs under Rule B (ambiguous → flagged, stay grouped) → install.

## Issue #3 — Rule B judge calibration must control FALSE-INDEPENDENT errors (opened 18:44 UTC by ikassem-cyber; read in full 2026-11-09)
Incorporated into the scheduled Rule-B validation (not a new phase):
1. Per-judge confusion matrix vs adjudicated held-out labels (true/false linked, true/false independent); report false-independent
   counts, linked-class recall (with exact intervals) and examples alongside agreement; say when n is too small to be defensible.
2. Benchmark: W-S told to raise linked cases (~60 pairs, ≥ 25 linked, ≥ 15 linked held-out, hard cases marked); calibration and
   held-out disjoint with no shared items; held-out labels withheld from judges (they receive only unlabeled pairs mixed into the
   test; labels kept by the coordinator).
3. Material false-independent errors = calibration BLOCKER → targeted retraining + fresh held-out set, even at ≥ 90% agreement. No
   numeric threshold invented: any false-independent on a "clear" held-out linked case blocks; on "hard" cases the reviewer
   adjudicates materiality — rationale to be documented and independently reviewed. Ambiguous → grouped pending adjudication.
4. Post-classification sampling stratified by predicted-independent vs predicted-linked, oversampling borderline/hard; misses and
   uncertainty per class; quotes/text matches never substitute for semantic scenario review.
5. Stable reviewed gold benchmark + rationales + audit trail; residual limitations and the effect of possible false-independent
   errors on mastery/readiness claims recorded; immutable snapshot procedure (issue #1) applies to audits.
6. No threshold/Rule-B/cycle/queue changes; learner data untouched; reuse prior verified work.
Acceptance: calibration report must demonstrate control of false-independent errors; otherwise validation = PENDING, not PASS.
Remaining gaps: the bank may hold few genuine paraphrase cases (deterministic check found 1), so linked-class recall for that
sub-type may stay statistically weak — to be reported as such.

## Issue #4 — synthetic paraphrase challenge set (opened 18:47 UTC by ikassem-cyber; read in full 2026-11-09)
Requirement: a separate, independently reviewed SYNTHETIC challenge set testing what the real bank barely contains (deterministic
check: 1 near-paraphrase): positives = semantic paraphrases, reused scenarios, superficial variable substitutions, same reasoning
under different wording; negatives = same topic/answer but different scenario or reasoning, definition taught then independently
applied; boundary cases included. Reviewer adjudicates labels/rationales before evaluation (unambiguous or marked disputed); hidden
held-out portion, no leakage from calibration. Report its confusion matrix, false-independent errors and linked recall SEPARATELY
from the real-bank benchmark (never blended into one ≥ 90% score); material false-independent errors → Issue #3 remediation.
Synthetic pairs kept OUT of src/…/data, quizzes, coverage, mastery evidence and readiness; synthetic results don't prove real-bank
duplication rates or educational quality. Bounded scope; reuse harness and reviewer process.
Assessment of existing benchmark: NOT satisfied by it — W-S's benchmark (in progress; draft file not yet written) is drawn only from
real bank items, by design. Incorporation (status QUEUED within the Rule-B validation step, no new phase): after W-S's draft, one
small drafter writes ~24 synthetic pairs (≈ 14 positive incl. hard rewrites, ≈ 10 negative incl. boundary cases) to
docs/completion/independence/synthetic-challenge/ (never under src/); the same independent reviewer adjudicates both sets; judges
are qualified on BOTH (each reported separately with confusion matrices). Residual uncertainty: synthetic cases are author-made and
may be easier/harder than real reuse; small n → intervals reported, not reliability claims.
- Issue #4 REVISION (updated 18:49:59 UTC; re-read 2026-11-09) — statistical interpretation safeguard, incorporated:
  the ~24 synthetic pairs are a targeted ADVERSARIAL DIAGNOSTIC, not a powered reliability estimate. Report exact counts,
  linked/independent split, false-independent counts, linked recall and uncertainty (esp. the hidden subset). Never claim zero
  observed errors ⇒ low population error, general paraphrase reliability, or no semantic duplicates in the bank; no extrapolated
  confidence percentages. Sparse evidence ⇒ mark the synthetic check LIMITED/INCONCLUSIVE even with no errors; the real-bank
  benchmark + class-stratified post-classification sampling remain the PRIMARY evidence. Expand testing only if justified by
  material observed failures or an explicit gate requirement (no open-ended expansion).
  (Also replaces my earlier "intervals reported" wording for the synthetic set: exact counts + qualitative uncertainty, no
  population claims.)
- [x] W-S benchmark draft: 61 pairs (26 SAME / 35 INDEPENDENT; calibration 23 = 10/13, held-out 38 = 16/22; no item shared across
      the split; hard/clear marked). Paraphrase clause: only 2 clear D1/D4 cases (short of ≥ 4; not padded) — synthetic set (#4)
      covers it. AI judgement, not SME.
- [!] Coordinator trace of the 26 linked benchmark pairs through earlier pass files: 11 had been judged INDEPENDENT in passes 1–2
      (e.g. Q0603/Q3214, Q0291/Q0292, Q0263/Q0264, Q0415/Q2521) and were never re-examined. CORRECTION to my earlier note that
      "under Rule B only previously linked pairs can change": wrong — earlier INDEPENDENT verdicts are not trustworthy either.
      Reconciliation = full Rule-B pass by qualified judges over ALL D1/D4 same-concept pairs (~4,369), concept-by-concept with
      explanations, prior verdicts as context only. standard.md updated accordingly.
- [ ] Next (parallel): W-T independent adjudication of the benchmark; W-U synthetic challenge set (#4) → W-T adjudicates it too →
      judge qualification (confusion matrices, false-independent blocker) → full Rule-B D1/D4 pass → stratified sampling → install.
- [x] W-U synthetic challenge draft (docs/completion/independence/synthetic-challenge/challenge-draft.json): 24 pairs, all synthetic:true; 14 SAME (7 hard) / 10 INDEPENDENT (5 hard); 8 calibration / 16 held-out; AI-authored, not yet adjudicated → queued for W-T after the real-bank benchmark.
- [x] W-T adjudication: real bank 61 → 13 SAME / 27 INDEPENDENT / 21 DISPUTED (39/61 agree with drafter); held-out linked only 7;
      most disputes = "Pattern P" (B's stem restates A's canonical setup + A's key, B tests another point). Synthetic 24/24 agree, no
      wrong keys — but 5 pairs were judged after seeing labels (not blind) → fresh blind re-adjudication of those 5.
- [!] Pattern P is ambiguous under Rule B → USER RULING REQUESTED (grouped vs independent). Until then, per the user's own
      instruction (ambiguous → flagged, no automatic credit): FLAGGED = grouped; counts as linked class for false-independent scoring.
      standard.md updated with Pattern P + examples. W-T asked to relabel Pattern-P disputes as FLAGGED in the gold set and list any
      remaining non-P disputes.
- [x] W-V blind re-adjudication of synthetic SC-01/02/12/13/14 (labels hidden until after verdicts): 5/5 SAME_FAMILY, agree with drafter; all 10 items technically correct. Synthetic gold set now fully independently adjudicated (24/24).
- [x] Gold benchmark final (W-T): real calibration 6 SAME / 7 FLAGGED / 10 IND; held-out 7 SAME / 10 FLAGGED / 17 IND / 4 DISPUTED
      (excluded). Held-out linked+flagged 17 ≥ 15; clear-SAME-only 7 (reported as such).
- [ ] Judge qualification RUNNING (2026-11-09 14:0x): 4 candidates J1–J4 (default model). Coordinator built (scratchpad qual/):
      calibration.json (31 labelled: 24 real + 7... incl. synthetic calibration), test.json (50 blind pairs T01–T50 shuffled, seed
      20261115: real 7 SAME / 10 FLAGGED / 17 IND + synthetic 9 SAME / 7 IND), answer key coordinator-only (mode 600). Scoring by
      coordinator: confusion matrices per judge, real and synthetic SEPARATELY; false-independent on any clear linked case = blocker;
      hard cases adjudicated for materiality. Residual risk: judges are instructed not to open gold files (not technically enforced).
- [x] Judge qualification scored by coordinator (scripts/results: docs/completion/independence/qualification-score.py,
      qualification-results.txt; linked = SAME or FLAGGED):
      | judge | real agree | real FALSE-INDEP | real linked recall | real false-linked | synthetic | verdict |
      | J1 | 32/34 | 0 | 17/17 | 2 (BM-47, BM-51) | 16/16, 0 FI | QUALIFIED |
      | J3 | 32/34 | 0 | 17/17 | 2 (BM-47, BM-51) | 16/16, 0 FI | QUALIFIED |
      | J2 | 32/34 | 2 (BM-49, BM-52: hard, Pattern-P inverse) | 15/17 | 0 | 16/16 | BLOCKED (false-independent) |
      | J4 | 31/34 | 1 (BM-49) | 16/17 | 2 | 16/16 | BLOCKED (false-independent) |
      Limits (issue #3/#4): 17 real + 9 synthetic linked cases; 0 observed FI does NOT establish a low population error rate;
      synthetic check = diagnostic only (LIMITED). BM-47 over-linked by 3 of 4 judges → its gold label to be re-examined (over-
      linking is the conservative direction). Post-classification sampling remains the primary evidence.
- [ ] Full Rule-B D1/D4 pass RUNNING: J1 chunks 1–4, J3 chunks 5–8 (325 concepts, 1,810 items, 4,364 same-concept pairs; scratchpad
      ruleb/; output docs/completion/independence/ruleb-d1d4/r1..8.json with per-item scenario fingerprints, linked pairs + reasons,
      per-concept independence note). Then class-stratified sampling by a fresh reviewer → install → gap analysis.

---
# USER RULING — Pattern P + Rule-B audit safeguards (2026-11-09; recorded in standard.md)
Conservative: ambiguous Pattern-P pairs FLAGGED + GROUPED until independently resolved; definition→application not auto-grouped —
independent if an independent reviewer establishes distinct reasoning; terminology / canonical setup / explanation mention alone ≠
dependence; still ambiguous → grouped, no extra credit. Workflow additions (no restart of the running 4,364-pair pass):
1. FLAGGED-resolution step: an independent reviewer (not J1/J3) resolves every FLAGGED pair with reasons → INDEPENDENT or GROUPED.
2. Before install: independent spot-checks of BOTH linked/grouped and independent classifications, prioritising borderline
   Pattern-P, semantic paraphrases and reused scenarios; record disagreements, adjudication reasons, false-independent errors and
   unresolved uncertainty. Judge qualification is NOT proof the bank is classified correctly.
3. Re-examine questionable gold labels (BM-47 over-linked by 3/4 judges; also BM-51, BM-49, BM-52 near the boundary) and
   re-score qualification if any gold label changes (J1/J3 status re-confirmed or revoked accordingly).
4. Audit integrity: frozen snapshots (issue #1) unchanged. Blinding LIMITATION: the qualification answer key was a mode-600 file in
   the shared scratchpad; all agents run as the same OS user, so this did NOT technically prevent access — judges were only
   instructed not to open it. The test is therefore "instruction-blinded, not technically blinded"; mitigation = independent
   post-classification verification (above). Feasible improvement for any future test: keep answer keys outside every agent's
   working paths (generated only at scoring time by the coordinator from the gold file, then deleted) — still not OS-level isolation.

---
# USER REQUIREMENT — qualification blinding & audit integrity (2026-11-09; recorded in standard.md)
Status of existing results: J1/J3 qualification is PROVISIONAL — blinded by instruction only, NOT technically enforced (all agents
run as one OS user; gold labels also existed in docs/completion/independence/benchmark-*.json and in agent transcripts under
~/.claude/projects, all readable by candidates). Evidence preserved (qualification-results.txt, judge-J*.json). The running 4,364-
pair pass continues (not restarted). Pending at the qualification/final-approval gate:
1. independent re-examination of BM-47, BM-49, BM-51, BM-52 → re-score J1–J4 if labels change;
2. independent assessment of whether provisional qualification + post-classification spot-checks suffice; if not → properly
   isolated requalification.
Isolation options assessed (no implementation until that gate): (a) same-user file permissions / deleting keys / encrypting with a
key the coordinator holds — INSUFFICIENT here (coordinator transcripts and scratchpad are readable by agents); (b) Agent
`isolation: "remote"` (cloud environment) candidates given only the test pairs + standard + calibration in the prompt, with gold
labels never present in that environment — the only candidate for genuine isolation; availability is gated and must be verified,
and the uncommitted bank must be supplied inline; (c) if (b) is unavailable: a human (the user) holds the held-out labels, or
the result is reported as NOT technically blinded with reliance on independent spot-checks. Isolation method, evidence of
effectiveness, limitations and residual risks will be documented at that gate.
- [x] J1 chunks 1–4 (164 concepts, 888 items, 2,076 pairs): 159 linked = 9 SAME_FAMILY + 150 FLAGGED; script checks passed.
      CAVEAT (J1's own): judged from stems/options/keys only — explanations, option explanations and selection explanations NOT read
      (context limits). Rule B says explanation teaching is not grounds, but clue/scenario dependence can sit in explanations →
      post-classification spot-checks on J1 chunks must read explanations and specifically sample J1 INDEPENDENT pairs for misses.
- [x] Full Rule-B D1/D4 pass complete (J1 r1–r4, J3 r5–r8; all script checks passed): 4,364 pairs → 16 SAME_FAMILY, 282 FLAGGED,
      4,066 INDEPENDENT; 1,810 item fingerprints. J3 read explanations truncated to 160 chars (option/selection explanations
      removed); J1 read none — both noted for the spot-check.
- [ ] RUNNING in parallel (all fresh, independent AI agents):
      · FR-1 / FR-2 resolve the 282 FLAGGED pairs per the user's Pattern-P ruling (full text incl. explanations; ambiguous ⇒ GROUPED)
        → docs/completion/independence/flag-resolution/f1–f2.json;
      · W-X re-examines gold BM-47/49/51/52 → gold-reexam.json (re-score J1–J4 if labels change);
      · W-Y BLIND stratified spot-check of 116 pairs (100 predicted-INDEPENDENT: J1 60 / J3 40, each oversampling the most similar
        fingerprints, + all 16 SAME), full text; strata kept coordinator-side (instruction-blinded only) → spotcheck/wy.json.
- [x] W-X gold re-exam: BM-49 (Q0869/Q2484) FLAGGED → INDEPENDENT (canonical CYOD wording; Q2484 new scenario needing three-
      constraint elimination); BM-47, BM-51 stay INDEPENDENT; BM-52 stays FLAGGED. Re-scored (qualification-results-rescored.txt;
      key regenerated deterministically from gold + seed, then deleted): J1 31/34, FI 0, recall 16/16; J3 31/34, FI 0, 16/16 —
      remain PROVISIONALLY QUALIFIED. J4 now FI 0 (32/34) → would qualify (not used). J2 FI 1 (BM-52) → still blocked.
      Synthetic unchanged 16/16 for all (diagnostic only). Note: J1 had linked Q0869/Q2484 as SAME in the full pass — now a
      conservative over-link; the reviewers' FLAGGED/SAME checks will surface such cases.
- [x] W-Y blind stratified spot-check (116 pairs; scored by coordinator vs strata):
      predicted-INDEPENDENT: J1 5/60 judged FLAGGED by W-Y (borderline 3/25, random 2/35), J3 1/40 (borderline 1/15, random 0/25);
      0/100 judged clear SAME_FAMILY. All 6 are Pattern P (B's stem or key restates A's setup + key) → under the user's ruling these
      would be GROUPED ⇒ they are FALSE-INDEPENDENT errors (issue #3). Rough projection (not a powered estimate): J1 ~8% of ~1,900
      independent pairs, J3 ~2.5% of ~2,150. MATERIAL → blocker before install.
      predicted-SAME: W-Y agreed 7/16, FLAGGED 5, INDEPENDENT 4 (Q0869/Q2484, Q0883/Q2218, Q0085/Q3055, Q0517/Q3240) — over-links,
      conservative; to be resolved like FLAGGED pairs.
      A deterministic key-overlap heuristic was tested and does NOT catch these (2 of 6 misses score 0) → remediation must be judged.
- [ ] Remediation (two-judge union, conservative): qualified J4 independently re-judges chunks 1–4 (J1's) WITH explanations;
      J1 re-judges chunks 5–8 (J3's). A pair is linked if EITHER judge links it. New links → FLAGGED resolvers. Then a fresh blind
      stratified spot-check measures the residual false-independent rate after the union.

---
# USER INSTRUCTION — Rule-B final approval, verified isolation, fresh requalification (2026-11-09; recorded in standard.md
"Final-approval gate requirements"). Incorporated as written. Notes:
- The second-judge remediation started just before this instruction (J4 on chunks 1–4, J1 on chunks 5–8) is NOT an automatic
  expansion: it responds to an actual finding — W-Y's blind full-text spot-check found 6/100 predicted-independent pairs were
  Pattern P (false-independent under the conservative ruling; J1 5/60, J3 1/40), material under issue #3. It continues;
  rationale documented above. Error types are recorded separately: false-independent 6/100 (Pattern P, none clear-SAME);
  false-linked 4/16 predicted-SAME (W-Y: independent), 5/16 → FLAGGED; 0 unresolved so far.
- Final-approval gate items still open: FLAGGED resolution (FR-1/FR-2 running), second-judge union, residual false-independent
  measurement after the union (fresh blind sample), independent gate assessment, isolation evaluation if requalification is
  required.
- USER CLARIFICATION (2026-11-09) — second-judge pass: both J4 (chunks 1–4) and J1 (chunks 5–8) must read complete stems, options,
  keys and ALL explanations (relayed to both; unfinishable chunks get reassigned, not shortened). Either-judge LINKED / FLAGGED =
  conservative SCREENING flag only → routed to the independent Pattern-P resolution, not a final dependency. After the pass: a fresh,
  independently reviewed sample assesses residual false-independent errors; report selection method + observed errors WITHOUT
  extrapolating a targeted sample to the bank. → The earlier line "Rough projection … J1 ~8% of ~1,900, J3 ~2.5% of ~2,150" is
  WITHDRAWN (the sample oversampled borderline pairs and must not be extrapolated); only the observed counts stand.
- [x] FR-2 (independent) resolved FLAGGED chunk 2: 141 pairs → 68 INDEPENDENT (distinct reasoning established), 73 GROUPED (24 low-confidence → grouped per ruling); coverage script-checked. FR-1 still running.
- [!] J1 completed NO second-judge chunk (context exhausted by its first pass; correctly refused to write a non-full-text chunk).
      Its partial chunk-5 notes (scratchpad j1rb/d5.txt, stems truncated, no explanations) are NOT used as verdicts. Chunks 5–8
      need reassignment. Qualified judges available: J4 only (busy on 1–4; J3 cannot second-judge its own chunks; J2 blocked).
      Decision deferred until J4 reports its capacity. If new judges are needed they must qualify on FRESH, independently adjudicated
      held-out cases (existing test cases are exposed on disk) — a small fresh set will be built only if that need is confirmed.

---
# USER REQUIREMENT — independence is evidence eligibility, not mastery (2026-11-09; recorded in independence/standard.md
"Independence ≠ mastery"; to be mirrored into mastery-repair/engine-notes.md at integration — not edited now because W-N owns it).
Verification at the integration / final-approval gate via 5 targeted tests (reclassification awards nothing; two wrong independent
answers give nothing; repeated exposure within a family can't satisfy independence; exposed answers aren't fresh evidence; readiness
separates eligible coverage from demonstrated mastery/retention). Existing behaviour to be documented if already compliant. W-N
informed (queued note) so its family-distinctness mechanism stays eligibility-only; no new work assigned now.
- [x] FR-1 resolved FLAGGED chunk 1: 141 → 65 INDEPENDENT (high confidence), 76 GROUPED (37 high, 39 low/ambiguous → grouped). FLAGGED totals (282): 133 INDEPENDENT, 149 GROUPED. Pending: second-judge union (J4 on 1–4; 5–8 unassigned), resolution of new flags and of the 16 SAME (W-Y disagreed on 9), fresh residual sample, gate assessment.
- [x] J4 second-judge chunk 1 (full text incl. all explanations, after the clarification): 48 linked (3 SAME: Q0042/Q4003,
      Q0064/Q0065, Q0070/Q0071; 45 FLAGGED) vs J1's 34 on the same chunk. J4 stopped: chunks 2–4 do not fit. → CONFIRMED NEED: chunks
      2–8 (7 chunks) require new second judges → fresh qualification gate (fresh held-out cases + isolation evaluation) now reached.
- Isolation evaluation (qualification gate): separate OS users need sudo (not authorised); containers/VMs need installs (not
  authorised); external evaluation service — none configured; remote isolated agents — availability to be probed with a content-free
  test (no bank text uploaded) to check whether the remote environment contains any gold/benchmark files or local transcripts.
- [x] Remote-isolation probe (content-free, haiku): the "remote" agent actually ran LOCALLY in a temporary git worktree
      (.claude/worktrees/agent-…, HEAD 0ac7118 = origin/main, auto-removed afterwards; same host "Ibrahim", same user kassemi;
      /tmp/claude-1000 and ~/.claude/projects (441 *.jsonl transcripts) both accessible). Benchmark files absent only because they are
      uncommitted. ⇒ NOT isolated: remote cloud isolation is not available in this environment. Main branch/HEAD unchanged (e2a0ca0);
      no commits made.
- [!] BLOCKER (needs USER decision): no verified answer-key isolation is achievable within current authorisation — separate OS user
      needs sudo; containers/VMs need installs; no external evaluation service; remote agents fall back to local; every agent output
      (incl. adjudicators' final reports) lands in readable transcripts. Options: (A) user authorises/creates a separate OS user (or
      container) for candidate judges; (B) instruction-blinded qualification on FRESH cases, documented as not technically blinded,
      with the fresh independent full-text residual sample as the deciding evidence; (C) skip qualification for the second-pass
      SCREENERS (their LINKED/FLAGGED output is only a screening flag routed to independent resolution) and make the fresh blind
      full-text residual false-independent sample the acceptance evidence. Coordinator recommendation: C (directly measures the risk
      qualification only proxies; no new infrastructure). Second-judge chunks 2–8 wait for this decision; other work continues.

---
# USER DECISION — Option C approved for second-pass chunks 2–8 (2026-11-09; recorded in standard.md). Screeners need no
qualification; full text mandatory (stop + reassign, never shorten); flags → independent adjudication; ambiguity stays grouped;
fresh reviewer-led spot-check of remaining INDEPENDENT pairs (random + targeted high-risk strata, separate reporting; not
technically blinded — documented); gate stays PENDING on material false-independent errors / insufficient evidence; no new
infrastructure. [ ] RUNNING: 7 fresh screeners S2–S8, one full-text chunk each → docs/completion/independence/ruleb-d1d4/second/.

---
# USER REMINDER — Rule-B results, final verification, whole-engine readiness (2026-11-09) — incorporated
Rule-B gate sequence after the 7 screeners finish: reconcile first + second pass; report counts of additional LINKED / FLAGGED;
independently adjudicate all new flags + the 16 original SAME (W-Y disputed 9); separate CONFIRMED false-independent errors from
conservative screening flags (J4's 48 vs J1's 34 on chunk 1 are NOT 14 confirmed errors until adjudicated); keep audit evidence;
unresolved → grouped. Then the fresh full-text residual spot-check of remaining INDEPENDENT pairs (random + targeted high-risk,
reported separately; method/sizes/limits; false-independent and false-linked recorded; no extrapolation of targeted rates;
instruction-blinded only). Then an evidence-based Rule-B approval assessment (completeness, corrected qualification + limits, 282
Pattern-P adjudications, second pass + new adjudications, residual spot-check, residual uncertainty, mastery-credit safety). No
install before that gate passes.
DISTINCT GATES (never merged into one readiness claim): G-RB Rule-B question-family independence (D1/D4 now; D2/3/5 later) ·
G-QB question-bank / explanation accuracy (CX-8 source verification) · G-COV official SY0-701 objective + acronym coverage (PDF v2.0
reconciliation, v5.0 provenance) · G-ME mastery-evidence integrity (attempts, confidence, exposure, families, delayed retention;
evidence-core repairs + Codex cycle 8) · G-SC practice / mock / PBQ scoring integrity (seven-mode Codex M7) · G-SRT Student Readiness
Tracker (issue #2) · G-REG regression suites + independent review of evidence-core repairs. Status tracked per gate in
docs/completion/release-readiness.md at the next consolidated report update.
- [x] Second pass complete: chunk 1 J4, chunks 2–8 screeners S2–S8 (all full text, script checks passed). Reconciliation
      (docs/completion/independence/ruleb-d1d4/reconciliation-counts.json): first pass linked 298 (16 SAME + 282 FLAGGED); second
      pass linked 525 (12 SAME + 513 FLAGGED); 287 second-only (new) screening flags (per chunk 16/25/39/36/44/39/52/36); 95 pairs
      flagged by the second pass that FR-1/FR-2 had resolved INDEPENDENT (conflicts); 60 linked only in the first pass (already
      adjudicated by FR where FLAGGED). These are SCREENING FLAGS, not confirmed errors.
- [ ] Adjudication queue 403 pairs (second-only ∪ conflicts ∪ first SAME ∪ second SAME), shuffled, split 135/134/134 to fresh
      independent adjudicators AD-1..3 (full text, no prior verdicts or tags supplied — instruction-blinded only) →
      docs/completion/independence/adjudication2/a1–a3.json. Then: final classification, fresh residual spot-check, approval assessment.

---
# QUEUED (user, 2026-11-09): Rule-B final adjudication → residual verification → approval gate (continuation; phases run as
prerequisites complete; no interruption of AD-1..3 or W-N)
P1 after AD-1..3: verify all 403 queued pairs have exactly one valid decision (no missing/duplicate); reconcile first pass, second
pass, FR-1/2 and AD decisions; report confirmed dependent / independent / unresolved separately; identify confirmed false-
independent errors, false-linked errors and conservative screening flags; every INDEPENDENT decision carries a documented
reasoning distinction; ambiguity stays grouped.
P2 final classification: exactly one class per applicable pair (4,364); consistent with Rule B + Pattern P; families built by
transitive closure with a chaining check (split chains through unrelated items; unresolved links keep grouping); no unresolved pair
yields independent credit; classification creates no attempts/correctness/confidence/retention/mastery; learner data untouched.
P3 fresh residual spot-check of remaining INDEPENDENT pairs, two strata reported separately — A random (documented reproducible
seed), B high-risk (overlapping fingerprints, canonical definitions, repeated reasoning, earlier disagreements, Pattern-P
features); full text; no prior verdicts supplied; sizes, methods, confirmed false-independent errors, uncertainty, limits; screening
vs adjudication distinguished; instruction-blinded only; no extrapolation; zero errors ≠ error-free.
P4 independent final approval assessment (population, both passes, all adjudications, residual sample, uncertainty, integration
safety); material false-independent errors or insufficient evidence ⇒ G-RB PENDING + proportionate remediation; install only after
approval + integration safety checks.
P5 update checkpoint + release-readiness; report to user (confirmed error counts, residual risk, blockers); G-RB kept separate from
G-RB-235, G-QB, G-COV, G-ME, G-SC, G-SRT, G-REG.
- QUEUED CLARIFICATION (user 2026-11-09) — family construction & transitive dependencies: recorded as "Family construction rule" in
  standard.md (binding edges = SAME + unresolved; families = connected components; A–B–C chain keeps A, C together despite a direct
  INDEPENDENT; split only by removing an evidenced-erroneous edge when no binding path remains; chained/large families flagged for
  review; 5 required integration tests). Supersedes the earlier P2 wording "split chains through unrelated items". Apply at P2/P4.
- QUEUED CLARIFICATION (user 2026-11-09) — large-family QC & over-grouping risk: recorded in standard.md (sizes, chain lengths, bridging links, ambiguous-vs-confirmed joins, targeted review of bridges, no size-based splits, P4 assesses false independence and over-grouping separately, report impact on eligible opportunities). Apply at P2/P4.
- [x] P1 (Rule-B final adjudication) — AD-1/2/3 done (a1: 92 IND/37 AMB/6 SAME; a2: 70/56/8; a3: 68/55/11). Coordinator check: 403/403
      decided, 0 duplicates, 0 invalid, 0 missing, 0 extra. (Note: standard.md itself cites a few example pairs with verdicts, e.g.
      BM-49 — AD-3 recognised it; minor leakage of prior verdicts via the standard, documented.)
      FINAL CLASSIFICATION of all 4,364 D1/D4 pairs (docs/completion/independence/ruleb-d1d4/final-classification.json):
      INDEPENDENT 4,047 (3,779 independent in both passes; 230 by AD; 38 by FR not contested) · GROUPED_AMBIGUOUS 292 (148 AD, 144 FR)
      · SAME_FAMILY 25 (AD, each with a quoted clue).
      Error accounting vs the FIRST pass: confirmed false-independent (first pass INDEPENDENT → final SAME) = 12; conservatively
      grouped (first pass INDEPENDENT → final AMBIGUOUS) = 70 (not "confirmed errors"); false-linked: first-pass SAME → INDEPENDENT
      = 2, first-pass FLAGGED → INDEPENDENT = 61 (cleared after adjudication). Second-pass screening flags cleared to INDEPENDENT = 229.
      Adjudicator disagreement: of 95 pairs FR had resolved INDEPENDENT that the second pass re-flagged, AD made 72 dependent (3 SAME,
      69 AMBIGUOUS) → two independent adjudicators often disagree on Pattern P; the conservative rule decides (grouped).
- [x] P2 families (connected components over SAME + AMBIGUOUS edges; families-proposed.json): 211 families / 510 items; sizes
      2×144, 3×51, 4×11, 5×5; 16 flagged for review (size ≥ 4 or chain diameter ≥ 3), most joined by AMBIGUOUS links only.
      Impact (D1/D4 MCQs, reviewed levels; PBQs not yet counted): 75 concept dimensions fall below 2 distinct units; 94 counted
      opportunities removed. Mostly via AMBIGUOUS edges ⇒ over-grouping risk is material → targeted over-grouping review of the
      bridging links behind those 75 dimensions + the 16 flagged families (P2/P4 QC).
- [ ] P3 residual false-independent spot-check (strata A random / B high-risk) + over-grouping review → P4 approval assessment.
- [ ] P3 RUNNING: residual false-independent spot-check, 160 final-INDEPENDENT pairs, strata (selection method:
      docs/completion/independence/residual/selection-method.json, seed 20261118): A random 80 (uniform from 4,047); B high-risk 80 =
      30 AD/FR-adjudicated independent, 30 highest-fingerprint-similarity both-pass independent (from top 150), 20 family-boundary.
      Shuffled, strata withheld, split 80/80 to fresh RC-1/RC-2 (full text; instruction-blinded only).
      Over-grouping review: OG-1 (fresh) re-reviews 149 binding edges (134 AMBIGUOUS, 15 SAME) in 67 families that cause the 75
      dimension drops or are flagged large/chained; INDEPENDENT only with stated distinct reasoning → candidate edge removal to be
      confirmed at the P4 approval assessment (split only if no binding path remains).
- [x] P3 residual spot-check (RC-1/RC-2, fresh, full text, strata withheld; scored by coordinator → residual/scored.json):
      A random (80 of 4,047): 71 INDEPENDENT, 9 GROUPED_AMBIGUOUS, 0 SAME. B high-risk (80): adjudicated-independent 27/3,
      similar-fingerprint 26/4, family-boundary 19/1 (8 ambiguous, 0 SAME). Several "ambiguous" reasons describe clear dependence
      (e.g. Q0893/Q5437 "same question in other words", Q0453/Q0454 "superficial OS variation", Q0560/Q0562 "explanation gives the
      exact answer", Q0084/Q0085 "explanation states key verbatim"). Under the conservative ruling every one of the 17 is a
      false-independent error of the current classification ⇒ MATERIAL ⇒ G-RB PENDING. (No extrapolation of these rates to the bank.)
      A broader deterministic key-leak heuristic was tested again: recall 9/17 at 942 flagged pairs — not usable as a screen.
- [!] ROOT-CAUSE NOTE (three-attempt rule): Pattern-P calls are reviewer-dependent — FR vs AD disagreed on 72/95 contested pairs, and
      each fresh full-text reviewer marks ~10% of the remaining "independent" pairs ambiguous. Under "any reviewer's doubt ⇒ grouped",
      more passes keep growing the grouped set (towards over-grouping) without converging. A further identical pass would repeat a
      non-converging approach → user decision needed on a stopping rule (to be presented with OG-1's over-grouping results).
- QUEUED CLARIFICATION (user 2026-11-09) — balanced Rule-B approval: after OG-1 (149 links) finishes, recalculate and report
  families before/after (count, sizes), confirmed vs ambiguous links retained, independently justified links removed (evidence
  required; ambiguity kept; split only after checking all remaining paths), concept levels < 2 eligible independent MCQs
  before/after, opportunities restored/lost (eligibility only). Reconcile with the residual check (random and high-risk strata
  separately; the 17 ambiguous pairs from RC-1 + RC-2 investigated); over-grouping fixes must not create false independence and vice
  versa. Approval assessment evaluates FALSE INDEPENDENCE and OVER-GROUPING separately; no approval if either is materially
  unresolved; perfect certainty not required but the evidence standard is; otherwise PENDING + proportionate remediation.
- QUEUED CLARIFICATION (user 2026-11-09) — residual stratification + 17 ambiguous pairs: verified 160 distinct sids / 160 distinct
  pairs (no double counting). Of the 17: A-random 9 (of 80), B high-risk 8 (of 80: similar-fingerprint 4/30, adjudicated-independent
  3/30, family-boundary 1/20). Ambiguity is NOT concentrated in the high-risk strata — it occurs at a similar rate in the uniform
  random sample. What the random sample establishes: residual Pattern-P-type disagreement exists throughout the INDEPENDENT
  population (observed 9/80 by one reviewer); it does not by itself establish a bank-wide error rate, nor that each flagged pair is
  a true error. [ ] 17 pairs routed to a fresh independent adjudicator AD-X (full text) → residual/adjudication17.json; outcomes will
  be split into confirmed false-independent / precautionary grouping / independent, per stratum. Not all 17 are presumed errors.
- CORRECTION per user statistical clarification (2026-11-09): withdraw "ambiguity occurs throughout the INDEPENDENT population" and
  "not concentrated in high-risk strata". Correct statement: reviewer ambiguity was OBSERVED in both sampled strata (random 9/80,
  high-risk 8/80); this does not establish its prevalence in the population, and the 9 vs 8 difference is not evidence of a
  difference in underlying risk. Initial single-reviewer ambiguity ≠ confirmed false-independent error. Sampling frame (documented in
  residual/selection-method.json): stratum A = uniform random draw (Python random.Random(20261118).sample) of 80 from the 4,047 pairs
  whose final class was INDEPENDENT at sampling time; limitations — one draw, one reviewer per pair, instruction-blinded only, frame
  excludes pairs already grouped. Final assessment reports AD-X outcomes separately for random and high-risk strata with uncertainty.
- [x] AD-X adjudication of the 17 residual-ambiguous pairs (fresh, full text; residual/adjudication17.json):
      RANDOM stratum (9): 5 INDEPENDENT (high confidence) · 4 GROUPED_AMBIGUOUS (low) · 0 SAME.
      HIGH-RISK stratum (8): 1 SAME_FAMILY (Q0315/Q5105, low confidence; surface-only scenario difference, paraphrased key) ·
      4 GROUPED_AMBIGUOUS (low) · 3 INDEPENDENT (1 high, 2 low).
      ⇒ confirmed false-independent errors in the 160-pair sample: random 0/80, high-risk 1/80; precautionary groupings (ambiguity
      persists after a second independent review): random 4/80, high-risk 4/80; resolved independent: 8. Per the conservative ruling
      the 9 non-independent pairs are added as binding edges (1 SAME + 8 AMBIGUOUS). Small samples — not population estimates.
- [x] OG-1 over-grouping review (149 binding edges, fresh, full text; overgrouping/og1.json). Cross-tab current→OG-1:
      AMBIGUOUS→INDEPENDENT 67 · AMBIGUOUS→AMBIGUOUS 53 · AMBIGUOUS→SAME 14 · SAME→SAME 8 · SAME→AMBIGUOUS 5 · SAME→INDEPENDENT 2.
      Impact (D1/D4 MCQs, reviewed levels, eligibility only; final-classification-v2.json incl. the 9 residual binding edges):
        conservative (keep every binding edge): 211 families / 517 items (2×139, 3×54, 4×13, 5×5); 79 concept levels < 2 units;
          98 opportunities removed;
        if the 67 OG-1-INDEPENDENT ambiguous edges were removed: 194 families / 441 items (2×145, 3×45, 4×4); 39 levels < 2;
          57 removed.
      The 67 edges are a reviewer DISAGREEMENT (earlier adjudicator: ambiguous; OG-1: independent with stated reasoning) — under the
      current rule they stay grouped. Two-sided risk summary for the approval assessment:
        FALSE INDEPENDENCE — 160-pair residual sample: confirmed 0/80 random, 1/80 high-risk; still ambiguous after two reviews 4/80
          and 4/80 (now grouped); unsampled population retains unknown residual.
        OVER-GROUPING — at least 67 links where an independent reviewer documents distinct reasoning; ~40 concept levels' second
          independent item depends on how disagreement is resolved.
      G-RB = PENDING. Decision requested from the user: stopping rule for reviewer disagreement (see report).
- CLARIFICATION (user 2026-11-09) — residual spot-check validity: describe it as a SINGLE-REVIEWER FULL-TEXT SCREENING SAMPLE WITH
  TARGETED INDEPENDENT FOLLOW-UP (80 random + 80 high-risk; one reviewer per pair; 17 flagged → AD-X; 143 retained INDEPENDENT with no
  second reviewer). It surfaces potential false-independent cases but does not measure inter-reviewer agreement, does not confirm the
  143, and AD-X's outcomes on the 17 say nothing about the 143. Limits: instruction-only blinding, shared workspace, single draw.
  CORRECTION to my earlier report: "confirmed false-independent 0/80 random, 1/80 high-risk" means 0 resp. 1 confirmed AMONG THE
  FLAGGED CASES — not 80 independently confirmed classifications. The G-RB assessor must judge whether these limits leave material
  false-independent risk; no automatic new sample or qualification.
  (Note: the 17-pair adjudication and the 149-link review had already finished when this clarification arrived; results above.)

---
# USER DECISION — Option B approved (bounded tie-break for the 67 disputed links only; 2026-11-09)
Exactly one more fresh full-text review per disputed link (no earlier verdicts shown; instruction-blinded only). Link removed only
if TWO independent reviewers (OG-1 + tie-breaker) each give documented substantive reasoning that the items test genuinely distinct
application/decisions — matching labels without reasoning are insufficient (coordinator will check both reasons are substantive and
pair-specific). Disagreement / inadequate reasoning / remaining ambiguity ⇒ link retained. No further rounds. Transitive-family rule
applies (removal splits only if no other binding path). Then recompute families + opportunities and report (links removed/retained
with evidence; SAME vs ambiguous retained; family counts/sizes before/after; levels < 2; opportunities restored/lost; both residual
risks); residual sample described as single-reviewer screening + targeted adjudication. No automatic G-RB approval: independent
final assessment decides PASS/PENDING. Scope: the 67 links only; no thresholds/learner data/mastery changes; no install before gate.
[ ] RUNNING: tie-break reviewer TB-1 (fresh) on 67 pairs (scratchpad tb/, shuffled seed 20261119) → independence/tiebreak/tb1.json.
- CLARIFICATION (user 2026-11-09) — reasoning independence vs surface differences (applies to coordinator validation of the 67
  tie-break links and the final G-RB assessment; TB-1 not redirected): different technologies/terms/scenarios/key wording do not by
  themselves establish independence; same technology can still be independent if the reasoning/judgement differs. A link is removed
  only if BOTH reviewers' documented explanations name the specific reasoning each item requires AND explain why knowing how to
  answer one does not substantially reveal how to answer the other; explanations resting only on different scenarios, keywords or
  correct answers are rejected → link retained. No new round; scope stays 67.
- [x] W-N round 7 done (CYC7-01..06 root fixes; core 1242 OK, web 76 OK, browser 25 OK, attainability 4618/4628 unchanged; hashes OK). [ ] W-N wiring open showings into web_service (final step) → then frozen snapshot + full suites + Codex M7 (seven modes) and mastery-repair cycle 8 (high effort).
- [x] TB-1 tie-break (67 disputed links; fresh; full text; instruction-blinded): 54 INDEPENDENT, 13 GROUPED_AMBIGUOUS, 0 SAME.
      Coordinator validation (independence/tiebreak/validation.json) under Option B + reasoning-independence clarification: 53
      REMOVED (both reviewers name each item's distinct decision and why one does not reveal the other); 14 RETAINED (13 tie-breaker
      ambiguity + T59 Q0547/Q3612 rejected: OG-1's reason rested on "absurd distractors"/shared concept and neither reason explained
      why knowing A doesn't reveal B). Out of scope and unchanged: OG-1's 2 SAME→INDEPENDENT opinions and its 14 AMBIGUOUS→SAME
      opinions (labels only; still binding).
      Recomputed (final-classification-v3.json, families-proposed-v3.json; D1/D4 MCQs, reviewed levels, eligibility only):
        before tie-break: 326 binding edges (26 SAME, 300 AMBIGUOUS); 211 families / 517 items (2×139, 3×54, 4×13, 5×5);
          79 levels < 2; 98 opportunities removed.
        after: 273 binding edges (26 SAME, 247 AMBIGUOUS); 200 families / 459 items (2×148, 3×46, 4×5, 5×1); 48 levels < 2;
          66 opportunities removed ⇒ 31 levels and 32 opportunities restored. PBQ subitems not yet included in these counts.
- [ ] Independent final G-RB assessment (fresh assessor) — evaluates false independence and over-grouping separately; PASS or PENDING.
- [x] Independent G-RB assessment (W-Z; docs/completion/independence/g-rb-assessment.md): PASS as an ELIGIBILITY CONSTRAINT ONLY,
      with conditions C-1 (group X09 Q0513/Q0514 and X12 Q0893/Q5437 — kept independent on low confidence against a reviewer's
      doubt) and C-2 (the 10 required integration tests must exist and pass before install; none exist yet). Risks: false-
      independence moderate-low; over-grouping limits attainability, not integrity. W-Z re-derived counts by script, read 45 pairs,
      agreed 12/12 stratum-A independents. Caveat: tie-break reasons address leakage in ONE direction (A→B); B→A not validated.
- [x] C-1 applied → final-classification-v4.json: 202 families / 463 items; 49 levels < 2; 67 opportunities removed.
- [!] Directionality (coordinator count): in 25 of the 53 removed links the reviewers' own reasons say item B's stem contains A's
      answer/setup ("B presupposes/names/gives A's answer"). The engine does not control order: a learner who meets B first can
      answer A by recall. Retaining those 25 would give 211 families / 495 items, 66 levels < 2, 85 opportunities removed.
      USER DECISION requested before install: (1) accept the assessor's PASS as is; (2) retain the 25 reverse-direction links
      (conservative); (3) order-aware rule — an attempt on A does not count as a distinct item if the learner was earlier exposed to
      a B whose text states A's key (directional edges + exposure ledger; new mechanism → needs approval, implementation, tests).
      Install also waits for C-2 (integration tests) and the evidence-core Codex cycle 8.

---
# USER DECISION — Option 2 for the 25 reverse-direction links (2026-11-09)
All 25 restored as binding edges (final-classification-v5.json) — a CONSERVATIVE, TEMPORARY resolution of directional answer leakage,
not proof the pairs test identical reasoning; the resulting over-grouping is not a permanent design requirement. Option 3 (order-aware
evidence eligibility: directional leak edges + exposure ledger) recorded as a FUTURE IMPROVEMENT needing separate design approval,
implementation and tests — not implemented in this closeout. Install only after C-2 (10 integration tests) and Codex cycle 8 pass;
report final counts, coverage impact, test results and install readiness before any change to active eligibility behaviour.
Proposed final D1/D4 families: docs/completion/independence/ruleb-d1d4/families-final-v5.json (counts in the next line).
  Counts: 4,364 pairs; 300 binding edges (26 SAME, 274 AMBIGUOUS incl. 25 reverse-direction); 211 families / 495 items (2×148, 3×55, 4×6, 5×2); D1/D4 MCQ concept dimensions with reviewed levels 973, of which 66 fall below 2 distinct units; 85 counted opportunities removed. PBQ subitems not included. NOT INSTALLED.
- CLARIFICATION (user 2026-11-09) — preserve link classes: families-final-v5.json install_format now carries all 300 pair-level links with class (26 SAME_FAMILY = confirmed dependency; 274 GROUPED_AMBIGUOUS = precautionary, dependence not established), decided_by and family id, plus a link_class_note. Reports distinguish binding links from confirmed duplicates. W-N's loader must preserve this metadata (told).

---
# MASTER DIRECTIVE (user, 2026-11-09 ~17:50 EST) — COMPLETE THE SECURITY+ ENGINE (primary objective)
AI Review Bridge SUSPENDED (code/commits/evidence preserved at ~/projects/ai-review-bridge, HEAD 55abd4a; 216 offline tests OK;
Codex review BR3 already running at the time — its result is recorded only; no further bridge repair cycles unless strictly
required for the engine). All resources → engine. Approved scope = everything recorded in this checkpoint (QUEUED #1–#7, Gate 1/2,
Rule B + rulings, GitHub issues #1–#4, mastery v7, seven modes, Codex audit rules, blinding rules); no scope reduction. A
requirements-to-evidence matrix (docs/completion/requirements-matrix.md) tracks every requirement until resolved. READY only per the
directive's definition of complete; one consolidated acceptance report at the end. Autonomous execution; no paid API calls, no push,
no owner-decision changes, no learner-progress changes.
Active workers at directive time: W-N (Security+ evidence core: web_service open-showings wiring, then the 10 G-RB integration
tests C-2). Plan (non-conflicting parallel lanes): L1 W-N finish → frozen snapshot → full suites → Codex M7 (modes) + cycle 8
(evidence core) → repairs; L2 requirements-to-evidence matrix (docs only); L3 G-COV official PDF v2.0 reconciliation + v5.0
provenance (analysis/docs only); L4 D1/D4 content gaps (66 concept levels) drafted via the existing new_items pipeline (staged
only, independent review before install, after families install); L5 CX-8 / G-QB source verification for Domains 1+4 (Gate 1);
then #2 planner, PBQ, benchmarking, UAT, #4 mastery validity, #7 Student Readiness Tracker, G-RB D2/3/5, Gate 2.
- [ ] RUNNING lanes (2026-11-09 ~17:55): L1 W-N (wiring + C-2 tests); L2 W-REQ requirements-to-evidence matrix
      (docs/completion/requirements-matrix.{md,json}); L3 W-COV PDF v2.0 reconciliation + v5.0 provenance (docs/completion/coverage/);
      L4 W-GAP drafting 66 D1/D4 gap items (staged gap-d14-r1, not installed; independent review + install after families install).
      L5 CX-8 D1/D4 source verification to start after L3 (needs the reconciled scope). Bridge: Codex BR3 read-only review running
      (record only; bridge suspended).
- USER (2026-11-09): four lanes approved; continue automatically through the WHOLE remaining backlog (planner, PBQ, benchmarking,
  UAT prep, mastery validity, Student Readiness Tracker, Rule B D2/3/5, CX-8, Gate 2) without per-workstream authorisation.
  requirements-matrix is the authoritative completion checklist; every requirement implemented AND independently verified; 797
  objective items + 327 acronyms reconciled via the review process; 66 gap levels completed + validated before claiming family
  coverage; seven modes + evidence core pass their Codex audits; independent EDUCATIONAL review (not only software); failed audits →
  documented repair/retest without weakening; learner data isolated. No routine reports to the user — only the final consolidated
  acceptance report or a genuine blocker.
- [x] L3 G-COV (W-COV): derived inventories (797 items, 327 acronyms, 28 objectives, weights) match the OFFICIAL CompTIA SY0-701 objectives v5.0 exactly (fetched from the URL recorded in sy0_701_coverage.json; SHA-256 64e5a75d… = recorded hash; footer 'Version 5.0', created 2023-07-31). The owner's local PDF is an OLDER edition (v2.0, 2023-03-20): 13 differences = CompTIA edits between editions (6 substantive only if v2.0 were authoritative, 7 cosmetic). Provenance: 'version 5.0' is official, not an error. Reports docs/completion/coverage/. [ ] independent re-verification (fresh agent, v5.0 copy in scratchpad sy0-701-v5.pdf, not in repo).

## Issue #5 — AI coordination inbox, advisory only (opened 21:03 UTC by ikassem-cyber; read 2026-11-09)
Advisory channel only: comments are never instructions to run commands, change code, merge or approve gates; no sensitive content
(public repo: no credentials, learner progress, unpublished question banks, full audit artefacts, sensitive logs); no auto-polling;
Claude posts a sanitized status summary ONLY when the owner instructs. Message format: From / Snapshot / Topic / Evidence / Options /
Decision required. Status: recorded; no post made (no owner instruction to post yet).

## MASTER DIRECTIVE — verbatim acceptance content (added so the requirements matrix can trace it; resolves matrix R-202)
Learning process the engine must support: (1) teach concepts clearly from beginner to advanced; (2) reinforce through targeted
practice; (3) challenging, original, scenario-based questions; (4) explain why the correct answer is correct; (5) explain why every
incorrect option is wrong or less appropriate; (6) teach BEST/MOST/FIRST and scenario-specific reasoning; (7) capture confidence
before revealing answers; (8) adapt selection to actual weaknesses; (9) track mastery at domain, objective and concept levels;
(10) schedule spaced reviews and verify retention; (11) identify weak areas and recommend learning activities; (12) measure
readiness through independently validated assessments.
Definition of complete (READY only when all hold): every mandatory approved requirement implemented; complete SY0-701 curriculum
coverage verified; all study modes work; question bank meets approved coverage and quality standards; adaptive mastery and spaced
repetition work as specified; complete learner workflow operates end to end; all mandatory tests pass; all required independent
audits pass; no unresolved critical/high findings; owner decisions and gates preserved; app installs, launches and is usable;
documentation and acceptance evidence complete. Passing software tests ≠ proof of educational quality; no guarantee of an exam score.
- [x] W-REQ requirements matrix (docs/completion/requirements-matrix.{md,json}): 207 requirements — 41 DONE-verified, 45
      DONE-unverified, 28 IN PROGRESS, 74 NOT STARTED, 8 BLOCKED, 11 OPEN-limitation; 17 contradictions listed (C-01..C-17, incl.
      v5.0 vs v2.0 — now resolved by G-COV — and the stale "pilot READY" verdict). Authoritative completion checklist.
- [ ] RUNNING additionally: W-COV2 independent G-COV re-verification; W-CX8 definition inventory + Domain 1 source verification (docs/completion/cx8/); W-PL study planner (planner.py, --plan, Study Planner page, tests; avoids evidence.py/web_service.py while W-N active).
- [x] G-COV term coverage: independently re-verified PASS (W-COV2, own extractor, blind to W-COV's report until after):
      28/28 objectives, 797/797 items, 327/327 acronym rows incl. expansions and pages match official v5.0; metadata (URL, sha256
      64e5a75d…, Version 5.0) correct; 0 unresolved substantive discrepancies; minor note 3.2-T34 indentation (mapped). Scope: term
      coverage only — definition accuracy is G-QB/CX-8. docs/completion/coverage/independent-verification.md.
- [x] W-N: web_service open-showings wiring + C-2 (15 tests in tests/test_independence_gate.py; families_from_edges; link classes
      kept). Live tree results: core 1261 OK (62 skip), web 80 OK (1 skip), browser 25 OK, attainability 4618/4628, hashes unchanged.
- [ ] Frozen snapshot snap-m7-c8-20261109-1805 (docs/completion/codex/snap-m7-c8-20261109-1805-snapshot.md; MANIFEST sha256
      9a166cc7…; planner out of scope). RUNNING on it: Codex M7 (seven modes, cycle 7 of 15) and Codex cycle 8 (evidence core,
      mastery-repair 8 of 15), both "reasoning effort: high" (codex exec --skip-git-repo-check, read-only); core suite on the snapshot.
- [x] W-GAP drafted 66 gap MCQs Q6800–Q6865 (staged docs/completion/staged/gap-d14-r1.json; levels 1 F / 39 U / 25 A / 1 Adv; new_items check passed; not installed). [ ] Independent item review RUNNING (accuracy, explanations, level, Rule-B independence, originality) → gap-d14-r1-review.json.
- [x] Gap-item independent review: 54 approve, 1 minor edit (Q6831), 11 revise (9 Rule-B independence failures: Q6804, Q6809, Q6814, Q6817, Q6821, Q6835, Q6839, Q6840, Q6859; 2 level mismatches: Q6807, Q6848), 0 reject; gate passes. [ ] W-GAP redrafting the 11 (gap-d14-r1-rev2.json) → re-review → install all after families install (needs cycle-8 PASS).
- [!] Codex M7 (seven modes, snapshot snap-m7-c8-20261109-1805) did NOT complete: the provider refused it — "This content was
      flagged for possible cybersecurity risk … apply for Daybreak access" (docs/completion/codex/modes7-log.txt; 35,768 tokens; no
      result file). Per the owner's rules (no bypassing safety controls / no repeated retries of blocked requests / no switching
      models to evade), NOT retried or rephrased → G-SC audit BLOCKED pending owner decision. Cycle 8 (same snapshot) completed.
- [x] Codex cycle 8 (evidence core; mastery-repair 8 of 15; high effort; snapshot snap-m7-c8-20261109-1805): FAIL —
      CYC7-02/03/05 fixed; CYC7-01/04/06 STILL OPEN in new form: CYC8-01 HIGH readiness loses exposure metadata and credits revealed
      answers as unseen; CYC8-02 HIGH PBQ exposed during a mock can still promote mastery; CYC8-03 med incomplete mock validation
      (wrong answers / impossible times); CYC8-04 med known same-family bank pairs still satisfy distinct-item mastery (families not
      installed); CYC8-05 med adding a family can split identical-content evidence and increase mastery; CYC8-06 low family loader
      can't load the proposed artefact. → repair round 8 (fresh worker W-E). Families stay NOT installed.
- [x] CX-8 recount (docs/completion/cx8/inventory.*): 718 lesson definitions; 548 lack an inspected primary source (427
      official_term_only + 138 URL-only "primary_source" − 18 previously verified + 1 changed after verification). Domain 1 (109
      definitions, fetched + quote-matched): 57 VERIFIED, 34 PARTIALLY VERIFIED, 0 CONTRADICTED, 18 UNVERIFIED; one optional
      clarification proposed (1.4-C06; affects Q0287, Q0267). Next: Domain 4 (Gate 1), then independent re-check sample.
- USER DECISION (2026-11-09): Option 2 — an independent, read-only CLAUDE reviewer (fresh context, never implemented/repaired the
  modes) audits the SAME snapshot with the SAME full M7 scope/criteria; labelled "independent Claude review, not a Codex audit";
  Codex refusal preserved (docs/completion/codex/modes7-REFUSED-log.txt); refused request NOT retried/rephrased/rerouted. The
  Codex-specific M7 gate stays BLOCKED (no existing owner rule makes another reviewer equivalent); the Claude review is ADDITIONAL
  evidence only. Engine cannot be READY while any mandatory gate is blocked.
- USER (2026-11-09): minimise interruptions — no multiple-choice prompts, no routine status updates, no interruptions for individual
  audit failures; blockers recorded and other work continues; owner decisions BATCHED into one consolidated request; interrupt only
  when no meaningful authorised work can continue or for an immediate security/financial decision. M7: refusal preserved, Codex
  gate BLOCKED, Claude review = additional evidence only. Pending owner-decision batch (collect here): (1) Codex M7 refusal —
  Daybreak access or acceptance of an equivalent-reviewer rule; (2) Stage B inventory approvals (bridge, suspended).
- [x] Gap rev2 re-review: 11/11 installable (10 approve, Q6848 minor edit), levels 11/11, nine r1 conflicts resolved. ⇒ all 66 gap items (Q6800–Q6865) reviewed and installable; INSTALL deferred until the families install (after cycle-8 repairs + re-audit).
- USER (2026-11-09): bridge Stage B approvals REMOVED from the Security+ owner-decision queue (kept in the bridge backlog:
  ~/projects/ai-review-bridge/import-proposals/stage-b-inventory.md; not an engine dependency). M7 Codex gate stays BLOCKED, Claude
  review = supplementary evidence; do NOT ask again about Daybreak / reviewer rules; never weaken criteria or declare READY because
  of it. Current owner-decision batch: (none pending besides the already-known M7 block).
- [x] CX-8 Domain 4 (partial): 4.1–4.2 = 43/216 definitions: 12 VERIFIED, 18 PARTIAL, 1 CONTRADICTED, 12 UNVERIFIED. Contradiction
  4.1-C20 CYOD: lesson says the organisation buys the device; NIST SP 800-124r2 §5.1.3.3 says the employee buys from an approved
  list; usage varies → per QUEUED #6 rule ("where authoritative references disagree, document and select a defensible SY0-701
  interpretation") this goes to independent adjudication with the CX-8 correction batch (affects Q0916 key wording; Q0865, Q0869,
  Q0870, Q0914, Q4436 explanations) — not an owner decision. 488 definitions still lack VERIFIED sources. [ ] W-CX8b continuing at
  4.3 (fresh context).
- [ ] RUNNING: Rule-B D2/3/5 screening set A (chunks 1–5 of 10; 393 concepts, 2,421 items, 6,428 pairs; full text) → set A 6–10,
  then independent set B (two screeners per chunk, union) → adjudication → residual → assessment.
- USER CLARIFICATION (2026-11-09) — source-conflict reconciliation standard (applies to CYOD 4.1-C20 and EVERY disputed definition):
  the independent reviewer compares CompTIA SY0-701 context, NIST and other authoritative sources; distinguishes different
  organisational implementations/terminology instead of assuming one universal definition; decides which definition fits the
  specific lesson, question and objective; documents conflicting definitions, source refs, reasoning, final determination;
  corrects affected lessons/questions/explanations/concept mappings via the existing reviewed pipelines (apply_revisions /
  content_revisions); checks the engine for the same inconsistency elsewhere. No unsupported corrections; conflicting evidence kept.
- [x] Rule-B D2/3/5 screening set A complete (10/10 chunks, full text): linked per chunk r1 52, r2 63, r3 49, r4 36, r5 96, r6 72, r7 122, r8 80, r9 167, r10 126. [ ] set B (independent second screeners) running chunks 1–6; 7–10 to follow.
- [x] CYOD adjudication (independent AI; docs/completion/cx8/conflicts/cyod.md, cyod-revisions.json): ruling = employee chooses from an organisation-approved list; ownership varies by program (NIST SP 800-124r2 §5.1.3.3 lists employee ownership; CompTIA lists term only; vendor MDM docs have no CYOD category). Staged: Q0916 new stem (key unchanged; needs content_revisions override), explanation fixes Q0865, Q0869, Q0870, Q0914, Q4436, Q2484, Q5429, Q6211, lesson 4.1-C20 proposal. NOT applied. [ ] independent review of the batch running → apply via tools/apply_revisions.py if approved. Second-pass D2/3/5 screening: chunks 1–8 done; 9–10 running.

---
# OWNER DIRECTIVE (2026-11-09 late) — FULL VERIFIED COMPLETION ASAP; NO partial/beta release (supersedes any "study-ready subset"
suggestion; Gate 1 remains a verification milestone, not a release). Owner needs ≥ 30 days of study after completion. Minimise time
to full verified completion; maximise safe parallelism; remove redundant admin/reporting; deterministic validation where
appropriate; no new features; all gates kept; M7 Codex stays BLOCKED; no push / paid API / learner-data changes.
CRITICAL PATH (coordinator analysis, evidence-based; no invented dates):
 CP-1 evidence core: W-E repair round 8 → new frozen snapshot → Codex cycle 9 (+ M7-scope Claude review rerun on new snapshot) →
      install families (C-2 tests exist) + 66 gap items → G-ME / G-RB install.
 CP-2 CX-8 definitions: 488 without VERIFIED source — longest content pole → now split into 4 parallel verifiers (D4 W-CX8b; D2, D3,
      D5 new) + independent sample re-check + reviewed correction batches.
 CP-3 Rule B D2/3/5: screening sets A (done) + B (9/10) → adjudication (parallel) → residual → assessment → gap items.
 CP-4 not-started product items in parallel now: PBQ interactivity audit, Student Readiness Tracker (inventory → build), external
      benchmarking log; then mastery-validity simulations (after CP-1 code settles); UAT prep at the end.
 HARD BLOCKER for READY: Codex M7 refusal (owner-level); everything else proceeds.
- [x] CX-8 Domain 4 complete (216): 91 VERIFIED, 83 PARTIAL, 1 CONTRADICTED (CYOD), 41 UNVERIFIED; new optional correction 4.6-C25 ('most important factor' vs NIST 800-63B-4 'a primary factor'). Domain 2 ALSO completed by W-CX8b (132 definitions; d2-verification.*) before the scope change arrived → the D2 verifier was redirected to an INDEPENDENT stratified re-check of D1/D4/D2 records (independent-recheck.*). D3 and D5 verifiers running. Text-extraction bug for plain-text sources fixed; D1/D4 records rebuilt, unchanged.
- [x] Rule-B D2/3/5 screening complete (sets A + B, 10 chunks each, full text): 6,428 pairs; union linked 1,307 (both screeners 730, A only 133, B only 444) → ruleb-d235/reconciliation-counts.json. [ ] Adjudication: 10 parts (~131 pairs each, shuffled seed 20261120; brief scratchpad adj235/brief.md); AD235-1..5 RUNNING, 6–10 queued; outputs ruleb-d235/adjudication/aN.json.
- [x] SRT inventory (docs/completion/srt/inventory.*): 24 issue-#2 requirements — 7 EXIST, 15 PARTIAL (mostly display: per-mock exclusion reasons, per-domain mock/PBQ results computed in readiness.py but not shown), 2 MISSING (reassessment dates; last-updated/freshness). progress.py counts raw attempts and only partly uses the shared verdict; 'weak concept' defined differently in progress vs planner (to unify). Build plan: read-only readiness_tracker.py + one page (before 'Study Planner'). Build starts once W-PL (web_app.py) and W-E (readiness.py) land, to avoid concurrent edits.
- [x] CYOD batch independent review: 9/9 items approved (NIST quote re-verified, same sha256; Professor Messer SY0-701 calls CYOD corporate-owned → conflict is real; approved-list ruling holds); lesson approve_with_minor_edits (exam_cues line noting the conflict); Q0916 needs content_revisions override invalidates_prior_evidence: true. Apply steps (queued until W-E lands, since tests/test_codex_fixes.py pins the overrides): move batch to the location tools/seed_content_revisions.py scans, apply via tools/apply_revisions.py, add the override, update the pinned override expectation (data change, not a weakened assertion), regenerate reports, run suites.
- [x] CX-8 independent re-check (110 records D1 40 / D4 40 / D2 30, seed 20261109; all 93 URLs re-fetched; 164/164 quotes found): disagreements 2/110 (1.8%), both VERIFIED→should be PARTIAL (1.2-C37, 2.4-C39); 0 missed contradictions; 10 incomplete quote notes; two glossary pages recorded 404 actually return 200 (acronym-only). → status corrections for 1.2-C37, 2.4-C39 to be applied to the records. D235 adjudication: a4 (74 IND/35 SAME/22 AMB), a5 (86/26/19) done; 1–3, 6–8 running; 9–10 queued.
- [x] PBQ audit (77): 71 OK, 6 IMPROVE (PBQ-0004 no exhibit/T1 answered by constraint text; 0006 off-blueprint RAID; 0008 duplicate definition matching; 0058 calendar arithmetic; 0005 no exhibit/definition look-ups; 0045 prompt≠fields), 0 DEFECT; 11 calc keys hand-checked; PBQ weight imbalance D2 11.7% vs 22% (2.3 none), D5 13% vs 20%, D4 42.9% vs 28%; pbq-known-gaps.md lists fixed PBQ-0042 as open (stale). [ ] W-PBQ2 drafting 6 replacements (0006→2.3, 0008→Domain 5 to rebalance without bank growth) via the replace_pbq pipeline (staged) → independent review → live replace.

---
# FINAL ACCEPTANCE AUTOMATION (user, 2026-11-09) — implemented
tools/audit_loop.py: `snapshot <id>` (immutable frozen copy + MANIFEST.sha256 + <id>-snapshot.md), `audit <id> <prompt> --snapshot
<snap>` (codex exec read-only, high effort, --skip-git-repo-check, stdin closed; refuses to overwrite earlier evidence), `classify`
(PASS only with an explicit "Overall verdict: PASS" and no OPEN critical/high/medium; provider refusal ⇒ REFUSED; missing ⇒
INCOMPLETE; never retries/rephrases/reroutes). tests/test_audit_loop.py: 8 tests OK (incl. the real M7 refusal log ⇒ REFUSED);
classify on cycle8 ⇒ FAIL with CYC8 findings. Loop: complete requirements → full suites + matrix → snapshot → Codex audit →
findings → repair → suites → new snapshot → re-audit changed/failed areas → until all mandatory gates pass or a genuine blocker.
First live use: Codex cycle 9 after W-E round 8. M7 refusal stays REFUSED/BLOCKED.
- [x] Rule-B D2/3/5 adjudication batches 1–9 done (a1 85/20/26, a2 93/20/18, a3 94/24/13, a4 74/35/22, a5 86/26/19, a6 93/25/13,
      a7 100/24/7, a8 97/19/14, a9 89/24/17 = IND/SAME/AMB); a10 running.
- [x] Rule-B D2/3/5 adjudication complete: 1,307/1,307 decided (0 dup/invalid/missing/extra). FINAL (ruleb-d235/final-
      classification.json): 6,428 pairs → 6,016 INDEPENDENT, 244 SAME_FAMILY, 168 GROUPED_AMBIGUOUS. By screener agreement: both-
      linked 730 → 210 SAME / 108 AMB / 412 IND; A-only 133 → 17/17/99; B-only 444 → 17/43/384. Proposed families (connected
      components, families-proposed.json): 269 / 654 items (2×179, 3×72, 4×13, 5×3, 6×1, 7×1); 18 large/chained flagged; 125 D2/3/5
      concept levels < 2 distinct units; 159 opportunities removed. NOT installed.
- [ ] Residual spot-check D2/3/5 (160 INDEPENDENT pairs: A random 80 + B high-risk 80; seed 20261121) RC235-1/2 RUNNING.
- OWNER-DECISION BATCH item (record only; not asked yet): Option B (bounded tie-break) was approved for the 67 D1/D4 links only;
  for D2/3/5, ambiguous links stay grouped (conservative, no approval needed). If an over-grouping review finds disputed links,
  extending Option B to D2/3/5 would need owner approval — batched for the final report; gap items for D2/3/5 drafted meanwhile.
- [x] D2/3/5 residual screening (single-reviewer screen + targeted follow-up; seed 20261121): A random 80 → 71 IND, 6 AMB, 3 SAME; B high-risk 80 → adjudicated-independent 18/12 AMB, similar-fingerprint 24/6 AMB, family-boundary 19/1 AMB. 28 flagged → fresh adjudicator AD235-X (running). Note: 3 SAME + 6 AMB in the uniform random stratum (vs 0 SAME in D1/D4) — to be weighed in the assessment; no extrapolation.
- [x] CX-8 Domain 3 (114): 62 VERIFIED, 35 PARTIAL, 0 CONTRADICTED, 17 UNVERIFIED; ambiguity 3.4-C15 'Parallel processing' (Q2166, Q2167, Q2206, Q2477, Q2780, Q4407, Q4408, Q5424; PBQ-0029) needs adjudication; source disagreements written up for 3.1-C01, 3.1-C27, 3.3-C06, 3.3-C16, 3.4-C19; IEEE/Cisco pages 403. Conflict-adjudication batch queued (after D5): 3.4-C15 + those 5 + 4.6-C25 + re-check status corrections 1.2-C37, 2.4-C39.
- [x] D2/3/5 residual adjudication (AD235-X, 28 flagged): random stratum → 1 SAME, 1 AMB, 7 IND (of the 9 flagged; i.e. 1 confirmed false-independent in 80 random); high-risk → 3 SAME, 5 AMB, 11 IND. Non-independent outcomes added as binding edges → final-classification-v2.json: 6,006 IND / 248 SAME / 174 AMB. [ ] Independent G-RB-235 assessment RUNNING.
- [x] Independent CLAUDE review of seven modes (M7 scope; snapshot snap-m7-c8-20261109-1805, manifest 9a166cc7… verified, 1,334 entries) — supplementary evidence, NOT Codex: FAIL — MODES6-01/02/04/05/06 + MODES1–5 spot-checks fixed; MODES6-03 still open; new: 1 HIGH (Mock result page KeyError 'score' on answered PBQs → PBQ solutions never shown), 2 MEDIUM (mock/PBQ Practice record evidence from an unseen PBQ version; Adaptive shown-not-answered leaves no exposure), 3 low; 148 tests OK (15 skip). Routed to W-E (owns those files) alongside CYC8. Codex M7 gate remains BLOCKED regardless.
- [x] CX-8 first pass COMPLETE for all 718 lesson definitions: 350 VERIFIED, 239 PARTIALLY VERIFIED, 1 CONTRADICTED (CYOD, adjudicated + reviewed), 128 UNVERIFIED (D1 57/34/0/18, D2 75/33/0/24, D3 62/35/0/17, D4 91/83/1/41, D5 65/54/0/28). Domain 5: 7 source disagreements (5.1-C26, 5.1-C30, 5.2-C16, 5.2-C35, 5.4-C08, 5.5-C01, 5.6-C08); CISA 403. RUNNING: conflict-adjudication batch 2 (D3/D5/D2 disagreements + 4.6-C25 + 1.2-C37/2.4-C39 status corrections); UNVERIFIED pass 2 (alternative primary sources for the 128); independent re-check of D3/D5 samples.
- [x] Independent G-RB-235 assessment (ruleb-d235/g-rb-235-assessment.md): PENDING. Completeness verified (6,428 pairs, two full-
      text screeners/chunk, 1,307 adjudications; v1/v2 reproduce). Material false-independent risk in AD235's single-adjudicator
      clearances (412 overruled both screeners); residual: 3 SAME + 3 AMB of 30 adjudicated-independent high-risk sampled.
      Over-grouping material for attainability only (v2: 130 levels < 2; 59 ambiguous-only; 19 large/chained); extending Option B
      to D2/3/5 needs owner approval (batched). 15 gate tests pass. Assessor accidentally wrote a working file into the repo and
      removed it (coordinator diff vs baseline: no stray files besides W-PL's docs/planner.md).
      Remediation (assessor's plan): R-1 group 6 low-confidence AD-X clearances — DONE (final-classification-v3-r1.json);
      R-2 blind second adjudicator on all AD235 INDEPENDENT clearances (883) — link removed only if both adjudicators INDEPENDENT
      with neither low-confidence, else grouped (conservative; no owner approval needed); R-3 full-text check of the 451 unflagged
      consecutive-ID INDEPENDENT pairs; R-4 rebuild v3 families; then a brief independent desk re-check.
      RUNNING: 11 parts (R-2 + R-3 mixed, shuffled seed 20261122; brief scratchpad r2d235/brief.md) — SA235-1..4 started, 5–11 queued.

---
# OWNER DIRECTIVE — CONVERGE TO FINAL ACCEPTANCE (2026-11-09): scope + criteria FROZEN; single matrix (requirements-matrix.md)
+ single blocking-defect register (docs/completion/blocking-defects.md, created; 19 open incl. 1 external); finish authorised
batches only; no new broad audit rounds (expansions must name criterion, risk evidence, finite stop); per-defect reproduce → fix →
regression → affected + full suites → independent verification where required; priority: correctness, learning outcomes, mastery
validity, persistence, exam scoring, stability; once all mandatory criteria pass → ONE final frozen-snapshot acceptance audit, stop.
Report blocker-count trend between checkpoints. The R-2/R-3 second adjudication (already launched) is bounded: 883 + 451 pairs,
once, rule fixed in advance — it maps to B-10.
- [x] B-11: D2/3/5 gap items part 1 drafted — 62 MCQs Q6900–Q6961 (gap-d235-p1-r1; 34 U / 19 F / 6 A / 3 Adv); gate passes; 8 foundational items share keys with same-concept items (new examples; reviewer to confirm). Review will cover parts 1+2 together.
- [!] SA235-3 (part 3: 122 pairs → 95 IND high, 19 IND low, 6 AMB, 2 SAME) reported an isolation breach: a glob opened and ran another agent's scratchpad script (chk.rJ6e/build.py); it says nothing was written and the run crashed. Treat part 3 as 'independence caveat': the desk re-check must over-sample part 3; low-confidence INDEPENDENT calls are grouped anyway.
- OWNER DECISION (2026-11-09): for M7 (seven modes) ONLY, an independent Claude reviewer covering the complete original M7 scope
  and criteria on a frozen snapshot is an accepted equivalent to Codex. Codex refusal preserved as history, not retried. The
  current Claude M7 review FAILED → M7 open until B-06..B-08 (+ MODES6-03) repaired, regression + suites pass and an independent
  reviewer verifies the fixes and the original criteria. Register B-09 updated (no longer external). Requirements matrix note added.
- [x] CX-8 independent re-check D3/D5 (75 records, seed 20261110; 58 URLs re-fetched, 125/125 quotes found): 0 disagreements in every domain/status; 7 status-neutral record defects (3.3-C13 wrong page 154→344; 5.1-C11, 5.3-C07 stale 404s; 4 thin quote sets) → record fixes; 5.1-C30 and 3.4-C15 already in conflict batch 2. Combined re-check D1–D5: 185 records, 2 disagreements (1.1%), 0 missed contradictions. Second adjudication D2/3/5: parts 1–4 done; 5–11 running.
- [x] B-13 PBQ revisions staged (docs/completion/pbq/staged/pbq-improve-r1*): 0004/0005 gain config + certificate exhibits; 0006 → 2.3; 0008 → 5.3; 0045 prompt fixed; 0058 date arithmetic removed; replace_pbq gate PASS individually + combined; subitem map validates. Note: Domain 5 PBQ count stays 10 (0006 was 5.2). Install will need fixture updates (test_pbq uses old PBQ-0006; test_codex_fixes checks the old mapping file) — data updates, not weakened assertions. [ ] independent PBQ review running. Second adjudication D2/3/5: parts 1–6, 9, 11 done; 7, 8, 10 running.
- [x] B-10 R-2/R-3 second adjudication complete: 1,334/1,334 decided (0 dup/missing/extra). Rule applied (stay INDEPENDENT only if
      second adjudicator INDEPENDENT-high): R-2 (883 AD235 clearances) → 704 kept, 170 AMB, 9 SAME; R-3 (451 consecutive-ID) → 414
      kept, 35 AMB, 2 SAME. v3 (final-classification-v3.json): 5,784 IND / 259 SAME / 385 AMB. Families v3 (families-proposed-v3.json,
      link classes kept): 349 / 923 items (2×193, 3×100, 4×47, 5×6, 6×2, 7×1); 56 large/chained; 206 D2/3/5 concept levels < 2;
      244 opportunities removed (81 more gap levels than the 125 already drafted → gap-d235-additional-targets.json).
      OVER-GROUPING now clearly material (many links from low-confidence calls). Owner-decision batch: extending Option B (bounded
      tie-break) to D2/3/5 could restore levels; until then the conservative grouping stands and the extra gap items are drafted.
- [ ] Independent desk re-check of R-1..R-4 RUNNING (over-samples part 3 because of SA235-3's isolation lapse).
- [x] CX-8 UNVERIFIED pass 2 (128): +7 VERIFIED, +26 PARTIAL, 0 CONTRADICTED; 95 still UNVERIFIED = 65 CompTIA-only labels with no primary definition (→ documented lesson limitation, not a fake source), 18 no source located, 8 likely sources blocked (DoD UFC, NSA, Cisco, WPA3 spec), 4 sources use but don't define the term; vendor-only evidence capped at PARTIAL; SP 800-30 (2002) withdrawn, IR 8496 draft flagged; new ambiguity 4.6-C14 rule-based access control → conflict batch. Cumulative: 357 VERIFIED, 265 PARTIAL, 1 CONTRADICTED (resolved), 95 UNVERIFIED (65 CompTIA-only).
- [x] B-11 gap-d235-p1-r1 review: 47 approve, 15 revise (6 same-concept independence, 4 cross-concept near-copies, 5 cue/realism/fit; 2 below level), 0 wrong keys → drafter redrafting the 15 (p1-r2).
- [x] B-11 gap-d235-p2-r1 review: 43 approve, 1 minor edit, 19 revise (17 Rule-B independence; 2 cue/distractor), levels 63/63, 0 wrong keys → drafter redrafting the 19 (p2-r2).
- [x] B-13 PBQ review: 0004, 0008, 0045, 0058 approved; 0005 (3 wording edits) and 0006 (1 label edit) approved with minor edits; subitem-map fix required for 0006 before install (unmap the 10 T2 subitems — they test reading the standard, not vulnerability types; T3 V8 level → application). Gate, replace_pbq dry run and combined check pass. Install (live replace + fixture data updates in test_pbq/test_codex_fixes) queued with the content-apply step after W-E lands.
- [x] CX-8 conflict batch 2 (staged; docs/completion/cx8/conflicts/batch2*): materially wrong (small): 4.6-C25 wording + explanations Q0978, Q3012; 5.1-C30 misconception text; no wrong keys. Two valid readings (lesson kept + cue): 3.4-C15, 2.4-C39, 4.6-C14, (2.5-C13 optional). 9 cases no change. Status: 1.2-C37, 2.4-C39 downgrades confirmed; 2.5-C13 UNVERIFIED→PARTIAL; 4.6-C25→VERIFIED after edit. [ ] independent review running.
- [x] G-RB-235 desk re-check (g-rb-235-reassessment.md): counts reproduced, rule applied exactly (0 mismatches/6,428), families
      rebuilt correctly; 17 R-2 (9 from part 3) + 5 R-3 read: 0 clear SAME, 2 borderline. PENDING because R-2 grouped 110/404 both-
      linked pairs (27.2%) > the pre-stated 25% threshold (15.3% excluding low-confidence calls) ⇒ R-5 new random residual sample
      required (pre-stated rule, not a new audit round); R-6 add bridging links + status to the families file — DONE (families-
      proposed-v3.json family_detail: 89 confirmed, 113 mixed, 147 precautionary-only). Over-grouping: 206 levels < 2, 131 hang
      only on AMBIGUOUS links, 42 only on low-confidence calls.
- [ ] R-5 RUNNING: 100 random v3-INDEPENDENT pairs (seed 20261123; frame excludes residual-1 pairs), 2 reviewers × 50, flagged →
      one adjudication, then assessor. Stopping rule recorded in residual/r5-selection-method.json (one sample; no further sample
      unless a specific criterion is named).
- [x] B-14 planner implemented (W-PL): planner.py (read-only; EvidenceContext via build_context; mastery v7 at-risk with web exposures; progress; due_review_queue; readiness), CLI --plan [--minutes N] [--exam-date YYYY-MM-DD], 'Study Planner' page (last in PAGES), tests/test_planner.py + tests_e2e/test_planner.py, docs/planner.md. Results: planner 27 OK (incl. AppTest); web 80 OK (1 skip); browser 26 OK; data/user unchanged. Core run 1288 tests: 11 errors in test_test_sessions/test_modes_repair6 referencing W-E's in-progress symbols (evidence.pbq_fingerprint, reveal_gate._prepare_question, web_service.record_adaptive_showing) — mid-edit, not planner; to be confirmed on the post-W-E full run. Independent review of the planner: in the next frozen-snapshot review (with SRT). R-5 residual reviewer 1: 50/50 INDEPENDENT.
- [x] R-5 residual (100 random v3-IND, seed 20261123): 98 INDEPENDENT, 2 AMBIGUOUS (R073, R088 → grouped conservatively per the recorded stop rule), 0 SAME. v4: 5,782 IND / 259 SAME / 387 AMB; families-proposed-v4.json 350 / 926 items; 207 levels < 2. [ ] final G-RB-235 assessment RUNNING. Gap p2 rev2 (19 redrafts) → re-review running.
- [x] CX-8 conflict batch 2 independent review: all sources re-fetched (NIST/RFC hashes match; quotes found; 404s confirmed). Approve: Q0978, Q3012, 4.6-C25, 3.4-C15, 2.5-C13, 10/11 no-change cases, all status changes; approve_with_minor_edits: 2.4-C39 (attribute the reading, widen definition), 5.1-C30 (proposed misconception also wrong — Messer: custodians often decide access), 4.6-C14 (cue wording), 5.2-C35 (optional cue). No evidence invalidation needed (fingerprints unchanged by these edits? reviewer: none). Apply with CYOD + PBQ batch after W-E (content-apply step).
- [x] Gap p1 r2 re-review: 11/15 approve (58/62 part-1 installable); 4 revise (Q6922 paraphrase of Q2623, Q6927 reversed copy of Q0514, Q6938 and Q6954 below level) → final redraft round (p1-r3). Bounded: if any still fails after r3, that concept level is recorded as an open content gap (not forced in).
- [x] Gap p2 r2 re-review: 10 approve + 1 minor edit (Q7051), 8 revise (Q7003, Q7013, Q7014 Pattern P vs Q1524, Q7034, Q7036, Q7043, Q7046, Q7048); approved subset fails key-position gate alone ({1:5,2:3,3:2,4:1}) → final redraft (p2-r3) must balance keys across the combined installable set; empty independence notes file flagged. Part 2 installable so far: 44 + 11 = 55/63.
- [x] G-RB-235 FINAL independent assessment: PASS as an eligibility constraint (g-rb-235-final-assessment.md). False independence
      NOT material (21 R-5 pairs read in full, no missed dependence; 22 more kept pairs read: 1/40 dependent, 0 SAME, within the ≤ 3/40
      criterion). Over-grouping material for attainability, safe for integrity (132/207 levels hang only on AMBIGUOUS links, 43 only on
      low-confidence ones; Option B for D2/3/5 not authorised → owner-decision batch + gap items). Conditions: C-1 group Q1291/Q5246 —
      APPLIED (final-classification-v5.json); C-2 restore per-family bridging links + review_flagged — APPLIED
      (ruleb-d235/families-final-v5.json with install_format + family_detail). Gate tests 15 OK. Install with D1/D4 after W-E lands.
- [ ] B-11: 82 additional D2/3/5 gap levels (v5 families vs the 125 already drafted) → drafter part 3 (Q7100–Q7199, gap-d235-p3-r1) RUNNING; lessons from p1/p2 reviews applied. Register: B-10 CLOSED → 18 open.
- [x] Gap p1 r3 review: 4/4 approved (Q6954 borderline understanding accepted) ⇒ all 62 part-1 items (Q6900–Q6961) reviewed + installable across r1/r2/r3 (install after W-E). Part 2: 55/63 installable, 8 in final redraft. Part 3 (82) drafting.
- [x] Gap p2 r3 review (final round): 4 approved (Q7014, Q7043, Q7046, Q7048); 4 recorded as OPEN CONTENT GAPS (Q7003, Q7013, Q7034, Q7036 — not forced in); combined key gate verified on the approved 59. Part 2: 59/63 installable.
- [x] Gap p3 drafted: 82 MCQs Q7100–Q7181 (gap-d235-p3-r1; 16 F / 44 U / 21 A / 1 Adv; keys 21/22/21/18; gate passes); 4 flagged possible same-family (Q7139, Q7141, Q7152, Q7171). [ ] independent review running.
- [x] Gap p3 review: 69 approve, 13 revise (11 grouped with older items incl. Q7139 Pattern P vs Q2475; Q7129 key echoes stem; Q7112 below level), 0 wrong keys; approved subset passes key gate (16/19/17/17) → redraft round 2 (p3-r2).
- [x] W-E round 8 done: CYC8-01..06 + MODES7 (Claude review) fixes; new tests test_cyc8_evidence.py (18/21 fail on old code),
      test_modes7_repairs.py (11/11), stricter reveal-gate scanner (old one missed 9/10 bypass forms); engine-notes §20. Results: core
      1330 tests FAILED (errors=1, harness not updated for new adaptive helpers → fixed; module re-run 16 OK; full core NOT re-run);
      web 104 OK (1 skip); browser 26 OK; attainability 4618/4628 unchanged; data/user hashes unchanged. CYC8-04 remains a data gap
      until families are installed.
- [ ] NEXT (W-APPLY, sequential): full core baseline → apply CYOD + conflict-batch-2 revisions (+ Q0916 content_revisions override,
      lesson edits, CX-8 status updates) → PBQ replacements (+ 0006 subitem fix, fixture data updates) → install families (D1/D4 v5 +
      D2/3/5 v5 → data/scenario_families.json) → install reviewed gap items (D1/D4 66; D2/3/5 p1 62, p2 59) → regenerate reports →
      full core/web/browser + attainability. Then frozen snapshot → Codex cycle 9 (evidence core) + independent Claude M7 re-review.
- [x] Gap p3 r2 review: 12/13 approved; Q7152 rejected (same clue as Q1467/Q1487/Q1522) → OPEN content gap; 81/82 part-3 installable (must install with r1's 69 together — key gate). Relayed to W-APPLY step 4. Open content gaps total: Q7003 (3.4-C15), Q7013 (5.1-C20), Q7034 + Q7036 (5.3-C10), Q7152.
- [x] W-APPLY (docs/completion/apply/log.md): step 0 core 1330 OK (64 skip); step 1 11 revisions (CYOD 9 + batch 2 2), Q0916 override,
      19 approved lesson edits in 7 objective files, CX-8 status-updates.json (7 status + 7 record fixes); step 2 6 PBQs replaced
      (PBQ-0006 map fix; stale PBQ-0042 corrected); step 3 data/scenario_families.json installed (561 families, 1,421 items, 947 links,
      classes kept); step 4 268 gap items installed (D1/D4 66; D2/3/5 62 + 59 + 81); step 5: core 1330 FAILED (failures=1: FA02
      717 != 718 — 5.1-C20 understanding unreachable: one family left, its gap item Q7013 is an open gap); web 80 OK; browser 26 OK;
      attainability 4616/4628 (was 4618); data/user unchanged. Not installed: Q7003, Q7013, Q7034, Q7036, Q7152.
- [ ] Bounded fix: one new independent item for 5.1-C20 understanding (fresh drafter + review) so FA02 passes again (requirement
      CX-5: every concept reaches all intended levels). Then snapshot → Codex cycle 9 + Claude M7 re-review.
- [ ] RUNNING (2026-11-10): frozen snapshot snap-c9-m7b-20261110 (tools/audit_loop.py) → Codex cycle 9 (evidence core; mastery-repair
      9 of 15; effort high) + independent Claude M7 re-review (owner-approved substitute) on it; 5.1-C20 understanding fix item
      drafting (Q7190/Q7191 candidates); W-SRT building Readiness Tracker + benchmark log (+ shared weak-concept definition with
      planner); W-MV mastery-validity simulations (7 learner types; measurement only). Remaining after these: UAT prep (B-18), final
      full suites + final frozen-snapshot acceptance audit (B-19).
- [x] 5.1-C20 fix: Q7190 independently approved (genuine understanding; independent of all existing items; classifier 'application' overridden by reviewer) and installed via tools/mr_install.py (Q7191 revise → not installed); tests/test_final_audit_fixes.py now 19 OK (FA02 718/718 restored). Reports to be regenerated in the final full run. Open content gaps remaining (not installed, documented): Q7003 (3.4-C15), Q7013 (5.1-C20, superseded by Q7190), Q7034/Q7036 (5.3-C10), Q7152 — none blocks reachability per FA02.
- [x] Independent Claude M7 re-review (snapshot snap-c9-m7b-20261110; manifest 1,542 OK): FAIL — MODES6-03 + MODES7-01..06 VERIFIED-FIXED; new MODES8-01 MEDIUM regression (PBQ fingerprint hashes review metadata → a human_verified upgrade would drop PBQ evidence and every readiness mock) + 4 low (MODES8-02..05). 113 tests OK (15 skip) + 74. Repair to be batched with Codex cycle 9 findings (running).
- [x] B-15/B-16 built (W-SRT): readiness_tracker.py (existing engine calls only; verdict shown verbatim; no new thresholds),
      shared weak_concepts() used by planner (27 planner tests pass), benchmark_log.py (external_benchmarks.json; locked, atomic,
      idempotent, mode-preserving; scores only; refuses scaled scores), "Readiness Tracker" page before "Study Planner", --tracker,
      --benchmark-add, docs/readiness-tracker.md. Results: tracker 28 OK, benchmark 11 OK, web 87 OK (1 skip), browser 27 OK, data/user
      unchanged; full core still running (scratchpad logs/core.log). Defect found: planner readiness ignores plan_for_data_dir's
      directory for session showings → added to the repair batch (B-21).

- [x] Codex cycle 9 (snap-c9-m7b-20261110, effort high): FAIL — CYC9-01..04 medium OPEN; CYC9-05 (5.1-C20 understanding) fixed after the snapshot by Q7190 → verify on next snapshot. Registered B-23.
- [x] W-MV mastery-validity sims done: PASS C1,C3–C7; PARTIAL C2 (no accuracy-ratio rule), C8, C9 (keys remembered ≥7d count; lucky sure guesses 190). Defect MV-01 (per-item not per-family revealed-repeat) → B-22. New 17 tests OK (1 expected failure); core 1393: 3 failures = stale committed reports (bank 4501→4502). Owner-decision batch: C2 and C9 policy (report only, no change).
- [x] W-SRT full core: 1393 run, same 3 stale-report failures only.
- [ ] Repair round 9 dispatched to W-E (a5f241b6b858de10d): CYC9-01..04, MODES8-01..05 (B-20), B-21, MV-01 (B-22), regenerate reports, all suites. Next: snapshot → Codex cycle 10 + Claude M7 re-review.
- [x] Repair round 9 (W-E) done: CYC9-01..04, MODES8-01..05, B-21, MV-01 fixed (reproduce-first; tests/test_round9_repairs.py 18 tests fail on old code). Core 1412 OK (70 skip); web 123 OK (1 skip); browser 27 OK; attainability 4619/4628; reports regenerated; data/user hashes verified unchanged by coordinator (5bc5c31d…, aa06d385…). MV sim: familiar 36→0, familiar_ledger 41→0, adaptive familiar 29→15 (all C9 delayed same-item allowance); C8 PARTIAL→PASS. Committed mastery-validity report not yet refreshed (fixed MV-01 paragraph) — update before final.
- [ ] Snapshot snap-c10-20261110 frozen. Codex cycle 10 running (prompt-cycle10.md); independent Claude M7 re-review (MODES9, incl. planner/tracker/benchmark) running → scratchpad/m9review/modes9-claude-review.md.
- [x] Claude M7 re-review (MODES9, snap-c10-20261110): FAIL — MODES8-01/02/05 VERIFIED-FIXED; MODES8-04 orphan fixed but REGRESSED answered showings → MODES9-01 high; MODES9-02..04 low; MODES8-03 still open (low, folded into MODES9-04). Planner/tracker/benchmark: no reveal, no readiness claim, same evidence context. Full core on snapshot 1412 OK. Registered B-24. Repair waits for Codex cycle 10 to batch.
- [x] Codex cycle 10: FAIL, CYC10-01..06 medium (two coincide with MODES9-01/02); CYC9-01/02/04/05 verified fixed, CYC9-03 reopened as CYC10-04. Registered B-25. Repair round 10 dispatched to W-E (CYC10-01..06 + MODES9-01..04 + refresh committed MV report). Codex cycles used this phase: 10 of 15.
- [x] Repair round 10 (W-E) done: CYC10-01..06 + MODES9-01..04 + extra after_answer attempt_id page defect; tests/test_round10_repairs.py (all fail on old code). Core 1428 OK (70 skip); web 146 OK; browser 27 OK; attainability 4619/4628; MV report refreshed (0 inappropriate all learners; honest 2313/2314, 294/294; adaptive memorizer 8→0 undiagnosed → asked auditors). data/user verified unchanged by coordinator.
- [ ] Snapshot snap-c11-20261110; Codex cycle 11 running (11 of 15); Claude M7 re-review MODES10 running.

## PAUSE — 2026-11-10 (owner hard stop 13:00 ET; paused at 10:39 ET). DO NOT auto-resume; wait for explicit owner instruction.

### State at pause
- Branch wip/phase2-recovery-2026-11-05, HEAD e2a0ca0; 447 uncommitted paths (modified + untracked); nothing committed/pushed/deleted.
- data/user hashes unchanged: 5bc5c31dd0b64a29 aa06d385b56e9a7f (progress.json, study_history.json).
- No project agents, Codex audits, test runners, monitors or timers active. Remaining processes NOT started by this coordinator and left untouched: interactive Codex CLI sessions PIDs 1306 (pts/0, since 11-06), 25866 (pts/4, since 11-06), 561426 (pts/8, since 11-08) + Codex app-server daemon; peer Claude session security-plus-engine-94 (idle, interactive).
- Last full suites (repair round 10 tree = snap-c11-20261110): core 1428 OK (70 skip); web 146 OK (1 skip); browser 27 OK; attainability 4619/4628. Independent re-run on snapshot by M7 reviewer: 1428 OK.
- Codex cycles used this phase: 11 of 15.

### Audit status (snapshot snap-c11-20261110)
- Codex cycle 11: FAIL — CYC11-01..06 medium (B-26). CYC10-02/03/05/06 still fixed; CYC10-01, CYC10-04, CYC9-03, CYC9-04 reopened via CYC11-03/04/05.
- Claude M7 re-review (modes10-claude-review.md): FAIL — MODES10-01 medium (B-27); lows MODES10-02/03 + MODES8-01 legacy-fingerprint leftover. MODES9-01..04 verified fixed (9-04 partial).
- Open blocking defects: B-26, B-27 (B-20..B-25 fixed in rounds 9/10, superseded/verified per reviews above).
- Known artefact: committed docs/completion/mastery-validity/report.md "adaptive memorizer 0" is not a valid measure (CYC11-01 timing artefact at answer+1s; MODES10-01 family-chain memoriser not modelled) — must be corrected in round 11.

### Owner decisions pending (batch for final report)
- C2: no accuracy-ratio rule (50%-sure learner accumulates evidence).
- C9: keys remembered ≥7 days count as delayed retrieval.
- MODES10-01 tightening: blocking revealed-repeat sibling answers from the family exemption (reviewer estimate: also blocks ~19/121 honest accepted answers).
- Option B tie-break extension to D2/3/5 (over-grouping).

### Exact next steps on resume
1. Re-read this section, blocking-defects.md B-26/B-27, docs/completion/codex/cycle11-result.md and modes10-claude-review.md.
2. Dispatch repair round 11 to an evidence-core worker (reproduce-first; regression tests failing on old code; no weakening; data/user untouched; no commit): CYC11-01..06, MODES10-02/03, MODES8-01 leftover; MODES10-01 only within current policy (no tightening that blocks honest answers without owner decision) — record the owner decision item; fix mastery_validity_sim timing (+1s) and add a family-chain memoriser model; refresh committed MV report; tools/regenerate_reports.sh; core/web/browser/attainability.
3. New snapshot (python3 tools/audit_loop.py snapshot snap-c12-<date>), Codex cycle 12 (prompt-cycle12.md modelled on prompt-cycle11.md) + fresh independent Claude M7 re-review.
4. Then remaining: B-18 UAT prep, limitations doc (95 UNVERIFIED definitions, content gaps 3.4-C15, 5.3-C10, Q7152), final full suites, final frozen-snapshot acceptance audit, consolidated acceptance report (READY/NOT READY).

## RESUME — 2026-11-10 19:14 ET (owner instruction "Resume, Stabilize, and Complete")
- [x] State re-verified: branch wip/phase2-recovery-2026-11-05, HEAD e2a0ca0, 447 uncommitted paths, data/user hashes match (5bc5c31d…, aa06d385…), no project processes running.
- Owner directive: before repair round 11, bounded architectural investigation of the mastery-evidence subsystem + authoritative evidence spec; real-workflow regression tests before repairs; fix memoriser measurement artefact; traceable finding→repro→root cause→change→test→status mapping; C2/C9/B-27/Option B NOT silently resolved (B-27 interim must preserve honest credit); 15-cycle limit is a boundary, not a target; never manufacture PASS.
- [ ] Architecture investigation running (fresh independent agent) → docs/completion/mastery-repair/architecture-investigation.md + evidence-spec.md. Next: review its proposal, then repair round 11 against the spec.
- Owner clarification (relayed to the running investigator without restart): root-cause analysis open-ended; my brief's architectural examples are hypotheses only; weigh requirements, event ordering, persistence, time handling, simulation fidelity, mode interactions, test design, audit process; label CONFIRMED vs HYPOTHESIS; report unexpected findings; 'no architectural change needed' is an allowed conclusion.
- [x] Architecture investigation done (fresh agent): architecture-investigation.md + evidence-spec.md. Root causes RC-1..RC-9 (CONFIRMED-labelled): RC-1 family own-answer exemption has no written policy basis (added by implementer round 9; coordinator's round-10 brief extended it without checking policy — coordinator error); RC-2 writers discard attempt ownership; RC-3 "previous non-own exposure" coded ≥6 ways; RC-4 validation only on positive claims; RC-5 PBQ practice stores derived scores not responses; RC-6 overloaded tag (fixed r10); RC-7 sim histories hand-built; RC-8 no trust boundary for persisted files; RC-9 shared 7-day constant (C9). Refuted: time-dependent verdicts, unit divergence. Classification 32: 11 missed, 14 repair-induced, 4 dup, 1 policy (secondary), 3 doc/measurement. New blocker U1 → B-28. Proposed C1–C5 (provenance at write time; one normaliser/validator; one chronological per-unit pass; misses validated; sims via production writers).
- [ ] Repair round 11 dispatched to a FRESH implementer (not W-E): tests-first workflow harness (failing outputs recorded) → C1–C5 → side-by-side verdict diff → B-27 interim C only if 0 honest loss (measure A/B/C/E) → sim artefact fix + family-chain memoriser → traceability doc → all suites. Investigator's own p3 measurement probes still running in scratchpad/arch (pre-change code).
- OWNER DECISION to raise: B-27 now includes option E (remove the unauthorised exemption entirely); numbers pending from round 11.
- Investigator late result: 2.1 'familiar' sim learner gets 0 accepted under all rules (current/strict/key-honest) → confirms RC-7 (sim not page-faithful); NOT a B-27 honest-cost measurement. 4 pre-change probe runs (2.1/3.3 transfer, memorizer, familiar) still running in scratchpad/arch; superseded by round-11 production-writer measurement.
- Investigator B-27 measurement (2.1, 14d, pre-change code, old hand-built sim histories): honest transfer 203 accepted current; strict 150 (53 blocked, 26%); key-honest 203 (0 blocked). familiar/memorizer 0 under all rules (benefit not observable — RC-7). 3.3 not measured (wrapper bug). Spec §12 updated; implementer notified to re-read.

## OWNER AUTHORISATION — 2026-11-10 (overnight): audit ceiling 15 → 18 cycles (no further extension without owner approval)
Conditions: (1) finish repair round 11 + its regression tests before Codex cycle 12; (2) every cycle = frozen identifiable snapshot + independent reviewer; (3) if two CONSECUTIVE cycles reveal the same underlying defect category → stop that workstream, new root-cause investigation (category = RC-n in architecture-investigation.md); (4) no cycles just to reach 18 — stop when acceptance criteria met; (5) preserve work/uncommitted changes/learner data; no commits, pushes, destructive ops, unauthorised policy changes; (6) C2, C9, B-27, Option B stay pending (only interim/authorised behaviour); (7) decision-dependent workstreams pause, independent authorised work continues; (8) record each cycle's findings, fixes, regressions, tests, blockers here; (9) never READY/PASS with any blocker or required independent verification unresolved. If cycle 18 reached without acceptance: stop, preserve, report remaining blockers + root causes.
Cycles used: 11 of 18. Per-cycle tracking: tag each new finding with its RC-n category (or NEW) to apply condition (3).
- [x] Repair round 11 (fresh implementer) done, tests-first: workflow harness tests/test_round11_workflows.py + round11_harness.py (old tree: 29 tests, 27 failures + 1 error → all pass after, except T1/T2 expectedFailure = B-27/B-28 pending owner). C1–C5 implemented (see engine-notes §23, round11-traceability.md: statuses FIXED-LOCALLY pending independent verification). Verdict diff: fixtures 18/19,972 changed, all from registered findings; page-written 26,887 rows, 0 changed. B-27 measurements (48 page-written runs, round11-b27-measurements.md): honest accepted A 2,409 / B 2,055 (−354) / C 2,313 (−96, improver 94, forgetter 2) / E 1,881 (−528; 132 demonstrated pairs lost, 10 new at_risk); memoriser-family in-gap acceptances A 14/28/26, B,C 2/3/3, E 0/0/0. ⇒ C fails the owner's 0-honest-loss condition → interim rule A kept; MODES10-01 + U1 (B-28) stay OPEN pending owner decision. Sim: C8 now PARTIAL (familiar 10, chain_memorizer 12 inappropriate pairs; round-10 "0" was artefact); honest transfer 294/294. Core 1459 OK (70 skip, 2 xfail); web 177 OK; browser 27 OK; attainability 4619/4628; data/user verified unchanged by coordinator. Deviations from spec documented (delayed mark per §8.2; contradictory ids void links instead of tainting; stored-miss-equals-key not changed — new minor owner question; legacy reveal parsing). Left unfixed: scanner X8 (low), MODES8-01 legacy fingerprint (fails closed).
- [ ] Snapshot snap-c12-20261111 frozen; Codex cycle 12 running (12 of 18); fresh Claude M7 review MODES11 running. Findings must carry RC-n tags (condition 3).
- B-27/B-28 workstream PAUSED pending owner decision (condition 7): no option is cost-free — A leaves memoriser chains, B/C/E block honest answers.
- [x] Codex cycle 12 (12 of 18): FAIL — CYC12-01..05 medium, 06 low; RC tags RC-5, RC-2, RC-2, RC-4, RC-4, RC-3. CYC11-01..06 all VERIFIED-FIXED on own repro, but 02/03/04/06 REOPENED in new forms. → B-29.
- [x] Claude M7 MODES11 (snap-c12, manifest e357145b…): FAIL — MODES11-01 medium (RC-1, owned reveal exempt without time limit), MODES11-02 low (RC-2, conservative over-block). Full suite on snapshot 1459 OK (2 xfail). → B-30.
- CONDITION 3 TRIGGERED: cycle 11 categories {RC-1,2,3,4,5} recur in cycle 12 {RC-2,3,4,5} + Claude RC-1 twice. Repair workstream STOPPED; no repair round 12 until root-cause investigation #2 reports. Hypothesis to test (not assumed): the acceptance boundary for malformed/forged/contradictory persisted records is undefined (RC-8), so each audit finds another variant; round-11 migration incomplete (mock reconstruction path).
- [ ] Root-cause investigation #2 running (fresh agent) → docs/completion/mastery-repair/root-cause-investigation-2.md (migration inventory, reachability classification real-page vs hand-edited-file vs policy, trust boundary, convergent correction, owner questions).
- [ ] Independent authorised work in parallel (condition 7): B-18 UAT prep + limitations doc (worker; no src/ or test edits) → docs/completion/uat/, docs/completion/limitations.md, tools/uat_viewports.py.
- [x] Root-cause investigation #2 done → root-cause-investigation-2.md. Recurrence causes (CONFIRMED): RX-1 no closed validity predicate (one-directional, scattered checks); RX-2 shared function not shared object (17/20 consumers rebuild exposures/units); RX-3 round 11 added redundant provenance fields with no canonical rule → new contradiction pairs (CYC12-01/02/03; readiness prefers reconstructed mock PBQ record); RX-4 spec self-contradictions (§2 vs §6.4 → CYC12-05; §5.4 vs §7.3 → MODES11-01; stored-miss-equals-key); RX-5 writer migration never enumerated (test_sessions:1061, exam_cli:150/282, mock record); RX-6 audit standard unbounded — 13/23 Codex mediums cycles 9–12 needed records no production writer creates; RX-7 exemption no policy basis. Mutation probe: 8/10 operators violate proposed closed schema; new unhandled TypeError mastery.py:851 (hand-edit only). Reachability: real-page 3 (CYC12-06, MODES11-01, MODES11-02); hand-edited only 4 (CYC12-01..04); policy 1 (CYC12-05).
- Convergent correction K1–K7 + property tests P1–P7 PROPOSED; K1–K3, K6, K7 WAIT for owner Q1–Q8 (trust boundary; non-conforming records vs schedule; support decoupled from schedule; exemption showing scope; canonical answer field; legacy reveal rows; mock PBQ source; audit rubric reachability axis; content fingerprint baseline).
- [ ] Repair round 12a (policy-free only) dispatched to round-11 implementer: MODES11-02 writer + seven-mode writer-closure test (K5); CLI responses=; K4 single context + AST allowlist (closes CYC12-06); TypeError crash → handled error. Cycle 13 deliberately NOT scheduled until owner answers Q1–Q8 (condition 4: an audit before the trust boundary is defined would re-find hand-edited-file variants).
- [x] B-18 UAT prep + limitations (worker, no src/test edits): docs/completion/uat/{launch-guide,manual-checklist (39 checks),automated-uat}.md, docs/completion/limitations.md, tools/uat_viewports.py. Browser 27 OK; viewports 36/36 pages clean at 1366×768 and 390×844 (internal table scroll only); persistence round trip PASS (temp data dir). Candidate non-blocking defects: UAT-01 low (mobile tables clipped inside scroll box), UAT-02 low (planner lists mock dates but says 0 mocks fit at 60 min/day — may be by design per docs/planner.md), UAT-03 cosmetic ("-" rendered as bullet). CX-8 current counts: 355 VERIFIED / 268 PARTIAL / 0 CONTRADICTED / 95 UNVERIFIED (65 CompTIA-only, 18 no source, 8 fetch-refused, 4 use-not-define); old 357/265 predates 7 approved status updates; 2.5-C13 source files disagree; the 65 CompTIA-only lessons lack a "no primary-source definition" note (content follow-up). Manual UAT by owner NOT performed — required before acceptance. Register B-06..08 rows corrected to verified (coordinator, per modes7b).
- [x] Round 12a (policy-free) done: MODES11-02 + Sequential/mock/CLI writer closure (K5, AST-enumerated writer test + per-mode behaviour tests); K4 single consumer context (evidence.consumer_context; AST allowlist, sole exception mastery.reachability); CYC12-06 fixed (repeated_after_gap 1,721→1,220 = the 501 predicted); TypeError → HistoryFormatError shown on page. tests/test_round12a.py: old tree 18 tests, 14 failures + 1 error → all pass. Diff: page-written 70 figures changed, all repeated_after_gap; fixtures 3 CYC12-06 + 7 hook artefact. Core 1477 OK (70 skip, 2 xfail) — run began before final allowlist tightening; coordinator re-running full core on final tree (scratchpad/logs/core-12a-final.log). Web 195 OK; browser 27 OK; attainability 4619/4628; sim unchanged vs round 11 (C2/C8/C9 PARTIAL). Q7 tie-break flagged, untouched.
- Waiting on owner: CYC12-01 (Q7,Q1), CYC12-02 (Q1,Q6), CYC12-03 (Q1,Q2), CYC12-04 (Q5), CYC12-05 (Q3), MODES11-01 (Q4), B-27/B-28, C2, C9, Option B, stored-miss-equals-key. Cycle 13 NOT run (12 of 18 used).
- [x] Coordinator full core on final round-12a tree: Ran 1477 tests in 3384.142s — OK (skipped=70, expected failures=2). data/user hashes unchanged. No project processes running. 454 uncommitted paths; nothing committed.

## OVERNIGHT STOP — 2026-11-11 (awaiting owner decisions; not a READY/PASS state)
- Stopped because every remaining blocker waits on owner decisions (condition 7) and cycle 13 would be premature before Q1–Q8 (condition 4). Cycles used 12 of 18.
- Open blockers: B-27/B-28 (exemption policy), B-29 (CYC12-01..05 → Q1–Q7), B-30 MODES11-01 (Q4). Fixed-locally pending independent verification: round 11 + round 12a items (round11-traceability.md).
- Required before acceptance: owner decisions (Q1–Q9, B-27/B-28, C2, C9, Option B, stored-miss-equals-key); convergent round K1–K3/K6/K7 + property tests P1–P7; cycle 13 (Codex) + fresh Claude M7 review on a new snapshot with the ratified trust boundary in the prompt; owner manual UAT checklist; CX-8 note on 65 CompTIA-only lessons; final suites; final frozen-snapshot acceptance audit; READY/NOT READY report.
- Resume: read this section, root-cause-investigation-2.md (owner questions), round11-traceability.md; apply owner answers to evidence-spec.md; dispatch convergent round.

## OWNER DECISIONS — 2026-11-11 (authorised; supersede PENDING entries for these items)
- Q1: full validation for production-written records; unsupported/malformed/imported records fail safely, deterministically, never grant unsupported mastery credit; never silently trust imported data.
- Q2: invalid records never change the review schedule.
- Q3: separate mastery-support evidence from review scheduling.
- Q4: own-answer reveal exemption restricted to the SAME SITTING and the SPECIFIC answer that caused the reveal; reopening an old results page never renews it.
- Q5: stored answer authoritative; records with contradictory outcome or provenance fields are rejected, not guessed.
- Q6: legacy reveals qualify for ownership exemption only with exact answer ownership established; measure + document compatibility effects.
- Q7: the PBQ's original response record is the authoritative regrading source, including mocks.
- Q8: audit findings classified by reachability × impact; hand-edited-file issues may be low if safely rejected; crashes, data corruption or unsupported mastery credit are never dismissed.
- Q9: add revision-integrity tests for question-content changes.
- Stored wrong-answer contradiction: a record claiming incorrect while its stored answer is the key is REJECTED (not a miss); raw record preserved for diagnostics; no credit, no penalty.
- B-27/B-28: NOT decided (no permanent A/B/C/E). Implement Q4 as an independently testable fix, then re-measure legitimate-credit vs memorisation trade-offs under the corrected system and present results before any broader exemption change.
- C2, C9, Option B: still pending. C9: distinguish spaced-review practice from new independent mastery evidence; seven-day rule unchanged without a documented decision.
- Then: update + reconcile evidence-spec; convergent corrections (property-based + real-workflow tests); after policy-independent blockers resolved → new snapshot → Codex cycle 13 + fresh Claude study-mode review (18-cycle max, recurring-root-cause stop rule). No READY while B-27/B-28, C2, C9, Option B, manual UAT or required independent verification unresolved.
- [ ] Round 13 (convergent K1–K7 + Q-decisions, spec-first, P1–P7 property tests, real-workflow tests, Q6 compatibility doc, verdict diff, B-27 re-measurement under corrected system) dispatched to the round-11/12a implementer. Then: snapshot → Codex cycle 13 + fresh Claude study-mode review (prompts must state the Q1/Q8 trust boundary and severity rubric).
- [x] Round 13 done (implementer report 2026-11-11; FIXED-LOCALLY pending independent verification). evidence-spec §2.0/2.1, §5.4, §6.4, §7.2–7.4, §9.3, §10.5, §11.4, §13.1, §16 decision log, §17. evidence.conforming() closed schema + quarantine (EvidenceContext.rejected); stored-outcome/answer contradiction (either direction) → rejected; identity-collision rule (CYC12-03); owner_of link checks (CYC12-02); Q2 learning/review queues filter non-conforming; Q3 support from latest accepted answer (CYC12-05); Q7 native PBQ rows only, readiness tie-break removed, mock/native mismatch rejected (CYC12-01); Q6 exact answer reference only; K6/Q4 own_answer_exempt same-sitting (MODES11-01); Q9 content_baseline.json + revision_integrity; C9 labels only (0 mastery changes). EXEMPTION_RULE still "status_valid" (verified line 851); mastery v2 inactive.
  - Failing-before (implementer): test_round13 19 tests failures=15 errors=10; properties 10 tests failures=2 errors=4 (P3, P5 one-member, P6, P7 guards held already). 13 existing test modules changed, each mapped to a decision (engine-notes §25).
  - Diff: 48 page-written histories, 26,887 rows: 0 verdict/mastery/readiness changes; 5 support figures (Q3). Fixtures 1,409/100,187 differ in 27 tests, all registered. Q6 compatibility: 0 changes on stripped-provenance histories; owner's real history NOT censused (would need permission).
  - B-27 re-measurement under corrected system: identical to round 11 (A 2,409 / B 2,055 / C 2,313 / E 1,881 honest accepted; in-gap memorizer/familiar/chain A 14/28/26, B,C 2/3/3, E 0/0/0). Q4 alone closed 0 of the Adaptive-page gap (closes reopened-results path instead). Presented to owner; no exemption change.
  - Implementer suites: core 1506 OK (70 skip, 2 xfail T1/T2); web 214 OK (1 skip, 2 xfail); browser 27 OK; attainability 4619/4628; sim C1,C3–C7 PASS, C2/C8/C9 PARTIAL.
  - Coordinator independent re-run (temp cwd, PYTHONPATH=src): test_round13 19 OK; properties 10 OK; round11_workflows 31 OK (2 xfail); round12a 18 OK; audit_loop 8 OK. data/user hashes unchanged. 458 uncommitted paths; nothing committed.
- [ ] Next: snapshot snap-c13-20261111 → Codex cycle 13 (prompt-cycle13.md with Q1/Q8 trust boundary + rubric) + fresh Claude study-mode review (MODES12).
- [ ] Snapshot snap-c13-20261111 frozen 10:19 (1618 files, MANIFEST 182a6329…). Codex cycle 13 launched (prompt-cycle13.md: Q1/Q8 trust boundary + reachability×impact rubric, owner-pending list, RC/RX tags) — cycle 13 of 18. Fresh Claude study-mode review MODES12 launched on the same snapshot (output scratchpad/m12review/modes12-claude-review.md).
- [x] Codex cycle 13 (snap-c13-20261111, HIGH): **FAIL** — 5 medium. CYC12-01..06 original reproductions VERIFIED-FIXED; MODES11-01/02 real-page paths verified fixed. New: CYC13-01 non-conforming payloads still reach consumers → TypeError crashes (_sitting_answers, PBQ readiness sort) [hand-edited; crash → not dismissible under Q8; RX-1]; CYC13-02 learning.conforming_rows uses per-row predicate only → rejected identity-collision / invalid-shown-time rows still schedule (violates Q2) [hand-edited; RX-2]; CYC13-03 same item+time different IDs bypass collision rule, support order-dependent [hand-edited; RX-1]; CYC13-04 exposure metadata setdefault keeps first row → order chooses exemption, unsupported mastery [hand-edited; RX-3]; CYC13-05 old revision row whose fingerprint_after = baseline waives later unrecorded edits and keeps old credit [PRODUCTION via content maintenance; NEW]. Codex could not reproduce the 48-run diff/B-27 figures (artefacts not in snapshot) and noted manifest absent inside snapshot (tool fixed for future snapshots: audit_loop writes manifest into snapshot; test_audit_loop SnapshotManifestTests).
  - Coordinator assessment: K3 ("quarantine at normalisation") was implemented lazily, not at normalisation — CYC13-01/02 are direct consequences; Q8 does not cap these (crash, schedule change, unsupported credit).
  - **Condition 3 TRIGGERED again**: cycle 12 and cycle 13 share defect categories (RX-1/RX-2/RX-3 = closed validity predicate not single/total; consumers not sharing one object; redundant metadata without canonical rule). Repairs paused; new root-cause investigation #3 required before any round 14. Cycles used 13 of 18. Waiting for MODES12 review to feed investigation #3.
- [x] Fresh Claude study-mode review MODES12 (snap-c13, real Streamlit AppTest + CLI): **FAIL** — MODES12-01 HIGH regression introduced by round 13 (honest mocks with answered PBQs rejected for readiness: scaled points vs raw native score; coordinator confirmed at readiness.py:492–509 vs mock_exam.py:209–210; the only test checks a forged mock is rejected, never that an honest one qualifies; round-13 "0 readiness changes" diff had no mocks); MODES12-02 low (spaced-review feedback tag ends in "_review" → treated as results page; RC-6); MODES12-03 low (pre-revision answers → inconsistent_record not superseded_version). MODES11-01/02, MODES9-01/02 verified fixed; Q4 bounds verified; no production-written record falsely rejected in any other workflow. Copied to docs/completion/codex/modes12-claude-review.md; register B-31 (cycle 13), B-32 (MODES12).
- [ ] Root-cause investigation #3 (condition 3) dispatched to a fresh investigator: read-only on src/tests; output docs/completion/mastery-repair/root-cause-investigation-3.md. No repairs until it reports.
- [x] Root-cause investigation #3 done → root-cause-investigation-3.md. All 8 findings reproduced (none an auditor misreading; CYC13-01 list-mode crash only via direct pbq_evidence call; shown_at/session_id crashes reach public entry points). New variants N1 (progress/tracker count rejected rows), N2 (rejected answer ends honest own-reveal exemption), N3 (rejected PBQ row takes first-attempt slot); fuzz 13 TypeErrors/2000 at evidence.py:1010, readiness.py:343. CONFIRMED causes R3-1 validity split over 5 layers, conforming() covers 1; R3-2 K3 never built at normalisation (lazy `rejected`); R3-3 keep-first maps; R3-4 fixing instance not rule; R3-5 tests derived from code, no honest-acceptance counterpart for any rejection rule (rows 8,14,17,18,20 each map to a finding); R3-6 one fact on two scales (mock points vs native PBQ score); R3-7 revision model conflates "documented transition" with "gradable version"; R3-8 reveal kind from context-name strings (14 sites).
  - Plan round 14: Stage A (A1 shared PBQ→mock points; A2 version-graph revision model; A3 writer-declared reveal kind + closed legacy table) + Stage B (B1 reject once in build_context, all layers; B2 group-then-decide; B3 all consumers on accepted rows, delete conforming_rows; B4 source-scan tests) + mandatory tests (12 failing-now; honest-acceptance registry meta-test; fuzz; neutrality; mock monotonicity) + diff corpus incl. mocks/PBQs/revisions.
  - Owner questions: OQ-1 (superseded-version answer shapes schedule? recommend yes) — HELD PENDING OWNER; interim: classify as superseded_version (not inconsistent_record), schedule effect unchanged until owner answers. OQ-2 (exclude rejected rows from progress/tracker practice figures, separate rejected count) — coordinator applies as a direct consequence of owner Q1 "never silently trust imported data"/Q2; flagged to owner, reversible. OQ-3 (scope) — coordinator decision: Stage A + B (owner directive already mandates convergent corrections; A alone would leave CYC13-01..04 open).
- [ ] Round 14 dispatched to a FRESH implementer (independence from rounds 11–13 implementer, per R3-2/R3-4 findings).
- OWNER DECISION OQ-1 (2026-11-11, verbatim intent): YES — valid answers from superseded question versions may influence the review schedule as historical practice evidence, but must not grant mastery credit for the current version or be regraded against its answer key. Preserve original version, original answer and historical outcome. If the historical record cannot be validated reliably, exclude it from scheduling and mastery. Tests: honest old-version answers, invalid old-version records, version transitions. Preserve learner data. Continue round 14 + planned independent verification; 18-cycle ceiling and stop rules unchanged. → relayed to round-14 implementer (replaces the pending-switch instruction).
- [x] Round 14 done (fresh implementer; FIXED-LOCALLY pending independent verification). Stage A: A1 mock_exam.pbq_points shared derivation (MODES12-01); A2 version graph (version_path/class/key, revision rows carry key_preserved/previous_key_index/key_index_after; path-based revision_integrity; baseline tool refuses on failure) + OQ-1 implemented directly (superseded valid answer schedules, no current credit, checked against own recovered key; unknown/contradictory excluded) (CYC13-05, MODES12-03); A3 writer-declared reveal_kind + closed LEDGER_CONTEXTS table, unknown fails closed (MODES12-02; string sites #1,#2,#3,#5,#10 removed, others kept with reasons §26). Stage B: evidence.accept_rows once per context (schema+types, time, identity union-find attempt-id OR item+instant) (CYC13-01/03, fuzz); Exposures.add_meta group-then-decide (CYC13-04); all consumers on accepted rows, learning.conforming_rows deleted (CYC13-02, N1 with rejected_rows reported separately per OQ-2, N2, N3); B4 source-scan guards + rejection-rule registry meta-test. New defect found by own neutrality oracle (pre-filtering in tracker/planner/study-plan/adaptive selection) fixed.
  - 12 existing tests changed (engine-notes §26), each tied to A2/A3/B1/OQ-1/OQ-2. Diff corpus 175 histories (tools/round14_corpus.tar.gz, tools/round14_consumer_diff.py hooks both constructors): 77 real changes, all explained; honest web/CLI + 48 page runs: 0 rejections either tree. Oracles: fuzz seed 777 0 unhandled; neutrality/order seeds 101/102 0 violations. B-27 figures byte-identical.
  - Implementer suites: core 1549 OK (73 skip, 2 xfail); web (test_web* only) 90 OK (1 skip); browser 27 OK; attainability 4619/4628; sim unchanged; content_baseline --check agree. Note: validity/attainability runs predate the pre-filter fix (honest learners write no rejected rows).
  - Coordinator: data/user hashes unchanged; EXEMPTION_RULE status_valid (evidence.py:1191); 465 uncommitted paths. Coordinator independent web-venv run of 18 modules (web + round9–14 + modes7 + reveal_gate + audit_loop) launched → scratchpad/logs/web14-coord.log.
  - Coordinator independent run (.venv-web, 18 modules incl. all test_web*, round9–14, modes7, reveal_gate, audit_loop): Ran 265 tests in 619.242s — OK (skipped=1, expected failures=2). content_baseline --check: agree. data/user unchanged.
- [ ] Snapshot snap-c14-20261111 frozen (manifest now inside snapshot). Codex cycle 14 (prompt-cycle14.md) + fresh Claude study-mode review MODES13 launched — cycle 14 of 18.
- [x] Codex cycle 14 (snap-c14-20261111, HIGH, manifest 1637/1637 OK): **FAIL** — 5 medium, 1 low. All CYC13-01..05 originals VERIFIED-FIXED; MODES12-01/02/03 writer reproductions fixed. New: CYC14-01 PRODUCTION false rejection — honest mock with one unanswered MCQ (auto-submit at web_app.py:989 makes this common) rejected item_inconsistent_record (readiness converts unanswered mock item to an answer record and applies usable-answer rule) [RX-1]; CYC14-02 previous_exposure/_other_between exclude same-item tags without honouring owner_of failure → mastery [hand-edited; R3-1]; CYC14-03 list-valued mock item id crashes readiness/tracker [hand-edited, crash; R3-2]; CYC14-04 early rejection of missing item id bypasses identity-group closure [hand-edited; R3-4]; CYC14-05 answered zero-score mock PBQ bypasses native-record requirement [hand-edited; R3-6]; CYC14-06 low round14-verdict-diff.md prose rejection totals disagree with its JSON [doc].
  - Stop rule: RX-1/R3-x categories recur in cycles 13 and 14 → condition 3 TRIGGERED (third time). Repairs paused; awaiting MODES13 review, then root-cause investigation #4. Cycles used 14 of 18.

## OWNER DIRECTIVE — 2026-11-11 (release assessment; verbatim intent)
- Keep MODES13 review running, uninterrupted. After it finishes: PAUSE all implementation and further Codex cycles.
- Before any further repair round, produce a concise architectural + release assessment: (1) which study modes/features are independently safe for real learning; (2) whether basic quizzes, grading, explanations, confidence ratings and history persistence work without relying on unverified mastery calculations; (3) smallest safe Release 1 to start studying immediately without sacrificing question coverage or content accuracy; (4) which advanced mastery/scheduling/readiness components must stay disabled or isolated; (5) whether recurring defects require a centralized evidence-subsystem refactor rather than isolated patches; (6) separate GO/NO-GO for study readiness and for full adaptive mastery, supported by reproducible tests.
- Do not modify learner data, delete features, or start another implementation round without approval. Stop rules + 18-cycle ceiling preserved. Priority: start studying on a reliable platform ASAP; keep full adaptive vision for a later release.
- Root-cause investigation #4 is NOT started (superseded by this assessment unless owner approves).
- [x] MODES13 review (snap-c14; manifest 1637/1637 OK at start and end; reviewer self-reported writing 4 .pyc into snapshot __pycache__ and removing them — no manifest entry affected): **FAIL** — MODES13-01 medium PRODUCTION (missing revision rows for content changes; replace_pbq.py writes none; old fingerprint-less records judged as current version → PBQ-0058 old attempt earns current credit; honest old PBQ-0004/5/6/8 rejected); MODES13-02 low (OQ-2 count not on pages). Earlier MODES findings verified fixed; no page exceptions; no production-written record rejected. Note for owner: MODES12-02 fix brings Spaced Review into rule-A sibling exemption (B-27 measurements covered Adaptive only). Copied to docs/completion/codex/modes13-claude-review.md; register B-33 (cycle 14), B-34 (MODES13).
- **PAUSED per owner 2026-11-11: no implementation, no Codex cycles (14 of 18 used).** Release assessment in progress (read-only): study-core test set (19 modules, .venv-web) Ran 237 tests in 121.973s OK; browser e2e running.
- [x] Release assessment written → docs/completion/release-assessment.md (read-only analysis; no code/data/feature change). Browser e2e: Ran 27 tests in 201.553s OK, data/user unchanged. Verdicts: study readiness (Release 1 pages) GO (conditional: owner smoke launch on real data, AI-reviewed content, ignore mastery figures); full adaptive mastery NO-GO; product NOT READY. Recommendation: evidence-subsystem refactor (typed events, content-version writer, contract-first tests, policy decisions first) instead of round 15 patches — awaiting owner approval. Everything PAUSED.

## OWNER APPROVAL — 2026-11-11 (Study Release + refactor DESIGN phase; verbatim intent)
- APPROVED: minimal Study Release setting. Preserve all features, questions, lessons, PBQs, history, learner data. Clearly label advanced mastery, adaptive selection, spaced repetition, readiness and planner calculations as experimental/unverified. Reliable study pages stay available without requiring advanced mastery to function. Do NOT change quiz-selection holds until their purpose is explained and any proposed change is demonstrated safe. Do not silently change historical scores, mastery credit or review schedules. Test with real browser workflows and synthetic histories; never modify existing learner data.
- APPROVED: DESIGN phase only of the evidence-subsystem refactor: architecture design before implementation; root causes of recurring audit failures; single validated evidence pipeline with explicit question-version tracking; acceptance tests for legitimate answers, invalid records, memorisation resistance, PBQs, mock exams, all seven study modes; plain-English explanation of B-27/B-28, C2, C9, Option B with consequences of each choice and a recommendation for genuine Security+ mastery. Preserve Codex budget (14/18 used) and stop rules.
- NOT approved yet: refactor implementation; any Codex cycle; commits/pushes; learner-data changes.
- [ ] Study Release (approved) dispatched to an implementer: SPE_STUDY_RELEASE setting (default ON), sidebar grouping + consistent experimental labels, no page hidden/deleted, no selection/hold/computation change, docs/completion/study-release.md explaining the spacing hold (no change), tests incl. ON/OFF computation-neutrality on synthetic histories and browser workflows.
- [ ] Refactor DESIGN phase (approved) dispatched to a fresh architect (read-only): docs/completion/evidence-refactor/design.md + policy-brief.md (B-27/B-28, C2, C9, Option B in plain English, consequences, recommendation; Spaced Review rule-A measurement gap). No implementation, no Codex cycle until owner approves.
- [x] Refactor DESIGN delivered (architect, read-only): docs/completion/evidence-refactor/design.md (779 lines: 6 merged root causes — no typed boundary (mock/showing rows unschemed), one fact computed in several places, rule-order dependence, content tools never write version rows (11 tools, 0 PBQ rows), tests derived from code, undecided exemption policy; typed-event pipeline, 9 invariants, ContentVersion graph + tool test, backfill from snapshots/git for fingerprint-less records + read-only census script (designed, not run; needs owner permission); 9-stage migration ~16.5 agent-days ±50%; ~112 acceptance tests; exit criteria before cycle 15) and policy-brief.md (427 lines: B-27 rule C after extra measurements; B-28 same rule; C9 option E after sim, keep A meanwhile; C2 consistency indicator now, simulate recent-window gate; Option B split plan; Spaced Review/fixed-form/Sequential measurements + 28-day horizon + independent recount needed before B-27). Coordinator reviewed structure and key sections. Awaiting owner approval; nothing implemented.
- [x] Study Release done (FIXED-LOCALLY; pending independent verification): study_release.py (SPE_STUDY_RELEASE, default ON; OFF = previous UI), web_app.py drawing-only changes (sidebar grouping via format_func, PAGES unchanged; banner on 10 experimental pages; embedded labels on Mock readiness qualification, PBQ next-step suggestion, Adaptive Quiz/Spaced Review concept-evidence caption). No selection/hold/computation change. docs/completion/study-release.md (spacing hold explained; §2.4 six safety conditions, proposed only). Tests: test_study_release (14), test_web_study_release (14), tests_e2e/test_study_release (7); failing-before shown on old web_app. Implementer suites: core 1577 OK (87 skip, 2 xfail); web 104 OK; browser 34 OK, data/user unchanged. Computation neutrality ON vs OFF: 6 synthetic learners × 26 consumers identical. Coordinator re-run: test_study_release + test_web_study_release Ran 28 tests in 182.498s OK; data/user hashes unchanged. Open: Dashboard (experimental) still the landing page; CLI unlabelled.

## OWNER DIRECTIVE — OVERNIGHT AUTONOMOUS DEVELOPMENT (2026-11-11 ~20:49 ET)
- Authorised: bounded, tested local improvements in ~/projects/security-plus-engine only; fix demonstrated bugs; question-quality checks (explanations for correct + every incorrect option); reliability/test coverage/data integrity; coverage audit vs blueprint; study-experience improvements; read-only Codex reviews WITHOUT consuming formal mastery audit cycles; detailed development report.
- Restrictions: do not modify ~/projects/security-plus-actions or sync worktrees; no reset/clean/force/rebase/discard; no push/PR/merge; no credentials; no paid APIs/unattended external services; no formal mastery audit cycles; no destructive schema migrations without backups + validation; no unrestricted loops; NO additional autonomous agents (coordinator works directly). Don't mass-generate questions; never call AI review independent verification.
- Coordinator interpretation: the evidence-subsystem refactor itself remains UNAPPROVED (prior directive) — only bounded, demonstrated-bug fixes with failing-first tests. Learner data never touched.
- Safety check 20:49: branch now automation/github-agent-setup (owner-side change; HEAD e2a0ca0 unchanged), 469 uncommitted paths, 0 stashes, worktrees: this + security-plus-actions (466575d, untouched). data/user hashes unchanged. No test/codex/streamlit processes running.
- [x] Overnight increment 1 (coordinator, failing-first): CYC14-01 (readiness: unanswered mock MCQ judged for status only), CYC14-05 (evidence.mock_pbq_problems: answered PBQ needs native row even at 0 points), CYC14-03 (readiness: non-string mock item id → "malformed_item_id", no crash; registered in MOCK_REJECTION_REASONS + tracker REASON_TEXT; rule-specific honest/reject pairs added to test_round14 REJECTION_RULES), MODES13-02 (rejected-record caption on Progress Analytics + Dashboard), CYC14-06 (round14-verdict-diff.md totals corrected from its JSON). New tests: tests/test_overnight_fixes.py (8; 6 failed before), tests/test_web_overnight.py (3; 2 failed before), tests/test_explanation_completeness.py (5; guards, pass before; mutation check detects a blanked option reason). Targeted 14-module run surfaced the 2 registry guards (fixed). Full suites running → scratchpad/ovn/full/.
  - Audit (read-only): 4,500 active assessment items, all 4-option; key position balanced (1115/1171/1120/1094); key strictly longest option 14.5% (below 25% chance); every objective ≥3 hard items (difficulty labels are author/AI labels, not empirically calibrated); every concept except reserved 4.1-C01 has ≥2 reviewed active assessment items; coverage 797/797 mapped/taught/assessed, 796/797 L3 (1.2 via unreviewed Q0002).
  - Left for the (unapproved) refactor: CYC14-02, CYC14-04, MODES13-01 (mastery-only effects; Study Release pages unaffected).
- [x] Overnight full suites: core Ran 1593 FAILED (failures=1: test_generation wall-clock 2.19s>1.8s under load; 3/3 OK isolated; untouched, limit NOT relaxed; skipped=90, xfail=2); web first run 1 failure = test_web_modes 40-char prefix false positive (Q5005 explanation prefix == Q0042 option-3 reason; engine correct) → assertion made exact (full explanation + prompt) → Ran 107 OK (skipped=1); browser Ran 34 OK, data/user unchanged.
- [x] Advisory Codex review (NOT a formal cycle; 14/18 unchanged) on snap-adv-20261112: source changes confirmed correct; ADV-01 low (no-crash tests swallowed unexpected exceptions) and ADV-02 low (rule-table flow explanations unchecked) — both fixed, mutants now detected. Report: docs/completion/overnight-2026-11-12.md.
- [x] Advisory Codex content spot-check (60 seeded stratified items; AI review, not SME; not a formal cycle): 59 keys correct, 1 debatable, 0 wrong; ADVC-01 high Q6822 explanation, ADVC-02/03 medium Q1388/Q3780, ADVC-04/05 low objective-fit. Corrections STAGED, NOT applied (docs/completion/content-fixes/) — revision rows have no writer (MODES13-01). Overnight report complete: docs/completion/overnight-2026-11-12.md. Overnight session ended; nothing committed.
- [x] Advisory hard-item content pass (100 items): 99 correct, 1 debatable (Q3352), 0 wrong; Q2425 high, Q3110/Q3352 medium — listed in content-fixes/README.md, not applied.

## OWNER DIRECTIVE — MULTI-HOUR AUTONOMOUS DEVELOPMENT (2026-11-12, pasted; verbatim intent in conversation)
- APPROVED in principle: evidence-system refactor in multiple stages, each failing-first tested, reversible, consistent with design.md; priorities: content versioning + revision records, changed keys/explanations, historical evidence preserved, consistent interpretation across consumers, migration compatibility + rollback. Do not silently decide open policies (B-27/B-28, C2, C9, Option B, legacy L-rule, census stay owner-pending).
- Content fixes only once revision tracking works and fixes are independently verifiable; AI agreement is not verification.
- Restrictions unchanged: no reset/clean/force/rebase/discard, no commit/push/PR/merge, no security-plus-actions edits, no learner-data changes, no paid APIs, no live Actions, no formal audit cycles, no destructive migrations. Limited, supervised concurrency.
- Safety check: branch automation/github-agent-setup, HEAD e2a0ca0, 472 uncommitted paths, 0 stashes; data/user hashes unchanged (5bc5c31d…, aa06d385…). Processes: this session; two idle owner Codex terminals (Nov 6/8); a Claude session in security-plus-actions (not touched).
- Plan: V1 content_versions writer (MODES13-01 writer side) → apply verified content fixes through it → CYC14-02/CYC14-04 → consumer consistency → UX → advisory Codex review → report.
- **INCIDENT (coordinator error, repaired):** while checking the new retired-tool guards I ran each tool's CLI; the guard insertion had failed for tools/acronym_supplement_source.py, so it ran unguarded and regenerated live acronym content (6 files differed: acronym_notes.json, domain_1_acronym_batch_crypto, domain_2_acronym_batch_threatops, domain_4_acronym_batch_identity/netproto/threatops — it reverted later revisions incl. retired flags on Q2285/Q2341 and Q2269's revised options). Restored byte-for-byte from snapshots/snap-advh-20261112 (taken after the last content change); verified ALL files under src/security_plus_engine/data identical to that snapshot (sha256 diff empty); content_baseline --check agrees; data/user untouched. Rule from now on: never execute a content tool against the live tree; guards are tested by import in temp dirs.
- [x] V1 content-version writer (refactor S6 core, MODES13-01 writer side): src/security_plus_engine/content_versions.py (change_row/ledger_for/prepare_ledger/atomic_write, CONTENT_TOOLS registry, retired_tool_guard). tools/apply_revisions.py + tools/replace_pbq.py record a row BEFORE writing content; temp content requires a temp ledger (live ledger refused). Retired (guarded): apply_review_changes, apply_pbq0001_extension, hard_bank_source, acronym_supplement_source. Tests tests/test_content_versions.py (15; 8 failed before wiring); test_apply_revisions/test_new_pbqs updated (reason + temp ledger). NOT done: backfill of the 8 historical PBQ replacements / legacy MCQ versions (legacy L-rule is owner policy; design §3.3).
- [x] Content batch docs/completion/content-fixes/batch-v1-2026-11-12.json STAGED (Q6822, Q1388, Q3780, Q2425, Q3110, Q3352); sources checked by coordinator (PCI SSC tokenization PDF text extracted locally; RFC 4513 §3; NIST least privilege + blue team; MITRE M1030). Advisory Codex review advisory-v1-20261112 on snap-advv1-20261112 running (NOT a formal cycle). Apply only after that review.
- [x] CYC14-02 (owner-aware own-showing exclusion: evidence._excluded_own) and CYC14-04 (item-less rows join identity grouping) FIXED-LOCALLY; tests/test_refactor_s4_ownership.py (5; 2 failing before). Honest-corpus consumer diff (snap-advh old vs current) running → scratchpad/s4diff.
- [x] CLI Study Release labels: study_release.cli_banner + main.py prints it before --progress/--plan/--tracker/--readiness/--adaptive-session/--review/--adaptive; tests in test_study_release (isolation test now allows main.py, with an AST check that it only calls cli_banner).
- [x] Advisory review advisory-v1-20261112 (Codex, NOT a formal cycle; snap-advv1): FAIL with ADV-01 high (orphan invalidating row after failed content write), ADV-02 high (PBQ old fingerprint forms → unknown), ADV-03 (non-invalidating PBQ rows still supersede), ADV-04 (stale pbq_source_* generators unguarded), ADV-05 (tests miss ordering), ADV-06 (Q3110 wording). All fixed: content_versions.commit (ledger first + rollback), revision_integrity orphan check, all PBQ forms invalidated, non-invalidating PBQ rows refused, pbq_source_* + seed_content_revisions retired, revision_key_preserved skips tool rows, registry now covers every writing tool; 5 mutants all detected.
- [x] Content batch v1 APPLIED (6 items, rows written by apply_revisions). First apply rolled back byte-for-byte (display fingerprints from raw dicts ≠ loaded Question defaults) → content_versions.loaded_view + bank-wide fingerprint-agreement test → re-applied; integrity agrees; only the 6 records changed vs snap-advv1. Pre-existing apply_revisions bug fixed (indent detector) and domain_2_objective_2_5.json formatting restored (2 changed lines). Full core suite running → scratchpad/full2.
- [x] Advisory review advisory-v2-20261112 (NOT a formal cycle; snap-advv2): ADV-02/03/04/06 VERIFIED-FIXED, ADV-01/05 PARTIAL → ADV2-01 high (recovery stopped at first failed restore; replace-then-interrupt not restored), ADV2-02 (same-second rows defeat orphan check), ADV2-03 (two surviving mutants). CYC14-02/04 VERIFIED-FIXED (honest/legacy/production-mock: 15 consumers unchanged); CLI labels isolated; 6 live corrections match exactly; Q0002 ACCEPT. Fixed: commit records each path before writing, restores all (ledger last) and raises IncompleteRecovery when a restore fails; microsecond revised_at + ledger-position tie-break; tests CommitRecoveryTests, OrphanCheckOrderingTests, PBQ ordering/recovery; 5 mutants (incl. the reviewer's 2) all detected.
- [x] Q0002 content_review recorded via apply_revisions (metadata only, no revision row; batch-q0002-2026-11-12.json). Effect: Q0002 answers now count as reviewed evidence. Reports regenerated (content-status: 28/28 complete_reviewed; coverage-matrix unreviewed_questions 0). AI review only (L3), not SME.
- [ ] Weighted 100-item content pass (advisory-content-weighted-20261112, snap-advw) running; core suite (scratchpad/full2) running on the pre-ADV2 tree → must re-run.
- [x] Weighted content pass (advisory-content-weighted-20261112, 100 items by domain weight, excluding the earlier 160): 99 CORRECT, 1 DEBATABLE (Q6514), 0 WRONG; 2 high (Q6316 SCIM explanation, Q6514 CVSS inference), 3 medium (Q1883, Q3568, Q4557 reasons). Batch v2 staged, sources checked (NIST private cloud, MS-ADTS StartTLS/636, RFC 7643 active (summary quote), FIRST CVSS 3.1 §2.1.1/§2.2), advisory-v3-20261112 review: 4 ACCEPT, Q4557 REVISE (ADV3-01) → stem now states the unprotected 389 listener → batch v2 APPLIED (rows: Q1883/Q3568/Q6316 display-only; Q4557/Q6514 graded+invalidating). ADV2-01..03 VERIFIED-FIXED by advisory-v3. Ledger 41 rows; integrity agrees; reports regenerated.
- [x] Test fallout of Q0002 review + batch v2 fixed (explicit tests/unreviewed_fixture.py for 8 tests; test_codex_fixes seeded-prefix; test_web_open_showings owner present + absent-owner assertion). FINAL suites on the final tree: core Ran 1628 OK (90 skip, 2 xfail); web Ran 107 OK (1 skip); browser Ran 34 OK; content_baseline --check agrees; data/user hashes unchanged. Session report: docs/completion/multi-hour-2026-11-12.md. Nothing committed. Formal cycles still 14/18.

## FL-04 S2 (implementer) — 2026-11-12
- S0 contract written: docs/completion/evidence-refactor/contract.md (closed schema tables for MCQ, PBQ incl. legacy rows without responses, mock record + items, ledger rows, open-session showings; rule registry with file:line; I1–I9 state; policy parameters with interim values). 24 row-rejection rules (= evidence_ingest.RULES).
- S2 shadow ingest (no consumer changed; evidence.py untouched): src/security_plus_engine/evidence_schema.py (frozen Answer, PBQResponse, LegacyPBQResult, VersionRef, RowRef(sha256), Rejection, enums, Policy with interim values only) and src/security_plus_engine/evidence_ingest.py (ingest -> immutable EvidenceLedger; decision = evidence.conforming + time_problem + union-find identity groups incl. item-less rows; rule id attributed per row; never raises on a row; file-level non-list -> HistoryFormatError).
- Tests tests/test_refactor_s2_ingest.py (21): differential vs accept_rows on the round-14 corpus (175 histories) + 450+ seeded mutants, I1 type-space fuzz (1,200 cases), I3 permutations (1,000), I2 generator-labelled neutrality (1,000), I5 harness round trip, rule-registry meta-test. REGISTERED_DIFFERENCES empty (CYC14-04 already fixed in accept_rows). Module: Ran 21 OK. Mutation-sensitivity probe: CYC14-04 regression and dropped time rules each make the tests fail.
- Full core suite (temp cwd, 83 min): Ran 1663, FAILED (failures=8, errors=31, skipped=91). None in the new module. 31 errors = tests' load_web_app helper (src[:-5]) vs web_app.py now ending in `if __name__ == "__main__": run()` (IndentationError); 1 failure = test_content_versions registry vs new tools/diff04_selection_pin.py (another agent, 13:20); 6 failures in test_test_sessions / test_web_service / test_web_open_showings pass in isolation and together with the new module (order/concurrency effect; web_app/exam_cli/pbq were edited by other agents during the run). Needs a clean re-run after the concurrent work settles.

## FL-05 S3 (implementer) — 2026-11-12
- SHADOW ONLY (evidence.py, consumers, pbq.py, content and existing test assertions untouched). evidence_schema.py: RecordType MOCK/LEDGER/SESSION, ShowingKind, Showing (link = production tag, owner resolved once by evidence.owner_of), MockMCQ (answered=False only for the writer's unanswered shape: CYC14-01 by construction), MockPBQ (native link VERIFIED/UNVERIFIABLE/CONTRADICTORY/NOT_ANSWERED: CYC14-05), MockSitting, Qualification; answered_at_note on Answer/PBQ events.
- evidence_ingest.ingest(study, pbq, mock=(), ledger=(), session_showings=(), ..., mock_options, mock_now): .mock_sittings, .showings, .withheld (production MalformedExposure <=> withheld), previous_showing / own_links / tainted / accounted. RULES (24) unchanged; new S3_RECORD_RULES (15: mock.*, ledger.*, session.*), QUALIFY_RULES (12 mock.q.*), SHOWING_RULES (K-rule, O-rule). CYC14-03: list item id -> mock record Rejection malformed_field.
- tests/test_refactor_s3_typing.py (27): differential vs readiness.mock_evidence (per sitting) and collect_exposures/owner_of/previous_exposure on the round-14 corpus + 240 mock and 400 ledger/session mutants; MOCK-01..08,10 via production writers, MOCK-09 AST; INV-09/INV-10 fuzz 1,000 each; I3 120 permutations; S3 rule registry. 3 REGISTERED_DIFFERENCES (CYC14-03-typed, typed-item-kind, answered-at-note diagnostic). Ran 27 OK; tests.test_refactor_s2_ingest Ran 22 OK. Corpus mocks are now item_superseded_version (PBQ revisions after recording; production agrees) -> honest mock base is generated live by the writers.
- Full core suite NOT run (coordinator).
