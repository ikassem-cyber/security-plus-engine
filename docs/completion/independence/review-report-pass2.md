# Scenario-family independent review, pass 2 (CYC7-06)

**Reviewer:** W-Q, an independent AI agent. W-Q did not draft pass 2 (W-P did). This is **AI review, not SME review**, and nothing here is human-verified.

**Output:** `docs/completion/independence/families-reviewed-pass2.json`.
- Its `families` key uses the install format `{"FAM-id": [ids]}`.
- It passes `evidence.validate_families`.
- It contains every W-Q pass-1 reviewed family (`families-reviewed.json`), merged in.
- Nothing has been installed under `src/`.

## Method

- **Standard.** The same one as in pass 1:
  - **SAME_FAMILY:** answering one item materially gives away the other. That means the same concrete scenario, the same discriminating cue reworded, or one stem or answer stating the other's answer.
  - **INDEPENDENT:** everything else. A definition item and an applied item count as INDEPENDENT unless they share the specific cue.
- **SAME_FAMILY pairs.** I read all 108 pass-2 SAME_FAMILY pairs in full: stem, all options, key and explanation.
- **INDEPENDENT pairs.** I took a stratified random sample of 90 pass-2 INDEPENDENT pairs. The seed was `20261110`, using `random.Random`. Pairs were sorted by question ID and drawn stratum by stratum.
  - I read the distractors as well, which the drafter had not re-read for INDEPENDENT pairs.
  - Strata (sampled / population):
    - D1/D4 0.15–0.22: 20 / 295
    - D1/D4 0.10–0.15: 25 / 1,304
    - D1/D4 sample band 0.05–0.10: 10 / 39
    - D2/3/5 0.15–0.22: 25 / 376
    - D2/3/5 sample band 0.10–0.15: 10 / 37
- **Rebuilding families.** I used union-find over every approved SAME_FAMILY pair: my pass-1 pairs plus the approved and reversed pass-2 pairs.
- **Reachability.** I recomputed it with `mastery.reachability(QUESTIONS, families=...)`. This uses the levels in `data/evidence_levels.json`, counts each PBQ as its own unit, and lets higher dimensions imply foundational.

## Counts and reversals

- **SAME_FAMILY pairs:** 107 of 108 approved and 1 reversed to INDEPENDENT.
  - Q2585/Q2656 (5.2-C25): the hard item requires computing ALE and rejecting a cost-ineffective control. It is not a reworded within-tolerance acceptance.
  - Borderline pairs were kept when not clearly independent, because merging only reduces counted evidence. One example is Q2549/Q2673.
- **INDEPENDENT sample:** 83 of 90 approved and 7 reversed to SAME_FAMILY (3 of them borderline). The 7 pairs are:
  - Q0599/Q3707 (4.7-C14, D1/D4)
  - Q1145/Q5208 (watering hole)
  - Q1764/Q1765 (attestation)
  - Q2418/Q3318 (same SSRF metadata scenario)
  - Q1675/Q2564 (borderline)
  - Q0006/Q1042 (borderline)
  - Q0005/Q1040 (borderline, D2/3/5 0.10–0.15)
- **Total reversals: 8.**
- **Four-item families (P067, P073, P085): not split.** In each one, the fourth member links directly to a member that shares its specific cue. None is chained through an unrelated item.
  - Q3140 links to Q1648: a scan lists weaknesses; a pen test exploits them.
  - Q4914 links to Q1734: the documented-instructions cue for a processor.
  - Q2767 links to Q2474: a day-long RTO, 24-hour RPO and cost limit leading to a warm site.
- **Reviewed families:** 147 families covering 312 items. By size: 132 have 2 items, 12 have 3 and 3 have 4. The drafter's pass 2 had 141 families covering 300 items.

## Miss-rate estimates among drafter INDEPENDENT verdicts

