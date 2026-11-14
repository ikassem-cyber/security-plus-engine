# gap-d235-p2-r3 — independent final re-review (8 items)

**AI review, not SME review.** Same reviewer and standard as the r1 and r2 reviews. Machine-readable: `gap-d235-p2-r3-review.json`. Nothing was installed. The staged files, bank and `data/user/` were not touched.

## Gate and combined key check (verified by reviewer, temp cwd)
- r3 alone: `new_items.py check`: **passed true**, item_problems {}, batch_problems []. Same-concept key warnings: Q7014→Q1469/Q1524 and Q7034→Q1665/Q1693, both judged explicitly below.
- Drafter's combined 63 (r1 44 approved with the Q7027 edit + r2 11 with the Q7051 edits + all 8 r3 items): **passed true**, keys {1:17, 2:16, 3:14, 4:16}. This confirms the drafter's claim.
- Reviewer-approved combined 59 (the same, with only the 4 r3 items approved here): **passed true**, no item or batch problems, keys {1:15, 2:15, 3:14, 4:15}. The r2 skew blocker is resolved when the batches are installed together.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 4 (Q7014, Q7043, Q7046, Q7048) |
| revise → **open content gap** (final round) | 4 (Q7003 3.4-C15:foundational, Q7013 5.1-C20:understanding, Q7034 5.3-C10:foundational, Q7036 5.3-C10:application) |
| reject | 0 |

Evidence level: 8/8 agree with target. Installable: foundational 4.

## Explicit judgements on reused keys
- **Q7014 ('Global')**: INDEPENDENT. There is no multinational cue. One overseas vendor brings in cross-border considerations, and National has to be ruled out. Q5651 has a similar setup but a different key, and the dependence does not run in either direction. Borderline; the reasoning is stated.
- **Q7034 ('MOU')**: GROUPED. 'Cannot sign a legal contract' leaves the only non-binding option, which is the same discriminator as Q1666/Q1693. It is recorded as an open gap.

## Per-item findings
**Q7003** — INDEPENDENCE (Rule B cl. 3): the key 'Both systems carry the full workload at once, with staff reconciling the results' is near-verbatim Q2477's key ('Processing the same pay cycle on both platforms at once and reconciling the results'); the distractors are other tests' traits (tabletop, cutover, cold site), so recalling Q2477's key picks it, and the cost framing is not needed. The reviewer's r2 suggestion (cost) did not avoid this; reviewer error noted. FINAL ROUND: not approvable; record as an OPEN CONTENT GAP for this concept dimension (no item installed).

**Q7013** — INDEPENDENCE (Rule B cl. 3; drafter light FLAG upheld): the deciding reasoning (a local rule binds only its own sites, so handle it there and keep everything else) is Q2696's key ('Exclude that city's two stores and use a different control at those sites'; distractor 'cancel everywhere'). The HQ-city distractor mirrors Q2695 option 4/e4 and the retire-the-standard distractor mirrors Q2696 option 4. Distractor 4 (internal standard outranks codes) is new but does not decide it. Ambiguous -> grouped. Concept mapping is now correct. FINAL ROUND: not approvable; record as an OPEN CONTENT GAP for this concept dimension (no item installed).

**Q7014** — EXPLICIT JUDGEMENT of the reused 'Global' key (gate same-key warning Q1469/Q1524; drafter FLAG): INDEPENDENT. Q1469/Q1524/Q3745 decide from 'operates in many countries / conflicting laws'. This item has no multinational cue: a domestic firm adds one overseas vendor, and the learner has to see that a single cross-border data relationship brings global considerations in while National already applied (a plausible distractor). Q5651 uses a similar abroad-support setup but keys the transfer basis; this item neither restates that key nor makes it answerable in reverse (Q5651 only labels the situation global in its explanation). Not Pattern P. Borderline, but distinct reasoning established. Correct.

