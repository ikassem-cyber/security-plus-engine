# Independent review: personal exam-readiness model (2026-11-08)

Reviewer: independent read-only AI agent (Claude Code). L3-style agent review, **not** SME or human verification.
Scope: `readiness.py`, `mock_exam.py`, `progress.py`, `mastery.py` (readiness inputs), `web_app.py` (`page_readiness`,
`page_mock`), `exam_cli.show_readiness`, `data/exam_profile_sy0_701.json`, `docs/completion/exam-readiness-protocol.md`.

Method: synthetic histories built against the real bank (3,724 records; 2,999 validated, servable assessments; 77
reviewed PBQs), run through `readiness.readiness()` (and, for P1h, the real `assemble_form` → `MockExamSession` →
`score_session` → `mock_record` path). Everything ran from a fresh `mktemp -d` cwd with `SPE_DATA_DIR` set to an empty
temp dir (it stayed empty). No repository file except this one was written; `data/user/` was not touched. Existing
tests `test_b3_readiness` (15) and `test_mock_and_readiness` (14) pass. The probe scripts are scratch files and are not
part of the repo.

Baseline **B0** ("honest strong" learner): 250 sure-correct first attempts over 40 days, domain-weighted; 39 retention
attempts; 50 supported concepts; 5 reviewed PBQs at 0.9 "sure"; two 90-item validated mocks on different days at
85%/85% unseen → `evidence_consistent_with_readiness`. Each probe changes one thing from B0.

## Probe results

| Probe | Change from B0 | Verdict | Expected |
|---|---|---|---|
| P1 | both mocks: 89/90 items already studied, 1 unseen; 98% overall, 100% unseen | **consistent_with_readiness** | reject |
| P1h | real form assembly after drilling all but 12 items (6 added to the bank between mocks); 100% | **consistent_with_readiness** | reject |
| P2 | mock domain 1.0 at 40% (others 90–95%) | **consistent_with_readiness** | reject |
| P2b | study domain 1.0 at 76.7% + mock domain 1.0 at 40% | **consistent_with_readiness** | reject |
| P3 | all evidence 300 days old | not_yet (only `independent_concepts` fails) | reject: OK |
| P3b | P3 + 60 recent sure-correct attempts on 30 new concepts; newest mock 2026-01-11, PBQs 270 days old | **consistent_with_readiness** | reject |
| P4b | first attempts only on `difficulty: easy` items (216 unseen) | **consistent_with_readiness** | reject or flag |
| P5/P5b | every first attempt "guess" / "unsure" | not_yet | reject: OK |
| P6 | knowledge checks in place of assessments | insufficient_evidence | reject: OK |
| P7 | same attempts flagged provisional | insufficient_evidence | reject: OK |
| P8 | attempts on retired Q2285/Q2341; a mock containing Q2285 | CLI counts 252 unseen, web 250; mock qualifies in CLI (2) but not web (1) | consistent: **diverges** |
| P9 | 30 items × 20 repeats | insufficient_evidence (30 unseen, 570 repeated) | reject: OK |
| P10 | one PBQ ×10 (0.2 then 1.0) | first-attempt mean 20%; 1 distinct | OK |
| P10b | 5 PBQs served in a mock first, then "first attempts" in practice at 1.0 | **consistent_with_readiness**, confident_mean 100% | exclude |
| P11 | mock records with `minutes_used` 600 on a 90-min form | **consistent_with_readiness** | reject |
| P12 | every mock MCQ marked "guess" | **consistent_with_readiness** | flag |
| P13 | two mocks at 80% overall / 75% unseen | **consistent_with_readiness** | protocol needs 3 at ≥85–90% |
| P14 | 5 PBQs all objective 3.1, 70% | **consistent_with_readiness** | protocol needs ≥8 from ≥6 competencies at ≥85% |
| P15 | only mocks 400 days old | **consistent_with_readiness** | reject |
| P16 | mock summary says 95%, every stored item `correct: false` | **consistent_with_readiness** | reject |

## Findings

### RM-01 — High — Mocks of memorised items qualify
`mock_evidence` checks length and provenance only. The mock gate uses the stored `unseen.percent` (≥75%), which is
the score on whichever items were unseen. With one unseen item, a lucky answer gives 100%. Nothing caps how many
items were already seen. The protocol says to exclude any form where >20% of MCQs were seen in the last 14 days.
Repro: P1 (89/90 repeated, 98%/100%), and P1h on the honest UI path. P1h: a learner drilled all 2,987 other items,
six new items were installed between the two mocks, and each real `assemble_form` form had only 6 unseen items.
Verdict `evidence_consistent_with_readiness`.
Fix: in `qualifying()`, recompute exposure from the study, PBQ and mock history at `started_at`. Reject a form when
more than 20% of its MCQs were seen in the previous 14 days. Also require a minimum count of unseen items, e.g. ≥72
of 90. Do not use `unseen.percent` taken from a small denominator.

