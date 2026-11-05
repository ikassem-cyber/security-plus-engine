# Phase 2 source review

All 28 objective maps are populated. The agent compared the topic crosswalk against the official objective body. This is source alignment review, not independent human/SME verification, an official CompTIA endorsement, or proof of exhaustive exam coverage.

## Authority and provenance

[CompTIA Security+ SY0-701 Exam Objectives, Version 5.0](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf), copyright 2023, retrieved 2026-11-05. PDF pages below use one-based numbering. Downloaded PDF SHA-256:

`64e5a75df0e6105c724990476b678cf63533d241261538f53d99d2cc73690eba`

The PDF was downloaded to `/tmp` for review; it is not redistributed here. The version and checksum identify the reviewed artifact, without assuming this is the latest revision. The machine-readable crosswalk records normalized study-topic labels and concept IDs, including component topics within grouped bullets. Names may be expanded or paraphrased. Group comparisons (such as load balancing versus clustering) may share one concept. Heading categories provide context rather than requiring one concept per heading.

`provenance.alignment=source_checked` means the concept topic was compared with this source. It does not certify every keyword example. `supplemental` identifies useful material not explicitly listed as its own topic. `content_origin` records generated or existing generated/audited content; `independently_verified=false` remains explicit for every concept. Relationships and question-type suggestions are generated. Additional reviewed relationship rationales live in `relationship_notes`; empty lists are allowed. Question types describe potential learning formats, not implemented quiz modes.

## Objective inventory

| Objective | PDF page | Concepts | Reviewed topic entries |
|---|---:|---:|---:|
| 1.1 | 4 | 10 | 10 |
| 1.2 | 4 | 36 | 41 |
| 1.3 | 5 | 18 | 18 |
| 1.4 | 5 | 39 | 36 |
| 2.1 | 6 | 19 | 19 |
| 2.2 | 6 | 28 | 28 |
| 2.3 | 7 | 23 | 23 |
| 2.4 | 7 | 40 | 40 |
| 2.5 | 7 | 19 | 19 |
| 3.1 | 8 | 32 | 32 |
| 3.2 | 8 | 29 | 29 |
| 3.3 | 9 | 25 | 25 |
| 3.4 | 9 | 24 | 24 |
| 4.1 | 10 | 33 | 32 |
| 4.2 | 10 | 9 | 9 |
| 4.3 | 11 | 32 | 32 |
| 4.4 | 11 | 20 | 20 |
| 4.5 | 12 | 28 | 27 |
| 4.6 | 12 | 34 | 34 |
| 4.7 | 13 | 21 | 21 |
| 4.8 | 13 | 18 | 18 |
| 4.9 | 13 | 11 | 11 |
| 5.1 | 14 | 30 | 30 |
| 5.2 | 14 | 33 | 33 |
| 5.3 | 15 | 17 | 17 |
| 5.4 | 15 | 19 | 19 |
| 5.5 | 15 | 17 | 17 |
| 5.6 | 16 | 18 | 18 |

Total: 682 concepts (560 added), including 677 source-aligned and 5 supplemental. The source crosswalk has 682 topic entries; these counts differ because source topics and concepts are not one-to-one. No empty objectives remain in the reviewed objective body.

## Existing-map audit

- 1.1: preserved ten IDs; checked four categories and six control functions. Replaced free-text links with IDs.
- 1.2: preserved all 36 IDs. Corrected C15 from Secured zones to Implicit trust zones under the data plane, recording the previous name as a semantic correction, not a synonym. Traced people/system authentication separately, checked CIA/AAA, gap analysis, all Zero Trust components, physical sensors and deception examples. Kept sensor mechanics, FIDO2/mTLS and other examples as generated enrichment. Converted ambiguous text links to specific IDs and removed self-links.
- 1.3: preserved 18 IDs; checked business/technical/documentation/version-control topics and added change impact, dependencies, testing, rollback and documentation links.
- 1.4: preserved 39 IDs; C37–C39 (certificate chain, expiration/renewal and pinning) remain supplemental. Audited the listed cryptographic/certificate topics and relationships.
- 2.1: preserved 19 IDs; checked actor, attribute and motivation lists. Links express possible associations, never conclusive attribution.

## Q0001 and progress compatibility

Q0001 asks which protocol protects web browsing. It now maps to domain 4.0, objective 4.5, concept 4.5-C01 (HTTPS), as a concrete supplemental example of secure protocol selection. Its question ID, text, options, correct answer, explanation and source are unchanged. HTTPS also relates to transport encryption under 1.4.

The previously referenced 4.1-C01 is reserved as the legacy HTTPS concept and points to 4.5-C01 through `replaced_by`. It was not reused for baseline establishment. `history_compatibility.equivalent_concept_ids` folds these equivalent identities into 4.5-C01 **in memory** for historical performance. Each input attempt contributes exactly once; raw records are neither migrated nor rewritten. Old HTTPS evidence now influences current adaptive priority.

