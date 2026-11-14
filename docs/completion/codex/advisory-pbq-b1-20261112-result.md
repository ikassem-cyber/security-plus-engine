Snapshot: **snap-advp-20261112**. Advisory review only; **0 formal audit cycles**. All **1,725 manifest entries verified**, including after probing. No files modified, git writes made, or `data/user/` accessed.

All 26 reference responses scored full marks in partial and strict modes; all empty responses scored zero. Constructed misconception responses never scored fully correct. All **17 numeric fields** independently recomputed correctly, within declared tolerances. Rule-table probes found no undetected extra inter-zone allows or single/two-field wildcard widenings.

Objective references below follow the [CompTIA SY0-701 objectives, version 5.0](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf). `WRONG` below includes demonstrated scoring defects; it does not necessarily mean the reference key is wrong.

PBQ-0002: WRONG — Keys fit objectives 2.4, 4.8, 4.9; T3 overcredits eradication before containment.  
PBQ-0003: CORRECT — Keys, explanations and port closures follow the stated constraints; objective 4.5 fits.  
PBQ-0005: WRONG — Key fits objective 1.4; T2 overcredits issuance before validation, and self-signature evidence needs correction.  
PBQ-0006: DEBATABLE — Classification and priority keys fit objective 2.3; rooted-device remediation omits restoration of trusted firmware.  
PBQ-0007: DEBATABLE — Keys and explanations are sound under objective 4.3; two declared concepts lack assessment evidence.  
PBQ-0008: CORRECT — Questionnaire, contract and monitoring keys are supported by the exhibits; objective 5.3 fits.  
PBQ-0010: DEBATABLE — Keys fit objectives 2.3, 2.4, 3.2, 4.9; the W02 explanation overstates what HTTP 500 establishes.  
PBQ-0011: CORRECT — Volatility order, response phases and preservation choices are defensible; objective 4.8 fits.  
PBQ-0012: CORRECT — Responsibility assignments and posture findings follow the explicit constraints; objectives 2.3, 3.1, 4.1 fit.  
PBQ-0013: CORRECT — Placement and rule-table key meet the disclosed requirements; objectives 3.1, 3.2, 4.5 fit.  
PBQ-0016: WRONG — Baseline keys fit objectives 4.1, 4.5; T3 overcredits deployment before testing and approval.  
PBQ-0017: DEBATABLE — Keys fit objective 1.4; self-signature reasoning and the chain-delivery debrief contain inaccuracies.  
PBQ-0019: WRONG — Arithmetic and protection keys fit objectives 3.4, 5.2; T2 overcredits recovery before a stated dependency.  
PBQ-0020: WRONG — Reconciliation and remediation keys fit objective 4.3; T3 overcredits validation before remediation.  
PBQ-0021: CORRECT — Agreement and due-diligence keys are defensible; objective 5.3 fits.  
PBQ-0022: CORRECT — Rule review and stateful policy key meet the constraints; objectives 3.1, 3.2, 4.5 fit.  
PBQ-0023: CORRECT — Identity-event classifications and compromise decisions follow the supplied reference data; objectives 2.4, 4.4, 4.6, 4.9 fit.  
PBQ-0026: CORRECT — Policy evaluation and least-privilege changes follow the explicitly defined policy language; objectives 3.1, 4.6 fit.  
PBQ-0027: CORRECT — Hunting and containment keys fit objectives 2.4, 4.5, 4.8, 4.9; calculated beacon values satisfy tolerance.  
PBQ-0028: CORRECT — Arithmetic, treatment choices and missing-register fields follow the decision rules; objective 5.2 fits.  
PBQ-0029: WRONG — Site-selection and exercise keys fit objectives 3.4, 5.2; T2 overcredits failover before readiness checks and backup.  
PBQ-0030: CORRECT — PAM violations, control selections and service-account changes follow the standard; objective 4.6 fits.  
PBQ-0031: WRONG — Response keys fit objectives 4.8, 4.9; T1 overcredits premature eradication and E3 overstates header attribution.  
PBQ-0032: DEBATABLE — Keys and date arithmetic fit objective 1.4; the compromised ECDSA-key explanation needs qualification.  
PBQ-0034: CORRECT — ACL/NAT diagnoses and corrected policy follow the exhibits; objectives 3.2, 4.5 fit.  
PBQ-0035: CORRECT — Group assignments, denied flows and zero-trust component keys are consistent; objectives 1.2, 3.2 fit.

