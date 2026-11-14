# CX-8 Domain 1 definition verification (2026-11-09, W-CX8)

AI-agent source check of all **109** Domain 1 lesson definitions (objectives 1.1-1.4) against fetched, inspected public primary sources. Not SME/human verification. Full records: `d1-verification.json`. No curriculum or question file was edited.

## Summary

| Status | All D1 (109) | Previously lacking an inspected source (103) |
|---|---|---|
| VERIFIED | 57 | 52 |
| PARTIALLY VERIFIED | 34 | 33 |
| CONTRADICTED | 0 | 0 |
| UNVERIFIED | 18 | 18 |

- Quote-match failures: 0 (every recorded quote was matched by script against the fetched text).
- Proposed corrections: 1 (optional clarification, not a material error: 1.4-C06).
- No definition was CONTRADICTED by an inspected source.
- PARTIALLY VERIFIED usually means the core definition matched but an added claim (synonym, mechanism detail, example behaviour) was not found in the inspected text; it does not mean the extra claim is wrong.

## By objective

| Objective | VERIFIED | PARTIALLY | CONTRADICTED | UNVERIFIED |
|---|---|---|---|---|
| 1.1 | 2 | 3 | 0 | 5 |
| 1.2 | 19 | 14 | 0 | 5 |
| 1.3 | 4 | 7 | 0 | 7 |
| 1.4 | 32 | 10 | 0 | 1 |

## Per-definition status

