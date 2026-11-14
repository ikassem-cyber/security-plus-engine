Snapshot: **snap-advpf-20261112**. Advisory review only; **0 formal audit cycles**. Read-only throughout: no files modified, no git writes, and no `data/user/` access. All **1,791 manifest entries matched**, including after probing.

Reviewed **42 staged records / 115 tasks**. All reference responses earned full marks in both grading modes. Ran the 23 supplied staging probes, reconstructed additional responses from the earlier reviews, and constructed **42 new plausible wrong responses**, each tested in both modes. All new wrong responses lost credit; the remaining excessive prerequisite credit is documented below. The 24 prerequisite/staging tests passed.

In the per-file results, probes modify an otherwise keyed response. Scores shown use partial credit; every listed new wrong response scored zero in strict mode. Paths below are relative to `docs/completion/pbq-fixes/staged/`, with `tasks[Tn]` selecting by `task_id`.

PBQ-0001: ACCEPT — HTTPS exceptions are disclosed; new `allow user_lan internet any` probe scores 4/8.  
PBQ-0002: REVISE — Recovery before eradication still scores 2.4/3; ADVPF-01.  
PBQ-0004: REVISE — Transport correction is sound, but multiple keyed choices remain; `netadmin=radius` scores 2/3; ADVPF-06.  
PBQ-0005: REVISE — CSR creation before key generation still scores 2.6/3; ADVPF-01.  
PBQ-0006: ACCEPT — Trusted firmware restoration fixes the finding; `V6=encrypt` scores 3.2/4.  
PBQ-0010: ACCEPT — Revised W02 feedback appropriately limits inference; selecting `W02,W03,W09` scores 1.25/3.  
PBQ-0014: ACCEPT — Random reference-token premise supports the explanation; `P1=hash` scores 3.3333/4.  
PBQ-0015: ACCEPT — Process termination and virus explanation are corrected; `I5=virus` scores 4.2857/5.  
PBQ-0016: REVISE — Testing before tailoring the baseline still scores 1.3333/2; ADVPF-01.  
PBQ-0017: ACCEPT — Self-signature evidence and chain-delivery correction are sound; `K6=self` scores 5/6.  
PBQ-0019: REVISE — Application recovery before its database still scores 2.4/3; ADVPF-01.  
PBQ-0020: REVISE — Recording closure before validation still scores 2.4/3; ADVPF-01.  
PBQ-0024: REVISE — Analysis before image verification still scores 2.7143/3; ADVPF-01.  
PBQ-0029: REVISE — Production failover before approval still scores 2.2/3; ADVPF-01.  
PBQ-0031: REVISE — Recovery ordering remains under-enforced and debrief attribution remains categorical; ADVPF-01/07.  
PBQ-0032: ACCEPT — ECDSA exposure qualification is accurate; adding `expiry` scores 2/3.  
PBQ-0036: ACCEPT — Distinct-factor MFA qualification fixes the finding; adding `C13` scores 4.4444/5.  
PBQ-0037: REVISE — Ring 2 before laboratory testing still scores 2.2/3 despite the new disclosure; ADVPF-01.  
PBQ-0038: REVISE — Approval before required testing scores 2.6/3; N4 also retains two keys; ADVPF-01/06.  
PBQ-0041: REVISE — Confirming eradication before performing it still scores 2.6/3; ADVPF-01.  
PBQ-0042: ACCEPT — Resource qualification and added distractors address both findings; `limits=f_nolimits` scores 9.1667/10.  
PBQ-0043: ACCEPT — Signature presence is correctly distinguished from verification; `F5=tamper` scores 5/6.  
PBQ-0044: ACCEPT — Quick-format qualification fixes the overstatement; `A1=format` scores 5/6.  
PBQ-0045: ACCEPT — RTO comparison and rounding tolerance are corrected; availability `99.45` scores 3.75/5.  
PBQ-0046: ACCEPT — TLS 1.2 client requirement and PSK qualification resolve the findings; `N09=samekey` scores 4.4444/5.  
PBQ-0048: REVISE — Missing dependencies, unmapped approval step and approval-order ambiguity remain; ADVPF-01/02/08.  
PBQ-0049: ACCEPT — Revised L05 classification avoids claiming proof; `L05=stuff` scores 4/5; deferred CON finding remains outside this fix.  
PBQ-0051: REVISE — Retention wording is corrected, but Q1 remains deliberately non-unique; `Q1=repl` scores 3/4; ADVPF-06.  
PBQ-0054: REVISE — Conflict prompt is corrected, but P5 retains two keys; adding `x3` scores 3.2/4; ADVPF-06.  
PBQ-0055: ACCEPT — Ingress premise and additional defects support the revised keys; `D12=f_none` scores 3.6667/4.  
PBQ-0058: ACCEPT — NYDFS filing distinction, deadline and signatories verified; `O3=certify_full` scores 4/5.  
PBQ-0060: ACCEPT — Unsupported resource attribution is removed; adding `r5soph` scores 3.2/4.  
PBQ-0064: ACCEPT — Location-as-context correction is accurate; `Q2=office` scores 5/6.  
PBQ-0065: ACCEPT — Required endpoint rejects out-of-scope rows; new `allow any cat01 ssh` probe scores 0/6.  
PBQ-0067: REVISE — Mapping, contradictory disclosure and proxy DoH assumptions remain; new wrong-upstream DNS rule scores 3/6; ADVPF-02/03/04.  
PBQ-0068: REVISE — PSK correction is sound, but E2 retains two keys; `K3=email_key` scores 3/4; ADVPF-06.  
PBQ-0069: REVISE — Starting decommissioning work before owner approval still scores 2.6/3; ADVPF-01.  
PBQ-0071: ACCEPT — Imminent-loss prerequisite and historical-scan qualification are corrected; swapping DHCP/PCAP after `oslog` scores 2.6/3.  
PBQ-0076: ACCEPT — Diversity and multi-cloud qualifications fix the findings; `H4=cluster` scores 4/5.  
PBQ-0077: REVISE — Residency correction is sound, but hash/token explanations remain inconsistent; `Q2=hashing` scores 4.4444/5; ADVPF-05.  
PBQ-0078: ACCEPT — Revised investigation-first responses avoid treating impossible travel as proof; `A4=none` scores 4.5455/5.  
PBQ-0080: REVISE — Serverless is correctly accepted, but W5 consequently remains non-unique; `W5=iaas` scores 4.4444/5; ADVPF-06.

