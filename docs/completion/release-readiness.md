# Release readiness — acceptance & pilot-preparation phase (2026-11-08, final state)

Previous version: `history/release-readiness-final-run-2026-11-08.md`. Evidence: `test-evidence.md`,
`browser-test-report.md`, `defect-register.md`, `acceptance-coverage.json`, `final-run/*`.

## Acceptance gates
| Gate | Status | Evidence |
|---|---|---|
| A — Repository & learner-data integrity | **PASS** | HEAD `e2a0ca0`, nothing committed/pushed/reset; 330 `git status` entries; `data/user/` hashes identical before/after every suite (`5bc5c31d…`, `aa06d385…`), gitignored |
| B — Objectives, concepts, acronyms | **PASS** (structural) / **NOT VERIFIED** (primary source) | 28/28 objectives, 797/797 official items, 718/718 taught concepts, 327/327 acronyms meet the gate after the SAN false-positive was found and fixed; 34 acronym senses AI-reviewed (31 correct, 3 corrected). The official PDF is not in the repo, so nothing is primary-source verified |
| C — Easy/medium coverage, justified advanced | **PASS** with 1 exception | reviewed easy 717/718 (2.1-C07 missing), medium 718/718, hard 315/718 — advanced added only where multi-constraint reasoning is genuine (D4 batch +18) |
| D — MCQ key & explanation quality | **PASS** (AI review) | 3,001/3,002 assessments independently AI-reviewed; audits: 127-item sample + 100-item high-risk sample → 0 critical/high open; every option explained (gate) |
| E — PBQ realism, scoring, integrity | **PASS** | 77 PBQs; all-PBQ mechanical audit (41,800 random submissions, 230k monotonicity checks); 2 high + 7 medium fixed (over-permissive cap, malformed-input crashes); real-browser PBQ journeys pass |
| F — Bidirectional difficulty & conservative mastery | **PASS** with a design concern | policy v4: ≥ 2 distinct reviewed items, lucky guesses/repeats never count, single miss → at_risk, cleared only by a different item; increase/decrease/stable shown in synthetic tests and in the real browser. Concern G-1: "understanding" is reachable for only 50 concepts with today's bank (reported honestly in the UI) |
| G — Spaced repetition, persistence, recovery | **PASS** | subprocess restart test; browser refresh + full server restart journeys; malformed history/mock files handled; unreviewed/retired never due |
| H — Streamlit automated functionality | **PASS** | 61 AppTest/web tests OK |
| I — Actual browser end-to-end | **PASS** (headless Chromium) | Playwright 1.64.1 + Chromium 156; 19 tests / 20 journeys OK on the final app state, re-run by the coordinator; screenshots in `docs/completion/browser/`. Not covered: other browsers, headed human review, screen readers |
| J — Security, privacy, local-only | **PASS** | `tools/run_web.sh` binds 127.0.0.1 (verified); tests refuse a pre-set `SPE_DATA_DIR`; no paid APIs; no secrets |
| K — Full regression | **PASS** | core 943 OK (44 skips explained), web 61 OK, browser 19 OK |
| L — Independent review & defect closure | **PASS** | all critical/high/medium findings fixed and re-verified (see `defect-register.md` §Final review); lows listed |
| M — Controlled pilot readiness | **PASS — ready, awaiting your approval** | `pilot-protocol.md` |
| N — Human/SME validation | **NOT VERIFIED** | no human or SME has reviewed any item |
| O — Safe Git commit readiness | **PASS — awaiting your approval** | suites green; learner data gitignored and untouched; change set is large (330 entries) |
| P — Real learner exam readiness | **NOT VERIFIED** | no real learner data evaluated; `exam-readiness-protocol.md` defines the evidence needed |

## Verdicts
**ENGINEERING ACCEPTANCE: PASS** — all engineering gates (A–M, O) pass on the final state; limits are documented.

**SUPERVISED PILOT READINESS: READY** — starts only with your approval, per `pilot-protocol.md` (Day 0 disposable smoke test first).

**PRIMARY STUDY PLATFORM APPROVAL: CONDITIONAL** — usable as your main study tool during a supervised pilot, on these
conditions: treat content as AI-reviewed (not SME-verified); treat mastery levels and Readiness as conservative
heuristics (understanding-level evidence is unavailable for most concepts — G-1); report suspected wrong keys; keep
external practice questions as a cross-check.

**PERSONAL SECURITY+ EXAM READINESS: NOT VERIFIED** — requires the real-learner evidence in `exam-readiness-protocol.md`.

## Launch (Windows 11 + Ubuntu WSL2)
```bash
cd ~/projects/security-plus-engine
SPE_DATA_DIR="$(mktemp -d)" tools/run_web.sh   # disposable data first
tools/run_web.sh                               # your real data (after approval; back up data/user first)
```
Open http://localhost:8501 in Edge/Chrome. Browser tests: `bash tools/run_e2e.sh`.

## Before unrestricted release
SME review (5.1/5.4 legal items, hard items, PBQ scoring design, 427 definitions, 34 acronym senses with the official
PDF); content to close G-1 (≥ 2 reviewed understanding-level items per concept) and G-2; pilot evidence that mastery
predictions match later performance; a headed/assistive-technology accessibility check.

## Distinct gates (added 2026-11-09 by coordinator; status as of that date — never combined into one readiness claim)
| Gate | Scope | Status | Evidence / blockers |
|---|---|---|---|
| G-RB | Rule-B question-family independence, Domains 1+4 | ASSESSED PASS (eligibility constraint only) — NOT INSTALLED | conditions: C-1 applied (202 families/463 items; 49 levels < 2); C-2 the 10 integration tests outstanding; open user decision on 25 reverse-direction links; Codex cycle 8 pending |
| G-RB-235 | Rule-B for Domains 2, 3, 5 | NOT STARTED (scheduled) | draft families exist under older standards only |
| G-QB | Question-bank / explanation accuracy (CX-8) | OPEN | 427 definitions lacking primary sources (to be recounted); QUEUED #6 |
| G-COV | Official objective + acronym coverage | PASS (term coverage; independently re-verified) | 28/28 objectives, 797/797 items, 327/327 acronyms vs official v5.0; owner's local PDF is older v2.0; definition accuracy tracked under G-QB |
| G-ME | Mastery-evidence integrity | FAIL → repair in progress | Codex cycle 7 (high effort): CYC7-01 high + 5 medium; W-N round 7 running; Codex cycle 8 pending |
| G-SC | Practice / mock / PBQ scoring integrity (seven modes) | FAIL → repair done, re-audit pending | Codex M6: MODES6-01..06; W-O repair 6 done; Codex M7 pending (frozen snapshot) |
| G-SRT | Student Readiness Tracker (issue #2) | NOT STARTED (queued #7) | — |
| G-REG | Regression suites + independent review of evidence-core repairs | PENDING | full core/web/browser/attainability to run after W-N lands |