**ADVP1-01 — high — OPEN: Order grading substantially credits violations of mandatory prerequisites**

Affected tasks: **PBQ-0002/T3, PBQ-0005/T2, PBQ-0016/T3, PBQ-0019/T2, PBQ-0020/T3, PBQ-0029/T2, PBQ-0031/T1**.

Evidence: `pbq.py::_grade_order` counts concordant pairs without enforcing prerequisites. My probes used the following order responses, with every other task answered from its reference:

| PBQ/task | Submitted order | Violated prerequisite | Observed task score | Observed PBQ score |
|---|---|---|---:|---:|
| 0002/T3 | `S1,S3,S2,S4,S5` | Contain before removing attacker artifacts | 2.4/3 | 9.4/10 |
| 0005/T2 | `k,r,i,v,d,m` | Validate domains before issuance | 2.6/3 | 12.6/13 |
| 0016/T3 | `L1,L3,L2,L4` | Test and approve before deployment | 1.3333/2 | 10.3333/11 |
| 0019/T2 | `O1,O3,O2,O4,O5` | Restore directory before dependent SQL service | 2.4/3 | 10.4/11 |
| 0020/T3 | `S1,S2,S4,S3,S5` | Remediate before validating remediation | 2.4/3 | 11.4/12 |
| 0029/T2 | `plan,switch,prep,validate,failback,report` | Check replication and back up before live failover | 2.6/3 | 13.6/14 |
| 0031/T1 | `prep,detect,analyze,eradicate,contain,recover,lessons` | Cut access before removing persistence | 2.7143/3 | 13.7143/14 |

All were marked `partial`; strict mode scored each affected task zero. The defect is excessive partial credit for a plan that violates its operational prerequisites.