| Concept | Name | Status | Prior (C1) category | Main source(s) | Items mapped |
|---|---|---|---|---|---|
| 1.1-C01 | Managerial controls | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: management controls | 6 |
| 1.1-C02 | Operational controls | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: operational controls | 6 |
| 1.1-C03 | Technical controls | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: technical controls | 5 |
| 1.1-C04 | Physical controls | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont; RFC 4949, Internet Security Glossary, Version 2 | 7 |
| 1.1-C05 | Preventive controls | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 1.1-C06 | Deterrent controls | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 1.1-C07 | Detective controls | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 1.1-C08 | Corrective controls | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.1-C09 | Compensating controls | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: compensating controls; NIST gl: compensating security control | 8 |
| 1.1-C10 | Directive controls | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 1.2-C01 | Confidentiality | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: confidentiality | 5 |
| 1.2-C02 | Integrity | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: integrity | 6 |
| 1.2-C03 | Availability | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: availability | 6 |
| 1.2-C04 | Non-repudiation | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: non-repudiation | 7 |
| 1.2-C05 | Authentication | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: authentication | 5 |
| 1.2-C06 | Authorization | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: authorization | 8 |
| 1.2-C07 | Accounting | VERIFIED | prior_ai_inspected_verified | NIST gl: accountability; RFC 2866, RADIUS Accounting | 6 |
| 1.2-C08 | Authorization models | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: attribute-based access control; NIST gl: discretionary access control; NIST gl: mandatory access control; NIST gl: role-based access control | 10 |
| 1.2-C09 | Gap analysis | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: gap analysis | 7 |
| 1.2-C10 | Zero Trust architecture | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 8 |
| 1.2-C11 | Control plane | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 6 |
| 1.2-C12 | Adaptive identity | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-207, Zero Trust Architecture | 7 |
| 1.2-C13 | Threat scope reduction | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-207, Zero Trust Architecture | 7 |
| 1.2-C14 | Policy-driven access control | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-207, Zero Trust Architecture | 5 |
| 1.2-C15 | Implicit trust zones | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 7 |
| 1.2-C16 | Data plane | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 7 |
| 1.2-C17 | Subject/system | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 6 |
| 1.2-C18 | Policy engine | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 6 |
| 1.2-C19 | Policy administrator | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 7 |
| 1.2-C20 | Policy enforcement point | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-207, Zero Trust Architecture | 6 |
| 1.2-C37 | Physical security | VERIFIED | prior_ai_inspected_partial | RFC 4949, Internet Security Glossary, Version 2 | 7 |
| 1.2-C21 | Bollards | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 7 |
| 1.2-C22 | Access control vestibule | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 1.2-C23 | Fencing | PARTIALLY VERIFIED | prior_ai_inspected_partial | RFC 4949, Internet Security Glossary, Version 2 | 6 |
| 1.2-C24 | Video surveillance | PARTIALLY VERIFIED | prior_ai_inspected_verified | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 1.2-C25 | Security guards | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 1.2-C26 | Access badges | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: smart card | 8 |
| 1.2-C27 | Lighting | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.2-C28 | Physical security sensors | VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 6 |
| 1.2-C29 | Infrared sensors | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.2-C30 | Pressure sensors | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.2-C31 | Microwave sensors | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.2-C32 | Ultrasonic sensors | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 1.2-C38 | Deception and disruption technology | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-160 Vol. 2 Rev. 1, Developing Cyber-; NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 1.2-C33 | Honeypot | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: honeypot | 7 |
| 1.2-C34 | Honeynet | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 1.2-C35 | Honeyfile | PARTIALLY VERIFIED | prior_ai_inspected_partial | MITRE D3FEND: Decoy File (D3-DF) | 6 |
| 1.2-C36 | Honeytoken | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-160 Vol. 2 Rev. 1, Developing Cyber- | 6 |
| 1.3-C01 | Approval process | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: configuration control board | 6 |
| 1.3-C02 | Ownership | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.3-C03 | Stakeholders | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: stakeholder | 5 |
| 1.3-C04 | Impact analysis | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: security impact analysis | 8 |
| 1.3-C05 | Test results | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 8 |
| 1.3-C06 | Backout plan | PARTIALLY VERIFIED | prior_checked_no_primary_found | NIST SP 800-128, Guide for Security-Focused Conf | 8 |
| 1.3-C07 | Maintenance window | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 1.3-C08 | Standard operating procedure | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-61 Rev. 2, Computer Security Inciden | 5 |
| 1.3-C09 | Allow lists and deny lists | VERIFIED | cited_at_authoring_no_inspection_record | NIST SP 800-53 Rev. 5, Security and Privacy Cont; NIST gl: allowlist; NIST gl: blacklist | 8 |
| 1.3-C10 | Restricted activities | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.3-C11 | Downtime | VERIFIED | prior_ai_inspected_verified | NIST gl: outage | 5 |
| 1.3-C12 | Service restart | UNVERIFIED | prior_checked_no_primary_found | none located | 5 |
| 1.3-C13 | Application restart | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.3-C14 | Legacy applications | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 1.3-C15 | Dependencies | UNVERIFIED | prior_checked_no_primary_found | none located | 7 |
| 1.3-C16 | Updating diagrams | UNVERIFIED | prior_checked_no_primary_found | none located | 6 |
| 1.3-C17 | Updating policies and procedures | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-53 Rev. 5, Security and Privacy Cont | 5 |
| 1.3-C18 | Version control | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-128, Guide for Security-Focused Conf; NIST SP 800-218, Secure Software Development Fra | 5 |
| 1.4-C01 | Public key | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: public key | 6 |
| 1.4-C02 | Private key | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: private key | 6 |
| 1.4-C04 | Full-disk encryption | VERIFIED | prior_ai_inspected_partial | NIST SP 800-111, Guide to Storage Encryption Tec | 6 |
| 1.4-C05 | Partition encryption | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-111, Guide to Storage Encryption Tec | 5 |
| 1.4-C06 | File encryption | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST SP 800-111, Guide to Storage Encryption Tec | 6 |
| 1.4-C07 | Volume encryption | VERIFIED | prior_ai_inspected_verified | NIST SP 800-111, Guide to Storage Encryption Tec | 6 |
| 1.4-C08 | Database encryption | PARTIALLY VERIFIED | prior_ai_inspected_partial | Always Encrypted - SQL Server; Transparent data encryption (TDE) - SQL Server | 7 |
| 1.4-C09 | Record encryption | PARTIALLY VERIFIED | prior_ai_inspected_partial | Always Encrypted - SQL Server | 5 |
| 1.4-C10 | Transport encryption | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: Transport Layer Security | 6 |
| 1.4-C11 | Symmetric encryption | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: symmetric-key algorithm | 6 |
| 1.4-C12 | Asymmetric encryption | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: asymmetric cryptography | 6 |
| 1.4-C13 | Key exchange | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Diffie-Hellman; NIST gl: key establishment; NIST gl: key exchange | 6 |
| 1.4-C14 | Encryption algorithms | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: cryptographic algorithm | 13 |
| 1.4-C15 | Key length | PARTIALLY VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: key length | 7 |
| 1.4-C41 | Encryption | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: encryption | 6 |
| 1.4-C16 | Trusted Platform Module | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: trusted platform module | 5 |
| 1.4-C17 | Hardware Security Module | PARTIALLY VERIFIED | prior_verified_but_text_changed_since | NIST gl: hardware security module (HSM) | 8 |
| 1.4-C18 | Key management system | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: key management system | 7 |
| 1.4-C19 | Secure enclave | VERIFIED | prior_ai_inspected_verified | Apple Platform Security: The Secure Enclave; NIST gl: trusted execution environment | 5 |
| 1.4-C42 | Obfuscation | UNVERIFIED | prior_ai_inspected_partial | none located | 6 |
| 1.4-C20 | Steganography | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: steganography | 6 |
| 1.4-C21 | Tokenization | VERIFIED | prior_ai_inspected_partial | Information Supplement: PCI DSS Tokenization Gui | 7 |
| 1.4-C22 | Data masking | PARTIALLY VERIFIED | prior_ai_inspected_partial | Dynamic data masking - SQL Server; NIST gl: masking | 5 |
| 1.4-C23 | Hashing | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: hash function | 10 |
| 1.4-C24 | Salting | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: salt | 6 |
| 1.4-C26 | Key stretching | VERIFIED | prior_ai_inspected_partial | NIST SP 800-132, Recommendation for Password-Bas; OWASP Cheat Sheet Series: Password Storage Cheat; RFC 9106, Argon2 Memory-Hard Function for Passwo | 8 |
| 1.4-C25 | Digital signatures | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: digital signature | 9 |
| 1.4-C27 | Blockchain | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: blockchain | 6 |
| 1.4-C28 | Open public ledger | VERIFIED | prior_ai_inspected_verified | NIST gl: ledger; NISTIR 8202, Blockchain Technology Overview | 6 |
| 1.4-C40 | Public key infrastructure (PKI) | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: public key infrastructure | 6 |
| 1.4-C43 | Certificates | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: certificate; RFC 5280, Internet X.509 Public Key Infrastructu | 6 |
| 1.4-C03 | Key escrow | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: key escrow; RFC 4949, Internet Security Glossary, Version 2 | 6 |
| 1.4-C29 | Certificate authorities | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: certificate authority | 8 |
| 1.4-C34 | Root of trust | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: roots of trust; NIST gl: trust anchor | 6 |
| 1.4-C37 | Certificate chain | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: certification path | 8 |
| 1.4-C35 | Certificate signing request | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: certificate signing request | 6 |
| 1.4-C32 | Self-signed certificates | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: self-signed certificate | 6 |
| 1.4-C33 | Third-party certificates | PARTIALLY VERIFIED | prior_ai_inspected_partial | NIST gl: certificate authority; NIST gl: root certificate | 6 |
| 1.4-C36 | Wildcard certificates | VERIFIED | cited_at_authoring_no_inspection_record | RFC 9525, Service Identity in TLS | 6 |
| 1.4-C38 | Certificate expiration and renewal | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: validity period | 6 |
| 1.4-C30 | Certificate revocation lists | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: certificate revocation list | 7 |
| 1.4-C31 | Online Certificate Status Protocol | VERIFIED | cited_at_authoring_no_inspection_record | NIST gl: Online Certificate Status Protocol; RFC 6960, X.509 Internet Public Key Infrastructu | 6 |
| 1.4-C39 | Certificate pinning | PARTIALLY VERIFIED | prior_ai_inspected_partial | OWASP Cheat Sheet Series: Pinning Cheat Sheet | 7 |

