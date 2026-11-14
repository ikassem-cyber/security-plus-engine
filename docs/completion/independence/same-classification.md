# SAME_FAMILY verdicts: specific give-away vs concept teaching

**Reviewer:** W-Q, an independent AI agent. This is **AI review, not SME review**. Nothing here is human-verified, and no families file was written.

**Data:** `docs/completion/independence/same-classification.json`.

## Standard

Each SAME_FAMILY pair was put in one of three groups:

- **(a) Specific give-away → SAME_FAMILY.** Item B can be answered by recalling item A's specific content: near-verbatim text matching B's cue or answer, or the same concrete scenario.
- **(b) General concept teaching → INDEPENDENT.** A teaches or applies the concept, and B needs that understanding applied to a different framing.
- **(c) Unclear.**

Borderline lexical-concept matches were put in (b). An example is "bollards stop vehicles" against a vehicle-ramming stem. As a result, the (a) counts are conservative.

## Sample

- **Selection:** seed `20261114`, using `random.Random`.
- **Pass-3b chunks:** 30 SAME_FAMILY pairs from each of chunks 1–5, stratified by the judge's borderline flag.
  - Chunk 2 was taken after its 14 accepted changes from SAME to INDEPENDENT.
  - Q3592/Q6201 was excluded.
- **Families from passes 1–3:** 46 SAME_FAMILY pairs behind `families-reviewed-pass3-d1d4.json`, sampled in proportion to each pass. Pass 3 includes W-Q's own reversals.
- **Reading:** full items from `engine.QUESTIONS`: stem, options, key and explanation.
- **Quote verification:** for every (a) pair, the giveaway text is quoted in the JSON. A script verified each quote as an exact substring of the named item; all 37 quotes passed.

## Results

| Source | Population | Sampled | (a) | (b) | (c) | (b) rate (exact 95%) | Recommendation |
|---|---|---|---|---|---|---|---|
| pass-3b chunk 1 | 71 | 30 | 2 | 27 | 1 | 0.90 (0.74–0.98) | re-judge |
| pass-3b chunk 2 | 105 | 30 | 4 | 24 | 2 | 0.80 (0.61–0.92) | re-judge |
| pass-3b chunk 3 | 196 | 30 | 4 | 26 | 0 | 0.87 (0.69–0.96) | re-judge |
| pass-3b chunk 4 | 135 | 30 | 1 | 27 | 2 | 0.90 (0.74–0.98) | re-judge |
| pass-3b chunk 5 | 143 | 30 | 4 | 24 | 2 | 0.80 (0.61–0.92) | re-judge |
| families: pass 1 | 55 | 10 | 9 | 0 | 1 | 0.00 (0–0.31) | install |
| families: pass 2 | 114 | 14 | 10 | 4 | 0 | 0.29 (0.08–0.58) | re-judge |
| families: pass 3 | 180 | 22 | 3 | 17 | 2 | 0.77 (0.55–0.92) | re-judge |

### Examples of (a), with verified quotes

- **Q1286/Q2617:** Q1286 contains "An attacker sends forged deauthentication frames to knock clients off a Wi-Fi network, then stands up a look-alike access point".
- **Q0558/Q0559:** Q0558 contains "A certificate of destruction listing serial numbers".
- **Q6402/Q0072:** Q6402 contains "no user be trusted because of network location".
- **Q0510/Q0511:** Q0510 contains "correlates events across sources".

### Typical (b)

A definition or "why" item paired with an application item, where the only link is that one item's stem or explanation names the concept. Examples:

- OAuth, HSM, SIEM, RBAC/ABAC, least privilege and JIT;
- tabletop exercises and legal holds, where the item is a definition rather than the same scenario.

Most pass-3b merges, and most of W-Q's pass-3 reversals, are this kind.

## Recommendations

- **Pass-3b chunks 1–5:** do not install as they are. Re-judge the SAME verdicts with the (a)/(b) distinction. Only about 3–13% are specific give-aways.
- **Pass-1 families:** install. Pass 1 used a "same scenario or reworded cue" standard and is mostly (a), although the sample is small (10).
- **Pass-2 and pass-3 families:** re-judge with the (a)/(b) distinction before install. Pass 3, which includes W-Q's reversals, is mostly (b).

## Limits

- This was one AI reviewer.
- The boundary between (a) and (b) is a judgement call. Borderline lexical matches were resolved toward (b).
- Explanations were displayed to 420 characters.
- The samples are small, so the intervals are wide.
