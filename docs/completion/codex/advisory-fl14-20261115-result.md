Snapshot: **`snap-advfl14-20261115`**. Independent AI advisory review; not a formal mastery cycle or human verification.

Reviewed all **261 rewritten explanations, 10 added worked examples, and 186 exercise items**, including all 60 new EX03 items. No files were modified; `data/user/` was not read; the lesson-application tool was not executed or imported.

All **1,876 manifest-listed files** matched their hashes. The snapshot contains no `.git` directory, so the requested comparison with git HEAD could not be performed. Initial `sha256_before` records match the earlier S4 manifest, but hashes cannot establish that every previously taught detail survived.

Lesson filenames below refer to `src/security_plus_engine/data/curriculum/`.

**ADVFL14-01 — medium — OPEN: Public-cloud purchasing model presented as the definition of cloud**

Location: `objective_3_1.json:46,138`; 3.1-C01 and C05.

Exact text: “Cloud computing means renting computing resources … from a provider” and “On-premises is the opposite end of the scale from cloud”.

Cloud is an operating model; on-premises describes location. An organization can operate its own private cloud on premises. [NIST SP 800-145, deployment models](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf).

Proposed wording: “Cloud computing provides on-demand network access to pooled, configurable computing resources. Public cloud is supplied by a provider; private cloud can be operated by the organization on or off premises. On-premises describes where infrastructure runs and does not exclude cloud computing.”

**ADVFL14-02 — medium — OPEN: Centralization and decentralization given unconditional failure properties**

Location: `objective_3_1.json:160`; 3.1-C06.

Exact text: “that single place becomes a single point of failure” and “A decentralized design spreads control … so no single failure stops everything”.

Centralized services can be replicated; decentralized systems can retain common dependencies. NIST explicitly discusses redundancy for centralized authentication. [NIST SP 800-82 Rev. 2, §5.15](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-82r2.pdf).

Proposed wording: “Centralization concentrates control and can create a common failure point unless redundancy is provided. Decentralization can reduce some shared failures, but resilience still depends on shared services, networks and other dependencies.”

**ADVFL14-03 — medium — OPEN: RTOS alone presented as guaranteeing application deadlines**

Location: `objective_3_1.json:276`; 3.1-C11.

Exact text: “A real-time operating system (RTOS) guarantees that tasks finish within strict, predictable time limits.”