### RM-02 — High — No per-domain floor on mocks
The mock gate reads only `overall.percent` and `unseen.percent`. `by_domain` is ignored. Protocol criterion 2 needs
each domain ≥80% on every mock, with domains under 8 items pooled across the three mocks. The study-mode floor is
70% on confident first attempts, so it does not catch this either. Repro: P2 and P2b (study 1.0 = 76.7%, mock
1.0 = 40%) both give `evidence_consistent_with_readiness`.
Fix: add a `mock_domain_floor` gate (80%) over the qualifying mocks. Pool any domain with fewer than 8 items per form,
as the protocol says. Recompute it from `items`, not from the stored summary.

### RM-03 — High — Stale evidence is accepted
There is no recency window on qualifying mocks, PBQ first attempts, unseen first attempts, calibration or retention.
Only `independent_concepts` decays: `learning_state` counts a concept as supported only if its sure-correct answers
fall within the last 30 days. Thirty recently re-practised concepts are enough to unlock 300-day-old evidence for
every other gate. Repro: P3b (newest mock 10 months old) and P15 (mocks 400 days old) both give
`evidence_consistent_with_readiness`.
Fix: count mocks only from the last N days (e.g. 30), with the last qualifying mock within 14 days. Weight the
accuracy and calibration gates to a recent window (e.g. the last 60 days). Require the retention evidence to be recent.

### RM-04 — Medium — Mock thresholds are weaker than the protocol
The code needs 2 qualifying mocks at ≥80% overall and ≥75% unseen. Protocol criterion 1 needs ≥3 distinct timed
full-length mocks averaging ≥85–90%. Repro: P13 (two mocks at 80/75) passes. The page text quotes the code's
thresholds, so a learner can read "met" while the protocol fails.
Fix: set `min_mocks` to 3 and use an average ≥85% (each ≥80%). Alternatively, show "protocol criterion 1: not met"
as a separate row.

### RM-05 — Medium — PBQ gate is weaker than the protocol and does not check variety
The code needs ≥5 distinct PBQs with a sure-weighted mean ≥70%. Protocol criterion 3 needs ≥8 PBQs from ≥6
competencies at about 85%. Repro: P14 (5 PBQs, all objective 3.1, 70%) passes.
Fix: require `distinct_pbqs ≥ 8`, ≥6 distinct objectives or competency tags, and a mean ≥85%.

### RM-06 — Medium — PBQs already seen in a mock count as first attempts
`mock_exposures` tracks MCQs only (`kind == "mcq"`), and `pbq_evidence` takes no exposure argument. A learner sees
the PBQ scenario and its per-item score in the mock, so a later practice attempt is not a first attempt. Repro: P10b
gives confident_mean 100% from PBQs first served in a mock, and the verdict passes.
Fix: pass PBQ exposures from mock history into `pbq_evidence`. Use the mock-scored PBQ as the first attempt, or drop
later attempts.

### RM-07 — Medium — Verdict covers 4 of the 6 protocol criteria, and the UI does not say so
Criteria 5 (explaining why distractors are wrong) and 6 (an independent third-party set) are not measured, and no UI
or CLI text mentions them. Neither the Readiness page nor `show_readiness` links the protocol. The verdict label
"evidence consistent with readiness" is hedged and marked EXPERIMENTAL, which is good. The page does not say that it
measures performance on *this engine's question bank*, not exam readiness. It also puts "Concept mastery stages"
(bank mastery) on the same page without saying how the two differ. The Dashboard's `EVIDENCE_NOTE` does make this
distinction; the Readiness page does not.
Fix: rename the top verdict to e.g. "Bank-evidence gates: all met (protocol criteria 5–6 not measured)". Add a fixed
note on the Readiness page and in the CLI: "This shows mastery of the available question bank, not exam readiness.
Before booking, also complete protocol items 5 and 6 (docs/completion/exam-readiness-protocol.md)." Show the counts
(qualifying fresh mocks n/3, domains covered).

### RM-08 — Medium — Readiness ignores difficulty
No gate looks at `difficulty`. The `application` gate uses `assessment_demand`, and easy items still meet it. Repro:
P4b passes with only easy items: 216 unseen, 48 application, 59 retention. The bank has 757 easy and 357 hard
validated items.
Fix: report accuracy by difficulty. Require a minimum number of medium and hard first attempts (e.g. ≥40% of
unseen) at ≥75%, or weight the domain accuracy by difficulty.

