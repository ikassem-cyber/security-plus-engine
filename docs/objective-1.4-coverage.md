# Objective 1.4 coverage checklist: cryptographic solutions (complete, 2026-11-06)

Objective 1.4: *Explain the importance of using appropriate cryptographic solutions.*

Official source: CompTIA SY0-701 Exam Objectives v5.0, PDF page 5. There are 42 official items, transcribed in `docs/sources/sy0-701-v5-objectives.tsv`, and 43 blueprint concepts. The module was built in three batches:

| Batch | Concepts | Status |
|---|---|---|
| **Part A: encryption foundations** | 15: public/private key, encryption heading, 6 storage levels, transport, symmetric, asymmetric, key exchange, algorithms, key length | **Taught and assessed; L3 (independent AI agent review)** |
| **Part B: tools, obfuscation, hashing, signatures, blockchain** | 14: TPM, HSM, KMS, secure enclave, obfuscation heading, steganography, tokenization, data masking, hashing, salting, key stretching, digital signatures, blockchain, open public ledger | **Taught and assessed; L3** |
| **Part C: PKI, key escrow, certificates** | 14: PKI and certificates headings, key escrow, CAs, CRL, OCSP, self-signed, third-party, root of trust, CSR, wildcard, and the supplemental certificate chain, expiration/renewal and pinning | **Taught and assessed; L3** |

The module scope is `complete`: 43 of 43 concepts, and all 42 official items taught and assessed. Tests check that every item is taught and assessed (`tests/test_objective_1_4_curriculum.py`). The status matrix is in `docs/content-status.md`.

## Official items (generated from the repository data)