**Q7034** — EXPLICIT JUDGEMENT of the reused 'MOU' key (gate same-key warning Q1665/Q1693; drafter FLAG): GROUPED. 'The two internal units cannot sign a legal contract' leaves the MOU as the only non-binding option against BPA/MSA/NDA (all binding contracts), which is the discriminator in Q1666's key ('A non-binding statement of intent') and Q1693 ('binding no one'). The inability-to-contract framing is a new wording of the same clue. ACCURACY note: inside one company, internal SLAs/OLAs are also common; the key is defensible only because no such option is offered. FINAL ROUND: not approvable; record as an OPEN CONTENT GAP for this concept dimension (no item installed).

**Q7036** — CONCEPT MAPPING: the r2 independence defect is fixed (no option withholds data; Q3151 no longer answers it), but the decision now depends only on reading the agreement's stated aggregation terms and on re-identification risk (privacy/data-minimisation reasoning; cf. 3.3 data concepts). It uses nothing specific to an MOU (non-binding intent, role before binding terms), so it gives no evidence for 5.3-C10 at application level. Accurate. FINAL ROUND: not approvable; record as an OPEN CONTENT GAP for this concept dimension (no item installed).

**Q7043** — Delegable owner work (checking routine requests against approved rules) vs owner decisions (classification, access rules, risk acceptance); correct. Recalling KC Q1760's key rules out options 1 and 4 only; risk acceptance (3) vs routine checking (2) still needs the decision/execution distinction, which no 5.4-C17 key states. No custodian/DBA/auditor distractor, so the Q2993/Q1479 template is gone. Independent.

**Q7046** — SOC 2 attestation reports are issued under AICPA standards (SSAE 18, Trust Services Criteria); correct (reviewer knowledge, not re-fetched). No 5.5-C01 item names the standard setter. Correction to the drafter notes: the bank search for 'AICPA' is not empty: Q2694 (5.1-C19) explanation says 'SOC 2 itself is a cross-industry AICPA attestation'. That is another concept and explanation-only, so it is not grounds for grouping. Independent. Realism: AICPA is not an SY0-701 acronym, but SOC 2 is in scope; acceptable at foundational.

**Q7048** — Audit committee oversight of the channel for staff concerns about accounting and controls; correct (Sarbanes-Oxley s.301 requires audit-committee complaint procedures for US listed companies; reviewer knowledge, not re-fetched). No 5.5-C03 item keys it (Q5740 auditor selection, Q5739 remediation follow-up, Q5939 private sessions); distractors are plausible management or internal-audit tasks. Independent.

## Notes
- Correction to the drafter notes: the search for 'AICPA' is not empty, because Q2694 (5.1-C19) mentions it in its explanation. That is another concept, so it is not grounds for grouping.
- Reviewer self-correction: my r2 suggestion for Q7003 (cost) led to a key that is near-verbatim Q2477's key.
- Sources from reviewer knowledge, **not re-fetched**: AICPA SSAE 18 / Trust Services Criteria (Q7046); Sarbanes-Oxley s.301 (Q7048). Everything else is AI judgement.

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Verdict | Independence |
|---|---|---|---|---|---|
| Q7003 | 3.4-C15 | foundational | foundational | revise — OPEN GAP | GROUPED_OR_FLAGGED |
| Q7013 | 5.1-C20 | understanding | understanding | revise — OPEN GAP | GROUPED_OR_FLAGGED |
| Q7014 | 5.1-C22 | foundational | foundational | approve | INDEPENDENT |
| Q7034 | 5.3-C10 | foundational | foundational | revise — OPEN GAP | GROUPED_OR_FLAGGED |
| Q7036 | 5.3-C10 | application | application | revise — OPEN GAP | INDEPENDENT |
| Q7043 | 5.4-C17 | foundational | foundational | approve | INDEPENDENT |
| Q7046 | 5.5-C01 | foundational | foundational | approve | INDEPENDENT |
| Q7048 | 5.5-C03 | foundational | foundational | approve | INDEPENDENT |
