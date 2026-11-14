# G-RB-235 re-assessment: remediation R-1 to R-4 (Rule-B families, Domains 2, 3 and 5)

- **Assessor:** independent AI. I did none of the screening, adjudication, second adjudication or family building.
- **Date:** 2026-11-09.
- **Status:** an AI assessment, not SME verification.
- **Scope of access:** read-only. I opened no `data/user/` files, made no git writes, installed nothing and called no paid
  APIs. This is the only file I wrote in the repository. My scripts are in the session scratchpad under `reassess235/`
  (`check.py`, `b.py`, `br.py`, `show.py`).
- **Instructions followed:** the "Re-assessment" paragraph of `g-rb-235-assessment.md` §8, and `standard.md` (all
  sections).

## Verdict: PENDING. One bounded remediation step remains (R-5, §7), plus one documentation fix (R-6).

R-1 to R-4 were carried out exactly as specified. Every count reproduces. The rule was applied with 0 mismatches, and the
families are rebuilt correctly.

PENDING is triggered by the threshold that was fixed in advance:

- The original assessment said: "A new random residual sample is not required unless R-2 overturns more than 25% of the
  both-linked set."
- R-2 moved **110 of the 404** both-linked clearances out of INDEPENDENT (**27.2%**).
  - 62 (15.3%) were actual disagreements with AD235: 3 SAME and 59 AMBIGUOUS.
  - 48 were the second adjudicator agreeing INDEPENDENT, but with low confidence. The pre-stated rule grouped them.
- I count those 48 as overturns, because they changed the final class. On that conservative reading the threshold is
  exceeded, so a new random residual sample is required.
- If only actual disagreements are counted, the rate is 15.3% and no sample would be needed. I record that reading but
  do not rely on it.

Apart from that sample, I found no reason to withhold PASS. PASS would be an eligibility constraint only, subject to the
integration tests and gap items.

## 1. Counts verified by script

| Item | Expected | Verified |
|---|---|---|
| Final classification v2 | 6,006 IND / 248 SAME / 174 AMB | same; 6,428 pairs, same keys in v2, v3-r1 and v3 |
| R-1 (v2 → v3-r1) | 6 pairs | exactly the 6 listed (X05, X10, X12, X18, X21, X28), each INDEPENDENT → GROUPED_AMBIGUOUS; no other change |
| R-2 population | 883 | derived independently as all AD235 INDEPENDENT pairs in v3-r1. Equals the map's R2 set (895 − 6 changed by AD-X − 6 by R-1). Both-linked share: 404 (412 − 8 already grouped) |
| R-3 population | 451 | derived independently as pairs that are INDEPENDENT, have consecutive IDs and that no screener linked (screener union 1,307 and both-linked 730 re-derived from `a/`, `b/`). Equals the map's R3 set |
| Second adjudication | 1,334 decisions | 11 files; each matches its `aN-pairs.json`. 0 duplicates, 0 in the wrong part, 0 concept mismatches. All have a decision, confidence and reason |
| R-2 outcome | 704 kept / 170 AMB / 9 SAME | same. IND-high 704; AMB-low 84; IND-low 77; AMB-high 9; SAME 5 high + 4 low |
| R-3 outcome | 414 kept / 35 AMB / 2 SAME | same. IND-high 414; IND-low 20; AMB-low 13; AMB-high 2; SAME 2 low |
| Final classification v3 | 5,784 IND / 259 SAME / 385 AMB | same |
| Families v3 | 349 / 923 items | same. Sizes: 2×193, 3×100, 4×47, 5×6, 6×2, 7×1; 0 span two concepts |
| Large or chained families | 56 | same (size ≥ 4 or diameter ≥ 3; maximum diameter 4) |
| Concept levels < 2 | 206 | same; equals the file's list |
| Opportunities removed | 244 | same |

- The two pairs I disputed earlier are now grouped:
  - Q1971/Q1972 was ruled AMB, low confidence.
  - Q1823/Q5747 was ruled IND, low confidence, so it is grouped.
- `tests/test_independence_gate.py` was run from a temporary working directory with `-t <repo>`: 15 tests, all OK.

## 2. Rule application: exact

- **The rule.** A pair stays INDEPENDENT only when the second adjudicator says INDEPENDENT with high confidence. SAME
  decisions become SAME. Everything else becomes GROUPED_AMBIGUOUS. Pairs not in R2 or R3 are unchanged from v3-r1.
- **Checked over all 6,428 pairs:** 0 mismatches.
- **Sources.** No source label changed outside the 1,334 re-adjudicated pairs. The new source labels name the second
  adjudicator's decision and confidence.

