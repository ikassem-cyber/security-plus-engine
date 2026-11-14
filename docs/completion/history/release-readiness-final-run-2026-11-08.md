# Release readiness — final run (2026-11-08)

Verdict: **Development complete for the stated scope; automated verification and AI review complete; human/SME
validation outstanding; NOT production-ready. A supervised local pilot is technically ready but needs your approval.**

## Verification gates (master prompt, Phase 7)
| Gate | Status | Evidence |
|---|---|---|
| A — Repository integrity | **PASS** | HEAD `e2a0ca0` unchanged; no commit/push/reset/clean; learner hashes unchanged; 34 file modes restored to 644 after the CS-06 regression this run introduced and fixed |
| B — Objective coverage | **PASS** (with documented exceptions) | 28/28 objectives, 718/718 taught concepts with reviewed items, 797/797 official items mapped, 327/327 acronyms meet the lexical/mapping gate — `acceptance-coverage.md`, `coverage-matrix.md`, `acronym-coverage.md`. Exceptions: 6 concepts lack an easy item; hard tier on 305/718 (not required everywhere); 34 acronyms need sense verification |
| C — Question quality | **PASS** (AI review only) | every new item gated + independently AI-reviewed; 0 open critical/high; content sample 127 items: 0 critical/high, 4 medium fixed |
| D — PBQ integrity | **PASS** | 77 PBQs, all pass the strengthened gate (PBQ-0042 hint fixed); grading edge cases in `test_new_pbqs`, `test_pbq`, `test_b4_pbq_integrity`, `test_web_final_fixes` |
| E — Adaptive learning | **PASS** (behavioural, synthetic) | `test_final_learner_scenarios` (33), `test_simulations`, `test_b2_adaptive`; mastery v2 `preview_inactive`; F-D05/F-D06 fixed. Not validated against real learning outcomes |
| F — Application functionality | **PASS** (automated) / **NOT VERIFIED** (visual) | web suites 50 OK; launcher smoke test; no real browser available |
| G — Regression testing | **PASS** | core 857 OK (35 skipped, all explained); web 50 OK — `test-evidence.md` |
| H — Security and privacy | **PASS** | no open critical/high; CS-01..09, FV-03 fixed and independently verified; local-only bind enforced by `tools/run_web.sh` |
| I — Documentation | **PASS** | `docs/web-interface.md` (Windows 11 + WSL2 launch), this file, `remaining-work.md`, `resume-checkpoint.md` |
| J — Release evidence | **PASS** | `final-report.md` links each conclusion to files and commands |

## Milestones (kept separate on purpose)
| Milestone | Status |
|---|---|
| Development complete (stated scope) | **Yes**, with the open items in `remaining-work.md` |
| Automated verification complete | **Yes** (core 857 OK, web 50 OK) |
| Independent AI review complete | **Yes** for every item and fix added this run, plus risk-based samples of existing content |
| Human expert (SME) validation | **Outstanding** — 0 human-verified items |
| Local supervised pilot | **Ready, blocked on your approval** |
| Production / public release | **Blocked** — needs SME review, browser/accessibility testing, pilot evidence |

## Learner data
`data/user/progress.json` `5bc5c31d…57ec` and `data/user/study_history.json` `aa06d385…750a`: identical at session
start, after every install, and at the end. No tool or test in this run wrote to `data/user/`; tests now refuse a
pre-set `SPE_DATA_DIR` (canary run proved it).

## Safe to commit?
**Yes, technically**: the full suites pass, no learner file is in the change set (`data/user/` is untouched and
`git check-ignore` confirms `.gitignore:29 data/user/` excludes both files), and every content change is gated,
reviewed and logged. It is a large change set (313 `git status` entries, tracked and untracked). Suggested split: (1) engine/tool fixes + tests,
(2) content batches + manifests/reviews, (3) docs/reports. **Not done — needs your approval.**

## Supervised local pilot — conditions
Use `tools/run_web.sh` on your own machine, starting with `SPE_DATA_DIR="$(mktemp -d)"` for a dry run. Treat
Readiness as EXPERIMENTAL. Report wrong keys via the defect register. Keep mastery v2 off.

## Approvals needed from you
1. Commit (and later push) this working tree.
2. Start a supervised local pilot with real study sessions.
3. D-1: activate mastery v2 (recommend: not yet).
4. O-1: raise policy v1 foundational evidence to 2 distinct items.
5. O-3: remap Q2285 and Q2341.
6. Rule-table partial-credit design; the three dropped attack-analysis PBQ topics.
7. Installing a headless browser for visual/accessibility tests (dependency install).
8. Arranging human/SME review.
