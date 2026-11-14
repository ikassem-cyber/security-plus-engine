# Codex independent audit — resolution ledger (opened 2026-11-08)

Source: independent read-only Codex audit pasted by the user (release blockers). Each finding is treated as a claim to
reproduce against the latest code, not as proven. Status values: OPEN → REPRODUCED / NOT REPRODUCED → FIXED (with
regression test that fails before and passes after) → INDEPENDENTLY VERIFIED, or REJECTED WITH EVIDENCE / UNRESOLVED.

| ID | Sev | Finding (summary) | Reproduced? | Root cause | Fix | Regression test | Independent verdict | Status |
|---|---|---|---|---|---|---|---|---|
| CX-1 | high | PBQ whole-task score credited to every mapped concept | REPRODUCED (W-J) | task-level subskill mapping | subitem-level crediting from reviewed `data/pbq_subitems.json` (1,862 subitems, reviewed with 5 corrections); no map → no concept evidence | tests/test_codex_fixes.py (fails on old code) | VERIFIED for wrong-answer case; final-audit.md FA-02: unselected should-not-select choices still credited in a 0-score task → fix in W-M | REOPENED |
| CX-2 | high | Spacing exhaustion; start() second pass bypassed hold | REPRODUCED | first-sure-correct-only spacing; hold not applied on all paths | delayed-retrieval rule (re-answer ≥ retention_gap_days after last exposure counts as fresh spaced evidence; thresholds unchanged); one shared hold on every selection path | tests/test_codex_fixes.py | PARTIAL → web pages fixed by W-K (CX2DisplayExposureTests); final-audit.md: VERIFIED | FIXED |
| CX-3 | high | Corrected keys keep old credit; retired items give evidence | REPRODUCED | no content versioning; retirement inconsistently applied | content fingerprints on new attempts; `data/content_revisions.json` (+ reviewed overrides for 7 judgements); pre-revision/retired attempts = exposure only in mastery and readiness | tests/test_codex_fixes.py | VERIFIED; invalidation judgements corrected per verifier (Q1831/Q2551/Q4853 no; Q2073/Q2081/Q1324/Q1726 yes) — overrides applied (content_revisions_overrides.json); final-audit.md: VERIFIED | FIXED |
| CX-4 | high | Provisional exposure dropped before exposure tracking | REPRODUCED | exposure derived after evidence filtering | exposure tracked independently of eligibility across mastery/readiness/mock/adaptive | tests/test_codex_fixes.py | VERIFIED | FIXED |
| CX-5 | high | Bank cannot support all intended levels; label fallback | ACKNOWLEDGED | classification + content pending | 4,226 items with reviewed levels installed (`data/evidence_levels.json`); ~1,220 new reviewed items; engine reachability 718/718 intended levels, 0 fallback items | reachability tests | VERIFIED (review-codex-fixes.md) | FIXED |
| CX-6 | med | Readiness/coverage use heuristic levels | REPRODUCED | separate classifier | one shared level accessor for mastery, readiness, coverage/acceptance matrices | tests/test_codex_fixes.py | VERIFIED (4,226/4,226 agree); acronym_coverage switched to shared accessor (W-K); final-audit.md: VERIFIED | FIXED |
| CX-7 | med | Abandoned mocks leave no exposure | REPRODUCED | exposure inferred from submitted attempts only | exposure_ledger.json written when mock items shown/archived; read by readiness and assembly; no credit | tests/test_codex_fixes.py | VERIFIED | FIXED |
| CX-8 | med | Semantic accuracy unverified; 427 definitions lack primary sources | known limitation | official PDF absent from repo | source-backed review only possible with sources | — | | OPEN |
| CX-9 | med | Originality/independence not established bank-wide | known limitation | | | | | OPEN |