The original prerequisite-violation responses now score zero. PBQ-0048’s old seven-step response is incomplete and scores zero; separate probes reversing each newly declared pair also scored zero. PBQ-0065’s unrelated deny row and PBQ-0067’s old unrestricted IoT HTTPS reference both score zero.

Other original probes behaved consistently with the revisions: ORD’s old `both` key scores 4/5; availability `99.43` scores 3.75/5 partial and zero strict; PBQ-0055’s old T2 key scores 3/4 and all-`f_none` scores 1.3333/4; including `r5res` scores 3.2/4. PBQ-0001’s disclosed extra HTTPS path remains 8/8, PBQ-0051’s now-qualified tape answer remains 4/4, and PBQ-0080’s serverless answer now earns 5/5.

**ADVPF-01 — high — OPEN: Prerequisite declarations fix the original permutations but leave other mandatory dependencies under-enforced**

Files and paths: the following staged files, `pbq.tasks[Tn].must_precede` and `.prerequisite_rule`.

These are additional operational dependencies, not merely alternative preferences about sequencing. My probes returned:

| PBQ/task | New submitted order | Remaining violation | Score |
|---|---|---|---:|
| 0002/T3 | `S1,S2,S4,S3,S5` | Restore access before removing artifacts/resetting credentials | 2.4/3 |
| 0005/T2 | `r,k,v,i,d,m` | Create CSR before generating its key | 2.6/3 |
| 0016/T3 | `L2,L1,L3,L4` | Test a tailored baseline before tailoring it | 1.3333/2 |
| 0019/T2 | `O1,O2,O4,O3,O5` | Start application before its database dependency | 2.4/3 |
| 0020/T3 | `S1,S2,S3,S5,S4` | Record closure before obtaining validation evidence | 2.4/3 |
| 0024/T1 | `S1,S2,S3,S4,S6,S5,S7` | Analyze a “verified” copy before verification | 2.7143/3 |
| 0029/T2 | `prep,switch,plan,validate,failback,report` | Start production failover before change approval | 2.2/3 |
| 0031/T1 | `prep,detect,analyze,contain,recover,eradicate,lessons` | Return to normal use before removing persistence | 2.7143/3 |
| 0037/T1 | `o1,o4,o2,o3,o5,o6` | Deploy Ring 2 before laboratory testing | 2.2/3 |
| 0038/T2 | `s1,s3,s2,s4,s5,s6` | Obtain CAB approval before required supporting work | 2.6/3 |
| 0041/T2 | `r2,r1,r3,r4,r5,r6` | Confirm eradication before performing eradication | 2.6/3 |
| 0048/T1 | `o1,o3,o2,o4,o5,approve,o6,o7` | Enrich indicators before extracting them | 2.7857/3 |
| 0069/T3 | `s2,s1,s3,s4,s5,s6` | Begin work before mandatory owner approval | 2.6/3 |

