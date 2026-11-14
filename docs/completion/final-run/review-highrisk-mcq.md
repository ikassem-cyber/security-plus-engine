# Independent high-risk MCQ audit (2026-11-08)

This is a read-only review by an AI agent that did not write the content. **It covers a risk-based sample, not the whole bank, and it is not SME verification.** Machine-readable results, including the full sample list with pass/fail: `docs/completion/final-run/review-highrisk-mcq.json`.

## Sample (100 assessment MCQs, seed 702)

- The 127 items sampled in `review-content-sample.json` are excluded, and each stratum also excludes items drawn in earlier strata. One `random.Random(702)` generator draws from pools sorted by ID, in this order:
  - **S1:** 40 hard items, 8 per domain (domains 1 to 5).
  - **S2:** 30 medium items whose prompt contains BEST/MOST/FIRST/NEXT/LEAST (upper case).
  - **S3:** 20 items installed in the final run (ID >= Q3288): 10 from `easy-*` batches and 10 from `adv-*` batches.
  - **S4:** 10 numeric-reasoning items, using the prior audit's regex.
- Each item was checked for:
  - a correct key that is the single best answer, and any second defensible option;
  - whether the BEST/FIRST/NEXT choice is justified by the constraints the stem states;
  - wrong-option explanations that are correct and specific;
  - distractor plausibility;
  - answer cues (length, stem echo, convergence);
  - difficulty fit and concept mapping;
  - over-precise claims;
  - near-duplicates elsewhere in the bank (token Jaccard on stem + key; pairs >= 0.2 inspected by hand).
- Numbers were recomputed for all 10 S4 items and for 9 numeric items in other strata (Q2850, Q3269, Q2642, Q2556, Q3356, Q3360, Q2242, Q3350, Q2219).

## Results (worst finding per item)

| Severity | Items | Rate |
|---|---|---|
| critical (wrong key) | 0 | 0% |
| high (ambiguous key / materially wrong explanation) | 0 | 0% |
| medium | 2 | 2% |
| low | 11 | 11% |
| none | 87 | 87% |

Findings: 13 (0 critical, 0 high, 2 medium, 11 low). Pass = no finding or low only: 98/100.

| Stratum | Items | None | Low | Medium+ |
|---|---|---|---|---|
| S1 hard: D1 / D2 / D3 / D4 / D5 | 8 each | 7 / 8 / 8 / 8 / 6 | 1 / 0 / 0 / 0 / 2 | 0 |
| S2 qualifier, medium | 30 | 22 | 7 | 1 |
| S3 final-run easy | 10 | 10 | 0 | 0 |
| S3 final-run advanced | 10 | 10 | 0 | 0 |
| S4 numeric | 10 | 8 | 1 | 1 |

All recomputed numbers support their keys. The answer key is strictly the longest option in only 14 of 100 items, below the roughly 25% expected by chance, so the sample shows no length bias toward the key. Key positions are 26/22/29/23.

## Medium findings

- **HR-01 Q3283 (3.4 Backups, S4).**
  - Problem: the key explanation says that one weekend full backup plus a differential each weeknight "meets the 24-hour RPO". That schedule has six backups over seven nights, so it leaves a gap of about 48 hours every weekend.
  - The key is still the best of the four options, and the RTO figures are correct: 6.5 h for full + differential, 12.5 h for full + five incrementals.
  - Fix: change options 1 and 3 to "...each Saturday with a differential/incremental backup on each of the other six nights". The incremental restore then becomes about 14 h. Exact text is in the JSON.
- **HR-02 Q1320 (2.4 Blocked content, S2).**
  - Problem: three of the four distractors are implausible ("healthy, idle workstation", "normal printer job"), and the item is labelled medium.
  - It also nearly duplicates knowledge check Q1367 (same scenario, same key).
  - Fix: relabel to easy and replace options 1 and 4 with plausible alternatives.

## Low findings (summary)

| ID | Item | Issue |
|---|---|---|
| HR-03 | Q2377 | An option explanation cites a retirement timing that the option text does not state. |
| HR-04 | Q3351 | The key depends on test results being the only sensitive data on the laptops, and the stem does not say so. Fix: add one sentence to the stem. |
| HR-05 | Q2679 | Joke distractor: deleting the bucket to erase the record. |
| HR-06 | Q0252 | Joke distractor: "Do nothing". |
| HR-07 | Q0494 | One distractor is implausible, and the key's phrasing differs from the three distractors. |
| HR-08 | Q1048 | Weak distractors, plus a convergence cue: two options start "Shadow IT;". |
| HR-09 | Q1122 | Vague key wording, and the explanation is only one line. |
| HR-10 | Q2219 | Length cue: the key is 63 characters against 39–49 for the distractors. |
| HR-11 | Q1056 | Labelled medium but answerable by keyword. Fix: relabel to easy. |
| HR-12 | Q1661 | Labelled medium but is a recall item, and nearly duplicates knowledge check Q1691. Also needs a fuller BPA explanation. |
| HR-13 | Q0315 | Memorisation-prone variant of Q1315. Fix: record the two as a variant pair. |

## Observations

- The hard and final-run items are consistently strong.
  - Every BEST/FIRST/NEXT key is tied to a constraint the stem states (budget, policy, vendor restriction, deadline).
  - Each distractor fails on a stated constraint, and its explanation names that constraint.
- The defects cluster in older short-form medium items: Q1048, Q1056, Q1122, Q1320 and Q1661, from the original 2.x and 5.x batches. These have one-line explanations, keyword-level difficulty and joke distractors.
- Near-duplicate risk is mainly between assessment items and their knowledge-check twins (Q1320/Q1367, Q1661/Q1691), not within the hard bank.

## Sources

Most judgements are **AI judgement only**. A few key technical claims rely on standard references. These are named from knowledge and were **not fetched during this audit**:

- RFC 4302 (AH), for Q2222;
- RFC 8110 (OWE), for Q3337;
- RFC 8461 (MTA-STS), for Q2863;
- RFC 3414 (SNMPv3), for Q0518;
- the CISA KEV catalog concept, for Q2490;
- Microsoft's default 5-minute Kerberos clock-skew tolerance, for Q2219.

## Limits

- 100 items is about 3.4% of the 2,968 assessments.
- Knowledge checks and PBQs were out of scope.
- No item was changed. All proposed fixes are suggestions for the content owner and still need gate checks and independent review before installation.
