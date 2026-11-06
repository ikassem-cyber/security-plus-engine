# Full-platform roadmap — Security+ SY0-701 Adaptive Mastery Study Engine

Created 2026-11-05. Living document: update after every accepted batch.

## 1. Goal and honesty rules

Goal: a standalone platform that can take a learner from beginner level to exam readiness for CompTIA Security+ SY0-701, covering all 28 official objectives (Exam Objectives document v5.0).

The exam date can move. Completeness, accuracy and learning effectiveness take priority over any date. **Before rescheduling, check CompTIA's published availability/retirement date for SY0-701.** This roadmap does not record a retirement date because none has been verified here.

Two kinds of "complete" are tracked separately and must never be conflated:

| Term | Meaning | Proven by |
|---|---|---|
| **Software-complete** | The feature exists, is tested, and handles errors and legacy data. | Automated tests, smoke runs, code review. |
| **Educationally verified** | The content is technically correct, covers the official objective, teaches effectively and its questions measure what they claim. | Source-traced review levels below plus, eventually, learner evidence. Tests passing never establishes this. |

### Content verification levels (used for every lesson module and question batch)

| Level | Name | Requirement |
|---|---|---|
| L0 | Generated draft | Written by an agent; no review. |
| L1 | Structurally valid | Passes automated schema, mapping, coverage and source-reference checks. |
| L2 | Agent source-reviewed | Author agent checked claims against cited sources and recorded caveats. Recorded **per concept** with `definition_basis`: `primary_source` (a fetched primary reference defines the term) or `official_term_only` (the official objectives name the term but nothing fetched defines it — the definition is agent-written and caveated). |
| L3 | Independent agent review | A separate read-only agent instance reviewed the batch against sources; confirmed defects fixed. **Not SME verification.** |
| L4 | Human/SME verified | A qualified person reviewed and signed off. No content is L4 today. |
| L5 | Learner-validated | Item statistics (enough attempts) show questions discriminate and lessons improve delayed performance. A single-user local tool may never collect enough attempts for this; L5 may remain unreached, and that is acceptable if stated. |

Status values in data files: `agent_draft` (L0–L2), `independent_agent_reviewed` (L3), `human_verified` (L4). `independently_verified` is `true` exactly when the status is `human_verified` (enforced). L0–L2 share one status value; the per-concept `definition_basis` and the module's `review.reviews` records show how far a draft got. An independent review record must name a reviewer different from the author.

## 2. Baseline at roadmap creation (verified 2026-11-05)

Figures below are the starting point, before M1. Current figures are in the milestone log (§8).

- 166 tests passing; `tools/check_phase2.py` passes.
- Blueprint: 5 domains, 28 objectives, 682 concepts (677 source-aligned, 5 supplemental). All `independently_verified=false`.
- Acronyms: 327 rows — 111 mapped, 182 supplemental, 22 ambiguous, 12 unresolved.
- Questions: 33 (22 concepts, objectives 1.2, 1.4, 2.1, 4.5), each with four option rationales.
- Adaptive policy v1: confidence before reveal, atomic evidence, deterministic spaced review, conservative two-question concept support.
- No lessons, PBQs, practice exams, pathways or readiness assessment.
- Open content issues: 22 ambiguous + 12 unresolved acronym rows, 18 concept caveats, no SME review.

## 3. Content workflow (applies to every batch)

1. **Plan the batch** — one objective (or a smaller slice). Never hundreds of items without a validated small batch first.
2. **Source check** — official objective topics from `sy0_701_coverage.json`; definitions from primary references (NIST, RFCs, OWASP, vendor standards). Record each source with URL, authority type and retrieval date. Failed fetches are recorded as not fetched; no citation from memory is presented as fetched.
3. **Author** — lesson module JSON plus questions. Mark interpretations and contested classifications as caveats instead of hiding them.
4. **Automated validation** — schema, concept coverage, question mapping, source references, answer-position balance, rationale completeness.
5. **Independent read-only review** — a separate agent with a no-edit instruction reviews technical accuracy, ambiguity, answer-key defensibility, and teaching clarity.
6. **Fix confirmed defects**, re-run tests, record the review in the module's `review` block, then set status.
7. **Update** this roadmap, `docs/coordinator-checklist.md`, `docs/handoff.md`.

