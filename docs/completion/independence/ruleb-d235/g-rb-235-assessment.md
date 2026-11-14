# G-RB-235 independent final assessment: Rule-B question families, Domains 2, 3 and 5

- **Assessor:** independent AI. I did none of the screening, adjudication or residual work.
- **Date:** 2026-11-09.
- **Status:** an AI assessment, not SME verification.
- **Scope of access:** read-only. I opened no `data/user/` files, made no git writes, installed nothing and called no paid
  APIs. The only file I edited is this one.
- **Method:** I re-derived every count below with my own scripts, kept in the session scratchpad under
  `grb235assess/`. The scripts read the engine through `PYTHONPATH=src` (`correct_answer` is 1-based) and read the
  evidence JSON files. I read the full text of 63 pairs (§2, §3).
- **Standard:** `standard.md` (all sections), applied the same way as in the D1/D4 assessment (`../g-rb-assessment.md`).

## Verdict: PENDING. Specific remediation is in §8.

The process is complete and its bookkeeping is exact. However, the residual check found **material, identifiable
false-independent risk** in one part of the classification: the INDEPENDENT decisions that a single adjudicator (AD235)
made against screener flags.

- In the residual sample of those decisions, a fresh adjudicator confirmed 3 SAME and 3 AMBIGUOUS out of 30 (20%; Wilson
  95% CI 9.5–37%).
- A further 3 of the 30 were cleared only with low confidence.
- My own reading agrees: I dispute 2 of the 10 clearances I read where both screeners had linked the pair.

AD235 made 895 such decisions, and 412 of them overruled **both** screeners. The likely number of wrongly independent
pairs is therefore in the tens to low hundreds, and they sit in a known set of pairs. A targeted second adjudication of
that set is proportionate. Grouping them all without review would also be safe, but it is costly (§7).

Over-grouping is a separate risk. It is material for how attainable mastery is, but it is not a risk to the integrity of
the evidence (§7). Families are eligibility only: installing them, now or later, cannot award mastery (§9).

## 1. Completeness: verified

- **Population.** I derived it from `assessment_pool()` restricted to domains 2.0, 3.0 and 5.0: 2,421 items in 393
  concepts, giving **6,428 same-concept pairs**.
  - The union of `rb235/r1–r10-pairs.json` matches exactly: 0 missing, 0 extra, 0 concept mismatches.
  - The keys of `final-classification(.json|-v2.json)` also equal the population exactly.
- **Full text was available to the screeners.** Every chunk text file lists every item it needs (0 missing). Each file
  has one `explanation`, one `option_explanations` and one `selection_explanation` line per item, so explanations were
  supplied in full and not shortened.
- **Two screeners on every chunk.** Each chunk has an A and a B screener, all marked `full_text_read=true`.
  - Every concept in each chunk is present, and fingerprints exist for every item (0 missing).
  - No linked pair falls outside its own chunk.
  - Linked counts for set A are 52, 63, 49, 36, 96, 72, 122, 80, 167 and 126, which match the checkpoint.
- **Reconciliation.**

  | Measure | Pairs |
  |---|---|
  | Union of linked pairs | 1,307 |
  | Linked by both screeners | 730 |
  | Linked by A only | 133 |
  | Linked by B only | 444 |

  These equal `reconciliation-counts.json`.
- **Adjudication (a1–a10).** 1,307 decisions, with 0 duplicates, 0 missing, 0 extra and 0 without a reason. AD235 ruled
  895 INDEPENDENT, 244 SAME and 168 AMBIGUOUS.

  | Screener agreement | INDEPENDENT | SAME | AMBIGUOUS |
  |---|---|---|---|
  | Both screeners linked | 412 | 210 | 108 |
  | A only | 99 | 17 | 17 |
  | B only | 384 | 17 | 43 |

- **Final classification.**
  - Applying "AD decision if adjudicated, else INDEPENDENT" reproduces v1 exactly (0 mismatches): 6,016 INDEPENDENT,
    244 SAME, 168 AMBIGUOUS.
  - v1→v2 changes exactly 10 pairs, all labelled "AD235-X residual": 4 become SAME and 6 become AMBIGUOUS.
  - The result is 6,006 INDEPENDENT, 248 SAME and 174 AMBIGUOUS, with exactly one class per pair.
- **Limit.** A completed chunk does not prove its verdicts are correct. 5,121 pairs (80%) were never flagged by either
  screener and rest on two screeners' silence alone.

## 2. Adjudication quality (47 AD235 decisions read in full)

**SAME, 16 read.** All 16 are sound under clause 3: one item's stem or key states the other's key, usually as a
definition read in both directions.