| Official item | Text (v5.0) | Concept | Section | Definition basis | Assessment | Check |
|---|---|---|---|---|---|---|
| 1.4-T01 | Public key infrastructure (PKI) | 1.4-C40 | 1.4-S10 | primary source | Q0335, Q0336 | Q0366 |
| 1.4-T02 | Public key | 1.4-C01 | 1.4-S02 | primary source | Q0249, Q0250 | Q0279 |
| 1.4-T03 | Private key | 1.4-C02 | 1.4-S02 | primary source | Q0251, Q0252 | Q0280 |
| 1.4-T04 | Key escrow | 1.4-C03 | 1.4-S10 | primary source | Q0339, Q0340 | Q0368 |
| 1.4-T05 | Encryption | 1.4-C41 | 1.4-S01 | primary source | Q0242, Q0243, Q0244 | Q0276 |
| 1.4-T06 | **Level** (heading) | taught through its children | - | - | - | - |
| 1.4-T07 | Full-disk | 1.4-C04 | 1.4-S04 | official term only (agent-written, caveated) | Q0261, Q0262 | Q0284 |
| 1.4-T08 | Partition | 1.4-C05 | 1.4-S04 | official term only (agent-written, caveated) | Q0263, Q0264 | Q0285 |
| 1.4-T09 | File | 1.4-C06 | 1.4-S04 | official term only (agent-written, caveated) | Q0267, Q0268 | Q0287 |
| 1.4-T10 | Volume | 1.4-C07 | 1.4-S04 | official term only (agent-written, caveated) | Q0265, Q0266 | Q0286 |
| 1.4-T11 | Database | 1.4-C08 | 1.4-S05 | official term only (agent-written, caveated) | Q0269, Q0270 | Q0288 |
| 1.4-T12 | Record | 1.4-C09 | 1.4-S05 | official term only (agent-written, caveated) | Q0271, Q0272 | Q0289 |
| 1.4-T13 | Transport/communication | 1.4-C10 | 1.4-S05 | official term only (agent-written, caveated) | Q0273, Q0274, Q0275 | Q0290 |
| 1.4-T14 | Asymmetric | 1.4-C12 | 1.4-S01 | primary source | Q0247, Q0248 | Q0278 |
| 1.4-T15 | Symmetric | 1.4-C11 | 1.4-S01 | primary source | Q0003, Q0245, Q0246 | Q0277 |
| 1.4-T16 | Key exchange | 1.4-C13 | 1.4-S02 | primary source | Q0253, Q0254 | Q0281 |
| 1.4-T17 | Algorithms | 1.4-C14 | 1.4-S03 | primary source | Q0255, Q0256, Q0257 | Q0282 |
| 1.4-T18 | Key length | 1.4-C15 | 1.4-S03 | primary source | Q0258, Q0259, Q0260 | Q0283 |
| 1.4-T19 | **Tools** (heading) | taught through its children | - | - | - | - |
| 1.4-T20 | Trusted Platform Module (TPM) | 1.4-C16 | 1.4-S06 | primary source | Q0291, Q0292 | Q0321 |
| 1.4-T21 | Hardware security module (HSM) | 1.4-C17 | 1.4-S06 | official term only (agent-written, caveated) | Q0293, Q0294 | Q0322 |
| 1.4-T22 | Key management system | 1.4-C18 | 1.4-S06 | primary source | Q0295, Q0296 | Q0323 |
| 1.4-T23 | Secure enclave | 1.4-C19 | 1.4-S06 | official term only (agent-written, caveated) | Q0297, Q0298 | Q0324 |
| 1.4-T24 | Obfuscation | 1.4-C42 | 1.4-S07 | official term only (agent-written, caveated) | Q0299, Q0300 | Q0325 |
| 1.4-T25 | Steganography | 1.4-C20 | 1.4-S07 | primary source | Q0301, Q0302 | Q0326 |
| 1.4-T26 | Tokenization | 1.4-C21 | 1.4-S07 | official term only (agent-written, caveated) | Q0303, Q0304 | Q0327 |
| 1.4-T27 | Data masking | 1.4-C22 | 1.4-S07 | official term only (agent-written, caveated) | Q0305, Q0306 | Q0328 |
| 1.4-T28 | Hashing | 1.4-C23 | 1.4-S08 | primary source | Q0307, Q0308, Q0309 | Q0329 |
| 1.4-T29 | Salting | 1.4-C24 | 1.4-S08 | primary source | Q0310, Q0311 | Q0330 |
| 1.4-T30 | Digital signatures | 1.4-C25 | 1.4-S08 | primary source | Q0312, Q0313, Q0314 | Q0332 |
| 1.4-T31 | Key stretching | 1.4-C26 | 1.4-S08 | official term only (agent-written, caveated) | Q0315, Q0316 | Q0331 |
| 1.4-T32 | Blockchain | 1.4-C27 | 1.4-S09 | primary source | Q0317, Q0318 | Q0333 |
| 1.4-T33 | Open public ledger | 1.4-C28 | 1.4-S09 | official term only (agent-written, caveated) | Q0319, Q0320 | Q0334 |
| 1.4-T34 | Certificates | 1.4-C43 | 1.4-S10 | primary source | Q0337, Q0338 | Q0367 |
| 1.4-T35 | Certificate authorities | 1.4-C29 | 1.4-S11 | primary source | Q0341, Q0342, Q0343 | Q0369 |
| 1.4-T36 | Certificate revocation lists (CRLs) | 1.4-C30 | 1.4-S13 | primary source | Q0359, Q0360 | Q0377 |
| 1.4-T37 | Online Certificate Status Protocol (OCSP) | 1.4-C31 | 1.4-S13 | primary source | Q0361, Q0362, Q0363 | Q0378 |
| 1.4-T38 | Self-signed | 1.4-C32 | 1.4-S12 | primary source | Q0350, Q0351 | Q0373 |
| 1.4-T39 | Third-party | 1.4-C33 | 1.4-S12 | official term only (agent-written, caveated) | Q0352, Q0353 | Q0374 |
| 1.4-T40 | Root of trust | 1.4-C34 | 1.4-S11 | primary source | Q0344, Q0345 | Q0370 |
| 1.4-T41 | Certificate signing request (CSR) generation | 1.4-C35 | 1.4-S11 | primary source | Q0348, Q0349 | Q0372 |
| 1.4-T42 | Wildcard | 1.4-C36 | 1.4-S12 | primary source | Q0354, Q0355, Q0356 | Q0375 |

