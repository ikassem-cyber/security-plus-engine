# Security+ SY0-701 Study Engine — consolidated final report (acceptance & pilot preparation, 2026-11-08)

**Single source of truth for the latest verified state.** Covers the Final Acceptance Master Prompt, the mandatory
real-browser addendum and the continuation instruction. Earlier reports are preserved unchanged in `history/`
(completion run, final run). All reviewers are **independent AI agents** (read-only, separate from the implementers);
**no human/SME has reviewed anything.**

## Verdicts
**ENGINEERING ACCEPTANCE: PASS**

**SUPERVISED PILOT READINESS: READY** (starts only with your approval)

**PRIMARY STUDY PLATFORM APPROVAL: CONDITIONAL**

**PERSONAL SECURITY+ EXAM READINESS: NOT VERIFIED**

## 1. Baseline → final (measured from source)
| Measure | Start of phase | Final |
|---|---:|---:|
| Assessment MCQs (independently AI-reviewed) | 2,968 (2,935) | **3,002 (3,001)**; 2 retired (Q2285, Q2341), Q0002 still unreviewed |
| Knowledge checks (separate pool) / PBQs | 722 / 77 | 722 / 77 |
| Concepts with reviewed easy / medium / hard item | **703 / 711 / 305** (previous report wrongly said 6 easy gaps; 15 was correct) | **717 / 718 / 315** |
| Acronyms meeting the gate | "327/327" — included a false positive (ACR-239 SAN) | **327/327** after the sense fix + reviewed SAN lesson/items |
| Mastery evidence policy | v1: one sure-correct item could "demonstrate" | **v4**: ≥ 2 distinct reviewed items; foundational implied by higher levels; misses cleared only by fresh evidence (FR-01) |
| Rule-table PBQ scoring | broad over-permissive rule kept 88–95% | **capped at 50%**; critical pairs 0 |
| Real-browser tests | none possible | **19 Playwright tests / 20 journeys, real Chromium** |
| Tests | core 857, web 50 | **core 943 OK (44 skips explained; 21:08–21:15 UTC), web 61 OK (21:04–21:05 UTC), browser 19 OK (21:05–21:07 UTC)** |

## 2. What changed and why
- **Coverage (Phase 1):** 32 legacy items independently reviewed and revised; 14 gap-fill items (Q3830–Q3843),
  18 advanced Domain-4 items (Q3860–Q3878) for weak hard-tier objectives (4.1/4.4/4.7/4.8/4.9), 2 SAN items
  (Q3890/Q3891) and a reviewed lesson patch for 3.4-C10/C21; Q2285/Q2341 retired with correctly mapped replacements
  (history keeps the original mapping); acronym matcher made sense-aware (SAN storage vs Subject Alternative Name),
  MAC/PAM remapped. The official SY0-701 PDF is **not in the repository** — only an agent transcription — so no
  definition or acronym sense is primary-source verified.
- **Mastery (Phase 2):** policy v2→v4 as above; derived from history on read, so existing histories need no
  migration; retired and unreviewed items are never served, never due and never evidence; a 12-hour hold spaces the
  second item of a dimension and cannot trap a learner; `mastery.reachability()` reports where the bank cannot
  support a dimension, and the UI says "Cannot be demonstrated yet: not enough reviewed questions" instead of
  implying weakness.
- **Quality (Phase 3):** 100-item high-risk MCQ audit (0 critical/high; 2 medium fixed); all-77 PBQ scoring audit
  (2 high + 7 medium fixed: over-permissive cap, malformed-input crashes); reviewed revision batches applied.
- **Browser (Phase 4 + addendum):** Playwright 1.64.1 + Chromium 156 installed with your authorisation into the
  web venv / user cache; three missing system libraries extracted from official Ubuntu packages without root (sudo was
  not used). `tests_e2e/` + `tools/run_e2e.sh` drive the real app on 127.0.0.1 with disposable data. UI fixes:
  honest unreachable-mastery display, rounded mock results, text status markers instead of glyphs, focus ring,
  policy version shown from the policy file.
- **Reliability (Phase 5):** synthetic learners (first-time, improving, struggling, overconfident guesser,
  underconfident, returns after 7/14/30/120 days, interrupted, repeated exposure, exhausted pool, malformed history)
  and a genuine subprocess restart; FV-01/FV-02 fixed; CS-13 (two tabs on one mock) accepted and documented.

## 3. Tests actually run (final application state)
See `test-evidence.md` for commands and environment. Final sequence (coordinator, after the last code change):
core **943 OK (44 skips explained; 21:08–21:15 UTC)**, web **61 OK (21:04–21:05 UTC)**, real Chromium **19 OK (21:05–21:07 UTC)**; learner-file hashes identical before and after.