## Final independent audit (docs/completion/mastery-repair/final-audit.md)
| ID | Sev | Finding | Status |
|---|---|---|---|
| FA-01 | med | 4 new items' reviewed levels only in staged file (label fallback) | FIXED by coordinator (live file synced; mr_install writes both); fallback items = 0 |
| FA-02 | high | PBQ should-not-select choices left blank credit concepts even in a 0-score task (224 subitems / 163 concepts) | IN PROGRESS (W-M) |
| FA-03 | med | item re-answered minutes after key reveal counts as distinct evidence | IN PROGRESS (W-M) |
| FA-04 | low | all-"guess" mocks qualify for readiness | IN PROGRESS (W-M) |
| FA-05 | low | spacing guard can return an unexplained empty step | IN PROGRESS (W-M) |

## Actual Codex CLI cycle 0 (codex-cli 0.167.0, `codex exec --sandbox read-only`, 2026-11-09 01:00–01:04 EST)
Prompt: docs/completion/codex/prompt-cycle0-fa.md · result: docs/completion/codex/cycle0-fa-result.md · log: cycle0-fa-log.txt.
Verdict FAIL. FA-02, FA-04, FA-05 VERIFIED-FIXED; CX-5 (718/718, 0 fallback) and CX-6 (0 disagreements / 4,230) VERIFIED.
| ID | Sev | Finding | Status |
|---|---|---|---|
| CDX0-02 | med | PBQ core/PBQ-dimension evidence bypass revealed-repeat filter (FA-03 residual) | IN PROGRESS (W-N, shared eligibility) |
| CDX0-05 | high | PBQ readiness ignores exposure ledger; exposed PBQs count as first attempts | IN PROGRESS (W-N) |
| CDX0-06 | med | acronym "demonstrated" accepts revealed repeats and stale evidence | IN PROGRESS (W-N) |
| CDX0-07 | high | mock qualification ignores content-version invalidation | IN PROGRESS (W-N) |
| CDX0-08 | low | retired PBQs keep PBQ-dimension mastery | IN PROGRESS (W-N) |

## Actual Codex CLI cycle 1 (2026-11-09 01:52–01:57 EST; prompt-cycle1.md, cycle1-result.md, cycle1-log.txt)
Verdict FAIL. CDX0-02/05/06/07/08 VERIFIED-FIXED (Codex re-ran its own repro code). Readiness has no "exam ready" branch (verified).
New: CDX1-06 (med, retention seeded by revealed corrections), CDX1-07 (med, v2 preview own eligibility), CDX1-08 (med, mock PBQ
version check at submission time), plus remaining CDX1 items in the result file → W-N repair round 2 (IN PROGRESS).

## Actual Codex CLI cycle 2 (2026-11-09 02:40–02:43 EST; prompt-cycle2.md, cycle2-result.md, cycle2-log.txt)
Verdict FAIL. CDX1-06/07/08/09 VERIFIED-FIXED. New: CDX2-01 (med, 60-day window missing on retention seed), CDX2-02 (med, v2 preview
counts revealed corrections), CDX2-03 (low, planner drops provisional exposure) → W-N repair round 3 (IN PROGRESS).

## Actual Codex CLI cycle 3 (2026-11-09 03:04–03:14 EST; prompt-cycle3.md, cycle3-result.md, cycle3-log.txt)
Verdict FAIL. CDX2-01/02/03 VERIFIED-FIXED; cycle-1 repros still fixed. New: CDX3-01 (med, coverage + answer-feedback "supported"
without evidence_ok), CDX3-02 (med, progress exposure lacks mock/ledger) — display paths; readiness gates not bypassed. → W-N round 4:
structural fix (APIs require one evidence-context object; scan test) (IN PROGRESS).

## Actual Codex CLI cycle 4 (2026-11-09 03:49–04:02 EST; prompt-cycle4.md, cycle4-result.md, cycle4-log.txt)
Verdict FAIL. CDX3-01/02 VERIFIED-FIXED (structural EvidenceContext). Coordinator core run on final code: 1074 OK (46 skipped).
New: CDX4-01 (med, unknown item IDs eligible as evidence), CDX4-02 (med, malformed exposure files fail open in web mastery) →
W-N round 5: fail closed everywhere (IN PROGRESS).

