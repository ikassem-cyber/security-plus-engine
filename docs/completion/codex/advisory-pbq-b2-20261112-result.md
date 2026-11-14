Snapshot: **snap-advp-20261112**. Advisory review only; no formal audit cycle consumed. No files modified, no git writes, and no access to `data/user/`.

Reviewed all 74 tasks in the 27 PBQs. All reference responses scored full marks and all empty responses scored zero, in both scoring modes. All 47 accepted match-answer combinations passed. Each PBQ received a misconception probe; none earned full task credit. Additional probes exposed the defects below. The 17 core reviewed files matched the supplied manifest.

All **21 numeric keys** recomputed correctly:

| PBQ | Recomputed values |
|---|---|
| 0037 | 3, 3, 30, 90 days; F-205 overdue 6 days |
| 0045 | ORD MTTR 3 h; MTBF 537 h; availability 99.44%; WMS MTTR 9 h |
| 0051 | 3 copies; 1 offsite; 26 nightly backups |
| 0075 | 20%; 8%; decrease 12 percentage points; reporting 30% |
| 0076 | 30 min; 20 min; 36 kW; 48 h; 600 additional litres |

Retention dates, mover deadlines, assertion timing and explanatory ratios also checked. No scoped task uses `rule_table`.

The objective references below were checked against the [official SY0-701 objectives, version 5.0](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf). “WRONG” includes confirmed scoring defects; it does not necessarily mean the reference sequence itself is wrong.

PBQ-0036: DEBATABLE — Objectives 3.2/4.5 fit; C13 incorrectly identifies two possession methods as MFA.  
PBQ-0037: WRONG — Objectives 4.3/1.3 fit; pilot deployment before laboratory testing earns 86.67%.  
PBQ-0038: WRONG — Objective 1.3 fits; implementation before CAB approval earns 86.67%.  
PBQ-0039: CORRECT — Objectives 2.2/4.5 fit; header interpretation, alignment and campaign responses are sound.  
PBQ-0041: WRONG — Objectives 4.8/3.4/2.4 fit; premature restoration or reconnection earns 86.67%.  
PBQ-0042: DEBATABLE — Objectives 3.1/4.1 fit; resource-limit assurance is overstated and remediation choices disclose the diagnosis.  
PBQ-0043: DEBATABLE — Objective 4.6 fits; F5’s explanation asserts authenticity not established by its exhibit.  
PBQ-0044: DEBATABLE — Objectives 4.2/3.3/4.8 fit; keyed actions are sound, but the blanket statement about formatting is false.  
PBQ-0045: WRONG — Objectives 5.2/3.4 fit; 99.43% receives full credit, and the RTO compliance method conceals an actual breach.  
PBQ-0047: CORRECT — Objectives 4.3/2.3 fit; dependency ranges, priorities and responses are consistent.  
PBQ-0048: WRONG — Objective 4.7 fits; unsafe orders receive high credit, and the workflow incompletely expresses its guard rails.  
PBQ-0049: DEBATABLE — Objectives 2.4/1.4/4.6 fit; normal-looking activity is treated as proven benign, and password-length coverage is unsupported.  
PBQ-0050: CORRECT — Objectives 4.6/5.1 fit; account classifications and business-day deadlines are consistent.  
PBQ-0051: DEBATABLE — Objective 3.4 fits; accepted tape protection lacks the required explicit retention period.  
PBQ-0059: CORRECT — Objective 1.1 fits; categories, types and compensating-control selections are defensible.  
PBQ-0060: WRONG — Objective 2.1 fits; spending $20 does not establish limited available resources.  
PBQ-0062: CORRECT — Objectives 5.5/5.3 fit; assurance types, tester knowledge and independence decisions are defensible.  
PBQ-0063: CORRECT — Objective 3.2 fits; placement and failure-mode keys meet the stated constraints.  
PBQ-0064: DEBATABLE — Objective 1.2 fits; the debrief incorrectly excludes network location from zero trust decisions.  
PBQ-0068: DEBATABLE — Objectives 1.4/3.3 fit; keys are sound, but the debrief improperly restricts PSK use.  
PBQ-0071: WRONG — Objective 4.9 fits; preservation-policy violations receive high credit, and historical scans are given excessive evidentiary weight.  
PBQ-0073: DEBATABLE — Objective 2.2 fits; keyed classifications and mitigations are sound, but some declared concepts are not assessed.  
PBQ-0075: CORRECT — Objective 5.6 fits; arithmetic, training selections and supported conclusions are consistent.  
PBQ-0076: DEBATABLE — Objective 3.4 fits; arithmetic and selections are sound, but redundancy explanations promise too much.  
PBQ-0077: DEBATABLE — Objective 3.3 fits; residency compliance is unresolved and the tokenization explanation misstates alternatives.  
PBQ-0078: DEBATABLE — Objective 2.4 fits; impossible travel is incorrectly treated as conclusive proof of account compromise.  
PBQ-0080: WRONG — Objective 3.1 fits; a defensible serverless answer is rejected using a false limitation.