- Q1983/Q1984, Q1568/Q1602, Q1975/Q3533, Q1665/Q4853, Q1480/Q1481, Q2138/Q2139, Q1656/Q3759, Q1661/Q1662,
  Q1798/Q1799, Q1669/Q1670, Q1400/Q1401, Q2061/Q2062, Q1663/Q1664, Q1735/Q1736, Q5155/Q5902, Q2067/Q3548.
- Two are arguably over-grouped, because the second item is a genuine application: Q1975/Q3533 and Q5155/Q5902.

**AMBIGUOUS, 15 read.** All 15 are consistent with the Pattern-P ruling.

- Q2148/Q3564, Q1775/Q3777, Q1462/Q4746, Q3551/Q5409, Q1769/Q3775, Q1921/Q4302, Q1117/Q1118, Q3750/Q5705,
  Q1788/Q3037, Q1219/Q3482, Q1572/Q2657, Q1713/Q1714, Q1478/Q5701, Q3777/Q4925, Q1280/Q4215.
- Three look like over-grouping, because the second item adds a materially different decision: Q3750/Q5705,
  Q1788/Q3037 and Q3551/Q5409.

**Adjudicated INDEPENDENT, 16 read.** I read 10 that both screeners had linked and 6 that only one had linked.

- I accept 14:
  - both screeners linked: Q1578/Q2552, Q1496/Q4800, Q1907/Q2733, Q2973/Q4901, Q1653/Q3758, Q1463/Q2548,
    Q2735/Q6108, Q1100/Q4125;
  - one screener linked: Q1931/Q3531, Q2830/Q6134, Q2148/Q2764, Q1771/Q3025, Q2781/Q6504, Q0015/Q1053.