### Question quality criteria

- Exactly one defensible best answer given the stated facts; distractors plausible but wrong for a stated reason.
- Rationale for every option; BEST/MOST/FIRST/PRIMARILY cues explained.
- Scenario items test application, not recall of a keyword appearing in the stem.
- No answer position used for more than 40% of a batch's keys.
- At least two non-near-duplicate questions per concept (the adaptive "supported" threshold needs two distinct questions).
- Original wording; no copied commercial/exam content.

### Lesson quality criteria

Each concept section has: plain-language definition, explanation, at least two examples, at least one misconception or boundary case, exam cues, and source references. Each module has learning outcomes, prerequisites, at least one comparison, a text diagram with a text alternative, worked examples, a practice exercise, a summary, caveats and a review record.

## 4. Milestones

Ordered so that usable, reviewed study material arrives early. Each milestone lists software and educational acceptance criteria separately.

### M1 — Curriculum architecture and pilot objective 1.1 *(done)*

Software:
- Lesson module schema + validator (`curriculum.py`), curriculum index, CLI: `--lessons`, `--lesson ID`, `--exercise ID`, `--objective ID` quiz filter.
- Validator enforces: every blueprint concept of the objective covered exactly once; known concept/question/source IDs; diagrams have text alternatives; reviewed status requires a matching review record; `independently_verified` cannot be true without a human review record.
- Two-axis classification exercise engine (reusable for later PBQ-style matching). Exercise answers are not saved (no private-data schema change).
- Existing 33 questions, IDs, history behavior and tests preserved.

Educational:
- Objective 1.1 module: all 10 concepts, ≥2 original questions per concept (20 total) with option rationales.
- Reaches L3 (independent agent review) with confirmed defects fixed. L4 not claimed.

### M1b — Official objective coverage framework *(done 2026-11-05)*

Software:
- Standard-library PDF extraction (`tools/pdf_text.py`) and outline parser (`tools/official_objectives.py`), with a checksum guard against auditing a different document.
- Committed transcription `docs/sources/sy0-701-v5-objectives.tsv`: 797 official items with exact text, parent paths, levels and pages.
- Matrix builder `tools/build_coverage_matrix.py`, with explicit MANUAL and SUBSTANTIVE_HEADINGS decisions. The matrix is `data/sy0_701_official_items.json`.
- `coverage.py` reports mapped, missing_concept, taught, assessed, reviewed and evidence as separate dimensions. Evidence is computed at run time from local history and never stored. CLI: `--coverage [OBJECTIVE]`.

Educational / traceability:
- 797 items. At the audit: 675 linked directly to concepts, 81 grouping headings, and **41 substantive headings with no concept of their own (gaps)**; 756/797 mapped.
- Batch 3 resolved the gaps: 37 new concepts and 4 documented exceptions, giving 797/797 mapped.
- Acronyms: 81 appear in objective text as the acronym, 13 as the expansion, 233 are appendix-only.
- Independent agent review: the reviewer rebuilt the outline itself and agreed on all 797 items; it found no wrong direct links. Its findings (the overclaimed "797/797", acronym misses, validator gaps) were fixed. Not human-verified. Details in `docs/coverage-audit.md`.

Acceptance for every later module: its objective's `missing_concept` headings get a concept and lesson section, or a recorded reason why the children carry the full meaning.

### M2 — Pilot evaluation and Domain 1 modules (1.2, 1.3, 1.4)

- **1.2 complete (batch 3):** Part B plus study sections and immediate knowledge checks for 1.1 and 1.2, at L3.
- **Next: 1.3, then 1.4** (1.4 is large and will be split). Each needs sections with knowledge checks and lessons for its heading concepts (1.4-C40 to C43).

Progress:
- **1.2 Part A done (2026-11-05):** 20/36 concepts (CIA through Policy Enforcement Point), 3 exercises and 42 new questions (Q0054–Q0095). L3 after content review, re-review and final checks.
- **1.2 Part B next:** physical security, sensors, deception technology, and concepts for the "Physical security" and "Deception and disruption technology" headings.
- An automated test now blocks lesson examples that copy their own concept's check questions. This was found during 1.2 review, and 1.1 was corrected too.


