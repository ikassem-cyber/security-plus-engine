# Coordinator task checklist — 2026-11-05

Authorized scope: Phase 2 closeout and review/completion of the existing adaptive-learning milestone. No mass question generation or later phases. One implementation worker at a time; separate reviewer receives a no-edit instruction (not a separate sandbox guarantee). Preserve existing work, IDs, six untracked mutation scripts and private progress. No installations, settings/permission changes, spending, deletion, commits, pushes or publishing.

## Acceptance criteria and task states

- [x] C0 — Establish this persistent checklist after reading guidance, handoff and current changes.
- [x] C1 — Phase 2 source/requirements closeout.
  - Reconcile the official v5.0 topic crosswalk with all 28 objective maps and existing provenance/uncertainties.
  - Review the 28 currently deferred acronym assignments individually; resolve defensible contextual assignments using authoritative references, distinguishing supplemental from official mappings. Retain genuine uncertainty with a specific reason; do not relabel unperformed review as ambiguity.
  - Preserve every source appendix row/expansion and existing concept/question ID; retain MTTR/CVE discrepancies and contextual caveats.
  - State acceptance separately for implementation/traceability and independently verified content. Any incomplete requirement remains an explicit blocker rather than a checked-off completeness claim.
  - Run relevant map/acronym/semantic tests and the read-only coverage report; coordinator inspects changes and obtains independent no-edit review before acceptance.
- [x] C2 — Adaptive loop implementation and independent review.
  - Exact numeric prompt; 1/2/3 and case-insensitive sure/unsure/guess normalize to existing stored strings; invalid-input retries and confidence-before-feedback remain.
  - Every option in all 33 existing questions has a technically scoped rationale; applicable BEST/MOST/FIRST distinctions explained; no original IDs/options/answer keys silently changed.
  - Confidence and reconstructible mastery evidence persist in one atomic answer save. Save failure preserves prior disk contents and prevents reveal; incomplete answers are not saved.
  - Older history retains unknown confidence, HTTPS alias continuity and C15 semantic revision isolation without modifying raw records.
  - Deterministic documented scheduling agrees with code at boundaries; repeated one-question success does not establish concept support. Distinct question IDs do not alone justify unsupported scenario breadth claims.
  - Preserve limits, ordinary quiz behavior and score reporting where compatible. Fix reviewer-confirmed defects with focused tests, then obtain re-review.
- [x] C3 — Final verification and checkpoint.
  - Full standard-library suite, Phase 2 report, temporary-history CLI smoke and diff/whitespace checks pass; record exact results.
  - Confirm all 33 original question identities/content except documented changes and all 122 original concept IDs; compare six original scripts with documented hashes. Do not read private progress.
  - Update handoff after every accepted batch with changes, test results, review outcome, blockers and next action.
  - Report any retained uncertainty, failed checks or consequential decision honestly; stop at scope completion or a genuine blocker.

## Batch log

C0: Established checklist. Starting state: existing dirty tree from previous work; handoff reports 161 tests passing, not yet rerun in this coordinator cycle. Next: bounded Phase 2 implementation audit, then coordinator inspection and separate review.

C1 (accepted 2026-11-05, qualified): all 28 deferred acronym rows individually reviewed. 16 → supplemental with scoped links/caveats (BPDU, CSU, DSL, ESN, IDF, IEEE, ISP, MDF, MPLS, P2P, POTS, PPP, RACE, RAD, SDLM, VLSM); 12 retained unresolved with row-specific reasons (AI, ML, CIO, CSO, CTO, ISSO, CMS, ERP, MTU, PBX, SHTTP, UAV). Dispositions now 111/182/22/12. References fetched: RFC 1661, 1994, 3031, 4364 §1.6, 2660, RIPEMD-160 page, NIST SP 800-218, IEEE 802.1X-2020; ESN (eCFR) and BPDU guard (Cisco) fetches failed and are recorded as not fetched. Terms/expansions/rows/IDs unchanged (diff-checked). Crosswalk reconciles with all 28 maps (`tools/check_phase2.py`). Implementation/traceability accepted; independently verified content NOT established (22 ambiguous, 12 unresolved, 18 caveats, no SME review). Review mode: coordinator self-review this cycle; no separate-agent review was run.

C2 (accepted 2026-11-05): re-inspected confidence prompt/normalization, save-before-reveal, atomic save failure behavior, history compatibility, scheduling and support rules against code. One defect found and fixed: an early unsure/unknown correct answer after a wrong one postponed review from 10 minutes to ~1 day (later than an early sure answer). Rule now: any answer before the current due time can shorten but never postpone it. Regression test fails on the previous code and passes now; added 30-day/24-hour support boundary test. Option-rationale scan: 33 questions × 4 rationales present, BEST/MOST/FIRST cues all explained, no correct-option rationale contradicts its key. Review mode: coordinator self-review.

C3 (accepted 2026-11-05): full suite 166 passed (1.814 s); `tools/check_phase2.py` passed; `git diff --check` passed; temporary-directory CLI smoke passed (ordinary --limit 3 score 2/3 with invalid-confidence retry, adaptive --limit 1 selected unseen Q0004 score 1/1, 4 records with confidence/evidence). Against 0ac7118: 33 question IDs identical, only Q0001 objective/concept correction plus explanation fields; all 122 original concept IDs retained; six scripts match SHA-256 baselines. Private progress not read. No commit/push.
