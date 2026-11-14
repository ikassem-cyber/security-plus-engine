# CX-8 source-conflict adjudication, batch 2

- Date: 2026-11-09. Adjudicator: Claude Code (AI agent), acting independently. It did not write the lessons, the
  d1–d5 verification records or the independent re-check. **This is an AI adjudication, not SME or human verification.**
- Standard applied: the 2026-11-09 "source-conflict reconciliation standard" and QUEUED #6 items (3)–(5) in
  `docs/completion/resume-checkpoint.md`. Worked precedent: `cyod.md`.
- Staged output: `batch2-revisions.json`. It holds 2 question revisions in `tools/apply_revisions.py` format, 6
  curriculum proposals and a list of status corrections. **Nothing has been applied.** No curriculum, question, PBQ or
  verification-record file was edited, and `data/user/` was not read.

## 1. Sources inspected (fetched 2026-11-09 with curl; PDFs text-extracted with `tools/pdf_text.py`)

The PDF extraction splits words in places, so the quotes below are given in reading order. The sha256 prefix identifies
the bytes that were inspected.

| # | Source (org, title, version) | sha256[:16] | Location | Exact quote |
|---|---|---|---|---|
| S1 | CompTIA, SY0-701 Exam Objectives (local `docs/references/sy0-701-official-exam-objectives-v2.pdf`) | local | p. 9, 3.4; p. 7, 2.4; p. 14, 5.1/5.2 | 3.4 "Testing – Tabletop exercises – Fail over – Simulation – Parallel processing"; 2.4 "Indicators – … Out-of-cycle logging – Published/documented – Missing logs"; 2.5 "Hardening techniques – Encryption …"; 5.1 "Roles and responsibilities for systems and data – Owners – Controllers – Processors – Custodians/stewards"; 5.2 "Risk assessment … Risk analysis … Exposure factor". **Scope only; it gives no definitions.** |
| S2 | NIST SP 800-34 Rev. 1, Contingency Planning Guide (2010) | 476f04d4c60b0770 | App. E, CP-4 supplemental guidance (PDF p. 133) | "There are several methods for testing and/or exercising contingency plans to identify potential weaknesses (e.g., checklist, walk-through/tabletop, simulation; parallel, full interrupt)." It does not define "parallel". SP 800-84 (5ce70d6200687746) does not contain "parallel". |
| S3 | Professor Messer, "Recovery Testing – SY0-701 3.4" (study material; **secondary, not a primary source**) | live page | transcript | "Another way to provide additional recovery options is by using parallel processing." "This allows us to have multiple CPUs or processes that can be used simultaneously to process transactions." "This also provides a level of resiliency." |
| S4 | NIST SP 800-63B-4 (July 2025) | d9ab89576b5ae2cf | §3.1.1.2; App. A.1, A.2 | §3.1.1.2: "SHALL require passwords that are used as a single-factor authentication mechanism to be a minimum of 15 characters … SHALL require them to be a minimum of eight characters"; "SHOULD permit a maximum password length of at least 64 characters." A.2: "Password length is a primary factor in characterizing password strength." A.1: "Many attacks associated with passwords are not affected by password complexity and length." |
| S5 | IETF RFC 4949 | 32d1e3837ae5a7d2 | "$ physical security" | "Tangible means of preventing unauthorized physical access to a system. Examples: Fences, walls, and other barriers; locks, safes, and vaults; dogs and armed guards; sensors and alarm bells." |
| S6 | NIST SP 800-12 Rev. 1 (2017) | 1baa0b89fc554c15 | §10.13 PE; §3.4; §2 fn. 4 | §10.13: "The term physical and environmental security refers to measures taken to protect systems, buildings, and related supporting infrastructure against threats associated with their physical environment"; threats include "fire, roof leaks, or unauthorized access" and "burglary". §3.4: "The Information Owner/Steward is an organizational official with statutory, management, or operational authority for specified information who is responsible for establishing the policies and procedures governing its generation, collection, processing, dissemination, and disposal." fn. 4: "sound management refers to due diligence in taking all practical steps to ensure …" |
| S7 | NIST SP 800-61 Rev. 2 (2012) | (r2 PDF) | §3.2.2–3.2.3 | "An indicator is a sign that an incident may have occurred or may be occurring now." "Reports of incidents that originate externally should be taken seriously." Precursor examples include "An announcement of a new exploit". |
| S8 | NIST CSRC Glossary (live) | live pages | indicator of compromise; information steward; data steward; attestation; risk analysis / risk assessment; situational awareness; machine-readable; snapshot; custodian | IoC: "Technical artifacts or observables that suggest that an attack is imminent or is currently underway or that a compromise may have already occurred" (SP 800-61r3 from SP 800-150). Information steward: "An agency official with statutory or operational authority for specified information …" Data steward (CNSSI 4009-2022): "Data stewards enforce policies, and functional data managers implement the policies and manage day-to-day quality"; also "legally accountable … for … establishing protection, sharing and governance guidelines …". Attestation: "The issue of a statement, based on a decision, that fulfillment of specified requirements has been demonstrated" (ISO/IEC 17000:2020), plus the TPM-measurement sense (SP 1800-19B). Risk analysis: "Process to comprehend the nature of risk and to determine the level of risk" (ISO Guide 73); risk assessment: "Overall process of risk identification, risk analysis, and risk evaluation" (ISO Guide 73) and "Synonymous with risk analysis" (CNSSI 4009-2022). Situational awareness: "the perception of an enterprise's security posture and its threat environment …" (CNSSI) and "Perception of elements in the system and/or environment and a comprehension of their meaning …" (ISO 17757). Custodian: crypto-asset sense only (NISTIR 8301). The pages for exposure_factor, due_care, due_diligence and data_custodian return 404. |
| S9 | Professor Messer, "Indicators of Compromise – SY0-701 2.4" (secondary) | live page | final topic | Calls exposed data "a very clear indicator of compromise": "your private organizational data is suddenly made available on the internet"; "this information will suddenly appear on a server that's publicly available on the internet." The page does not use the words "published" or "documented". |
| S10 | Professor Messer, "Data Roles and Responsibilities – SY0-701 5.1" (secondary) | live page | custodian/steward | "responsible for the security of that data and making sure that the data is both accurate and private"; "determining what particular user has access to exactly what type of data"; "may also be responsible for assigning sensitivity labels". |
| S11 | Professor Messer, "Hardening Techniques – SY0-701 2.5" (secondary) | live page | encryption | "Another good hardening technique is to encrypt any data that you would like to protect on these systems"; "you might also encrypt all of your network traffic." |
| S12 | NIST SP 800-52 Rev. 2 (TLS) | f9a4dbb9cc6ac677 | §3.1, §3.3.1 | "These servers shall not allow the use of SSL 2.0 or SSL 3.0." "The server shall be configured to only use cipher suites that are composed entirely of NIST-approved algorithms." |
| S13 | NIST SP 800-39 | cf680760d171fc59 | §3.3 | "Risk transfer shifts the entire risk responsibility or liability from one organization to another … Risk sharing shifts a portion of risk responsibility or liability … risk transfer reduces neither the likelihood of harmful events occurring nor the consequences." |
| S14 | NIST SP 800-145 | 7b0c1a9fdfc67218 | §2 | "Cloud computing is a model for enabling ubiquitous, convenient, on-demand network access to a shared pool of configurable computing resources …"; "Broad network access. Capabilities are available over the network …" |
| S15 | NIST SP 800-144 | 47f0fdf31f4f2b37 | §4.2 Data Location | "The main compliance concerns with transborder data flows include whether the laws in the jurisdiction where the data was collected permit the flow, whether those laws continue to apply to the data post transfer, and whether the laws at the destination present additional risks …" |
| S16 | NIST SP 800-100 | 03e7dd9b26debf08 | §2.2.2 | "Decentralized. Departmental SAISOs have policy development and oversight responsibilities … Operating unit SAISOs are responsible for implementing and monitoring …"; "Completely centralized or decentralized … implementations are quite rare … Agencies usually adopt hybrid structures." |
| S17 | NISTIR 8286 | a4df1552e1241cfa | §3.4 | "the exposure factor cost (i.e., the likely cost of exposure based on the likelihood and impact of a residual risk …)". A web search for a primary source that defines EF as a fraction of asset value found none on a .gov site. |
| S18 | NIST SP 800-161r1-upd1 | d2bacbf4053adbbe | §3 | "more robust due diligence research on potential suppliers and/or products …" |
| S19 | NIST SP 800-209 | d94e95a18e6a1239 | §2.11 | "A snapshot is a storage-efficient form of point-in-time copy … if the source data is unavailable, the snapshots will not be usable as well." |
| S20 | IETF RFC 4949 (same file as S5) | 32d1e3837ae5a7d2 | "$ rule-based security policy"; "$ RBAC"; "$ constraint" | "A security policy based on global rules [i.e., policy rules] imposed for all users. These rules usually rely on comparison of the sensitivity of the resource being accessed and the possession of corresponding attributes of users …" [I7498-2]. RBAC: "See: role-based access control, rule-based access control. Deprecated Usage: … the abbreviation is ambiguous." "Rule-based access control" itself has **no entry**; it is only a cross-reference under "constraint". The NIST CSRC glossary pages rule_based_access_control, rubac and rule_based_security_policy return 404. |
| S21 | Professor Messer, "Access Controls – SY0-701 4.6" (secondary) | live page | rule-based | "there are a number of system-enforced rules that are created by the system administrator"; "Each user that accesses that object is then checked in the rule base"; examples: access only "between 9:00 AM and 5:00 PM", and a form usable only "by someone using the Chrome browser". |