## Differences from earlier AI records (docs/phase3/c1)

Earlier AI verdicts were not treated as evidence; sources they cited were re-fetched where used. Differences:

- 1.2-C37: prior partially_verified (verification-b3.json) -> now VERIFIED
- 1.2-C22: prior partially_verified (verification-b2.json) -> now VERIFIED
- 1.2-C24: prior verified (verification-b4.json) -> now PARTIALLY VERIFIED
- 1.2-C28: prior partially_verified (verification-b4.json) -> now VERIFIED
- 1.3-C06: prior unverifiable (verification-b4.json) -> now PARTIALLY VERIFIED
- 1.3-C07: prior partially_verified (verification-b6.json) -> now UNVERIFIED
- 1.4-C04: prior partially_verified (verification-b6.json) -> now VERIFIED
- 1.4-C17: prior verified (verification-b3.json) -> now PARTIALLY VERIFIED
- 1.4-C42: prior partially_verified (verification-b2.json) -> now UNVERIFIED
- 1.4-C21: prior partially_verified (verification-b3.json) -> now VERIFIED
- 1.4-C26: prior partially_verified (verification-b6.json) -> now VERIFIED

## Proposed correction (needs review through the existing pipeline; not applied)

- **1.4-C06 File encryption**: Optional clarification (not a material error): 'Copies of the ciphertext stay encrypted; whether a file keeps its protection when copied or moved through the operating system depends on the product (NIST SP 800-111, Section 3.2), and a decrypted copy saved or sent elsewhere is not protected.'
  - Affected: Q0287 key ('Chosen files, including copies of the encrypted file') and Q0267 option explanation ('copies stay unreadable') rely on the ciphertext-copy reading; review only if the clarification is adopted.
  - All items mapped to the concept: Q0267, Q0268, Q0287, Q2340, Q2367, Q3430

