# Independent content sample audit (2026-11-08)

Read-only review by an AI agent that did not write the content. **This is a sample, not an exhaustive review, and it is not SME verification.** Machine-readable results: `docs/completion/final-run/review-content-sample.json`.

## Sample

- 127 items: 84 stratified assessment MCQs (3 per objective x 28, seed 701), 32 risk-based extras (8 hard, 8 from 5.1/5.4, 6 numeric, 10 of the 33 legacy unreviewed Q0001-Q0033), 5 lesson knowledge checks, 6 PBQs.
- Selection is reproducible: one `random.Random(701)` generator, pools sorted by ID, drawn in the order listed in the JSON `selection` block.
- Each item was checked for key correctness, objective/concept alignment (curriculum JSON), key and distractor explanations, distractor plausibility, difficulty fit, ambiguity, over-precise claims, and length/echo cues. Near-duplicates were searched bank-wide by token overlap (Jaccard >= 0.33 on stem + key).

## Results by item (worst finding per item)

| Severity | Items | Rate |
|---|---|---|
| critical | 0 | 0.0% |
| high | 0 | 0.0% |
| medium | 4 | 3.1% |
| low | 39 | 30.7% |
| none (pass) | 84 | 66.1% |

Findings recorded: 17 (critical 0, high 0, medium 4, low 13). Several low findings are grouped patterns covering more than one item.

**No wrong answer keys (critical) and no high-severity ambiguity were found in this sample.** All numeric items were recomputed (Q3130, Q2551, Q2550, Q2589, Q3148, Q2598, PBQ-0045 T1, PBQ-0029 T1) and their keys are correct.

## Per-domain results

| Domain | Items | Pass | Pass with low note | Fail (medium+) |
|---|---|---|---|---|
| 1 | 17 | 13 | 4 | 0 |
| 2 | 24 | 14 | 9 | 1 |
| 3 | 18 | 12 | 5 | 1 |
| 4 | 31 | 27 | 4 | 0 |
| 5 | 31 | 14 | 15 | 2 |
| PBQ | 6 | 4 | 2 | 0 |

## Medium findings

- **CA-01 Q2011** (3.2): Two distractors are the same answer: 'Layers 1 and 2' and 'The physical and data-link' both name OSI layers 1-2, leaving only three distinct options; a test-wise learner can eliminate both at once. Fix: Replace option 4 with 'Layer 3 and Layer 4' and its explanation with 'The port rule is Layer 4, but inspecting HTTP request content is Layer 7, not Layer 3.'
- **CA-02 Q1705** (5.4): Distractor explanation is over-precise and conflicts with the curriculum: it states 'A sanction is a non-monetary penalty', while 5.4-C04 defines sanctions as 'non-monetary (or mixed)'. In ordinary legal usage a fine is a kind of sanction, so 'Sanction' is partly defensible unless the stem asks for the most precise term. Fix: Stem: 'A regulator orders a company to pay a monetary penalty for a privacy violation. Which term MOST precisely describes this consequence?' Option-2 explanation: 'Sanctions is the broader term for punitive measures such as operating restrictions or mandated remediation; a monetary penalty is most precisely a fine.'
- **CA-03 Q1728** (5.4): Unsupported generalisation presented as the key: national law does not 'typically' act as a baseline that local rules extend. Relationships vary by jurisdiction; national law can pre-empt local law, and in the US there is no comprehensive federal privacy law for state laws to extend. Key is also the longest option (length cue). Fix: Key: 'Both can apply at once, depending on the jurisdiction'. Key explanation: 'Correct. An organization must meet every law that applies to it; national law may set a baseline that local rules add to, or may pre-empt them, depending on the jurisdiction.' Main explanation: 'National and local privacy laws can apply at the same time; how they interact depends on the jurisdiction.'
- **CA-04 Q2285** (2.3): Concept misalignment: the scenario is DLL search-order hijacking (a planted file loaded by name), mapped to 2.3-C01 Memory injection, which the curriculum defines as writing code into a running process's memory, 'often ... without a file on disk'. Item content is technically correct but credits mastery to the wrong concept. Fix: Remap to 2.4-C24 (Privilege escalation), since the outcome is code running with admin privileges, or keep 2.3 and add to the explanation: 'DLL hijacking is related to, but distinct from, memory injection: the malicious code arrives as a file that the loader maps into memory, rather than being written into a running process.'

## Low findings (summary)

