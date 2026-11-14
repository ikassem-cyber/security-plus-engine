# CX-8 independent re-check of D3 and D5 definition verification (2026-11-09)

Independent AI re-checker. I did no part of the D3 or D5 verification. This is not SME or human verification, and agreeing with the verifier does not make a definition verified. I followed the method in `independent-recheck.md` (D1/D2/D4). Machine-readable version: `independent-recheck-d3d5.json`.

## Sample

- Stratified random sample, seed **20261110**. It uses `random.Random(seed).sample` within each (file, status) stratum, with records sorted by concept_id. VERIFIED and PARTIALLY VERIFIED records are over-weighted.
- d3: 18 VERIFIED, 12 PARTIALLY, 5 UNVERIFIED (35 of 114). d5: 20 VERIFIED, 14 PARTIALLY, 6 UNVERIFIED (40 of 147). Neither file has a CONTRADICTED record. **75 records in total.**

## Method

Same method as independent-recheck.md. Every cited URL (58 unique) was re-fetched by curl into a new directory; all returned HTTP 200. HTML was converted to text by the re-checker's converter and PDFs by the repo's tools/pdf_text.py. Each recorded quote (125) was checked as a substring after whitespace and quote normalisation. For PDF quotes (83), the page holding the FULL quote was compared with the cited page; this is stricter than the earlier first-50-character check. Then each record was read by hand: does the quoted and surrounding source text state the substance of the lesson definition at the claimed strength, and is the definition accurate? The 37 recorded 'no usable entry' lookups were re-requested. Only URLs were sent; no learner data was read and no curriculum or question file was edited.

## Mechanical results

- Cited URLs re-fetched: 58 unique, all HTTP 200. Quotes checked: **125; found: 125**.
- PDF quotes: 83. Page check against the full quote found **1 mismatch**: 3.3-C13: SC-28(1) quote cited 'PDF page 154'; the full quote occurs only on page 344 (its first words also occur on page 154).
- 89 of 125 quotes came from sources whose bytes were identical to the verifier's fetch. 36 quotes came from sources whose bytes differ from the verifier's fetch (live pages or PDF re-serves); every quote was still found.
- Recorded 'no usable entry' lookups: 37 re-requested. 35 were reproduced: 33 HTTP 404, plus 2 vendor pages that still return HTTP 403 (IEEE 802.1X, Cisco port security). Two were **not reproduced**:
  - https://csrc.nist.gov/glossary/term/access_control_policy (HTTP 200 WITH definitions: SP 800-192, SP 800-226, NISTIR 7316) - record 5.1-C11; PARTIAL unchanged
  - https://csrc.nist.gov/glossary/term/conflict_of_interest (HTTP 200, acronym-only COI, no definition) - record 5.3-C07
  These are recordkeeping inaccuracies only; neither status changes.

## Error rates (status not supported at the stated strength)

'Agree' includes 'agree with caveat': the status holds, but the quote, page or note is incomplete.

| Domain | Status | Sampled | Agree | of which caveat | Disagree | Error rate |
|---|---|---|---|---|---|---|
| 3 | ALL | 35 | 35 | 1 | 0 | 0/35 = 0.0% |
| 3 | PARTIALLY VERIFIED | 12 | 12 | 0 | 0 | 0/12 = 0.0% |
| 3 | UNVERIFIED | 5 | 5 | 0 | 0 | 0/5 = 0.0% |
| 3 | VERIFIED | 18 | 18 | 1 | 0 | 0/18 = 0.0% |
| 5 | ALL | 40 | 40 | 6 | 0 | 0/40 = 0.0% |
| 5 | PARTIALLY VERIFIED | 14 | 14 | 3 | 0 | 0/14 = 0.0% |
| 5 | UNVERIFIED | 6 | 6 | 0 | 0 | 0/6 = 0.0% |
| 5 | VERIFIED | 20 | 20 | 3 | 0 | 0/20 = 0.0% |
| ALL | ALL | 75 | 75 | 7 | 0 | 0/75 = 0.0% |
| ALL | PARTIALLY VERIFIED | 26 | 26 | 3 | 0 | 0/26 = 0.0% |
| ALL | UNVERIFIED | 11 | 11 | 0 | 0 | 0/11 = 0.0% |
| ALL | VERIFIED | 38 | 38 | 4 | 0 | 0/38 = 0.0% |

**Disagreements: 0.** No sampled status should change. Small strata mean a 0 count is not proof of zero errors: for 0/38 VERIFIED, the one-sided 95% upper bound is about 7.6%.