## UNVERIFIED definitions (no usable primary source located)

1.1-C05 (Preventive controls), 1.1-C06 (Deterrent controls), 1.1-C07 (Detective controls), 1.1-C08 (Corrective controls), 1.1-C10 (Directive controls), 1.2-C27 (Lighting), 1.2-C29 (Infrared sensors), 1.2-C30 (Pressure sensors), 1.2-C31 (Microwave sensors), 1.2-C32 (Ultrasonic sensors), 1.3-C02 (Ownership), 1.3-C07 (Maintenance window), 1.3-C10 (Restricted activities), 1.3-C12 (Service restart), 1.3-C13 (Application restart), 1.3-C15 (Dependencies), 1.3-C16 (Updating diagrams), 1.4-C42 (Obfuscation)

These are mostly CompTIA taxonomy terms (control functions: preventive, deterrent, detective, corrective, directive), physical sensor types, security lighting, and change-management vocabulary for which NIST/IETF/CISA/MITRE/OWASP give no definition. They stay UNVERIFIED; an SME or an authorized Security+ text is the realistic next source. Nothing was inferred.

## Method and limits

Public primary sources fetched with curl (raw HTML/text/PDF bytes) into a session scratchpad; PDFs text-extracted with the repo's stdlib tools/pdf_text.py; each recorded quote is checked programmatically as a substring of the fetched text after whitespace/quote normalisation (PDF extraction splits words). Status is VERIFIED only when every substantive factual claim of the definition matched an inspected quote (illustrative examples excepted); PARTIALLY VERIFIED when the core matched but at least one claim did not; UNVERIFIED when no usable primary source was inspected; CONTRADICTED when an inspected source states otherwise. Only the term being looked up was sent in requests. No curriculum or question files were edited.

- AI-agent review; no SME/human verification. Agreement with earlier AI reviews is not treated as verification.
- PDF quotes come from a stdlib text extraction; typeset text differs trivially (split words, dropped apostrophes).
- Vendor documentation (Microsoft, Apple) verifies product-specific behavior only.
- Glossary pages and live vendor/OWASP pages may change; fetched_sha256 identifies the inspected bytes (not stored in the repo).
- Impact analysis is limited to items mapped to the concept by concept_id; distractors referencing a concept from other items are not traced.
- The CompTIA objectives PDF is a scope source only and was not used to verify any definition.

## Sources inspected