## Actual Codex CLI cycle 5 (2026-11-09 04:25–04:29 EST; prompt-cycle5.md, cycle5-result.md, cycle5-log.txt)
Verdict FAIL — one medium finding. CDX4-01/02 VERIFIED-FIXED; cycles 1–3 spot checks remain fixed; 0 new critical/high; 101 selected
tests passed; attainability spot check 1.1 and 4.2: all intended dimensions reached. Open: CDX5-01 (med, mock scoring stamps the
submission-time content version instead of the version shown) → W-N round 6: FIXED (mock forms store the shown MCQ fingerprint,
survives resume; score_session records the shown fingerprint and flags items changed since shown; legacy mocks without
fingerprints judged by sitting start; mock PBQ history records shown_at; engine-notes §18). W-N results: core 1082 OK (46 skipped),
web 61 OK (1 skipped), browser 19 OK, data/user unchanged, attainability 2314/2314 strong, 2304/2314 improving (unchanged).
Changed assertion: W-N's own §13 mock-record test expected the current fingerprint (the defect itself).

## Actual Codex CLI cycle 6 (2026-11-09 04:50–04:53 EST; prompt-cycle6.md, cycle6-result.md, cycle6-log.txt)
Verdict PASS. CDX5-01 VERIFIED-FIXED (Codex re-ran its cycle-5 repro); cycles 0–4 reproductions re-run and remain fixed; no new
CDX6 finding; 103 selected regressions passed (7 write-dependent tests excluded by the read-only sandbox); no attainability
regressions. Scope: evidence/mastery/readiness only — CX-8 (source verification) and CX-9 (originality) remain OPEN limitations.
Release-blocking Codex findings: none open.

## Seven-mode Codex CLI audit — cycle M1 (2026-11-09 05:48–05:53 EST; codex/prompt-modes1.md, modes1-result.md, modes1-log.txt)
Verdict FAIL — four medium findings, 0 critical/high:
| ID | Sev | Finding | Status |
|---|---|---|---|
| MODES1-01 | med | final review reveals unanswered items without recording exposure | VERIFIED-FIXED (M2, Codex re-ran its own repro) |
| MODES1-02 | med | session answers graded/fingerprinted against submission-time bank (cf. CDX5-01) | VERIFIED-FIXED (M2, Codex re-ran its own repro) |
| MODES1-03 | med | Sequential resume bypasses serving eligibility and spacing checks | VERIFIED-FIXED (M2, Codex re-ran its own repro) |
| MODES1-04 | med | nested session corruption passes validation; can crash after recording history | VERIFIED-FIXED (M2, Codex re-ran its own repro) |
W-O repair 1 results: core 1155 OK (59 skip), web 74 OK (1 skip), browser 25 OK, attainability unchanged, hashes unchanged.

## Seven-mode Codex CLI audit — cycle M2 (2026-11-09 06:26–06:29 EST; prompt-modes2.md, modes2-result.md, modes2-log.txt)
Verdict FAIL. MODES1-01..04 VERIFIED-FIXED. New:
| ID | Sev | Finding | Status |
|---|---|---|---|
| MODES2-01 | med | failed exposure writes permanently lose a completed session's exposure trail (no recovery after terminal-state commit) | VERIFIED-FIXED (M3) |
| MODES2-02 | med | answer review silently regrades saved answers against revised content | VERIFIED-FIXED (M3) |
| MODES2-03 | low | malformed item types crash validation instead of a safe session error | VERIFIED-FIXED (M3) |
W-O repair 2 results: web 75 OK (1 skip), browser 25 OK; core + attainability re-run by coordinator (see M3 section).