### RM-09 — Low — Mock gate ignores confidence
Study gates count only "sure" answers, but the mock percentage counts guessed correct answers in full. Repro: P12
(every mock MCQ "guess") passes. The real exam does not reward confidence either, so this is low. Still, a mock won
by guessing is weak evidence. Fix: show `confidence_calibration` per mock on the Readiness page, and flag a mock where
more than 15% of correct answers were guesses.

### RM-10 — Low — Timing is not checked at readiness time
The web UI and CLI enforce the deadline (`submit` clamps to `deadline`). `qualifying()` does not check `minutes_used`
or `submitted_at − started_at`, so it relies on the record being honest. Repro: P11 (600 minutes) passes. Fix:
require `minutes_used ≤ duration_minutes` and a matching gap between `started_at` and `submitted_at`.

### RM-11 — Low — Mock summary is trusted, not recomputed
`overall.percent` and `unseen.percent` are read from the stored summary. Repro: P16 (summary says 95%, every item
`correct: false`) passes. The learner owns the file, so this is mostly self-deception or a corrupt-file risk. Fix:
recompute the percentages from `items[].points` and `max`, and reject the mock if they disagree.

### RM-12 — Medium — CLI and web disagree on retired items
The web page builds the pool with `ws.questions_by_id()`, which excludes retired items. `--readiness` passes all of
`QUESTIONS`. In the CLI, attempts on retired Q2285/Q2341 count as unseen evidence, and a mock containing a retired
item still qualifies. The web page drops both. Repro: P8 (CLI unseen 252 vs web 250; qualifying mocks 2 vs 1).
Items are usually retired for defects, and the protocol's decision rule needs "no confirmed answer-key defect
affected the evidence". Fix: one shared rule in `readiness.readiness()`: exclude attempts on, and mocks containing,
retired items, or count them only when the item was retired for a reason other than a defect.

### Verified guards (no finding)
These all held: same-item repeats count only as `repeated` (P9); PBQ repeats use the first attempt (P10);
guess/unsure first attempts are not evidence (P5/P5b); knowledge checks are excluded (P6); provisional and unreviewed
attempts are excluded (P7, and Q0002 is the only `agent_draft` item); retention uses fresh items on a concept with
≥7 days of spacing; calibration needs ≥30 "sure" first attempts with ≤10% wrong; MCQs reviewed after a mock count as
repeats.

Note: retention has no upper bound and no recency requirement (see RM-03). The protocol's "7–14 days" is a re-test
spacing, and the code applies "≥7 days".

## Criterion table

| Criterion (protocol # / brief) | Implemented? | Verified by probe? |
|---|---|---|
| 1 ≥3 fresh, timed, full-length mocks, avg ≥85–90% | Partly: 2 mocks, ≥80%, full length + validated; freshness only via unseen% (RM-01, RM-04); timing UI-only (RM-10) | Yes: P1, P1h, P11, P13, P15 inflate |
| 1 guard: exclude form with >20% seen in 14 days | No | Yes: P1/P1h pass |
| Exam-weighted forms | Yes (`allocate` by domain weights; readiness weights study accuracy) | Code read; P1h forms 90 items |
| 2 every domain ≥80% on every mock | No (study-mode floor 70% only) | Yes: P2, P2b pass |
| 3 PBQs ≥85%, ≥8 from ≥6 competencies, first attempts | Partly: first attempts and sure-weighting yes; 5 PBQs, 70%, no variety; mock exposure ignored | Yes: P10 ok; P10b, P14 inflate |
| 4 retention 7–14 days on different questions | Yes (fresh item, ≥7 days, ≥30 attempts ≥75%); no recency | Yes: P9 ok; P3b shows stale accepted |
| 5 explain distractors | No (not measured, not mentioned in UI) | Code/UI read |
| 6 unfamiliar third-party questions | No (not measured, not mentioned in UI) | Code/UI read |
| Confidence calibration | Yes for study first attempts; not in the mock gate | Yes: P5 ok; P12 passes |
| Unreviewed/provisional/knowledge-check exclusion | Yes | Yes: P6, P7 |
| Retired items excluded | Web yes, CLI no | Yes: P8 diverges |
| Bank mastery vs exam readiness distinguished in UI | Partly (EXPERIMENTAL warning; no bank-vs-exam statement on the Readiness page) | UI text read |
| Never "ready" without enough evidence | Hedged verdict; `insufficient_evidence` floor (150 unseen, 15/domain, 1 qualifying mock) | P1h/P3b/P4b reach the top verdict on weak evidence |

## Counts
12 findings: 0 critical, 3 high (RM-01, RM-02, RM-03), 6 medium (RM-04 to RM-08, RM-12), 3 low (RM-09 to RM-11).