## 3. Decisions read in full (stems, options, keys, all explanations)

Samples were drawn with seed 20261109, with extra pairs drawn from part 3.

**R-2: 17 decisions, 9 of them from part 3.**

- **Part 3, INDEPENDENT with high confidence (8):** Q1295/Q2419, Q2404/Q5218, Q3282/Q3571, Q1463/Q2548, Q2163/Q2777,
  Q1796/Q3782, Q2003/Q5912 and Q1496/Q4800.
- **Part 3, INDEPENDENT with low confidence, so grouped (1):** Q1914/Q3527. I agree, because each item's explanation
  states the other's key.
- **Other parts, INDEPENDENT with high confidence (8):** Q1928/Q4305, Q1473/Q2705, Q0013/Q5143, Q1583/Q2663,
  Q2163/Q2776, Q1601/Q4837, Q1929/Q2750 and Q1450/Q2681.

My reading of the 16 high-confidence clearances:

- I accept 14 outright. In each, the second item is a distinct scenario that needs its own elimination or diagnosis. Any
  overlap is the kind of "explanation teaches, later item applies" link that Rule B allows.
- 2 are borderline but acceptable:
  - **Q1473/Q2705.** Knowing "decentralised → inconsistent controls" points toward "centralise". Q2705 is still an
    applied recommendation in a new scenario.
  - **Q1796/Q3782.** A definition is followed by "which example is passive". The example (job postings) is new.
- I found no clear SAME. With 0 of 16, the Wilson 95% upper bound is about 19%.

**R-3: 5 decisions.**

- Q3089/Q3090, Q5404/Q5405, Q1832/Q1833 and Q5142/Q5143 were all cleared with high confidence, and I accept all four.
- Q1883/Q1884 was IND with low confidence, so it is grouped. I agree: Q1884's key restates Q1883's explanation.

**SAME decisions (2).** I agree with both:

- Q1487/Q3744 (R-2): same options and same key.
- Q1316/Q1317 (R-3): a superficial variation.

**Cross-checks.**

- Of the 14 AD235 clearances I accepted in the first assessment, the second adjudicator grouped 3 (Q1653/Q3758,
  Q1100/Q4125, Q0015/Q1053, all with low confidence). It cleared the other 11 with high confidence.
- Five residual pairs that the RC reviewer had flagged and AD-X had cleared were also in R-2. The second adjudicator
  cleared 3 of them with high confidence (R009, R029, R115) and grouped 2 (R073, R083).

**Overall.** The second adjudication is reasoned and specific to each pair. It is conservative where it is unsure: 181 of
its 1,334 decisions were low-confidence and grouped.

## 4. Part 3 isolation lapse

- **The script.** It is `chk.rJ6e/build.py`, a superseded D1/D4 script. It reads D1/D4 P3 chunk-1 pairs and verdicts.
  None of those pairs is a D2/3/5 pair, so it could not reveal any verdict on part 3's pairs.
- **Prior verdicts would add little anyway.** Every R-2 pair is an AD235 INDEPENDENT pair by construction, so knowing
  earlier verdicts gives little extra information.
- **Part 3 is not more permissive.** Its high-confidence INDEPENDENT rate was 95 of 122 (77.9%), against 1,118 of 1,334
  (83.8%) overall. That is more conservative, not anchored toward INDEPENDENT. Within part 3, the R-2 split was 61 kept,
  22 AMB and 1 SAME. I read 9 part-3 R-2 decisions and dispute none.
- **The "nothing written" claim cannot be confirmed.**
  - `build.py` has a modification time of 19:23, the same minute as `a3.json`.
  - Its directory and its data file are dated 12:36.
  - The file is a scratchpad work script, not evidence.
- **Effect.** Treat this as a documented limitation. R-5 over-samples part 3.

## 5. Family rebuild: correct

- **Edges.** Families are the connected components over every SAME and GROUPED_AMBIGUOUS pair in v3. Rebuilding them
  myself gives exactly the file's 349 families.
- **Links.**
  - The file has 644 links, and they equal the set of v3 binding edges, with each class kept (SAME or AMB, plus
    `decided_by`).
  - No link is a v3 INDEPENDENT pair.
  - No family was split for size.
- **Other lists.** The file's `review_flagged` (56 families) and `levels_below_2` (206) equal my recomputation.
- **Gap against R-4.** `review_flagged` gives size and diameter only. It does not list bridging links marked as confirmed
  or ambiguous. These can be derived from `links`, so I derived them for the 56 flagged families:
  - 21 are joined only by AMBIGUOUS bridges.
  - 22 have at least one bridge that came from a low-confidence INDEPENDENT call.
  - 5 have no bridge, because they are cycles.