## Seven-mode Codex CLI audit — cycle M3 (2026-11-09 06:39–06:43 EST; prompt-modes3.md, modes3-result.md, modes3-log.txt)
Verdict FAIL. MODES2-01..03 VERIFIED-FIXED; MODES1 spot-checks pass. New:
| ID | Sev | Finding | Status |
|---|---|---|---|
| MODES3-01 | med | removing a bank item silently changes saved session scores and weaknesses | VERIFIED-FIXED (M4, original repros) |
| MODES3-02 | med | mock "Review missed items" bypasses revision-aware review | VERIFIED-FIXED (M4, original repros) |
| MODES3-03 | low | malformed pending-exposure sitting passes validation and crashes scoring | VERIFIED-FIXED (M4, original repros) |
W-O repair 3 results: core 1177 OK (61 skip), web 76 OK (1 skip), browser 25 OK (one earlier run failed a timing wait under load; test now waits for page render — no assertion changed), attainability 2314/2314 strong, 2304/2314 improving; hashes unchanged. (Coordinator's parallel round-2 core run superseded by code changes; not counted.)

Coordinator check on final round-3 code (07:2x EST): test_test_sessions 44 OK, test_modes_repair1 16 OK, test_modes_repair2 10 OK, test_modes_repair3 10 OK. The coordinator's earlier full core run (started 06:39, during W-O's round-3 edits) had 1 error (KeyError 'option_explanations' in test_mock_review_explains_every_option…) — run overlapped mid-edit code; that test passes on final code.

