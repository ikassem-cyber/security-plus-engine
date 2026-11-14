# CX-8 independent re-check of definition verification (2026-11-09)

Independent AI re-checker. I did no part of the D1, D2 or D4 verification. This is not SME/human verification, and agreeing with the verifier does not make a definition verified. Machine-readable version: `independent-recheck.json`.

## Sample

- Stratified random sample, seed **20261109** (`random.Random(seed).sample` within each (file, status) stratum, records sorted by concept_id). VERIFIED and PARTIALLY VERIFIED records are over-weighted.
- d1: 20 VERIFIED, 14 PARTIALLY, 6 UNVERIFIED (40 of 109). d4: 20 VERIFIED, 14 PARTIALLY, 1 CONTRADICTED, 5 UNVERIFIED (40 of 216). d2: 15 VERIFIED, 11 PARTIALLY, 4 UNVERIFIED (30 of 132). **110 records in total.**

## Method

Every cited URL (93 unique) was re-fetched by curl into a separate directory (all HTTP 200). HTML was converted to text by the re-checker's own converter and PDFs with the repo's tools/pdf_text.py. Each recorded quote (164) was checked as a substring after whitespace/quote normalisation, and its PDF page compared with the cited page. Then each record was read by hand: does the quoted (and surrounding) source text state the substance of the lesson definition at the claimed strength? Is the definition accurate? The 22 recorded 'no entry' glossary lookups in sampled records were re-requested. Only URLs were sent; no learner data, no curriculum or question edits.

## Mechanical results

- Cited URLs re-fetched: 93 unique, all HTTP 200. Quotes checked: **164; found: 164**. Every cited PDF page number matched the page where I found the quote.
- 103 of 164 quotes came from sources whose bytes were identical to the verifier's fetch. The other 61 came from live pages or PDFs that were served differently, and those quotes were still present.
- Recorded 'no glossary entry' lookups in sampled records: 22 re-requested, 20 still return HTTP 404. Two now return **HTTP 200 with acronym-only content and no definition**: `infrastructure_as_code` (record 4.7-C02) and `privileged_access_management` (record 4.6-C36). This is a recordkeeping inaccuracy only; neither status changes.

## Error rates (status not supported at the stated strength)

'Agree' includes 'agree with caveat': the status holds, but the quote or note is incomplete.

| Domain | Status | Sampled | Agree | of which caveat | Disagree | Error rate |
|---|---|---|---|---|---|---|
| 1 | ALL | 40 | 39 | 3 | 1 | 1/40 = 2.5% |
| 1 | PARTIALLY VERIFIED | 14 | 14 | 0 | 0 | 0/14 = 0.0% |
| 1 | UNVERIFIED | 6 | 6 | 0 | 0 | 0/6 = 0.0% |
| 1 | VERIFIED | 20 | 19 | 3 | 1 | 1/20 = 5.0% |
| 2 | ALL | 30 | 29 | 2 | 1 | 1/30 = 3.3% |
| 2 | PARTIALLY VERIFIED | 11 | 11 | 1 | 0 | 0/11 = 0.0% |
| 2 | UNVERIFIED | 4 | 4 | 1 | 0 | 0/4 = 0.0% |
| 2 | VERIFIED | 15 | 14 | 0 | 1 | 1/15 = 6.7% |
| 4 | ALL | 40 | 40 | 5 | 0 | 0/40 = 0.0% |
| 4 | CONTRADICTED | 1 | 1 | 0 | 0 | 0/1 = 0.0% |
| 4 | PARTIALLY VERIFIED | 14 | 14 | 1 | 0 | 0/14 = 0.0% |
| 4 | UNVERIFIED | 5 | 5 | 1 | 0 | 0/5 = 0.0% |
| 4 | VERIFIED | 20 | 20 | 3 | 0 | 0/20 = 0.0% |
| ALL | ALL | 110 | 108 | 10 | 2 | 2/110 = 1.8% |
| ALL | CONTRADICTED | 1 | 1 | 0 | 0 | 0/1 = 0.0% |
| ALL | PARTIALLY VERIFIED | 39 | 39 | 2 | 0 | 0/39 = 0.0% |
| ALL | UNVERIFIED | 15 | 15 | 2 | 0 | 0/15 = 0.0% |
| ALL | VERIFIED | 55 | 53 | 6 | 2 | 2/55 = 3.6% |

