# Classification of the pass-3b ADJUST flips (D1/D4)

**Reviewer:** W-Q, an independent AI agent. This is **AI review, not SME review**. Nothing here is human-verified, and no families file was written.

**Data:** `docs/completion/independence/flip-classification.json`.

## Standard (unchanged; clarified)

A pair is SAME_FAMILY only if answering one item **materially gives away** the other. That means item B can be answered by recalling item A's specific content: its key, its scenario, or its discriminating cue in B's framing. Each flip was classified into one of three groups:

- **(a) Specific give-away** → SAME_FAMILY.
- **(b) General teaching of the concept** that lets a learner reason to B's answer → INDEPENDENT. This is learning, not leakage.
- **(c) Unclear.**

## Sample

- **Selection:** seed `20261113`, using `random.Random`, sampling from the flips sorted by pair.
  - Chunk 1: 62 of its 204 INDEPENDENT→SAME flips.
  - Chunk 3: 52 of its 91 INDEPENDENT→SAME flips.
  - Chunk 2: all 15 changes, since fewer than the requested 20 exist.
- **Reading:** full items from `engine.QUESTIONS`: stem, options, key and explanation. The explanation text the judge cited was checked against the bank.

## Results

| Chunk | Flips sampled / total | (a) give-away | (b) concept teaching | (c) unclear | Valid flips projected |
|---|---|---|---|---|---|
| 1 | 62 / 204 | 1 (1.6%; exact 95% 0–8.7%) | 59 (95.2%; 86.5–99.0%) | 2 | about 3 (95% upper about 28, counting unclear) |
| 3 | 52 / 91 | 0 (0%; 0–6.8%) | 49 (94.2%; 84.1–98.8%) | 3 | 0 (95% upper about 15) |

**Typical (b) cases.** One item's explanation defines a control type (corrective, managerial, deterrent, physical) or a concept (adaptive identity, honeytoken, environmental metrics). The other item is then answered by applying that definition, not by recalling anything specific to the first item.

**In 3 of the 52 chunk-3 cases, the cited explanation does not contain what the judge's reason claims:** F3-5, F3-7 and F3-13.

**The one (a) case:** Q0118/Q0119. Q0118's explanation describes microwave sensors raising false alarms through materials, which is exactly Q0119's scenario of a corridor behind a thin wall.

**The unclear cases** are explanations that state the purpose of a concept almost word for word as the other item's key:

- Q0124/Q0125 (keep a honeypot isolated)
- Q0192/Q6404 (the risk of not making a change)
- Q3126/Q3625 and Q3625/Q6222 (why findings are confirmed)
- Q3123/Q3623 (bug bounties pay per valid report)

## Chunk 2 spot-check (all 15 changes)

- **14 changes from SAME to INDEPENDENT: all correct.** The original merges rested on teaching about HSMs, Diffie-Hellman, PKI, MDM and RADIUS, not on specific give-aways.
- **1 change from INDEPENDENT to SAME: not supported.** This was Q3592/Q6201, W-Q's own earlier reversal. Q6201 teaches a general principle (review baselines when guidance changes); it is concept teaching, so the pair is independent.

## W-Q's own calibration reversals (INDEPENDENT→SAME)

**All 12 are (b), concept teaching, not give-aways:** Q3070/Q3407, Q0082/Q5021, Q0092/Q4020, Q0102/Q3061, Q0066/Q0067, Q0111/Q4030, Q0896/Q3199, Q0688/Q3135, Q0680/Q5503, Q0678/Q3233, Q0669/Q3627 and Q3016/Q4632.

The 20 carried-over SAME re-reads in the calibration were accepted on the same grounds (an explanation naming the concept) and are likewise mostly (b).

**In short, `calibration-pass3b` used an over-broad reading** of the operational test. Its ADJUST guidance for chunks 1 and 3 caused most of these flips, and it is **withdrawn**.

## Recommendation

- **Do not install the chunk-1 and chunk-3 flips as they are.** Re-judge them with the (a)/(b) distinction. Expect to keep only a handful: about 3 in chunk 1 (at most about 28) and none in chunk 3 (at most about 15).
- **Chunk 2:** install the 14 changes from SAME to INDEPENDENT, and reject the one change from INDEPENDENT to SAME (Q3592/Q6201).
- **Pass-3b SAME verdicts:** the original SAME verdicts, before ADJUST, were judged in `calibration-pass3b` under the same over-broad reading. They should get an (a)/(b) spot-check before install. Many rest on explanation teaching.

## Limits

- This was one AI reviewer.
- Only the first 170 characters of each explanation were displayed, though the judge's cited text was verified.
- The samples are 62 and 52 flips, so the interval bounds above are wide.