PBQ-0037 is especially direct: its new text promises zero for production deployment before regression testing, but only the pilot pair is enforced.

Source: the records’ explicit dependencies and policies; supporting guidance includes testing before operational release, verification before production use, and forensic image verification. [NIST SP 800-128](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-128.pdf), [NIST SP 800-61r3, RC.RP-05](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf), [NIST SP 800-86](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-86.pdf).

Exact proposed data additions, preserving existing pairs:

| PBQ/task | Additional `must_precede` pairs |
|---|---|
| 0002/T3 | `["S3","S4"]` |
| 0005/T2 | `["k","r"], ["r","v"], ["i","d"]` |
| 0016/T3 | `["L1","L2"]` |
| 0019/T2 | `["O1","O2"], ["O3","O4"], ["O4","O5"]` |
| 0020/T3 | `["S4","S5"]` |
| 0024/T1 | `["S3","S4"], ["S4","S5"], ["S5","S6"]` |
| 0029/T2 | `["plan","switch"], ["switch","validate"], ["validate","failback"]` |
| 0031/T1 | `["eradicate","recover"]` |
| 0037/T1 | `["o2","o4"], ["o3","o4"], ["o5","o6"]` |
| 0038/T2 | `["s2","s3"], ["s4","s5"], ["s5","s6"]` |
| 0041/T2 | `["r1","r2"], ["r3","r4"], ["r5","r6"]` |
| 0048/T1 | `["o2","o3"], ["o3","o4"]` |
| 0069/T3 | `["s1","s2"], ["s2","s3"], ["s3","s4"], ["s4","s5"], ["s5","s6"]` |

Exact disclosure wording to add, as applicable:

> Required inputs and verification results must exist before a dependent action uses them. Required approvals must precede the work they authorize. Follow the dependencies stated in this task and its policy or exhibit. Violating a mandatory dependency scores 0 for the task.

Retain task-specific identification of the relevant approval, recovery or evidence dependencies; do not print the complete reference sequence.

**ADVPF-02 — high — OPEN: New scored subitems are absent from the mastery mapping**

Files and paths:

- `PBQ-0048.json`: `pbq.tasks[T1].items[approve]`.
- `PBQ-0067.json`: `pbq.tasks[T2].test_flows[F57]` through `[F92]`.
- `src/security_plus_engine/data/pbq_subitems.json`: corresponding `items` entries.

There are **36 new flow IDs**, not 40, plus the new approval step.

Own probe: prepend this rule to PBQ-0067’s revised reference:

```json
{"action":"allow","source":"resolver","destination":"vendor_cloud","service":"dns"}
```

Observed output:

```text
T2 = 3/6
F73 = False
Wrong mapped T2 subitems = []
mastery.pbq_subitem_results(...) = only True evidence
```

The forbidden destination is recognized by grading but disappears from concept evidence. In particular, the returned DNS-filtering and firewall evidence contains no miss.

Source: `pbq.subitem_results`, `mastery.pbq_subitem_results`, and the bundled mapping.

Exact proposed mapping entries:

```json
"approve": {"concepts":["4.7-C03"],"level":"application"}
```

Add reviewed entries for every `F57`–`F92`, mapping the firewall decisions to `4.5-C02` and `4.5-C04` at application level. Include `4.5-C19` for the DNS/DoH enforcement flows, including `F57`, `F58`, `F65`, `F68`, `F73`, `F81`, `F83` and `F86`. Validate these mappings against the revised record before installation.

**ADVPF-03 — medium — OPEN: Revised critical-rule text forbids a required proxy-to-resolver connection**

File: `PBQ-0067.json`.

Paths: `pbq.constraints[5]`, `pbq.tasks[T2].critical_rule`, and `.test_flows[F06]`.

The revised constraint and critical disclosure forbid the proxy or resolver from opening a connection to an office device. The resolver is an office appliance, and the reference explicitly requires the proxy to contact it.

Own probe:

```text
evaluate_flow(reference, proxy -> resolver : dns) = allow, rule 6
Reference T2 = 6/6
```

F14/F15’s explanations already acknowledge this exception; the learner-visible rule does not.