## Disagreements (2)

### 1.2-C37 Physical security (d1-verification.json): VERIFIED -> recommended **PARTIALLY VERIFIED**

RFC 4949 defines physical security as 'tangible means of preventing unauthorized physical access to a system'. The lesson goes further ('protecting facilities, equipment and people ... theft and damage'). Protecting people and preventing damage are not stated in the inspected source. The same verifier marked 1.1-C04 Physical controls PARTIALLY VERIFIED for exactly this reason ('Protect people is not stated'), so the two records are inconsistent. The definition itself is accurate; the evidence supports only PARTIALLY VERIFIED.

Definition accurate: yes. Items mapped to the concept (read-only impact list; no definition-text change is proposed here, only a status downgrade): Q0096, Q0097, Q0166, Q3071, Q3294, Q5033, Q6403

### 2.4-C39 Published/documented (d2-verification.json): VERIFIED -> recommended **PARTIALLY VERIFIED**

The only quote is the generic IoC definition (SP 800-61r3/800-150). It says nothing about 'published/documented' indicators, so the keyword match does not verify the definition's substance. There is also an interpretation ambiguity. The lesson reads the SY0-701 2.4 indicator 'Published/documented' as published IoC feeds (IPs, hashes). Another reading is that the attack, breach or stolen data has itself been publicly published or documented, which is the evidence of malicious activity. No inspected primary source settles this. It needs the source-conflict reconciliation process, not a correction.

Definition accurate: ambiguous. Items mapped to the concept (read-only impact list; no definition-text change is proposed here, only a status downgrade): Q1330, Q1331, Q1372, Q2873, Q4228, Q5304; PBQs: PBQ-0078

## Missed CONTRADICTED findings