- Learner uses the 1.1 module; collect feedback (what was unclear, too long, missing). Adjust the template before scaling.
- Author 1.2, 1.3, 1.4 one at a time through the workflow. 1.2 and 1.4 already have 3 questions; expand to ≥2 per concept (1.2: 36 concepts, 1.4: 39 → large; split each into 2–3 sub-batches).
- Acceptance: each module L3; per-concept question minimum met; Domain 1 study path usable end-to-end.
- Resolve or explicitly retain the Domain 1 acronym ambiguities touching these modules (e.g., MAC, RA, SHA, CTM).

### M3 — Remaining 24 objective modules

Suggested order (foundation first, then exam weight): 2.1–2.5 → 3.1–3.4 → 4.1–4.9 → 5.1–5.6. One objective per batch; large objectives split.

- Acceptance per module: as M1 educational criteria, plus sections with immediate knowledge checks. Program acceptance: 28/28 modules at L3, every one of 719 concepts covered by a lesson section and ≥2 assessment questions, and the coverage report shows every item taught and assessed.
- Expected question volume: ~1,440 assessment questions minimum (2 × 719), plus about one knowledge check per concept, before multi-concept scenarios. This is many batches; do not compress review to go faster.

### M4 — Practical exercises and PBQ-style simulations

Exercise types, each with its own validator and tests: classification/matching (from M1), ordering (incident response steps, change-management steps), log analysis (identify indicator lines in synthetic logs), firewall/ACL rule interpretation and ordering, network diagram control placement (text-described topology), configuration interpretation (e.g., TLS, password policy, cloud IAM snippets), troubleshooting.

- Software: partial credit scoring, saved results using the existing atomic history pattern with a new record type and schema version; old history loads unchanged.
- Educational: ≥1 exercise for each of the seven "Given a scenario" objectives (2.4, 3.2, 4.1, 4.5, 4.6, 4.9, 5.6), plus exercises for other objectives where practical skills apply, all synthetic data, independent review of every answer key.

### M5 — Adaptive mastery v2

Inputs: correctness, confidence (calibration), repeated exposure, retention across intervals, first-exposure performance on unseen questions (strongest signal of transfer), PBQ results.

- Software: versioned policy v2 alongside v1; replay from raw evidence; deterministic with injected clock; synthetic-history simulation tests; documented formulas.
- Acceptance: concept states (`not_started`, `learning`, `supported`, `retained`) with explicit evidence rules; a concept cannot be `retained` without a correct sure answer on a previously unseen question and a correct delayed (≥7 days) review. Calibration report (sure-but-wrong rate). No probability claims without data.

### M6 — Personalized pathways

- Prerequisite graph between objectives/concepts (reviewed, not generated blindly); diagnostic placement quiz; weak-area remediation linking a missed question to the lesson section and comparison that teaches it; daily plan mixing due reviews, new lessons and remediation.
- Acceptance: every question links to a lesson section; remediation for each wrong answer points to existing content; plan generation tested with synthetic learner states.

### M7 — Timed practice exams, analytics, readiness