## Missed CONTRADICTED findings

**None demonstrated.** No inspected source contradicts a sampled lesson definition. Two items need the source-conflict reconciliation process:
- **3.4-C15 Parallel processing** (already flagged by the D3 verifier): the lesson reads it as a parallel recovery test, while some study materials read it as multi-processor capacity. SP 800-34r1 names a 'parallel' test but does not define it.
- **5.1-C30 Custodians/stewards** (not escalated by D5; recorded only as an optional clarification): SP 800-12r1 Section 3.4 uses 'Information Owner/Steward' for the owner-level official, while the lesson treats the steward as the day-to-day caretaker. CNSSI 'data steward' entries ('enforce policies'; 'on behalf of the originating element ... maintaining ... data integrity') partly support the lesson. Because the sources disagree among themselves, this is a terminology conflict, not a clean CONTRADICTED. I recommend adjudication rather than leaving it as an optional note.

## Caveats (status holds; record should be improved)

- 3.3-C13 Data at rest [VERIFIED]: Status holds: SC-28 states stored data on disks and databases, and SC-28(1) states encryption. Two record faults. (1) The SC-28(1) quote is cited as PDF page 154. Its first words also appear on page 154, but the full quote is only on page 344. (2) The note says access controls are 'listed as additional SC-28 mechanisms'. SC-28 lists only cryptography, file-share scanning and WORM; AC-3 and AC-6 are related controls only.
- 5.1-C32 Standards [VERIFIED]: SP 800-12r1 Section 5.1 supports specific parameters, compulsory status and implementing policy. 'Measurable' and 'making it enforceable' are not stated. VERIFIED holds on the core, but the record should say what was unmatched.
- 5.4-C18 Data inventory and retention [VERIFIED]: Retention and disposal are fully supported (SI-12, SI-12(3)). The inventory half is weaker: PM-5(1) inventories systems, applications and projects that process PII, not the organization's data as a whole. VERIFIED is defensible but thin.
- 5.3-C18 Vendor assessment [VERIFIED]: SR-6 and SP 800-161r1 support supplier assessment by the organization or an independent third party, and questionnaires. 'Penetration testing' rests on SR-6(1) 'organizational/independent third-party testing', which is not quoted and is not specifically penetration testing. The status holds, but the quote set is incomplete.
- 5.1-C11 Access control standard [PARTIALLY VERIFIED]: PARTIAL is right. Record fault: glossary access_control_policy is recorded as HTTP 404, but on re-fetch it is HTTP 200 with definitions (SP 800-192: 'High-level requirements that specify how access is managed and who may access information under what circumstances'). This is policy-level, not the standard's request/grant/review/revoke lifecycle, so PARTIAL is unchanged.
- 5.3-C07 Conflict of interest [PARTIALLY VERIFIED]: PARTIAL is right. Record fault: glossary conflict_of_interest is recorded as HTTP 404, but on re-fetch it is HTTP 200 with acronym-only content (COI; NIST IR 8539) and no definition. The status is unaffected.
- 5.1-C30 Custodians/stewards [PARTIALLY VERIFIED]: PARTIAL is right. The terminology conflict is real and the re-fetch confirms it. SP 800-12r1 Section 3.4 makes 'Information Owner/Steward' the owner-level official. CNSSI says stewards 'enforce policies' and act 'on behalf of the originating element ... maintaining ... data integrity', which partly supports the lesson. Custodian is not verified. This is not a clean contradiction because sources differ among themselves. It should go to the source-conflict reconciliation process rather than stay only an optional note.

## Per-record verdicts