Not reached: O'Reilly/Packt SY0-701 guide (HTTP 403). CompTIA CertMaster and other authorized CompTIA materials were not
inspected. Professor Messer is widely used study material, but not a primary source. It is cited only to show that a
competing reading exists, never as proof of a definition.

## 2. Determinations

"Materially wrong" means that a key, or a statement presented as fact, is contradicted by an inspected source.

| Concept | Conflict found | Determination for the engine | Materially wrong? | Action |
|---|---|---|---|---|
| **3.4-C15 Parallel processing** | NIST CP-4 lists a "parallel" test method but never defines it (S2). Messer's SY0-701 material explains the term as multi-CPU or multi-process resilience (S3). | **Keep the testing reading.** SY0-701 lists the term under "Testing", next to tabletop, fail over and simulation (S1). That list matches NIST's own test-method list (S2). The lesson, all 8 MCQs and PBQ-0029 consistently use that reading, each in an explicit test context. No item marks the CPU reading as wrong. The two readings are different uses of the term, and one fits the blueprint heading better. | No | Recommended exam-cue line that names the alternative reading. No question changes. Status stays PARTIALLY VERIFIED, because no inspected primary source defines the term. |
| **4.6-C25 Length** (b) | Lesson: "the most important factor"; S4 A.2: "a primary factor", and A.1 says many attacks are unaffected by length. | All numeric rules are verified. The superlative overstates the cited source, and the definition has `definition_basis: primary_source`. | Minor overstatement in the lesson definition and in the explanations of Q0978 ("most important password property") and Q3012 ("main driver"). No key depends on it. | Correct the definition; explanation-only edits to Q0978 and Q3012. Q0979 ("adds the most strength", comparing the listed options) and Q4629 ("strongest single lever on guessing cost", true of search-space growth) are scoped claims and stay. |
| **2.4-C39 Published/documented** | The lesson reads the term as published IoC feeds. Messer reads the matching SY0-701 indicator as the organization's own data or breach turning up in public (S9). No primary source defines the term; S7 supports external reports as incident indicators. | **Both readings are legitimate.** The IoC content is technically correct (S8). The breach-publication reading also fits the 2.4 list, which is about signs that you have been compromised, and it appears in widely used SY0-701 material. The lesson teaches only one of the two. | No key is wrong. The lesson is incomplete in a way that matters for the exam. | Recommended explanation and exam-cue addition. Backlog: one reviewed item that tests the second reading (not added now). |
| **5.1-C30 Custodians/stewards** | NIST "Information Owner/Steward" is the official with authority (S6, S8). CNSSI says stewards enforce policy and also says they are accountable for setting protection guidelines (S8). Messer says the custodian/steward often decides access (S10). The lesson says stewards only implement. | Keep the core definition. CompTIA pairs custodian and steward as one item, and every MCQ asks about the **custodian** caretaker role, which is the conventional owner/custodian split. But misconception[1] ("Stewards decide who gets access" is false) states as a rule something S6, S8 and S10 contradict. | Misconception[1] is wrong as a general rule. No key is wrong. | Reword misconception[1] about custodians and owner delegation, and add a usage-note exam cue. This implements the optional clarification the verifier proposed. PBQ-0061 P5 is optional and follows the PBQ's stated roles. |
| 3.1-C01 Cloud | "over the internet" and "servers you rent" are narrower than SP 800-145 (network access; private cloud may be on premises). | The lesson describes public cloud, which is the SY0-701 contrast with on-premises. Items set the context ("from a provider over the internet"). | No | None |
| 3.1-C27 Risk transference | SP 800-39 uses "transfer" for all of the risk and "sharing" for part of it (S13). | CompTIA lists only "transfer". "Some risk" plus "never removes all responsibility" matches NIST's "reduces neither likelihood nor consequences". This is consistent with 5.2-C24. | No | None |
| 3.3-C06 Human/non-human-readable | The legal sense of "machine-readable" (S8) differs from "non-human-readable". | The lesson uses the plain sense; no item depends on the legal sense. | No | None |
| 3.3-C16 Data sovereignty | Laws where data was collected may continue to apply (S15). | The lesson's misconception rebuts "only home laws". Q2092 says storage-location laws "also apply", and Q2823 says other obligations "may still" apply. Defensible. | No | None |
| 3.4-C19 Snapshots | S19: snapshots depend on the source. | The lesson and Q2175/Q2785 already say this. | No | None; VERIFIED holds |
| 5.1-C26 Centralized/decentralized | In SP 800-100's decentralized model, policy stays central (S16). | The lesson uses generic models and mentions hybrids. Items describe autonomy as a scenario fact; none claims NIST's model. | No | None |
| 5.2-C16 Exposure factor | NISTIR 8286 "exposure factor cost" is a different sense (S17). | Keep the fraction-of-value meaning used in SLE = AV × EF. It is consistent with 4.3-C20. No primary source was found. | No | None; stays UNVERIFIED |
| 5.2-C35 Risk analysis | CNSSI treats risk analysis as synonymous with risk assessment; ISO Guide 73 places analysis within assessment (S8). | SY0-701 lists them separately (S1), so the ISO structure fits. | No | None; VERIFIED holds |
| 5.4-C08 Due diligence/care | SP 800-12r1 fn. 4 uses "due diligence" for taking action (S6); SP 800-161r1 uses it for investigation (S18); no source defines due care. | Keep the investigate (diligence) versus act (care) split. All 7 items follow it consistently. | No | None |
| 5.5-C01 Attestation | NIST also has a TPM/platform sense (S8). | The ISO/IEC 17000 sense (S8) supports the lesson. The bank keeps the senses apart (4.6 Q1008/Q3683/Q5546 teach both senses, labelled). | No | Add the ISO/IEC 17000 source to the record |
| 5.6-C08 Situational awareness | CNSSI uses an enterprise-level sense (S8). | SY0-701 lists the term under "User guidance and training", so the user-level sense fits. The 4.9 dashboard items use the enterprise sense, and nothing marks it wrong. | No | None |
| **4.6-C14 Rule-based** (added at the coordinator's request; ambiguity from `unverified-pass2.md`) | ISO 7498-2 / RFC 4949 call label-comparison policies "rule-based", a MAC-like sense (S20). The lesson and Messer (S21) use the sense of administrator-set conditions applied to every request (ACL, time window). RFC 4949 deprecates the bare abbreviation "RBAC" as ambiguous. | **Keep the lesson's sense.** SY0-701 lists Mandatory and Rule-based as separate models (4.6), so the label sense belongs to MAC in this blueprint. Both sources agree on the core: rules set centrally and "imposed for all users". The ISO taxonomy is an older classification of policy types, not a competing definition of the SY0-701 model. All 6 keys and PBQ-0008/0018 hold under both senses. Q0957 option 2 ("labels" → MAC) is right within the SY0-701 model list. | No | Recommended exam cue that explains why MAC is sometimes called "rule-based". Status stays PARTIALLY VERIFIED. |
| 2.5-C13 Hardening encryption (re-check ambiguity, D2) | The lesson covers cipher and protocol configuration; Messer's 2.5 material covers turning encryption on (FDE, files, traffic) (S11). | Both readings are covered within 2.5: 2.5-C06 Encryption teaches data at rest and in transit. S12 now supports the lesson's protocol and cipher claims. | No | Optional cross-reference sentence |

`d2-verification.md` itself records no source disagreement: its "Contradictions" section is empty. The two D2
ambiguities came from the independent re-check (2.4-C39, 2.5-C13), and both are covered above.

## 3. Re-check status corrections (c)

| Record | Re-checker | Decision | Evidence |
|---|---|---|---|
| 1.2-C37 Physical security, d1 | VERIFIED → PARTIALLY VERIFIED | **CONFIRM** | S5 covers preventing unauthorized physical access, with layered examples. S6 §10.13 adds facilities and systems, burglary and damage. Neither source states protecting **people**. The definition is accurate and is not changed. |
| 2.4-C39 Published/documented, d2 | VERIFIED → PARTIALLY VERIFIED | **CONFIRM** | Only the generic IoC definition is sourced (S8). The meaning of "published/documented" is not source-settled (§2). |

Other status changes, listed separately in the JSON:

- 4.6-C25 becomes VERIFIED, but only after its definition edit is applied.
- 2.5-C13 moves from UNVERIFIED to PARTIALLY VERIFIED on the new evidence in S12.
- 5.5-C01 stays VERIFIED; add the ISO/IEC 17000 source.
- 4.6-C14 stays PARTIALLY VERIFIED (ambiguity adjudicated).
- Every other case keeps its status.

## 4. Engine-wide checks for the same inconsistency

The checks read raw bank JSON (`src/security_plus_engine/data/questions/*.json`), and cross-checked liveness against
`security_plus_engine.main.QUESTIONS` with `PYTHONPATH=src`. They also covered PBQs, curricula and acronym notes.

- "parallel": every 3.4 test item (C12/C14/C15, Q6136) and PBQ-0029 use the testing sense. Other matches are unrelated
  (CTR mode, KDF memory hardness, runbooks).
- Length superlatives: only lesson 4.6-C25, Q0978 and Q3012 (all staged). No other curriculum, acronym note or PBQ
  makes the claim.
- Steward: no other lesson, question or acronym note gives stewards a role. PBQ-0061 P5 follows its stated roles.
- Published/breach data: no item tests the breach-publication sense, and none contradicts it. Q2271 and Q2445
  (dark-web/advisory options) are consistent.
- Rule-based: only the 6 mapped MCQs and PBQ-0008/0018 define the model. All use the conditions/ACL sense, and none
  presents label comparison as rule-based. The lesson already warns that the "RBAC" abbreviation is ambiguous,
  matching RFC 4949.
- Attestation, snapshot, transfer, sovereignty and situational awareness: no item contradicts a source (details in §2).

## 5. Checks performed

- Each staged `before` record equals the live bank record. `apply_revisions.plan()` with in-memory approvals reports
  2 applicable and 0 errors. The fixed fields and option texts are unchanged, and every curriculum `from` matches the
  live text.
- The batch and all 6 proposals were applied to a **scratch copy** of the repository and tested from a temporary cwd:
  test_answer_cues, test_question_integrity, test_question_bank, test_question_identity, test_curriculum,
  test_objective_modules, test_lesson_overlap_tool, test_content_audit and test_apply_revisions (105 tests, OK), plus
  test_content_independence, test_independence_gate, test_b1_integrity and test_codex_fixes (67 tests, OK). After the
  4.6-C14 proposal was added, all 13 modules were re-run together: 172 tests, OK. The full suite was not run.
- An independent review file is still required before anything is installed. This adjudicator's own approval does not
  count.

## 6. Limits

- AI adjudication only; no SME review. Authorized CompTIA materials were not inspected, so which reading the live exam
  uses for 3.4-C15, 2.4-C39, 2.5-C13 and 4.6-C14 is unknown. The engine is therefore asked to teach both readings, not to bet
  on one.
- Messer pages were read through a summarising fetch tool, which limits quotes to 125 characters. Treat those quotes as
  close but not certified verbatim.
- Live glossary and web pages may change. PDF quotes come from a stdlib extraction.