## Seven-mode Codex CLI audit — cycle M4 (2026-11-09 07:16–07:23 EST; prompt-modes4.md, modes4-result.md, modes4-log.txt)
Verdict FAIL. MODES1–3 VERIFIED-FIXED (original scenarios); class-wide repair incomplete:
| ID | Sev | Finding | Status |
|---|---|---|---|
| MODES4-01 | med | strict schema still accepts records that crash after recording or during review (partial answer processing) | VERIFIED-FIXED for original repro (M5); class claim still open → see MODES5 |
| MODES4-02 | med | end-of-session (deferred) feedback reveals keys at finish without a reveal-time exposure → immediate sure-correct repeat counts | VERIFIED-FIXED for original repro (M5); class claim still open → see MODES5 |
W-O repair 4 results: core 1189 OK (61 skip), web 76 OK (1 skip), browser 25 OK, attainability 2314/2314, 2304/2314; hashes unchanged.
Cycle cap for this phase extended by user to 15 total (QUEUED #3).

## Seven-mode Codex CLI audit — cycle M5 (2026-11-09 09:00–09:07 EST; prompt-modes5.md, modes5-result.md, modes5-log.txt)
Verdict FAIL (cycle 5 of 15). MODES4-01/02 original repros VERIFIED-FIXED; class-wide claims not established (repair-4 fuzz walker
visited only first three list elements; consumer runner omitted cached-feedback paths and PBQ re-answer).
| ID | Sev | Finding | Status |
|---|---|---|---|
| MODES5-01 | med | cached feedback re-rendered later without restarting the revealed-repeat interval (sessions, Sequential, Adaptive) | VERIFIED-FIXED for original repros (M6) |
| MODES5-02 | low | PBQ re-answer bypasses deferred-feedback and reveal accounting | VERIFIED-FIXED for original repros (M6) |
| MODES5-03 | low | schema-valid huge PBQ numeric (10**400) crashes scoring (OverflowError) | VERIFIED-FIXED for original repros (M6) |
Three-attempt rule triggered for both classes → root-cause investigation: docs/completion/modes/root-cause-reveal-and-schema.md
(opt-in reveal call sites; validate-then-use-raw-dicts + sampled fuzz + no compute-then-commit). Repair 5 changes the mechanism.
W-O repair 5 (structural) results: core 1209 OK (61 skip), web 76 OK (1 skip; earlier run exposed test_web_app writing reveals under cwd → now isolated), browser 25 OK, attainability 2314/2314, 2304/2314; hashes unchanged.

## Seven-mode Codex CLI audit — cycle M6 (effective "reasoning effort: high"; 11:21–11:41 EST; prompt-modes6.md, modes6-result.md, modes6-log.txt)
Verdict FAIL (6 of 15). MODES5 original repros fixed. New:
| ID | Sev | Finding | Status |
|---|---|---|---|
| MODES6-01 | med | Adaptive Session loses shown fingerprint; cached questions not revalidated (retired still shown) | FIXED by W-O repair 6 (tests/test_modes_repair6.py); verify in M7 |
| MODES6-02 | med | open quiz showings absent from shared exposure map (Adaptive selection, mock "unseen") | FIXED by W-O repair 6 (open_showing_exposures) — W-N wiring into shared exposure source pending; verify in M7 |
| MODES6-03 | med | mock answer review omits every PBQ solution/debrief | FIXED by W-O repair 6 (tests/test_modes_repair6.py); verify in M7 |
| MODES6-04 | low | public score_session returns keys without reveal; gate whole-session review allows unfinished end-feedback session; AST scan not exclusive | FIXED by W-O repair 6 (tests/test_modes_repair6.py); verify in M7 |
| MODES6-05 | low | malformed mock recovery raises uncaught TypeError | FIXED by W-O repair 6 (tests/test_modes_repair6.py); verify in M7 |
| MODES6-06 | low | boundary reports "nothing written" after answer + reveal committed (feedback built after writes) | FIXED by W-O repair 6 (tests/test_modes_repair6.py); verify in M7 |

## Mastery-repair phase — cycle 7: targeted HIGH-effort re-audit of previously passed components (effective "reasoning effort: high"; 11:21–11:41 EST; prompt-cycle7-reaudit.md, cycle7-result.md, cycle7-log.txt)
Verdict FAIL (7 of 15). Confirms the user's concern: the effort-"none" PASS (cycle 6) missed defects.
| ID | Sev | Finding | Status |
|---|---|---|---|
| CYC7-01 | HIGH | answer exposure during an open mock (practice reveals mid-sitting) doesn't invalidate fresh mock evidence; PBQ first-attempt ordering by shown_at lets a later mock displace an intervening practice attempt | FIXED by W-N round 7 (evidence.collect_exposures, re-derived verdict, family-aware distinctness; §19) — verify in cycle 8 |
| CYC7-02 | med | verdict trusts stored `correct`/`concept_id`: missing/contradicting answers get credit; editing concept_id redirects mastery | FIXED by W-N round 7 (evidence.collect_exposures, re-derived verdict, family-aware distinctness; §19) — verify in cycle 8 |
| CYC7-03 | med | knowledge checks give displayed support and qualify as mock assessments (purpose not in shared verdict) | FIXED by W-N round 7 (evidence.collect_exposures, re-derived verdict, family-aware distinctness; §19) — verify in cycle 8 |
| CYC7-04 | med | semantically malformed exposure rows (bad timestamps) silently dropped → fail open | FIXED by W-N round 7 (evidence.collect_exposures, re-derived verdict, family-aware distinctness; §19) — verify in cycle 8 |
| CYC7-05 | med | mock validation accepts contradictory answered flags (all-guess mock qualifies) and drops provisional flags | FIXED by W-N round 7 (evidence.collect_exposures, re-derived verdict, family-aware distinctness; §19) — verify in cycle 8 |
| CYC7-06 | med | distinctness by question_id only — identical content / same-scenario pairs (e.g. Q1733/Q1734, Q2474/Q6502) satisfy "≥2 distinct items" | MECHANISM FIXED (W-N round 7; family file pending G-RB) — verify in cycle 8 |
Root cause (coordinator): same pattern as modes class B — evidence code trusts raw stored fields instead of parsing records strictly and
re-deriving facts (correctness, concept, purpose, exposure) from the bank and one exposure source; and "distinct" was defined by ID.
W-O repair 6 results: web 76 OK (1 skip), browser 25 OK, mode modules 159 OK; full core + attainability to be run by coordinator
after W-N round 7 lands (an interim W-O run saw 14 test_cdx0_evidence failures while W-N was mid-edit in evidence.py — not counted).

W-N round 7 results: core 1242 OK (61 skip), web 76 OK (1 skip), browser 25 OK, attainability 4618/4628 (identical per objective),
hashes unchanged. Changed assertion: test_odd_typed_records_never_crash (timeless PBQ row now withheld — stricter). Remaining: web_service
wiring of open_session_showings (W-N doing it now).