## 4. Independent review findings
| Review | Result | File |
|---|---|---|
| Acronym semantics (34 rows) | 31 correct; SAN false positive, MAC, PAM fixed | `final-run/review-acronym-semantics.md` |
| High-risk MCQs (100) | 0 crit/high, 2 med (fixed), 11 low | `final-run/review-highrisk-mcq.md` |
| PBQ scoring (77) | 2 high, 7 med (fixed), 10 low | `final-run/review-pbq-scoring.md` |
| Batch reviews (gap-fill, adv-d4f, legacy, revisions, SAN) | per-item verdicts; repeats left out | `reviews/`, `final-run/review-*.json` |
| Acceptance changes | 2 med (AC-01/02) + 3 low → fixed | `final-run/review-acceptance-changes.md` |
| AC + UI fix batches | 1 med (FR-01) → fixed; 5 concerns | `final-run/review-ac-ui-fixes.md` |
| Browser E2E | 0 blocking; BR-01..05 fixed/documented | `browser-test-report.md` |

## 5. Defects
Register: `defect-register.md`. **No open critical, high or medium defect.** Open items: G-1 (design/content:
"understanding" mastery is demonstrable for only 50 of 718 concepts with today's bank, application for 646,
advanced for 40; 41 concepts support no dimension — reported in the UI), G-2 (2.1-C07 lacks an easy item), O-4
(Q0002 unreviewed, used as a lesson check), BR-02 manual mouse check, low findings listed.

## 6. Acceptance gates (A–P)
A PASS · B PASS (structural; primary source NOT VERIFIED) · C PASS (1 exception) · D PASS (AI review) · E PASS ·
F PASS (concern G-1) · G PASS · H PASS · **I PASS (headless Chromium)** · J PASS · K PASS · L PASS ·
M READY (approval) · **N NOT VERIFIED** · O PASS (approval) · **P NOT VERIFIED**. Evidence per gate:
`release-readiness.md`.

## 7. Unverifiable claims / unavailable sources
No official CompTIA PDF in the repo (AI judgement for definitions/acronyms); no human/SME review; no real learner
data; browser testing is headless Chromium only (no Edge/Firefox/WebKit, no screen reader, no human visual review).

## 8. Learner data and Git
`data/user/progress.json` `5bc5c31d…57ec`, `study_history.json` `aa06d385…750a`: unchanged throughout (checked before
and after every suite); gitignored. HEAD `e2a0ca0`; nothing committed, pushed, reset or cleaned; 330 status entries.
Mastery v2: `preview_inactive`.

## 9. Launch the app safely (Windows 11 + WSL2)
`cd ~/projects/security-plus-engine && SPE_DATA_DIR="$(mktemp -d)" tools/run_web.sh` → open http://localhost:8501.
Real data later: back up `data/user`, then `tools/run_web.sh`. Browser regression: `bash tools/run_e2e.sh`.

## 10. Supervised pilot
`pilot-protocol.md`: Day 0 disposable smoke test (includes the manual BR-02 mouse check), Day 1 baseline mock,
daily adaptive sessions + one PBQ + spaced review, retention mocks on days 7 and 14, defect/ambiguity logging,
pause conditions, mastery-prediction tracking.

## 11. Primary study tool?
**Conditional yes:** use it as your main tool *within the supervised pilot*, treating content as AI-reviewed,
mastery/readiness as conservative heuristics (understanding-level evidence mostly unavailable — G-1), and reporting
suspected wrong keys.

## 12. Before unrestricted release
SME review (5.1/5.4, hard items, PBQ scoring design, 427 definitions, 34 acronym senses with the official PDF);
close G-1/G-2; pilot evidence that mastery predictions hold; multi-browser and assistive-technology checks; commit.

## 13. Before recommending the real exam
All six criteria in `exam-readiness-protocol.md` from **your** performance: ≥ 3 fresh timed mocks averaging ≥ 85–90%,
every domain ≥ 80%, PBQ first attempts ≈ ≥ 85%, retention after 7–14 days, explaining distractors, and ≥ 85% on an
independent third-party question set. These are project targets, not CompTIA thresholds.

## Next exact action for you
Run the Day 0 smoke test: `cd ~/projects/security-plus-engine && SPE_DATA_DIR="$(mktemp -d)" tools/run_web.sh`, open
http://localhost:8501 in Edge, follow `pilot-protocol.md` Day 0, then tell me whether to commit and start the pilot.