Part C totals:
- 11 official items taught and assessed (T01, T04 and T34 to T42), plus 3 supplemental concepts (C37 to C39).
- 31 scenario-based assessment questions (Q0335 to Q0365): 2 or 3 per concept. Difficulty: 6 hard, 22 medium, 3 easy. Answer positions 8/8/8/7.
- 14 knowledge checks (Q0366 to Q0379), in 4 sections (1.4-S10 to 1.4-S13).
- 2 diagrams (PKI hierarchy and chain; certificate lifecycle), 5 comparisons including decision rules, 3 worked examples, 2 exercises (EX06 and EX07).

Part C sources and definition basis:
- **Primary sources (12 concepts):** NIST glossary entries for PKI, certificate and public key certificate, key escrow and key recovery, certificate authority and registration authority, roots of trust and trust anchor (also root CA), certification path and subordinate CA, CSR, self-signed certificate, validity period, CRL, and OCSP. Also RFC 6960, RFC 5280 and RFC 9525 (wildcard rules).
- **Agent-written (2):** third-party certificates (an official term) and certificate pinning (supplemental). The UI labels them differently through `curriculum.definition_note()`.
- The NIST glossary returned 404 for the root_of_trust, wildcard_certificate, intermediate_certificate_authority and certificate_pinning slugs.

Part C review (L3, AI agent review, not human/SME verification):
- **Pass 1 (independent, read-only).** All keys were correct. It found 6 defects, all fixed:
  - the status overclaimed review
  - the coverage doc was stale
  - pinning was captioned as an official term
  - two rationales described wildcards as covering every subdomain
  - Q0355's key implied re-keying stops the attacker
  - knowledge-check length cue
  - about 9 improvements were also applied.
- **Verification pass.** All fixes were confirmed. One new minor defect (Q0376 renewal wording) was fixed.
- **Residual points:**
  - the registration authority and OCSP soft-fail are taught but not separately assessed
  - the Q0341 and Q0370 keys are noticeably short.

## Part B details

Part B totals:
- 15 more official items taught and assessed (T19-T33): 14 concepts, plus the "Tools" heading through its children.
- 30 scenario-based assessment questions (Q0291-Q0320): 2-3 per concept. Difficulty: 6 hard, 20 medium, 4 easy. Answer positions 7/8/8/7.
- 14 knowledge checks (Q0321-Q0334), one per concept, in 4 sections (1.4-S06 to 1.4-S09).
- 2 diagrams (where keys live; storing passwords and signing data), 5 comparisons including Part B decision rules, 3 worked examples, 3 classification exercises (EX03-EX05).

Part A totals (unchanged): 16 items, 34 new assessment questions (Q0242-Q0275) plus Q0003, 15 knowledge checks (Q0276-Q0290).

## Part B sources and definition basis

- **Primary source (7):** TPM (NIST SP 800-147 via the glossary), key management system (SP 800-57 Part 1), steganography (CNSSI 4009, SP 800-86), hashing (FIPS 186-5, SP 800-106), salting (SP 800-63-4: a non-secret value), digital signatures (FIPS 186-5 glossary and abstract), blockchain (NISTIR 8202 glossary and abstract).
- **Agent-written and caveated (7):** hardware security module, secure enclave, tokenization, data masking, key stretching, obfuscation, open public ledger. On 2026-11-06 the NIST glossary returned 404 for HSM, secure enclave, tokenization, data masking, key stretching and obfuscation. NIST defines only "ledger". Secure enclave is informed by the NIST trusted execution environment entry; key stretching by the SP 800-132 abstract (context only).
- **Common knowledge, not checked against a fetched source:** TPM-only versus TPM+PIN, FIPS 140 for HSMs, envelope encryption and scheduled key deletion, MD5/SHA-1 collisions, PBKDF2/bcrypt/scrypt/Argon2 properties, pepper, format-preserving encryption, PCI DSS scope, ledger pseudonymity. Listed in the module caveats.