- **CA-05 Q0172**: Main explanation does not explain the key; it states only a side fact about adding a PIN..
- **CA-06 Q1204**: Key says 'a strict content policy', which is vague; the control intended is a Content Security Policy (CSP).
- **CA-07 Q2551**: Key states that the saving is 'not enough to justify $15,000' without qualifying that this is a financial view only; remote wipe could also reduce data-breach impact, which is not in the stated loss figure..
- **CA-08 Q2188**: Near-duplicate of knowledge check Q2211 (same concept 3.4-C27, same stem idea, same key 'Backups'), so a learner who has done the lesson check gets the assessment item on recall.
- **CA-09 Q2160**: Near-duplicate of knowledge check Q2203 (same concept 3.4-C12, same key 'A tabletop exercise', almost identical stem)..
- **CA-10 MULTIPLE: Q1110, Q1407, Q1265, Q1904, Q2011, Q1987, Q2090, Q2160, Q2188, Q0764, Q0798, Q0983, Q0562, Q1467, Q1479, Q1498, Q1581, Q1682, Q1728, Q1729, Q1787, Q1822, Q1848, Q1841, Q1705, Q1715, Q1438, Q1740, Q1732**: Systemic: short definition-recall items are labelled difficulty 'medium' and question_type 'scenario' although they contain no scenario, and many have one-line explanations ('Patch and minimize software.', 'Fewer services, less attack surface.').
- **CA-11 MULTIPLE: Q1732, Q1787, Q0018**: Implausible distractors reduce the item to 2 effective options..
- **CA-12 Q0002**: Concept mapping inconsistency: least privilege is credited to 1.2-C06 Authorization, whereas the bank maps the same principle to 2.5-C08 (Q1421, near-duplicate knowledge check)..
- **CA-13 Q2341**: Item tests media sanitization (cryptographic erase before resale) but is mapped to 1.4-C04 Full-disk encryption; 4.2-C06 Sanitization is the closer concept.
- **CA-14 MULTIPLE: Q0021, Q0006, Q0018, Q0007, Q0026**: Legacy unreviewed items share one templated selection explanation ('BEST/MOST asks for the strongest match to the stated evidence, without assuming unstated identity, access, skill, or motive...') that is generic rather than item-specific.
- **CA-15 Q0040**: Length cue: key (40 chars) is clearly the longest and the only option with a concrete physical object plus location..
- **CA-16 PBQ-0022**: Realism: the client VPN pool 10.20.250.0/24 is placed inside the VPC CIDR 10.20.0.0/16.
- **CA-17 PBQ-0054**: DOC-08 'not a defect' relies on treating the 'Incident response lead' as 'the manager of the team that performs' the playbook; the charter wording says 'manager', so a careful learner could flag it.

## Sources

Claims checked against sources the auditor knows well: NIST SP 800-88 (cryptographic erase, Q2341), NIST SP 800-207 (policy engine/administrator and data plane, Q3056), RFC 5280 (CRL nextUpdate, Q2371), RFC 3227 (order of volatility, PBQ-0011), GDPR Art. 33 (processor informs controller; controller notifies within 72 hours, Q2567/Q2598), GDPR Recital 26 (pseudonymised data is still personal data, Q2472), ISO/IEC 7812 Luhn check digit (Q2502). These were checked from memory, not re-read for this audit. Everything else is AI judgement only.

## Residual uncertainty

- Sample of 127 out of 3,282 MCQs and 59 PBQs (about 3.6%). With 0 critical findings in 116 MCQs, the 95% upper bound on the bank-wide wrong-key rate is roughly 2.6% (rule of three), i.e. up to roughly 85 wrong keys across the 3,282 MCQs could still exist undetected.
- Legal/regulatory items are judged against general principles (mostly GDPR-style), not any specific jurisdiction's current law.
- The systemic difficulty/type mislabelling (CA-10) is based on 29 sampled items and a heuristic bank-wide count (446 short 'medium scenario' items); those 446 were not individually reviewed.
- The near-duplicate search is lexical; reworded duplicates with low token overlap would be missed.
- PBQ grading code was not executed; PBQ keys were checked by reading the solutions and recomputing the figures.
- One AI reviewer only; no human SME has verified these judgements.

## Full sample list