1.2-C15 is a different case: its earlier Secured zones/control-plane/segmentation interpretation was corrected to Implicit trust zones under the data plane. `semantic_correction` preserves the previous meaning. Future attempts receive `concept_revision=2`. Unversioned or other-revision attempts stay in the separate `legacy` evidence summary and do not count toward corrected mastery. No timestamp is used to guess meaning, including for unversioned attempts made after the earlier mapping edit. `summarize_historical_evidence` exposes both current and legacy summaries without modifying history. There is currently no production question for C15.

## Validation and test limits

Each objective batch ran data/coverage validation before being checked off. Existing objective tests were rerun after the initial audit. Regression fixtures were updated after Q0001 became valid; rejection tests now explicitly inject invalid concepts. Final validation on 2026-11-05: 144 tests passed with the existing `.venv`; the read-only coverage report and `git diff --check` also passed. The final tests cover missing source-topic targets across every objective, missing traceability, duplicate/wrong/dangling IDs, allowed empty relationships, supplemental status, retained IDs, Q0001 semantics, normal-loader mapping enforcement, custom blueprint compatibility, and actionable errors.

The crosswalk is a reviewed repository artifact. Structural/crosswalk/count tests detect drift, not content accuracy. Separate `source_semantic_requirements.json` fixtures cover 14 selected concepts: official placement/name constraints and bounded technical distinctions for PE/PA/PEP, client/agentless, SQLi/XSS, CSRF, cookie attributes, CVE/CVSS, OAuth and RTO/RPO. Expectations cite the official scope or primary references (NIST, OWASP, MDN, FIRST and RFC 6749). The generic client/agentless explanation remains explicitly interpreted, not independently defined by the bare syllabus label.

Semantic tests check structured facts and required terms, including mutations that swap roles, replace an official topic, or claim HTTPS/HttpOnly prevents CSRF. They do not ask the validator to interpret arbitrary prose, certify all 682 concepts, or prove exhaustive exam coverage. The appendix tests compare each row/expansion/page to the source transcription, preserve overloaded terms, reject broken links and allow justified open assignments. Those tests cannot certify that the transcription or generated assignments are error-free.

## Remaining uncertainties and limits

These are explicit caveats/review items, not silent verified claims. No source download blocker remains.

| Concept | Review item |
|---|---|
| 1.4-C39 (Certificate pinning) | Certificate pinning is supplemental; not explicitly named in objective 1.4 v5.0. |
| 2.1-C06 (Shadow IT) | CompTIA lists Shadow IT under threat actors; it also describes unsanctioned technology use and need not imply malicious intent. |
| 2.4-C39 (Published/documented) | The source lists Published/documented without a definition; interpreted as externally reported/documented compromise indicators. Needs SME clarification before targeted questions. |
| 3.3-C07 (Sensitive) | Classification definition and precedence must be set by organizational policy. |
| 3.3-C08 (Confidential) | Classification definition and precedence must be set by organizational policy. |
| 3.3-C10 (Restricted) | Classification definition and precedence must be set by organizational policy. |
| 3.3-C11 (Private) | Classification definition and precedence must be set by organizational policy. |
| 3.3-C12 (Critical) | Business criticality may be separate from confidentiality classification. |
| 4.1-C01 (HTTPS) | HTTPS is a generated concrete example; it is not explicitly named as a bullet in this objective. |
| 4.3-C18 (CVE) | The v5.0 objective body calls CVE Common Vulnerability Enumeration; the CVE Program uses Common Vulnerabilities and Exposures. Coverage remains mapped to the official CVE bullet; the canonical expansion is used in study keywords. |
| 4.5-C01 (HTTPS) | HTTPS is a generated concrete example; it is not explicitly named as a bullet in this objective. |
| 4.6-C24 (Somewhere you are) | The v5.0 syllabus lists location as a factor; location is generally contextual evidence rather than a standalone strong authenticator. |
| 4.6-C28 (Expiration) | Listed for exam coverage; this mapping does not recommend routine forced password changes for all environments. |
| 5.2-C26 (Exemption) | Source lists exemption under acceptance without a universal operational definition; local policy determines eligibility and approval. |
| 5.2-C27 (Exception) | Approval, duration and review requirements depend on organizational policy. |
| 5.4-C19 (Right to be forgotten) | Erasure is not unconditional; applicability and retention exceptions require the relevant law and facts. |
| 2.2-C09 (Client-based vs. agentless) | The label lacks implementation context; the expanded component comparison is generated and must not be treated as a mandated scanner/remote-access architecture. |
| 5.2-C32 (MTTR) | The body says repair (page 14); the appendix says recover (page 19). Preserve the discrepancy and distinguish the metrics by context. |