- I dispute 2, both from the set that both screeners linked:
  - **Q1971/Q1972.** "Why does placement matter? → a device cannot control traffic it misses" is the "why" form of
    Q1971's own stem and explanation ("put controls where the traffic flows"). AD235 ruled the same structure SAME
    elsewhere, for Q2138/Q2139 and Q1798/Q1799.
  - **Q1823/Q5747.** Q5747's key ("let security warn others") restates Q1823's key ("lets security warn and protect
    others"), which is recall under clause 3. Q5747's extra distractors do not remove the cue.
- **Weakness.** AD235 recorded no confidence field, so low-confidence clearances cannot be identified. 274 of the 1,307
  decisions carry a quote.

**Overall.** The adjudication is reasoned and specific to each pair. Its SAME and AMBIGUOUS decisions are reliable in the
safe direction. Its INDEPENDENT decisions are less consistent: inverse "why" pairs and near-verbatim key reuse are
sometimes cleared.

## 3. Residual check

It is correctly described as a **single-reviewer full-text screen with targeted follow-up**.

- **Stratum A is reproducible.** I reproduced it exactly: `random.Random(20261121).sample` over the v1 INDEPENDENT keys
  in file order gives 80/80 matches.
- **Sample integrity.** All 160 sampled pairs were final-INDEPENDENT when sampled. There are 160 distinct sids and 160
  distinct pairs.
- **Strata B are as described:**

  | B stratum | Pairs | Source |
  |---|---|---|
  | adjudicated-independent | 30 | all AD235; 14 both-linked, 16 single-linked |
  | similar-fingerprint | 30 | all both-screener-independent |
  | family-boundary | 20 | — |

- **Results** (`scored.json` and `adjudication-x.json`, 28 flagged pairs mapped through `map.coordinator.json`):

  | Stratum | RC screen | AD-X outcome (of RC-flagged) | AD-X INDEPENDENT with low confidence |
  |---|---|---|---|
  | A-random (80) | 71 IND, 6 AMB, 3 SAME | **1 SAME, 1 AMB**, 7 IND | 2 (X12, X21; RC had said SAME for X21) |
  | B adjudicated-independent (30) | 18 IND, 12 AMB | **3 SAME, 3 AMB**, 6 IND | 3 (X10, X18, X28) |
  | B similar-fingerprint (30) | 24 IND, 6 AMB | 1 AMB, 5 IND | 1 (X05) |
  | B family-boundary (20) | 19 IND, 1 AMB | 1 AMB | 0 |

  This matches the brief: random 1 SAME + 1 AMB; high-risk 3 SAME + 5 AMB.
- **Only 28 of the 160 pairs had a second residual reviewer.** The other 132 rest on one RC reviewer.
- **My own reading of the follow-up.** I read in full the 8 AD-X cases X05, X10, X12, X13, X18, X21, X26 and X28.
  - X13 (Q2162/Q2163, SAME) and X26 (Q1989/Q1990, AMB) are correct. Both are consecutive "term, then why" pairs that
    neither screener flagged.
  - X21 (Q2435/Q5208) reuses the concrete set-up: an industry-association site serving a browser exploit only to the
    victims' address ranges. AD-X cleared it with low confidence against an RC SAME verdict.
  - Under "ambiguous after review stays grouped", and under the D1/D4 precedent (condition C-1 there), all six
    low-confidence AD-X clearances should be grouped.

## 4. False-independent risk: material, and concentrated

- **Random stratum (all 6,006 INDEPENDENT pairs).**
  - Confirmed dependent: 2/80 (2.5%; CI 0.7–8.7%).
  - Adding the two low-confidence clearances gives 4/80 (5%; CI 2–12%).
  - Clear SAME alone: 1/80 (upper bound 6.7%).
  - This is somewhat worse than D1/D4, which found 0 SAME in its random stratum.
  - The two confirmed findings both came from the 5,121 pairs that no screener had linked. Both are consecutive-ID
    definition pairs: 2 of the 7 consecutive pairs in the random draw, against 0 of the 73 others.
  - My own reading of 8 random consecutive pairs that no screener linked found none clearly dependent (Q1452/Q1453 is
    borderline). This is a lead worth a cheap check, not a demonstrated rate.
- **AD235 clearances (895 pairs).**
  - Confirmed dependent: 6/30 (20%; CI 9.5–37%). With the low-confidence cases: 9/30 (30%; CI 17–48%).
  - My own reading: 2 of 10 both-linked clearances disputed.
  - Projected over 895 pairs, this is roughly 85–330 pairs that are SAME or should stay grouped.
  - In D1/D4, the 229 comparable clearances had two reviewers against one screener. Here, 412 clearances are one
    adjudicator against two screeners.

  **This is the material finding.** It is not a matter of reviewer-dependent Pattern-P noise alone: 3 clear SAME pairs
  came from 30 sampled clearances.
- **Effect on mastery.** Credit still needs ≥ 2 distinct reviewed units at the same level, ≥ 12 h spacing, fresh
  evidence and verified keys, and 138 of the 422 binding edges are same-level pairs. The effect of a false-independent
  pair is therefore bounded, but it is not negligible: a learner could be credited twice for remembering one item.

## 5. Over-grouping risk: material for attainability, not for integrity

I recomputed the families from v2 as connected components over the SAME and AMBIGUOUS edges.

- **Families.** 272 families covering 667 items.
  - Sizes: 176 of 2, 77 of 3, 14 of 4, 3 of 5, 1 of 6 and 1 of 7.
  - No family spans more than one concept.
  - Rebuilding from v1 reproduces `families-proposed.json` exactly: 269 families, 654 items, the 18 `review_flagged`
    families and all 125 `levels_below_2`.
- **Large or chained families** (size ≥ 4 or diameter ≥ 3): **19 in v2**. These are the 18 from v1 plus 3.1-C18
  {Q1909, Q1910, Q2735, Q3526}, which a new residual AMBIGUOUS edge (X19) joined.
  - The longest chain is in 3.4-C08 {Q2152, Q2153, Q2474, Q2767, Q3566, Q5423, Q6502}: diameter 5, 7 edges, joined
    through SAME bridges and one AMBIGUOUS bridge (Q5423–Q6502).
  - Some families are joined only by AMBIGUOUS bridges, for example 5.3-C02 (3 AMBIGUOUS bridges), 5.1-C19 and 5.3-C10.
    In these, members that test different reasoning (for example Q3150 and Q5936) are connected only indirectly.
- **Concept levels with fewer than 2 distinct units** (using `src/security_plus_engine/data/evidence_levels.json`):

  | Classification | Levels below 2 | Opportunities removed |
  |---|---|---|
  | v1 | 125 | 159 |
  | v2 | **130** | **164** |
  | SAME edges only | 71 | 101 |

  - With no families at all, no level falls below 2. The 130 are therefore all caused by grouping.
  - 59 of the 130 depend only on AMBIGUOUS edges.
  - 29 of the 130 involve one of the 19 large or chained families.
  - The 5 levels new in v2 are 2.3-C14, 3.2-C05, 3.4-C13, 3.4-C25 and 5.1-C21, all at the understanding level.
- **No over-grouping tie-break was run.** Option B was approved for the 67 D1/D4 links only, so no ambiguous D2/3/5 link
  has been reviewed for removal. My reading suggests some AMBIGUOUS links are probably independent: Q3750/Q5705,
  Q1788/Q3037 and Q3551/Q5409.
- **Judgement.** Over-grouping is material. It removes eligible opportunities at 59 levels that hang only on unresolved
  links. However, it errs toward giving no credit, so it does not threaten integrity.
- **Remedy.** Any removal of these links needs owner approval to extend Option B to D2/3/5, together with gap items for
  the affected levels. It must never be done by cutting links for size.

## 6. Family construction: correct, but the proposed file is stale

- Every SAME or AMBIGUOUS pair is an edge, and no unresolved pair yields independent credit.
- Families are not split by size.
- **The proposed file is stale.** `families-proposed.json` was built from v1. Ten families differ in v2:
  {Q1109, Q4132}, {Q1211, Q1212, Q4202}, {Q1468, Q1488, Q4751}, {Q1709, Q2976, Q3767}, {Q1909, Q1910, Q2735, Q3526},
  {Q1979, Q1980, Q3534}, {Q1989, Q1990}, {Q2146, Q2147, Q4413}, {Q2162, Q2163, Q3569} and {Q2242, Q5933}.
  The file's status line still says the assessment is pending. It must be regenerated from the final classification,
  with diameters and bridging links per family (§8 R-4).

## 7. What the conservative fallback would cost

As an alternative to R-2, every one of the 412 clearances that both screeners linked could be grouped without review.
That is integrity-safe, but it raises the number of levels below 2 from 130 to 228 and the opportunities removed from 164
to 267. I computed both figures. This would be severe over-grouping, so a second adjudication is the proportionate route.

## 8. Remediation required for PASS (proportionate; no new thresholds)

- **R-1 (mechanical).** Reclassify the six low-confidence AD-X INDEPENDENT pairs as GROUPED_AMBIGUOUS, as in D1/D4
  condition C-1:
  - X05 Q2474/Q5423
  - X10 Q3491/Q5246
  - X12 Q1315/Q2252
  - X18 Q1299/Q2423
  - X21 Q2435/Q5208
  - X28 Q3565/Q6501
- **R-2 (main).** A second independent full-text adjudicator reviews the 895 AD235 INDEPENDENT clearances, or at minimum
  the 412 that both screeners linked, and covering my two disputed pairs (Q1971/Q1972, Q1823/Q5747).
  - The adjudicator does not see AD235's verdict.
  - Each decision records confidence.
  - A link is removed only when both adjudicators concur INDEPENDENT and neither has low confidence. Every other outcome
    is GROUPED_AMBIGUOUS.
  - Outcomes are reported as SAME, AMBIGUOUS, concurrence rate and overturn rate.
- **R-3 (targeted, small).** Run a full-text check of the 451 consecutive-ID pairs that are still INDEPENDENT and that no
  screener linked. Route flags to adjudication. This can stop early if a sample of 60 shows no SAME.
- **R-4.** Produce final v3. Rebuild the families from it, with sizes, diameters, bridging links (marked confirmed or
  ambiguous) and levels below 2. Regenerate the proposed family file.
- **Re-assessment.** A brief independent desk check of R-1 to R-4: verify the counts, read at least 15 R-2 decisions,
  and confirm how the families changed. **A new random residual sample is not required unless R-2 overturns more than
  25% of the both-linked set.**
- **Owner-decision batch (not a PASS condition).** Decide whether to extend Option B to the ambiguous D2/3/5 links,
  especially those bridging the 19 large or chained families and the 59 levels that hang on ambiguous edges only. Draft
  gap items for the remaining levels below 2.

## 9. Eligibility-only safety

- `tests/test_independence_gate.py` holds the 5 family-construction tests and the 5 independence≠mastery tests. I ran
  them from a temporary working directory: 15 tests, all OK.
- No `scenario_families.json` is installed.
- The engine's `evidence.load_families` / `unit_map` fails closed on malformed or overlapping families, so a merge with
  the D1/D4 families must keep membership disjoint. Every family here stays within one concept.
- A classification change creates no attempts, review events or retention history. These guarantees hold whatever the
  verdict.

## 10. Limitations

- **Who reviewed.** Every reviewer was an AI.
- **Blinding.** Blinding was by instruction only, in a shared workspace. Coordinator maps are world-readable in the
  scratchpad.
- **Pattern P.** Pattern-P outcomes depend on the reviewer.
- **Sample sizes.** Sample sizes are small, so the rates above are uncertainty ranges, not error rates.
- **Out of scope:** knowledge checks, cross-concept leakage and PBQ subitems.
- **What independence means.** Independence means eligibility only. G-RB-235 is separate from G-QB, G-COV, G-ME, G-SC,
  G-SRT and G-REG.
