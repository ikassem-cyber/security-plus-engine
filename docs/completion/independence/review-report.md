# Scenario-family independent review (CYC7-06)

Reviewer: W-Q, an independent AI agent. This is **AI review, not SME review**. Nothing here is human-verified. W-P drafted the families; W-Q did not take part in the draft.

Output: `docs/completion/independence/families-reviewed.json`. Its `families` key uses the install format `{"FAM-id": [question ids]}` and passes `evidence.validate_families` with no problems. Nothing has been installed under `src/`.

## Method

- **Standard.** A pair is SAME_FAMILY when answering one item materially gives away the other. That means one of three things: the items share the same concrete scenario, they share the same discriminating cue in different words, or one item's stem states the other's answer. Otherwise a pair is INDEPENDENT. A definition item and an applied item count as independent unless they share the specific cue.
- **Inputs.** I read the bank only, through `engine.QUESTIONS`. For each item I read the stem, options, answer key and explanation.
- **Pairs read in full:**
  - all 34 SAME_FAMILY pairs from the drafter;
  - all 31 pairs the drafter marked borderline (14 SAME_FAMILY and 17 INDEPENDENT);
  - the 2 pairs the drafter flagged as possibly missed.
- **Random sample of INDEPENDENT verdicts.** 60 pairs drawn from the 318 non-borderline INDEPENDENT verdicts, using seed `20261109` with `random.Random`.
- **Pairs below the candidate threshold.** I rescored all 10,454 same-concept pairs that the drafter did not judge, using `tools/scenario_families.py` `score_pair`. I then reviewed:
  - the 40 highest-scoring pairs (scores 0.213 to 0.219; the threshold is 0.22);
  - a further 20 pairs drawn at random from ranks 40 to 499 (scores 0.165 to 0.213), with the same seed.
- **Rebuilding families.** I built the families as connected components (union-find) over every pair I judged SAME_FAMILY.
- **Reachability.** I recomputed it with the engine's own `mastery.reachability(QUESTIONS, families=...)`. This uses the reviewed levels in `data/evidence_levels.json`, treats each PBQ as its own unit, and lets higher dimensions imply foundational. I ran it three times: with no families, with the drafter's 29 families, and with the reviewed families.

## Counts

| Set | Pairs | Approved | Reversed / new SAME |
|---|---|---|---|
| Drafter SAME_FAMILY (14 of them borderline) | 34 | 34 | 0 |
| Drafter borderline INDEPENDENT | 17 | 12 | 5 reversed to SAME |
| Random sample of drafter INDEPENDENT | 60 | 59 | 1 reversed to SAME |
| Pairs flagged by the drafter as possibly missed | 2 | – | 2 SAME (Q1185/Q5210, Q0982/Q3695) |
| Top 40 pairs below the threshold | 40 | 28 INDEPENDENT | 12 SAME (5 borderline; includes Q1185/Q5210) |
| Random 20 from ranks 40–499 | 20 | 18 INDEPENDENT | 2 SAME (1 borderline) |

There are 172 pair reviews in total.

**Reversals: 6.** Each one changes a drafter INDEPENDENT verdict to SAME:

- Q1556/Q1557 (exposure factor);
- Q1551/Q1552 (annualized rate of occurrence);
- Q1664/Q3761 (memorandum of agreement);
- Q1702/Q3764 (internal reporting);
- Q1772/Q5940 (regulatory assessment);
- Q1779/Q4926 (independent third-party audit).

**New SAME_FAMILY pairs outside the judged set: 15.**

**Families.** The reviewed set has 50 families covering 103 items. The drafter's set had 29 families covering 61 items. All 29 drafter families are kept unchanged. The new families are mostly two definition-style items that restate the same fact (Domain 5 governance and risk vocabulary), plus a few "stem names the answer" cases (Q0878/Q4438 SAE; Q0354/Q5114 wildcard).

Seven of the new pairs are marked `reviewer_borderline: true`. I merged them anyway. Merging can only reduce the evidence that mastery counts, so this is the conservative direction.

## Miss-rate estimate

- **Drafter INDEPENDENT verdicts (precision).** 1 of 60 reversed: 1.7%, with a Wilson 95% interval of 0.3% to 8.9%. That projects about 4 more misses among the 258 INDEPENDENT verdicts that were not reviewed. The borderline INDEPENDENT verdicts did worse: 5 of 17 were reversed.
- **Pairs the detector never surfaced (recall).** This is the weak point.
  - Top 40 just below 0.22: 12 of 40 are SAME, a 30% rate (Wilson interval 18% to 45%). Without the borderline ones it is 7 of 40.
  - Ranks 40–499: 2 of 20, about 10% (interval 3% to 30%). That projects about 46 misses in this band.
  - Ranks 500 and below (9,954 pairs) were not sampled. Q0982/Q3695 sits at rank 165, which shows that misses do occur well below the threshold.
- **Overall.** The detector at threshold 0.22 probably misses on the order of 50–60 same-family pairs among pairs scoring above 0.165, plus an unknown tail. The reviewed families therefore still **under-merge**. This estimate comes from small samples and is uncertain.

## Concept dimensions that drop below 2 distinct items

These are dimensions that are reachable with no families and become unreachable with the reviewed families. All of them are intended dimensions, and none has PBQ support.

| Concept | Dimension | Units before → after | Cause | Also drops with the drafter's families |
|---|---|---|---|---|
| 2.4-C17 | understanding | 2 → 1 | Q1286/Q2617 | yes |
| 2.4-C27 | understanding | 2 → 1 | Q1306/Q4223 (new) | no |
| 3.3-C16 | understanding | 2 → 1 | Q2092/Q3555 | yes |
| 4.3-C23 | understanding | 2 → 1 | Q0682/Q4509 | yes |
| 4.6-C26 | application | 2 → 1 | Q0981/Q3013/Q5607 | yes |
| 5.2-C35 | understanding | 2 → 1 | Q1585/Q4842 (new) | no |
| 5.3-C05 | understanding | 2 → 1 | Q1655/Q1656 | yes |
| 5.4-C05 | understanding | 2 → 1 | Q1710/Q3767 (new, borderline) | no |
| 5.5-C08 | understanding | 2 → 1 | Q1779/Q4926 (reversal) | no |

- **Foundational.** For eight of the nine concepts, foundational stays reachable only by implication (`basis: implied`) from a higher dimension. For 5.5-C08 it stays reachable on its own items. No foundational or advanced dimension is lost.
- **Other effects.** A further 10 concept dimensions lose units but stay at 2 or more (19 reduced dimensions in all, including the 9 above).
- **Before installing.** Each of the 9 dimensions needs at least one new, independently reviewed item that does not share the cue. Otherwise the concept cannot reach `complete`.

## Limits

- This is AI judgement only, made by one reviewer, with no SME and no second blind reviewer. The borderline calls are marked as such in the JSON.
- The miss-rate figures come from samples of 60, 40 and 20 pairs. The low-score tail was not sampled.
- Cross-concept duplicates were limited to the drafter's 4 cross-concept candidates (two were families). No wider cross-concept search was done.