- Practice exams: up to 90 items, 90 minutes (CompTIA's published format — re-verify before implementation), domain-weighted (12/22/18/28/20), PBQs included, no feedback until end, review mode after.
- Analytics: per-domain/objective/concept accuracy, first-exposure accuracy, calibration, coverage of content studied.
- Readiness: evidence checklist, not a pass prediction — e.g., all objectives studied, ≥2 full timed exams on unseen items ≥ an explicit threshold, no domain below threshold, retention reviews current. Any percent-to-scaled-score mapping is unverified and must be labelled so.
- Acceptance: exam assembly tests (weights, no repeats, timing), analytics tests on synthetic history.

### M8 — Usable interface

- Stage 1: CLI menu (study / review due / quiz / exercise / exam / progress) using the standard library.
- Stage 2 (requires approval if it needs a dependency): local-only web interface. No external services; data stays local.
- Accessibility acceptance: keyboard-only operation, screen-reader-friendly plain text, no meaning by color alone, every diagram has a text alternative, adjustable pace (no forced timers outside exam mode).

### M9 — Hardening and independent review program

- Progress export/backup and schema migration tooling (never rewriting raw history without explicit approval).
- Periodic full-bank audits: duplicate/near-duplicate detection, answer-position balance, stale-source checks, item statistics once enough attempts exist (flag items everyone misses or everyone gets right).
- Optional human/SME review pass to reach L4 for high-weight domains.

## 5. Program-level acceptance metrics

| Dimension | Metric | Target for "platform complete" |
|---|---|---|
| Objective coverage | Modules at ≥L3 | 28/28 |
| Concept coverage | Concepts with lesson section + ≥2 assessment questions | 719/719 (or documented exclusion with reason) |
| Official item coverage | Items mapped / taught / assessed / reviewed (`--coverage`) | 797/797 on every dimension; currently 797 mapped, 48 taught, 71 assessed, 47 reviewed at L3 |
| Question independence | Lesson examples that copy a same-concept check question | 0 (enforced by test) |
| Instructional quality | Lesson criteria in §3 pass validator + reviewer | 100% of modules |
| Question validity | Independent review defects open | 0 confirmed open; ambiguities documented |
| Traceability | Concept sections and overviews cite declared sources | 100% (necessary, not sufficient for correctness) |
| Definition sourcing | Concepts with `definition_basis: primary_source` | Reported per module; every `official_term_only` concept carries a caveat (enforced) |
| Technical correctness | Confirmed reviewer defects open; contested classifications documented | 0 open (agent review only; not SME verification) |
| Accessibility | Criteria in M8 | All met |
| Retention | Delayed-review accuracy measured per concept | Reported (not targeted) until enough data |
| Privacy | Private progress never committed/uploaded | `data/user/` ignored; tests use temp files |

## 6. What you can study now, and next

- Available now: `--lesson 1.1`, `--exercise 1.1`, `--objective 1.1 --adaptive`; then `--lesson 1.2` (Part A only), `--exercise 1.2`, `--objective 1.2 --adaptive`. Track progress with `--coverage 1.2`. The original questions on 2.1, 1.4 and 4.5 remain available.
- Until a module exists for an objective, use the official objectives PDF as the checklist and a separate reference for explanations; this platform is not yet a sole resource.

## 7. Risks and open issues

- Agent-written content can be confidently wrong. Mitigation: source tracing, caveats, independent review, and eventually SME review. L3 is not L4.
- CompTIA classifications sometimes differ from NIST (e.g., CompTIA's "physical" category has no FIPS 200 counterpart; NIST SP 800-53 Rev. 5 no longer labels control classes). Lessons must teach CompTIA's framing while noting differences.
- Open Phase 2 items (22 ambiguous, 12 unresolved acronyms, 18 caveats) must be addressed in the module that covers them. Eight appendix rows used in objective text are not yet `mapped`: CVE, DMARC, MTTR, RFID, URL, PAM, DoS and IP.
- 41 substantive official headings have no concept of their own (coverage audit finding 9).
- Agent reviewers missed the example/question duplication in 1.1. This shows L3 review is fallible; automated checks complement it, but neither replaces SME review.
- Volume: ~1,400+ reviewed questions and 28 modules is a long program. Estimates are in batches, not dates.
- Interface work may eventually need a dependency; requires approval.

## 8. Milestone log

| Date | Milestone | Result |
|---|---|---|
| 2026-11-05 | Roadmap created | — |
| 2026-11-05 | M1b official coverage framework | 797-item transcription verified against the PDF word-for-word and by an independent rebuild. Matrix 756/797 mapped, 41 gaps. 282 tests. |
| 2026-11-05 | M2: 1.2 Part A | 20 concepts, 42 questions, 3 exercises, L3. 1.1 examples rewritten after the duplicate finding. |
| 2026-11-05 | Batch 3: 1.2 complete, immediate knowledge checks, gaps closed | 1.2 Part B (18 concepts incl. 2 heading concepts, 36 assessments); 52 knowledge checks for 1.1/1.2; `--study` workflow; 37 heading concepts and 4 exceptions closed the 41 gaps (797/797 mapped). Three independent reviews with re-reviews. 339 tests. |
| 2026-11-05 | M1 curriculum architecture + 1.1 pilot | Software complete; 1.1 module + Q0034–Q0053 at **L3** (independent agent review + re-review, all findings resolved). Not L4. 226 tests pass. Definition sourcing: 4/10 concepts `primary_source`, 6/10 `official_term_only` (caveated). Next: learner pilot feedback (M2 step 1). |