| File | Concept | Name | Verifier status | Re-check | Recommended | Definition accurate | Reason |
|---|---|---|---|---|---|---|---|
| d3 | 3.2-C16 | 802.1X | VERIFIED | AGREE | VERIFIED | yes | RFC 3580 'network port authentication' and SP 800-97 Section 5.4 (only explicitly authorized stations) state the substance. The IEEE page 403 was reproduced. |
| d3 | 3.3-C25 | Permission restrictions | VERIFIED | AGREE | VERIFIED | yes | CNSSI least-privilege and FIPS 201-3 access-control entries state the substance. |
| d3 | 3.1-C29 | Patch availability | VERIFIED | AGREE | VERIFIED | yes | SP 800-40r4 states whether patches exist (end-of-life) and how soon they are released. The 'tradeoff' framing is the CompTIA heading, as the note says. |
| d3 | 3.3-C17 | Geolocation | VERIFIED | AGREE | VERIFIED | yes | Glossary entry plus SP 800-144 Section 4.2 context (data location, jurisdictions, legal and regulatory compliance) support both halves. |
| d3 | 3.4-C17 | Frequency | VERIFIED | AGREE | VERIFIED | yes | SP 800-34r1 Section 3.4.2 and CP-9 (frequency consistent with RTO/RPO) match. |
| d3 | 3.4-C06 | Hot site | VERIFIED | AGREE | VERIFIED | yes | Glossary entry plus Table 3-3 (Full equipment, Short setup) match. Cost is 'Medium/High' in NIST; 'highest' holds within hot/warm/cold, as the note says. |
| d3 | 3.4-C07 | Cold site | VERIFIED | AGREE | VERIFIED | yes | Glossary entry plus Table 3-3 (Low cost, no equipment, Long setup) match. |
| d3 | 3.2-C27 | SD-WAN | VERIFIED | AGREE | VERIFIED | yes | SP 800-215 matches: centralized software policy for routing and prioritization, and secure multi-site connectivity. |
| d3 | 3.4-C19 | Snapshots | VERIFIED | AGREE | VERIFIED | yes | SP 800-125 glossary entry and SP 800-209 (point-in-time copy, fast recovery) match. |
| d3 | 3.4-C02 | Geographic dispersion | VERIFIED | AGREE | VERIFIED | yes | SP 800-53 CP-6(1) and SP 800-34r1 Section 3.4.2 match. |
| d3 | 3.2-C20 | NGFW | VERIFIED | AGREE | VERIFIED | yes | SP 800-215 matches: layer-7 application awareness, DPI and IPS. |
| d3 | 3.2-C17 | EAP | VERIFIED | AGREE | VERIFIED | yes | Glossary, RFC 3748 and SP 800-97 match, including use with 802.1X. |
| d3 | 3.4-C24 | UPS | VERIFIED | AGREE | VERIFIED | yes | NISTIR 7621 glossary entry and PE-11 (orderly shutdown) match. |
| d3 | 3.3-C14 | Data in transit | VERIFIED | AGREE | VERIFIED | yes | SC-8, SC-8(1) and the TLS entry match. |
| d3 | 3.4-C12 | Tabletop exercises | VERIFIED | AGREE | VERIFIED | yes | SP 800-84 entry matches. 'No live systems' follows from 'discussion-based'. |
| d3 | 3.2-C09 | Active vs. passive | VERIFIED | AGREE | VERIFIED | yes | All four SP 800-94 quotes are exact and cover both modes, including TCP reset. |
| d3 | 3.4-C08 | Warm site | VERIFIED | AGREE | VERIFIED | yes | Glossary entry and Table 3-3 match. |
| d3 | 3.3-C13 | Data at rest | VERIFIED | AGREE (caveat) | VERIFIED | yes | Status holds: SC-28 states stored data on disks and databases, and SC-28(1) states encryption. Two record faults. (1) The SC-28(1) quote is cited as PDF page 154. Its first words also appear on page 154, but the full quote is only on page 344. (2) The note says access controls are 'listed as additional SC-28 mechanisms'. SC-28 lists only cryptography, file-share scanning and WORM; AC-3 and AC-6 are related controls only. |
| d3 | 3.4-C26 | Capacity planning | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. 'People' as a capacity dimension is not stated. |
| d3 | 3.3-C15 | Data in use | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Only 'in process' is stated. 'Hardest state to protect' is the common CompTIA framing and is not sourced. |
| d3 | 3.1-C25 | Scalability | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. The support comes from cloud elasticity; NIST's 'scalability' entry is specific to SSL VPNs. |
| d3 | 3.3-C09 | Public | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. 'Without causing harm' is not stated. |
| d3 | 3.4-C15 | Parallel processing | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | ambiguous | PARTIAL is right. SP 800-34r1 only names a 'parallel' test. I agree with the verifier's SOURCE AMBIGUITY flag: the lesson's parallel-test reading competes with the multi-processor (capacity/resilience) reading in some study materials. Adjudication is pending. |
| d3 | 3.2-C30 | Port security | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Vendor-specific (Junos) evidence only. The Cisco 403 was reproduced. |
| d3 | 3.2-C07 | Fail-open | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. CWE-636 covers falling back to a less secure state. The availability and traffic framing is not stated. |
| d3 | 3.3-C11 | Private | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Only 'PII' is supported; the classification-label sense is not. |
| d3 | 3.2-C05 | Failure modes | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d3 | 3.3-C18 | Geographic restrictions | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Geo-blocking of access is not stated. |
| d3 | 3.1-C17 | Physical isolation | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. 'No common hardware' is not stated. |
| d3 | 3.1-C15 | Hybrid considerations | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d3 | 3.3-C23 | Obfuscation | UNVERIFIED | AGREE | UNVERIFIED | yes | Both glossary lookups still return 404. Accurate, but not source-verified. |
| d3 | 3.1-C28 | Ease of recovery | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; this is a CompTIA heading. The status is right. |
| d3 | 3.1-C12 | Embedded systems | UNVERIFIED | AGREE | UNVERIFIED | yes | Both glossary lookups still return 404. Accurate, but not source-verified. |
| d3 | 3.3-C10 | Restricted | UNVERIFIED | AGREE | UNVERIFIED | yes | The glossary still returns 404. The label is organisation-defined; the status is right. |
| d3 | 3.1-C23 | Cost | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; this is a CompTIA heading. The status is right. |
| d5 | 5.3-C17 | Rules of engagement | VERIFIED | AGREE | VERIFIED | yes | SP 800-115 ROE entry matches. |
| d5 | 5.2-C15 | Likelihood | VERIFIED | AGREE | VERIFIED | yes | ISO Guide 73 entry and SP 800-30r1 (frequency) match. |
| d5 | 5.2-C02 | Risk reporting | VERIFIED | AGREE | VERIFIED | yes | CSF 2.0 (information for executives to make informed decisions) and NISTIR 8286A match. |
| d5 | 5.2-C32 | MTTR | VERIFIED | AGREE | VERIFIED | yes | SP 800-55 Vol. 1 matches. |
| d5 | 5.6-C12 | Social engineering | VERIFIED | AGREE | VERIFIED | yes | SP 800-53 AT-2(3) matches. |
| d5 | 5.3-C13 | NDA | VERIFIED | AGREE | VERIFIED | yes | SP 800-47r1 entry matches. |
| d5 | 5.1-C32 | Standards | VERIFIED | AGREE (caveat) | VERIFIED | yes | SP 800-12r1 Section 5.1 supports specific parameters, compulsory status and implementing policy. 'Measurable' and 'making it enforceable' are not stated. VERIFIED holds on the core, but the record should say what was unmatched. |
| d5 | 5.2-C03 | Risk tolerance | VERIFIED | AGREE | VERIFIED | yes | SP 800-39 and OMB A-123 entries plus NISTIR 8286A match. |
| d5 | 5.2-C19 | Risk owners | VERIFIED | AGREE | VERIFIED | yes | NISTIR 8286 risk-register text matches. |
| d5 | 5.5-C01 | Attestation | VERIFIED | AGREE | VERIFIED | yes | SP 800-144 matches the audit-assurance sense. I agree with the note that the glossary's TPM sense is different. |
| d5 | 5.5-C08 | Independent third-party audit | VERIFIED | AGREE | VERIFIED | yes | ISO 30401 audit entry and CA-2(1) match. |
| d5 | 5.2-C38 | Business impact analysis | VERIFIED | AGREE | VERIFIED | yes | SP 800-34r1 Section 3.2 matches. The same BIA step names 'recovery criticality' and estimated downtime, which supports 'producing recovery objectives'. |
| d5 | 5.4-C18 | Data inventory and retention | VERIFIED | AGREE (caveat) | VERIFIED | yes | Retention and disposal are fully supported (SI-12, SI-12(3)). The inventory half is weaker: PM-5(1) inventories systems, applications and projects that process PII, not the organization's data as a whole. VERIFIED is defensible but thin. |
| d5 | 5.2-C28 | Avoid | VERIFIED | AGREE | VERIFIED | yes | SP 800-39 Section 3.3 matches. |
| d5 | 5.6-C13 | Operational security | VERIFIED | AGREE | VERIFIED | yes | CNSSI OPSEC entry matches. |
| d5 | 5.6-C02 | Recognize phishing | VERIFIED | AGREE | VERIFIED | yes | AT-2(4) matches; the other indicators are illustrative. |
| d5 | 5.6-C07 | Policy/handbooks | VERIFIED | AGREE | VERIFIED | yes | SP 800-12r1 and PL-4 match. |
| d5 | 5.2-C24 | Transfer | VERIFIED | AGREE | VERIFIED | yes | SP 800-39 matches. |
| d5 | 5.3-C18 | Vendor assessment | VERIFIED | AGREE (caveat) | VERIFIED | yes | SR-6 and SP 800-161r1 support supplier assessment by the organization or an independent third party, and questionnaires. 'Penetration testing' rests on SR-6(1) 'organizational/independent third-party testing', which is not quoted and is not specifically penetration testing. The status holds, but the quote set is incomplete. |
| d5 | 5.3-C08 | SLA | VERIFIED | AGREE | VERIFIED | yes | SP 800-47r1 and SP 800-144 match. |
| d5 | 5.2-C14 | Probability | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d5 | 5.1-C06 | Disaster recovery policy | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. I agree with the facility-location source difference in the note. |
| d5 | 5.4-C10 | Internal/external monitoring | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d5 | 5.6-C08 | Situational awareness | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. I agree with the sense-difference note (enterprise versus individual). |
| d5 | 5.1-C10 | Password standard | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d5 | 5.1-C02 | Monitoring and revision | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d5 | 5.6-C17 | Development | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d5 | 5.1-C26 | Centralized/decentralized | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Re-read SP 800-100 Section 2.2.2: in the decentralized model, operating-unit SAISOs report to the unit head and implement and monitor, while departmental SAISOs keep policy development. The note's nuance is correct. |
| d5 | 5.2-C01 | Risk identification | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. 'First step' is a simplification, as the note says. |
| d5 | 5.1-C11 | Access control standard | PARTIALLY VERIFIED | AGREE (caveat) | PARTIALLY VERIFIED | yes | PARTIAL is right. Record fault: glossary access_control_policy is recorded as HTTP 404, but on re-fetch it is HTTP 200 with definitions (SP 800-192: 'High-level requirements that specify how access is managed and who may access information under what circumstances'). This is policy-level, not the standard's request/grant/review/revoke lifecycle, so PARTIAL is unchanged. |
| d5 | 5.1-C15 | Onboarding/offboarding | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Granting accounts and equipment at onboarding is not quoted. |
| d5 | 5.3-C07 | Conflict of interest | PARTIALLY VERIFIED | AGREE (caveat) | PARTIALLY VERIFIED | yes | PARTIAL is right. Record fault: glossary conflict_of_interest is recorded as HTTP 404, but on re-fetch it is HTTP 200 with acronym-only content (COI; NIST IR 8539) and no definition. The status is unaffected. |
| d5 | 5.1-C30 | Custodians/stewards | PARTIALLY VERIFIED | AGREE (caveat) | PARTIALLY VERIFIED | ambiguous | PARTIAL is right. The terminology conflict is real and the re-fetch confirms it. SP 800-12r1 Section 3.4 makes 'Information Owner/Steward' the owner-level official. CNSSI says stewards 'enforce policies' and act 'on behalf of the originating element ... maintaining ... data integrity', which partly supports the lesson. Custodian is not verified. This is not a clean contradiction because sources differ among themselves. It should go to the source-conflict reconciliation process rather than stay only an optional note. |
| d5 | 5.6-C10 | Password management | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. Uniqueness and MFA are not quoted. |
| d5 | 5.1-C19 | Industry | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; this is a CompTIA category term. The status is right. |
| d5 | 5.1-C25 | Government entities | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; this is a CompTIA category term. The status is right. |
| d5 | 5.1-C18 | Legal | UNVERIFIED | AGREE | UNVERIFIED | yes | The glossary 'law' lookup still returns 404. The status is right. |
| d5 | 5.3-C14 | BPA | UNVERIFIED | AGREE | UNVERIFIED | yes | The glossary still returns 404. The status is right. |
| d5 | 5.2-C07 | One-time | UNVERIFIED | AGREE | UNVERIFIED | yes | The SP 800-30r1 quote is context only. UNVERIFIED is right, and the caution in the note is apt. |
| d5 | 5.5-C05 | Regulatory | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; the status is right. |

## Limitations

- Sample of 75 of 261 records; error-rate estimates are per stratum with small n (an observed 0/38 for VERIFIED leaves a one-sided 95% upper bound of about 7.6%).
- Judgements on UNVERIFIED records cover status correctness only; accuracy there is the re-checker's domain judgement, not source verification.
- AI review, not SME verification; agreement with the verifier is not verification.
- Sources were read only around the cited sections; omissions elsewhere in a long source are not excluded.
- No curriculum, question or learner files were modified, and data/user/ was not read. Only `independent-recheck-d3d5.json` and `.md` were written. Working files are in the session scratchpad `recheck35/`.