**ADVP2-01 — high — OPEN: Mandatory prerequisites receive excessive order credit**

Affected tasks: **0037/T1, 0038/T2, 0041/T2, 0048/T1 and 0071/T2**. `_grade_order` rewards correctly ordered pairs without enforcing security prerequisites.

My isolated-task probes returned:

| PBQ/task | Submitted order | Violation | Score |
|---|---|---|---|
| 0037/T1 | `o1,o3,o2,o4,o5,o6` | Production pilot before laboratory testing | 2.6/3 |
| 0038/T2 | `s1,s2,s4,s3,s5,s6` | Implementation before CAB approval | 2.6/3 |
| 0041/T2 | `r1,r3,r2,r4,r5,r6` | Restore before confirming eradication | 2.6/3 |
| 0041/T2 | `r1,r2,r3,r5,r4,r6` | Reconnect before verifying restored data | 2.6/3 |
| 0048/T1 | `o1,o2,o3,o4,o6,o5,o7` | Remove messages before identifying them | 2.7143/3 |
| 0071/T2 | `dhcp,oslog,pcap,fw,app,edr` | Ignore the explicitly required preservation priority | 2.6/3 |

Strict scoring returned zero for every submission. Partial scoring nevertheless awards **86.67%–90.48%** despite violating mandatory dependencies.

Source: `pbq.py`, `_grade_order`; the tasks’ own constraints. Approval before implementation is supported by **NIST SP 800-53 CM-3**; verification before returning restored systems online is supported by **NIST SP 800-61r3 RC.RP-05**. [SP 800-53](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf), [SP 800-61r3](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf).

Exact proposed correction: introduce task-specific mandatory precedence pairs. Check them before calculating pairwise partial credit; a breached mandatory pair scores zero. Include each dependency demonstrated above. Preserve partial credit for errors that do not breach a declared prerequisite.

**ADVP2-02 — medium — OPEN: Device certificate plus TOTP is not necessarily MFA**