## Part B review

**Status: L3, independent AI agent review. This is not human/SME verification.**

1. **Author self-review**, plus automated guards. The content-independence test caught 17 lesson examples and exercise items that echoed assessment questions, and the reversed-copy test caught two knowledge checks mirroring assessments. All were rewritten before review.
2. **Independent pass 1** (separate read-only agent that fetched 10 NIST pages itself). 8 defects:
   - 10 of 14 knowledge checks keyed to a distractor (a generator bug placed options twice). A new bank-wide test, `tests/test_question_integrity.py`, now asserts that the option whose rationale begins "Correct" is the keyed option. It was confirmed against an injected mutant.
   - knowledge-check keys longest in 12 of 14
   - Q0299 had two defensible answers
   - the password-breach example gave the wrong reason for resets
   - measured boot was conflated with Secure Boot (worked example and C16)
   - a Q0331 rationale mislabelled split knowledge
   - stale coverage and status records
   - about 12 improvements, including the envelope-encryption question, difficulty relabels, HMAC, a conservative enclave basis and length rebalancing.

   All defects were fixed.
3. **Verification pass.** All fixes confirmed, and every check key was re-read. One new defect: Q0296's keyed option still carried the replaced question's text, left over from a length override. It was fixed, and the author re-read every Part B key option against its rationale. Q0296's distractors were strengthened and it was relabelled medium. A key-destruction item was added to EX03.

Residual points:
- Assessment keys are rarely the longest option (2 of 30); no length rank exceeds 40%.
- 7 Part B definitions are agent-written.
- No human expert review.

## Part A supplemental material (not official 1.4 text)

- Forward secrecy and ephemeral Diffie-Hellman detail. The fetched NIST entry only says ephemeral DH creates temporary keys.
- "Crypto agility", labelled supplemental in the lesson.
- Product examples (BitLocker, IPsec, SSH, WPA2/3) and the hybrid-encryption pattern.

## Part A sources and definition basis

- **NIST-defined (8):** public key, private key, symmetric, asymmetric, key exchange (key establishment, agreement and Diffie-Hellman), encryption algorithms, key length, and the encryption heading. Sources were fetched 2026-11-06 from the NIST CSRC glossary, plus the FIPS 197 abstract, which confirms AES-128/192/256 key lengths.
- **Agent-written and caveated (7):** full-disk, partition, file, volume, database, record and transport encryption.
  - The NIST glossary returned 404 for file, volume and virtual disk encryption.
  - The full disk encryption, data at rest and data in transit pages had no definition text.
  - SP 800-111 (abstract) and the NIST TLS entry and SP 800-52 Rev. 2 are cited as context only.
- **Disclosed:** the RFC 8446 page now states it is obsoleted by RFC 9846, which was not fetched. TLS is cited through NIST instead.
- **Not checked against a fetched source:** algorithm facts beyond AES key sizes (DES 56-bit, RSA/ECC lengths). These are flagged in the caveats.

## Part A review

**Status: L3, independent AI agent review. This is not human/SME verification.**

1. **Author self-review.**
2. **Independent pass 1.** A separate read-only reviewer that had not authored the content, and that fetched several NIST pages itself:
   - No wrongly keyed item.
   - 5 defects, all fixed:
     - full-disk encryption claimed to protect a *locked* device
     - file encryption overclaimed for copies
     - an arguable distractor in Q0272
     - two defensible answers in one exercise item
     - an overclaiming rationale in Q0270
   - About 14 improvements, all addressed: certificate revocation, length cues, difficulty labels (17 hard became 8), absolute words, stem echoes, the RSA vs ECC key-length nuance, crypto agility labelled supplemental, and a realistic hybrid premise for Q0251.
3. **Verification pass.** All fixes confirmed, with no new or open defect. Its two remaining improvements (Q0280's short key, revocation wording) were applied.

Known residual points:
- Knowledge-check correct options lean second-longest (6 of 15).
- Q0269 and Q0270 share one idea.
- 7 definitions are agent-written.
- No human expert review.