Sources: containment preceding eradication is supported by [NIST SP 800-61r3, RS.MI-02](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf); testing before operational release by [NIST SP 800-128](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-128.pdf); recovery sequencing by [NIST SP 800-34r1 §4.3.1](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-34r1.pdf); verification after deployment by [NIST SP 800-40r4 §2.3.3](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-40r4.pdf); domain validation before issuance by the [CA/Browser Forum](https://cabforum.org/working-groups/server/baseline-requirements/about/).

Exact proposed correction: add task-specific mandatory-before pairs and return **zero for the order task** when any is reversed:

```text
0002/T3: S2 before S3
0005/T2: v before i
0016/T3: L2 before L3
0019/T2: O2 before O3
0020/T3: S3 before S4
0029/T2: prep before switch
0031/T1: contain before eradicate
```

Disclose these prerequisites and their scoring consequence in each prompt. Retain ordinary pairwise partial credit for other ordering errors.

**ADVP1-02 — medium — OPEN: HTTP 500 is treated as proof of successful injection into a query**

**PBQ-0010/T2/W02** says the error “shows the parameter is injectable” and that the request returned an error rather than data. The exhibit supplies a status, payload and byte count—not a database error, response body or execution trace. HTTP 500 establishes an unexpected server condition; it neither proves SQL execution nor excludes information disclosure in an error body. [RFC 9110 §15.6.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.1)

Exact proposed correction: replace W02’s T2 explanation with:

> SQL injection attempt followed by an application error. This line alone does not establish successful injection or data disclosure. Investigate the response body and application/database logs; do not classify it as a probable successful compromise solely from HTTP 500.

Keep W02 excluded from the keyed three probable successes.

**ADVP1-03 — medium — OPEN: Matching issuer and subject is incorrectly equated with self-signature**

Affected items: **PBQ-0005/T1/lab and debrief; PBQ-0017/T1/K4**.

Both explanations infer self-signature from equal issuer and subject names. That establishes **self-issued** status. Self-signature additionally requires verification using the certificate’s own public key. [RFC 5280 §§3.2, 4.1.2.4](https://www.rfc-editor.org/rfc/rfc5280.html)

Exact proposed correction: add to both certificate exhibits:

> The certificate signature verifies with the public key contained in that same certificate.

Replace the corresponding explanations with:

> It is self-signed because its signature verifies with its own public key. Matching issuer and subject names alone establish only that it is self-issued.

Retain the existing keys after adding that evidence.

**ADVP1-04 — medium — OPEN: Debrief incorrectly requires every chain certificate to be sent by the server**

**PBQ-0017/debrief** says every certificate in the chain must be sent by the server. A trust anchor is independently trusted and may be omitted; intermediates can also already be available to the client, as K6 itself acknowledges. [RFC 8446 §4.4.2](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.2)

Exact proposed replacement:

> The client must build a valid certification path to a locally trusted anchor. Configure the server to send its leaf and required intermediate certificates; the trusted root normally need not be sent. Cached intermediates can explain why an incomplete server chain works for some clients.

Keep K6’s key unchanged.

**ADVP1-05 — medium — OPEN: Email headers are presented as conclusive mailbox attribution**

**PBQ-0031/T3/E3 and its explanation** claim headers and SPF/DKIM results separate mail sent from the CFO’s mailbox from externally spoofed mail. Domain authentication does not establish which individual mailbox submitted a message. DKIM explicitly separates signing identity from purported authorship. [RFC 6376 §1.2](https://www.rfc-editor.org/rfc/rfc6376.html#section-1.2)

Exact proposed correction: change E3 to:

> Which relay path and SPF/DKIM results accompanied the bank-change email?

Keep `headers` as the key. Replace its explanation with:

> Headers show the recorded relay path and domain-authentication results. Correlate them with provider message tracing and mailbox submission/audit events to determine whether the CFO’s mailbox actually sent the message.

**ADVP1-06 — medium — OPEN: ECDSA signing-key exposure is conflated with traffic decryption**

**PBQ-0032/T3/expiry explanation** says the exposed key permits impersonation “or decrypt[ing] traffic.” The inventory specifies **ECDSA P-256**. Exposure of that signing key alone does not permit passive decryption of recorded forward-secret TLS sessions. [RFC 8446 Appendix E.1](https://www.rfc-editor.org/rfc/rfc8446.html#appendix-E.1)

Exact proposed replacement:

> Forty-two days leaves a substantial impersonation window, so revoke immediately and replace the key. Exposure of this ECDSA signing key alone does not decrypt recorded forward-secret TLS sessions.

Keep the key and arithmetic unchanged.

**ADVP1-07 — low — OPEN: Declared concepts exceed the vulnerability-triage assessment**

**PBQ-0007/concept_ids** includes `4.3-C18` (CVE) and `4.3-C14` (false positive). No task uses CVE identification or correlation. V5 is expressly explained as a stale finding, “not a false positive”; neither concept has subitem evidence.

Objective **4.3** appropriately covers the PBQ, but distinguishes CVE and false-positive analysis from prioritization and remediation validation. [CompTIA objectives, objective 4.3](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf)

Exact proposed correction: remove `4.3-C18` and `4.3-C14` from this PBQ’s `concept_ids`. Add `4.3-C13` (confirmation) and `4.3-C31` (verification), mapping T1/V5 and T2/retest respectively.

**ADVP1-08 — medium — OPEN: Rooted-device remediation does not specify restoration of a trusted operating system**

**PBQ-0006/T3/V6**, keyed to `wipe`, prescribes wiping and re-enrolling devices whose root access and unlocked bootloaders are explicitly reported. A data wipe does not specify replacement of modified boot/system partitions or bootloader relocking. Android documents flashing, data wiping and relocking as distinct operations. [AOSP flashing documentation](https://source.android.com/docs/setup/test/running), [AOSP bootloader documentation](https://source.android.com/docs/core/architecture/bootloader/locking_unlocking)

Exact proposed correction: replace the `wipe` choice with:

> Quarantine the devices, restore a trusted vendor-signed firmware image, re-lock the bootloader where supported, and re-enrol only after trusted integrity checks pass.

Update V6’s explanation to distinguish restoring system integrity from merely erasing user data.

No additional unintended give-away cue was established. I did not count ordinary distractor elimination or documented per-item guessing credit as defects. The requested earlier PBQ advisory result and `docs/references/` were absent from this snapshot; the prior AI audit was treated as context only.

Summary: **26 reviewed — 14 CORRECT, 5 DEBATABLE, 7 WRONG; 8 OPEN findings: 1 high, 6 medium, 1 low. Seven affected order tasks share one scoring defect.**

**Overall verdict: FAIL**