| Stratum | Reversed / sampled | Rate (Wilson 95%) | Projected misses (95% upper) |
|---|---|---|---|
| D1/D4 0.15–0.22 | 1/20 | 5% (0.9–24%) | ~14 (65) |
| D1/D4 0.10–0.15 | 0/25 | 0% (0–13%) | 0 (170) |
| D1/D4 0.05–0.10 sample | 0/10 | 0% (0–28%) | 0 (8) |
| D2/3/5 0.15–0.22 | 5/25 (3 without borderline) | 20% (9–39%) | ~70 (137) |
| D2/3/5 0.10–0.15 sample | 1/10 (borderline) | 10% (2–40%) | ~3 (11) |

## Residual misses

**D1 + D4 (the Gate-1 subset).** Residual misses are low but not zero, and the subset is not verified clean.
- The point estimate is about 14 missed pairs among the judged INDEPENDENT verdicts, and none were found in the 35 sampled pairs scoring 0.05–0.15. The 95% upper bound across the judged bands is about 240 pairs, because the samples are small.
- About 2,245 D1/D4 pairs below 0.10 were never judged. The drafter's sample of that band found 1/40 (borderline), which projects roughly 56 more.
- The D1/D4 dimensions listed below are therefore a **lower bound**.

**D2, D3 and D5.** These domains are materially under-merged.
- About 70 missed pairs are projected in the judged 0.15–0.22 band (95% upper about 137).
- About 1,412 pairs at 0.10–0.15 were never judged. The combined drafter and reviewer evidence puts their SAME rate at about 10–17% counting borderline pairs, or about 2.5% without them.
- The tail below 0.10 was not sampled.
- Expect more D2/3/5 dimensions to fall below 2 if review continues.

## Intended dimensions below 2 distinct items under the reviewed families

There are 29 in total: 12 in D1/D4 and 17 in D2/3/5.
- With no families, every one of them is reachable.
- None has PBQ support.
- Foundational stays reachable in all 29 cases: by implication from a higher dimension for 27 of them, and on its own items for 5.3-C10 and 5.5-C08.
- Concepts marked * were also on the pass-1 list.
- 4.7-C14 is new relative to the drafter's 28 dimensions. All 28 of the drafter's dimensions are included here.

| Concept | Dimension | Units before → after |
|---|---|---|
| 1.1-C10 | understanding | 2 → 1 |
| 1.2-C15 | understanding | 2 → 1 |
| 1.2-C31 | application | 2 → 1 |
| 1.2-C32 | application | 2 → 1 |
| 1.2-C36 | understanding | 2 → 1 |
| 1.3-C02 | understanding | 2 → 1 |
| 1.4-C42 | understanding | 2 → 1 |
| 2.3-C15 | understanding | 2 → 1 |
| 2.4-C17* | understanding | 2 → 1 |
| 2.4-C19 | understanding | 2 → 1 |
| 2.4-C27* | understanding | 2 → 1 |
| 2.5-C13 | understanding | 3 → 1 |
| 3.2-C13 | understanding | 2 → 1 |
| 3.3-C16* | understanding | 2 → 1 |
| 3.4-C06 | understanding | 2 → 1 |
| 3.4-C17 | understanding | 2 → 1 |
| 4.3-C23* | understanding | 2 → 1 |
| 4.5-C06 | understanding | 2 → 1 |
| 4.6-C14 | understanding | 2 → 1 |
| 4.6-C26* | application | 2 → 1 |
| 4.7-C14 | understanding | 2 → 1 |
| 5.2-C09 | application | 2 → 1 |
| 5.2-C35* | understanding | 2 → 1 |
| 5.3-C05* | understanding | 2 → 1 |
| 5.3-C06 | understanding | 2 → 1 |
| 5.3-C10 | understanding | 2 → 1 |
| 5.4-C05* | understanding | 2 → 1 |
| 5.4-C06 | understanding | 2 → 1 |
| 5.5-C08* | understanding | 2 → 1 |

## Limits

- This was one AI reviewer, with no SME and no blind second review. Borderline calls are flagged in the JSON.
- The samples are small (10–25 pairs per stratum), so the bounds are wide.
- Unjudged low-score pairs were not sampled by this reviewer.
- Cross-concept search beyond the drafter's manual check was not repeated.
