# gap-d235-p2-r2 — independent re-review (19 redrafts)

**AI review, not SME review.** Same reviewer and standard as `gap-d235-p2-r1-review.md`. Machine-readable: `gap-d235-p2-r2-review.json`. Nothing installed; staged file, bank and `data/user/` untouched.

**Drafter notes missing:** `gap-d235-p2-r2-independence.md` was empty (0 bytes) when reviewed, so no drafter independence claims could be verified; every judgement below is the reviewer's own.

## Gate
`PYTHONPATH=src python3 tools/new_items.py check docs/completion/staged/gap-d235-p2-r2.json` (temp cwd): **passed: true**, item_problems {}, batch_problems []. Advisory: same-concept key warning Q7014→Q1469/Q1524 (upheld, below); similar_items Q7003→Q4408, Q7034→Q1666, Q7043→Q1735, Q7051→Q3777 (reviewed).

**Install blocker:** dry run of the 11 installable items (Q7051 edits applied) through `check()` FAILS with batch problem `key position skew {1: 5, 2: 3, 3: 2, 4: 1}`. Reviewer edits cannot change `correct_answer`, so this subset cannot be installed alone; it needs to be combined with other items or have options reordered by the drafter and checked again.

## Verdicts
| Verdict | Count |
|---|---|
| approve | 10 |
| approve_with_minor_edits | 1 (Q7051: remove the 'unregulated'/'licensed' cue words) |
| revise | 8 |
| reject | 0 |

Evidence level: 19/19 agree with target (foundational 13, understanding 5, application 1); installable: foundational 7, understanding 4.

## Bank-wide near-copy check
Stem similarity (difflib) against the whole bank, plus key-text matches and keyword searches (letter of intent, self-attestation, OCR, fitness tracker, Metasploit, joint controller, over-provisioning, suspension/revocation, fire code, open-source licence). No near-copy: highest stem ratios are template matches only (Q7048/Q1760 0.76, Q7053/Q1785 0.74, Q7041/Q1599 0.69, all in other concepts or asking different questions). The only key-text match is Q7014's 'Global' (Q1469/Q1524). Cross-concept overlaps noted: Q7036/Q2816, Q7013/Q3294/Q3172, Q7046/Q1766/Q1801.

## Q7014 (retained 'Global' key) — explicit judgement
GROUPED. The stem's cues ('one state', 'in-country', 'no foreign suppliers or customers') negate Q1524's clue ('across many countries'), so remembering the definition picks Global without weighing local/national/industry. This is the same clue reversed, grouped as in precedent Q6840. The note suggests a redraft in which the global consideration arises without the many-countries cue.

## Revised items
| ID | Reason (abridged; full text in JSON) |
|---|---|
| Q7003 | INDEPENDENCE (Rule B cl. 3): Q5424's key ('Capture it in a holding area for comparison with production') and e1 ('output must be captured for comparison rather than acted on') answer this item ('Production's; the standby's output is checked against it but not … |
| Q7013 | CONCEPT MAPPING: the decisive reasoning is physical-control design (fail-safe exit doors need compensating detective controls), which is 1.2-C37 / compensating-control content (cf. Q3294, Q3172); no option requires knowing what a local/regional external consid… |
| Q7014 | INDEPENDENCE (explicit judgement of the retained 'Global' key; gate same-key warning Q1469/Q1524): the stem cues ('one state', 'in-country', 'no foreign suppliers or customers') directly negate Q1524/Q1469's clue ('across many countries') so recalling that def… |
| Q7034 | SCOPE/CUE: 'letter of intent' is not an SY0-701 5.3 agreement type, and the key shares the word 'intent' with Q1666's key ('A non-binding statement of intent') and Q1665/Q4853, so it is answered by word-matching an existing key. Re-draft on an in-scope MOU fac… |
| Q7036 | INDEPENDENCE (Rule B cl. 3): three options send raw named logs and only the key withholds them pending 'a separate agreement and review'; recalling Q3151's key ('hold the extract until a binding agreement is signed') answers it without reading the MOU's 'anony… |
| Q7043 | INDEPENDENCE (Rule B cl. 2/3): same assessment as Q2993 (the data owner, not security/DBA custodian/auditor, judges the data's business value and classification) and Q1479's owner-vs-custodian contrast, with the same distractor family (custodian = backup opera… |
| Q7046 | CUE: the stem says the merchant 'signs the Attestation of Compliance itself' and the key is 'A self-attestation of compliance', repeating the stem's phrase plus 'self'/'itself'; the distractors (third-party audit, examination, RTA inspection) are excluded by '… |
| Q7048 | INDEPENDENCE (Rule B cl. 3; application -> foundational): distractors are now plausible, but the key duty (selecting/overseeing the external auditor) is what Q5740's key decides ('Appoint a different firm ...'; e4: 'Overseeing auditor selection and independenc… |

Approved items were judged independent both ways: the new key cannot be recalled from any same-concept item, and no existing item becomes answerable from the new one. Borderline: Q7008 (vs Q2672/Q1435). Reviewer correction: the r1 suggestion for Q7003 (whose output is acted on) was itself answerable from Q5424.

## Accuracy
No key incorrect. Sources from reviewer knowledge, **not re-fetched**: GDPR Art. 26 (Q7018); HHS OCR enforcement of the HIPAA Privacy and Security Rules (Q7049); PCI DSS AOC (Q7046). Everything else is AI judgement (open-source licence enforceability Q7011, suspension vs revocation Q7041, fitness-route OPSEC Q7060).

## Per-item verdicts
| ID | Concept | Target | Reviewer level | Verdict | Independence |
|---|---|---|---|---|---|
| Q7003 | 3.4-C15 | foundational | foundational | revise | GROUPED_OR_FLAGGED |
| Q7007 | 3.4-C26 | foundational | foundational | approve | INDEPENDENT |
| Q7008 | 5.1-C01 | understanding | understanding | approve | INDEPENDENT |
| Q7011 | 5.1-C18 | foundational | foundational | approve | INDEPENDENT |
| Q7012 | 5.1-C19 | understanding | understanding | approve | INDEPENDENT |
| Q7013 | 5.1-C20 | understanding | understanding | revise | INDEPENDENT |
| Q7014 | 5.1-C22 | foundational | foundational | revise | GROUPED_OR_FLAGGED |
| Q7018 | 5.1-C28 | foundational | foundational | approve | INDEPENDENT |
| Q7034 | 5.3-C10 | foundational | foundational | revise | GROUPED_OR_FLAGGED |
| Q7036 | 5.3-C10 | application | application | revise | GROUPED_OR_FLAGGED |
| Q7040 | 5.4-C04 | understanding | understanding | approve | INDEPENDENT |
| Q7041 | 5.4-C06 | understanding | understanding | approve | INDEPENDENT |
| Q7043 | 5.4-C17 | foundational | foundational | revise | GROUPED_OR_FLAGGED |
| Q7046 | 5.5-C01 | foundational | foundational | revise | INDEPENDENT |
| Q7048 | 5.5-C03 | foundational | foundational | revise | GROUPED_OR_FLAGGED |
| Q7049 | 5.5-C05 | foundational | foundational | approve | INDEPENDENT |
| Q7051 | 5.5-C06 | foundational | foundational | approve_with_minor_edits | INDEPENDENT |
| Q7053 | 5.5-C10 | foundational | foundational | approve | INDEPENDENT |
| Q7060 | 5.6-C13 | foundational | foundational | approve | INDEPENDENT |
