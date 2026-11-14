# Scenario-family independent review, pass 3: Domains 1 and 4 (CYC7-06)

**Reviewer:** W-Q, an independent AI agent. W-Q did not draft pass 3. This is **AI review, not SME review**, and nothing here is human-verified.

**Output:** `docs/completion/independence/families-reviewed-pass3-d1d4.json`.
- Its `families` key uses the install format `{"FAM-id": [ids]}`.
- It covers **all domains**: every family in `families-reviewed-pass2.json` is contained in one pass-3 family (this was checked).
- It passes `evidence.validate_families`.
- Nothing has been installed under `src/`.

## Method

- **Standard.** The same one as in pass 2: SAME_FAMILY means answering one item materially gives away the other (the same concrete scenario, the same discriminating cue reworded, or one stem or answer stating the other's answer).
- **Source of item text.** I read every item from `engine.QUESTIONS` (stem, all options, key), not from the drafters' text files.
- **Pairs read in full:**
  - all 103 SAME_FAMILY pairs;
  - all 137 borderline INDEPENDENT pairs, which includes the cross-concept pair Q0953/Q4622;
  - the one INDEPENDENT pair whose reason was not generic.
- **Generic bulk.** "Generic" means an INDEPENDENT pair, not marked borderline, whose reason is the chunk's single most common reason string. There are 2,282 such pairs.
  - I drew a stratified random sample of 40 per chunk, 200 in total. The seed was `20261111`, using `random.Random`, drawn in chunk order from pairs sorted by pair.
  - Every sampled pair was read in full, including distractors.
- **Rebuilding families.** I used union-find over the pass-2 families plus every pass-3 pair judged SAME_FAMILY.
- **Reachability.** I recomputed it with `mastery.reachability(QUESTIONS, families=...)`. This uses the levels in `data/evidence_levels.json`, counts each PBQ as its own unit, and lets higher dimensions imply foundational.

## Reversals: 78 in total

- **SAME_FAMILY pairs:** all 103 approved, none reversed. Borderline merges were kept, because merging only reduces counted evidence.
- **Borderline INDEPENDENT pairs: 65 of 137 reversed to SAME_FAMILY.** Most are a definition or "why" item paired with an applied item where the applied item's stem names the term, or one answer states the other's discriminating cue. Examples:
  - Q3427/Q0339: the stem describes key escrow.
  - Q3649/Q0517: the stem names the SNMP trap.
  - Q0991/Q0990: the stem names passkeys.
  - Q4439/Q0883 and Q4439/Q2218: EAP-TLS with certificates.
  - The change-owner cluster: Q0187, Q0188, Q3412, Q4043, Q5035.
- **Generic sample: 12 of 200 reversed** (6 of them borderline). The clear misses:
  - Q0066/Q4009: accounting records what was done.
  - Q0092/Q0093: the PEP opens and closes connections.
  - Q0116/Q4033: the stem names a pressure mat.
  - Q0077/Q2357: risk-based step-up.
  - Q0293/Q4102: the HSM never exports the key.
  - Q0510/Q0511: the stem states SIEM correlation.

  The borderline misses: Q0072/Q3051, Q0869/Q0870, Q0253/Q0254, Q0519/Q0520, Q0783/Q4600 and Q0595/Q0596.
- **Non-generic INDEPENDENT pair: 1 of 1 reversed.** Q0400/Q5925: Q5925's stem names the lessons-learned meeting.
- **Families after pass 3:** 249 families covering 574 items. By size: 190 have 2 items, 44 have 3, 13 have 4 and 2 have 5. Both 5-item families share one cue throughout and are not chained through unrelated items:
  - change owner accountable: Q0187, Q0188, Q3412, Q4043, Q5035;
  - salt is per-account and stored with the hash: Q0310, Q0311, Q3442, Q4106, Q5104.

## Residual misses in the generic bulk (D1/D4)

| Chunk | Population | Sampled | Misses (without borderline) | Rate | Exact 95% upper (two-sided) | Projected misses |
|---|---|---|---|---|---|---|
| 1 | 422 | 40 | 5 (4) | 12.5% | 26.8% | ~48 |
| 2 | 460 | 40 | 3 (1) | 7.5% | 20.4% | ~32 |
| 3 | 457 | 40 | 0 (0) | 0% | 8.8% | 0 |
| 4 | 494 | 40 | 3 (1) | 7.5% | 20.4% | ~34 |
| 5 | 449 | 40 | 1 (0) | 2.5% | 13.2% | ~10 |
| **All** | **2,282** | **200** | **12 (6)** | **6.0%** | **10.25%** (one-sided 9.5%) | **~125** |

- **Overall rate:** 6.0%, with an exact Clopper-Pearson 95% upper bound of 10.25%.
- **Expected missed pairs** among the 2,082 unreviewed generic pairs:
  - about 125 at the point estimate (124 stratified);
  - about 213 at the 95% upper bound;
  - excluding borderline judgements, about 62, with an upper bound of about 134.
- **This is well above 10 pairs.** The generic-reason verdicts are not reliable judgements. The D1/D4 families are still **under-merged**, and the list of dimensions below should be treated as a **lower bound**.

## Intended dimensions below 2 distinct items under the reviewed families

There are 56 in total. With no families, every one of them is reachable.

### D1/D4: 39 dimensions (27 new in pass 3, marked *)

| Domain | Dimensions |
|---|---|
| Domain 1 (18) | 1.1-C10 U; 1.2-C07 U*; 1.2-C15 U; 1.2-C17 U*; 1.2-C31 A; 1.2-C32 A; 1.2-C36 U; **1.3-C02 F\*, U, A\***; 1.3-C08 A*; 1.3-C10 U*; 1.3-C16 U*; 1.4-C19 U*; 1.4-C20 U*; 1.4-C24 U*; 1.4-C28 U*; 1.4-C42 U |
| Domain 4 (21) | 4.1-C20 U*; 4.2-C04 U*; 4.3-C18 U*; 4.3-C19 U*; 4.3-C21 U*; 4.3-C22 U*; 4.3-C23 U; 4.5-C06 U; 4.5-C10 U*; 4.5-C15 U*; 4.5-C21 U*; 4.6-C11 U*; 4.6-C14 U; 4.6-C26 A; 4.7-C12 U*; 4.7-C14 U; 4.7-C16 U*; 4.8-C01 U*; 4.8-C07 U*; 4.8-C12 U*; 4.8-C18 U* |

(U = understanding, A = application, F = foundational.)

**1.3-C02 now has no reachable dimension at all.** The change-owner cluster collapses its items into one unit, so foundational cannot be implied either. Every other D1/D4 dimension keeps foundational reachable by implication.

### Other domains (D2/3/5): 17 dimensions

These are unchanged from pass 2, because pass 3 did not review these domains:

2.3-C15 U, 2.4-C17 U, 2.4-C19 U, 2.4-C27 U, 2.5-C13 U, 3.2-C13 U, 3.3-C16 U, 3.4-C06 U, 3.4-C17 U, 5.2-C09 A, 5.2-C35 U, 5.3-C05 U, 5.3-C06 U, 5.3-C10 U, 5.4-C05 U, 5.4-C06 U, 5.5-C08 U.

The pass-2 residual-miss estimate for these domains still applies: they are materially under-merged.

## Limits

- This was one AI reviewer, with no SME and no blind second review.
- Many reversals are borderline calls made in the conservative (merging) direction. They are flagged as `reviewer_borderline` in the JSON.
- A second reviewer might un-merge some of them, which would restore some of the dimensions listed above.
- About 2,082 generic pairs remain unreviewed. Their expected misses are far above 10 pairs.