**None.** Apart from the already-recorded 4.1-C20 CYOD (the contradiction is confirmed: the SP 800-124r2 Section 5.1.3.3 quote is exact, and the case is already in adjudication at `conflicts/cyod.md`), no inspected source contradicts a sampled lesson definition. Two interpretation ambiguities go to the source-conflict reconciliation process. Neither is a demonstrated error:
- **2.4-C39 Published/documented**: published IoC feeds (the lesson's reading) versus the attack or breach itself being publicly published or documented.
- **2.5-C13 Hardening encryption**: strong cipher configuration (the lesson's reading) versus encrypting endpoint data as a hardening technique.

## Caveats (status holds; record should be improved)

- 1.4-C12 Asymmetric encryption [VERIFIED]: The recorded quote is cut short ('...to exchange data'), but the same FIPS 204 entry continues '- one to encrypt or digitally sign the data and one to decrypt the data or verify the digital signature' (re-fetched). The source supports the status; the quote should be extended.
- 1.2-C07 Accounting [VERIFIED]: Indirect support: RFC 2866 is the AAA accounting protocol, and its attribute names (Acct-Session-Time, packet counts) back 'how long/resources used'. The accountability entry backs traceability. No source defines 'accounting' outright; VERIFIED is defensible but weak.
- 1.4-C28 Open public ledger [VERIFIED]: 'Independently verify' is not in the recorded quotes, but NISTIR 8202 Section 1 says participants can 'independently verify the validity of the transactions' (re-fetched). Status holds; the quote is incomplete.
- 4.3-C19 Vulnerability classification [VERIFIED]: CWE is a weakness-type taxonomy, so the support is real. Scope note: some SY0-701 materials also use 'classification' for severity/CVSS grouping. The lesson's type-based reading is defensible.
- 4.9-C02 Application logs [VERIFIED]: SP 800-92 Section 2.1.3 supports application-written records, requests/responses and authentication. 'Configuration changes and errors' fall under its 'significant operational actions' list, which was not quoted.
- 4.4-C13 Benchmarks [VERIFIED]: CIS landing page quote supports 'prescriptive configuration recommendations'; the STIG fragment from SP 800-70r4 is thin but adequate.
- 4.7-C02 Resource provisioning [PARTIALLY VERIFIED]: PARTIAL is right. Record note: the 'tried' entry says glossary infrastructure_as_code returned HTTP 404; on re-fetch it is HTTP 200 with acronym-only content (IaC; SP 800-204C, SP 800-215) and no definition text. Status unaffected.
- 4.6-C36 Privileged access management tools [UNVERIFIED]: UNVERIFIED is right. Record note: glossary privileged_access_management is HTTP 200 on re-fetch (acronym PAM, source SP 1800-24B) with no definition, not HTTP 404 as recorded.
- 2.5-C11 ACL [PARTIALLY VERIFIED]: PARTIAL is right. The note cites SP 800-41r1 'deny by default' without recording that quote.
- 2.5-C13 Hardening encryption [UNVERIFIED]: UNVERIFIED is right. Scope ambiguity: SY0-701 2.5 'Hardening techniques: Encryption' may also mean encrypting endpoint data (e.g. FDE), not only strong-cipher configuration. Flag for the reconciliation pass.

## Per-record verdicts

| File | Concept | Name | Verifier status | Re-check | Recommended | Definition accurate | Reason |
|---|---|---|---|---|---|---|---|
| d1 | 1.2-C15 | Implicit trust zones | VERIFIED | AGREE | VERIFIED | yes | Quote matches SP 800-207 Section 2 verbatim in substance. |
| d1 | 1.2-C02 | Integrity | VERIFIED | AGREE | VERIFIED | yes | FIPS 200 text matches; the 'in short' gloss is a faithful restatement. |
| d1 | 1.4-C12 | Asymmetric encryption | VERIFIED | AGREE (caveat) | VERIFIED | yes | The recorded quote is cut short ('...to exchange data'), but the same FIPS 204 entry continues '- one to encrypt or digitally sign the data and one to decrypt the data or verify the digital signature' (re-fetched). The source supports the status; the quote should be extended. |
| d1 | 1.2-C28 | Physical security sensors | VERIFIED | AGREE | VERIFIED | yes | SP 800-53r5 PE-6(1) discussion lists motion/contact sensors that trigger alarms. |
| d1 | 1.4-C23 | Hashing | VERIFIED | AGREE | VERIFIED | yes | Both glossary entries state the substance (arbitrary length to fixed length; collision resistance). Preimage resistance sits in the same FIPS 186-5 entry. |
| d1 | 1.2-C07 | Accounting | VERIFIED | AGREE (caveat) | VERIFIED | yes | Indirect support: RFC 2866 is the AAA accounting protocol, and its attribute names (Acct-Session-Time, packet counts) back 'how long/resources used'. The accountability entry backs traceability. No source defines 'accounting' outright; VERIFIED is defensible but weak. |
| d1 | 1.4-C03 | Key escrow | VERIFIED | AGREE | VERIFIED | yes | CNSSI and RFC 4949 entries match. |
| d1 | 1.3-C09 | Allow lists and deny lists | VERIFIED | AGREE | VERIFIED | yes | Allowlist entry plus SP 800-53 CM-7(4)/(5) back both halves; the blacklist quote is a fragment, but the other quotes carry the claim. |
| d1 | 1.4-C43 | Certificates | VERIFIED | AGREE | VERIFIED | yes | FIPS 186-5 entry and RFC 5280 match. |
| d1 | 1.1-C02 | Operational controls | VERIFIED | AGREE | VERIFIED | yes | FIPS 200 wording. |
| d1 | 1.4-C07 | Volume encryption | VERIFIED | AGREE | VERIFIED | yes | SP 800-111 Section 3.1.2 matches. |
| d1 | 1.2-C05 | Authentication | VERIFIED | AGREE | VERIFIED | yes | FIPS 200 wording. |
| d1 | 1.2-C17 | Subject/system | VERIFIED | AGREE | VERIFIED | yes | Both quoted phrases are exact in SP 800-207. |
| d1 | 1.4-C40 | Public key infrastructure (PKI) | VERIFIED | AGREE | VERIFIED | yes | FIPS 186-5 / CNSSI entries match. |
| d1 | 1.4-C28 | Open public ledger | VERIFIED | AGREE (caveat) | VERIFIED | yes | 'Independently verify' is not in the recorded quotes, but NISTIR 8202 Section 1 says participants can 'independently verify the validity of the transactions' (re-fetched). Status holds; the quote is incomplete. |
| d1 | 1.4-C34 | Root of trust | VERIFIED | AGREE | VERIFIED | yes | NISTIR 8320, SP 800-152 and SP 800-172r3 entries match. |
| d1 | 1.2-C11 | Control plane | VERIFIED | AGREE | VERIFIED | yes | SP 800-207 Section 3 matches. |
| d1 | 1.2-C37 | Physical security | VERIFIED | DISAGREE | PARTIALLY VERIFIED | yes | RFC 4949 defines physical security as 'tangible means of preventing unauthorized physical access to a system'. The lesson goes further ('protecting facilities, equipment and people ... theft and damage'). Protecting people and preventing damage are not stated in the inspected source. The same verifier marked 1.1-C04 Physical controls PARTIALLY VERIFIED for exactly this reason ('Protect people is not stated'), so the two records are inconsistent. The definition itself is accurate; the evidence supports only PARTIALLY VERIFIED. |
| d1 | 1.2-C33 | Honeypot | VERIFIED | AGREE | VERIFIED | yes | CNSSI/RFC 4949 entry matches. |
| d1 | 1.4-C24 | Salting | VERIFIED | AGREE | VERIFIED | yes | SP 800-63-4 entry matches. |
| d1 | 1.3-C18 | Version control | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: 'when and why' and comparison are not stated. |
| d1 | 1.4-C09 | Record encryption | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: only vendor-specific evidence. |
| d1 | 1.4-C06 | File encryption | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. SP 800-111 Section 3.2 says copy/move protection depends on the product, which supports the optional clarification. |
| d1 | 1.2-C13 | Threat scope reduction | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: CompTIA term; the underlying idea is in SP 800-207. |
| d1 | 1.3-C05 | Test results | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d1 | 1.3-C06 | Backout plan | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d1 | 1.2-C34 | Honeynet | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: SC-26 names honeynets as decoys but does not define them. |
| d1 | 1.3-C17 | Updating policies and procedures | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d1 | 1.4-C05 | Partition encryption | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: inferred from definitions, not stated. |
| d1 | 1.1-C04 | Physical controls | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d1 | 1.4-C17 | Hardware Security Module | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: core matches SP 1800-16B; the extra claims are not stated. |
| d1 | 1.2-C12 | Adaptive identity | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: CompTIA term; SP 800-207 tenet 4 supports the concept. |
| d1 | 1.2-C21 | Bollards | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d1 | 1.4-C08 | Database encryption | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: vendor evidence only. |
| d1 | 1.3-C13 | Application restart | UNVERIFIED | AGREE | UNVERIFIED | yes | No source cited. Operational description, accurate in my judgment, not source-verified. |
| d1 | 1.1-C10 | Directive controls | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 confirmed on re-fetch. Definition matches common CompTIA usage, not source-verified. |
| d1 | 1.2-C32 | Ultrasonic sensors | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 confirmed. Technically accurate description, not source-verified. |
| d1 | 1.2-C27 | Lighting | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 confirmed. |
| d1 | 1.4-C42 | Obfuscation | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 confirmed. |
| d1 | 1.3-C02 | Ownership | UNVERIFIED | AGREE | UNVERIFIED | yes | No source cited; status right. |
| d4 | 4.6-C13 | Role-based | VERIFIED | AGREE | VERIFIED | yes | SP 800-95 entry matches. |
| d4 | 4.3-C19 | Vulnerability classification | VERIFIED | AGREE (caveat) | VERIFIED | yes | CWE is a weakness-type taxonomy, so the support is real. Scope note: some SY0-701 materials also use 'classification' for severity/CVSS grouping. The lesson's type-based reading is defensible. |
| d4 | 4.6-C11 | Mandatory | VERIFIED | AGREE | VERIFIED | yes | SP 800-192 entry matches; the same page's SP 800-44 entry covers labels/clearances (re-fetched). |
| d4 | 4.3-C12 | System/process audit | VERIFIED | AGREE | VERIFIED | yes | ISO 27000 / security audit entries back it. |
| d4 | 4.6-C26 | Complexity | VERIFIED | AGREE | VERIFIED | yes | SP 800-63B-4 Section 3.1.1.2 SHALL NOT quote matches. |
| d4 | 4.3-C24 | Patching | VERIFIED | AGREE | VERIFIED | yes | SP 800-40r4 abstract and CNSSI patch entry match. |
| d4 | 4.5-C14 | Group Policy | VERIFIED | AGREE | VERIFIED | yes | Microsoft Learn text matches (vendor-specific, which is right for this term). |
| d4 | 4.9-C07 | Metadata | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d4 | 4.2-C06 | Sanitization | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d4 | 4.1-C32 | Sandboxing | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d4 | 4.3-C14 | False positive | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d4 | 4.8-C06 | Recovery | VERIFIED | AGREE | VERIFIED | yes | Re-fetched SP 800-61r2 Section 3.3.4 also says 'restoring systems from clean backups' and 'Higher levels of system logging or network monitoring', covering the rest of the definition. |
| d4 | 4.9-C02 | Application logs | VERIFIED | AGREE (caveat) | VERIFIED | yes | SP 800-92 Section 2.1.3 supports application-written records, requests/responses and authentication. 'Configuration changes and errors' fall under its 'significant operational actions' list, which was not quoted. |
| d4 | 4.4-C13 | Benchmarks | VERIFIED | AGREE (caveat) | VERIFIED | yes | CIS landing page quote supports 'prescriptive configuration recommendations'; the STIG fragment from SP 800-70r4 is thin but adequate. |
| d4 | 4.5-C25 | DLP | VERIFIED | AGREE | VERIFIED | yes | CNSSI entry matches. |
| d4 | 4.4-C17 | DLP | VERIFIED | AGREE | VERIFIED | yes | CNSSI entry matches, including content inspection. |
| d4 | 4.4-C14 | Agents/agentless | VERIFIED | AGREE | VERIFIED | yes | SP 800-92 Section 3.4 matches both modes. |
| d4 | 4.5-C03 | Access lists | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d4 | 4.3-C15 | False negative | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d4 | 4.8-C14 | Chain of custody | VERIFIED | AGREE | VERIFIED | yes | Verbatim SP 800-72. |
| d4 | 4.7-C02 | Resource provisioning | PARTIALLY VERIFIED | AGREE (caveat) | PARTIALLY VERIFIED | yes | PARTIAL is right. Record note: the 'tried' entry says glossary infrastructure_as_code returned HTTP 404; on re-fetch it is HTTP 200 with acronym-only content (IaC; SP 800-204C, SP 800-215) and no definition text. Status unaffected. |
| d4 | 4.9-C06 | Network logs | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.6-C25 | Length | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: 'most important' vs 'a primary factor'; the optional wording fix is justified. |
| d4 | 4.5-C31 | Web filter | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.6-C34 | Ephemeral credentials | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: an ephemeral key is narrower than ephemeral credentials. |
| d4 | 4.1-C10 | Servers | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.9-C09 | Automated reports | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.7-C01 | User provisioning | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.3-C13 | Confirmation | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.2-C04 | Inventory | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.3-C32 | Reporting | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.1-C02 | Establish baseline | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.1-C17 | MDM | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.3-C22 | Industry/organizational impact | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d4 | 4.1-C20 | CYOD | CONTRADICTED | AGREE | CONTRADICTED | no | The SP 800-124r2 Section 5.1.3.3 quote is exact and contradicts 'organization usually buys'. This is a source disagreement already adjudicated (conflicts/cyod.md); the proposed correction is appropriate. |
| d4 | 4.1-C15 | Site surveys | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 confirmed; status right. |
| d4 | 4.1-C08 | Routers | UNVERIFIED | AGREE | UNVERIFIED | yes | No source inspected; status right. A router-hardening primary source (e.g. NSA/CISA network infrastructure guidance) could probably upgrade this. |
| d4 | 4.6-C36 | Privileged access management tools | UNVERIFIED | AGREE (caveat) | UNVERIFIED | yes | UNVERIFIED is right. Record note: glossary privileged_access_management is HTTP 200 on re-fetch (acronym PAM, source SP 1800-24B) with no definition, not HTTP 404 as recorded. |
| d4 | 4.1-C16 | Heat maps | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 confirmed. |
| d4 | 4.1-C09 | Cloud infrastructure | UNVERIFIED | AGREE | UNVERIFIED | yes | No source inspected; status right. |
| d2 | 2.4-C26 | Directory traversal | VERIFIED | AGREE | VERIFIED | yes | CWE-22 description matches. |
| d2 | 2.2-C19 | Phishing | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d2 | 2.3-C04 | Time-of-check | VERIFIED | AGREE | VERIFIED | yes | CWE-367 matches. |
| d2 | 2.1-C04 | Insider threat | VERIFIED | AGREE | VERIFIED | yes | Matches; the lesson rightly says the definition 'begins' this way. |
| d2 | 2.3-C22 | Side loading | VERIFIED | AGREE | VERIFIED | yes | SP 800-124r2 Section 3 matches. |
| d2 | 2.4-C39 | Published/documented | VERIFIED | DISAGREE | PARTIALLY VERIFIED | ambiguous | The only quote is the generic IoC definition (SP 800-61r3/800-150). It says nothing about 'published/documented' indicators, so the keyword match does not verify the definition's substance. There is also an interpretation ambiguity. The lesson reads the SY0-701 2.4 indicator 'Published/documented' as published IoC feeds (IPs, hashes). Another reading is that the attack, breach or stolen data has itself been publicly published or documented, which is the evidence of malicious activity. No inspected primary source settles this. It needs the source-conflict reconciliation process, not a correction. |
| d2 | 2.4-C23 | Application replay | VERIFIED | AGREE | VERIFIED | yes | RFC 4949 and CWE-294 match. |
| d2 | 2.4-C13 | DDoS | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d2 | 2.4-C25 | Forgery | VERIFIED | AGREE | VERIFIED | yes | CWE-352/918 and SP 800-63-4 match. |
| d2 | 2.3-C09 | SQL injection | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d2 | 2.3-C15 | Resource reuse | VERIFIED | AGREE | VERIFIED | yes | CNSSI object reuse and CWE-226 match. |
| d2 | 2.3-C17 | Hardware provider | VERIFIED | AGREE | VERIFIED | yes | ATT&CK T1195.003 matches. |
| d2 | 2.5-C03 | Application allow list | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d2 | 2.2-C17 | Vendors | VERIFIED | AGREE | VERIFIED | yes | Matches. |
| d2 | 2.5-C16 | HIPS | VERIFIED | AGREE | VERIFIED | yes | SP 800-94 matches. |
| d2 | 2.4-C16 | DNS attacks | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.5-C06 | Encryption | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right (conservative; core verified). |
| d2 | 2.2-C05 | File-based | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.4-C36 | Resource consumption | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.5-C04 | Isolation | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.5-C11 | ACL | PARTIALLY VERIFIED | AGREE (caveat) | PARTIALLY VERIFIED | yes | PARTIAL is right. The note cites SP 800-41r1 'deny by default' without recording that quote. |
| d2 | 2.2-C18 | Suppliers | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right: the CompTIA vendor/supplier split is narrower than ISO 15288. |
| d2 | 2.1-C07 | Internal/external | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.5-C07 | Monitoring | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.4-C01 | Ransomware | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.4-C24 | Privilege escalation | PARTIALLY VERIFIED | AGREE | PARTIALLY VERIFIED | yes | PARTIAL is right. |
| d2 | 2.4-C37 | Resource inaccessibility | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; status right. |
| d2 | 2.5-C13 | Hardening encryption | UNVERIFIED | AGREE (caveat) | UNVERIFIED | ambiguous | UNVERIFIED is right. Scope ambiguity: SY0-701 2.5 'Hardening techniques: Encryption' may also mean encrypting endpoint data (e.g. FDE), not only strong-cipher configuration. Flag for the reconciliation pass. |
| d2 | 2.2-C12 | Wired | UNVERIFIED | AGREE | UNVERIFIED | yes | No source; status right. |
| d2 | 2.1-C18 | Disruption/chaos | UNVERIFIED | AGREE | UNVERIFIED | yes | Glossary 404 noted; status right. |

## Limitations

- Sample of 110 of 457 records; error-rate estimates are per stratum with small n.
- Judgements on UNVERIFIED records cover status correctness only; accuracy assessments there are the re-checker's domain judgement, not source verification.
- AI review, not SME verification; agreement with the verifier is not verification.
- No curriculum, question or learner files were read for editing or modified. Only `independent-recheck.json` and `.md` were written.