Source: the PBQ’s zone definitions, F06 and reference rule 6.

Exact proposed replacement for the relevant clause in both disclosures:

> The proxy must not initiate connections to staff or IoT devices. Its only permitted connection to another office infrastructure device is DNS to resolver. The resolver must not initiate connections to staff, IoT or proxy.

**ADVPF-04 — medium — OPEN: Proxy HTTPS forwarding leaves the DNS-filter enforcement premise incomplete**

File: `PBQ-0067.json`.

Paths: `pbq.constraints[1]`, `[2]`, `[5]`, and `pbq.tasks[T2].reference_solution`.

The IoT destination restriction fixes the reported direct bypass. However, the scenario also requires all DNS resolution through the designated resolver while permitting proxy HTTPS forwarding to arbitrary internet destinations. It never establishes that the proxy blocks externally directed DoH or opaque tunneling.

Own transport probe:

```text
staff -> proxy : proxy      = allow, rule 1
proxy -> internet : https   = allow, rule 2
Reference T2                = 6/6
```

These flows can carry a proxied DoH request unless another application-layer control prevents it. This is an unresolved premise, rather than proof that the unspecified proxy implementation necessarily permits DoH. DoH is an HTTPS exchange. [RFC 8484, §4](https://www.rfc-editor.org/rfc/rfc8484.html#section-4).

Exact proposed additional constraint:

> The proxy enforces the web policy on HTTPS traffic and blocks requests or tunnels to external DNS-over-HTTPS resolvers. Office clients cannot use it as an unrestricted tunnel. The reviewed vendor_cloud endpoints provide neither DNS resolution nor general-purpose proxy services.

Then qualify the debrief:

> The firewall removes direct bypass paths; the proxy’s application-layer policy prevents DNS-over-HTTPS bypass through permitted proxy traffic.

**ADVPF-05 — medium — OPEN: Hash and token qualifications remain inconsistent elsewhere in the revised PBQ**

File: `PBQ-0077.json`.

Paths: `pbq.tasks[T2].explanations.Q2`, `pbq.tasks[T3].explanations.hashnames`, `.explanations.same`, and `pbq.constraints`.

Q2 now acknowledges lookup and guessing, but immediately says hashes give support staff “no controlled way back.” A protected lookup can provide controlled reidentification. T3 still categorically says the original name cannot be recovered from its hash. Its token explanation also retains the universal claim that tokens have no mathematical link.

Hashing lacks an inverse decryption operation; that does not prevent recovering low-entropy identifiers through guessing or lookup. Tokenization includes cryptographic and non-cryptographic designs. [NIST SP 800-188, §4.3.2](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf), [PCI SSC tokenization taxonomy](https://listings.pcisecuritystandards.org/documents/Tokenization_Product_Security_Guidelines.pdf).

Exact proposed additional constraint:

> This scenario uses stable, random, non-cryptographic reference tokens. Only the protected Country B vault retains the token-to-identity mapping.

Replace Q2’s final sentence with:

> A hash alone supplies no protected reidentification service. Identifiers may nevertheless be recovered through lookup or guessing, so hashing alone does not guarantee anonymity.

Replace `hashnames` feedback with:

> Incorrect. Hashing has no inverse decryption operation, but names may still be recovered by guessing candidates or using a lookup. The stated requirement calls for controlled lookup through the protected token vault.

Replace `same` feedback with:

> Incorrect. These random reference tokens require access to the protected mapping vault for reidentification. Encryption requires the decryption key; knowing the algorithm alone is insufficient.

**ADVPF-06 — medium — OPEN: Multiple accepted choices remain contrary to the requested single-key criterion**

Files and paths: the following `pbq.tasks[Tn].solution` entries.

These alternatives are generally defensible; accepting them is fairer than rejecting them. They nevertheless do not meet the review’s literal requirement for one defensible keyed choice per item.

Own strict-mode probes, with other answers keyed:

| PBQ/task/item | Independently accepted choices | Task score for either |
|---|---|---:|
| 0004/T3/s_mac | `keep`, `off` | 4/4 |
| 0004/T3/g_mode | `keep`, `wpa3p` | 4/4 |
| 0004/T3/g_pmf | `keep`, `required` | 4/4 |
| 0038/T3/N4 | `legacy`, `dep` | 6/6 |
| 0051/T1/Q1 | `immut`, `tape` | 4/4 |
| 0054/T1/P5 | `playbook`, `procedure` | 4/4 |
| 0068/T1/E2 | `partition`, `volume` | 6/6 |
| 0080/T1/W5 | `paas`, `serverless` | 5/5 |

Source: the revised choice sets and keys. The backup and serverless alternatives are technically legitimate; do not restore the previous false exclusions. [AWS Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html), [Cloud Run capabilities](https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run).

Exact proposed changes to obtain single choices:

- **0004:** retain the existing instruction to choose `keep` for compliant settings; key those three items only to `keep`.
- **0038/N4:** replace the note with “The handheld scanners run client software released in 2015 that the vendor no longer updates.” Key only `legacy`; remove the protocol-dependency rationale.
- **0051/Q1:** append “The protected copy must remain online and support automated retrieval without physical media handling.” Key only `immut`.
- **0054/T1:** append “Choose the most specific document category offered.” Key P5 only to `playbook`.
- **0068/T1:** merge the overlapping choices into “Encryption of a selected partition or logical volume”; key E2 and E3 to that combined choice.
- **0080/T1:** append “For W5, select the cloud service model: IaaS, PaaS or SaaS.” Key W5 to `paas`, retaining the accurate explanation that suitable serverless platforms can implement this deployment.

These are assessment-design revisions required by the stated uniqueness criterion, not claims that the accepted alternatives are technically wrong.

**ADVPF-07 — medium — OPEN: BEC debrief retains categorical header attribution**

File: `PBQ-0031.json`.

Path: `pbq.debrief`.

E3’s revised explanation is appropriately qualified. The debrief still says message headers show where a message “really came from,” preserving the attribution overstatement elsewhere in the same record.

Authentication-result headers can be forged outside a trusted boundary, and DKIM signing identity is distinct from purported authorship. [RFC 8601, §7.1](https://www.rfc-editor.org/rfc/rfc8601.html#section-7.1), [RFC 6376, §1.2](https://www.rfc-editor.org/rfc/rfc6376.html#section-1.2).

Exact proposed replacement:

> Message headers record a claimed relay path and domain-authentication results. Identify which fields were added by trusted infrastructure, and corroborate them with provider message traces and mailbox submission or audit events before attributing the message to a mailbox.

**ADVPF-08 — medium — OPEN: Approval after search is keyed but not required by the visible SOAR policy**

File: `PBQ-0048.json`.

Paths: `pbq.constraints`, `pbq.tasks[T1].solution`, `.explanation`, `.must_precede`.

The visible policy requires approval before cross-mailbox removal. It does not require approval to occur after the search. An analyst could authorize removal of messages matching the established malicious indicators before the search runs.

Own probe:

```text
o1,o2,o3,o4,approve,o5,o6,o7
partial: 2.7857/3
strict:  0/3
```

This satisfies every disclosed `must_precede` pair. The explanation introduces a more specific approval-scope requirement that the learner was not given.

Source: the PBQ’s automation standard and prerequisite disclosure.

Exact proposed additional constraint:

> Analyst approval must review the completed search results and explicitly authorize removal of the identified messages from the identified mailboxes.

Then add `["o5","approve"]` to `must_precede` and disclose:

> Approval must cover the actual search results and must precede removal.

The prerequisite texts are visible in both CLI and web rendering. None currently reveals the complete order: the declared pairs leave between **12 and 5,040** permutations per affected task. The engine correctly zeroes breached declared pairs and structurally invalid host-firewall rows. Across **2,160 odd-input grading calls**, I found no crash. Extra-allow enumeration and 140 wildcard-expansion variants found no unintended full-credit rule-table generalization; PBQ-0001’s explicitly permitted HTTPS source widening remained accepted.

The added competencies on PBQ-0001/0002 are reasonable metadata additions beyond the original content corrections. PBQ-0078 is within the earlier **ADVP2-10** finding despite its omission from the triage row. PBQ-0048’s approval item and PBQ-0067’s new destinations require the mapping work above. The deferred CON changes remain unapplied, including PBQ-0049’s unassessed `4.6-C25`; this review does not close those earlier findings.

For PBQ-0058, I fetched the primary material: April 15, prior-calendar-year reporting, certification versus acknowledgment, and executive/CISO signatures match NYDFS guidance. The revised distinction between accurate filing and remediation is sound. [NYDFS submission requirements](https://www.dfs.ny.gov/cybersecurity/submissions).

Summary: **42 files — 22 ACCEPT, 20 REVISE, 0 REJECT. 8 OPEN findings — 0 critical, 2 high, 6 medium, 0 low.**

**Overall verdict: FAIL**