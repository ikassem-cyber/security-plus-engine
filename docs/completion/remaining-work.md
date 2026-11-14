# Remaining work — LATEST (acceptance & pilot-preparation phase, 2026-11-08)

## Your next action
Run the **Day 0 disposable smoke test** in `pilot-protocol.md` in a real Windows browser (about 30 min), including the
BR-02 mouse check on a PBQ multi-select. Then decide on the approvals below.

## Needs your approval
1. Commit the working tree (330 entries; suggested split: engine+tests, content+reviews, docs+browser evidence).
2. Start the supervised pilot on real data (`pilot-protocol.md`).
3. G-1 decision: add content (≥ 2 reviewed understanding-level items per concept — ~670 concepts) **or** change the
   policy's dimension mapping so medium scenario items can evidence "understanding". Today understanding-level
   mastery is unavailable for most concepts (the UI says so).
4. O-4 Q0002 (unreviewed; used as a lesson-1.2 check): keep, review, or replace in the lesson and retire.
5. Mastery v2 activation (recommend: no — v1 policy v4 is the conservative engine).
6. Arrange SME review and obtain the official SY0-701 objectives PDF for primary-source checks.

## Authorised follow-ups (no approval needed)
- G-2: one reviewed easy item for 2.1-C07.
- Low findings: 11 MCQ (HR), 10 PBQ (PS), CS-10..13, WA-07..12 (see `defect-register.md`).
- Browser coverage beyond headless Chromium (Edge/Chrome headed via the pilot; screen reader).

## Not possible without real learners
Mastery calibration, readiness calibration, exam-readiness verdict (`exam-readiness-protocol.md`).

---

# Previous: after the final run (2026-11-08)

Ordered by importance. Items marked **approval** need the owner; the rest are ordinary authorised development.

## Needs the owner
1. **Commit decision (approval).** Nothing is committed; HEAD is still `e2a0ca0`. See `release-readiness.md` §"Safe to commit".
2. **Human/SME review (approval/resources).** 0 items are human-verified. Priorities: legal/regulatory items (5.1, 5.4),
   hard/advanced items, PBQ scoring design, the 427 lesson definitions without a primary source (`official_term_only`),
   and the 34 acronyms flagged `needs_verification`. Regenerate the reviewer package (`docs/phase3/c3/review-package.csv`
   predates the completion and final runs).
3. **D-1 mastery v2 activation (approval).** Still `preview_inactive`.
4. **O-1 mastery v1 evidence threshold (approval).** One sure-correct easy or hard item marks foundational/advanced
   "demonstrated"; with easy items now on 703/718 concepts this is weak. Recommendation: 2 distinct items for
   foundational (bump `policy_version`).
5. **Supervised local pilot (approval).** See `release-readiness.md`.
6. **Rule-table partial-credit decision** and the **three dropped attack-analysis PBQ topics** (carried over).
7. **O-3 concept remaps:** Q2285 (→ 2.4-C24 or retire), Q2341 (→ 4.2-C06).

## Content (authorised; quality-gated, not quotas)
- 6 taught concepts still lack an easy assessment item (reworks sent back twice; see `acceptance-coverage.md`).
- Hard tier: 305/718 concepts have a reviewed hard item. Not every concept warrants one; a targeted batch for
  high-weight objectives where multi-constraint decisions exist (4.x, 3.x) is the next content step.
- 33 legacy assessment items have no review record. They are excluded from mock exams (F-D07) and from mastery/review
  evidence (CS-02); review or retire them.
- Low content notes: CA-08/09 near-duplicates of knowledge checks, CA-11 weak distractors, CA-16/17 PBQ realism.
- PBQs: 77 (target 75–100 met). Competency balance and per-objective PBQ depth are in `metrics-final.json`.

## Code (authorised, low severity)
- FV-01 legacy unreviewed answers stay due in Spaced Review; FV-02 list-valued `confidence` crash (pre-existing).
- CS-10 multi-file installs are atomic per file only; CS-12 generation storage ignores `SPE_DATA_DIR` (fix before
  enabling generation); CS-13 two tabs on one mock.
- Web polish: WA-04 short-mock timer, WA-07 PBQ input labels (accessibility), WA-08, WA-09, WA-10 mock review scope,
  WA-11 caching for Objective Mastery (~2 s), WA-12 concept ID shown before the answer.
- Test invocation: run the suite with `-t <repo>` (`python3 -m unittest discover -s tests -t .` from a temp cwd with
  absolute paths, as in `test-evidence.md`). Without `-t`, 6 tests that import `tests.*` error (pre-existing); data
  safety no longer depends on `-t` (FV-03 fix).

## Verification not yet possible
- Real-browser / visual / accessibility testing (no headless browser installed; installing one needs approval).
- Learning-outcome validation of the adaptive engine and readiness calibration (needs real learners — pilot).