An RTOS supplies predictable scheduling mechanisms. Deadline guarantees require a correctly designed and analyzed application, workload and hardware configuration. [IEEE, Real-time systems](https://technav.ieee.org/area/real-time-systems/).

Proposed wording: “An RTOS provides predictable scheduling and response behavior so a properly designed system can meet specified deadlines. Meeting those deadlines also depends on the application, workload and available hardware.”

**ADVFL14-04 — medium — OPEN: Air-gap exercise does not exclude wireless connectivity**

Location: `objective_3_1.json:431,1055,1073`; 3.1-C18 and 3.1-EX03 items 4 and 6.

Exact item 4: “A safety controller must have no network cable to anything outside its room.” Its sole accepted answer is air-gapped. The absence of a cable does not exclude Wi-Fi or another automated connection.

Item 6 accepts air-gapped from separate switches, routers and cabling, without establishing the absence of other connections. C18 also describes crossing an air gap “through rarely used wireless interfaces”; an enabled external wireless connection defeats the stated isolation. [RFC 4949, “air gap”](https://www.rfc-editor.org/rfc/rfc4949.txt).

Proposed fixes:

- Item 4: “A safety controller must have no wired or wireless network connection to external networks; transfers require controlled, manual media handling.”
- Item 6: retain only physical isolation as accepted, or explicitly add the absence of external wired and wireless connections.
- C18: “An overlooked or enabled wireless interface can defeat an intended air gap.”

**ADVFL14-05 — medium — OPEN: Out-of-band prevention incorrectly ruled out**

Location: `objective_3_2.json:159,225,247,313,796`; C06, C09, C10, C13 and added worked example.

Exact text includes “only an active, inline device can block an attack”, “an IDS never disrupts traffic”, and “The IPS must be inline to block attacks”.

Inline placement enables direct packet dropping, but out-of-band sensors can initiate TCP resets or instruct firewalls and switches to block or quarantine traffic. [NIST SP 800-94, §4.3.3](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-94.pdf).

Proposed wording: “Inline placement allows a device to inspect and drop packets before forwarding them. A tap or monitor sensor cannot directly remove packets from the observed link, but some products can initiate responses through resets or other security devices.”

For the worked example: “For this appliance to drop malicious packets directly before delivery, deploy it inline.”

**ADVFL14-06 — medium — OPEN: IPsec tunnel mode incorrectly implies encryption**

Location: `objective_3_2.json:613`; 3.2-C26.

Exact text: “In tunnel mode the whole original packet is encrypted and wrapped in a new one”.

Tunnel mode specifies encapsulation. AH provides no encryption, and ESP can provide integrity without encryption. [RFC 4301](https://www.rfc-editor.org/rfc/rfc4301), [RFC 4303, §2](https://www.rfc-editor.org/rfc/rfc4303.txt).

Proposed wording: “Tunnel mode encapsulates the original IP packet inside a new IP packet. When ESP encryption is selected, it encrypts the encapsulated packet. AH and integrity-only ESP do not provide confidentiality.”

**ADVFL14-07 — medium — OPEN: Secure enclaves confused with computation on ciphertext**

Location: `objective_3_3.json:359`; 3.3-C15.

Exact text: “secure enclaves, which keep data encrypted and isolated even while it is being processed”.

Enclaves restrict access to plaintext processing; they do not generally perform computations directly on ciphertext. Intel’s explanation explicitly distinguishes decrypted processing inside the CPU boundary from encrypted external memory. [Intel, Introduction to Confidential Computing, p.2](https://www.intel.com/content/dam/www/public/us/en/documents/solution-briefs/intro-to-confidential-computing-solution-brief.pdf).

Proposed wording: “Secure enclaves isolate code and data from software outside a protected execution boundary. Data is normally decrypted for processing inside that boundary; some implementations encrypt enclave data in external memory.”

**ADVFL14-08 — medium — OPEN: One tokenization implementation presented as universal**

Location: `objective_3_3.json:516`; 3.3-C22.

Exact text: “The real value is stored in a secure tokenization system” and “a token is not mathematically derived from the original, so there is no key that can decrypt it”.

These describe vault-based, non-cryptographic tokenization. PCI SSC also recognizes reversible cryptographic tokens, potentially without stored PANs. [PCI SSC Tokenization Product Security Guidelines, pp.7–8](https://www.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf).

Proposed wording: “Tokenization replaces sensitive data with a substitute. In vault-based tokenization, an authorized service maps tokens to stored originals. Other implementations generate cryptographic tokens. Security and scope reduction depend on the implementation, access controls and permitted token uses.”

**ADVFL14-09 — medium — OPEN: Segmentation incorrectly limits compliance scope to data-holding systems**

Location: `objective_3_3.json:560`; 3.3-C24.

Exact text: “only the segment holding regulated data must meet the strictest rules”.

Connected systems, shared security services and systems capable of affecting the protected environment can remain in scope. Segmentation controls themselves require assessment. [PCI SSC Scoping and Segmentation Guidance](https://listings.pcisecuritystandards.org/documents/Guidance-PCI-DSS-Scoping-and-Segmentation_v1_1.pdf).

Proposed wording: “Effective, tested segmentation can reduce assessment scope. Systems holding regulated data, connected systems, security-impacting services and segmentation controls may remain subject to applicable requirements.”

**ADVFL14-10 — medium — OPEN: Preserved exercise incorrectly makes a payment standard a legal mandate**

Location: `objective_3_3.json:698`; 3.3-EX01 item 1.

Exact text: “Cardholder data whose handling a payment standard legally requires.” Explanation: “Legally governed handling marks it as regulated data.”

PCI DSS requirements commonly arise through payment-brand and acquiring relationships; a payment standard does not itself establish a statutory duty. This also conflicts with the rewritten C01’s recognition of binding industry rules. [PCI SSC compliance-enforcement explanation](https://www.pcisecuritystandards.org/faqs/1004/).

Proposed prompt: “Cardholder data whose handling is governed by binding payment-industry requirements.”

Proposed explanation: “Data governed by applicable law, regulation or binding industry requirements is regulated data.”

The existing C01 key remains defensible after correction.

**ADVFL14-11 — medium — OPEN: Offsite location presented as protection against network-spread ransomware**

Location: `objective_3_4.json:385`; 3.4-C16.

Exact text: offsite copies “survive a disaster … such as … ransomware spreading through the local network”.

Reachable offsite backups can be encrypted or deleted through compromised connections and credentials. Geographic separation and ransomware isolation address different failures. [CISA StopRansomware Guide](https://www.cisa.gov/sites/default/files/2025-03/StopRansomware-Guide%20508.pdf).

Proposed wording: “Offsite copies protect against loss of the primary location. Ransomware resilience additionally requires protected backup access and offline or suitably immutable copies; location alone is insufficient.”

**ADVFL14-12 — medium — OPEN: National requirements said to apply to every organization**

Location: `objective_5_1.json:482`; 5.1-C21.

Exact text: “They usually carry significant penalties and apply to every organization operating in that country.”

National jurisdiction does not mean universal applicability. Requirements can depend on sector, activities, thresholds or covered-entity status. HIPAA is a direct counterexample. [HHS, Covered Entities and Business Associates](https://www.hhs.gov/hipaa/for-professionals/covered-entities/index.html).

Proposed wording: “National requirements operate at country level. Their applicability depends on the particular law, including its sector, activity and entity criteria; they do not necessarily apply to every organization.”

**ADVFL14-13 — medium — OPEN: Geographic location and European identity used as insufficient legal-scope tests**

Location: `objective_3_3.json:403`, 3.3-C17; `objective_5_4.json:582–583`, added worked example.

Exact text: “location decides which laws apply”. The worked example supplies “A European customer of a US-based online shop”, then assumes the shop offers goods to people in the EU.

Storage location is one jurisdictional factor. European nationality or an incidental European customer does not establish GDPR targeting. GDPR Article 3 distinguishes establishment, relevant offering of goods/services, and monitoring behavior in the Union. [GDPR Article 3 and recital 23](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/), [EDPB territorial-scope guidelines](https://www.edpb.europa.eu/documents/guideline/guidelines-32018-on-the-territorial-scope-of-the-gdpr-article-3-version-adopted_en).

Proposed C17 wording: “Location can affect applicable law, but obligations can also depend on the organization’s establishment, activities and people it targets.”

Proposed scenario opening: “A US shop advertises and sells to customers in France. A customer located in France requests erasure.”

**ADVFL14-14 — medium — OPEN: Near-zero RPO incorrectly requires synchronous replication**

Location: `objective_5_2.json:715`; 5.2-C31.

Exact text: “a near-zero RPO needs synchronous replication”.

Asynchronous replication can achieve very small, nonzero recovery points. Synchronous replication is associated with zero loss of acknowledged writes within its failure assumptions. [IBM FlashSystem guidance, chapter 6](https://www.redbooks.ibm.com/redbooks/pdfs/sg248448.pdf).

Proposed wording: “A zero-data-loss target commonly requires synchronous replication. A small but nonzero RPO may be met by sufficiently frequent asynchronous replication; verify achievable lag against the required target.”

**ADVFL14-15 — medium — OPEN: MOU/MOA explanation overstates legal effect and leaves an ambiguous exercise**

Location: `objective_5_3.json:228,250,564`; C09, C10 and 5.3-EX01 item 3.

Exact text: an MOA “is more specific and binding”; an MOU “is not a contract with enforceable obligations”. Item 3 asks only for “A more formal, committing record of each party’s duties”, accepting MOA alone.

Legal effect depends on wording, intent and applicable law, as the module’s own caveat acknowledges. The item also lacks a memorandum or cooperation-specific discriminator from an MSA. [UK government agreement guidance](https://www.gov.uk/government/publications/knowledge-asset-management-kam-hub/kam-guide-ip-in-agreements), [US State Department guidance](https://2009-2017.state.gov/s/l/treaty/guidance/index.htm).

Proposed wording: “An MOU commonly records broad intent; an MOA commonly records more specific cooperative commitments. Neither title alone determines enforceability.”

Proposed item: “Compared with their earlier broad statement of intent, two agencies document a specific cooperative project’s roles and responsibilities in a memorandum.”

**ADVFL14-16 — medium — OPEN: Erasure example omits necessary grounds and leaves the retention exception unsupported**

Location: `objective_5_4.json:447,582–583`; C19 and added worked example.

Exact text includes “when they withdraw the consent it was based on” and “lawfully keeping the invoices that tax law requires”.

Withdrawal triggers Article 17(1)(b) only where no other legal ground remains. The example also needs an applicable erasure ground and an identified retention basis. In this US-shop scenario, unspecified “tax law” does not establish the Union/Member-State-law exception in Article 17(3)(b). [GDPR Article 17](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/), [IMY decision explaining the retention exception](https://www.edpb.europa.eu/system/files/2025-08/se-2025-04-decision-public_0.pdf).

Proposed wording: “Erasure can apply when consent is withdrawn and no other legal ground remains. Verify the applicable grounds and exceptions before deleting or retaining records.”

For the example, explicitly state that the newsletter consent is withdrawn, the other data is no longer necessary, and specified invoice data must be retained under applicable Member State tax law. Retain only that necessary data for the required period.

**ADVFL14-17 — medium — OPEN: All SOC 2 reports implied to address operating effectiveness**

Location: `objective_5_5.json:48`; 5.5-C01.

Exact text: “an attestation report, such as a SOC 2 report, giving an opinion on whether the controls are designed and operating as described”.

A Type 1 SOC 2 report addresses description and design at a point in time; Type 2 additionally addresses operating effectiveness over a period. [AICPA comparison supplied to the US Department of Labor, p.6](https://www.dol.gov/sites/dolgov/files/EBSA/about-ebsa/about-us/erisa-advisory-council/soc-1-2-cybersecurity-examinations.pdf).

Proposed wording: “A SOC 2 Type 1 report addresses the system description and control design at a specified date. A Type 2 report additionally addresses operating effectiveness over a specified period.”

**ADVFL14-18 — medium — OPEN: Examination incorrectly distinguished by mandatory regulator control**

Location: `objective_5_5.json:159`; 5.5-C06.

Exact text: “They differ from an audit the organization commissions itself, because the organization does not choose the examiner or the scope.”

That describes regulatory examinations, not examinations generally. Organizations also commission examination-level attestation engagements, including SOC 2. [AICPA comparison of examination engagements](https://www.dol.gov/sites/dolgov/files/EBSA/about-ebsa/about-us/erisa-advisory-council/soc-1-2-cybersecurity-examinations.pdf).

Proposed wording: “In a regulatory examination, the regulator determines the examiner and scope. ‘Examination’ is also used for commissioned assurance engagements, so the term alone does not establish who selects them.”

**ADVFL14-19 — low — OPEN: Unsupported majority claims**

Location: `objective_3_1.json:46`, C01; `objective_5_6.json:292`, C12.

Exact text: “Most cloud breaches come from the customer side” and verification/reporting habits “defeat most of these tricks”.

Neither statement has a bounded population, measurement period or supporting evidence in the modules. P-14 requires uncertainties to be disclosed rather than asserted as established facts. The relevant authoritative guidance supports shared responsibilities and layered awareness programs, not these universal majority claims. [NIST SP 800-145](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf), [NIST SP 800-50 Rev. 1](https://csrc.nist.gov/pubs/sp/800/50/r1/final).

Proposed replacements: “Customer misconfiguration and compromised credentials are important cloud risks.” / “These habits reduce social-engineering risk and complement technical controls.”

**ADVFL14-20 — low — OPEN: Phishing-rate trends presented as sufficient evidence of effectiveness**

Location: `objective_5_6.json:382`; 5.6-C16.

Exact text: “These trends show whether the program is effective”.

Changing lure difficulty, audience or reporting conditions can change rates independently of learning. NIST specifically cautions against interpreting click rates without difficulty context. [NIST Phish Scale User Guide](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2276.pdf).

Proposed wording: “These trends help evaluate the program when interpreted alongside lure difficulty, audience, reporting conditions and other evidence. Falling click rates alone do not establish improved awareness.”

**ADVFL14-21 — medium — OPEN: Application can leave changed lessons without the promised record**

Location: `tools/apply_lesson_depth.py:122–133`; `tests/test_fl14_lessons.py`, all-or-nothing tool test.

Each lesson is replaced before the record is read and written. A later replacement failure, malformed existing record or record-write failure leaves earlier changes installed without complete recording. The test covers validation failure before writes, not commit failure. Atomic `os.replace` applies to one replacement, not the batch and ledger. [Python `os.replace` contract](https://docs.python.org/3/library/os.html#os.replace).

Proposed fix: validate the existing record before mutation; prepare all outputs and hashes; use a recoverable transaction/journal covering lessons and record; commit the record atomically; recover or roll back interrupted commits. Add failure-injection checks for a later replacement and record commit. Freeze staged bytes and hashes during planning instead of rereading them after replacement.

This finding is from static inspection; the prohibited tool was not run.

**ADVFL14-22 — medium — OPEN: Duplicate objectives in one batch can discard changes and corrupt hash continuity**

Location: `tools/apply_lesson_depth.py:108–128`.

Every plan loads its original module before any writes occur. Two valid staged inputs targeting the same objective therefore both build from the same original. The second replacement discards the first addition, while both record rows claim the same `sha256_before`.

Proposed fix: reject duplicate objective IDs and duplicate resolved target paths before building or writing any plan. If sequential revisions are intentionally supported, build each subsequent revision from the preceding planned result and record the resulting hash chain. This follows the tool’s own append-preservation and before/after-recording contract.

The installed records inspected do not demonstrate this failure; it is a reachable application defect identified statically.

The per-objective verdicts are:

| Objective | Verdict | Open findings |
|---|---|---|
| 3.1 | REVISE | 01–04, 19 |
| 3.2 | REVISE | 05–06 |
| 3.3 | REVISE | 07–10, 13 |
| 3.4 | REVISE | 11 |
| 5.1 | REVISE | 12 |
| 5.2 | REVISE | 14 |
| 5.3 | REVISE | 15 |
| 5.4 | REVISE | 13, 16 |
| 5.5 | REVISE | 17–18 |
| 5.6 | REVISE | 19–20 |

The per-area verdicts are:

| Area | Verdict | Evidence |
|---|---|---|
| 1. Factual accuracy | **REVISE** | Findings above. All supplied 5.2 arithmetic checks correctly: 200,000 × .25 = 50,000; × .5 = 25,000; 120,000 × .4 = 48,000; × 2 = 96,000; halving ARO saves 48,000 annually, exceeding 30,000 cost. |
| 2. Exercise correctness | **REVISE** | Air-gap under-specification, preserved PCI legal error, and under-specified MOA item. Other inspected keys and rationales are defensible. |
| 3. Beginner suitability | **ACCEPT depth** | Explanations now teach what/how/why and relationships at comparable depth to Domains 1/2/4. Median lengths are 77.5–98 words; minimum 67. No additional material depth gap identified. Factual acceptance remains blocked above. |
| 4. Official coverage/preservation | **ACCEPT current coverage; historical preservation NOT VERIFIED** | All 290 Domain 3/5 hierarchy rows match the transcription and mapping; structural validation passes. Official scope checked against [CompTIA v5.0](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf). SAN teaching is present. Original explanations unavailable without git HEAD. |
| 5. Honest labelling | **ACCEPT** | All ten modules are `agent_draft`, `independently_verified=false`, with FL-14 self-review and caveat. UI says agent-written/not independently reviewed. Keep draft status pending correction and recorded follow-up review. |
| 6. Student interface/preservation | **ACCEPT within inspected scope** | In-memory rendering passed for all 28 modules with answer fields guarded and inputs/writes unavailable. Prompts and choices render; deferred feedback is explicit. Corrected note names reliable practice pages. Scanner source hashes match S4; scanner/source-guard checks passed. Selection, mastery, remediation and question-bank files match S4. Fresh browser/accessibility testing was not run. |
| 7. Tooling/tests/reports | **REVISE** | Findings 21–22. Content-status and acronym reports reproduce exactly in memory. All 541 recorded baseline file hashes match. Existing browser log records 35 passing tests; full suites were not rerun because they write temporary files. |

**Summary count: critical 0 · high 0 · medium 20 · low 2 · total OPEN 22.**

**Overall verdict: FAIL**