**PBQ-0036/T2/C13** calls a device certificate plus TOTP multifactor authentication. Both can demonstrate possession; no additional activation factor is specified. Multiple authenticators from one factor category do not establish MFA. [NIST SP 800-63-4, Authenticators](https://pages.nist.gov/800-63-4/sp800-63.html#authenticators).

Exact proposed correction: replace C13’s explanation with:

> Acceptable under the stated cryptography standard. A device certificate plus TOTP does not by itself establish distinct-factor MFA; an independently verified knowledge or biometric factor would also be needed.

Keep C13 unselected: the stated requirements do not require MFA.

**ADVP2-03 — medium — OPEN: CPU and memory limits do not prevent every form of node exhaustion**

**PBQ-0042/T1/limits** says the configured limits stop one container from exhausting the node. The manifest also supplies an unrestricted filesystem-backed `emptyDir`; CPU and memory limits do not bound that disk consumption. Kubernetes documents node storage pressure and eviction separately. [Kubernetes volumes](https://kubernetes.io/docs/concepts/storage/volumes/), [node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/).

Exact proposed correction:

> Complies with the baseline’s CPU and memory limit requirement. These limits constrain those resources; ephemeral storage, logs and node capacity require separate controls.

The compliant key can remain.

**ADVP2-04 — medium — OPEN: Remediation-menu coverage gives away the baseline violations**

**PBQ-0042/T1–T2** provides a targeted corrective action for every faulty setting, while the five compliant settings have no corresponding targeted change. A learner can infer the diagnosis from which settings have remedies, bypassing the baseline comparison.

My inferred T1 response:

```text
[priv, root, hostpath, latest, dbpw, netpol, dash] -> 5/5
```

Source: the public T2 choice set and my scoring probe. This is a cross-task answer cue, not an answer-length observation.

Exact proposed correction: add targeted but incorrect changes for all five compliant settings—for example, disable the read-only root filesystem, replace `emptyDir` with `hostPath`, remove resource limits, inline the API key, and permit unauthenticated registry pulls. Remedy presence will then cease to disclose T1’s solution.

**ADVP2-05 — low — OPEN: Signature presence does not establish a genuine partner token**

**PBQ-0043/T1/F5** describes the token as genuine. Its exhibit says only that a signature is present with key ID `p-7731`; it does not report successful verification. The untrusted issuer is sufficient for rejection, but authenticity remains unestablished. [OIDC Core §3.1.3.7](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation).

Exact proposed correction:

> The claimed issuer is not trusted by this application, so reject the token. A present signature and key ID alone do not establish its authenticity or prove alteration.

Keep `F5: issuer`.

**ADVP2-06 — low — OPEN: The sanitization debrief incorrectly excludes every formatting operation**

**PBQ-0044/debrief** states that formatting is not sanitization. Some formatting operations overwrite storage: Windows `format /P:0`, for example, zeros every sector of the volume. The keyed rejection of **quick** formatting is sound; the broader debrief statement is not. [Microsoft format documentation](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/format).

Exact proposed correction: replace that sentence with:

> Quick formatting and file deletion alone do not meet this sanitization standard.

**ADVP2-07 — medium — OPEN: Average recovery time is incorrectly used to declare RTO compliance**

**PBQ-0045/constraint 3, T2/ORD and T3/ord_rel** declare ORD compliant because its mean recovery time is three hours. One actual outage lasted **five hours**, exceeding its **four-hour RTO**.

The key follows the invented local method, but that method teaches an incorrect interpretation of RTO. NIST defines RTO as a maximum permissible unavailability interval. [NIST SP 800-34r1 §3.2.1](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-34r1.pdf).

Exact proposed correction:

- Replace the MTTR-based compliance constraint with comparison of each observed outage against RTO.
- Change T2 `ORD` from `both` to `rto`.
- Explain that ORD meets RPO but exceeded RTO once.
- Expand T3 `ord_rel` to require both investigation of repeated outages and recovery within four hours.

Keep the correctly calculated MTTR, MTBF and availability fields.

**ADVP2-08 — medium — OPEN: An incorrectly rounded availability receives full marks**

**PBQ-0045/T1/avail** asks for two decimal places:

```text
2148 / 2160 × 100 = 99.444444… -> 99.44%
```

My response `{mttr:3, mtbf:537, avail:99.43, wms:9}` returned:

```text
partial_credit=True  -> 5/5, status=correct
partial_credit=False -> 5/5, status=correct
```

Source: numeric field tolerance `0.01` and `_grade_numeric`. The specified rounding has one correct two-decimal result.

Exact proposed correction: retain answer `99.44` and set tolerance to `0.0001`. In-memory verification of that correction accepted `99.44` and rejected both `99.43` and `99.45` in strict mode.

**ADVP2-09 — medium — OPEN: SOAR ordering invents a search dependency and omits its approval gate**

**PBQ-0048/T1** claims that only a malicious verdict justifies searching other mailboxes. Its actual policy restricts changes to other mailboxes, not read-only searches. Searching for matching indicators can inform the verdict.

My alternative order returned:

```text
o1,o2,o3,o5,o4,o6,o7
partial -> 2.7143/3
strict  -> 0/3
```

Conversely, the reference sequence earns `3/3` without representing analyst approval before cross-mailbox removal. T2 and the debrief mention that approval, but T1 cannot assess it.

Source: the PBQ’s automation standard and public task definitions; guard rails are explicitly within **objective 4.7**.

Exact proposed correction: if one fixed workflow is intended, add the explicit local constraint:

> For this playbook, organization-wide searches start only after a malicious verdict.

Add an approval item between `o5` and `o6`:

> Obtain analyst approval for removal from mailboxes other than the reporter’s.

Update the reference sequence and explanation accordingly.

**ADVP2-10 — medium — OPEN: Sign-in patterns are treated as proof rather than evidence**

Affected items:

- **PBQ-0049/T1/L05:** familiar source address plus two failures and a success is asserted to prove user mistyping.
- **PBQ-0078/T1 and T2/A4, A11:** impossible travel is asserted to prove that one session cannot belong to the real user.

The observations support hypotheses, not those certainties. Microsoft explicitly identifies VPN and cloud activity as causes of impossible-travel false positives; NIST requires analysis of known false positives when declaring incidents. [Microsoft anomaly detection](https://learn.microsoft.com/en-us/defender-cloud-apps/anomaly-detection-policy), [NIST SP 800-61r3, DE.AE-08](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf).

Exact proposed correction:

- Rename 0049’s `normal` choice to “Consistent with ordinary user error; no attack established,” and qualify L05’s explanation.
- Retain 0078’s impossible-travel classifications.
- Change its `revoke` response to reviewing session/device evidence, confirming activity with the user, promptly revoking suspicious sessions, and resetting credentials/MFA when compromise is established.
- Remove the categorical claims that geographical disparity proves a different person signed in.

**ADVP2-11 — medium — OPEN: Backup protection is credited without establishing its duration**

**PBQ-0051/T1/Q1** requires a copy protected for **30 days**, but accepts a generic rotated offsite tape copy without specifying how long it stays offline before reuse.

My tape response received full credit:

```text
T1.Q1=tape, other reference answers -> 11/11
```

Its explanation also says immutable storage resists alteration regardless of credentials. That depends on retention mode: S3 governance retention can be bypassed by specially authorized users. [AWS Object Lock retention modes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html).

Exact proposed correction:

- Change the tape choice to specify a copy retained offline in the vault for **at least 30 days before reuse**, outside the domain administrator’s control.
- Specify non-bypassable retention for the immutable alternative.
- Replace the universal credential claim with a statement conditional on the selected retention mode and administrative separation.

**ADVP2-12 — high — OPEN: Cheap attack expenditure is incorrectly keyed as limited resources**

**PBQ-0060/T3/r5res** is keyed correct because a teenager rented a service for $20. That establishes expenditure, not the attacker’s available funding. It violates the PBQ’s express rule against attributing resources without evidence.

My probes returned:

```text
Include r5res with reference selections -> PBQ 12/12
Omit r5res, retain other keyed selections -> T3 3.2/4
```

Resource assessment concerns adversary capability and available resources; it is not a measure of the price of one observed tool. [NIST SP 800-30r1, Appendix D](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-30r1.pdf).

Exact proposed correction: remove `r5res` from the solution and replace its explanation with:

> Not established: the report shows a $20 expenditure, but does not establish the actor’s available resources or funding.

**ADVP2-13 — medium — OPEN: Zero trust does not prohibit network-location signals**

**PBQ-0064/debrief** says access decisions never use the network from which a request comes. Zero trust prohibits implicit trust based solely on location; location can still be a policy input. [NIST SP 800-207 §2.1, tenet 4](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf).

Exact proposed correction:

> Each request is evaluated using identity, device state and context. Network location may inform risk, but being on the office network does not itself grant trust.

Keep the policy-evaluation keys.

**ADVP2-14 — medium — OPEN: PSKs are not restricted to devices incapable of public-key cryptography**

**PBQ-0068/debrief** permits pre-shared keys only when public-key cryptography is impossible. TLS 1.3 supports PSK-only and PSK-with-(EC)DHE modes without that restriction. [RFC 8446 §2](https://www.rfc-editor.org/rfc/rfc8446.html#section-2).

Exact proposed correction:

> Pre-shared keys fit securely provisioned pairs such as these sensors and are also used in protocols and session resumption when public-key cryptography is available.

The sensor key remains correct.

**ADVP2-15 — medium — OPEN: A weekly scan does not establish patch state at the attack time**

**PBQ-0071/T1/Q9** says a pre-attack weekly scan shows whether the patch was missing at the attack time. Installation or configuration may have changed between those timestamps. Assessments establish a snapshot at their assessment time. [NIST SP 800-115 §6.1](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-115.pdf).

Exact proposed correction: change Q9 to:

> Did the last weekly scan before the attack report this vulnerability on the web server?

Keep `vuln`, and explain that attack-time patch state requires corroborating installation/change records.

**ADVP2-16 — medium — OPEN: Diversity and multi-cloud explanations imply guarantees they do not provide**

**PBQ-0076/T1/H4** implies that different vendors prevent a flaw from affecting both firewalls, and that two devices from one vendor necessarily share the vulnerability. Diversity reduces correlated exposure; it does not establish those guarantees. [NIST SP 800-53 SC-29](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf).

**H3** also calls a second cloud provider the only way to remove dependence on one provider. An independent on-premises recovery deployment is another architectural possibility; alternative recovery facilities need not be another public cloud. [NIST SP 800-34r1, recovery strategies](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-34r1.pdf).

Exact proposed correction:

- H4: “Platform diversity reduces common vulnerabilities. Check the actual products, versions and shared components; neither brand sameness nor difference proves shared vulnerability.”
- H3: “Multi-cloud is the listed choice that addresses provider-wide failure, provided the alternate deployment has independent dependencies.”

Keep both best-fit selections.

**ADVP2-17 — medium — OPEN: Cross-border requirements do not establish compliance with the residency constraint**

**PBQ-0077/T2/Q2 and Q5** place analytics and help-desk viewing in Country C while the policy confines Country B customer personal data to storage and processing in Country B. The questions do not establish that these uses exclude Country B customers or have an approved exception.

Tokenization provides controlled reidentification and linkage; it does not inherently establish anonymous data or eliminate disclosure risk. [NIST SP 800-188, pseudonymization](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf).

This is an unresolved scenario constraint, rather than a conclusion about the unnamed country’s law.

Exact proposed correction: change the location in **Q2 and Q5 from Country C to Country B**. Their tokenization and masking keys can then remain without implying that either mechanism overrides the stated residency policy.

**ADVP2-18 — medium — OPEN: Tokenization feedback misstates masking and hash reidentification**

**PBQ-0077/T2/Q2** says masking cannot produce consistent linkable values and hashes cannot be mapped back to customers. A deterministic mask can repeat; it may simply be non-unique. Hashes can be associated with identities through a retained lookup or guessing candidate identifiers. NIST specifically warns about recovering hashed identifiers. [NIST SP 800-188 §4.3.2](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf).

Exact proposed correction:

> A stable random token with a protected mapping vault provides controlled linkage and reidentification. Partial masks may collide and do not guarantee a unique customer identifier. Hashing is not encryption, but identifiers may still be reidentified through lookup or guessing.

Keep tokenization as the best answer.

**ADVP2-19 — low — OPEN: Declared concept coverage includes unassessed concepts**

The following `concept_ids` lack a corresponding assessed decision:

- **PBQ-0049:** `4.6-C25`, password length.
- **PBQ-0073:** `2.2-C03`, instant messaging; `2.2-C13`, Bluetooth.

Bluetooth appears only as an unused choice and in the debrief. Those appearances do not demonstrate applying the concept.

Source: scoped task content and `pbq_subitems.json`; the concepts themselves belong to the stated [CompTIA objectives 4.6 and 2.2](https://assets.ctfassets.net/82ripq7fjls2/6TYWUym0Nudqa8nGEnegjG/0f9b974d3b1837fe85ab8e6553f4d623/CompTIA-Security-Plus-SY0-701-Exam-Objectives.pdf).

Exact proposed correction: remove those three IDs from these PBQs’ assessed `concept_ids`. Keep any desired contextual mention or distractor.

**ADVP2-20 — high — OPEN: A valid serverless web architecture is rejected**

**PBQ-0080/T1/W5** accepts only PaaS because its explanation excludes long-running web applications from serverless. That exclusion is false. Cloud Run supports long-running web services, source deployment and automatic OS/runtime base-image updates. [Cloud Run capabilities](https://cloud.google.com/run), [automatic base-image updates](https://docs.cloud.google.com/run/docs/configuring/services/automatic-base-image-updates).

My otherwise-reference response with `W5=serverless` returned:

```text
partial: T1 4.4444/5; PBQ 13.4444/14
strict:  T1 0/5;      PBQ 9/14
```

The stated requirements do not uniquely exclude that architecture.

Exact proposed correction: change W5’s accepted solution to `["paas","serverless"]`. Explain that managed PaaS and suitable serverless application platforms can both meet these requirements. Also remove W1’s blanket assertion that PaaS necessarily runs an always-on application.

Summary: **27 PBQs — 7 CORRECT, 12 DEBATABLE, 8 WRONG. 20 OPEN findings — 0 critical, 3 high, 14 medium, 3 low.** The referenced earlier sample result and `docs/references/` were absent from this snapshot.

**Overall verdict: FAIL**