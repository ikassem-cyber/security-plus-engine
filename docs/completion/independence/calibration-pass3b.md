# Calibration of pass 3b (D1/D4) against the operational test

**Reviewer:** W-Q, an independent AI agent. This is **AI calibration, not SME review**. Nothing here is human-verified, and no families file was written or installed.

**Data:** `docs/completion/independence/calibration-pass3b.json`.

## Test applied

A pair is SAME_FAMILY only if either of these holds:

- a learner who has seen **only item A** (its stem, options, key and explanation) could answer item B correctly without otherwise knowing the concept, or the same is true from B to A;
- the two items describe the same concrete scenario.

A shared term or topic alone is not a give-away. However, when one item's stem or explanation *names and describes* the concept that the other item asks for, the test is passed.

## Sample

- **Size:** 350 pairs: 40 SAME_FAMILY and 30 INDEPENDENT verdicts from each chunk.
- **Selection:** seed `20261112`, using `random.Random`. Within each class, pairs were stratified proportionally by the judge's borderline flag.
- **Reading:** every pair was read in full from `engine.QUESTIONS`, including explanations.
- **Carried-over verdicts:** 32 sampled pairs had W-Q pass-3 INDEPENDENT verdicts. All of them were re-read with explanations, because the pass-3 reads did not show explanations. 20 of the 32 changed to SAME_FAMILY.

## Per-chunk agreement (judge verdict versus W-Q verdict)

| Chunk | SAME agreement | Exact 95% | INDEPENDENT agreement | Exact 95% | Recommendation |
|---|---|---|---|---|---|
| 1 | 38/40 = 0.95 | 0.83–0.99 | 24/30 = 0.80 | 0.61–0.92 | **ADJUST** |
| 2 | 34/40 = 0.85 | 0.70–0.94 | 30/30 = 1.00 | 0.88–1.00 | **ADJUST** |
| 3 | 39/40 = 0.975 | 0.87–1.00 | 25/30 = 0.83 | 0.65–0.94 | **ADJUST** |
| 4 | 40/40 = 1.00 | 0.91–1.00 | 30/30 = 1.00 | 0.88–1.00 | **ACCEPT** |
| 5 | 40/40 = 1.00 | 0.91–1.00 | 29/30 = 0.967 | 0.83–1.00 | **ACCEPT** |
| All | 191/200 = 0.955 | 0.92–0.98 | 138/150 = 0.92 | 0.86–0.96 | – |

The recommendation rule is: ACCEPT when both classes are at 0.90 or higher; otherwise ADJUST, because no chunk fell below 0.80 in either class. **No chunk needs REJUDGE.**

## Disagreements

- **Chunk 1, judged SAME but independent under the test (2 pairs):**
  - Q3069/Q5806: neither item gives the other's sensor choice.
  - Q3404/Q4023: the "mantrap" name is not given by Q4023.
- **Chunk 1, judged INDEPENDENT but the same family under the test (6 pairs).** In each case one item's explanation or key names the other item's answer: Q3070/Q3407, Q0082/Q5021, Q0092/Q4020, Q0102/Q3061, Q0066/Q0067, Q0111/Q4030.
- **Chunk 2, over-merged (6 pairs, all marked borderline by the judge):**
  - Q0864/Q2270
  - Q0294/Q4101 and Q0293/Q4101: FIPS validation does not establish that keys stay inside the HSM.
  - Q0879/Q2217
  - Q0253/Q2228
  - Q0858/Q6507
- **Chunk 3, judged SAME but independent (1 pair):** Q0640/Q0641. Naming dynamic analysis does not say what it does.
- **Chunk 3, missed SAME (5 pairs).** Each is an explanation that names the other item's answer: Q0896/Q3199, Q0688/Q3135, Q0680/Q5503, Q0678/Q3233, Q0669/Q3627.
- **Chunk 5, missed SAME (1 pair):** Q3016/Q4632.

## What ADJUST means per chunk

- **Chunk 2:** re-judge only the judge's borderline SAME pairs (80 in total). All 6 over-merges were in this group.
- **Chunks 1 and 3:** apply the W-Q reversals, then re-judge the INDEPENDENT verdicts against the explanation text. About half of the missed SAME pairs were not flagged borderline: 4 of 6 in chunk 1 and 2 of 5 in chunk 3. Re-judging borderline pairs alone would therefore leave some misses.

## Re-check of W-Q's own pass-3 reversals (78)

- **All 78 pass the operational test.** None fails.
- **Two pass only in the B→A direction.** Q6201's explanation ("baselines must be reviewed when guidance changes") answers both Q0838 and Q3592.
- **Pass 3b already marks 74 of the 78 as SAME_FAMILY.** The four it does not are Q0218/Q0219, Q0218/Q5044, Q3592/Q6201 and Q0956/Q3005.

## Key finding

W-Q's pass-3 judgements and its 6% generic-bulk estimate were made from the stem, options and key, **without the explanations**.

Under the operational test the explanations count, and they frequently name and define the concept. As a result, the pass-3b SAME rates (15–39%) are largely justified: 95.5% of the SAME verdicts sampled were confirmed.

The pass-3 residual estimate of about 125 missed pairs is superseded by this calibration.

## Limits

- This was one AI reviewer.
- The samples are 40 and 30 per class per chunk, so the intervals are wide.
- Calls where elimination of options decided the verdict are noted in the JSON reasons.