| Item | Stratum | Obj | Difficulty | Result | Findings |
|---|---|---|---|---|---|
| Q0051 | stratified | 1.1 | hard | pass |  |
| Q3168 | stratified | 1.1 | medium | pass |  |
| Q0040 | stratified | 1.1 | easy | pass_with_low_note | CA-15 |
| Q0067 | stratified | 1.2 | medium | pass |  |
| Q3056 | stratified | 1.2 | hard | pass |  |
| Q0123 | stratified | 1.2 | medium | pass |  |
| Q0221 | stratified | 1.3 | medium | pass |  |
| Q0199 | stratified | 1.3 | easy | pass |  |
| Q0218 | stratified | 1.3 | medium | pass |  |
| Q0313 | stratified | 1.4 | easy | pass |  |
| Q2341 | stratified | 1.4 | medium | pass_with_low_note | CA-13 |
| Q2371 | stratified | 1.4 | medium | pass |  |
| Q2392 | stratified | 2.1 | hard | pass |  |
| Q0009 | stratified | 2.1 | easy | pass |  |
| Q1044 | stratified | 2.1 | medium | pass |  |
| Q1117 | stratified | 2.2 | medium | pass |  |
| Q2879 | stratified | 2.2 | medium | pass |  |
| Q1110 | stratified | 2.2 | medium | pass_with_low_note | CA-10 |
| Q1204 | stratified | 2.3 | medium | pass_with_low_note | CA-06 |
| Q3078 | stratified | 2.3 | hard | pass |  |
| Q2285 | stratified | 2.3 | medium | fail | CA-04 |
| Q1265 | stratified | 2.4 | medium | pass_with_low_note | CA-10 |
| Q2252 | stratified | 2.4 | easy | pass |  |
| Q2447 | stratified | 2.4 | medium | pass |  |
| Q2449 | stratified | 2.5 | medium | pass |  |
| Q2426 | stratified | 2.5 | hard | pass |  |
| Q1407 | stratified | 2.5 | medium | pass_with_low_note | CA-10 |
| Q2456 | stratified | 3.1 | hard | pass |  |
| Q1904 | stratified | 3.1 | medium | pass_with_low_note | CA-10 |
| Q2230 | stratified | 3.1 | medium | pass |  |
| Q2011 | stratified | 3.2 | medium | fail | CA-01, CA-10 |
| Q1987 | stratified | 3.2 | medium | pass_with_low_note | CA-10 |
| Q2925 | stratified | 3.2 | medium | pass |  |
| Q2472 | stratified | 3.3 | medium | pass |  |
| Q2090 | stratified | 3.3 | medium | pass_with_low_note | CA-10 |
| Q2244 | stratified | 3.3 | medium | pass |  |
| Q2758 | stratified | 3.4 | medium | pass |  |
| Q2160 | stratified | 3.4 | medium | pass_with_low_note | CA-09, CA-10 |
| Q2188 | stratified | 3.4 | medium | pass_with_low_note | CA-08, CA-10 |
| Q0855 | stratified | 4.1 | medium | pass |  |
| Q0833 | stratified | 4.1 | medium | pass |  |
| Q0831 | stratified | 4.1 | medium | pass |  |
| Q0562 | stratified | 4.2 | medium | pass_with_low_note | CA-10 |
| Q0561 | stratified | 4.2 | medium | pass |  |
| Q0542 | stratified | 4.2 | medium | pass |  |
| Q3133 | stratified | 4.3 | medium | pass |  |
| Q3136 | stratified | 4.3 | hard | pass |  |
| Q3130 | stratified | 4.3 | hard | pass |  |
| Q2502 | stratified | 4.4 | hard | pass |  |
| Q0499 | stratified | 4.4 | medium | pass |  |
| Q3202 | stratified | 4.4 | medium | pass |  |
| Q0764 | stratified | 4.5 | medium | pass_with_low_note | CA-10 |
| Q3206 | stratified | 4.5 | medium | pass |  |
| Q0798 | stratified | 4.5 | medium | pass_with_low_note | CA-10 |
| Q0983 | stratified | 4.6 | medium | pass_with_low_note | CA-10 |
| Q0986 | stratified | 4.6 | medium | pass |  |
| Q3006 | stratified | 4.6 | medium | pass |  |
| Q0579 | stratified | 4.7 | medium | pass |  |
| Q0574 | stratified | 4.7 | medium | pass |  |
| Q2291 | stratified | 4.7 | easy | pass |  |
| Q3257 | stratified | 4.8 | hard | pass |  |
| Q0394 | stratified | 4.8 | medium | pass |  |
| Q2523 | stratified | 4.8 | medium | pass |  |
| Q0453 | stratified | 4.9 | medium | pass |  |
| Q0449 | stratified | 4.9 | medium | pass |  |
| Q3218 | stratified | 4.9 | medium | pass |  |
| Q1467 | stratified | 5.1 | medium | pass_with_low_note | CA-10 |
| Q1479 | stratified | 5.1 | medium | pass_with_low_note | CA-10 |
| Q1498 | stratified | 5.1 | medium | pass_with_low_note | CA-10 |
| Q2551 | stratified | 5.2 | hard | pass_with_low_note | CA-07 |
| Q1581 | stratified | 5.2 | medium | pass_with_low_note | CA-10 |
| Q2586 | stratified | 5.2 | hard | pass |  |
| Q3156 | stratified | 5.3 | medium | pass |  |
| Q3148 | stratified | 5.3 | medium | pass |  |
| Q1682 | stratified | 5.3 | medium | pass_with_low_note | CA-10 |
| Q1728 | stratified | 5.4 | medium | fail | CA-03, CA-10 |
| Q1729 | stratified | 5.4 | medium | pass_with_low_note | CA-10 |
| Q2975 | stratified | 5.4 | hard | pass |  |
| Q1787 | stratified | 5.5 | medium | pass_with_low_note | CA-10, CA-11 |
| Q3027 | stratified | 5.5 | medium | pass |  |
| Q3040 | stratified | 5.5 | medium | pass |  |
| Q1822 | stratified | 5.6 | medium | pass_with_low_note | CA-10 |
| Q1848 | stratified | 5.6 | medium | pass_with_low_note | CA-10 |
| Q1841 | stratified | 5.6 | medium | pass_with_low_note | CA-10 |
| Q2589 | risk:hard | 5.2 | hard | pass |  |
| Q2387 | risk:hard | 3.2 | hard | pass |  |
| Q2427 | risk:hard | 2.5 | hard | pass |  |
| Q2461 | risk:hard | 3.2 | hard | pass |  |
| Q2364 | risk:hard | 1.4 | hard | pass |  |
| Q3274 | risk:hard | 3.2 | hard | pass |  |
| Q0267 | risk:hard | 1.4 | hard | pass |  |
| Q2567 | risk:hard | 5.4 | hard | pass |  |
| Q2672 | risk:legal-regulatory(5.1/5.4) | 5.1 | medium | pass |  |
| Q1732 | risk:legal-regulatory(5.1/5.4) | 5.4 | medium | pass_with_low_note | CA-10, CA-11 |
| Q1705 | risk:legal-regulatory(5.1/5.4) | 5.4 | medium | fail | CA-02, CA-10 |
| Q2678 | risk:legal-regulatory(5.1/5.4) | 5.1 | medium | pass |  |
| Q1715 | risk:legal-regulatory(5.1/5.4) | 5.4 | medium | pass_with_low_note | CA-10 |
| Q1438 | risk:legal-regulatory(5.1/5.4) | 5.1 | medium | pass_with_low_note | CA-10 |
| Q1740 | risk:legal-regulatory(5.1/5.4) | 5.4 | medium | pass_with_low_note | CA-10 |
| Q2677 | risk:legal-regulatory(5.1/5.4) | 5.1 | hard | pass |  |
| Q2496 | risk:numeric | 4.3 | hard | pass |  |
| Q0971 | risk:numeric | 4.6 | medium | pass |  |
| Q3267 | risk:numeric | 3.1 | medium | pass |  |
| Q2598 | risk:numeric | 5.4 | hard | pass |  |
| Q1592 | risk:numeric | 5.2 | medium | pass |  |
| Q2550 | risk:numeric | 5.2 | hard | pass |  |
| Q0021 | risk:legacy-unreviewed | 2.1 | medium | pass_with_low_note | CA-14 |
| Q0002 | risk:legacy-unreviewed | 1.2 | foundational | pass_with_low_note | CA-12 |
| Q0006 | risk:legacy-unreviewed | 2.1 | easy | pass_with_low_note | CA-14 |
| Q0018 | risk:legacy-unreviewed | 2.1 | medium | pass_with_low_note | CA-11, CA-14 |
| Q0007 | risk:legacy-unreviewed | 2.1 | easy | pass_with_low_note | CA-14 |
| Q0024 | risk:legacy-unreviewed | 2.1 | medium | pass |  |
| Q0001 | risk:legacy-unreviewed | 4.5 | foundational | pass |  |
| Q0033 | risk:legacy-unreviewed | 2.1 | medium | pass |  |
| Q0026 | risk:legacy-unreviewed | 2.1 | medium | pass_with_low_note | CA-14 |
| Q0003 | risk:legacy-unreviewed | 1.4 | foundational | pass |  |
| Q2205 | knowledge_check | 3.4 | foundational | pass |  |
| Q1253 | knowledge_check | 2.3 | foundational | pass |  |
| Q0425 | knowledge_check | 4.8 | foundational | pass |  |
| Q2050 | knowledge_check | 3.2 | foundational | pass |  |
| Q0172 | knowledge_check | 1.2 | foundational | pass_with_low_note | CA-05 |
| PBQ-0054 | pbq | 5.1 | medium | pass_with_low_note | CA-17 |
| PBQ-0022 | pbq | 3.1/4.5/3.2 | hard | pass_with_low_note | CA-16 |
| PBQ-0045 | pbq | 5.2/3.4 | hard | pass |  |
| PBQ-0011 | pbq | 4.8 | medium | pass |  |
| PBQ-0029 | pbq | 3.4/5.2 | medium | pass |  |
| PBQ-0001 | pbq | 4.5/3.2/2.5 | hard | pass |  |