The CVE expansion discrepancy was checked against the [CVE Program](https://www.cve.org/): study keywords use Common Vulnerabilities and Exposures, while retaining an explicit note about the v5.0 objective-body wording. This technical reference does not replace CompTIA as the coverage authority.

The official topic examples are non-exhaustive. There is no independent SME review of generated expansions/relationships. The full acronym appendix is now inventoried: [readable inventory](acronym-inventory.md), machine-readable `sy0_701_acronyms.json`, and a separate TSV source transcription. All 327 rows have dispositions: 111 mapped, 163 supplemental, 22 ambiguous, 31 unresolved. Inventory completion is not verified study coverage. Open assignments remain review work; they are not forced into unrelated objectives.

Question coverage is unchanged in size: 33 questions across four objectives, covering 22 of 682 distinct concepts. Twenty-four objectives have no questions, and 660 concepts have no questions. Those question-bank gaps belong to later phases; no mass question generation was done here.

## Review remediation results

- Malformed `question_types`, `related_concepts` and `provenance` values now return concept/field-specific errors instead of crashing; tests also cover malformed provenance members and nonmutation.
- Client-based/agentless, forgery/CSRF and secure cookies have expanded keywords, scoped study notes, and explicit distinctions between official labels and supplemental technical detail. Cookie/CSRF details cite OWASP and MDN. The client/agentless implementation ambiguity remains flagged.
- The original 16 caveats remain visible; two more are now recorded (client/agentless scope and MTTR). C15's semantic correction is additionally tracked through explicit revision/history policy.
- Implementation, targeted regression checks and inventory accounting are complete. Broader technical verification, the 31 unresolved and 22 ambiguous acronym rows, the Published/documented interpretation, and independent source/SME review remain open. No verified-completeness claim is made.

## Continuation acceptance decision — 2026-11-05

Reopened the official v5.0 source and inspected the implementation and checklist. **Mapping/inventory implementation is closed with explicitly retained uncertainties; verified-complete technical content is not established.** This is a qualified acceptance against the requirement to flag uncertainty, not a claim that every acronym has a correct exclusive objective assignment.

Resolved three previously unassigned rows as **supplemental** contextual links, retaining IDs, expansions and transcription:

- BGP → 4.1-C08 Routers: [RFC 4271 §1](https://www.rfc-editor.org/rfc/rfc4271#section-1) defines its inter-AS routing purpose.
- OSPF → 4.1-C08 Routers: [RFC 2328 §1](https://www.rfc-editor.org/rfc/rfc2328#section-1) describes intra-AS link-state routing. BGP and OSPF are different router-configuration examples, not required features of every router.
- OID → 1.4-C37 Certificate chain: [RFC 5280 §§4.1.1.2, 4.2](https://www.rfc-editor.org/rfc/rfc5280#section-4.2) identifies certificate algorithm/extension structures using OIDs. This is a certificate-validation enrichment link, not a claim that OIDs are exclusive to certificates or that C37 is an official standalone bullet.

Inventory after that batch: **111 mapped, 166 supplemental, 22 ambiguous, 28 unresolved** (superseded by the C1 closeout below). Technical references support those three contextual links; CompTIA remains the coverage authority and does not supply the crosswalk.

The remaining unassigned rows were considered by review category rather than forced into broad concepts:

| Remaining terms | Disposition reason / next evidence needed |
|---|---|
| AI, ML, CMS, ERP, RAD, SDLM | Broad technologies or development methods; selecting a specific existing concept requires an explicit contextual link and technical review. |
| CIO, CSO, CTO, ISSO | Governance responsibilities vary; a title alone does not identify a specific system/data role in 5.1. |
| BPDU, CSU, DSL, ESN, IDF, IEEE, ISP, MDF, MPLS, MTU, P2P, PBX, POTS, PPP, VLSM | Networking/device/background vocabulary. Possible supplemental links exist, but no specific reviewed assignment is claimed in this batch. These are deferred content-review work, not inherently ambiguous definitions. |
| RACE, SHTTP, UAV | Legacy or context-dependent background terms need a specific reviewed study context. The RFC 2660 fetch returned HTTP 429; no SHTTP assignment was made or conflated with HTTPS. |

Overloaded acronyms and wording discrepancies remain explicitly ambiguous; their candidate IDs are not silently promoted to exclusive mappings. The bare Published/documented label was rechecked under objective 2.4 indicators and still has no definition there. Classification precedence, policy terms, MTTR wording, client/agentless architecture and jurisdiction-dependent privacy qualifications remain contextual. Independent review of all generated keywords/relationships and exhaustive exam coverage remain unproven.

| Documented requirement | Acceptance evidence and limit |
|---|---|
| Concepts/keywords/acronyms/technologies for each objective | 28 populated maps and source crosswalk, 682 concepts; complete 327-row appendix accounting. All formerly deferred rows individually reviewed; 12 remain unresolved with specific reasons and 22 ambiguous. |
| Correct objective IDs, structure, unique IDs | Mapping validators and source comparison; all 33 question mappings valid. Automated checks cannot certify prose. |
| Related concepts and question types | Existing generated relationship IDs/rationales and format suggestions retained; empty relationships allowed. Not independently verified. |
| Completeness checked against official document | Official v5.0 topic comparison and traceability retained; examples are non-exhaustive. |
| Uncertainty and generated content distinguished | 18 concept caveats, C15 semantic correction and acronym dispositions remain visible; no independent-verification flags promoted. |

The adaptive milestone is separately documented in [policy v1](adaptive-learning.md). It does not close later question-coverage or independent technical-review gaps.

## C1 closeout — individual review of the 28 deferred acronym rows (2026-11-05)

Each previously deferred row was reviewed on its own. Criterion for a **supplemental** link: the term is a direct instance or component of the linked concept's subject, preferably consistent with an existing precedent. Otherwise the row stays **unresolved** with a row-specific reason. Terms, printed expansions, source rows and `independently_verified=false` are unchanged; the full rationale/notes are in `sy0_701_acronyms.json`.

| Term | Decision | Basis |
|---|---|---|
| BPDU | supplemental → 4.1-C07 Switches | STP frame; BPDU guard is switch hardening. Cisco reference fetch failed (login); recorded as not fetched. |
| CSU, DSL, IDF, MDF, POTS | supplemental → 3.2-C04 Connectivity | WAN/cabling/line connectivity infrastructure; follows the LAN/UTP/TCP/IP/VoIP precedent. Recognition-level only. |
| MPLS | supplemental → 3.2-C04 | RFC 3031 architecture; RFC 4364 §1.6 "do not by themselves encrypt the data" recorded so MPLS is not mistaken for an encrypted VPN. SD-WAN is a comparison, not a component. |
| ISP | supplemental → 3.2-C04, 2.3-C16 | Upstream connectivity dependency and supply-chain service provider; not inherently untrusted. |
| ESN | supplemental → 4.1-C21 Cellular | Handset identifier; follows SIM precedent. eCFR fetch was blocked; recorded as not fetched. |
| IEEE | supplemental → 3.2-C16 802.1X, 4.1-C22 Wi-Fi | IEEE 802.1X-2020 scope page fetched; standards body, not a technology. |
| PPP | supplemental → 4.1-C27 | RFC 1661/1994: PPP carries peer authentication; CHAP/PAP already link here. Wired/serial caveat recorded. |
| RACE | supplemental → 1.4-C23 Hashing | Appendix expands RIPEMD via RACE; RIPEMD-160 page confirms the RIPE/RACE origin. Background only. |
| RAD, SDLM | supplemental → 5.1-C08 SDLC policy | NIST SP 800-218: secure practices are added to each SDLC model. |
| P2P | supplemental → 3.1-C06 | Decentralized architecture meaning only; file-sharing/C2 contexts not implied. |
| VLSM | supplemental → 3.1-C19 | Subnet sizing supports segmentation; follows VLAN precedent; not a boundary by itself. |
| AI, ML | unresolved | No v5.0 body topic in the recorded crosswalk; candidate uses are product/scenario dependent. |
| CIO, CSO, CTO, ISSO | unresolved | Titles do not identify 5.1 system/data roles or governance structures. |
| CMS, ERP | unresolved | Generic application categories; generic links would not be specific. |
| MTU | unresolved | Operational packet-size parameter; a tunneling link would overstate it. |
| PBX | unresolved | No telephony-system topic; voice-call vectors concern the channel. |
| SHTTP | unresolved | RFC 2660 Experimental (RFC Editor now shows Historic); distinct from HTTPS, deliberately not linked to 4.5-C01. |
| UAV | unresolved | No v5.0 drone topic; an embedded-systems link would rest on earlier-exam framing. |

Result: **111 mapped, 182 supplemental, 22 ambiguous, 12 unresolved** (327 rows). Regression tests pin the new links, the precedent consistency (PPP/CHAP, RACE/RIPEMD, ESN/SIM), the MPLS/SHTTP caveats, and require every unresolved row to state a specific reviewed reason.

**Acceptance, stated separately.** *Implementation/traceability:* accepted — every appendix row has a reviewed disposition and rationale, the crosswalk reconciles with all 28 maps (`tools/check_phase2.py`), and all original IDs are retained. *Independently verified content:* **not established** — links are generated agent judgments; two references could not be fetched; the 22 ambiguous rows (overloaded terms and the MTTR/CVE discrepancies) and 18 concept caveats remain open by design; there is no human/SME review. The C1 review this cycle was a coordinator self-review, not a separate-agent review.