- The status line still reads "desk re-check pending". This becomes R-6.

## 6. Remaining risks

### False-independent risk (evidence integrity)

**The 704 R-2 pairs still INDEPENDENT.**

- Two blind full-text adjudicators concur INDEPENDENT on each pair (AD235, and the second adjudicator with high
  confidence).
- In the first assessment, about 20% of AD235's clearances were dependent (6/30, plus 3 low-confidence, giving 9/30).
  R-2 then grouped 179 of 883 pairs (20.3%), which matches that estimate.
- My reading of 16 kept clearances found 0 SAME and 2 borderline.
- The residual dependency rate in this set is probably low, a few percent. It is not established, and part 3 carries a
  caveat.

**The roughly 5,080 never-flagged pairs.**

- Two screeners stayed silent on these pairs. The prior random stratum found 2/80 confirmed dependent, and both were
  consecutive-ID pairs.
- R-3 covered that pattern and grouped 37 of 451 (8.2%).
- Non-consecutive never-flagged pairs showed 0 of 73.

**Judgement.**

- The risk has been reduced substantially and is now probably not material.
- That cannot be confirmed without a fresh measurement, and the fixed threshold requires one (R-5).
- Its effect on mastery stays bounded by policy v7: at least 2 units at the same level, at least 12 h spacing, fresh
  evidence and verified keys.

### Over-grouping (attainability; separate from integrity)

**Overall effect.** Over-grouping has grown materially. Comparing v2 with v3:

| Measure | v2 | v3 |
|---|---|---|
| Concept levels below 2 | 130 | 206 (+76; none dropped) |
| Opportunities removed | 164 | 244 |

**Which links cause it.** Of the 206 levels below 2:

| Cause | Levels | Opportunities removed |
|---|---|---|
| SAME edges alone | 75 | 106 |
| AMBIGUOUS links only | 131 | — |
| Only links derived from low-confidence INDEPENDENT calls (103 such links: R-1 6, R-2 77, R-3 20) | 42 | — |
| All levels, if those 103 links were excluded | 164 | 201 |

- The 42 levels in the third row would rise back to at least 2 if those 103 links were resolved as independent. This is
  why 164 levels remain below 2 when they are excluded.
- 74 of the 206 levels involve one of the 56 large or chained families.

**Judgement.** This errs toward no credit. It is safe for integrity but reduces attainability. Two remedies are open:

- The owner-decision batch: extending Option B as a bounded tie-break of the AMB and low-confidence links, starting with
  the bridges of the 56 flagged families and the 42 levels above.
- Gap items: 81 additional target levels, as recorded in the checkpoint.

Splitting a family for size is never allowed.

## 7. Remediation required for PASS (bounded; no new thresholds)

**R-5. A new random residual sample.** This is required because the threshold was exceeded (see Verdict).

- **Reviewer.** A fresh full-text reviewer with no prior verdicts.
- **Seeds.** The seed is stated in advance, and the selection is recorded.
- **Strata.**

  | Stratum | Pairs | Drawn from |
  |---|---|---|
  | (a) | 80 | uniform random from the 5,784 v3 INDEPENDENT pairs |
  | (b) | 40 | the 704 R-2 pairs both adjudicators kept, including at least 10 from part 3 |

- **Handling.** Flags go to a separate adjudicator. A low-confidence INDEPENDENT call means the pair is grouped. Non-
  independent outcomes become binding edges, giving v4, and the families are rebuilt.
- **Acceptance, stated in advance:**
  - (a) has at most 2 of 80 confirmed dependent (SAME, or AMB after adjudication), with at most 1 SAME. This is the v2
    random rate.
  - (b) has at most 3 of 40 confirmed dependent.
  - If either stratum fails, only that stratum's population is re-adjudicated, once, under the same rule.

**R-6 (mechanical).** Regenerate `families-proposed-v3.json` (or a v4) with:

- the per-family bridging links, each marked SAME or AMB and showing whether it comes from a low-confidence call;
- an updated status line.

## 8. Limitations

- **Who reviewed.** Every reviewer was an AI.
- **Blinding.** Blinding was by instruction only, in a shared workspace. The part-3 lapse is documented in §4.
- **Sample sizes.** My reading sample is small, so its rates are uncertainty ranges.
- **Pattern P.** Pattern-P outcomes depend on the reviewer.
- **Out of scope:** knowledge checks, cross-concept leakage and PBQ subitems.
- **What independence means.** INDEPENDENT means evidence eligibility only. No classification creates attempts, mastery,
  retention or readiness.
