Snapshot: **snap-advc-20261112**. The input SHA-256 matches its manifest entry. This was a read-only advisory spot-check, **not a formal mastery audit or verification**. No files were modified; `data/user/` was not accessed.

“None” means no substantive issue found across the five requested checks. Option numbers are 1-based.

| id | key verdict | issues |
|---|---|---|
| Q0001 | CORRECT | none |
| Q0116 | CORRECT | none |
| Q0130 | CORRECT | none |
| Q0291 | CORRECT | none |
| Q0305 | CORRECT | none |
| Q0494 | CORRECT | none |
| Q0675 | CORRECT | none |
| Q0748 | CORRECT | none |
| Q0873 | CORRECT | none |
| Q1281 | CORRECT | none |
| Q1388 | CORRECT | ADVC-02: wrong distractor reason |
| Q1437 | CORRECT | none |
| Q1475 | CORRECT | none |
| Q1725 | CORRECT | none |
| Q1766 | CORRECT | none |
| Q1773 | CORRECT | none |
| Q1896 | CORRECT | none |
| Q1899 | CORRECT | none |
| Q2092 | CORRECT | none |
| Q2106 | CORRECT | none |
| Q2299 | CORRECT | none |
| Q2313 | CORRECT | none |
| Q2333 | CORRECT | none |
| Q2364 | CORRECT | none |
| Q2438 | CORRECT | none |
| Q2460 | CORRECT | none |
| Q2495 | CORRECT | none |
| Q2610 | CORRECT | none |
| Q2640 | CORRECT | none |
| Q2686 | CORRECT | none |
| Q2709 | CORRECT | none |
| Q2765 | CORRECT | none |
| Q2819 | CORRECT | none |
| Q2935 | CORRECT | none |
| Q2954 | CORRECT | none |
| Q3098 | CORRECT | none |
| Q3135 | CORRECT | none |
| Q3473 | CORRECT | none |
| Q3650 | CORRECT | none |
| Q3699 | CORRECT | none |
| Q3718 | CORRECT | none |
| Q3780 | DEBATABLE — option 3 also defensible | ADVC-03: overlapping answers and distractor rationale |
| Q4107 | CORRECT | none |
| Q4250 | CORRECT | none |
| Q4542 | CORRECT | none |
| Q4707 | CORRECT | none |
| Q5110 | CORRECT | none |
| Q5124 | CORRECT | ADVC-04: weak objective fit |
| Q5130 | CORRECT | none |
| Q5212 | CORRECT | none |
| Q5233 | CORRECT | ADVC-05: weak objective fit |
| Q5445 | CORRECT | none |
| Q5447 | CORRECT | none |
| Q5631 | CORRECT | none |
| Q5737 | CORRECT | none |
| Q5822 | CORRECT | none |
| Q5930 | CORRECT | none |
| Q6214 | CORRECT | none |
| Q6822 | CORRECT | ADVC-01: factually wrong explanation |
| Q6835 | CORRECT | none |

**ADVC-01 — high — OPEN: Q6822: Tokenization benefits are stated too narrowly**

Evidence: The explanation says, “Tokenization helps only for systems that never see the real card number.” That is false. Tokenization can reduce retained PAN and subsequent exposure even when a system initially processes PAN. Such processing still affects PCI DSS scope. PCI SSC explicitly describes benefits after the initial transaction has been processed. [PCI SSC Tokenization Guidelines, §3](https://www.pcisecuritystandards.org/documents/Tokenization_Guidelines_Info_Supplement.pdf)

Suggested correction: “Tokenization reduces the storage and propagation of real card numbers. However, a web server that receives PAN still processes cardholder data. Provider-hosted fields can keep PAN from passing through the shop’s server.” Keep option 4 keyed.

**ADVC-02 — medium — OPEN: Q1388: Standing access does not inherently over-grant rights**

Evidence: Option 4’s reason says, “Standing access over-grants rights.” Standing access describes persistence, not necessarily excessive permissions. A continuing read permission required for an ongoing job can satisfy least privilege. NIST defines the principle through the minimum authorizations needed for assigned functions. [NIST least-privilege definition](https://csrc.nist.gov/glossary/term/least_privilege)

Suggested correction: “Permanent standing access describes when access remains available; it does not establish that permissions are limited to what tasks require.” Keep option 1 keyed.

**ADVC-03 — medium — OPEN: Q3780: Port scanning is not exclusively offensive work**

Evidence: Option 2, tuning SIEM alerts, is the clearest intended answer. However, option 3, “Scanning the perimeter for open ports,” can also belong to defenders assessing their own exposure. Its reason categorically assigns probing to offensive reconnaissance without specifying its purpose. NIST’s blue-team definition includes operational network vulnerability evaluations. [NIST blue-team definition](https://csrc.nist.gov/glossary/term/blue_team)

Suggested correction: Make option 3 explicitly offensive, such as “Scanning the exercise target to identify services for exploitation,” and align its explanation with that purpose. This is a wording-dependent ambiguity; option 2 remains the stronger answer.

**ADVC-04 — low — OPEN: Q5124: The scored decision primarily tests incident response**

Evidence: The keyed action is to validate allegedly leaked records before confirming or denying a breach. That decision applies regardless of whether the claimant is a hacktivist. Objective 2.1 concerns actor characteristics and motivations; incident analysis fits 4.8 more directly. [CompTIA SY0-701 objectives, §§2.1 and 4.8](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf)

Suggested correction: Map to 4.8, or change the question to distinguish the actor’s motivation. This is a moderate-confidence alignment judgment; the hacktivist context is relevant, but does little work in selecting the key.

**ADVC-05 — low — OPEN: Q5233: The scored decision tests containment rather than indicator analysis**

Evidence: The prompt supplies clear ransomware indicators, but the options ask which response to perform first. Choosing network isolation while preserving volatile evidence primarily tests containment and preservation under 4.8, rather than analysis of malicious indicators under 2.4. [CompTIA SY0-701 objectives, §§2.4 and 4.8](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf)

Suggested correction: Map to 4.8, or retain 2.4 and ask learners to interpret the observed indicators. The keyed response itself is appropriate.

Summary:

- **60 items reviewed:** 59 CORRECT, 1 DEBATABLE, 0 WRONG.
- **5 findings affecting 5 items:** 1 high, 2 medium, 2 low.
- **55 items without findings.**
- No substantive giveaway cues identified.

**Overall verdict: FAIL**