- NIST CSRC Glossary: management controls (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/management_controls>
- NIST CSRC Glossary: operational controls (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/operational_controls>
- NIST CSRC Glossary: technical controls (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/technical_controls>
- RFC 4949, Internet Security Glossary, Version 2 (August 2007 (Informational)) <https://www.rfc-editor.org/rfc/rfc4949.txt>
- NIST SP 800-53 Rev. 5, Security and Privacy Controls for Information Systems and Organizations (Rev. 5, September 2020 (includes updates as of 12-10-2020)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf>
- NIST CSRC Glossary: compensating controls (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/compensating_controls>
- NIST CSRC Glossary: compensating security control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/compensating_security_control>
- NIST CSRC Glossary: confidentiality (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/confidentiality>
- NIST CSRC Glossary: integrity (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/integrity>
- NIST CSRC Glossary: availability (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/availability>
- NIST CSRC Glossary: non-repudiation (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/non_repudiation>
- NIST CSRC Glossary: authentication (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/authentication>
- NIST CSRC Glossary: authorization (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/authorization>
- RFC 2866, RADIUS Accounting (June 2000 (Informational; updated by RFC 5080 and others)) <https://www.rfc-editor.org/rfc/rfc2866.txt>
- NIST CSRC Glossary: accountability (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/accountability>
- NIST CSRC Glossary: discretionary access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/discretionary_access_control>
- NIST CSRC Glossary: mandatory access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/mandatory_access_control>
- NIST CSRC Glossary: role-based access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/role_based_access_control>
- NIST CSRC Glossary: attribute-based access control (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/attribute_based_access_control>
- NIST CSRC Glossary: gap analysis (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/gap_analysis>
- NIST SP 800-207, Zero Trust Architecture (Final, August 2020) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf>
- NIST CSRC Glossary: smart card (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/smart_card>
- NIST SP 800-160 Vol. 2 Rev. 1, Developing Cyber-Resilient Systems: A Systems Security Engineering Approach (Rev. 1, December 2021) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-160v2r1.pdf>
- NIST CSRC Glossary: honeypot (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/honeypot>
- MITRE D3FEND: Decoy File (D3-DF) (live page, retrieved 2026-11-09) <https://d3fend.mitre.org/technique/d3f:DecoyFile/>
- NIST CSRC Glossary: configuration control board (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/configuration_control_board>
- NIST CSRC Glossary: stakeholder (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/stakeholder>
- NIST CSRC Glossary: security impact analysis (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/security_impact_analysis>
- NIST SP 800-128, Guide for Security-Focused Configuration Management of Information Systems (August 2011 (errata entries dated 10/10/2019 in the fetched PDF)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-128.pdf>
- NIST SP 800-61 Rev. 2, Computer Security Incident Handling Guide (Rev. 2, August 2012 (superseded by SP 800-61 Rev. 3 per the 2026-11-07 record C19; Rev. 3 not re-fetched here)) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r2.pdf>
- NIST CSRC Glossary: allowlist (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/allowlist>
- NIST CSRC Glossary: blacklist (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/blacklist>
- NIST CSRC Glossary: outage (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/outage>
- NIST SP 800-218, Secure Software Development Framework (SSDF) Version 1.1 (February 2022) <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf>
- NIST CSRC Glossary: public key (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/public_key>
- NIST CSRC Glossary: private key (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/private_key>
- NIST SP 800-111, Guide to Storage Encryption Technologies for End User Devices (November 2007) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-111.pdf>
- Transparent data encryption (TDE) - SQL Server (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/transparent-data-encryption?view=sql-server-ver16>
- Always Encrypted - SQL Server (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/always-encrypted-database-engine?view=sql-server-ver16>
- NIST CSRC Glossary: Transport Layer Security (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/transport_layer_security>
- NIST CSRC Glossary: symmetric-key algorithm (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/symmetric_key_algorithm>
- NIST CSRC Glossary: asymmetric cryptography (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/asymmetric_cryptography>
- NIST CSRC Glossary: key establishment (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/key_establishment>
- NIST CSRC Glossary: key exchange (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/key_exchange>
- NIST CSRC Glossary: Diffie-Hellman (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/diffie_hellman>
- NIST CSRC Glossary: cryptographic algorithm (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/cryptographic_algorithm>
- NIST CSRC Glossary: key length (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/key_length>
- NIST CSRC Glossary: encryption (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/encryption>
- NIST CSRC Glossary: trusted platform module (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/trusted_platform_module>
- NIST CSRC Glossary: hardware security module (HSM) (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hardware_security_module_hsm>
- NIST CSRC Glossary: key management system (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/key_management_system>
- NIST CSRC Glossary: trusted execution environment (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/trusted_execution_environment>
- Apple Platform Security: The Secure Enclave (live page, retrieved 2026-11-09) <https://support.apple.com/guide/security/the-secure-enclave-sec59b0b31ff/web>
- NIST CSRC Glossary: steganography (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/steganography>
- Information Supplement: PCI DSS Tokenization Guidelines (Version 2.0, August 2011) <https://www.pcisecuritystandards.org/documents/Tokenization_Guidelines_Info_Supplement.pdf>
- NIST CSRC Glossary: masking (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/masking>
- Dynamic data masking - SQL Server (live page, retrieved 2026-11-09) <https://learn.microsoft.com/en-us/sql/relational-databases/security/dynamic-data-masking?view=sql-server-ver16>
- NIST CSRC Glossary: hash function (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/hash_function>
- NIST CSRC Glossary: salt (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/salt>
- OWASP Cheat Sheet Series: Password Storage Cheat Sheet (live page, retrieved 2026-11-09) <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- RFC 9106, Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work Applications (September 2021 (Informational, CFRG)) <https://www.rfc-editor.org/rfc/rfc9106.txt>
- NIST SP 800-132, Recommendation for Password-Based Key Derivation: Part 1 (December 2010) <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-132.pdf>
- NIST CSRC Glossary: digital signature (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/digital_signature>
- NIST CSRC Glossary: blockchain (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/blockchain>
- NIST CSRC Glossary: ledger (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/ledger>
- NISTIR 8202, Blockchain Technology Overview (October 2018) <https://nvlpubs.nist.gov/nistpubs/ir/2018/NIST.IR.8202.pdf>
- NIST CSRC Glossary: public key infrastructure (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/public_key_infrastructure>
- NIST CSRC Glossary: certificate (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/certificate>
- RFC 5280, Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile (May 2008 (Proposed Standard; updated by RFC 9549, 9598 and others)) <https://www.rfc-editor.org/rfc/rfc5280.txt>
- NIST CSRC Glossary: key escrow (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/key_escrow>
- NIST CSRC Glossary: certificate authority (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/certificate_authority>
- NIST CSRC Glossary: roots of trust (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/roots_of_trust>
- NIST CSRC Glossary: trust anchor (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/trust_anchor>
- NIST CSRC Glossary: certification path (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/certification_path>
- NIST CSRC Glossary: certificate signing request (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/certificate_signing_request>
- NIST CSRC Glossary: self-signed certificate (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/self_signed_certificate>
- NIST CSRC Glossary: root certificate (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/root_certificate>
- RFC 9525, Service Identity in TLS (November 2023 (Proposed Standard; obsoletes RFC 6125)) <https://www.rfc-editor.org/rfc/rfc9525.txt>
- NIST CSRC Glossary: validity period (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/validity_period>
- NIST CSRC Glossary: certificate revocation list (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/certificate_revocation_list>
- NIST CSRC Glossary: Online Certificate Status Protocol (live glossary page, retrieved 2026-11-09) <https://csrc.nist.gov/glossary/term/online_certificate_status_protocol>
- RFC 6960, X.509 Internet Public Key Infrastructure Online Certificate Status Protocol - OCSP (June 2013 (Proposed Standard; updated by RFC 8954, RFC 9654)) <https://www.rfc-editor.org/rfc/rfc6960.txt>
- OWASP Cheat Sheet Series: Pinning Cheat Sheet (live page, retrieved 2026-11-09) <https://cheatsheetseries.owasp.org/cheatsheets/Pinning_Cheat_Sheet.html>
